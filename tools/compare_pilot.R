# Local analysis of QC-approved v0.6 or v0.7 batches. Print CSV to stdout.
# Rscript tools/compare_pilot.R arms control-dir recall-dir
# Rscript tools/compare_pilot.R slots analysis-dir
args <- commandArgs(trailingOnly = TRUE)
read_batch <- function(directory, name) {
  dat <- read.csv(file.path(directory, name), colClasses = "character",
                  na.strings = "", fileEncoding = "UTF-8-BOM")
  if (anyNA(dat$participant_id) || anyNA(dat$analysis_session_key) ||
      anyNA(dat$completed) || !all(as.logical(dat$completed)) ||
      length(unique(dat$experiment_id)) != 1L) stop("Use one complete, reviewed batch")
  dat
}

compare_arms <- function(a, b) {
  load_arm <- function(directory, arm) {
    x <- read_batch(directory, "multifaceted_summary.csv")
    if (!all(x$experiment_id %in% paste0("listening-", arm, "-v0.", 6:7)) ||
        !all(x$trials == "30") || anyDuplicated(x$participant_id))
      stop("Expected one complete session per learner in ", arm)
    x
  }
  control <- load_arm(a, "control")
  recall <- load_arm(b, "recall")
  if (sub("control", "recall", control$experiment_id[1]) != recall$experiment_id[1])
    stop("Do not mix pilot versions")
  if (length(intersect(control$participant_id, recall$participant_id)))
    stop("Independent arms must have disjoint participant IDs")
  outcomes <- c("lexical_tokens", "nj8_classified_tokens", "nj8_token_score",
                "nj8_type_score", "nj8_k2_percent_classified", "mean_rt1_onset_ms")
  if ("candidate_k2_types" %in% names(control))
    outcomes <- c(outcomes, "valid_production_tokens", "candidate_k2_types", "k2_percent_valid_types",
                  "extended_k2_types", "mean_subtlex_log_frequency")
  do.call(rbind, lapply(outcomes, function(field) {
    x <- na.omit(as.numeric(control[[field]]))
    y <- na.omit(as.numeric(recall[[field]]))
    ci <- c(NA_real_, NA_real_)
    if (min(length(x), length(y)) >= 2 && var(x) + var(y) > 0)
      ci <- t.test(y, x, var.equal = FALSE)$conf.int
    data.frame(outcome = field, n_A = length(x), n_B = length(y), mean_A = mean(x),
               mean_B = mean(y), B_minus_A = mean(y) - mean(x), low95 = ci[1], high95 = ci[2])
  }))
}

slot_models <- function(directory) {
  if (!requireNamespace("lme4", quietly = TRUE)) stop("Slot analysis requires lme4")
  dat <- read_batch(directory, "slot_outcomes.csv")
  ids <- unique(dat[c("participant_id", "analysis_session_key")])
  if (anyDuplicated(ids$participant_id) || anyDuplicated(ids$analysis_session_key) ||
      !all(table(dat$participant_id) == 120) || length(unique(dat$stimulus)) != 30 ||
      !setequal(dat$slot, as.character(1:4)) || anyNA(dat[c("stimulus", "slot")]) ||
      anyDuplicated(dat[c("participant_id", "stimulus", "slot")]))
    stop("Require one session with 30 cues × 4 slots per participant")
  dat$slot <- factor(dat$slot)
  dat$position <- (as.numeric(dat$presentation_order) - 15.5) / 10
  do.call(rbind, lapply(c("produced", "k2"), function(outcome) {
    d <- dat[!is.na(dat[[outcome]]), ]
    d$value <- as.numeric(d[[outcome]])
    if (!setequal(d$value, 0:1) || length(unique(d$participant_id)) < 2 ||
        length(unique(d$stimulus)) < 2 || length(unique(d$slot)) < 2)
      stop("Insufficient variation for ", outcome)
    fit <- lme4::glmer(value ~ slot + position + (1 | participant_id) + (1 | stimulus),
                      family = binomial, data = d, control = lme4::glmerControl(optimizer = "bobyqa"))
    est <- coef(summary(fit))
    msg <- fit@optinfo$conv$lme4$messages
    data.frame(outcome = outcome, n = nrow(d), excluded = nrow(dat) - nrow(d),
               term = rownames(est), log_odds = est[, 1], se = est[, 2],
               low95 = est[, 1] - 1.96 * est[, 2], high95 = est[, 1] + 1.96 * est[, 2],
               singular = lme4::isSingular(fit), optimizer_code = fit@optinfo$conv$opt,
               warnings = paste(msg, collapse = " | "), row.names = NULL)
  }))
}

if (length(args) == 3 && args[1] == "arms") {
  result <- compare_arms(args[2], args[3])
} else if (length(args) == 2 && args[1] == "slots") {
  result <- slot_models(args[2])
} else stop("Expected arms <control-dir> <recall-dir> or slots <analysis-dir>")
write.csv(result, row.names = FALSE, na = "")
