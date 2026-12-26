# Deterministic controls for analysis only. No learner data.
source("tools/study_v08.R")
x <- 1:20
stopifnot(absolute_icc(x,x)==1, is.na(absolute_icc(1,1)), is.na(absolute_icc(x*0,x*0)))
shift <- agreement(x,x+4,100)
stopifnot(isTRUE(all.equal(shift$icc_A1, 2*var(x)/(2*var(x)+16))),
          shift$mean_change==4, shift$sem_within==0, shift$low95<shift$high95)
stopifnot(tost(x,x,5)$equivalent,!tost(x,x+10,5)$equivalent,is.na(tost(1,1,1)$equivalent))
batch <- function(name) data.frame(participant_id=paste(name,x),participant_session_id=paste(name,x,1),
  experiment_id=paste0("listening-",name,"-v0.8"),analysis_session_key=paste(name,x,1),
  nj8_token_score=x+5,candidate_k2_types=x,k2_percent_valid_types=x*2,extended_k2_types=x+1,
  bnc_k2_heads=x+2,ngsl_k2_heads=x+3,majority_k2_heads=x+1,mean_subtlex_type_log_frequency=4-x/10,
  valid_production_tokens=30+x%%4,mean_rt1_onset_ms=2000+x*20,technical_retry_trials=as.numeric(x==1),
  abnormal_exposures=as.numeric(x==1),wait_source="pilot_B",criterion_pvlt=2*x+10)
a <- batch("norm-x")
b <- a[20:1,]
b$participant_session_id <- paste(b$participant_id,2)
b$experiment_id <- "listening-norm-y-v0.8"
b$mean_subtlex_type_log_frequency[1] <- NA
result <- retest(a,b)
stopifnot(all(result$icc_A1==1),result$paired_n[8]==19,
          inherits(try(retest(a,a),silent=TRUE),"try-error"),
          inherits(try(models(a,a,"pvlt"),silent=TRUE),"try-error"))
b <- a
b$participant_id <- paste("new",x)
fit <- models(a,b,"pvlt")
stopifnot(nrow(fit)==7,all(fit$estimable),max(fit$rmse)<1e-9,all(abs(fit$predicted_rho-1)<1e-8))
arms <- lapply(c("control","recall","wait"),batch)
test <- compare_three(arms,c(3,6,300))
stopifnot(nrow(test)==18,all(test$n_comparison==ifelse(test$no_retries,19,20)))
cat("Retest, missing pairs, contrasts and independent prediction OK\n")
