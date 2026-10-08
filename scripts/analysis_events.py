#!/usr/bin/env python3
"""Football: who moves whom inside SkillCorner's dynamic events.

Event-anchored dyads, the football counterpart of the basketball matchups:
  * on_ball_engagement : the ball carrier vs the defender engaging them
                         (pressing, pressure, counter_press, recovery_press);
  * pressing chains    : the first presser of a chain vs each later presser
                         (does the initiator move first?);
  * simultaneous engagements on the same carrier: rank-1 vs rank-2 presser;
  * off_ball_run       : the runner vs the ball carrier, by run type and by
                         whether the run was targeted / received / led to a shot.
Each event window is widened by 1 s on both sides. For each class and run
filter (all runs / >= 1 s / >= 2 s): share of synchronous time in which the
first-named player moves first (chance 0.5), mean signed delay, bootstrap CI
clustered by match.
Usage: python scripts/analysis_events.py
"""
import sys, time
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _paths import MATCHES, ANALYSIS
from movesync import SyncConfig, BALL_ID
from movesync.core import pairwise, run_lengths
from movesync.io.skillcorner_football import HZ, load_match, load_events

RUNS = {"r0": 0, "r1": int(1 * HZ), "r2": int(2 * HZ)}
PAD = int(1 * HZ)


def _ok(*vals):
    return all(v is not None and not (isinstance(v, float) and np.isnan(v)) for v in vals)


def dyad_rows(cp, seg, idx, a, b, f0, f1, label, extra, runs, sync):
    if not _ok(a, b, f0, f1):
        return []
    a, b, f0, f1 = int(a), int(b), int(f0), int(f1)
    key = (min(a, b), max(a, b)); k = idx.get(key)
    if k is None:
        return []
    a0, a1 = max(f0 - seg.frame0 - PAD, 0), min(f1 - seg.frame0 + PAD, seg.n_frames - 1)
    if a1 <= a0:
        return []
    out = []
    for tag, mr in RUNS.items():
        m = sync[k, a0:a1 + 1]
        if mr > 1:
            m = m & (runs[k, a0:a1 + 1] >= mr)
        n = int(m.sum())
        if n == 0:
            continue
        tau = cp.tau[k, a0:a1 + 1][m].astype(float) / HZ
        if key[0] != a:
            tau = -tau
        out.append(dict(label=label, run=tag, sync=n, a_leads=int((tau > 0).sum()), b_leads=int((tau < 0).sum()),
                        tau_sum=float(tau.sum()), **extra))
    return out


def main():
    cfg = SyncConfig(hz=HZ, window_s=2.0, cmin=0.99, tau_max_s=2.0)
    rows = []; t0 = time.time()
    for d in sorted(MATCHES.glob("*")):
        if not d.is_dir() or d.name.startswith(".") or not (d / f"{d.name}_tracking_extrapolated.jsonl").exists():
            continue
        m = load_match(d, verbose=False); ev = load_events(d)
        eng = ev[ev.event_type == "on_ball_engagement"]; run = ev[ev.event_type == "off_ball_run"]
        for per, seg in sorted(m.segments.items()):
            cp = pairwise(seg, cfg); sync = cp.sync(cfg.cmin) & cp.together
            runs = run_lengths(sync)
            idx = {(int(i), int(j)): k for k, (i, j) in enumerate(cp.pairs)}
            g = dict(game=m.match_id, period=per)
            e = eng[eng.period == per]
            for r in e.itertuples():
                rows += dyad_rows(cp, seg, idx, r.player_in_possession_id, r.player_id, r.frame_start, r.frame_end,
                                  f"carrier vs engaging defender", dict(g, kind=str(r.event_subtype)), runs, sync)
            # pressing chains: initiator vs later pressers
            ch = e[e.pressing_chain == True].dropna(subset=["pressing_chain_index", "index_in_pressing_chain"])
            for cid, c in ch.groupby("pressing_chain_index"):
                c = c.sort_values("index_in_pressing_chain")
                first = c.iloc[0]
                for r in c.iloc[1:].itertuples():
                    rows += dyad_rows(cp, seg, idx, first.player_id, r.player_id, first.frame_start, r.frame_end,
                                      "chain initiator vs later presser", dict(g, kind=f"chain len {int(first.pressing_chain_length)}"), runs, sync)
            # simultaneous engagements on the same carrier: rank 1 vs rank 2
            sim = e[e.simultaneous_defensive_engagement_same_target == True]
            for (pid_c, fs), s in sim.groupby(["player_in_possession_id", "frame_start"]):
                s = s.sort_values("simultaneous_defensive_engagement_same_target_rank")
                if len(s) >= 2:
                    a_, b_ = s.iloc[0], s.iloc[1]
                    rows += dyad_rows(cp, seg, idx, a_.player_id, b_.player_id, min(a_.frame_start, b_.frame_start), max(a_.frame_end, b_.frame_end),
                                      "first presser vs second presser (same carrier)", dict(g, kind=""), runs, sync)
            for r in run[run.period == per].itertuples():
                status = "received" if bool(r.received) else ("targeted, not received" if bool(r.targeted) else "not targeted")
                rows += dyad_rows(cp, seg, idx, r.player_id, r.player_in_possession_id, r.frame_start, r.frame_end,
                                  "runner vs ball carrier", dict(g, kind=status, subtype=str(r.event_subtype), shot=bool(r.lead_to_shot)), runs, sync)
        print(f"match {m.match_id} ({time.time()-t0:.0f}s)")
    df = pd.DataFrame(rows)
    df["kind"] = df["kind"].fillna(""); df["subtype"] = df.get("subtype", pd.Series(index=df.index, dtype=object)).fillna("")
    df.to_csv(ANALYSIS / "event_dyad_rows.csv", index=False)
    rng = np.random.default_rng(5)
    def summarise(d):
        games = d.game.unique()
        def stat(s):
            den = s.a_leads.sum() + s.b_leads.sum()
            return (s.a_leads.sum() / den if den else np.nan), s.tau_sum.sum() / s.sync.sum()
        est = stat(d); boots = []
        for _ in range(1000):
            pick = rng.choice(games, len(games), replace=True)
            boots.append(stat(pd.concat([d[d.game == gm] for gm in pick]))[0])
        return pd.Series(dict(n_dyads=len(d), n_games=len(games), sync_frames=int(d.sync.sum()), a_leads=est[0],
                              ci_low=np.nanpercentile(boots, 2.5), ci_high=np.nanpercentile(boots, 97.5), mean_tau_s=est[1]))
    summ = df.groupby(["label", "kind", "run"]).apply(summarise, include_groups=False).reset_index()
    summ.to_csv(ANALYSIS / "event_dyad_summary.csv", index=False)
    sub = df[df.label == "runner vs ball carrier"].groupby(["subtype", "kind", "run"]).apply(summarise, include_groups=False).reset_index()
    sub.to_csv(ANALYSIS / "event_run_subtypes.csv", index=False)
    pd.set_option("display.width", 220)
    print("\n== all runs (r0)"); print(summ[summ.run == "r0"].round(3).to_string(index=False))
    print("\n== runs >= 2 s (r2)"); print(summ[summ.run == "r2"].round(3).to_string(index=False))
    print("\n== off-ball run subtypes (r0, received vs not)"); print(sub[(sub.run == "r0") & (sub.n_dyads >= 30)].round(3).to_string(index=False))


if __name__ == "__main__":
    main()
