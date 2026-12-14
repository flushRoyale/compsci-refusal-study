#!/usr/bin/env Rscript
# SPEC v1.0 §9. See README.md for options and output units.
# Rscript run.R --synthetic
# Rscript run.R --market sf --month 2026-04
# Rscript run.R --month all

script <- sub("^--file=", "", grep("^--file=", commandArgs(FALSE), value = TRUE)[1])
setwd(dirname(normalizePath(script)))
suppressPackageStartupMessages({ library(Matrix); library(highs); library(jsonlite) })
sources <- sort(list.files("R", pattern = "\\.R$", full.names = TRUE))
for (f in sources) source(f)

args <- commandArgs(trailingOnly = TRUE)
synthetic <- "--synthetic" %in% args
options_with_values <- paste0("--", c("market", "month", "households", "hours", "seed",
  "lambda", "alpha", "beta", "b-min", "signup", "e", "p", "eta-c", "eta-d", "reserve", "e0", "profiles"))
args <- args[args != "--synthetic"]
if (length(args) %% 2 != 0) stop("each option requires a value")
flags <- args[seq_along(args) %% 2 == 1]
if (any(!flags %in% options_with_values)) stop("unknown option: ", paste(setdiff(flags, options_with_values), collapse = ", "))
if (anyDuplicated(flags)) stop("each option may be specified only once")
values <- setNames(args[seq_along(args) %% 2 == 0], flags)
opt <- function(name, default) if (name %in% flags) unname(values[[name]]) else default
number <- function(name, default) {
  x <- suppressWarnings(as.numeric(opt(name, default)))
  if (!is.finite(x)) stop(name, " must be a finite number")
  x
}
integer_option <- function(name, default, positive = FALSE) {
  x <- number(name, default)
  if (x != trunc(x) || abs(x) > .Machine$integer.max || (positive && x < 1))
    stop(name, " must be ", if (positive) "a positive integer" else "an integer")
  as.integer(x)
}

market <- opt("--market", NULL)
month <- opt("--month", NULL)
if (synthetic) {
  if (!is.null(market) || !is.null(month)) stop("--synthetic cannot be combined with --market or --month")
} else {
  if (is.null(month) || !month %in% c(study_months, "all"))
    stop("--month must be all or one of ", paste(study_months, collapse = ", "))
  if (!is.null(market) && !market %in% names(price_markets)) stop("--market must be sf or nyc")
  if (is.null(market) && month != "all") stop("specify --market sf or --market nyc for a single month")
  if ("--hours" %in% flags) stop("--hours applies only to synthetic prices; real runs require a full month")
}

n <- integer_option("--households", 100, positive = TRUE)
synthetic_hours <- integer_option("--hours", 168, positive = TRUE)
seed <- integer_option("--seed", 42)
# Shared household profiles (T7, decision Dec 14): a folder name in vpp/data/synthetic/.
profiles <- opt("--profiles", NULL)
if (!is.null(profiles)) {
  if (synthetic) stop("--profiles applies only to real-price runs")
  if (!grepl("^[A-Za-z0-9._-]+$", profiles)) stop("--profiles must be a folder name in vpp/data/synthetic/")
  profiles_dir <- file.path("..", "data", "synthetic", profiles)
  if (!dir.exists(profiles_dir)) stop("no profile folder ", profiles_dir)
}
lambda <- number("--lambda", 0)
alpha <- number("--alpha", 0)
beta <- number("--beta", 0)
b_min <- number("--b-min", 100)
signup <- number("--signup", 500)
if (lambda < 0 || b_min < 0 || signup < 0) stop("--lambda, --b-min and --signup must be >= 0")
if (alpha < 0 || alpha > 1 || beta < 0 || beta > 1) stop("--alpha and --beta must be in [0, 1]")
E <- number("--e", 10)
battery <- list(E = E, P = number("--p", 5), eta_c = number("--eta-c", 0.95),
                eta_d = number("--eta-d", 0.95), reserve = number("--reserve", 0.2),
                e0 = number("--e0", 0.5 * E))
b <- do.call(battery_params, c(battery, list(n = n)))

