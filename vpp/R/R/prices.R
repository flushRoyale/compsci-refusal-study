# Day-ahead wholesale prices, in the clean schema documented in vpp/data/README.md.
price_markets <- list(
  sf  = list(zone = "SLAP_PGSF-APND", tz = "America/Los_Angeles"),
  nyc = list(zone = "N.Y.C.", tz = "America/New_York")
)
study_months <- paste0("2026-", c("04", "06", "07", "08", "10"))
real_price_label <- "real prices (CAISO SLAP_PGSF-APND / NYISO N.Y.C.), synthetic demand and solar"

load_prices <- function(market, month, clean_dir = "../data/clean") {
  if (!market %in% names(price_markets)) stop("market must be sf or nyc")
  if (!grepl("^[0-9]{4}-(0[1-9]|1[0-2])$", month)) stop("month must be YYYY-MM")
  site <- price_markets[[market]]
  filename <- paste0(month, "_", site$zone, ".csv")
  path <- file.path(clean_dir, filename)
  fail <- function(...) stop(filename, ": ", ..., call. = FALSE)
  if (!file.exists(path)) fail("missing price file in ", clean_dir)

  # Hash the same bytes we parse, including original decimal and line endings.
  bytes <- readBin(path, what = "raw", n = file.size(path))
  rows <- read.csv(text = rawToChar(bytes), colClasses = "character", check.names = FALSE,
                   row.names = NULL, fill = FALSE)
  required <- c("timestamp", "zone", "price_usd_per_mwh", "price_usd_per_kwh")
  missing <- setdiff(required, names(rows))
  if (length(missing)) fail("missing column(s): ", paste(missing, collapse = ", "))
  if (anyDuplicated(names(rows))) fail("duplicate column names")
  if (anyNA(rows$zone) || any(rows$zone != site$zone)) fail("zone must be ", site$zone)

  ts <- rows$timestamp
  if (anyNA(ts) || any(!grepl("^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:00:00Z$", ts)))
    fail("timestamp must be an hourly UTC interval start, YYYY-MM-DDTHH:00:00Z")
  duplicate <- anyDuplicated(ts)
  if (duplicate) fail("duplicate UTC hour ", ts[duplicate])
  if (is.unsorted(ts)) fail("UTC timestamps must be sorted in increasing order")

  # Bound the month by two local civil midnights. Enumerating elapsed HOURS
  # between them handles the skipped spring hour and both fall-back intervals.
  dates <- seq(as.Date(paste0(month, "-01")), by = "month", length.out = 2)
  bounds <- as.POSIXct(paste(dates, "00:00:00"), tz = site$tz)
  utc <- seq(bounds[1], bounds[2] - 3600, by = "hour")
  expected <- format(utc, "%Y-%m-%dT%H:%M:%SZ", tz = "UTC")
  if (!identical(ts, expected)) {
    absent <- setdiff(expected, ts)
    extra <- setdiff(ts, expected)
    fail("incomplete or incorrect local month: expected ", length(expected), " hours, got ",
         length(ts), if (length(absent)) paste0("; first missing hour ", absent[1]),
         if (length(extra)) paste0("; first unexpected hour ", extra[1]))
  }
  attr(rows, "price_text") <- rows$price_usd_per_kwh
  for (column in c("price_usd_per_mwh", "price_usd_per_kwh")) {
    # Preserve all significant digits. On this R build as.numeric() can round
    # a long decimal to the adjacent double. The JSON reader uses strtod.
    tokens <- trimws(rows[[column]])
    bad <- which(is.na(tokens) | !grepl("^[+-]?([0-9]+([.][0-9]*)?|[.][0-9]+)([eE][+-]?[0-9]+)?$", tokens))
    if (length(bad)) fail(column, " must be a finite decimal at ", ts[bad[1]])
    # Normalize alternative CSV decimal spellings to JSON numeric syntax.
    tokens <- sub("^[+]", "", tokens)
    tokens <- sub("^(-?)0+([0-9])", "\\1\\2", tokens)
    tokens <- sub("^(-?)[.]", "\\10.", tokens)
    tokens <- sub("[.]([eE]|$)", ".0\\1", tokens)
    rows[[column]] <- tryCatch(as.double(jsonlite::fromJSON(paste0("[", paste(tokens, collapse = ","), "]"))),
                              error = function(e) fail(column, " must contain finite numbers: ", conditionMessage(e)))
    bad <- which(!is.finite(rows[[column]]))
    if (length(bad)) fail(column, " must be finite at ", ts[bad[1]])
  }
  converted <- rows$price_usd_per_mwh / 1000
  # Permit only floating-point representation error at the scale of the price.
  bad <- which(abs(rows$price_usd_per_kwh - converted) > 4 * .Machine$double.eps * abs(converted))
  if (length(bad)) fail("price_usd_per_kwh must equal price_usd_per_mwh / 1000 at ", ts[bad[1]])
  rows$local_hour <- as.integer(format(utc, "%H", tz = site$tz))
  rows$local_date <- as.Date(utc, tz = site$tz)
  attr(rows, "filename") <- filename
  attr(rows, "sha256") <- digest::digest(bytes, algo = "sha256", serialize = FALSE)
  rows
}
