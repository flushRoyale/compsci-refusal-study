# Shared household profiles (T7 inputs, Dec 14).
write_profiles <- function(rows) {
  dir <- tempfile("profiles"); dir.create(dir)
  con <- gzfile(file.path(dir, "SF_2026-04.csv.gz"), "w")
  write.csv(rows, con, row.names = FALSE); close(con)
  dir
}
ts <- c("2026-04-01T07:00:00Z", "2026-04-01T08:00:00Z")
good <- data.frame(timestamp = rep(rev(ts), 2), household = c(0L, 0L, 1L, 1L),
                   demand_kwh = c(0.2, 0.1, 0.4, 0.3), solar_kwh = c(0, 0, 0.5, 0))

test_that("profiles land in the right household and hour, whatever the row order", {
  p <- load_profiles(write_profiles(good), "sf", "2026-04", ts, 2)
  expect_equal(p$demand, matrix(c(0.1, 0.3, 0.2, 0.4), 2))
  expect_equal(p$solar, matrix(c(0, 0, 0, 0.5), 2))
  expect_match(p$sha256, "^[0-9a-f]{64}$")
})

test_that("bad profile files are refused", {
  expect_error(load_profiles(write_profiles(good), "sf", "2026-04", ts, 3), "households must be")
  expect_error(load_profiles(write_profiles(good[-1, ]), "sf", "2026-04", ts, 2), "expected 4 rows")
  bad <- good; bad$timestamp[1] <- "2026-04-01T09:00:00Z"
  expect_error(load_profiles(write_profiles(bad), "sf", "2026-04", ts, 2), "not in the price file")
  dup <- good; dup$timestamp[2] <- dup$timestamp[1]
  expect_error(load_profiles(write_profiles(dup), "sf", "2026-04", ts, 2), "duplicate|not in")
  neg <- good; neg$solar_kwh[1] <- -1
  expect_error(load_profiles(write_profiles(neg), "sf", "2026-04", ts, 2), ">= 0")
  expect_error(load_profiles(tempdir(), "sf", "2026-04", ts, 2), "missing profile file")
})
