prior_week_rows <- function(local_date, local_hour) {
  keys <- paste(local_date, local_hour)
  if (anyDuplicated(keys)) stop("ambiguous local-hour forecast mapping")
  match(paste(local_date - 7, local_hour), keys)
}

settle_schedule <- function(net_import, realized_price) {
  stopifnot(length(net_import) == length(realized_price))
  net_import * realized_price
}

plan_risk_schedule <- function(prices, demand, solar, battery) {
  lag <- prior_week_rows(prices$local_date, prices$local_hour)
  scored <- which(prices$local_date >= min(prices$local_date) + 7)
  stopifnot(length(scored) > 0, !anyNA(lag[scored]), all(lag[scored] < scored))
  days <- split(scored, prices$local_date[scored])
  lapply(days, function(hours) {
    forecast <- prices$price_usd_per_kwh[lag[hours]]
    solution <- run_scenario("S4", demand[, hours, drop = FALSE], solar[, hours, drop = FALSE],
                             forecast, battery)
    stopifnot(check_energy_balance(solution) <= 1e-6,
              check_battery_limits(solution) <= 1e-6,
              check_terminal(solution) <= 1e-6,
              check_unpaid_export(solution) <= 1e-9)
    end_state <- solution$e[, length(hours)]
    schedule <- data.frame(row = hours, forecast_row = lag[hours], forecast = forecast,
                           net_import = solution$net_import,
                           start_soc_kwh = sum(battery$e0), end_soc_kwh = sum(end_state),
                           cycling_household_hours = colSums(solution$c > 1e-6 & solution$x > 1e-6))
    battery$e0 <<- end_state
    schedule
  })
}
