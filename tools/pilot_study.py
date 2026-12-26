"""v0.8 block allocation, wait calibration, independent checks and stratified evidence."""
import argparse
import csv
import json
import random
import statistics
from collections import defaultdict
from pathlib import Path

from evidence_v08 import EXPERIMENTS, norm_tables, percentage

ROOT = Path(__file__).resolve().parents[1]
ARMS = {"A":"control", "B":"recall", "C":"wait", "X":"norm-x", "Y":"norm-y"}
MODES = {"form":"independent_hearing", "dictation":"independent_dictation",
         "audio_meaning":"independent_meaning", "written_meaning":"independent_written"}
RULES = ("strict","inclusive","explanation","adjudicated")


def read(path):
    with path.open(encoding="utf-8-sig",newline="") as f:
        return list(csv.DictReader(f))


def write(path, rows, fields=()):
    with path.open("x",encoding="utf-8",newline="") as f:
        columns = list(dict.fromkeys(k for r in rows for k in r)) if rows else fields
        w = csv.DictWriter(f,fieldnames=columns)
        w.writeheader()
        w.writerows(rows)


def identifier(arm):
    return "listening-"+ARMS[arm]+"-v0.8"


def roster(rows):
    people = {}
    for r in rows:
        pid = r["participant_id"].strip()
        level = r["proficiency"].strip()
        if not pid or pid in people or level in ("","all"):
            raise ValueError("Expected unique participant IDs with nonempty proficiency strata other than all")
        people[pid] = dict(r, participant_id=pid, proficiency=level)
    if not people:
        raise ValueError("Empty roster")
    return people


def assign(rows, design, seed):
    choices = {"arms":["A","B","C"],"retest":["XX","XY","YX","YY"],"norms":["X","Y"]}[design]
    groups = defaultdict(list)
    for r in roster(rows).values():
        groups[r["proficiency"]].append(r["participant_id"])
    rng = random.Random(seed)
    out = []
    for group, pids in sorted(groups.items()):
        rng.shuffle(pids)
        for i,pid in enumerate(pids):
            if i % len(choices)==0:
                rng.shuffle(choices)
            sequence = choices[i%len(choices)]
            out.append(dict(participant_id=pid,proficiency=group,sequence=sequence,seed=seed,
                            wave1=identifier(sequence[0]),wave2=identifier(sequence[1]) if len(sequence)==2 else ""))
    return out


