# Benchmark tests T4–T6, T11, T12 (vpp/SPEC.md v1.0 §8). Expected values come
# from the spec and hand derivations below, never from running this code.

# ---------------------------------------------------------------------------
# T4: two-period benchmark (v1.0 wording, Q3)
# One battery, no demand, no solar, e0 = 0, r = 0, E = 1 kWh, P = 2 kW
# (P >= max(E/eta_c, eta_d*E) = 1.0526, so power does not bind),
# eta_c = eta_d = 0.95, prices 0 <= p1 < p2, q = p, lambda = 0.
#
# Hand derivation: filling the battery in hour 1 takes c = E / eta_c =
# 1.052632 kWh; emptying it in hour 2 delivers x = eta_d * E = 0.95 kWh.
# profit = max(0, eta_d * p2 * E - p1 * E / eta_c).
#   p1 = 0.02, p2 = 0.05: 0.0475 - 0.0210526 = 0.0264474 $  (cycles)
#   p1 = 0.040, p2 = 0.042: 0.0399 - 0.0421053 < 0 -> 0     (idle)
#   p1 = 0,    p2 = 0.05: 0.95 * 0.05 = 0.0475 $            (free charging)
# ---------------------------------------------------------------------------
t4_solve <- function(p1, p2) {
  solve_group(demand = matrix(0, 1, 2), solar = matrix(0, 1, 2),
              price = c(p1, p2), export_price = c(p1, p2),
              batt = battery_params(E = 1, P = 2, eta_c = 0.95, eta_d = 0.95,
                                    reserve = 0, e0 = 0, n = 1),
              lambda = 0)
}

test_that("T4: two-period benchmark matches the closed form when cycling pays", {
  sol <- t4_solve(0.02, 0.05)
  expect_equal(-sol$total_cost, 0.95 * 0.05 - 0.02 / 0.95, tolerance = 1e-8)
  expect_equal(sol$e[1, 1], 1, tolerance = 1e-8)      # full after hour 1
  expect_equal(sol$x[1, 2], 0.95, tolerance = 1e-8)   # 0.95 kWh delivered
})

test_that("T4: battery stays idle when the spread does not cover losses", {
  sol <- t4_solve(0.040, 0.042)
  expect_equal(sol$total_cost, 0, tolerance = 1e-9)
})

test_that("T4: a zero price in hour 1 gives profit eta_d * p2 * E", {
  sol <- t4_solve(0, 0.05)
  expect_equal(-sol$total_cost, 0.95 * 0.05, tolerance = 1e-8)
})

# ---------------------------------------------------------------------------
# T5: zero storage. S3 with E = 0 must equal S2 exactly. S2 at lambda = 0 has
# a closed form: cost = sum_t p_t max(d - s, 0) - max(q_t, 0) max(s - d, 0)
# (surplus is exported only when it is paid, otherwise curtailed).
# ---------------------------------------------------------------------------
test_that("T5: zero capacity means no battery activity, even with power > 0 and negative prices", {
  # Found by the Codex review (Dec 11): with E = 0 but P > 0 the LP could loop
  # charge -> discharge in the same hour and earn money at a negative price.
  # Hand check: d = 1, s = 0 in every hour, so each household just buys 1 kWh
  # per hour: cost = sum(p). alpha = 1 gives q_ind = p.
  d <- matrix(c(1, 1, 1), nrow = 1); s <- matrix(0, 1, 3)
  p <- c(-0.05, 0.03, -0.02)
  b <- battery_params(E = 0, P = 5, eta_c = 0.95, eta_d = 0.95, reserve = 0, e0 = 0, n = 1)
  s2 <- run_scenario("S2", d, s, p, b, alpha = 1)
  s3 <- run_scenario("S3", d, s, p, b, alpha = 1)
  expect_equal(s3$total_cost, sum(p), tolerance = 1e-9)
  expect_equal(s3$total_cost, s2$total_cost, tolerance = 1e-9)
  expect_equal(max(abs(s3$c)) + max(abs(s3$x)), 0)
})

test_that("T5: S3 with zero storage equals S2, and S2 equals its closed form", {
  syn <- synthetic_inputs(n = 3, hours = 48, seed = 11)
  p <- syn$price
  zero <- battery_params(E = 0, P = 0, eta_c = 0.95, eta_d = 0.95,
                         reserve = 0, e0 = 0, n = 3)
  for (a in c(0, 0.8)) {
    s2 <- run_scenario("S2", syn$demand, syn$solar, p, zero, alpha = a)
    s3 <- run_scenario("S3", syn$demand, syn$solar, p, zero, alpha = a)
    expect_equal(s3$total_cost, s2$total_cost, tolerance = 1e-9)
    q <- pmin(a * p, p)
    net <- syn$demand - syn$solar
    closed <- sum(sweep(pmax(net, 0), 2, p, `*`)) - sum(sweep(pmax(-net, 0), 2, pmax(q, 0), `*`))
    expect_equal(s2$total_cost, closed, tolerance = 1e-9)
  }
})

