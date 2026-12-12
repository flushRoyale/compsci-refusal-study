# Real day-ahead prices for the R model (handoff step 4). Reads the cleaned
# files in vpp/data/clean/ (schema: timestamp in UTC, zone, $/MWh, $/kWh),
# checks them hard, and maps each hour to the local clock so the synthetic
# demand and solar profiles follow local time. Prices are never shifted,
# clipped or edited; negative prices are kept.

MARKETS <- list(
  sf  = list(zone = "SLAP_PGSF-APND", tz = "America/Los_Angeles",
             source = "CAISO DAM LMP, PG&E San Francisco sub-LAP SLAP_PGSF-APND"),
  nyc = list(zone = "N.Y.C.", tz = "America/New_York",
             source = "NYISO DAM LBMP, zone J (N.Y.C.)")
)

market_info <- function(market) {
  if (length(market) != 1 || !(market %in% names(MARKETS)))
    stop("market must be one of: ", paste(names(MARKETS), collapse = ", "))
  MARKETS[[market]]
}

#' Local calendar month "YYYY-MM" -> c(first day, first day of next month).
month_bounds <- function(month) {
  if (length(month) != 1 || !grepl("^[0-9]{4}-[0-9]{2}$", month))
    stop("month must look like YYYY-MM, got: ", month)
  y <- as.integer(substr(month, 1, 4)); m <- as.integer(substr(month, 6, 7))
  if (m < 1 || m > 12) stop("month must look like YYYY-MM with 01-12, got: ", month)
  ny <- if (m == 12) y + 1 else y; nm <- if (m == 12) 1 else m + 1
  c(sprintf("%04d-%02d-01", y, m), sprintf("%04d-%02d-01", ny, nm))
}

#' Every UTC hour start between local midnight of start_local (included) and
#' local midnight of end_local (excluded). Clock changes give 23 or 25 hours.
expected_utc_hours <- function(market, start_local, end_local) {
  tz <- market_info(market)$tz
  s <- as.POSIXct(paste(start_local, "00:00:00"), tz = tz)
  e <- as.POSIXct(paste(end_local, "00:00:00"), tz = tz)
  if (is.na(s) || is.na(e) || e <= s) stop("bad local date range: ", start_local, " to ", end_local)
  h <- seq(from = as.numeric(s), to = as.numeric(e) - 1, by = 3600)
  as.POSIXct(h, origin = "1970-01-01", tz = "UTC")
}

sha256_file <- function(path) {
  out <- tryCatch(system2("shasum", c("-a", "256", shQuote(path)), stdout = TRUE),
                  error = function(e) NA_character_)
  hash <- sub("\\s.*$", "", out[1])
  if (is.na(hash) || !grepl("^[0-9a-f]{64}$", hash)) stop("could not compute SHA-256 of ", path)
  hash
}

