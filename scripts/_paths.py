"""Where things are. Override the data root with SKILLCORNER_FOOTBALL=<.../opendata/data>."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = Path(os.environ.get("SKILLCORNER_FOOTBALL", ROOT.parent / "opendata-master" / "data"))
MATCHES = DATA / "matches"
AGGREGATES = DATA / "aggregates" / "aus1league_physicalaggregates_20242025.csv"
TABLES = ROOT / "outputs" / "tables" / "football"
TABLES_NULL = ROOT / "outputs" / "tables_null" / "football"
ANALYSIS = ROOT / "outputs" / "analysis"
FIGURES = ROOT / "outputs" / "figures"
MEDIA = ROOT / "outputs" / "media"
for d in (ANALYSIS, FIGURES, MEDIA):
    d.mkdir(parents=True, exist_ok=True)
