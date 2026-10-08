#!/usr/bin/env python3
"""Football: who moves whom inside SkillCorner's dynamic events.

Event-anchored dyads, the football counterpart of the basketball matchups,
built with the generic `movesync.events` API (anchors -> dyad_lead -> summarise):
  * on_ball_engagement : ball carrier vs the defender engaging them, by subtype;
  * pressing chains    : the first presser of a chain vs each later presser;
  * simultaneous engagements on the same carrier: rank-1 vs rank-2 presser;
  * off_ball_run       : runner vs ball carrier, by run type and outcome.
Windows widened by 1 s on both sides; run filters r0 (all synchronous runs),
r1 (>= 1 s), r2 (>= 2 s); bootstrap CI clustered by match.
Usage: python scripts/analysis_events.py
"""
import sys, time
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _paths import MATCHES, ANALYSIS, ROOT
from movesync import SyncConfig
from movesync.cache import couplings_for
from movesync.events import anchors_from_events, dyad_lead, summarise
from movesync.io.skillcorner_football import HZ, load_match, load_events

RUNS = {"r0": 0.0, "r1": 1.0, "r2": 2.0}


def anchors_for(ev: pd.DataFrame) -> pd.DataFrame:
    eng = ev[ev.event_type == "on_ball_engagement"]
    a1 = anchors_from_events(eng, a="player_in_possession_id", b="player_id", keep=["event_subtype"])
    a1["label"] = "carrier vs engaging defender"; a1["kind"] = a1.pop("event_subtype").astype(str)
    rows = []
    ch = eng[eng.pressing_chain == True].dropna(subset=["pressing_chain_index", "index_in_pressing_chain"])
    for (per, cid), c in ch.groupby(["period", "pressing_chain_index"]):
        c = c.sort_values("index_in_pressing_chain"); first = c.iloc[0]
        for r in c.iloc[1:].itertuples():
            rows.append(dict(period=int(per), frame_start=int(first.frame_start), frame_end=int(r.frame_end), a=int(first.player_id), b=int(r.player_id),
                             label="chain initiator vs later presser", kind=f"chain len {int(first.pressing_chain_length)}"))
    sim = eng[eng.simultaneous_defensive_engagement_same_target == True]
    for (per, pid_c, fs), s in sim.groupby(["period", "player_in_possession_id", "frame_start"]):
        s = s.sort_values("simultaneous_defensive_engagement_same_target_rank")
        if len(s) >= 2:
            x, y = s.iloc[0], s.iloc[1]
            rows.append(dict(period=int(per), frame_start=int(min(x.frame_start, y.frame_start)), frame_end=int(max(x.frame_end, y.frame_end)),
                             a=int(x.player_id), b=int(y.player_id), label="first presser vs second presser (same carrier)", kind=""))
    run = ev[ev.event_type == "off_ball_run"]
    a3 = anchors_from_events(run, a="player_id", b="player_in_possession_id", keep=["event_subtype", "targeted", "received", "lead_to_shot"])
    a3["label"] = "runner vs ball carrier"
    a3["kind"] = np.where(a3.received.astype(bool), "received", np.where(a3.targeted.astype(bool), "targeted, not received", "not targeted"))
    a3["subtype"] = a3.pop("event_subtype").astype(str); a3["shot"] = a3.pop("lead_to_shot").astype(bool); a3 = a3.drop(columns=["targeted", "received"])
    return pd.concat([a1, pd.DataFrame(rows), a3], ignore_index=True)


def main():
    cfg = SyncConfig(hz=HZ, window_s=2.0, cmin=0.99, tau_max_s=2.0)
    parts, t0 = [], time.time()
    for d in sorted(MATCHES.glob("*")):
        if not d.is_dir() or d.name.startswith(".") or not (d / f"{d.name}_tracking_extrapolated.jsonl").exists():
            continue
        m = load_match(d, verbose=False)
        cps = couplings_for(m, cfg, ROOT / "outputs" / "cache")
        anchors = anchors_for(load_events(d))
        for tag, min_run in RUNS.items():
            t = dyad_lead(m, cps, anchors, cfg, pad_s=1.0, min_run_s=min_run)
            t["run"] = tag; parts.append(t)
        print(f"match {m.match_id} ({time.time()-t0:.0f}s)")
    df = pd.concat(parts, ignore_index=True)
    df["kind"] = df.kind.fillna(""); df["subtype"] = df.get("subtype", pd.Series(index=df.index, dtype=object)).fillna("")
    df.to_csv(ANALYSIS / "event_dyad_rows.csv", index=False)

    def legacy(s):   # column names shared with the figure script
        return s.rename(columns={"lead_share": "a_leads", "n_anchors": "n_dyads", "n_clusters": "n_games"})
    summ = legacy(summarise(df, by=["label", "kind", "run"], seed=5)); summ.to_csv(ANALYSIS / "event_dyad_summary.csv", index=False)
    sub = legacy(summarise(df[df.label == "runner vs ball carrier"], by=["subtype", "kind", "run"], seed=5)); sub.to_csv(ANALYSIS / "event_run_subtypes.csv", index=False)
    pd.set_option("display.width", 220)
    print("\n== all runs (r0)"); print(summ[summ.run == "r0"].round(3).to_string(index=False))
    print("\n== off-ball run subtypes (r0)"); print(sub[(sub.run == "r0") & (sub.n_dyads >= 30)].round(3).to_string(index=False))


if __name__ == "__main__":
    main()
