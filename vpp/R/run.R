#!/usr/bin/env Rscript
# Run S1–S4 and S4n and write outputs in the SPEC v1.0 §9 format to vpp/results/R/<run_id>/.
#
# Usage (from vpp/R/):
#   Rscript run.R --synthetic [--households 100] [--hours 168] [--seed 42] [--lambda 0]
#                 [--alpha 0] [--beta 0] [--b-min 100] [--signup 500]
#
# Only --synthetic exists for now; the real-price input (--market sf/nyc --month)
# is the next step (handoff step 4). Synthetic runs are labelled as such
# in every output file.

suppressPackageStartupMessages({ library(Matrix); library(highs); library(jsonlite) })
for (f in sort(list.files("R", pattern = "\\.R$", full.names = TRUE))) source(f)

args <- commandArgs(trailingOnly = TRUE)
opt <- function(name, default) {
  i <- match(paste0("--", name), args)
  if (is.na(i)) default else args[i + 1]
}
if (!("--synthetic" %in% args)) stop("only --synthetic runs are available until the real-price input exists")

n      <- as.integer(opt("households", 100))
hours  <- as.integer(opt("hours", 168))
seed   <- as.integer(opt("seed", 42))
lambda <- as.numeric(opt("lambda", 0))      # SPEC v1.0: 0 in headline runs
alpha  <- as.numeric(opt("alpha", 0))       # household share of wholesale export price
beta   <- as.numeric(opt("beta", 0))        # share of VPP value passed to households
b_min  <- as.numeric(opt("b-min", 100))     # minimum bid, kW [verify]
signup <- as.numeric(opt("signup", 500))    # one-time sign-up payment, $ [verify]

if (is.na(n) || n < 1 || is.na(hours) || hours < 1 || is.na(seed))
  stop("--households and --hours must be positive integers and --seed an integer")
if (!is.finite(lambda) || lambda < 0) stop("--lambda must be a number >= 0")
if (!is.finite(alpha) || alpha < 0 || alpha > 1) stop("--alpha must be in [0, 1]")
if (!is.finite(beta) || beta < 0 || beta > 1) stop("--beta must be in [0, 1]")
if (!is.finite(b_min) || b_min < 0) stop("--b-min must be a number >= 0")
if (!is.finite(signup) || signup < 0) stop("--signup must be a number >= 0")

# A unique folder per run, so two runs never write into the same place
run_id <- paste0(format(Sys.time(), "%Y%m%d-%H%M%S"), "_", sprintf("%04d", sample.int(9999, 1)), "_synthetic")
out_dir <- file.path("..", "results", "R", run_id)
if (dir.exists(out_dir) || !dir.create(out_dir, recursive = TRUE)) stop("could not create a new run folder: ", out_dir)

syn <- synthetic_inputs(n, hours, seed)
p <- syn$price
# SPEC §3 defaults: E = 10 kWh, P = 5 kW, 95% / 95%, reserve 20%, e0 = 0.5 E
b <- battery_params(E = 10, P = 5, eta_c = 0.95, eta_d = 0.95, reserve = 0.2, e0 = 5, n = n)


t0 <- Sys.time()
ids <- c("S1", "S2", "S3", "S4", "S4n")
sols <- lapply(ids, function(id)
  run_scenario(id, syn$demand, syn$solar, p, b, lambda = lambda, alpha = alpha, b_min = b_min))
names(sols) <- ids
wall <- as.numeric(difftime(Sys.time(), t0, units = "secs"))

summary <- do.call(rbind, lapply(sols, function(s) data.frame(
  scenario = s$scenario, strategy = NA, stress = NA,
  total_cost = s$total_cost, energy_cost = s$energy_cost, peak_cost = s$peak_cost,
  peak_kW = s$peak_kW, export_kWh = s$export_kWh, curtailed_kWh = s$curtailed_kWh,
  simultaneous_hours = simultaneous_hours(s),
  below_min_bid_hours = if (s$scenario %in% c("S4", "S4n")) below_min_bid_hours(s, b_min) else NA,
  cvar95 = NA, worst_case = NA, data = syn$label)))
write.csv(summary, file.path(out_dir, "summary.csv"), row.names = FALSE)

value <- vpp_value(sols$S3$total_cost, sols$S4n$total_cost, sols$S4$total_cost,
                   n = n, hours = hours, beta = beta, signup = signup)
value <- cbind(value[, 1:2], alpha = alpha, value[, -(1:2)], data = syn$label)
write.csv(value, file.path(out_dir, "value.csv"), row.names = FALSE)

# Hourly dispatch for the first 3 households of S3 and S4
disp <- do.call(rbind, lapply(c("S3", "S4", "S4n"), function(id) {
  s <- sols[[id]]; k <- min(3, n)
  do.call(rbind, lapply(seq_len(k), function(h) data.frame(
    scenario = id, household = h, hour = seq_len(hours),
    demand = s$demand[h, ], solar = s$solar[h, ], charge = s$c[h, ], discharge = s$x[h, ],
    soc = s$e[h, ], grid_import = s$gp[h, ], grid_export = s$gm[h, ], curtailed = s$u[h, ],
    price = p, export_price = s$export_price,
    data = syn$label)))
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

commit <- tryCatch(system("git rev-parse --short HEAD", intern = TRUE), error = function(e) NA)
write_json(list(
  run_id = run_id, data = syn$label, households = n, hours = hours, seed = seed,
  lambda = lambda, alpha = alpha, beta = beta, b_min_kW = b_min, signup = signup,
  battery = list(E = 10, P = 5, eta_c = 0.95, eta_d = 0.95, reserve = 0.2, e0 = 5),
  solver = "HiGHS via R package highs", solver_version = as.character(packageVersion("highs")),
  r_version = R.version.string, wall_time_s = wall, git_commit = commit,
  spec = "vpp/SPEC.md v1.0 (frozen 2026-12-12)"
), file.path(out_dir, "run.json"), auto_unbox = TRUE, pretty = TRUE)

cat("Wrote", out_dir, "\n")
print(summary[, c("scenario", "total_cost", "export_kWh", "curtailed_kWh", "simultaneous_hours", "below_min_bid_hours")], row.names = FALSE)
print(value[, c("coordination_value", "market_access_value", "total_value", "value_per_household_year", "signup_payback_years")], row.names = FALSE)
cat("All T1–T3 and T11 pass:", all(tests$passed), "\n")
