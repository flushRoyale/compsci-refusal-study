# VPP linear program, built from vpp/SPEC.md (v0) only.
# Units: energy in kWh, power in kW, prices in $/kWh, one-hour steps (so kWh per
# step equals average kW).

# ---- parameters ------------------------------------------------------------

#' Battery parameters for n households (scalars are recycled).
battery_params <- function(E, P, eta_c, eta_d, reserve, e0, n) {
  rep_n <- function(v) if (length(v) == 1) rep(v, n) else v
  b <- list(E = rep_n(E), P = rep_n(P), eta_c = rep_n(eta_c), eta_d = rep_n(eta_d),
            reserve = rep_n(reserve), e0 = rep_n(e0), n = n)
  stopifnot(all(lengths(b[c("E", "P", "eta_c", "eta_d", "reserve", "e0")]) == n))
  if (any(b$E < 0) || any(b$P < 0)) stop("battery capacity and power must be >= 0")
  if (any(b$eta_c <= 0 | b$eta_c > 1) || any(b$eta_d <= 0 | b$eta_d > 1))
    stop("efficiencies must be in (0, 1]")
  if (any(b$reserve < 0 | b$reserve > 1)) stop("reserve must be a share in [0, 1]")
  # SPEC §4 applies the reserve to e_1..e_T, not to the starting charge e_0
  # (Codex review), so only 0 <= e0 <= E is required here.
  if (any(!is.finite(b$e0)) || any(b$e0 < 0 | b$e0 > b$E))
    stop("e0 (starting charge) must lie in [0, E] for every battery")
  b
}

check_inputs <- function(demand, solar, price, export_price) {
  if (!is.matrix(demand) || !is.matrix(solar)) stop("demand and solar must be matrices (households x hours)")
  if (nrow(demand) < 1 || ncol(demand) < 1) stop("need at least one household and one hour")
  if (any(!is.finite(demand)) || any(!is.finite(solar))) stop("demand and solar must be finite numbers")
  if (!all(dim(demand) == dim(solar))) stop("demand and solar must have the same dimensions")
  if (length(price) != ncol(demand) || length(export_price) != ncol(demand))
    stop("price and export price need one value per hour")
  if (any(!is.finite(price)) || any(!is.finite(export_price))) stop("prices must be finite")
  if (any(demand < 0) || any(solar < 0)) stop("demand and solar must be >= 0")
  # If exporting ever pays more than importing, the LP can buy and sell the same
  # energy without limit (unbounded). The spec assumes q <= p; enforce it.
  if (any(export_price > price))
    stop("export price q_t must not exceed import price p_t in any hour (SPEC §3); otherwise the LP is unbounded")
  invisible(TRUE)
}

# ---- LP builder --------------------------------------------------------------

#' Solve one LP for a group of households that share one peak variable K.
#' With n = 1 this is a single household with its own peak (S3); with n > 1 it
#' is the VPP (S4).
#'
#' lambda: $/kW charged on the group's peak net import over the horizon.
#' feeder_limit: optional cap on the group's net import in every hour (kW).
#' The billed peak K is never negative (SPEC §3: K >= 0), so a group that
#' exports in every hour pays no peak charge rather than earning one.
check_scalars <- function(lambda, feeder_limit) {
  if (length(lambda) != 1 || !is.finite(lambda) || lambda < 0)
    stop("lambda must be one finite number >= 0")
  if (length(feeder_limit) != 1 || is.na(feeder_limit) || feeder_limit <= 0)
    stop("feeder_limit must be one number > 0 (use Inf for no limit)")
  invisible(TRUE)
}

