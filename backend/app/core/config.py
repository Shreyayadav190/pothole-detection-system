from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parents[2]  # the "backend" folder


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=BASE_DIR / ".env", extra="ignore")

    SECRET_KEY: str = "dev-only-secret-change-me"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 720
    DATABASE_URL: str = f"sqlite:///{(BASE_DIR / 'pothole.db').as_posix()}"
    FRONTEND_ORIGIN: str = "http://localhost:5173"
    ADMIN_EMAIL: str = "admin@example.com"
    ADMIN_PASSWORD: str = "ChangeMe123!"
    ADMIN_NAME: str = "Administrator"
    MODEL_PATH: str = "models/best.pt"
    DETECTION_CONFIDENCE: float = 0.25
    DETECTION_IMGSZ: int = 640
    MAX_UPLOAD_MB: int = 8
    UPLOAD_DIR: str = "uploads"
    SENTIMENT_BACKEND: str = "auto"
    SENTIMENT_MODEL: str = "cardiffnlp/twitter-roberta-base-sentiment-latest"

    @property
    def model_file(self) -> Path:
        p = Path(self.MODEL_PATH)
        return p if p.is_absolute() else BASE_DIR / p

    @property
    def upload_path(self) -> Path:
        p = Path(self.UPLOAD_DIR)
        return p if p.is_absolute() else BASE_DIR / p


settings = Settings()

# ---------------------------------------------------------------------------
# Transparent, configurable rule sets (edit these to tune the system)
# ---------------------------------------------------------------------------
SEVERITY_CONFIG = {
    # Largest pothole's bounding-box area as a fraction of the whole image.
    "low_max_ratio": 0.03,      # below 3%  -> Low
    "medium_max_ratio": 0.10,   # 3%-10%    -> Medium, above -> High
    "many_potholes": 3,         # this many detections bumps severity one level
    "low_confidence": 0.40,     # mean confidence below this adds a caution note
    "bump_conditions": ["waterlogged", "damaged_edges"],  # road conditions that bump one level
}

# Risk indicators found in complaint text: name -> (regex, points, human label)
RISK_RULES = {
    "accident_or_injury": (r"\b(accident\w*|injur\w*|hurt|crash\w*|fell|fall\w*|slip\w*|skid\w*|died|death|fatal\w*)\b", 30, "Accident or injury mentioned"),
    "school_or_hospital": (r"\b(school|hospital|college|clinic|nursery)\b", 20, "Near a school or hospital"),
    "road_blockage": (r"\b(block\w*|closed|impassable|stuck)\b", 15, "Road blockage or stuck vehicles"),
    "heavy_traffic": (r"\b(heavy traffic|busy|highway|junction|traffic jam|main road|congest\w*|bus stop)\b", 10, "Heavy traffic area"),
    "repeated_complaint": (r"\b(again and again|repeated\w*|several times|many times|for (weeks|months)|still not|no action|ignored)\b", 10, "Repeated or ignored complaint"),
    "water_accumulation": (r"\b(water|flood\w*|waterlogged|rain\w*)\b", 10, "Water accumulation"),
    "vehicle_damage": (r"\b(tyre\w*|tire\w*|axle|puncture\w*|two-wheeler\w*|bike\w*|scooter\w*|motorcycle\w*|damag\w*)\b", 10, "Vehicle damage or two-wheeler risk"),
}
URGENCY_THRESHOLDS = {"urgent": 40, "elevated": 15}  # risk points

PRIORITY_CONFIG = {
    "severity_points": {"Low": 10, "Medium": 30, "High": 50},
    "risk_points_cap": 40,
    "negative_sentiment_points": 5,  # emotional tone is a weak signal, never a reducer
    "high_at": 60,
    "medium_at": 35,
}
