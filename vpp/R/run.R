#!/usr/bin/env Rscript
# Run S1–S4 and S4n and write outputs in the SPEC v1.0 §9 format to vpp/results/R/<run_id>/.
#
# Usage (from vpp/R/):
#   Rscript run.R --synthetic [--hours 168] [options]
#   Rscript run.R --market sf|nyc --month YYYY-MM [options]
#   Rscript run.R --market all --month all [options]       # all ten market-months
#
# Options (SPEC v1.0 defaults): --households 100 --seed 42 --lambda 0 --alpha 0
#   --beta 0 --b-min 100 --signup 500 --capacity 10 --power 5
#
# Real-price runs use the clean CAISO / NYISO day-ahead prices in vpp/data/clean/
# (checked by R/prices.R) with synthetic demand and solar that follow the local
# clock. Every output file carries a label saying which parts are real and which
# are synthetic.

suppressPackageStartupMessages({ library(Matrix); library(highs); library(jsonlite) })
for (f in sort(list.files("R", pattern = "\\.R$", full.names = TRUE))) source(f)

STUDY_MONTHS <- c("2026-04", "2026-06", "2026-07", "2026-08", "2026-10")
DATA_DIR <- file.path("..", "data", "clean")

args <- commandArgs(trailingOnly = TRUE)
opt <- function(name, default) {
  i <- match(paste0("--", name), args)
  if (is.na(i)) return(default)
  if (i == length(args) || startsWith(args[i + 1], "--")) stop("--", name, " needs a value")
  args[i + 1]
}

synthetic <- "--synthetic" %in% args
market_arg <- opt("market", NA)
month_arg <- opt("month", NA)
if (synthetic == !is.na(market_arg)) stop("give either --synthetic or --market sf|nyc|all (not both)")
if (!synthetic && is.na(month_arg)) stop("--market needs --month YYYY-MM or --month all")

n      <- as.integer(opt("households", 100))
hours  <- as.integer(opt("hours", 168))       # synthetic runs only
seed   <- as.integer(opt("seed", 42))
lambda <- as.numeric(opt("lambda", 0))        # SPEC v1.0: 0 in headline runs
alpha  <- as.numeric(opt("alpha", 0))         # household share of wholesale export price
beta   <- as.numeric(opt("beta", 0))          # share of VPP value passed to households
b_min  <- as.numeric(opt("b-min", 100))       # minimum bid, kW [verify]
signup <- as.numeric(opt("signup", 500))      # one-time sign-up payment, $ [verify]
cap    <- as.numeric(opt("capacity", 10))     # E, kWh
pow    <- as.numeric(opt("power", 5))         # P, kW

if (is.na(n) || n < 1 || is.na(hours) || hours < 1 || is.na(seed))
  stop("--households and --hours must be positive integers and --seed an integer")
if (!is.finite(lambda) || lambda < 0) stop("--lambda must be a number >= 0")
if (!is.finite(alpha) || alpha < 0 || alpha > 1) stop("--alpha must be in [0, 1]")
if (!is.finite(beta) || beta < 0 || beta > 1) stop("--beta must be in [0, 1]")
if (!is.finite(b_min) || b_min < 0) stop("--b-min must be a number >= 0")
if (!is.finite(signup) || signup < 0) stop("--signup must be a number >= 0")
if (!is.finite(cap) || cap <= 0 || !is.finite(pow) || pow <= 0) stop("--capacity and --power must be > 0")

commit <- tryCatch(system("git rev-parse --short HEAD", intern = TRUE), error = function(e) NA)
dirty <- tryCatch(length(system("git status --porcelain -- .", intern = TRUE)) > 0, error = function(e) NA)

