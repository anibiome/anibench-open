# Turn the two public releases into plain tables. Called by fetch.py after the hashes match.
args <- commandArgs(trailingOnly = TRUE)
Sys.umask("0077")
source <- args[[1]]
out <- file.path(args[[2]], "ipop")
tpe <- file.path(args[[2]], "tpe")
dir.create(out, showWarnings = FALSE)
dir.create(tpe, showWarnings = FALSE)

# The plasma-exchange trial: one table per layer, plus who was in which arm.
for (f in setdiff(list.files(source, "[.]rds$"), "epi.rds"))
  write.csv(readRDS(file.path(source, f)), file.path(tpe, sub("rds$", "csv", f)), row.names = FALSE)
arms <- unique(readRDS(file.path(source, "epi.rds"))[, c("patient", "group")])
arms$group <- gsub("\n", " ", arms$group)
write.csv(arms, file.path(tpe, "groups.csv"), row.names = FALSE)

# iPOP.
e <- new.env()
load(file.path(source, "Multi_Omics_Seasonal.RData"), envir = e)
mapping <- list(
 clinical=c("clinical_labs_Data", "Clinical_labs_annotation_colData"),
 cytokines=c("Cytokines_df_Data", "Cytokines_annotation_colData"),
 gut=c("gut_df_Data", "Gut_annotation_colData"),
 nasal=c("Nasal_df_Data", "Nasal_annotation_colData"),
 metabolites=c("Metabolomics_df_Data", "Metabolomics_annotation_colData"),
 proteins=c("Proteomics_df_Data", "Proteomics_annotation_colData"),
 rna=c("RNA_df_Data", "RNA_annotation_colData")
)
for (name in names(mapping)) {
  pair <- mapping[[name]]
  d <- e[[pair[[1]]]]
  a <- e[[pair[[2]]]]
  # The source author's seasonality_gamm.R binds annotations and features by
  # position with cbind(ids, genes). Source values have sequential row names;
  # annotations retain separate source labels. This is source-declared pairing,
  # not a newly inferred match based on similar biological values.
  stopifnot(nrow(d)==nrow(a))
  stopifnot(identical(rownames(d),as.character(seq_len(nrow(d)))))
  stopifnot(!anyDuplicated(rownames(a)))
  d <- cbind(source_row=rownames(a),d)
  a <- cbind(source_row=rownames(a),a)
  # Preserve the source POSIX instant, independent of the machine's timezone.
  stopifnot(inherits(a$Date,"POSIXct"))
  a$Date <- format(a$Date, "%Y-%m-%dT%H:%M:%OS6Z", tz="UTC")
  for (kind in c("values","annotation")) {
    obj <- if(kind=="values") d else a
    con <- gzfile(file.path(out,paste0(name,"_",kind,".csv.gz")), "wt")
    write.csv(obj,con,row.names=FALSE,na="")
    close(con)
  }
}
