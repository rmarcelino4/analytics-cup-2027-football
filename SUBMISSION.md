# Pretalx submission sheet (fill in on submission day)

Deadline: submissions close **2026-12-19 00:01 UTC** (01:01 in Lisbon). Target: submit by 11 December.

| Field | Value |
|---|---|
| Regional competition | Europe (final in Paris, 17 February 2027) |
| Sport | Football (A-League 2024/25) |
| Title | Who moves whom: every footballer has a leadership signature |
| Team | Rui Marcelino (individual) |
| YouTube video (≤ 3 min, voiced by the author; updated requirement of 10 Nov 2026) | https://youtu.be/qYTidFmIofI |
| Public GitHub repository | https://github.com/rmarcelino4/analytics-cup-2027-football |
| Licence | MIT (`LICENSE.md`) |
| Method package | https://github.com/rmarcelino4/movesync (also vendored in `vendor/movesync`) |

## Abstract (if the form asks for one)

From broadcast tracking alone, movesync reads for every pair of players who moved first: the sign of the delay at which their directions of motion align. Pooled over a match this gives each player a lead share (chance 0.5) against teammates and opponents, in and out of possession. Across the 20 A-League matches, leadership has a role anatomy (goalkeepers and centre backs move first, strikers follow; a deep block is pulled from the back, a transition from the front), the ball carrier moves the press, and the runs that receive the ball are the ones that moved first. Most of all, the profile is an individual signature: test-retest ICC up to 0.46 across matches, identification among 170 players three times above chance, and complete collapse under a null that keeps each player's own movement and destroys the coupling. With SkillCorner's new body pose, the follower's head points at the leader before following. One package, two sports, any event as an anchor.

## Checklist (from the Pretalx instructions and the rules)

- [ ] Registered for the Europe competition; football and basketball submitted as two separate proposals
- [ ] Repository public, `LICENSE.md` present, no competition data committed (`outputs/tables*`, `outputs/cache`, pose parquet ignored)
- [ ] README ≤ 1000 words, ≤ 2 figures or tables in total (checked: `python -c "import re;print(len(re.findall(r'\S+', open('README.md').read())))"`)
- [ ] `run.sh` reproduces every number in a clean environment (tested on a fresh virtualenv on another machine)
- [ ] Video (≤ 3 min, public on YouTube, presented and voiced by the author) covering, in order: what you did; why you chose this problem; how you approached and solved it; implications and open-source potential
- [ ] README aligned with the video's four points, in the author's own words (sections: Why this problem / How / What was found / Implications and open-source potential / Reproduce)
- [ ] Only SkillCorner open data used; the 2020 method and the earlier private implementation disclosed in the README
- [ ] Permissions from FPF and University of Maia to publish the code and appear in the video
- [ ] Able to attend the Paris final in person on 17 February 2027
