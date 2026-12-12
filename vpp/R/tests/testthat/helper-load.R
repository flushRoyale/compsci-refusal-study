# Loaded automatically by testthat before the tests: source the model code.
local({
  here <- normalizePath(file.path(getwd(), "..", "..", "R"), mustWork = FALSE)
  if (!dir.exists(here)) here <- normalizePath(file.path("R"), mustWork = TRUE)
  for (f in sort(list.files(here, pattern = "\\.R$", full.names = TRUE))) source(f)
})
