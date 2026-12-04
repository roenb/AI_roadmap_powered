"""Settings, read from the environment (and an optional engine/.env file). No secrets are logged."""
from __future__ import annotations

import os
import secrets
from dataclasses import dataclass, field
from pathlib import Path

ENGINE_DIR = Path(__file__).resolve().parent


def _load_dotenv(path: Path) -> None:
    """Minimal KEY=VALUE loader. Real environment variables always win."""
    if not path.is_file():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k, v = k.strip(), v.strip().strip('"').strip("'")
        os.environ.setdefault(k, v)


def _b(name: str, default: bool) -> bool:
    v = os.environ.get(name)
    return default if v is None or v == "" else v.strip().lower() in ("1", "true", "yes", "on")


def _i(name: str, default: int) -> int:
    try:
        return int(os.environ.get(name, "") or default)
    except ValueError:
        return default


def _f(name: str, default: float) -> float:
    try:
        return float(os.environ.get(name, "") or default)
    except ValueError:
        return default


def _s(name: str, default: str = "") -> str:
    return (os.environ.get(name) or default).strip()


@dataclass
class Settings:
    # --- storage
    data_dir: Path = field(default_factory=lambda: Path(_s("DS_DATA_DIR", str(ENGINE_DIR / "data"))))
    public_url: str = field(default_factory=lambda: _s("DS_PUBLIC_URL", "http://localhost:8090").rstrip("/"))

    # --- model routing:  auto | lan | cloud | offline
    route: str = field(default_factory=lambda: _s("DS_MODEL_ROUTE", "auto").lower())
    lan_base_url: str = field(default_factory=lambda: _s("DS_LAN_BASE_URL", "http://localhost:1234/v1"))
    lan_model: str = field(default_factory=lambda: _s("DS_LAN_MODEL", "gpt-oss-20b"))
    lan_api_key_env: str = field(default_factory=lambda: _s("DS_LAN_API_KEY_ENV", "DS_LAN_API_KEY"))
    lan_reasoning: str = field(default_factory=lambda: _s("DS_LAN_REASONING", "low"))
    lan_min_max_tokens: int = field(default_factory=lambda: _i("DS_LAN_MIN_MAX_TOKENS", 4096))
    cloud_provider: str = field(default_factory=lambda: _s("DS_CLOUD_PROVIDER", "openai").lower())
    cloud_base_url: str = field(default_factory=lambda: _s("DS_CLOUD_BASE_URL", ""))
    cloud_model: str = field(default_factory=lambda: _s("DS_CLOUD_MODEL", "gpt-4o-mini"))
    cloud_api_key_env: str = field(default_factory=lambda: _s("DS_CLOUD_API_KEY_ENV", "OPENAI_API_KEY"))
    call_timeout_s: float = field(default_factory=lambda: _f("DS_CALL_TIMEOUT_S", 300.0))
    council_depth: str = field(default_factory=lambda: _s("DS_COUNCIL_DEPTH", "quick").lower())   # quick | full
    council_parallel: int = field(default_factory=lambda: _i("DS_COUNCIL_PARALLEL", 3))
    council_max_calls: int = field(default_factory=lambda: _i("DS_COUNCIL_MAX_CALLS", 80))

    # --- cost model (sf-smartllmcost). Local GPU amortisation inputs.
    gpu_capex_usd: float = field(default_factory=lambda: _f("DS_GPU_CAPEX_USD", 1800.0))
    gpu_power_watts: float = field(default_factory=lambda: _f("DS_GPU_POWER_WATTS", 350.0))
    gpu_tokens_per_sec: float = field(default_factory=lambda: _f("DS_GPU_TOKENS_PER_SEC", 60.0))
    power_price_kwh: float = field(default_factory=lambda: _f("DS_POWER_PRICE_KWH", 0.30))
    cloud_price_in: float = field(default_factory=lambda: _f("DS_CLOUD_PRICE_IN_PER_M", 0.15))
    cloud_price_out: float = field(default_factory=lambda: _f("DS_CLOUD_PRICE_OUT_PER_M", 0.60))

    # --- email
    smtp_host: str = field(default_factory=lambda: _s("DS_SMTP_HOST"))
    smtp_port: int = field(default_factory=lambda: _i("DS_SMTP_PORT", 587))
    smtp_user: str = field(default_factory=lambda: _s("DS_SMTP_USER"))
    smtp_password_env: str = field(default_factory=lambda: _s("DS_SMTP_PASSWORD_ENV", "DS_SMTP_PASSWORD"))
    smtp_security: str = field(default_factory=lambda: _s("DS_SMTP_SECURITY", "starttls").lower())  # starttls|ssl|none
    mail_from: str = field(default_factory=lambda: _s("DS_MAIL_FROM", "DeploySmart AI <readiness@deploysmart.ai>"))
    mail_bcc: str = field(default_factory=lambda: _s("DS_MAIL_BCC"))
    send_mode: str = field(default_factory=lambda: _s("DS_SEND_MODE", "auto").lower())   # auto | review

    # --- review call
    call_tz: str = field(default_factory=lambda: _s("DS_CALL_TZ", "Europe/Berlin"))
    call_hours: str = field(default_factory=lambda: _s("DS_CALL_HOURS", "09:30,11:00,14:00,16:00"))
    call_minutes: int = field(default_factory=lambda: _i("DS_CALL_MINUTES", 45))
    call_days_ahead: int = field(default_factory=lambda: _i("DS_CALL_DAYS_AHEAD", 10))
    call_lead_hours: int = field(default_factory=lambda: _i("DS_CALL_LEAD_HOURS", 20))
    meeting_url: str = field(default_factory=lambda: _s("DS_MEETING_URL", ""))
    organizer_name: str = field(default_factory=lambda: _s("DS_ORGANIZER_NAME", "DeploySmart AI Advisory"))
    organizer_email: str = field(default_factory=lambda: _s("DS_ORGANIZER_EMAIL", "advisory@deploysmart.ai"))

    # --- brand
    brand: str = field(default_factory=lambda: _s("DS_BRAND", "DeploySmart AI"))
    brand_tagline: str = field(default_factory=lambda: _s("DS_BRAND_TAGLINE", "AI Readiness, measured."))

    # --- security
    admin_token: str = field(default_factory=lambda: _s("DS_ADMIN_TOKEN"))
    max_upload_mb: int = field(default_factory=lambda: _i("DS_MAX_UPLOAD_MB", 10))
    max_files: int = field(default_factory=lambda: _i("DS_MAX_FILES", 8))

    def __post_init__(self) -> None:
        self.data_dir.mkdir(parents=True, exist_ok=True)
        for sub in ("reports", "outbox", "uploads", "councils", "logs"):
            (self.data_dir / sub).mkdir(exist_ok=True)
        if not self.admin_token:
            tok_file = self.data_dir / "admin_token.txt"
            if tok_file.is_file():
                self.admin_token = tok_file.read_text(encoding="utf-8").strip()
            else:
                self.admin_token = secrets.token_urlsafe(24)
                tok_file.write_text(self.admin_token, encoding="utf-8")
                try:
                    tok_file.chmod(0o600)
                except OSError:
                    pass
        if self.route not in ("auto", "lan", "cloud", "offline"):
            self.route = "auto"

    @property
    def smtp_password(self) -> str:
        return os.environ.get(self.smtp_password_env, "")

    @property
    def smtp_enabled(self) -> bool:
        return bool(self.smtp_host)

    def public(self) -> dict:
        """Settings safe to show in the admin UI (never secrets)."""
        return {
            "route": self.route, "lan_base_url": self.lan_base_url, "lan_model": self.lan_model,
            "cloud_provider": self.cloud_provider, "cloud_model": self.cloud_model,
            "cloud_key_present": bool(os.environ.get(self.cloud_api_key_env)),
            "council_depth": self.council_depth, "send_mode": self.send_mode,
            "smtp": f"{self.smtp_host}:{self.smtp_port}" if self.smtp_enabled else "outbox only (DS_SMTP_HOST unset)",
            "call_tz": self.call_tz, "public_url": self.public_url,
        }


_settings: Settings | None = None


def get_settings(reload: bool = False) -> Settings:
    global _settings
    if _settings is None or reload:
        _load_dotenv(ENGINE_DIR / ".env")
        _settings = Settings()
    return _settings
