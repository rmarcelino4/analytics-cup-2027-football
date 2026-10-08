#!/usr/bin/env python3
"""Within-match split-half reliability of the lead share (period 1 vs period 2),
for teammates and opponents. Complements the across-match ICC.
Usage: python scripts/analysis_splithalf.py
"""
import argparse, sys
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _paths import MATCHES, ANALYSIS
from movesync import SyncConfig, BALL_ID
from movesync.core import pairwise, pair_scores


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--min-sync", type=int, default=200)
    a = ap.parse_args(); a.sport = "football"
    from movesync.io.skillcorner_football import HZ, load_match as load; root = MATCHES; pat = "*_tracking_extrapolated.jsonl"
    halves = ({1}, {2})
    cfg = SyncConfig(hz=HZ, window_s=2.0, cmin=0.99, tau_max_s=2.0)
    rows = []
    for d in sorted(root.glob("*")):
        if not d.is_dir() or d.name.startswith("."):
            continue
        if not list(d.glob(pat)):
            continue
        m = load(d, verbose=False)
        team_of = dict(zip(m.players.player_id, m.players.team_id))
        acc = {}
        for per, seg in m.segments.items():
            h = 0 if per in halves[0] else 1 if per in halves[1] else None
            if h is None:
                continue
            cp = pairwise(seg, cfg)
            sc = pair_scores(cp, cfg, seg.alive)
            for k, (i, j) in enumerate(cp.pairs):
                i, j = int(i), int(j)
                if BALL_ID in (i, j):
                    continue
                rel = "teammates" if team_of.get(i) == team_of.get(j) else "opponents"
                for focal, lead, foll in ((i, sc["lead_i_frames"][k], sc["lead_j_frames"][k]), (j, sc["lead_j_frames"][k], sc["lead_i_frames"][k])):
                    v = acc.setdefault((focal, rel, h), np.zeros(3))
                    v += [lead, foll, sc["sync_frames"][k]]
        for (pid, rel, h), (lead, foll, sync) in acc.items():
            if sync >= a.min_sync and lead + foll > 0:
                rows.append(dict(game=m.match_id, player_id=pid, rel=rel, half=h, lead_share=lead / (lead + foll), sync=sync))
        print(f"{m.match_id} done")
    df = pd.DataFrame(rows)
    out = ANALYSIS
    df.to_csv(out / "splithalf_lead_share.csv", index=False)
    for rel, g in df.groupby("rel"):
        w = g.pivot_table(index=["game", "player_id"], columns="half", values="lead_share").dropna()
        r = np.corrcoef(w[0], w[1])[0, 1]
        # Spearman-Brown for full-match reliability
        sb = 2 * r / (1 + r)
        rng = np.random.default_rng(0); b = []
        for _ in range(2000):
            idx = rng.integers(0, len(w), len(w)); b.append(np.corrcoef(w.iloc[idx, 0], w.iloc[idx, 1])[0, 1])
        print(f"{a.sport} {rel:10s}: n={len(w)} player-games; split-half r={r:.3f} [{np.percentile(b,2.5):.3f}, {np.percentile(b,97.5):.3f}]; Spearman-Brown {sb:.3f}")


if __name__ == "__main__":
    main()
