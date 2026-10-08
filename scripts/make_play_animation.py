#!/usr/bin/env python3
"""Prototype of the pitch video: one football phase (defending team's teammate
arrows) rendered as GIF/MP4.
Usage: python scripts/make_play_animation.py <match_id> [--period 1] [--phase low_block] [--seconds 10] [--out outputs/media/play.gif]
"""
import argparse, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _paths import MATCHES, MEDIA
from movesync import SyncConfig
from movesync.core import pairwise
from movesync.io.skillcorner_football import HZ, load_match
from movesync.viz import animate_pairs


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("match_id"); ap.add_argument("--period", type=int, default=1)
    ap.add_argument("--phase", default="low_block"); ap.add_argument("--seconds", type=float, default=10)
    ap.add_argument("--out", default=str(MEDIA / "play.gif")); ap.add_argument("--min-run", type=float, default=2.0)
    ap.add_argument("--pose", default=None, help="pose parquet from `python -m movesync.pose`; adds gaze wedges and shoulder bars")
    ap.add_argument("--start-frame", type=int, default=None, help="override the phase search with an explicit provider frame")
    a = ap.parse_args()
    m = load_match(MATCHES / str(a.match_id), verbose=False)
    seg = m.segments[a.period]
    cfg = SyncConfig(hz=HZ, window_s=2.0, cmin=0.99, tau_max_s=2.0)
    cp = pairwise(seg, cfg)
    ph = seg.extra["phases"]
    pose_grids = None
    if a.pose:
        import pandas as pd
        from movesync.pose import yaw_grids
        pose_grids = yaw_grids(pd.read_parquet(a.pose), m)[a.period]
    cand = ph[(ph.team_out_of_possession_phase_type == a.phase) & (ph.duration >= a.seconds + 2)].copy()
    if a.start_frame is not None:
        cand = ph[(ph.frame_start <= a.start_frame) & (ph.frame_end >= a.start_frame)].copy()
    if not len(cand):
        raise SystemExit("no phase long enough")
    if a.start_frame is None:
        # prefer phases with arrows to show (long synchronous runs inside the defending team)
        # and, when pose is given, with good head-pose coverage
        from movesync.core import run_lengths
        sync = cp.sync(cfg.cmin) & cp.together
        runs = run_lengths(sync)
        team_i = np.array([seg.team[seg.row_of(int(i))] for i in cp.pairs[:, 0]])
        team_j = np.array([seg.team[seg.row_of(int(j))] for j in cp.pairs[:, 1]])
        score, cov, arrows = [], [], []
        for r in cand.itertuples():
            c0, c1 = int(r.frame_start) - seg.frame0, int(r.frame_end) - seg.frame0
            dt = [t for t in m.teams if t != int(r.team_in_possession_id)][0]
            k = (team_i == dt) & (team_j == dt)
            arr = ((sync[k, c0:c1 + 1]) & (runs[k, c0:c1 + 1] >= int(a.min_run * HZ))).any(axis=0).mean()
            cv = np.isfinite(pose_grids["head"][:, c0:c1 + 1]).mean() if pose_grids is not None else 1.0
            arrows.append(arr); cov.append(cv); score.append(arr * cv)
        cand["arrow_share"], cand["coverage"], cand["score"] = arrows, cov, score
        cand = cand.sort_values("score", ascending=False)
    r = cand.iloc[0]
    f0 = int(r.frame_start) - seg.frame0 + int(1 * HZ)
    f1 = min(f0 + int(a.seconds * HZ), int(r.frame_end) - seg.frame0)
    def_team = [t for t in m.teams if t != int(r.team_in_possession_id)][0]
    colors = {m.meta["home_team_id"]: "#d62828", m.meta["away_team_id"]: "#1d4ed8"}
    jersey = dict(zip(m.players.player_id, m.players.jersey))
    title = f"{m.teams[def_team]} defending in a {a.phase.replace('_', ' ')}\narrows point to the player who moves first (ringed); the tail is the one who follows"
    if pose_grids is not None:
        title += "\nwedge: where the head points (body pose); bar: the shoulder line"
    out = Path(a.out); out.parent.mkdir(parents=True, exist_ok=True)
    animate_pairs(seg, cp, cfg, "football", f0, f1, out, colors, jersey, team_filter=def_team,
                  min_run_frames=int(a.min_run * HZ), title=title, pose=pose_grids,
                  pitch_dims=(m.meta["pitch_length"] or 105, m.meta["pitch_width"] or 68))
    print(f"wrote {out} ({f1-f0} frames, phase index {r['index']}, {m.teams[def_team]} defending" + (f", frames with arrows {r['arrow_share']:.0%}, head-pose coverage {r['coverage']:.0%}" if "coverage" in r else "") + ")")


if __name__ == "__main__":
    main()