solve_group <- function(demand, solar, price, export_price, batt,
                        lambda = 0, feeder_limit = Inf) {
  check_inputs(demand, solar, price, export_price)
  check_scalars(lambda, feeder_limit)
  H <- nrow(demand); Tn <- ncol(demand)
  if (batt$n != H) stop("battery parameters must match the number of households")

  # Variable layout: for each household a block of 5*T variables
  #   c (charge), x (discharge), e (state of charge), gp (import), gm (export)
  # then, if needed, one peak variable K at the end.
  nb <- 5 * Tn
  idx <- function(h, block, t) (h - 1) * nb + (block - 1) * Tn + t
  use_K <- lambda > 0
  nvar <- H * nb + as.integer(use_K)
  K_idx <- if (use_K) nvar else NA_integer_

  # Objective: sum_t p_t gp - q_t gm (+ lambda K)
  obj <- numeric(nvar)
  for (h in seq_len(H)) {
    obj[idx(h, 4, 1:Tn)] <- price
    obj[idx(h, 5, 1:Tn)] <- -export_price
  }
  if (use_K) obj[K_idx] <- lambda

  # Bounds
  lower <- numeric(nvar); upper <- rep(Inf, nvar)
  for (h in seq_len(H)) {
    # Δt = 1 h. A battery with no capacity gets no charge or discharge at all:
    # otherwise the LP could loop energy through it within one hour (Codex review).
    pmax_h <- if (batt$E[h] > 0) batt$P[h] * 1 else 0
    upper[idx(h, 1, 1:Tn)] <- pmax_h   # charge
    upper[idx(h, 2, 1:Tn)] <- pmax_h   # discharge
    lower[idx(h, 3, 1:Tn)] <- batt$reserve[h] * batt$E[h]
    upper[idx(h, 3, 1:Tn)] <- batt$E[h]
    # End of horizon: e_T >= e_0
    lower[idx(h, 3, Tn)] <- max(batt$reserve[h] * batt$E[h], batt$e0[h])
  }
  if (use_K) { lower[K_idx] <- 0; upper[K_idx] <- Inf }

  # Constraint triplets, built vectorised (fast for many households and hours).
  hh <- rep(seq_len(H), each = Tn)        # household of each (h, t) pair
  tt <- rep(seq_len(Tn), times = H)       # hour of each (h, t) pair
  HT <- H * Tn
  pair <- seq_len(HT)

  # 1. Energy balance rows 1..HT:  c - x - gp + gm = s - d
  r_bal <- pair
  bal_i <- rep(r_bal, 4)
  bal_j <- c(idx(hh, 1, tt), idx(hh, 2, tt), idx(hh, 4, tt), idx(hh, 5, tt))
  bal_v <- rep(c(1, -1, -1, 1), each = HT)
  bal_b <- as.vector(t(solar - demand))   # ordered household by household, hour by hour

  # 2. Battery dynamics rows HT+1..2HT:  e_t - e_{t-1} - eta_c c_t + x_t / eta_d = 0
  #    (for t = 1 the known e_0 moves to the right-hand side)
  r_dyn <- HT + pair
  dyn_i <- rep(r_dyn, 3)
  dyn_j <- c(idx(hh, 3, tt), idx(hh, 1, tt), idx(hh, 2, tt))
  dyn_v <- c(rep(1, HT), -batt$eta_c[hh], 1 / batt$eta_d[hh])
  later <- tt > 1
  dyn_i <- c(dyn_i, r_dyn[later])
  dyn_j <- c(dyn_j, idx(hh[later], 3, tt[later] - 1))
  dyn_v <- c(dyn_v, rep(-1, sum(later)))
  dyn_b <- ifelse(tt == 1, batt$e0[hh], 0)

  ii <- c(bal_i, dyn_i); jj <- c(bal_j, dyn_j); vv <- c(bal_v, dyn_v)
  lhs <- c(bal_b, dyn_b); rhs <- c(bal_b, dyn_b)
  row <- 2L * HT

  # 3. Group peak rows:  K - sum_h (gp - gm)_t >= 0 for every t
  if (use_K) {
    r_pk <- row + tt
    ii <- c(ii, row + seq_len(Tn), r_pk, r_pk)
    jj <- c(jj, rep(K_idx, Tn), idx(hh, 4, tt), idx(hh, 5, tt))
    vv <- c(vv, rep(1, Tn), rep(-1, HT), rep(1, HT))
    lhs <- c(lhs, rep(0, Tn)); rhs <- c(rhs, rep(Inf, Tn))
    row <- row + Tn
  }
  # 4. Optional feeder limit:  sum_h (gp - gm)_t <= F
  if (is.finite(feeder_limit)) {
    r_fd <- row + tt
    ii <- c(ii, r_fd, r_fd)
    jj <- c(jj, idx(hh, 4, tt), idx(hh, 5, tt))
    vv <- c(vv, rep(1, HT), rep(-1, HT))
    lhs <- c(lhs, rep(-Inf, Tn)); rhs <- c(rhs, rep(feeder_limit, Tn))
    row <- row + Tn
  }
  A <- Matrix::sparseMatrix(i = ii, j = jj, x = vv, dims = c(row, nvar))

  res <- highs::highs_solve(L = obj, lower = lower, upper = upper, A = A,
                            lhs = lhs, rhs = rhs,
                            control = highs::highs_control(log_to_console = FALSE))
  if (!identical(res$status_message, "Optimal"))
    stop("solver did not reach an optimal solution: ", res$status_message)
  z <- res$primal_solution

  grab <- function(block) {
    m <- matrix(0, H, Tn)
    for (h in seq_len(H)) m[h, ] <- z[idx(h, block, 1:Tn)]
    m
  }
  out <- list(c = grab(1), x = grab(2), e = grab(3), gp = grab(4), gm = grab(5),
              K = if (use_K) z[K_idx] else NA_real_,
              demand = demand, solar = solar, price = price, export_price = export_price,
              batt = batt, lambda = lambda, feeder_limit = feeder_limit)
  out$energy_cost_by_household <- as.vector(out$gp %*% price - out$gm %*% export_price)
  out$total_cost <- sum(out$energy_cost_by_household)
  out$objective <- res$objective_value
  out$net_import <- colSums(out$gp - out$gm)   # group net import per hour (kW)
  out
}

