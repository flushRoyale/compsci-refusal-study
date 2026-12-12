# Real-price input (handoff step 4): loader checks, local-time alignment and
# reproducibility. Fixtures are small hand-built CSVs written to a temp folder;
# expected values are worked out by hand in the comments.

# A clean file in the vpp/data/clean schema for one local calendar day,
# built by hand: San Francisco midnight on 2026-04-01 is 07:00 UTC (PDT = UTC-7),
# New York midnight is 04:00 UTC (EDT = UTC-4).
fixture_rows <- function(first_utc, zone, mwh) {
  ts <- seq(as.POSIXct(first_utc, tz = "UTC"), by = 3600, length.out = length(mwh))
  data.frame(timestamp = format(ts, "%Y-%m-%dT%H:%M:%SZ", tz = "UTC"),
             zone = zone, price_usd_per_mwh = mwh, price_usd_per_kwh = mwh / 1000)
}
write_fixture <- function(df) {
  f <- tempfile(fileext = ".csv")
  write.csv(df, f, row.names = FALSE)
  f
}
day_mwh <- c(30, 28, 27, 26, 26, 27, 30, 35, 20, 5, -10, -25,
             -30, -20, 0, 10, 25, 45, 80, 120, 90, 60, 45, 35)   # 24 hours, includes negatives
sf_day  <- function() fixture_rows("2026-04-01 07:00:00", "SLAP_PGSF-APND", day_mwh)
nyc_day <- function() fixture_rows("2026-04-01 04:00:00", "N.Y.C.", day_mwh)

test_that("a correct SF file loads, keeps negative prices and maps UTC to local hours", {
  p <- load_prices(write_fixture(sf_day()), "sf", start_local = "2026-04-01", end_local = "2026-04-02")
  expect_equal(nrow(p$data), 24)
  expect_equal(p$data$price, day_mwh / 1000)              # $/kWh, negatives unchanged
  expect_equal(p$data$local_hour, 0:23)                   # 07:00Z is 00:00 in San Francisco
  expect_equal(p$meta$negative_hours, 4)                  # -10, -25, -30, -20
  expect_equal(p$meta$min_usd_per_mwh, -30)
  expect_equal(p$meta$max_usd_per_mwh, 120)
})

test_that("NYC timestamps map to New York local hours", {
  p <- load_prices(write_fixture(nyc_day()), "nyc", start_local = "2026-04-01", end_local = "2026-04-02")
  expect_equal(p$data$local_hour, 0:23)                   # 04:00Z is 00:00 in New York
  expect_equal(as.character(p$data$local_date[1]), "2026-04-01")
})

test_that("a missing hour is rejected", {
  expect_error(load_prices(write_fixture(sf_day()[-5, ]), "sf", "2026-04-01", "2026-04-02"),
               "missing")
})

test_that("a duplicated hour is rejected", {
  d <- sf_day(); d <- rbind(d[1:10, ], d[10, ], d[11:24, ])
  expect_error(load_prices(write_fixture(d), "sf", "2026-04-01", "2026-04-02"), "duplicate")
})

test_that("an hour outside the local month is rejected", {
  d <- rbind(sf_day(), fixture_rows("2026-04-02 07:00:00", "SLAP_PGSF-APND", 40))
  expect_error(load_prices(write_fixture(d), "sf", "2026-04-01", "2026-04-02"), "outside")
})

test_that("unsorted hours are rejected", {
  d <- sf_day()[c(2, 1, 3:24), ]
  expect_error(load_prices(write_fixture(d), "sf", "2026-04-01", "2026-04-02"), "order")
})

test_that("an NA or non-numeric price is rejected", {
  d <- sf_day(); d$price_usd_per_mwh[3] <- NA
  expect_error(load_prices(write_fixture(d), "sf", "2026-04-01", "2026-04-02"), "finite")
  d <- sf_day(); d$price_usd_per_kwh <- as.character(d$price_usd_per_kwh); d$price_usd_per_kwh[4] <- "n/a"
  expect_error(load_prices(write_fixture(d), "sf", "2026-04-01", "2026-04-02"), "finite")
})

test_that("a file for the wrong zone is rejected", {
  expect_error(load_prices(write_fixture(nyc_day()), "sf", "2026-04-01", "2026-04-02"), "zone")
})

test_that("$/kWh that is not $/MWh / 1000 is rejected", {
  d <- sf_day(); d$price_usd_per_kwh[7] <- d$price_usd_per_mwh[7]   # forgot to divide
  expect_error(load_prices(write_fixture(d), "sf", "2026-04-01", "2026-04-02"), "1000")
})