test_that("T5 (v1.0.1): S2 closed form holds in negative-price hours", {
  # SPEC v1.0.1: c_t = p_t * d_t when p_t < 0 (curtail all solar, import all
  # demand). Hand check on the T11 example A: d = (1, 1), s = (3, 3),
  # p = (-0.02, 0.04), alpha = 1: hour 1 = -0.02 * 1 = -0.02; hour 2 =
  # -0.04 * 2 (export the 2 kWh surplus) = -0.08; total -0.10. The v1.0
  # formula gave 0 for hour 1, so -0.08 in total.
  s2 <- run_scenario("S2", matrix(c(1, 1), 1), matrix(c(3, 3), 1), c(-0.02, 0.04),
                     battery_params(E = 0, P = 0, eta_c = 0.95, eta_d = 0.95,
                                    reserve = 0, e0 = 0, n = 1), alpha = 1)
  expect_equal(s2$total_cost, -0.10, tolerance = 1e-12)
  # Synthetic profiles with every third price made negative, for alpha 0 and 1
  syn <- synthetic_inputs(n = 3, hours = 48, seed = 11)
  p <- syn$price; p[seq(1, 48, by = 3)] <- -p[seq(1, 48, by = 3)]
  zero <- battery_params(E = 0, P = 0, eta_c = 0.95, eta_d = 0.95,
                         reserve = 0, e0 = 0, n = 3)
  for (a in c(0, 1)) {
    q <- pmin(a * p, p)
    net <- syn$demand - syn$solar
    pos <- sweep(pmax(net, 0), 2, p, `*`) - sweep(pmax(-net, 0), 2, pmax(q, 0), `*`)
    neg <- sweep(syn$demand, 2, p, `*`)
    closed <- sum(ifelse(matrix(p < 0, 3, 48, byrow = TRUE), neg, pos))
    s2 <- run_scenario("S2", syn$demand, syn$solar, p, zero, alpha = a)
    expect_equal(s2$total_cost, closed, tolerance = 1e-9)
  }
})

# ---------------------------------------------------------------------------
# T6: separable case. With lambda = 0, no feeder limit and the same export
# price for everyone, nothing couples the households, so the VPP without
# market access (S4n) cannot beat independent operation (S3).
# ---------------------------------------------------------------------------
test_that("T6: no coordination gain when nothing links households (S4n = sum of S3)", {
  syn <- synthetic_inputs(n = 4, hours = 48, seed = 7)
  b <- battery_params(E = 10, P = 5, eta_c = 0.95, eta_d = 0.95,
                      reserve = 0.2, e0 = 5, n = 4)
  for (a in c(0, 0.5, 1)) {
    s3  <- run_scenario("S3",  syn$demand, syn$solar, syn$price, b, alpha = a)
    s4n <- run_scenario("S4n", syn$demand, syn$solar, syn$price, b, alpha = a)
    expect_true(within_tolerance(s4n$total_cost, s3$total_cost, rel = 1e-6, abs = 1e-9))
  }
})

test_that("Coupling check: with a group peak charge the VPP is never worse than S3", {
  # Not a spec test: the sum of individual peaks is always >= the group peak,
  # so S4n <= S3 when lambda > 0.
  syn <- synthetic_inputs(n = 4, hours = 48, seed = 7)
  b <- battery_params(E = 10, P = 5, eta_c = 0.95, eta_d = 0.95,
                      reserve = 0.2, e0 = 5, n = 4)
  lam <- 0.5   # illustrative value only; lambda = 0 in headline runs
  s3  <- run_scenario("S3",  syn$demand, syn$solar, syn$price, b, lambda = lam)
  s4n <- run_scenario("S4n", syn$demand, syn$solar, syn$price, b, lambda = lam)
  expect_lte(s4n$total_cost, s3$total_cost + 1e-6)
})

test_that("Market access check: S4 is never worse than S4n", {
  # Not a spec test: q_vpp = p >= q_ind = min(alpha p, p) in every hour, and
  # S4 may export in every hour S4n may, so S4's feasible set is larger and
  # its objective is never higher.
  syn <- synthetic_inputs(n = 4, hours = 48, seed = 7)
  b <- battery_params(E = 10, P = 5, eta_c = 0.95, eta_d = 0.95,
                      reserve = 0.2, e0 = 5, n = 4)
  s4n <- run_scenario("S4n", syn$demand, syn$solar, syn$price, b, alpha = 0)
  s4  <- run_scenario("S4",  syn$demand, syn$solar, syn$price, b, alpha = 0, b_min = 0)
  expect_lte(s4$total_cost, s4n$total_cost + 1e-6)
})

