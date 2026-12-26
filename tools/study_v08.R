# Cross-session analyses on QC-approved v0.8 batches. Base R only.
read_batch <- function(paths, table = "multifaceted_summary.csv") {
  d <- do.call(rbind, lapply(strsplit(paths, ",", fixed=TRUE)[[1]], function(path)
    read.csv(file.path(path, table), colClasses="character", na.strings="", fileEncoding="UTF-8-BOM")))
  if (table == "external_criteria_linked.csv") {
    d <- d[d$link_status=="matched",]
    wave <- read_batch(paths)
    at <- match(d$analysis_session_key,wave$analysis_session_key)
    if (anyNA(at) || !all(d$participant_id==wave$participant_id[at] & d$experiment_id==wave$experiment_id[at]))
      stop("Use criterion matches from the same complete sessions")
  }
  if (!nrow(d) || anyNA(d$participant_id) || anyDuplicated(d$participant_id) ||
      !all(d$experiment_id %in% paste0("listening-", c("control","recall","wait","norm-x","norm-y"), "-v0.8")))
    stop("Expected one v0.8 session per participant in each wave")
  if (table == "multifaceted_summary.csv" && (!all(as.logical(d$completed)) || !all(d$trials == 30)))
    stop("Use complete, reviewed 30-cue sessions")
  d
}

# Two-way absolute agreement, single measurement. Columns are the two occasions.
absolute_icc <- function(x,y) {
  n <- length(x)
  if (n < 2 || (var((x+y)/2) == 0 && var(x-y) == 0)) return(NA_real_)
  person <- 2 * var((x+y)/2)
  occasion <- n * mean(x-y)^2 / 2
  error <- var(x-y)/2
  denom <- person+error+2*(occasion-error)/n
  if (denom==0) NA_real_ else (person-error)/denom
}

agreement <- function(x,y,draws=2000) {
  take <- is.finite(x) & is.finite(y)
  x <- x[take]
  y <- y[take]
  n <- length(x)
  diff <- y-x
  icc <- absolute_icc(x,y)
  ci <- c(NA_real_,NA_real_)
  boot_n <- 0
  if (is.finite(icc) && n >= 3) {
    boot <- replicate(draws, {
      i <- sample.int(n, n, replace=TRUE)
      absolute_icc(x[i],y[i])
    })
    boot_n <- sum(is.finite(boot))
    if (boot_n >= .95*draws) ci <- quantile(boot,c(.025,.975),na.rm=TRUE,names=FALSE)
  }
  data.frame(paired_n=n, missing=sum(!take), icc_A1=icc, low95=ci[1], high95=ci[2],
             valid_bootstraps=boot_n, mean_change=mean(diff), sem_within=sd(diff)/sqrt(2),
             agreement_low=mean(diff)-1.96*sd(diff), agreement_high=mean(diff)+1.96*sd(diff))
}

retest <- function(a,b,changes=NULL,ratings=FALSE) {
  if (!setequal(a$participant_id,b$participant_id)) stop("Match participants explicitly before pairing waves")
  b <- b[match(a$participant_id,b$participant_id),]
  if (ratings) {
    if (!all(a$analysis_session_key==b$analysis_session_key & a$experiment_id==b$experiment_id))
      stop("Compare ratings on the same sessions")
  } else {
    if (any(a$participant_session_id==b$participant_session_id)) stop("Repeated session, expected two occasions")
    if (any(a$experiment_id!=b$experiment_id & !(grepl("-norm-",a$experiment_id) & grepl("-norm-",b$experiment_id))))
      stop("Do not treat different reporting conditions as parallel forms")
  }
  sequence <- paste(a$experiment_id,b$experiment_id,sep=" to ")
  metrics <- c("nj8_token_score","candidate_k2_types","k2_percent_valid_types","extended_k2_types",
               "bnc_k2_heads","ngsl_k2_heads","majority_k2_heads","mean_subtlex_type_log_frequency")
  delta <- data.frame(participant_id=a$participant_id,sequence=sequence,
                      session_1=a$participant_session_id,session_2=b$participant_session_id)
  if (!ratings && "completed_at" %in% names(a) && "completed_at" %in% names(b)) {
    date <- function(d) as.Date(substr(d$completed_at,1,10))
    delta$interval_days_utc <- as.numeric(date(b)-date(a))
    if (anyNA(delta$interval_days_utc) || any(delta$interval_days_utc < 0)) stop("Check occasion dates")
    delta$outside_14_21_days <- delta$interval_days_utc < 14 | delta$interval_days_utc > 21
    if (any(delta$outside_14_21_days)) warning("Inspect retest intervals outside 14 to 21 UTC calendar days")
  }
  for (f in metrics) delta[[f]] <- as.numeric(b[[f]])-as.numeric(a[[f]])
  if (!is.null(changes)) {
    if (file.exists(changes)) stop("Choose a new differences file")
    write.csv(delta, changes, row.names=FALSE,na="")
  }
  set.seed(308)
  do.call(rbind,lapply(unique(sequence),function(g) {
    use <- sequence==g
    do.call(rbind,lapply(metrics,function(f)
      data.frame(comparison=if (ratings) "raters" else "occasions", sequence=g, score=f,
                 agreement(as.numeric(a[[f]][use]),as.numeric(b[[f]][use])))))
  }))
}

