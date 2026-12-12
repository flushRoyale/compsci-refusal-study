# Evidence script (Claude Code, 2026-12-12). Uses the Claude build's loader (load_market_month, real_inputs
# in branch prices-claude, vpp/R/R/prices.R); run from that branch's vpp/R. Output: negative_price_check.log.
suppressPackageStartupMessages({library(Matrix);library(highs)}); for (f in sort(list.files("R","[.]R$",full.names=TRUE))) source(f)
p <- load_market_month("sf","2026-04"); inp <- real_inputs(p, 100, 42)
b <- battery_params(10,5,.95,.95,.2,5,100)
neg_t <- inp$price < 0
for (id in c("S3","S4")) { s <- run_scenario(id, inp$demand, inp$solar, inp$price, b)
 sim <- s$c > 1e-6 & s$x > 1e-6
 cat(id, "simultaneous household-hours:", sum(sim), " in negative-price hours:", sum(sim[, neg_t]), " in hours >= 0:", sum(sim[, !neg_t]), "\n")
 loss <- sum(s$c[, neg_t] * (1 - 0.95) + s$x[, neg_t] * (1/0.95 - 1))
 cat("   battery losses in negative hours (kWh):", round(loss, 1), "\n")
 cat("   grid import in negative hours (kWh):", round(sum(s$gp[, neg_t]),1), " vs demand:", round(sum(inp$demand[, neg_t]),1), "; solar curtailed:", round(sum(s$u[, neg_t]),1), "of", round(sum(inp$solar[, neg_t]),1), "\n") }
