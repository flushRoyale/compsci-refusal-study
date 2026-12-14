# Shared household profiles for T7 (decision Dec 14: R reads the shared files,
# so both builds solve the same problem). Format: one gzip CSV per market-month,
# columns timestamp (UTC hour start), household (0..N-1), demand_kwh, solar_kwh.

profile_file_markets <- c(sf = "SF", nyc = "NYC")

load_profiles <- function(dir, market, month, timestamps, n) {
  filename <- paste0(profile_file_markets[[market]], "_", month, ".csv.gz")
  path <- file.path(dir, filename)
  fail <- function(...) stop(filename, ": ", ..., call. = FALSE)
  if (!file.exists(path)) fail("missing profile file in ", dir)

  rows <- read.csv(gzfile(path), colClasses = c("character", "integer", "numeric", "numeric"),
                   check.names = FALSE)
  required <- c("timestamp", "household", "demand_kwh", "solar_kwh")
  if (!identical(names(rows), required)) fail("columns must be ", paste(required, collapse = ", "))
  if (anyNA(rows)) fail("missing values")
  if (any(rows$demand_kwh < 0) || any(rows$solar_kwh < 0)) fail("demand and solar must be >= 0")

  ids <- sort(unique(rows$household))
  if (!identical(ids, seq.int(0L, n - 1L)))
    fail("households must be 0..", n - 1, " (file has ", length(ids), "; set --households to match)")
  hours <- length(timestamps)
  if (nrow(rows) != n * hours) fail("expected ", n * hours, " rows (", n, " households x ", hours,
                                    " price hours), found ", nrow(rows))
  col <- match(rows$timestamp, timestamps)
  if (anyNA(col)) fail("timestamp not in the price file: ", rows$timestamp[which(is.na(col))[1]])
  if (anyDuplicated(cbind(rows$household, col))) fail("duplicate household-hour")

  demand <- solar <- matrix(NA_real_, n, hours)
  demand[cbind(rows$household + 1L, col)] <- rows$demand_kwh
  solar[cbind(rows$household + 1L, col)] <- rows$solar_kwh
  if (anyNA(demand) || anyNA(solar)) fail("not every household-hour is present")

  list(demand = demand, solar = solar,
       label = paste0("real prices (CAISO SLAP_PGSF-APND / NYISO N.Y.C.), shared synthetic ",
                      "demand and solar (", basename(normalizePath(dir)), ")"),
       file = filename, sha256 = digest::digest(path, algo = "sha256", file = TRUE))
}