#' Run all scenarios on one set of inputs and write the five output files.
#' inp: demand, solar, price, label; prices: loader output (NULL if synthetic).
run_one <- function(inp, tag, prices = NULL) {
  H <- length(inp$price)
  # Time to the millisecond plus the process id: unique without touching the
  # random number generator (synthetic_* functions call set.seed, so a
  # sample.int() suffix repeated across runs).
  stamp <- sub(".", "", format(Sys.time(), "%Y%m%d-%H%M%OS3"), fixed = TRUE)
  run_id <- paste0(stamp, "_", Sys.getpid(), "_", tag)
  out_dir <- file.path("..", "results", "R", run_id)
  if (dir.exists(out_dir) || !dir.create(out_dir, recursive = TRUE)) stop("could not create a new run folder: ", out_dir)
  b <- battery_params(E = cap, P = pow, eta_c = 0.95, eta_d = 0.95, reserve = 0.2, e0 = 0.5 * cap, n = n)

  ids <- c("S1", "S2", "S3", "S4", "S4n")
  sols <- list(); secs <- numeric(0)
  for (id in ids) {
    t0 <- Sys.time()
    sols[[id]] <- run_scenario(id, inp$demand, inp$solar, inp$price, b,
                               lambda = lambda, alpha = alpha, b_min = b_min)
    secs[id] <- as.numeric(difftime(Sys.time(), t0, units = "secs"))
  }

  summary <- do.call(rbind, lapply(sols, function(s) data.frame(
    scenario = s$scenario, strategy = NA, stress = NA,
    total_cost = s$total_cost, energy_cost = s$energy_cost, peak_cost = s$peak_cost,
    peak_kW = s$peak_kW, export_kWh = s$export_kWh, curtailed_kWh = s$curtailed_kWh,
    simultaneous_hours = simultaneous_hours(s),
    below_min_bid_hours = if (s$scenario %in% c("S4", "S4n")) below_min_bid_hours(s, b_min) else NA,
    cvar95 = NA, worst_case = NA, data = inp$label)))
  write.csv(summary, file.path(out_dir, "summary.csv"), row.names = FALSE)

  value <- vpp_value(sols$S3$total_cost, sols$S4n$total_cost, sols$S4$total_cost,
                     n = n, hours = H, beta = beta, signup = signup)
  value <- cbind(value[, 1:2], alpha = alpha, value[, -(1:2)], data = inp$label)
  write.csv(value, file.path(out_dir, "value.csv"), row.names = FALSE)

  # Hourly dispatch for the first 3 households of S3, S4 and S4n
  when <- if (is.null(prices)) list(utc = NA, local = NA) else
    list(utc = format(prices$data$timestamp_utc, "%Y-%m-%dT%H:%M:%SZ", tz = "UTC"),
         local = prices$data$local_time)
  disp <- do.call(rbind, lapply(c("S3", "S4", "S4n"), function(id) {
    s <- sols[[id]]; k <- min(3, n)
    do.call(rbind, lapply(seq_len(k), function(h) data.frame(
      scenario = id, household = h, hour = seq_len(H),
      timestamp_utc = when$utc, local_time = when$local,
      demand = s$demand[h, ], solar = s$solar[h, ], charge = s$c[h, ], discharge = s$x[h, ],
      soc = s$e[h, ], grid_import = s$gp[h, ], grid_export = s$gm[h, ], curtailed = s$u[h, ],
      price = inp$price, export_price = s$export_price,
      data = inp$label)))
  }))
  write.csv(disp, file.path(out_dir, "dispatch.csv"), row.names = FALSE)

  tests <- do.call(rbind, lapply(sols, function(s) data.frame(
    test_id = c("T1", "T2", "T3", "T11"), scenario = s$scenario,
    max_violation = c(check_energy_balance(s), check_battery_limits(s), check_terminal(s),
                      check_unpaid_export(s)))))
  tests$passed <- tests$max_violation <= ifelse(tests$test_id == "T11", 1e-9, 1e-6)
  tests$detail <- sprintf("max violation %.2e; simultaneous charge+discharge hours: %d",
                          tests$max_violation,
                          vapply(tests$scenario, function(id) simultaneous_hours(sols[[id]]), integer(1)))
  write.csv(tests, file.path(out_dir, "tests.csv"), row.names = FALSE)

  write_json(list(
    run_id = run_id, data = inp$label, households = n, hours = H, seed = seed,
    prices = if (is.null(prices)) "synthetic" else prices$meta,
    lambda = lambda, alpha = alpha, beta = beta, b_min_kW = b_min, signup = signup,
    battery = list(E = cap, P = pow, eta_c = 0.95, eta_d = 0.95, reserve = 0.2, e0 = 0.5 * cap),
    solver = "HiGHS via R package highs", solver_version = as.character(packageVersion("highs")),
    r_version = R.version.string, wall_time_s = sum(secs), wall_time_by_scenario_s = as.list(secs),
    git_commit = commit, uncommitted_changes = dirty,
    spec = "vpp/SPEC.md v1.0 (frozen 2026-12-12)"
  ), file.path(out_dir, "run.json"), auto_unbox = TRUE, pretty = TRUE, digits = NA)

  cat("\nWrote", out_dir, "\n")
  print(summary[, c("scenario", "total_cost", "export_kWh", "curtailed_kWh", "simultaneous_hours", "below_min_bid_hours")], row.names = FALSE)
  print(value[, c("coordination_value", "market_access_value", "total_value", "value_per_household_year", "signup_payback_years")], row.names = FALSE)
  cat("All T1–T3 and T11 pass:", all(tests$passed), " wall time:", round(sum(secs), 1), "s\n")

  data.frame(run_id = run_id,
             market = if (is.null(prices)) "synthetic" else prices$meta$market,
             month = if (is.null(prices)) NA else prices$meta$month,
             hours = H,
             negative_price_hours = if (is.null(prices)) NA else prices$meta$negative_hours,
             S1 = sols$S1$total_cost, S2 = sols$S2$total_cost, S3 = sols$S3$total_cost,
             S4 = sols$S4$total_cost, S4n = sols$S4n$total_cost,
             total_value = value$total_value, value_per_household_year = value$value_per_household_year,
             below_min_bid_hours_S4 = summary$below_min_bid_hours[summary$scenario == "S4"],
             simultaneous_hours_max = max(summary$simultaneous_hours),
             all_checks_passed = all(tests$passed), wall_time_s = sum(secs),
             data = inp$label)
}

if (synthetic) {
  syn <- synthetic_inputs(n, hours, seed)
  invisible(run_one(syn, "synthetic"))
} else {
  markets <- if (market_arg == "all") names(MARKETS) else market_arg
  months <- if (month_arg == "all") STUDY_MONTHS else month_arg
  for (m in markets) market_info(m)
  for (mo in months) month_bounds(mo)
  rows <- list()
  for (m in markets) for (mo in months) {
    p <- load_market_month(m, mo, DATA_DIR)          # stops loudly on any data problem
    inp <- real_inputs(p, n, seed)
    rows[[length(rows) + 1]] <- run_one(inp, paste0(m, "_", mo), prices = p)
  }
  index <- do.call(rbind, rows)
  if (nrow(index) > 1) {
    f <- file.path("..", "results", "R", paste0(format(Sys.time(), "%Y%m%d-%H%M%S"), "_real_prices_index.csv"))
    write.csv(index, f, row.names = FALSE)
    cat("\nIndex of", nrow(index), "runs:", f, "\n")
  }
}