# ---- scenarios ---------------------------------------------------------------

#' Run one scenario from SPEC §2. Returns totals plus per-household detail.
#'  S1: no solar, no battery     S2: solar, no battery
#'  S3: solar + battery, each household optimizes alone (own peak charge)
#'  S4: solar + battery, one VPP optimizes the group (group peak charge)
run_scenario <- function(id, demand, solar, price, export_price, batt,
                         lambda = 0, feeder_limit = Inf) {
  H <- nrow(demand)
  if (batt$n != H) stop("battery parameters must match the number of households")
  check_scalars(lambda, feeder_limit)
  zero_batt <- battery_params(E = 0, P = 0, eta_c = batt$eta_c, eta_d = batt$eta_d,
                              reserve = 0, e0 = 0, n = H)
  if (id == "S1") {
    return(finish(solve_group(demand, solar * 0, price, export_price, zero_batt,
                              lambda, feeder_limit), id))
  }
  if (id == "S2") {
    return(finish(solve_group(demand, solar, price, export_price, zero_batt,
                              lambda, feeder_limit), id))
  }
  if (id == "S4") {
    return(finish(solve_group(demand, solar, price, export_price, batt,
                              lambda, feeder_limit), id))
  }
  if (id == "S3") {
    if (is.finite(feeder_limit))
      stop("a shared feeder limit couples households, so it is not defined for independent operation (S3)")
    parts <- lapply(seq_len(H), function(h) {
      bh <- battery_params(batt$E[h], batt$P[h], batt$eta_c[h], batt$eta_d[h],
                           batt$reserve[h], batt$e0[h], n = 1)
      solve_group(demand[h, , drop = FALSE], solar[h, , drop = FALSE], price,
                  export_price, bh, lambda, Inf)
    })
    stack <- function(f) do.call(rbind, lapply(parts, `[[`, f))
    out <- list(c = stack("c"), x = stack("x"), e = stack("e"), gp = stack("gp"), gm = stack("gm"),
                K = vapply(parts, `[[`, numeric(1), "K"),
                demand = demand, solar = solar, price = price, export_price = export_price,
                batt = batt, lambda = lambda, feeder_limit = Inf)
    out$energy_cost_by_household <- vapply(parts, `[[`, numeric(1), "total_cost")
    out$total_cost <- sum(out$energy_cost_by_household)
    out$objective <- sum(vapply(parts, `[[`, numeric(1), "objective"))
    out$net_import <- colSums(out$gp - out$gm)
    return(finish(out, id))
  }
  stop("unknown scenario: ", id)
}

finish <- function(out, id) {
  out$scenario <- id
  out$peak_kW <- max(out$net_import)        # group peak net import over the horizon
  out
}
