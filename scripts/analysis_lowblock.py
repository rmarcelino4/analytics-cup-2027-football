#!/usr/bin/env python3
"""Who moves first in a low block, team-match by team-match.

For every team in every match, the player with the highest lead share against
teammates while the team defends in a low block (SkillCorner phases of play),
from the per-player profile written by analysis_football.py (run r0).
Writes outputs/analysis/low_block_first_movers.csv and prints how many of those
players are goalkeepers or centre backs.
Usage: python scripts/analysis_lowblock.py
"""
import sys
from pathlib import Path
import pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _paths import ANALYSIS


def main():
    prof = pd.read_csv(ANALYSIS / "player_profile_r0.csv")
    lb = prof[(prof.partners == "teammates") & (prof.phase == "def:low_block")].dropna(subset=["lead_share"])
    top = lb.loc[lb.groupby(["match_id", "team_id"]).lead_share.idxmax()]
    top = top[["match_id", "team_id", "player_id", "name", "role", "lead_share", "sync_frames"]].sort_values(["match_id", "team_id"])
    top["gk_or_cb"] = top.role.isin(["GK", "CB"])
    top.to_csv(ANALYSIS / "low_block_first_movers.csv", index=False)
    print(f"low block: top first-mover is a goalkeeper or centre back in {int(top.gk_or_cb.sum())} of {len(top)} team-matches")


if __name__ == "__main__":
    main()
