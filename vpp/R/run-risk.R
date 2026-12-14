#!/usr/bin/env Rscript
script <- sub("^--file=", "", grep("^--file=", commandArgs(FALSE), value = TRUE)[1])
setwd(dirname(normalizePath(script)))
sources <- sort(list.files("R", pattern = "\\.R$", full.names = TRUE))
for (file in sources) source(file)

args <- commandArgs(trailingOnly = TRUE)
if (!length(args) %in% 3:4) stop("usage: Rscript run-risk.R MARKET MONTH OUTPUT_DIR [PROFILES]")
market <- args[1]
month <- args[2]
out <- args[3]
# Optional shared household profiles (folder in vpp/data/synthetic/, decision Dec 14).
profiles <- if (length(args) == 4L) args[4] else NULL
if (!is.null(profiles) && !grepl("^[A-Za-z0-9._-]+$", profiles))
  stop("PROFILES must be a folder name in vpp/data/synthetic/")
if (file.exists(out)) stop("output directory already exists: ", out)

prices <- load_prices(market, month)
n <- 100
seed <- 42
hours <- nrow(prices)
if (is.null(profiles)) {
  demand <- synthetic_demand(n, hours, seed, local_hour = prices$local_hour)
  solar <- synthetic_solar(n, hours, seed, local_hour = prices$local_hour,
                           local_date = prices$local_date)
  profile_info <- list()
} else {
  shared <- load_profiles(file.path("..", "data", "synthetic", profiles), market, month,
                          prices$timestamp, n)
  demand <- shared$demand
  solar <- shared$solar
  seed <- NA
  profile_info <- list(profiles = profiles, profile_file = shared$file, profile_sha256 = shared$sha256)
}
realized <- prices$price_usd_per_kwh
multipliers <- c(1, 2, 5, 10)
reserves <- c(R1 = 0.2, R2 = 0.4)

plans <- lapply(names(reserves), function(strategy) {
  battery <- battery_params(10, 5, 0.95, 0.95, reserves[[strategy]], 5, n)
  plan <- do.call(rbind, plan_risk_schedule(prices, demand, solar, battery))
  transform(plan, strategy = strategy)
})
stopifnot(identical(plans[[1]]$row, plans[[2]]$row))
scored <- plans[[1]]$row
positive <- scored[realized[scored] > 0]
spikes <- head(positive[order(-realized[positive], positive)], 5)
hourly <- do.call(rbind, plans)
hourly$timestamp_utc <- prices$timestamp[hourly$row]
hourly$forecast_timestamp_utc <- prices$timestamp[hourly$forecast_row]
hourly$date <- prices$local_date[hourly$row]
hourly$realized_price <- realized[hourly$row]
hourly$spike <- hourly$row %in% spikes
hourly$cost_usd <- settle_schedule(hourly$net_import, hourly$realized_price)
hourly$spike_exposure_usd <- hourly$cost_usd * hourly$spike

daily <- aggregate(cbind(cost_usd, spike_exposure_usd) ~ strategy + date, hourly, sum)
daily <- do.call(rbind, lapply(multipliers, function(k) {
  transform(daily, multiplier = k, cost_usd = cost_usd + (k - 1) * spike_exposure_usd)
}))
metrics <- do.call(rbind, lapply(split(daily, list(daily$strategy, daily$multiplier)), function(rows) {
  data.frame(strategy = rows$strategy[1], multiplier = rows$multiplier[1],
             days = nrow(rows), mean_daily_cost_usd = mean(rows$cost_usd),
             worst_day_cost_usd = max(rows$cost_usd))
}))

dir.create(out, recursive = TRUE)
stopifnot(dir.exists(out))
write.csv(hourly, file.path(out, "hourly.csv"), row.names = FALSE)
write.csv(daily, file.path(out, "daily.csv"), row.names = FALSE)
write.csv(metrics, file.path(out, "summary.csv"), row.names = FALSE)
files <- c("run-risk.R", sources)
jsonlite::write_json(list(market = market, month = month, spec = "v1.0.1",
  households = n, seed = seed, reserve = as.list(reserves), spike_multipliers = multipliers,
  spike_rows = spikes, price_file = attr(prices, "filename"), price_sha256 = attr(prices, "sha256"),
  code_sha256 = as.list(setNames(vapply(files, digest::digest, character(1),
                                   algo = "sha256", file = TRUE), files)), profile_info = profile_info),
  file.path(out, "run.json"), auto_unbox = TRUE, pretty = TRUE)
print(metrics, row.names = FALSE)
