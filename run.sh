#!/bin/zsh
# Full pipeline of the football entry. Needs: the movesync package installed,
# the SkillCorner football open data (SKILLCORNER_FOOTBALL=<.../opendata/data>,
# default ../opendata-master/data). Runtime on a laptop: ~25 min.
set -e
cd "$(dirname "$0")"
PY=${PYTHON:-python}
DATA=${SKILLCORNER_FOOTBALL:-../opendata-master/data}
for d in $DATA/matches/*/; do
  id=$(basename $d); [ -f outputs/tables/football/$id/pairs.parquet ] && continue
  $PY -m movesync.cli football "$d" --out outputs/tables --window 2 --cmin 0.99 --tau 2 | tail -1
done
$PY -m movesync.null football $DATA/matches --out outputs/tables_null
$PY scripts/analysis_football.py
$PY scripts/analysis_signature.py
$PY scripts/analysis_signature.py --root outputs/tables_null/football --tag _null
$PY scripts/analysis_splithalf.py
$PY scripts/figures.py
$PY scripts/make_play_animation.py 1874553 --out outputs/media/play.gif
echo "football entry: done"
