args <- commandArgs(trailingOnly = TRUE)
if (length(args) < 2) {
  stop("Usage: Rscript export_tableaux_r.R <psdrfTablesElaborees.Rdata> <out_dir>")
}
load(args[1])
dir.create(args[2], showWarnings = FALSE, recursive = TRUE)
for (n in names(Tableaux)) {
  f <- file.path(args[2], paste0(n, ".csv"))
  write.csv(Tableaux[[n]], f, row.names = FALSE, na = "")
}
cat("exported", length(names(Tableaux)), "tables\n")
