from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent
DEMO_DB = "MalariaAI_DB_DEMO"
DEMO_DIR = BACKEND_DIR.parent / ".demo"
DEMO_MODE = False
DEMO_SQL_LOGIN = "malaria_demo_app"
DEMO_CLINICAL_ACCESS = False


def upload_root():
    return (DEMO_DIR if DEMO_MODE else BACKEND_DIR) / "uploads"
