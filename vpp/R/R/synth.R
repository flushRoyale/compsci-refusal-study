# Synthetic inputs for tests and dry runs. EVERYTHING HERE IS SYNTHETIC and must
# be labelled as such wherever it is shown (SPEC §7). Real prices come from the
# CAISO/NYISO data in vpp/data/, never from this file.

#' Household demand (kWh per hour): a base load, a morning bump and an evening
#' peak, scaled per household, with noise. Fixed seed for reproducibility.
#' local_hour (optional): the local clock hour (0-23) of each step; by default
#' step 1 is local midnight. Used to align with real price timestamps.
synthetic_demand <- function(n, hours, seed, local_hour = NULL) {
  set.seed(seed)
  h <- if (is.null(local_hour)) (seq_len(hours) - 1) %% 24 else local_hour
  if (length(h) != hours) stop("local_hour needs one value per hour")
  shape <- 0.35 + 0.35 * exp(-((h - 8)^2) / 4) + 0.9 * exp(-((h - 19)^2) / 6)
  scale <- exp(rnorm(n, 0, 0.25))                       # household size differences
  noise <- matrix(exp(rnorm(n * hours, 0, 0.15)), n, hours)
  sweep(noise, 1, scale, `*`) * matrix(shape, n, hours, byrow = TRUE)
}

#' Rooftop solar (kWh per hour): a half-sine between 06:00 and 18:00, scaled by
#' a per-household system size (kW) and a daily cloud factor shared by everyone
#' (clouds are correlated across nearby houses).
#' local_hour, day (optional): local clock hour and local day index (1, 2, ...)
#' of each step, so the sun follows local time with real prices.
synthetic_solar <- function(n, hours, seed, kw = 5, local_hour = NULL, day = NULL) {
  set.seed(seed + 1000)
  h <- if (is.null(local_hour)) (seq_len(hours) - 1) %% 24 else local_hour
  if (is.null(day)) day <- (seq_len(hours) - 1) %/% 24 + 1
  if (length(h) != hours || length(day) != hours) stop("local_hour and day need one value per hour")
  shape <- ifelse(h >= 6 & h <= 18, sin(pi * (h - 6) / 12), 0)
  cloud <- runif(max(day), 0.3, 1)[day]
  size <- kw * runif(n, 0.6, 1.2)
  outer(size, shape * cloud)
}

#' Synthetic hourly price ($/kWh) with a daily cycle, an evening peak and a few
#' random spikes. FOR TESTS ONLY: real runs use CAISO/NYISO day-ahead prices.
synthetic_price <- function(hours, seed) {
  set.seed(seed + 2000)
  h <- (seq_len(hours) - 1) %% 24
  base <- 0.03 + 0.02 * exp(-((h - 18)^2) / 8) - 0.01 * exp(-((h - 3)^2) / 8)
  spikes <- ifelse(runif(hours) < 0.02, runif(hours, 0.05, 0.3), 0)
  pmax(base * exp(rnorm(hours, 0, 0.1)) + spikes, 0.001)
}

synthetic_inputs <- function(n, hours, seed) {
  list(demand = synthetic_demand(n, hours, seed),
       solar  = synthetic_solar(n, hours, seed),
       price  = synthetic_price(hours, seed),
       label  = "SYNTHETIC (not market data)")
}