# ---------------------------------------------------------------------------
# T11: economic curtailment (SPEC §4.7)
# Hand example A: one household, no battery, d = (1, 1), s = (3, 3),
# p = (-0.02, 0.04), alpha = 1 (so q = p).
#   Hour 1: q < 0, so no export. Cheapest: curtail all 3 kWh of solar and
#           import the 1 kWh of demand, which pays 0.02 $ (cost -0.02).
#   Hour 2: q > 0: use 1 kWh of solar, export the other 2 at 0.04 (cost -0.08),
#           curtail nothing.
#   Total cost = -0.10 $, export in hour 1 = 0, curtailed = (3, 0).
# Hand example B: alpha = 0 (no market access), d = (1, 1), s = (3, 0),
# p = (0.03, 0.05). q_ind = 0, so no export at all.
#   Hour 1: 1 kWh used, 2 kWh curtailed, cost 0. Hour 2: import 1, cost 0.05.
#   Total 0.05 $, curtailed 2 kWh, exported 0.
# ---------------------------------------------------------------------------
zero1 <- function() battery_params(E = 0, P = 0, eta_c = 0.95, eta_d = 0.95,
                                   reserve = 0, e0 = 0, n = 1)

test_that("T11: a negative-price hour curtails solar instead of exporting (example A)", {
  sol <- run_scenario("S2", matrix(c(1, 1), 1), matrix(c(3, 3), 1), c(-0.02, 0.04),
                      zero1(), alpha = 1)
  expect_equal(sol$total_cost, -0.10, tolerance = 1e-9)
  expect_lte(sol$gm[1, 1], 1e-9)
  expect_equal(sol$u[1, ], c(3, 0), tolerance = 1e-9)
  expect_lte(check_unpaid_export(sol), 1e-9)
})

test_that("T11: without market access nothing is exported (example B)", {
  sol <- run_scenario("S2", matrix(c(1, 1), 1), matrix(c(3, 0), 1), c(0.03, 0.05),
                      zero1(), alpha = 0)
  expect_equal(sol$total_cost, 0.05, tolerance = 1e-9)
  expect_equal(sol$curtailed_kWh, 2, tolerance = 1e-9)
  expect_lte(sol$export_kWh, 1e-9)
})

# ---------------------------------------------------------------------------
# Minimum bid (SPEC §4.9, §5.2)
# ---------------------------------------------------------------------------
test_that("S4 is refused when the group cannot reach the minimum bid", {
  b <- battery_params(E = 10, P = 5, eta_c = 0.95, eta_d = 0.95, reserve = 0.2, e0 = 5, n = 1)
  expect_error(run_scenario("S4", matrix(1, 1, 2), matrix(0, 1, 2), c(0.03, 0.05), b,
                            b_min = 100), "minimum bid")
})

test_that("Hours with a group export below the minimum bid are counted", {
  # Example A again as a one-household VPP (b_min = 0 so S4 runs): the group
  # exports 2 kWh in hour 2 only. Below a 100 kW bid: 1 hour. Below 1 kW: 0.
  sol <- run_scenario("S4", matrix(c(1, 1), 1), matrix(c(3, 3), 1), c(-0.02, 0.04),
                      zero1(), b_min = 0)
  expect_equal(below_min_bid_hours(sol, 100), 1)
  expect_equal(below_min_bid_hours(sol, 1), 0)
})

# ---------------------------------------------------------------------------
# T12: value accounting (SPEC §5.4)
# Hand example: costs S3 = 100, S4n = 90, S4 = 60 $ for N = 10 households over
# one full year (8760 h), beta = 0.25, signup = 500 $.
#   total value 40 = coordination 10 + market access 30
#   per household per year v = 40 / 10 = 4; payment 0.25 * 4 = 1; margin 3
#   signup payback = 500 / 3 = 166.667 years
# ---------------------------------------------------------------------------
test_that("T12: value accounting closes on a hand example", {
  v <- vpp_value(100, 90, 60, n = 10, hours = 8760, beta = 0.25, signup = 500)
  expect_equal(v$total_value, 40)
  expect_equal(v$coordination_value + v$market_access_value, v$total_value)
  expect_equal(v$value_per_household_year, 4)
  expect_equal(v$household_payment_year + v$aggregator_margin_year, v$value_per_household_year)
  expect_equal(v$household_payment_year, 1)
  expect_equal(v$signup_payback_years, 500 / 3)
  expect_equal(vpp_value(100, 100, 100, 10, 8760)$signup_payback_years, Inf)
})