# Welch two one-sided tests. Limits use words, heads and milliseconds.
tost <- function(x,y,limit) {
  x <- x[is.finite(x)]
  y <- y[is.finite(y)]
  n <- length(x)
  m <- length(y)
  diff <- mean(y)-mean(x)
  a <- var(x)/n
  b <- var(y)/m
  lower <- upper <- p <- equivalent <- NA
  if (n>=2 && m>=2 && a+b>0) {
    se <- sqrt(a+b)
    df <- (a+b)^2/(a^2/(n-1)+b^2/(m-1))
    lower <- diff-qt(.95,df)*se
    upper <- diff+qt(.95,df)*se
    p <- max(pt((diff+limit)/se,df,lower.tail=FALSE),pt((diff-limit)/se,df))
    equivalent <- lower > -limit && upper < limit
  }
  data.frame(n_reference=n,n_comparison=m,difference=diff,margin=limit,
             low90=lower, high90=upper, tost_p=p,equivalent=equivalent)
}

compare_three <- function(batches,limits) {
  ids <- paste0("listening-",c("control","recall","wait"),"-v0.8")
  if (length(limits)!=3 || !all(is.finite(limits) & limits>0)) stop("Specify three positive raw margins")
  if (!all(mapply(function(d,id) all(d$experiment_id==id),batches,ids)) ||
      anyDuplicated(unlist(lapply(batches, function(x) x$participant_id))))
    stop("Use separate participants for A, B and C in that order")
  if (length(unique(batches[[3]]$wait_source))!=1) stop("Separate wait calibrations")
  if (!all(batches[[3]]$wait_source=="pilot_B")) warning("Rehearsal waits. No inference about matching.")
  outcomes <- c("valid_production_tokens","candidate_k2_types","mean_rt1_onset_ms")
  do.call(rbind,lapply(list(c(1,2),c(3,2),c(1,3)),function(pair)
    do.call(rbind,lapply(c(FALSE,TRUE),function(clean) {
      get <- function(index,f) {
        d <- batches[[index]]
        keep <- if (clean) as.numeric(d$technical_retry_trials)==0 & as.numeric(d$abnormal_exposures)==0 else rep(TRUE,nrow(d))
        as.numeric(d[[f]][keep])
      }
      do.call(rbind,lapply(seq_along(outcomes),function(i) {
        f <- outcomes[i]
        data.frame(contrast=paste(LETTERS[rev(pair)],collapse="-"), no_retries=clean,score=f,
                   wait_source=batches[[3]]$wait_source[1],
                   tost(get(pair[1],f),get(pair[2],f),limits[i]))
      }))
    }))))
}

# Separate training and held-out criterion-linked runs. All comparisons use the same complete cases.
models <- function(train,test,target) {
  if (length(intersect(train$participant_id,test$participant_id))) stop("Learner leakage across train and test")
  if (length(unique(c(train$experiment_id,test$experiment_id)))!=1) stop("Compare within one form")
  features <- c("nj8_token_score","candidate_k2_types","bnc_k2_heads","ngsl_k2_heads",
                "majority_k2_heads","mean_subtlex_type_log_frequency","valid_production_tokens")
  prepare <- function(d) {
    y <- d[c(features,paste0("criterion_",target))]
    names(y)[8] <- "criterion"
    y[] <- lapply(y,as.numeric)
    y[apply(is.finite(as.matrix(y)),1,all),]
  }
  a <- prepare(train)
  b <- prepare(test)
  if (min(nrow(a),nrow(b))<2) stop("Not enough matched cases")
  do.call(rbind,lapply(1:7,function(i) {
    variables <- if (i==7) features[c(7,6)] else features[i]
    fit <- lm(reformulate(variables,"criterion"),a)
    ok <- !anyNA(coef(fit)) && df.residual(fit)>0
    pred <- if(ok) predict(fit,b) else rep(NA_real_,nrow(b))
    data.frame(model=paste0("M",i),predictors=paste(variables,collapse=" + "),
               criterion=target, train_n=nrow(a),test_n=nrow(b), dropped_train=nrow(train)-nrow(a),
               dropped_test=nrow(test)-nrow(b),estimable=ok,
               intercept=unname(coef(fit)[1]),slope=unname(coef(fit)[2]),frequency_slope=unname(coef(fit)[3]),
               rmse=sqrt(mean((pred-b$criterion)^2)),mae=mean(abs(pred-b$criterion)),
               predicted_r=if(ok && sd(pred)>0 && sd(b$criterion)>0) cor(pred,b$criterion) else NA_real_,
               predicted_rho=if(ok && sd(pred)>0 && sd(b$criterion)>0)
                 cor(pred,b$criterion,method="spearman") else NA_real_)
  }))
}

if (sys.nframe()==0) {
  args <- commandArgs(trailingOnly=TRUE)
  if (length(args) %in% 3:4 && args[1] %in% c("retest","raters")) {
    result <- retest(read_batch(args[2]),read_batch(args[3]),if(length(args)==4) args[4],args[1]=="raters")
  } else if (length(args)==7 && args[1]=="arms") {
    result <- compare_three(lapply(args[2:4],read_batch),as.numeric(args[5:7]))
  } else if (length(args)==4 && args[1]=="models") {
    result <- models(read_batch(args[2],"external_criteria_linked.csv"),
                     read_batch(args[3],"external_criteria_linked.csv"),args[4])
  } else stop("Expected retest|raters wave1 wave2 [changes.csv], arms A B C token_margin type_margin ms_margin, or models train test criterion")
  write.csv(result,row.names=FALSE,na="")
}
