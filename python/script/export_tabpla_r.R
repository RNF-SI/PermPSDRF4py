args <- commandArgs(trailingOnly = TRUE)
if (length(args) < 2) {
  stop("Usage: Rscript export_tabpla_r.R <psdrfTablesElaboreesPlac.Rdata> <out_dir>")
}
load(args[1])
out_dir <- args[2]
dir.create(out_dir, showWarnings = FALSE, recursive = TRUE)
for (n in names(TabPla)) {
  f <- file.path(out_dir, paste0(n, ".csv"))
  write.csv(TabPla[[n]], f, row.names = FALSE, na = "")
}
cat("exported", length(names(TabPla)), "tables\n")
