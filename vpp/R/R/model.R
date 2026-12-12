# VPP linear program, built from vpp/SPEC.md (v1.0) only.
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


#' Export prices (SPEC §3): the VPP sells at the wholesale price; a household on
#' its own gets q_ind = min(alpha * p, p). alpha = 0 means no market access. The
#' min() keeps q <= p in negative-price hours (SPEC §4.8).
export_prices <- function(price, alpha = 0) {
  if (length(alpha) != 1 || !is.finite(alpha) || alpha < 0 || alpha > 1)
    stop("alpha must be one number in [0, 1]")
  list(vpp = price, ind = pmin(alpha * price, price))
}

solve_group <- function(demand, solar, price, export_price, batt,
                        lambda = 0, feeder_limit = Inf) {
  check_inputs(demand, solar, price, export_price)
  check_scalars(lambda, feeder_limit)
  H <- nrow(demand); Tn <- ncol(demand)
  if (batt$n != H) stop("battery parameters must match the number of households")

  # Variable layout: for each household a block of 6*T variables
  #   c (charge), x (discharge), e (state of charge), gp (import), gm (export),
  #   u (curtailed solar)
  # then, if needed, one peak variable K at the end.
  nb <- 6 * Tn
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
  unpaid <- export_price <= 0      # SPEC §4.7: no export when it is not paid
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
    # Economic curtailment (SPEC §4.7): export fixed at 0 when q_t <= 0
    upper[idx(h, 5, which(unpaid))] <- 0
    # Curtailed solar (SPEC §4.6): 0 <= u <= s
    upper[idx(h, 6, 1:Tn)] <- solar[h, ]
  }
  if (use_K) { lower[K_idx] <- 0; upper[K_idx] <- Inf }

  # Constraint triplets, built vectorised (fast for many households and hours).
  hh <- rep(seq_len(H), each = Tn)        # household of each (h, t) pair
  tt <- rep(seq_len(Tn), times = H)       # hour of each (h, t) pair
  HT <- H * Tn
  pair <- seq_len(HT)

  # 1. Energy balance rows 1..HT:  c - x - gp + gm + u = s - d
  #    (from d + c - x - (s - u) = gp - gm, SPEC §4.1)
  r_bal <- pair
  bal_i <- rep(r_bal, 5)
  bal_j <- c(idx(hh, 1, tt), idx(hh, 2, tt), idx(hh, 4, tt), idx(hh, 5, tt), idx(hh, 6, tt))
  bal_v <- rep(c(1, -1, -1, 1, 1), each = HT)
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
  out <- list(c = grab(1), x = grab(2), e = grab(3), gp = grab(4), gm = grab(5), u = grab(6),
              K = if (use_K) z[K_idx] else 0,
              demand = demand, solar = solar, price = price, export_price = export_price,
              batt = batt, lambda = lambda, feeder_limit = feeder_limit)
  out$energy_cost_by_household <- as.vector(out$gp %*% price - out$gm %*% export_price)
  out$energy_cost <- sum(out$energy_cost_by_household)
  out$peak_cost <- if (use_K) lambda * out$K else 0
  out$total_cost <- out$energy_cost + out$peak_cost
  out$objective <- res$objective_value
  out$net_import <- colSums(out$gp - out$gm)   # group net import per hour (kW)
  out
}

# ---- scenarios ---------------------------------------------------------------

#' Each household solves its own LP (S1, S2, S3: no coordination). Peak charges
#' are billed per household on its own peak (SPEC §5).
solve_independent <- function(demand, solar, price, export_price, batt, lambda) {
  H <- nrow(demand)
  parts <- lapply(seq_len(H), function(h) {
    bh <- battery_params(batt$E[h], batt$P[h], batt$eta_c[h], batt$eta_d[h],
                         batt$reserve[h], batt$e0[h], n = 1)
    solve_group(demand[h, , drop = FALSE], solar[h, , drop = FALSE], price,
                export_price, bh, lambda, Inf)
  })
  stack <- function(f) do.call(rbind, lapply(parts, `[[`, f))
  sumf <- function(f) sum(vapply(parts, `[[`, numeric(1), f))
  out <- list(c = stack("c"), x = stack("x"), e = stack("e"), gp = stack("gp"),
              gm = stack("gm"), u = stack("u"),
              K = vapply(parts, `[[`, numeric(1), "K"),
              demand = demand, solar = solar, price = price, export_price = export_price,
              batt = batt, lambda = lambda, feeder_limit = Inf)
  out$energy_cost_by_household <- vapply(parts, `[[`, numeric(1), "energy_cost")
  out$energy_cost <- sumf("energy_cost")
  out$peak_cost <- sumf("peak_cost")
  out$total_cost <- out$energy_cost + out$peak_cost
  out$objective <- sumf("objective")
  out$net_import <- colSums(out$gp - out$gm)
  out
}

