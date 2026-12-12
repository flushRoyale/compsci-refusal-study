# Solution checks T1–T3 and T11 (vpp/SPEC.md v1.0 §8). Each returns the largest violation
# found (0 = perfect); tests compare it with the 1e-6 tolerance.

#' T1: |d + c - x - (s - u) - (gp - gm)| for every household and hour.
check_energy_balance <- function(sol) {
  max(abs(sol$demand + sol$c - sol$x - (sol$solar - sol$u) - (sol$gp - sol$gm)))
}

#' T2: reserve, capacity and power limits, curtailment bounds 0 <= u <= s, and
#' the battery dynamics themselves.
check_battery_limits <- function(sol) {
  b <- sol$batt
  H <- nrow(sol$e); Tn <- ncol(sol$e)
  lo <- matrix(b$reserve * b$E, H, Tn); hi <- matrix(b$E, H, Tn)
  P  <- matrix(b$P, H, Tn)
  v <- c(
    pmax(lo - sol$e, 0), pmax(sol$e - hi, 0),         # reserve and capacity
    pmax(sol$c - P, 0), pmax(sol$x - P, 0),           # power
    pmax(-sol$c, 0), pmax(-sol$x, 0),                 # no negative flows
    pmax(-sol$gp, 0), pmax(-sol$gm, 0),
    pmax(-sol$u, 0), pmax(sol$u - sol$solar, 0)       # curtailment bounds
  )
  # Dynamics: e_t = e_{t-1} + eta_c c_t - x_t / eta_d
  prev <- cbind(b$e0, sol$e[, -Tn, drop = FALSE])
  dyn <- sol$e - (prev + b$eta_c * sol$c - sol$x / b$eta_d)
  max(c(v, abs(dyn)))
}

#' T3: e_T >= e_0 for every battery.
check_terminal <- function(sol) {
  Tn <- ncol(sol$e)
  max(c(0, sol$batt$e0 - sol$e[, Tn]))
}

#' T11: largest export in an hour where exporting is not paid (q_t <= 0).
#' Economic curtailment (SPEC §4.7) requires 0.
check_unpaid_export <- function(sol) {
  unpaid <- sol$export_price <= 0
  if (!any(unpaid)) return(0)
  max(sol$gm[, unpaid])
}

#' Hours in which the group exports more than 0 but less than the minimum bid
#' (SPEC §5.2: a known LP simplification, reported, never hidden).
below_min_bid_hours <- function(sol, b_min, tol = 1e-6) {
  group_export <- -sol$net_import
  sum(group_export > tol & group_export < b_min - tol)
}

#' Hours where a battery charges and discharges at once. Feasible in the LP;
#' it can pay at negative prices or tie (SPEC §5.3: report, never hide).
simultaneous_hours <- function(sol, tol = 1e-6) {
  sum(sol$c > tol & sol$x > tol)
}

#' Relative comparison with an absolute floor for values near zero (used by T6
#' and later T7): |a - b| <= max(abs, rel * |b|).
within_tolerance <- function(a, b, rel = 1e-6, abs = 1e-9) {
  base::abs(a - b) <= max(abs, rel * base::abs(b))
}
