test_that("forecast matches the same hour seven local dates earlier", {
  dates <- rep(as.Date("2026-04-01") + 0:7, each = 2)
  hours <- rep(0:1, 8)
  expect_equal(prior_week_rows(dates, hours), c(rep(NA_integer_, 14), 1:2))
  expect_error(prior_week_rows(dates, rep(0, 16)), "ambiguous")
})

test_that("fixed schedule settles realized negative exports", {
  battery <- battery_params(1, 1, 1, 1, 0.4, 0.5, 1)
  plan <- run_scenario("S4", matrix(0, 1, 2), matrix(0, 1, 2),
                       c(0.01, 0.10), battery, b_min = 0)
  expect_equal(plan$total_cost, -0.045)
  expect_equal(settle_schedule(plan$net_import, c(0.04, -0.03)), c(0.02, 0.015))
})
