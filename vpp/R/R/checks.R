# Solution checks T1–T3 (vpp/SPEC.md §8). Each returns the largest violation
# found (0 = perfect); tests compare it with the 1e-6 tolerance.

#' T1: |d + c - x - s - (gp - gm)| for every household and hour.
check_energy_balance <- function(sol) {
  max(abs(sol$demand + sol$c - sol$x - sol$solar - (sol$gp - sol$gm)))
}

#' T2: reserve, capacity and power limits, and the battery dynamics themselves.
check_battery_limits <- function(sol) {
  b <- sol$batt
  H <- nrow(sol$e); Tn <- ncol(sol$e)
  lo <- matrix(b$reserve * b$E, H, Tn); hi <- matrix(b$E, H, Tn)
  P  <- matrix(b$P, H, Tn)
  v <- c(
    pmax(lo - sol$e, 0), pmax(sol$e - hi, 0),         # reserve and capacity
    pmax(sol$c - P, 0), pmax(sol$x - P, 0),           # power
    pmax(-sol$c, 0), pmax(-sol$x, 0),                 # no negative flows
    pmax(-sol$gp, 0), pmax(-sol$gm, 0)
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

#' Hours where a battery charges and discharges at once. Feasible in the LP;
#' it can pay at negative prices or tie at q = 0 (SPEC §5: report, never hide).
simultaneous_hours <- function(sol, tol = 1e-6) {
  sum(sol$c > tol & sol$x > tol)
}

#' Relative comparison with an absolute floor for values near zero (used by T6
#' and later T7): |a - b| <= max(abs, rel * |b|).
within_tolerance <- function(a, b, rel = 1e-6, abs = 1e-9) {
  base::abs(a - b) <= max(abs, rel * base::abs(b))
}
