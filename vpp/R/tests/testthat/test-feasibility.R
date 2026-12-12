# Feasibility tests T1–T3 and T11 (vpp/SPEC.md v1.0 §8) on every scenario, plus input checks.

scenario_solutions <- function() {
  syn <- synthetic_inputs(n = 5, hours = 72, seed = 3)
  b <- battery_params(E = 10, P = 5, eta_c = 0.95, eta_d = 0.95,
                      reserve = 0.2, e0 = 5, n = 5)
  zero <- battery_params(E = 0, P = 0, eta_c = 0.95, eta_d = 0.95,
                         reserve = 0, e0 = 0, n = 5)
  # alpha = 0 (default: no market access alone); b_min = 0 because this small
  # test group (5 x 5 kW) cannot reach a real minimum bid.
  list(
    S1  = run_scenario("S1",  syn$demand, syn$solar, syn$price, zero, lambda = 0),
    S2  = run_scenario("S2",  syn$demand, syn$solar, syn$price, zero, lambda = 0),
    S3  = run_scenario("S3",  syn$demand, syn$solar, syn$price, b, lambda = 0.5),
    S4  = run_scenario("S4",  syn$demand, syn$solar, syn$price, b, lambda = 0.5, b_min = 0),
    S4n = run_scenario("S4n", syn$demand, syn$solar, syn$price, b, lambda = 0.5)
  )
}

sols <- scenario_solutions()

for (nm in names(sols)) {
  local({
    s <- sols[[nm]]
    test_that(paste0("T1 energy balance holds in ", nm), {
      expect_lte(check_energy_balance(s), 1e-6)
    })
    test_that(paste0("T2 battery limits hold in ", nm), {
      expect_lte(check_battery_limits(s), 1e-6)
    })
    test_that(paste0("T3 end-of-horizon charge holds in ", nm), {
      expect_lte(check_terminal(s), 1e-6)
    })
    test_that(paste0("T11 no export in unpaid hours in ", nm), {
      expect_lte(check_unpaid_export(s), 1e-9)
    })
  })
}

test_that("S1 has no solar and no battery activity", {
  s <- sols$S1
  expect_equal(max(abs(s$c)), 0)
  expect_equal(max(abs(s$x)), 0)
  expect_equal(max(s$solar), 0)
})

test_that("Inputs where export pays more than import are rejected (LP would be unbounded)", {
  syn <- synthetic_inputs(n = 1, hours = 4, seed = 1)
  b <- battery_params(E = 1, P = 1, eta_c = 0.95, eta_d = 0.95, reserve = 0, e0 = 0, n = 1)
  expect_error(
    solve_group(syn$demand, syn$solar, syn$price, syn$price + 0.01, b, lambda = 0),
    "export price"
  )
})

test_that("A starting charge above capacity is rejected; below the reserve is allowed", {
  # SPEC §4 applies the reserve to e_1..e_T, not to e_0 (Codex review), so a
  # battery may start below the reserve and charge up to it in hour 1.
  expect_error(battery_params(E = 10, P = 5, eta_c = 0.95, eta_d = 0.95,
                              reserve = 0.2, e0 = 10.5, n = 1), "e0")
  expect_silent(battery_params(E = 10, P = 5, eta_c = 0.95, eta_d = 0.95,
                               reserve = 0.2, e0 = 1, n = 1))
})

test_that("Bad scalar inputs are rejected early", {
  syn <- synthetic_inputs(n = 1, hours = 4, seed = 1)
  b <- battery_params(E = 1, P = 1, eta_c = 0.95, eta_d = 0.95, reserve = 0, e0 = 0, n = 1)
  expect_error(solve_group(syn$demand, syn$solar, syn$price, syn$price, b, lambda = -1), "lambda")
  expect_error(solve_group(syn$demand, syn$solar, syn$price, syn$price, b, lambda = NA), "lambda")
  expect_error(solve_group(syn$demand, syn$solar, syn$price, syn$price, b, feeder_limit = NA), "feeder")
  b2 <- battery_params(E = 1, P = 1, eta_c = 0.95, eta_d = 0.95, reserve = 0, e0 = 0, n = 2)
  expect_error(run_scenario("S3", syn$demand, syn$solar, syn$price, b2), "households")
  expect_error(run_scenario("S2", syn$demand, syn$solar, syn$price, b, alpha = 1.5), "alpha")
  expect_error(run_scenario("S3", syn$demand, syn$solar, syn$price, b, feeder_limit = 10), "feeder")
  expect_error(vpp_value(1, 1, 1, 1, 1, beta = 2), "beta")
})
