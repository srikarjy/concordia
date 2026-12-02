#!/usr/bin/env Rscript

# Retrieve only the public, processed CLL matrices and IGHV metadata needed by
# the declared benchmark. Raw EGA material, drugs, and mutation predictors are
# deliberately not downloaded or included in the derived benchmark.

args <- commandArgs(trailingOnly = TRUE)
output_dir <- if (length(args) >= 1) args[[1]] else "data/real/cll"
dir.create(output_dir, recursive = TRUE, showWarnings = FALSE)
cache_dir <- file.path(output_dir, "cache")
dir.create(cache_dir, recursive = TRUE, showWarnings = FALSE)

sources <- list(
  list(
    id = "MOFAdata_1.28.0",
    url = "https://bioconductor.org/packages/3.23/data/experiment/src/contrib/MOFAdata_1.28.0.tar.gz",
    sha256 = "f379023cb2b0b5e3a83d6b19c23858142baa2f3890fde3d7d7f5fa4ea6e06b1c",
    file = file.path(cache_dir, "MOFAdata_1.28.0.tar.gz")
  ),
  list(
    id = "BloodCancerMultiOmics2017_1.34.0",
    url = "https://bioconductor.org/packages/release/data/experiment/src/contrib/BloodCancerMultiOmics2017_1.34.0.tar.gz",
    sha256 = "4f8a9b87293213ff58fe83aab22558c0ab4db9f11dc548de814508876a11e8b8",
    file = file.path(cache_dir, "BloodCancerMultiOmics2017_1.34.0.tar.gz")
  )
)

for (source in sources) {
  if (!file.exists(source$file)) {
    download.file(source$url, source$file, mode = "wb", quiet = FALSE)
  }
  if (!file.exists(source$file) || file.info(source$file)$size == 0) {
    stop(paste("source download failed:", source$id))
  }
  source$archive_dir <- file.path(cache_dir, source$id)
  if (!dir.exists(source$archive_dir)) {
    untar(source$file, exdir = cache_dir)
  }
}

mofa <- file.path(cache_dir, "MOFAdata", "data")
blood <- file.path(cache_dir, "BloodCancerMultiOmics2017", "data")
load(file.path(mofa, "CLL_data.RData"))
load(file.path(blood, "patmeta.RData"))

ids <- colnames(CLL_data$mRNA)
labels <- patmeta[ids, "IGHV"]
keep <- !is.na(labels) & labels %in% c("M", "U")
if (sum(keep) != 188) stop("unexpected number of labeled CLL patients")

write_matrix <- function(matrix_value, name) {
  matrix_value <- matrix_value[, ids[keep], drop = FALSE]
  output <- as.data.frame(t(matrix_value), check.names = FALSE)
  output <- cbind(sample_id = rownames(output), output)
  names(output)[-1] <- paste0(name, "__", seq_len(ncol(output) - 1))
  write.table(output, file.path(output_dir, paste0(name, ".tsv")), sep = "\t", row.names = FALSE, quote = FALSE, na = "")
}

write_matrix(CLL_data$mRNA, "rna")
write_matrix(CLL_data$Methylation, "methylation")
metadata <- data.frame(
  sample_id = ids[keep],
  outcome = as.integer(labels[keep] == "M"),
  ighv_status = labels[keep],
  stringsAsFactors = FALSE
)
write.table(metadata, file.path(output_dir, "metadata.tsv"), sep = "\t", row.names = FALSE, quote = FALSE)

manifest <- c(
  "{",
  '  "dataset_id": "cll_mofa_bloodcancer_2017_ighv_v1",',
  '  "source_packages": ["MOFAdata_1.28.0", "BloodCancerMultiOmics2017_1.34.0"],',
  '  "source_sha256": {',
  paste0('    "MOFAdata_1.28.0": "', sources[[1]]$sha256, '",'),
  paste0('    "BloodCancerMultiOmics2017_1.34.0": "', sources[[2]]$sha256, '"'),
  "  },",
  '  "target": "IGHV_status",',
  '  "included_modalities": ["rna", "methylation"],',
  '  "excluded_modalities": ["drugs", "mutations"],',
  '  "labeled_patients": 188,',
  '  "class_counts": {"M": 104, "U": 84},',
  '  "license": "LGPL-3 package metadata; source and derived-data redistribution must be reviewed separately",',
  '  "raw_data_accession": "EGAS0000100174; not retrieved by this script",',
  '  "status": "candidate_derived_tables_retrieved_for_local_admission_review"',
  "}"
)
writeLines(manifest, file.path(output_dir, "retrieval-manifest.json"))
message("Wrote CLL derived matrices and metadata to ", output_dir)
