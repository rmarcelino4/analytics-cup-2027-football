#!/usr/bin/env python3
"""Football, match 1925299 (the match with SkillCorner body pose): does seeing
come before following?

Inputs: the pose angles extracted by `python -m movesync.pose` (head,
shoulders, hips yaw per player and tracking frame) and the cached couplings.

  1. Vision and following. For every synchronous run of >= 1 s between two
     players in which one leads (A) and the other follows (B), take the frames
     from 1 s before the run to its start and ask whether A lies inside B's
     head-direction cone (|angle| <= 60 deg) and whether B lies inside A's.
     Null: the same question with A replaced by a random other player on the
     pitch at the same frames. Reported as shares with a bootstrap CI over runs.
  2. Scanning and leading. Per player: scans per minute (head yaw change
     >= 60 deg within 0.5 s, from the pose) against the lead share vs teammates
     and vs opponents (ball in play).
  3. Facing while pressing. In on_ball_engagement dyads: angle between the
     defender's shoulders and their velocity direction, and between the
     defender's head and the direction to the carrier.
Usage: python scripts/analysis_pose.py [--match 1925299]
"""
import argparse, sys
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _paths import MATCHES, ANALYSIS, ROOT
from movesync import SyncConfig, BALL_ID
from movesync.cache import couplings_for
from movesync.core import run_lengths
from movesync.io.skillcorner_football import HZ, load_match, load_events
from movesync.leadership import player_profile
from movesync.aggregate import pair_table
from movesync.context import standard_contexts

CONE = np.radians(60.0)