#' Load and validate one clean price file. Fails loudly on any problem.
#' require_complete = FALSE only allows a partial range (used by tests).
load_prices <- function(path, market, start_local, end_local, require_complete = TRUE) {
  info <- market_info(market)
  if (!file.exists(path)) stop("price file not found: ", path)
  raw <- utils::read.csv(path, colClasses = "character", check.names = FALSE)
  need <- c("timestamp", "zone", "price_usd_per_mwh", "price_usd_per_kwh")
  miss <- setdiff(need, names(raw))
  if (length(miss)) stop("price file is missing column(s): ", paste(miss, collapse = ", "), " in ", path)
  if (nrow(raw) == 0) stop("price file has no rows: ", path)

  bad_zone <- unique(raw$zone[raw$zone != info$zone])
  if (length(bad_zone))
    stop(sprintf("wrong zone in %s: expected %s for market %s, found %s",
                 path, info$zone, market, paste(bad_zone, collapse = ", ")))

  ts <- as.POSIXct(raw$timestamp, format = "%Y-%m-%dT%H:%M:%SZ", tz = "UTC")
  if (anyNA(ts)) stop("unreadable timestamp(s) in ", path, ": ",
                      paste(head(raw$timestamp[is.na(ts)], 3), collapse = ", "))
  if (any(as.numeric(ts) %% 3600 != 0)) stop("timestamps must be on the hour in ", path)

  mwh <- suppressWarnings(as.numeric(raw$price_usd_per_mwh))
  kwh <- suppressWarnings(as.numeric(raw$price_usd_per_kwh))
  bad <- which(!is.finite(mwh) | !is.finite(kwh))
  if (length(bad)) stop("prices must be finite numbers; bad rows ", paste(head(bad, 5), collapse = ", "),
                        " in ", path)
  off <- which(abs(kwh - mwh / 1000) > 1e-12 + 1e-9 * abs(mwh / 1000))
  if (length(off)) stop("price_usd_per_kwh is not price_usd_per_mwh / 1000 in rows ",
                        paste(head(off, 5), collapse = ", "), " of ", path)

  dup <- which(duplicated(as.numeric(ts)))
  if (length(dup)) stop("duplicate hour(s) in ", path, ": ",
                        paste(format(ts[head(dup, 3)], "%Y-%m-%dT%H:%M:%SZ", tz = "UTC"), collapse = ", "))
  if (is.unsorted(as.numeric(ts), strictly = TRUE)) stop("hours are out of order in ", path)

  expected <- expected_utc_hours(market, start_local, end_local)
  outside <- which(!(as.numeric(ts) %in% as.numeric(expected)))
  if (length(outside)) stop("hour(s) outside the local range ", start_local, " to ", end_local, " in ", path, ": ",
                            paste(format(ts[head(outside, 3)], "%Y-%m-%dT%H:%M:%SZ", tz = "UTC"), collapse = ", "))
  missing <- expected[!(as.numeric(expected) %in% as.numeric(ts))]
  if (require_complete && length(missing))
    stop(length(missing), " missing hour(s) in ", path, ", first: ",
         format(missing[1], "%Y-%m-%dT%H:%M:%SZ", tz = "UTC"))

  data <- data.frame(
    timestamp_utc = ts,
    local_time = format(ts, "%Y-%m-%d %H:%M %Z", tz = info$tz),
    local_date = as.Date(format(ts, "%Y-%m-%d", tz = info$tz)),
    local_hour = as.integer(format(ts, "%H", tz = info$tz)),
    price_usd_per_mwh = mwh,
    price = kwh                        # $/kWh, used by the model
  )
  list(data = data, meta = list(
    market = market, zone = info$zone, tz = info$tz, source = info$source,
    file = path, sha256 = sha256_file(path),
    start_local = start_local, end_local = end_local,
    hours = nrow(data), negative_hours = sum(mwh < 0),
    min_usd_per_mwh = min(mwh), max_usd_per_mwh = max(mwh), mean_usd_per_mwh = mean(mwh),
    first_utc = format(ts[1], "%Y-%m-%dT%H:%M:%SZ", tz = "UTC"),
    last_utc = format(ts[length(ts)], "%Y-%m-%dT%H:%M:%SZ", tz = "UTC")))
}

#' Load the clean file for one market and local calendar month.
load_market_month <- function(market, month, data_dir = file.path("..", "data", "clean")) {
  info <- market_info(market)
  b <- month_bounds(month)
  path <- file.path(data_dir, paste0(month, "_", info$zone, ".csv"))
  p <- load_prices(path, market, b[1], b[2])
  p$meta$month <- month
  p
}

#' Model inputs for real prices: the price series as loaded, plus synthetic
#' demand and solar that follow the local clock hour and local day of each
#' price hour (SPEC §7: synthetic, labelled).
real_inputs <- function(p, n, seed) {
  lh <- p$data$local_hour
  day <- match(p$data$local_date, unique(p$data$local_date))
  H <- nrow(p$data)
  list(demand = synthetic_demand(n, H, seed, local_hour = lh),
       solar  = synthetic_solar(n, H, seed, local_hour = lh, day = day),
       price  = p$data$price,
       label  = sprintf("real prices (%s), synthetic demand and solar", p$meta$source))
}
