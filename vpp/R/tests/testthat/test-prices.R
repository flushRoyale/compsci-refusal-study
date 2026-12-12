# One measured interval is represented by one UTC row. The fixture dates,
# offsets, month lengths and conversions below are hand-specified test inputs.
fixture_month <- function(start = "2026-04-01 07:00:00", hours = 30L * 24L,
                          zone = "SLAP_PGSF-APND") {
  utc <- as.POSIXct(start, tz = "UTC") + 3600 * (seq_len(hours) - 1)
  data.frame(timestamp = format(utc, "%Y-%m-%dT%H:%M:%SZ", tz = "UTC"), zone = zone,
             price_usd_per_mwh = rep_len(c(-25, 0, 50), hours),
             price_usd_per_kwh = rep_len(c(-0.025, 0, 0.05), hours))
}

put_fixture <- function(rows, market = "sf", month = "2026-04", folder = tempfile()) {
  dir.create(folder, recursive = TRUE, showWarnings = FALSE)
  zone <- if (market == "sf") "SLAP_PGSF-APND" else "N.Y.C."
  write.csv(rows, file.path(folder, paste0(month, "_", zone, ".csv")), row.names = FALSE)
  folder
}

test_that("both markets start at local midnight and retain every signed price", {
  for (market in c("sf", "nyc")) {
    sf <- market == "sf"
    rows <- fixture_month(if (sf) "2026-04-01 07:00:00" else "2026-04-01 04:00:00",
                          zone = if (sf) "SLAP_PGSF-APND" else "N.Y.C.")
    x <- load_prices(market, "2026-04", put_fixture(rows, market))
    expect_identical(x$timestamp, rows$timestamp)
    expect_identical(x$local_hour, rep(0:23, 30))
    expect_equal(as.character(x$local_date[c(1, 720)]), c("2026-04-01", "2026-04-30"))
    expect_identical(x$price_usd_per_kwh, rows$price_usd_per_kwh)
  }
})

test_that("missing, duplicate, out-of-order and out-of-month UTC hours are rejected", {
  rows <- fixture_month()
  read_sf <- function(x) load_prices("sf", "2026-04", put_fixture(x))
  expect_error(read_sf(rows[-15, ]), "missing|gap")
  expect_error(read_sf(rows[c(1, seq_len(nrow(rows))), ]), "duplicate")
  expect_error(read_sf(rows[c(2, 1, 3:nrow(rows)), ]), "sort|order")
  expect_error(read_sf(fixture_month("2026-04-01 08:00:00")), "month|midnight")
  rows$timestamp[2] <- "2026-04-01T08:00:00"
  expect_error(read_sf(rows), "UTC|timestamp")
})

test_that("both prices must be finite, agree in units, and belong to the named zone", {
  bad <- function(column, value) {
    x <- fixture_month()
    x[2, column] <- value
    load_prices("sf", "2026-04", put_fixture(x))
  }
  expect_error(bad("price_usd_per_mwh", NA_real_), "finite")
  expect_error(bad("price_usd_per_kwh", Inf), "finite")
  expect_error(bad("price_usd_per_kwh", 50), "1000|1000-fold")
  expect_error(bad("zone", "N.Y.C."), "zone")
  expect_error(load_prices("sf", "2026-04", put_fixture(fixture_month()[, -4])), "price_usd_per_kwh")
})

test_that("local month boundaries handle the missing and repeated clock hours", {
  # In both US markets, March 8 skips 02 and November 1 repeats 01 in 2026.
  for (sf in c(TRUE, FALSE)) {
    market <- if (sf) "sf" else "nyc"
    zone <- if (sf) "SLAP_PGSF-APND" else "N.Y.C."
    mar <- fixture_month(if (sf) "2026-03-01 08:00:00" else "2026-03-01 05:00:00",
                         31L * 24L - 1L, zone)
    nov <- fixture_month(if (sf) "2026-11-01 07:00:00" else "2026-11-01 04:00:00",
                         30L * 24L + 1L, zone)
    spring <- load_prices(market, "2026-03", put_fixture(mar, market, "2026-03"))
    fall <- load_prices(market, "2026-11", put_fixture(nov, market, "2026-11"))
    expect_identical(spring$local_hour[spring$local_date == "2026-03-08"], c(0:1, 3:23))
    expect_identical(fall$local_hour[fall$local_date == "2026-11-01"], c(0:1, 1:23))
  }
})