git_head <- system2("git", c("rev-parse", if (synthetic) "--short", "HEAD"), stdout = TRUE, stderr = FALSE)
if (!length(git_head)) git_head <- NA_character_
if (!synthetic) {
  # HEAD identifies the base commit. These hashes also identify uncommitted run code.
  files <- c("run.R", sources)
  code_sha256 <- as.list(setNames(vapply(files, digest::digest, character(1),
    algo = "sha256", file = TRUE), paste0("vpp/R/", files)))
  highs_version <- hi_solver_version(hi_new_solver(highs_model(L = 0, lower = 0, upper = 0)))
}

run_one <- function(market = NULL, month = NULL) {
  t0 <- Sys.time()
  price_info <- list()
  if (synthetic) {
    hours <- synthetic_hours
    syn <- synthetic_inputs(n, hours, seed)
    p <- syn$price
    suffix <- "synthetic"
  } else {
    prices <- load_prices(market, month)
    hours <- nrow(prices)
    p <- prices$price_usd_per_kwh
    syn <- if (!is.null(profiles)) load_profiles(profiles_dir, market, month, prices$timestamp, n) else list(demand = synthetic_demand(n, hours, seed, local_hour = prices$local_hour),
                solar = synthetic_solar(n, hours, seed, local_hour = prices$local_hour,
                                        local_date = prices$local_date), label = real_price_label)
    site <- price_markets[[market]]
    price_info <- list(market = market, month = month, zone = site$zone, time_zone = site$tz,
      price_file = file.path("vpp/data/clean", attr(prices, "filename")),
      price_sha256 = attr(prices, "sha256"), negative_price_hours = sum(p < 0),
      min_price_usd_per_kwh = min(p), max_price_usd_per_kwh = max(p),
      code_sha256 = code_sha256, highs_package_version = as.character(packageVersion("highs")),
      profiles = if (is.null(profiles)) NA else profiles,
      profile_file = if (is.null(profiles)) NA else file.path("vpp/data/synthetic", profiles, syn$file),
      profile_sha256 = if (is.null(profiles)) NA else syn$sha256)
    suffix <- paste(market, month, sep = "_")
    if (!is.null(profiles)) suffix <- paste0(profiles, "_a", alpha, "_", suffix)
  }

  if (synthetic) t0 <- Sys.time()  # retain the original solver-only dry-run timing
  ids <- c("S1", "S2", "S3", "S4", "S4n")
  sols <- setNames(lapply(ids, function(id)
    run_scenario(id, syn$demand, syn$solar, p, b, lambda = lambda, alpha = alpha, b_min = b_min)), ids)
  solver_wall <- as.numeric(difftime(Sys.time(), t0, units = "secs"))

  summary <- do.call(rbind, lapply(sols, function(s) data.frame(
    scenario = s$scenario, strategy = NA, stress = NA,
    total_cost = s$total_cost, energy_cost = s$energy_cost, peak_cost = s$peak_cost,
    peak_kW = s$peak_kW, export_kWh = s$export_kWh, curtailed_kWh = s$curtailed_kWh,
    simultaneous_hours = simultaneous_hours(s),
    below_min_bid_hours = if (s$scenario %in% c("S4", "S4n")) below_min_bid_hours(s, b_min) else NA,
    cvar95 = NA, worst_case = NA, data = syn$label)))
  if (!synthetic) summary$simultaneous_clock_hours <- vapply(sols, function(s)
    sum(colSums(s$c > 1e-6 & s$x > 1e-6) > 0), integer(1))

  value <- vpp_value(sols$S3$total_cost, sols$S4n$total_cost, sols$S4$total_cost,
                     n = n, hours = hours, beta = beta, signup = signup)
  value <- cbind(value[, 1:2], alpha = alpha, value[, -(1:2)], data = syn$label)

  disp <- do.call(rbind, lapply(c("S3", "S4", "S4n"), function(id) {
    s <- sols[[id]]
    do.call(rbind, lapply(seq_len(min(3, n)), function(h) data.frame(
      scenario = id, household = h, hour = seq_len(hours),
      demand = s$demand[h, ], solar = s$solar[h, ], charge = s$c[h, ], discharge = s$x[h, ],
      soc = s$e[h, ], grid_import = s$gp[h, ], grid_export = s$gm[h, ], curtailed = s$u[h, ],
      price = p, export_price = s$export_price, data = syn$label)))
  }))
  if (!synthetic) {
    # write.csv normally prints only 15 significant digits. Keep the original
    # import-price token and enough precision to round-trip every export tariff.
    quoted_price <- attr(prices, "price_text")[disp$hour]
    disp$export_price <- ifelse(disp$export_price == disp$price, quoted_price,
                                sprintf("%.17g", disp$export_price))
    disp$price <- quoted_price
    disp <- cbind(disp, prices[disp$hour, c("timestamp", "local_date", "local_hour")], row.names = NULL)
  }

  tests <- do.call(rbind, lapply(sols, function(s) data.frame(
    test_id = c("T1", "T2", "T3", "T11"), scenario = s$scenario,
    max_violation = c(check_energy_balance(s), check_battery_limits(s), check_terminal(s),
                      check_unpaid_export(s)))))
  tests$passed <- tests$max_violation <= ifelse(tests$test_id == "T11", 1e-9, 1e-6)
  tests$detail <- sprintf("max violation %.2e; simultaneous charge+discharge hours: %d",
                          tests$max_violation,
                          summary$simultaneous_hours[match(tests$scenario, summary$scenario)])
  if (!synthetic) tests$data <- syn$label

  # Claim a new directory atomically, even if another run finishes in the same second.
  parent <- file.path("..", "results", "R")
  dir.create(parent, recursive = TRUE, showWarnings = FALSE)
  repeat {
    # Milliseconds plus the process id, not sample.int(): the synthetic
    # generators call set.seed(), so a sample.int() suffix repeated across
    # runs (1905, 0977, ...). Found by the parallel Claude build, Dec 12.
    stamp <- sub(".", "", format(Sys.time(), "%Y%m%d-%H%M%OS3"), fixed = TRUE)
    run_id <- paste(stamp, Sys.getpid(), suffix, sep = "_")
    out_dir <- file.path(parent, run_id)
    if (dir.create(out_dir, showWarnings = FALSE)) break
    if (!dir.exists(out_dir)) stop("could not create run folder: ", out_dir)
  }
  write.csv(summary, file.path(out_dir, "summary.csv"), row.names = FALSE)
  write.csv(value, file.path(out_dir, "value.csv"), row.names = FALSE)
  write.csv(disp, file.path(out_dir, "dispatch.csv"), row.names = FALSE)
  write.csv(tests, file.path(out_dir, "tests.csv"), row.names = FALSE)
  wall <- if (synthetic) solver_wall else as.numeric(difftime(Sys.time(), t0, units = "secs"))
  write_json(c(list(
    run_id = run_id, data = syn$label, households = n, hours = hours,
    seed = if (is.null(profiles)) seed else NA,
    lambda = lambda, alpha = alpha, beta = beta, b_min_kW = b_min, signup = signup,
    battery = battery, solver = "HiGHS via R package highs",
    solver_version = if (synthetic) as.character(packageVersion("highs")) else highs_version,
    r_version = R.version.string, wall_time_s = wall, git_commit = git_head,
    spec = "vpp/SPEC.md v1.0.1 (frozen 2026-12-12)"
  ), price_info), file.path(out_dir, "run.json"), auto_unbox = TRUE, pretty = TRUE,
  digits = if (synthetic) 4 else I(17))

  cat("Wrote", out_dir, "\n")
  print(summary[, c("scenario", "total_cost", "export_kWh", "curtailed_kWh", "simultaneous_hours", "below_min_bid_hours")], row.names = FALSE)
  print(value[, c("coordination_value", "market_access_value", "total_value", "value_per_household_year", "signup_payback_years")], row.names = FALSE)
  cat("All T1–T3 and T11 pass:", all(tests$passed), "\n")
  if (!synthetic && !all(tests$passed)) stop("real-run feasibility check failed; see ", out_dir, "/tests.csv")
}

if (synthetic) {
  run_one()
} else {
  markets <- if (is.null(market)) names(price_markets) else market
  months <- if (month == "all") study_months else month
  for (m in markets) for (mo in months) run_one(m, mo)
}
