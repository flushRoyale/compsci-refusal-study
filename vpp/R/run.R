#!/usr/bin/env Rscript
# Run S1–S4 and write outputs in the SPEC §9 format to vpp/results/R/<run_id>/.
#
# Usage (from vpp/R/):
#   Rscript run.R --synthetic [--households 100] [--hours 168] [--seed 42] [--lambda 0]
#
# Only --synthetic exists for now; the NYISO price input is added once the data
# pipeline and the frozen SPEC v1.0 exist. Synthetic runs are labelled as such
# in every output file.

suppressPackageStartupMessages({ library(Matrix); library(highs); library(jsonlite) })
for (f in sort(list.files("R", pattern = "\\.R$", full.names = TRUE))) source(f)

args <- commandArgs(trailingOnly = TRUE)
opt <- function(name, default) {
  i <- match(paste0("--", name), args)
  if (is.na(i)) default else args[i + 1]
}
if (!("--synthetic" %in% args)) stop("only --synthetic runs are available until the NYISO pipeline exists")

n      <- as.integer(opt("households", 100))
hours  <- as.integer(opt("hours", 168))
seed   <- as.integer(opt("seed", 42))
lambda <- as.numeric(opt("lambda", 0))      # [decide] in SPEC; 0 = no peak charge
export_share <- as.numeric(opt("export-share", 1))   # q = share * p; [decide] in SPEC

if (is.na(n) || n < 1 || is.na(hours) || hours < 1 || is.na(seed))
  stop("--households and --hours must be positive integers and --seed an integer")
if (!is.finite(lambda) || lambda < 0) stop("--lambda must be a number >= 0")
if (!is.finite(export_share) || export_share < 0 || export_share > 1)
  stop("--export-share must be in [0, 1]")

# A unique folder per run, so two runs never write into the same place
run_id <- paste0(format(Sys.time(), "%Y%m%d-%H%M%S"), "_", sprintf("%04d", sample.int(9999, 1)), "_synthetic")
out_dir <- file.path("..", "results", "R", run_id)
if (dir.exists(out_dir) || !dir.create(out_dir, recursive = TRUE)) stop("could not create a new run folder: ", out_dir)

syn <- synthetic_inputs(n, hours, seed)
p <- syn$price; q <- export_share * p
# SPEC §3 defaults: E = 10 kWh, P = 5 kW, 95% / 95%, reserve 20%, e0 = 0.5 E
b <- battery_params(E = 10, P = 5, eta_c = 0.95, eta_d = 0.95, reserve = 0.2, e0 = 5, n = n)


t0 <- Sys.time()
sols <- lapply(c("S1", "S2", "S3", "S4"), function(id)
  run_scenario(id, syn$demand, syn$solar, p, q, b, lambda = lambda))
names(sols) <- c("S1", "S2", "S3", "S4")
wall <- as.numeric(difftime(Sys.time(), t0, units = "secs"))

summary <- do.call(rbind, lapply(sols, function(s) data.frame(
  scenario = s$scenario, strategy = NA, stress = NA,
  total_cost = s$total_cost, peak_kW = s$peak_kW, cvar95 = NA, worst_case = NA,
  data = syn$label)))
write.csv(summary, file.path(out_dir, "summary.csv"), row.names = FALSE)

# Hourly dispatch for the first 3 households of S3 and S4
disp <- do.call(rbind, lapply(c("S3", "S4"), function(id) {
  s <- sols[[id]]; k <- min(3, n)
  do.call(rbind, lapply(seq_len(k), function(h) data.frame(
    scenario = id, household = h, hour = seq_len(hours),
    demand = s$demand[h, ], solar = s$solar[h, ], charge = s$c[h, ], discharge = s$x[h, ],
    soc = s$e[h, ], grid_import = s$gp[h, ], grid_export = s$gm[h, ], price = p,
    data = syn$label)))
}))
write.csv(disp, file.path(out_dir, "dispatch.csv"), row.names = FALSE)

tests <- do.call(rbind, lapply(sols, function(s) data.frame(
  test_id = c("T1", "T2", "T3"), scenario = s$scenario,
  max_violation = c(check_energy_balance(s), check_battery_limits(s), check_terminal(s)))))
tests$passed <- tests$max_violation <= 1e-6
tests$detail <- sprintf("max violation %.2e; simultaneous charge+discharge hours: %d",
                        tests$max_violation,
                        vapply(tests$scenario, function(id) simultaneous_hours(sols[[id]]), integer(1)))
write.csv(tests, file.path(out_dir, "tests.csv"), row.names = FALSE)

commit <- tryCatch(system("git rev-parse --short HEAD", intern = TRUE), error = function(e) NA)
write_json(list(
  run_id = run_id, data = syn$label, households = n, hours = hours, seed = seed,
  lambda = lambda, export_share = export_share,
  battery = list(E = 10, P = 5, eta_c = 0.95, eta_d = 0.95, reserve = 0.2, e0 = 5),
  solver = "HiGHS via R package highs", solver_version = as.character(packageVersion("highs")),
  r_version = R.version.string, wall_time_s = wall, git_commit = commit,
  spec = "vpp/SPEC.md v0 (not frozen)"
), file.path(out_dir, "run.json"), auto_unbox = TRUE, pretty = TRUE)

cat("Wrote", out_dir, "\n")
print(summary[, c("scenario", "total_cost", "peak_kW")], row.names = FALSE)
cat("All T1–T3 pass:", all(tests$passed), "\n")
