# Who moves whom: every footballer has a leadership signature

*Analytics Cup 2.0 entry, football (A-League 2024/25, SkillCorner open data, 20 matches). From broadcast tracking alone, for every pair of players, it reads who moved first; that tendency is a stable, measurable property of the individual.*

## The question

Tracking data says where players are, rarely who **initiates** a movement and who **responds**. This entry measures that precedence for every pair, in every phase, and asks whether it belongs to the player or to the situation.

## The method in one paragraph

For every pair, directions of motion are compared over a 2 s window, allowing a delay of up to ±2 s. When they align almost perfectly (correlation ≥ 0.99) the pair is in a *highly correlated segment*, and the sign of the best delay says who moved first (Marcelino et al., 2020). Pooled over a match each player gets a **lead share**: the fraction of synchronous time in which they moved first, against teammates and opponents, in and out of possession; chance is 0.5. The `movesync` package does this with one kernel for football, basketball and anything kloppy can load.

New relative to the 2020 paper: the direction of the delay as the primary quantity, not the amount of synchrony; dyads anchored in SkillCorner's dynamic events; a null model that keeps each player's own movement and destroys the coupling; test-retest and identification statistics; the same code on a second sport. Broadcast tracking is heavily smoothed, so the *amount* of synchrony is only 1.3 to 2× chance and is never used as a headline. The *direction* is specific: when every player is circularly time-shifted by an independent offset, every result below collapses to chance.

![Figure 1: arrows point to the player who moves first](outputs/media/fig1.gif)

*Figure 1. Arrows point to the player who moves first (ringed) from the one who follows; runs of 2 s or more. (A) Tracking only, a low block. (B) With SkillCorner's body pose: wedge = where the head points, bar = the shoulder line.*

## Findings

**Leadership has a role anatomy (Fig. 2A).** Goalkeepers and centre backs move first; strikers, wingers and attacking midfielders follow, most clearly in own possession, where the line stepping up moves everyone (centre backs 0.55, strikers 0.47). A deep block is pulled from the back (goalkeeper 0.64, centre backs 0.57), a defensive transition or counter from the front (strikers 0.56 to 0.59).

**The ball carrier moves the press, and the runs that get the ball moved first (Fig. 2B).** Inside SkillCorner's dynamic events, a defender pressing the carrier reacts to them 72% of the time [69, 75], 0.4 s behind; in a counter-press, 59% [55, 63]. The first presser of a short chain moves before the others (62% in chains of two). Off the ball, a run that is not targeted follows the carrier (runner first only 39% [37, 40], 0.27 s behind); a received run starts level with it (50% [47, 54]).

**Seeing tends to precede following (body pose, one match).** With SkillCorner's new body pose, in the second before a synchronous run the follower's head points within 60° of the leader 52% of the time [51.5, 52.9], the leader's at the follower 48%, either at a random player 46%.

**It is a stable individual signature (Fig. 2C, D).** Across a player's first three matches, in-possession lead shares have test-retest ICC 0.45 to 0.52 (95% CI 0.33 to 0.61, n = 99), all-play shares 0.42 to 0.44, and a second match correlates 0.49 with the first (n = 170). Out of possession it is more situational (ICC 0.17 to 0.27). One match's six-number profile identifies a player among 170 five times more often than chance. Under the shifted null every ICC falls to between −0.02 and 0.10 and recognition to chance.

**Teams differ in how concentrated it is.** The top player holds 12.5% of a team's lead time, against 6.5% if shared evenly; the directed network is only weakly stable from match to match (r = 0.15): the signature belongs to the player, not the line-up.

![Figure 2](outputs/figures/fig2.png)

*Figure 2. (A) Lead share vs teammates by role, own and opponent possession, bootstrap 95% CI. (B) Share of synchronous time in which the first-named player moves first, inside pressing events, pressing chains and off-ball runs. (C) Reliability across three matches of each profile dimension, real data vs the independently shifted null. (D) Lead share vs teammates, first vs second match.*

## In practice

In 26 of 40 team-matches the player who most often moved first in a low block was the goalkeeper or a centre back; in the other 14 a coach can see who. The same tables say whether a designated organiser organises, how a signing compares with the player replaced, and which runs a team's carriers reward. Across 27 detector settings no result changes sign (`outputs/analysis/sensitivity*.csv`). Any other question is three lines away: `notebooks/ask_a_new_question.ipynb` turns event rows into anchors and runs them over the 20 matches from a cache.

Two limits. Moving first is precedence, not proof of causation. And only frames with both players in shot count, which excludes extrapolated positions at the price of some off-ball time.

## Reproduce

```bash
git clone https://github.com/rmarcelino4/analytics-cup-2027-football.git && cd analytics-cup-2027-football
python -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt   # includes the vendored movesync package
python -m movesync.fetch_data --dest data --football      # SkillCorner open data, ~2 GB
export SKILLCORNER_FOOTBALL=$PWD/data/opendata/data
./run.sh      # kernel + tables, shifted null, analyses, events, figure 2, animation (~35 min); pose step runs if the pose file is present
```

Every number above is a CSV in `outputs/analysis/`, produced by a script in `scripts/`. Python ≥ 3.10, CPU only, no proprietary software; only the SkillCorner open data are used. All code was written for this competition; the kernel re-implements the author's published 2020 method, and an earlier private implementation for a different dataset was neither used nor copied.

## Licence and citation

MIT. Please cite this repository and Marcelino et al. (2020), doi:10.1016/j.chaos.2020.109831.