test_that("a missing column is rejected", {
  expect_error(load_prices(write_fixture(sf_day()[, -4]), "sf", "2026-04-01", "2026-04-02"), "column")
})

test_that("local month bounds handle a clock change (Nov 1 2026, NYC falls back)", {
  # Hand check: Nov 1 2026 in New York has 25 hours (01:00 happens twice).
  # Local midnight Nov 1 = 04:00Z (EDT); local midnight Nov 2 = 05:00Z (EST).
  h <- expected_utc_hours("nyc", "2026-11-01", "2026-11-02")
  expect_equal(length(h), 25)
  expect_equal(format(h[1], "%H:%M", tz = "UTC"), "04:00")
  # Spring forward, Mar 8 2026 in San Francisco: 23 hours
  expect_equal(length(expected_utc_hours("sf", "2026-03-08", "2026-03-09")), 23)
})

test_that("month_bounds gives the local calendar month", {
  expect_equal(month_bounds("2026-04"), c("2026-04-01", "2026-05-01"))
  expect_equal(month_bounds("2026-12"), c("2026-12-01", "2027-01-01"))
  expect_error(month_bounds("2026-4"), "YYYY-MM")
})

# ---------------------------------------------------------------------------
# Local-time alignment: synthetic profiles follow the local clock hour of each
# price, not the row index. Hand check with the SF fixture shifted to start at
# local 06:00 (13:00Z): solar must be 0 in the first row (06:00, sin(0) = 0)
# and at local 19:00..23:00; its peak must be at local 12:00.
# ---------------------------------------------------------------------------
test_that("synthetic solar and demand follow the local clock hour of real prices", {
  d <- fixture_rows("2026-04-01 13:00:00", "SLAP_PGSF-APND", rep(30, 24))
  p <- load_prices(write_fixture(d), "sf", start_local = "2026-04-01", end_local = "2026-04-03",
                   require_complete = FALSE)
  expect_equal(p$data$local_hour[1], 6)
  inp <- real_inputs(p, n = 3, seed = 5)
  lh <- p$data$local_hour
  expect_true(all(inp$solar[, lh %in% c(0:5, 19:23)] == 0))
  expect_true(all(inp$solar[, lh == 6] == 0))
  peak_hour <- lh[apply(inp$solar, 1, which.max)]
  expect_true(all(peak_hour == 12))
  # demand shape peaks at local 19:00 (noise is +-15%, shape ratio 19:00 vs 03:00 is ~3.6)
  expect_true(all(inp$demand[, lh == 19] > inp$demand[, lh == 3]))
  expect_match(inp$label, "real prices")
  expect_match(inp$label, "synthetic demand and solar")
})

test_that("synthetic-only inputs are unchanged by the alignment option", {
  # With local_hour = (index - 1) %% 24 and days = index %/% 24 + 1, the new
  # arguments reproduce the old generator exactly.
  a <- synthetic_inputs(n = 3, hours = 50, seed = 9)
  h <- (seq_len(50) - 1) %% 24; dd <- (seq_len(50) - 1) %/% 24 + 1
  expect_identical(synthetic_demand(3, 50, 9, local_hour = h), a$demand)
  expect_identical(synthetic_solar(3, 50, 9, local_hour = h, day = dd), a$solar)
})

# ---------------------------------------------------------------------------
# T10 (reproducibility, small version): the same real inputs give identical
# scenario results twice.
# ---------------------------------------------------------------------------
test_that("T10: two runs on the same real inputs give identical results", {
  p <- load_prices(write_fixture(sf_day()), "sf", "2026-04-01", "2026-04-02")
  b <- battery_params(E = 10, P = 5, eta_c = 0.95, eta_d = 0.95, reserve = 0.2, e0 = 5, n = 3)
  one <- function() {
    inp <- real_inputs(p, n = 3, seed = 42)
    vapply(c("S1", "S2", "S3", "S4", "S4n"), function(id)
      run_scenario(id, inp$demand, inp$solar, inp$price, b, b_min = 0)$total_cost, numeric(1))
  }
  expect_identical(one(), one())
})

test_that("the real clean files exist and pass the loader", {
  data_dir <- file.path("..", "..", "..", "data", "clean")
  skip_if_not(dir.exists(data_dir), "clean data folder not found")
  for (m in c("sf", "nyc")) for (mo in c("2026-04", "2026-06", "2026-07", "2026-08", "2026-10")) {
    p <- load_market_month(m, mo, data_dir)
    days <- as.integer(format(as.Date(month_bounds(mo)[2]) - 1, "%d"))
    expect_equal(nrow(p$data), 24 * days)    # no clock change in these months
    expect_match(p$meta$sha256, "^[0-9a-f]{64}$")
  }
})