def calibration(trials):
    sessions = defaultdict(set)
    for r in trials:
        sessions[r["participant_id"]].add(r["stimulus"])
    if len(trials)!=30*len(sessions) or any(len(words)!=30 for words in sessions.values()):
        raise ValueError("Use a single complete pilot session per learner")
    if any(r["experiment_id"]!=identifier("B") for r in trials):
        raise ValueError("Use the immediate-report pilot only")
    ms = sorted(int(r["report_rt_ms"]) for r in trials if r["completed"]=="True" and
                r["exposure_ok"]=="True" and int(r["report_rt_ms"])>0)
    if not ms:
        raise ValueError("No completed single-play report durations")
    # Equal-probability bins with the empirical midpoint quantile in each.
    return dict(waitSource="pilot_B", waitScheduleMs=[ms[(2*i+1)*len(ms)//60] for i in range(30)],
                calibrationTrials=len(ms))


def join_checks(trials, paths):
    lookup = {(r["participant_id"],r["experiment_id"],r["stimulus"]):r for r in trials}
    seen = set()
    for path in paths:
        rows = read(path)
        if (len(rows)!=30 or len({(r["participant_id"],r["experiment_id"],r["mode"]) for r in rows})!=1
                or {r["position"] for r in rows}!={str(i) for i in range(1,31)}):
            raise ValueError(f"Expected one complete independent check per file: {path}")
        for r in rows:
            key = r["participant_id"],r["experiment_id"],r["stimulus"]
            mode = r["mode"]
            if key not in lookup or mode not in MODES or (key,mode) in seen:
                raise ValueError(f"Unmatched or duplicate independent check: {key} {mode}")
            seen.add((key,mode))
            score = r["score"]
            if r["unknown"]=="true":
                if score!="0" or r["answer"]:
                    raise ValueError(f"Inconsistent unknown for {key}")
            elif mode.endswith("meaning"):
                if score and (score not in ("0","1") or not r["reviewer"].strip()):
                    raise ValueError(f"Record 0/1 and reviewer for a rated Japanese answer: {key}")
            elif score != str(int(r["answer"].lower()==r["stimulus"])):
                raise ValueError(f"Incorrect automatic score: {key}")
            if int(r["technical_retries"])==0:
                lookup[key][MODES[mode]]=score


def check_summary(trials):
    groups = defaultdict(list)
    for r in trials:
        for group in ("all", r["proficiency"]):
            groups[r["experiment_id"],group,r["stimulus"]].append(r)
    out = []
    for (arm,level,cue),rows in sorted(groups.items()):
        for field in MODES.values():
            obs = [r for r in rows if r.get(field,"")!=""]
            pairs = [r for r in obs if "identified" in r and r["exposure_ok"]=="True"]
            hits = sum(r["identified"]=="True" and r[field]=="1" for r in pairs)
            out.append(dict(experiment_id=arm,proficiency=level,cue=cue,measure=field,n=len(obs),
                accuracy_pct=percentage(sum(int(r[field]) for r in obs),len(obs)),paired_n=len(pairs),both=hits,
                report_only=sum(r["identified"]=="True" for r in pairs)-hits,
                check_only=sum(r[field]=="1" for r in pairs)-hits,
                neither=sum(r[field]=="0" and r["identified"]=="False" for r in pairs)))
    return out


def sensitivity(trials):
    """Separate original response policies from the randomized follow-up comparison."""
    groups = defaultdict(list)
    for r in trials:
        if not r.get("check_group") or r["meaning_outcome"]=="incomplete":
            continue
        for level in ("all",r["proficiency"]):
            for cue in ("all",r["stimulus"]):
                for group in ("all",r["check_group"]):
                    base = r["experiment_id"],level,cue,group
                    groups[(*base,"all_responses")].append((r,1))
                    if r["check_format"]:
                        # Equal randomization to four formats, conditional on selection.
                        groups[(*base,r["check_format"])].append((r,4/float(r["check_probability"])))
    out = []
    for (arm,level,cue,group,fmt),records in sorted(groups.items()):
        def rate(pairs,positive):
            return percentage(sum(w for r,w in pairs if positive(r)),sum(w for r,w in pairs))
        for rule in RULES:
            field = "meaning_"+rule
            obs = [(r,w) for r,w in records if r[field]!=""]
            known = [(r,w) for r,w in obs if r.get("identified")=="True" and r[field]=="True"
                     and r["production"]!="unresolved"]
            paired = [(r,w) for r,w in obs if r.get("independent_meaning","")!=""]
            objective = [(r,w) for r,w in records if r["check_correct"]!=""]
            rt = [int(r["clarification_rt_ms"]) for r,_ in records if r["clarification_rt_ms"]]
            sampled = fmt!="all_responses"
            out.append(dict(experiment_id=arm,proficiency=level,cue=cue,group=group,format=fmt,rule=rule,
                n=len(records),rated_n=len(obs),weight_sum=sum(w for _,w in records),
                support_pct=rate(obs,lambda r:r[field]=="True"),
                indeterminate_pct=rate(records,lambda r:r["meaning_outcome"]=="indeterminate"),
                additional_unknown_pct=rate(records,lambda r:r["clarification_unknown"]=="True") if sampled else "",
                median_ms_unweighted=statistics.median(rt) if sampled and rt else "",
                objective_n=len(objective) if sampled else "",
                correct_pct=rate(objective,lambda r:r["check_correct"]=="1") if sampled else "",
                classifiable_known_n=len(known) if arm==identifier("B") else "",
                nonproduction_pct=rate(known,lambda r:r["production"]!="k2_plus"),
                independent_n=len(paired),
                agreement_pct=rate(paired,lambda r:(r[field]=="True")==(r["independent_meaning"]=="1"))))
    return out


def collect(batches, people):
    trials, stats, sessions = [], [], set()
    for path in batches:
        rows = read(path/"trial_evidence.csv")
        arms = {r["experiment_id"] for r in rows}
        if len(arms)!=1 or not arms <= EXPERIMENTS:
            raise ValueError("Use one v0.8 form per analysis directory")
        groups = defaultdict(list)
        for r in rows:
            groups[r["participant_id"]].append(r)
        for pid, group in groups.items():
            arm = group[0]["experiment_id"]
            if pid in sessions or pid not in people or people[pid].get("wave1",arm)!=arm:
                raise ValueError(f"Repeated, missing or incorrectly assigned participant: {pid}")
            sessions.add(pid)
            if (len({r["analysis_session_key"] for r in group})!=1 or len(group)!=30
                    or len({r["stimulus"] for r in group})!=30 or any(r["completed"]!="True" for r in group)):
                raise ValueError(f"Use one completed 30-item session for {pid}")
            for r in group:
                r["proficiency"] = people[pid]["proficiency"]
                for field in MODES.values():
                    r[field]=""
                trials.append(r)
        stats.extend(read(path/"item_diagnostics.csv"))
    return trials, stats


def summarize(args):
    data, stats = collect(args.batches,roster(read(args.roster)))
    join_checks(data,args.checks)
    arms = {r["experiment_id"] for r in data}
    screening = arms=={identifier("X"),identifier("Y")}
    if not screening and not arms <= {identifier(a) for a in "ABC"}:
        raise ValueError("Supply both screening forms, or separate A/B/C study batches")
    tables = {"linked_checks":data,"check_summary":check_summary(data)}
    if screening:
        pairs,cues = norm_tables(data,stats)
        tables.update(norm_pairs=pairs,norm_cues=cues)
        for field in ("p_first","p_any"):
            tables[field] = [dict(cue=r["cue"],response=r["response"],strength=r[field])
                             for r in pairs if r["proficiency"]=="all" and r[field]!=""]
    else:
        tables["meaning_sensitivity"] = sensitivity(data)
    args.output.mkdir(parents=True,exist_ok=False)
    for name,rows in tables.items():
        write(args.output/(name+".csv"),rows,["cue","response","strength"] if name.startswith("p_") else ["cue"])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    tasks = p.add_subparsers(dest="task",required=True)
    a = tasks.add_parser("assign")
    a.add_argument("design",choices=["arms","norms","retest"])
    a.add_argument("roster",type=Path)
    a.add_argument("output",type=Path)
    a.add_argument("--seed",type=int,required=True)
    c = tasks.add_parser("calibrate")
    c.add_argument("batch",type=Path)
    c.add_argument("output",type=Path)
    s = tasks.add_parser("summarize")
    s.add_argument("roster",type=Path)
    s.add_argument("output",type=Path)
    s.add_argument("batches",type=Path,nargs="+")
    s.add_argument("--checks",type=Path,nargs="+",default=[])
    args = p.parse_args()
    if args.task=="assign":
        write(args.output,assign(read(args.roster),args.design,args.seed))
    elif args.task=="calibrate":
        template = json.loads((ROOT/"configs/listening-wait-v0.8.json").read_text())
        template.update(calibration(read(args.batch/"trial_evidence.csv")))
        with args.output.open("x",encoding="utf-8") as f:
            json.dump(template,f,indent=2,ensure_ascii=False)
            f.write("\n")
    else:
        summarize(args)


if __name__=="__main__":
    main()