#' Run one scenario from SPEC §2. Returns totals plus per-household detail.
#'  S1: no solar, no battery            S2: solar, no battery
#'  S3: solar + battery, each household alone, exports at q_ind
#'  S4: solar + battery, VPP, exports at the wholesale price (market access)
#'  S4n: solar + battery, VPP, exports at q_ind (diagnostic, no market access)
#' alpha: household share of the wholesale export price (SPEC §3).
#' b_min: minimum bid size (kW); S4 requires total battery power >= b_min.
run_scenario <- function(id, demand, solar, price, batt, lambda = 0,
                         feeder_limit = Inf, alpha = 0, b_min = 100) {
  H <- nrow(demand)
  if (batt$n != H) stop("battery parameters must match the number of households")
  check_scalars(lambda, feeder_limit)
  if (length(b_min) != 1 || !is.finite(b_min) || b_min < 0) stop("b_min must be one number >= 0")
  q <- export_prices(price, alpha)
  zero_batt <- battery_params(E = 0, P = 0, eta_c = batt$eta_c, eta_d = batt$eta_d,
                              reserve = 0, e0 = 0, n = H)
  independent <- id %in% c("S1", "S2", "S3")
  if (independent && is.finite(feeder_limit))
    stop("a shared feeder limit couples households, so it is not defined for independent operation (S1-S3)")
  out <- switch(id,
    S1 = solve_independent(demand, solar * 0, price, q$ind, zero_batt, lambda),
    S2 = solve_independent(demand, solar, price, q$ind, zero_batt, lambda),
    S3 = solve_independent(demand, solar, price, q$ind, batt, lambda),
    S4 = {
      group_power <- sum(batt$P[batt$E > 0])
      if (group_power < b_min)
        stop(sprintf("S4 needs total battery power >= the minimum bid (%.1f kW < %.1f kW, SPEC §4.9)",
                     group_power, b_min))
      solve_group(demand, solar, price, q$vpp, batt, lambda, feeder_limit)
    },
    S4n = solve_group(demand, solar, price, q$ind, batt, lambda, feeder_limit),
    stop("unknown scenario: ", id))
  out$alpha <- alpha
  out$b_min <- b_min
  finish(out, id)
}

finish <- function(out, id) {
  out$scenario <- id
  out$peak_kW <- max(out$net_import)        # raw signed group peak (SPEC §5.1)
  out$export_kWh <- sum(out$gm)
  out$curtailed_kWh <- sum(out$u)
  out
}

# ---- value shared with households (SPEC §5.4) -------------------------------

#' Value accounting after the optimization. Costs are total costs of S3, S4n
#' and S4 for the whole group over `hours` hours.
vpp_value <- function(cost_s3, cost_s4n, cost_s4, n, hours, beta = 0, signup = 500) {
  if (length(beta) != 1 || !is.finite(beta) || beta < 0 || beta > 1)
    stop("beta must be one number in [0, 1]")
  total <- cost_s3 - cost_s4
  v <- total / n * 8760 / hours
  margin <- (1 - beta) * v
  data.frame(
    N = n, hours = hours, beta = beta, signup = signup,
    coordination_value = cost_s3 - cost_s4n,
    market_access_value = cost_s4n - cost_s4,
    total_value = total,
    value_per_household_year = v,
    household_payment_year = beta * v,
    aggregator_margin_year = margin,
    signup_payback_years = if (margin > 0) signup / margin else Inf
  )
}