def wrap(a):
    return (a + np.pi) % (2 * np.pi) - np.pi


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--match", type=int, default=1925299); ap.add_argument("--pose", default=None)
    a = ap.parse_args()
    pose_path = Path(a.pose) if a.pose else ROOT / "outputs" / "pose" / f"pose_{a.match}.parquet"
    pose = pd.read_parquet(pose_path)
    m = load_match(MATCHES / str(a.match), verbose=False)
    cfg = SyncConfig(hz=HZ, window_s=2.0, cmin=0.99, tau_max_s=2.0)
    cps = couplings_for(m, cfg, ROOT / "outputs" / "cache")
    rng = np.random.default_rng(1)
    out = ANALYSIS

    # head yaw on the (period, player, column) grid
    head = {}
    for per, seg in m.segments.items():
        p = pose[pose.period == per]
        H = np.full((len(seg.ids), seg.n_frames), np.nan)
        row = {int(pid): r for r, pid in enumerate(seg.ids)}
        for r in p.itertuples():
            k = int(r.tracking_frame) - seg.frame0
            if r.player_id in row and 0 <= k < seg.n_frames:
                H[row[r.player_id], k] = r.head_yaw
        head[per] = H
        print(f"period {per}: pose coverage of player-frames (players, ball in play) = {np.isfinite(H[[i for i, pid in enumerate(seg.ids) if pid != BALL_ID]][:, seg.alive]).mean():.3f}")

    # ---------- 1. vision and following
    rows = []
    for per, seg in m.segments.items():
        cp, H = cps[per], head[per]
        sync = cp.sync(cfg.cmin) & cp.together & seg.alive[None, :]
        runs = run_lengths(sync)
        players = [i for i, pid in enumerate(seg.ids) if pid != BALL_ID]
        for k, (i, j) in enumerate(cp.pairs):
            ri, rj = seg.row_of(int(i)), seg.row_of(int(j))
            s = sync[k] & (runs[k] >= int(1.0 * HZ))
            d = np.diff(np.concatenate([[0], s.astype(np.int8), [0]]))
            for st in np.where(d == 1)[0]:
                tau = cp.tau[k, st]
                if tau == 0:
                    continue
                lead, foll = (ri, rj) if tau > 0 else (rj, ri)
                w = slice(max(st - int(1.0 * HZ), 0), st + 1)
                def in_cone(viewer, target):
                    dx = seg.x[target, w] - seg.x[viewer, w]; dy = seg.y[target, w] - seg.y[viewer, w]
                    ang = np.abs(wrap(np.arctan2(dy, dx) - H[viewer, w]))
                    ok = np.isfinite(ang)
                    return float(np.mean(ang[ok] <= CONE)) if ok.sum() >= 3 else np.nan
                other = rng.choice([r for r in players if r not in (lead, foll)])
                rows.append(dict(period=per, start=st, leader=int(seg.ids[lead]), follower=int(seg.ids[foll]),
                                 same_team=seg.team[lead] == seg.team[foll],
                                 follower_sees_leader=in_cone(foll, lead), leader_sees_follower=in_cone(lead, foll),
                                 follower_sees_random=in_cone(foll, other), leader_sees_random=in_cone(lead, other)))
    v = pd.DataFrame(rows); v.to_csv(out / f"pose_vision_runs_{a.match}.csv", index=False)
    def ci(x):
        x = x.dropna().to_numpy(); b = [x[rng.integers(0, len(x), len(x))].mean() for _ in range(2000)]
        return x.mean(), np.percentile(b, 2.5), np.percentile(b, 97.5), len(x)
    print("\n1. share of the second before a run in which the viewer's head points within 60 deg of the target")
    for rel, g in (("all pairs", v), ("teammates", v[v.same_team]), ("opponents", v[~v.same_team])):
        for col in ("follower_sees_leader", "leader_sees_follower", "follower_sees_random", "leader_sees_random"):
            mn, lo, hi, n = ci(g[col]); print(f"  {rel:10s} {col:22s} {mn:.3f} [{lo:.3f}, {hi:.3f}]  n={n}")

    # ---------- 2. scanning and leading
    scans = []
    for per, seg in m.segments.items():
        H = head[per]
        for r, pid in enumerate(seg.ids):
            if pid == BALL_ID:
                continue
            h = H[r]; ok = np.isfinite(h) & seg.alive
            lag = int(0.5 * HZ)
            dh = np.abs(wrap(h[lag:] - h[:-lag])); both = ok[lag:] & ok[:-lag]
            n_scan = int(((dh >= np.radians(60)) & both).sum())
            # count a scan once per burst
            sc = (dh >= np.radians(60)) & both
            bursts = int((np.diff(np.concatenate([[0], sc.astype(np.int8)])) == 1).sum())
            minutes = both.sum() / HZ / 60
            scans.append(dict(period=per, player_id=int(pid), scans=bursts, minutes_with_pose=minutes))
    sc = pd.DataFrame(scans).groupby("player_id").agg(scans=("scans", "sum"), minutes=("minutes_with_pose", "sum")).reset_index()
    sc["scans_per_min"] = sc.scans / sc.minutes
    ctx = {per: standard_contexts(seg, list(m.teams), phases=False) for per, seg in m.segments.items()}
    pairs = pair_table(m, cps, cfg, ctx)
    prof = player_profile(pairs, "alive", "r0")
    ls = prof.pivot_table(index="player_id", columns="partners", values="lead_share").reset_index()
    sc = sc.merge(ls, on="player_id", how="inner"); sc["name"] = sc.player_id.map(lambda p: m.name_of(int(p))); sc["role"] = sc.player_id.map(lambda p: m.role_of(int(p)))
    sc = sc[sc.minutes >= 10]
    sc.to_csv(out / f"pose_scanning_lead_{a.match}.csv", index=False)
    print(f"\n2. scanning vs leading ({len(sc)} players with >= 10 min of pose):")
    for col in ("teammates", "opponents"):
        r = np.corrcoef(sc.scans_per_min, sc[col])[0, 1]; print(f"   corr(scans/min, lead share vs {col}) = {r:.3f}")
    print(sc.sort_values("scans_per_min", ascending=False)[["name", "role", "scans_per_min", "teammates", "opponents", "minutes"]].round(3).to_string(index=False))

    # ---------- 3. facing while pressing
    ev = load_events(MATCHES / str(a.match)); eng = ev[ev.event_type == "on_ball_engagement"]
    sh = {}
    for per, seg in m.segments.items():
        p = pose[pose.period == per]; S = np.full((len(seg.ids), seg.n_frames), np.nan); row = {int(pid): r for r, pid in enumerate(seg.ids)}
        for r in p.itertuples():
            k = int(r.tracking_frame) - seg.frame0
            if r.player_id in row and 0 <= k < seg.n_frames:
                S[row[r.player_id], k] = r.shoulders_yaw
        sh[per] = S
    fac = []
    for r in eng.itertuples():
        seg = m.segments[int(r.period)]
        try:
            dfn, car = seg.row_of(int(r.player_id)), seg.row_of(int(r.player_in_possession_id))
        except KeyError:
            continue
        a0, a1 = seg.frames_to_cols([r.frame_start, r.frame_end]); w = slice(a0, a1 + 1)
        vx = np.gradient(seg.x[dfn].astype(float), 1 / HZ); vy = np.gradient(seg.y[dfn].astype(float), 1 / HZ)
        move = np.arctan2(vy[w], vx[w]); speed = np.hypot(vx[w], vy[w])
        to_car = np.arctan2(seg.y[car, w] - seg.y[dfn, w], seg.x[car, w] - seg.x[dfn, w])
        body = sh[int(r.period)][dfn, w]; hd = head[int(r.period)][dfn, w]
        ok = np.isfinite(body) & (speed > 1.0)
        if ok.sum() < 3:
            continue
        fac.append(dict(subtype=r.event_subtype, body_vs_move=float(np.degrees(np.abs(wrap(body[ok] - move[ok]))).mean()),
                        body_vs_carrier=float(np.degrees(np.abs(wrap(body[ok] - to_car[ok]))).mean()),
                        head_vs_carrier=float(np.degrees(np.abs(wrap(hd[ok] - to_car[ok]))).mean()) if np.isfinite(hd[ok]).any() else np.nan))
    fac = pd.DataFrame(fac); fac.to_csv(out / f"pose_facing_press_{a.match}.csv", index=False)
    print("\n3. defender while engaging the carrier (moving > 1 m/s): mean angle (deg) between shoulders and movement, shoulders and carrier, head and carrier")
    print(fac.groupby("subtype")[["body_vs_move", "body_vs_carrier", "head_vs_carrier"]].agg(["mean", "count"]).round(1).to_string())


if __name__ == "__main__":
    main()
