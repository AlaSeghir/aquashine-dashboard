"""
Central configuration.

To change the database connection (e.g. on the server), edit the values
below — this is the ONLY place you need to touch. You can also override
any value with an environment variable of the same name without editing
this file.
"""
import os
from pathlib import Path
from dotenv import load_dotenv
load_dotenv(Path(__file__).resolve().parent.parent / ".env")

def _require_env(name: str, default: str = None) -> str:
    val = os.environ.get(name, default)
    if not val:
        raise RuntimeError(f"Required environment variable '{name}' is not set. "
                           f"Set it in your environment or in a .env file.")
    return val

DB_CONFIG = {
    "host":     os.environ.get("DB_HOST", "localhost"),
    "port": int(os.environ.get("DB_PORT", 5432)),
    "database": os.environ.get("DB_NAME", "aquashine"),
    "user":     os.environ.get("DB_USER", "postgres"),
    "password": _require_env("DB_PASSWORD"),
}

# Root folder where each deal's subfolder (T-XX26nn) is created.
# Override with DEALS_FOLDER env var on the server.
BASE_DEALS_FOLDER = Path(
    os.environ.get("DEALS_FOLDER", r"C:\Users\ALASGHAIER\Aquashine_Deals")
)