test_that("profile shapes and shared daily clouds follow wall time across the fall transition", {
  rows <- fixture_month("2026-11-01 07:00:00", 30L * 24L + 1L)
  x <- load_prices("sf", "2026-11", put_fixture(rows, "sf", "2026-11"))
  h <- x$local_hour
  solar <- synthetic_solar(1, nrow(x), 7, local_hour = h, local_date = x$local_date)[1, ]
  demand <- synthetic_demand(1, nrow(x), 7, local_hour = h)[1, ]
  expect_true(all(solar[h < 6 | h > 18] == 0))
  peak_hours <- tapply(seq_along(h), x$local_date, function(i) h[i[which.max(solar[i])]])
  expect_true(all(peak_hours == 12))
  # 09:00 and 15:00 have equal solar sine and the same local day's cloud factor.
  expect_equal(solar[h == 9], solar[h == 15])
  # Remove the known seeded lognormal draws to check the base demand peak.
  set.seed(7)
  scale <- exp(rnorm(1, 0, 0.25))
  shape <- demand / (scale * exp(rnorm(nrow(x), 0, 0.15)))
  demand_peaks <- tapply(seq_along(h), x$local_date, function(i) h[i[which.max(shape[i])]])
  expect_true(all(demand_peaks == 19))
})

test_that("real CLI reads a complete month, labels and checks every scenario, and repeats exactly", {
  # Exercise the public script and its default data layout in an isolated project tree.
  root <- tempfile()
  r_dir <- file.path(root, "vpp", "R")
  dir.create(r_dir, recursive = TRUE)
  file.copy(c("../../run.R", "../../R"), r_dir, recursive = TRUE)
  clean <- file.path(root, "vpp", "data", "clean")
  rows <- fixture_month()
  # Real cleaner CSVs carry round-trip decimals that write.csv can shorten.
  rows$price_usd_per_mwh <- rep_len(c(-11.9417, 0, 26.75099), nrow(rows))
  rows$price_usd_per_kwh <- rep_len(c("-0.011941700000000001", "0", "0.026750990000000002"), nrow(rows))
  put_fixture(rows, folder = clean)
  # Reference the source decimal tokens with an independent decimal parser.
  expected_price <- jsonlite::fromJSON(paste0("[", paste(rows$price_usd_per_kwh, collapse = ","), "]"))
  loaded <- load_prices("sf", "2026-04", clean)
  expect_identical(loaded$price_usd_per_kwh, expected_price)
  previous_dir <- setwd(r_dir)
  on.exit(setwd(previous_dir))
  run <- function(args) suppressWarnings(system2(file.path(R.home("bin"), "Rscript"),
    c("--vanilla", "run.R", args), stdout = TRUE, stderr = TRUE))
  flags <- c("--market", "sf", "--month", "2026-04", "--households", "1", "--b-min", "0",
             "--e", "4", "--p", "1")
  for (i in 1:2) {
    msg <- run(flags)
    expect_null(attr(msg, "status"), info = paste(tail(msg, 3), collapse = "\n"))
    if (!is.null(attr(msg, "status"))) break
  }
  folders <- list.dirs("../results/R", recursive = FALSE)
  expect_length(folders, 2)
  if (length(folders) == 2) {
    label <- "real prices (CAISO SLAP_PGSF-APND / NYISO N.Y.C.), synthetic demand and solar"
    read_out <- function(name) read.csv(file.path(folders[1], name))
    meta <- jsonlite::read_json(file.path(folders[1], "run.json"), simplifyVector = TRUE)
    expect_identical(meta$data, label)
    expect_equal(c(meta$hours, meta$negative_price_hours), c(720, 240))
    expect_identical(c(meta$min_price_usd_per_kwh, meta$max_price_usd_per_kwh), range(expected_price))
    expect_equal(c(meta$battery$E, meta$battery$P, meta$battery$e0), c(4, 1, 2))
    expect_equal(meta$market, "sf")
    expect_equal(meta$month, "2026-04")
    expect_identical(meta$price_sha256, digest::digest(file = file.path(root, meta$price_file), algo = "sha256"))
    for (name in c("summary.csv", "value.csv", "tests.csv", "dispatch.csv"))
      expect_identical(unique(read_out(name)$data), label)
    checks <- read_out("tests.csv")
    expect_true(all(checks$passed))
    expected <- expand.grid(test_id = c("T1", "T2", "T3", "T11"),
                            scenario = c("S1", "S2", "S3", "S4", "S4n"))
    expect_identical(sort(paste(checks$test_id, checks$scenario)),
                     sort(paste(expected$test_id, expected$scenario)))
    dispatch <- subset(read_out("dispatch.csv"), scenario == "S4")
    expect_identical(dispatch$timestamp, rows$timestamp)
    dispatch_text <- read.csv(file.path(folders[1], "dispatch.csv"), colClasses = "character")
    expect_identical(dispatch_text$price[dispatch_text$scenario == "S4"], rows$price_usd_per_kwh)
    for (name in c("summary.csv", "value.csv"))
      expect_identical(readLines(file.path(folders[1], name)), readLines(file.path(folders[2], name)))
  }
  for (args in list(c("--market", "sf", "--month", "2026-05"),
                    c("--market", "foo", "--month", "all"), c(flags, "--hours", "24"),
                    c(flags, "--synthetic"))) {
    expect_false(is.null(attr(run(args), "status")))
  }
})
