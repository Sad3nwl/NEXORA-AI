"""Central paths and dataset definitions for the NEXORA AI MVP."""
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
PROCESSED_DATA_DIR = DATA_DIR / "processed"

BPI2014_INCIDENTS_RAW = DATA_DIR / "Detail_Incident.csv"
BPI2014_ACTIVITIES_RAW = DATA_DIR / "Detail_Incident_Activity (1).csv"
BPI2014_INTERACTIONS_RAW = DATA_DIR / "Detail_Interaction.csv"
BPI2014_CHANGES_RAW = DATA_DIR / "Detail_Change.csv"

BPI2014_INCIDENTS_PROCESSED = (
    PROCESSED_DATA_DIR / "bpi2014" / "Detail_Incident_normalized.csv"
)
BPI2014_ACTIVITIES_PROCESSED = (
    PROCESSED_DATA_DIR / "bpi2014" / "Detail_Incident_Activity_1_normalized.csv"
)
BPI2014_INTERACTIONS_PROCESSED = (
    PROCESSED_DATA_DIR / "bpi2014" / "Detail_Interaction_normalized.csv"
)
BPI2014_CHANGES_PROCESSED = (
    PROCESSED_DATA_DIR / "bpi2014" / "Detail_Change_normalized.csv"
)
BPI2013_PROCESSED_DIR = PROCESSED_DATA_DIR / "bpi2013"
