#!/usr/bin/env bash
# Full pipeline of the football entry. Needs: the movesync package installed,
# the SkillCorner football open data (SKILLCORNER_FOOTBALL=<.../opendata/data>,
# default ../opendata-master/data). Runtime on a laptop: ~35 min.
set -e
cd "$(dirname "$0")"
PY=${PYTHON:-python}
# the method lives in the movesync package; a snapshot is vendored here (vendor/movesync), the
# development repository is https://github.com/rmarcelino4/movesync
$PY -c "import movesync" 2>/dev/null || $PY -m pip install -e vendor/movesync
DATA=${SKILLCORNER_FOOTBALL:-../opendata-master/data}
for d in $DATA/matches/*/; do
  id=$(basename $d); [ -f outputs/tables/football/$id/pairs.parquet ] && continue
  $PY -m movesync.cli football "$d" --out outputs/tables --window 2 --cmin 0.99 --tau 2 | tail -1
done
$PY -m movesync.null football $DATA/matches --out outputs/tables_null
$PY scripts/analysis_football.py
$PY scripts/analysis_lowblock.py
$PY scripts/analysis_signature.py
$PY scripts/analysis_signature.py --root outputs/tables_null/football --tag _null
$PY scripts/analysis_splithalf.py
$PY scripts/analysis_events.py
# optional: SkillCorner body pose for match 1925299 (3.3 GB JSON from Hugging Face, see README of the open data)
POSE=${SKILLCORNER_POSE:-$DATA/bodypose/1925299.jsonl}
if [ -f "$POSE" ]; then
  [ -f outputs/pose/pose_1925299.parquet ] || $PY -m movesync.pose "$POSE" --out outputs/pose/pose_1925299.parquet
  $PY scripts/analysis_pose.py
  $PY scripts/make_play_animation.py 1925299 --period 1 --phase medium_block --pose outputs/pose/pose_1925299.parquet --out outputs/media/play_pose.gif
fi
$PY scripts/figures.py
$PY scripts/make_play_animation.py 1874553 --out outputs/media/play.gif
[ -f outputs/media/play_pose.gif ] && $PY scripts/compose_figure1.py     # figure 1 = A (tracking) + B (pose) in one GIF
echo "football entry: done"
