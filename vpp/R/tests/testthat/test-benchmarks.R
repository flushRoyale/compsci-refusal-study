# Benchmark tests T4–T6 (vpp/SPEC.md §8). Expected values come from the spec
# and hand derivations below, never from running this code.

# ---------------------------------------------------------------------------
# T4: two-period benchmark
# One battery, no demand, no solar, e0 = 0, r = 0, E = 1 kWh, P = 2 kW (not
# binding), eta_c = eta_d = 0.95, export price q = p, lambda = 0.
#
# Hand derivation: to fill the battery (e = E = 1) in hour 1 we must charge
# c = E / eta_c = 1.052632 kWh (needs P >= 1.0526, true for P = 2). In hour 2
# discharging empties it: x = eta_d * E = 0.95 kWh delivered to the grid.
# Cost = p1 * E / eta_c - p2 * eta_d * E   (negative = profit).
# With p1 = 0.02 and p2 = 0.05 $/kWh:
#   p2 / p1 = 2.5 > 1 / (0.95 * 0.95) = 1.108, so cycling is worth it.
#   profit = 0.95 * 0.05 - 0.02 / 0.95 = 0.0475 - 0.0210526 = 0.0264474 $
# If p2 / p1 < 1.108 the battery should stay idle: profit = 0.
# ---------------------------------------------------------------------------
t4_inputs <- function(p1, p2) {
  list(
    demand = matrix(0, nrow = 1, ncol = 2),
    solar  = matrix(0, nrow = 1, ncol = 2),
    price  = c(p1, p2),
    export_price = c(p1, p2),
    batt = battery_params(E = 1, P = 2, eta_c = 0.95, eta_d = 0.95,
                          reserve = 0, e0 = 0, n = 1)
  )
}

test_that("T4: two-period benchmark matches the closed form when cycling pays", {
  inp <- t4_inputs(0.02, 0.05)
  sol <- solve_group(inp$demand, inp$solar, inp$price, inp$export_price,
                     inp$batt, lambda = 0)
  expected_profit <- 0.95 * 0.05 - 0.02 / 0.95       # 0.02644737
  expect_equal(-sol$total_cost, expected_profit, tolerance = 1e-8)
  expect_equal(sol$e[1, 1], 1, tolerance = 1e-8)      # full after hour 1
  expect_equal(sol$x[1, 2], 0.95, tolerance = 1e-8)   # 0.95 kWh delivered
})

test_that("T4: battery stays idle when the spread does not cover losses", {
  # p2 / p1 = 1.05 < 1.108
  inp <- t4_inputs(0.040, 0.042)
  sol <- solve_group(inp$demand, inp$solar, inp$price, inp$export_price,
                     inp$batt, lambda = 0)
  expect_equal(sol$total_cost, 0, tolerance = 1e-9)
})

# ---------------------------------------------------------------------------
# T5: zero storage. S3 with E = 0 must equal S2 exactly.
# S2 also has a closed form (with q <= p it never pays to import and export in
# the same hour): cost = sum_t p_t * max(d - s, 0) - q_t * max(s - d, 0).
# ---------------------------------------------------------------------------
test_that("T5: zero capacity means no battery activity, even with power > 0 and negative prices", {
  # Found by the Codex review (Dec 11): with E = 0 but P > 0 the LP could loop
  # charge -> discharge in the same hour and, at a negative price with q = p,
  # earn money by importing the lost energy. Hand check: with E = 0 the only
  # feasible battery flows are zero, so S3 must equal S2 exactly.
  d <- matrix(c(1, 1, 1), nrow = 1); s <- matrix(0, 1, 3)
  p <- c(-0.05, 0.03, -0.02); q <- p
  b <- battery_params(E = 0, P = 5, eta_c = 0.95, eta_d = 0.95, reserve = 0, e0 = 0, n = 1)
  s2 <- run_scenario("S2", d, s, p, q, b, lambda = 0)
  s3 <- run_scenario("S3", d, s, p, q, b, lambda = 0)
  expect_equal(s3$total_cost, sum(p * 1), tolerance = 1e-9)   # just buys 1 kWh each hour
  expect_equal(s3$total_cost, s2$total_cost, tolerance = 1e-9)
  expect_equal(max(abs(s3$c)) + max(abs(s3$x)), 0)
})

test_that("T5: S3 with zero storage equals S2, and S2 equals its closed form", {
  syn <- synthetic_inputs(n = 3, hours = 48, seed = 11)
  p <- syn$price
  q <- 0.8 * p
  zero <- battery_params(E = 0, P = 0, eta_c = 0.95, eta_d = 0.95,
                         reserve = 0, e0 = 0, n = 3)
  s2 <- run_scenario("S2", syn$demand, syn$solar, p, q, zero, lambda = 0)
  s3 <- run_scenario("S3", syn$demand, syn$solar, p, q, zero, lambda = 0)
  expect_equal(s3$total_cost, s2$total_cost, tolerance = 1e-9)

  net <- syn$demand - syn$solar
  closed <- sum(sweep(pmax(net, 0), 2, p, `*`)) - sum(sweep(pmax(-net, 0), 2, q, `*`))
  expect_equal(s2$total_cost, closed, tolerance = 1e-9)
})

# ---------------------------------------------------------------------------
# T6: separable case. With lambda = 0 and no feeder limit nothing couples the
# households, so the VPP (S4) cannot beat independent operation (S3):
# S4 total cost = sum of S3 costs (relative difference <= 1e-6).
# ---------------------------------------------------------------------------
test_that("T6: no coordination gain when nothing links households", {
  syn <- synthetic_inputs(n = 4, hours = 48, seed = 7)
  b <- battery_params(E = 10, P = 5, eta_c = 0.95, eta_d = 0.95,
                      reserve = 0.2, e0 = 5, n = 4)
  s3 <- run_scenario("S3", syn$demand, syn$solar, syn$price, syn$price, b, lambda = 0)
  s4 <- run_scenario("S4", syn$demand, syn$solar, syn$price, syn$price, b, lambda = 0)
  # Relative difference with an absolute floor for costs near zero (Codex
  # review: max(1, |cost|) made this an absolute check below $1).
  expect_true(within_tolerance(s4$total_cost, s3$total_cost, rel = 1e-6, abs = 1e-9))
})

test_that("Coupling check: with a group peak charge the VPP is never worse than S3", {
  # Not a spec test: a sanity check that S4 <= S3 when lambda > 0, because the
  # sum of individual peaks is always >= the group peak.
  syn <- synthetic_inputs(n = 4, hours = 48, seed = 7)
  b <- battery_params(E = 10, P = 5, eta_c = 0.95, eta_d = 0.95,
                      reserve = 0.2, e0 = 5, n = 4)
  lam <- 0.5   # illustrative value only; lambda is still [decide]
  s3 <- run_scenario("S3", syn$demand, syn$solar, syn$price, syn$price, b, lambda = lam)
  s4 <- run_scenario("S4", syn$demand, syn$solar, syn$price, syn$price, b, lambda = lam)
  expect_lte(s4$objective, s3$objective + 1e-6)
})
