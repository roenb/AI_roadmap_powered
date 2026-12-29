"""Settings, read from the environment (and an optional engine/.env file). No secrets are logged."""
from __future__ import annotations

import os
import secrets
from dataclasses import dataclass, field
from pathlib import Path

ENGINE_DIR = Path(__file__).resolve().parent


def _load_dotenv(path: Path) -> None:
    """KEY=VALUE loader: inline ' # comments' are ignored, quoted values kept verbatim. Real environment
    variables always win."""
    if not path.is_file():
        return
    for raw in path.read_text(encoding="utf-8-sig").splitlines():   # tolerate a BOM (Windows editors)
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k, v = k.strip(), v.strip()
        if v[:1] in ('"', "'") and v[0] in v[1:]:          # quoted: keep everything inside the quotes
            v = v[1:v.index(v[0], 1)]
        elif v.startswith("#"):                            # empty value followed by a comment
            v = ""
        else:                                              # unquoted: drop an inline " # comment"
            for marker in (" #", "\t#"):
                if marker in v:
                    v = v[:v.index(marker)]
            v = v.strip()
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
    lan_model: str = field(default_factory=lambda: _s("DS_LAN_MODEL", "gpt-oss"))
    lan_api_key_env: str = field(default_factory=lambda: _s("DS_LAN_API_KEY_ENV", "DS_LAN_API_KEY"))
    lan_reasoning: str = field(default_factory=lambda: _s("DS_LAN_REASONING", ""))
    lan_min_max_tokens: int = field(default_factory=lambda: _i("DS_LAN_MIN_MAX_TOKENS", 1024))
    lan_max_tokens: int = field(default_factory=lambda: _i("DS_LAN_MAX_TOKENS", 0))           # >0: fixed for every call
    lan_content_format: str = field(default_factory=lambda: _s("DS_LAN_CONTENT_FORMAT", "parts").lower())  # parts|string
    lan_system_mode: str = field(default_factory=lambda: _s("DS_LAN_SYSTEM_MODE", "merge").lower())        # merge|system
    lan_json_mode: bool = field(default_factory=lambda: _b("DS_LAN_JSON_MODE", False))         # send response_format
    lan_health: str = field(default_factory=lambda: _s("DS_LAN_HEALTH", "auto").lower())       # auto|models|chat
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
    # own domains of the petition (comma separated): "/" on these hosts opens /petition
    petition_hosts: tuple = field(default_factory=lambda: tuple(h.strip().lower() for h in _s("DS_PETITION_HOSTS", "").split(",") if h.strip()))
    mail_from: str = field(default_factory=lambda: _s("DS_MAIL_FROM", "DeploySmart AI <readiness@deploysmart.ai>"))
    mail_bcc: str = field(default_factory=lambda: _s("DS_MAIL_BCC"))
    send_mode: str = field(default_factory=lambda: _s("DS_SEND_MODE", "auto").lower())   # auto | review
    # who may download the full PDF: held = only the summary until an admin releases it per assessment, public = everyone (previous behaviour)
    full_report: str = field(default_factory=lambda: _s("DS_FULL_REPORT", "held").lower())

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
    # --- corporate identity: deploysmart (default) | jv (DeploySmart x tok ai, beige palette) | st (SmartTasks x tok ai:
    #     SmartTasks desktop UI on tok ai's warm canvas, SmartTasks logo coral + blue). The admin console can switch it at
    #     run time (data/ui_settings.json overrides DS_THEME / DS_LAYOUT_FLOW / DS_SCALE_FLOW / DS_PARTNER_BRAND).
    theme: str = field(default_factory=lambda: _s("DS_THEME", "tc").lower())
    partner_brand: str = field(default_factory=lambda: _s("DS_PARTNER_BRAND", ""))
    # layout flow: auto (jv -> mirrored rtl frame; deploysmart and st -> ltr) | ltr | rtl. Text direction always follows
    # the language; "auto" never mirrors st, so English pages keep 0..4 reading order, Next on the right.
    flow_setting: str = field(default_factory=lambda: _s("DS_LAYOUT_FLOW", "auto").lower())
    # answer scales/chips in a mirrored frame: follow (mirror with the frame) | reading (keep reading order)
    scale_flow: str = field(default_factory=lambda: "reading" if _s("DS_SCALE_FLOW", "follow").lower() == "reading" else "follow")

    @property
    def flow(self) -> str:
        if self.flow_setting in ("ltr", "rtl"):
            return self.flow_setting
        return "rtl" if self.theme in MIRRORED_THEMES else "ltr"

    @property
    def display_brand(self) -> str:
        partner = self.partner_brand or default_partner(self.theme)
        return f"{self.brand} × {partner}" if partner else self.brand

    # --- CRM (engine/crm): connectors, booking, outbox. Secrets are read from the environment variables NAMED here.
    crm: str = field(default_factory=lambda: _s("DS_CRM", ""))                       # bridge,hubspot,salesforce,pipedrive,zoho,dynamics,webhook
    booking: str = field(default_factory=lambda: _s("DS_BOOKING", "auto").lower())  # auto | bridge | routing | fixed
    booking_fallback: bool = field(default_factory=lambda: _b("DS_BOOKING_FALLBACK", True))   # fixed slots if the bridge is down
    crm_evidence: str = field(default_factory=lambda: _s("DS_CRM_EVIDENCE", "pdf").lower())  # pdf | zip | both | none
    crm_outbox_interval_s: float = field(default_factory=lambda: _f("DS_CRM_OUTBOX_INTERVAL_S", 30.0))
    bridge_url: str = field(default_factory=lambda: _s("DS_BRIDGE_URL", "").rstrip("/"))
    bridge_client_id: str = field(default_factory=lambda: _s("DS_BRIDGE_CLIENT_ID", "deploysmart"))
    bridge_secret_env: str = field(default_factory=lambda: _s("DS_BRIDGE_CLIENT_SECRET_ENV", "DS_BRIDGE_CLIENT_SECRET"))
    hubspot_token_env: str = field(default_factory=lambda: _s("DS_HUBSPOT_TOKEN_ENV", "DS_HUBSPOT_TOKEN"))
    hubspot_api_version: str = field(default_factory=lambda: _s("DS_HUBSPOT_API_VERSION", "2026-09"))
    sf_instance_url: str = field(default_factory=lambda: _s("DS_SF_INSTANCE_URL", ""))
    sf_api_version: str = field(default_factory=lambda: _s("DS_SF_API_VERSION", "v67.0"))
    sf_client_id_env: str = field(default_factory=lambda: _s("DS_SF_CLIENT_ID_ENV", "DS_SF_CLIENT_ID"))
    sf_client_secret_env: str = field(default_factory=lambda: _s("DS_SF_CLIENT_SECRET_ENV", "DS_SF_CLIENT_SECRET"))
    pipedrive_domain: str = field(default_factory=lambda: _s("DS_PIPEDRIVE_DOMAIN", ""))
    pipedrive_token_env: str = field(default_factory=lambda: _s("DS_PIPEDRIVE_TOKEN_ENV", "DS_PIPEDRIVE_TOKEN"))
    zoho_api_domain: str = field(default_factory=lambda: _s("DS_ZOHO_API_DOMAIN", "https://www.zohoapis.eu"))
    zoho_accounts_url: str = field(default_factory=lambda: _s("DS_ZOHO_ACCOUNTS_URL", "https://accounts.zoho.eu"))
    zoho_client_id_env: str = field(default_factory=lambda: _s("DS_ZOHO_CLIENT_ID_ENV", "DS_ZOHO_CLIENT_ID"))
    zoho_client_secret_env: str = field(default_factory=lambda: _s("DS_ZOHO_CLIENT_SECRET_ENV", "DS_ZOHO_CLIENT_SECRET"))
    zoho_refresh_token_env: str = field(default_factory=lambda: _s("DS_ZOHO_REFRESH_TOKEN_ENV", "DS_ZOHO_REFRESH_TOKEN"))
    dyn_url: str = field(default_factory=lambda: _s("DS_DYN_URL", ""))
    dyn_tenant: str = field(default_factory=lambda: _s("DS_DYN_TENANT", ""))
    dyn_client_id_env: str = field(default_factory=lambda: _s("DS_DYN_CLIENT_ID_ENV", "DS_DYN_CLIENT_ID"))
    dyn_client_secret_env: str = field(default_factory=lambda: _s("DS_DYN_CLIENT_SECRET_ENV", "DS_DYN_CLIENT_SECRET"))
    webhook_url: str = field(default_factory=lambda: _s("DS_WEBHOOK_URL", ""))
    webhook_secret_env: str = field(default_factory=lambda: _s("DS_WEBHOOK_SECRET_ENV", "DS_WEBHOOK_SECRET"))
    webhook_include_files: bool = field(default_factory=lambda: _b("DS_WEBHOOK_INCLUDE_FILES", False))

    # --- security
    admin_token: str = field(default_factory=lambda: _s("DS_ADMIN_TOKEN"))
    integration_token: str = field(default_factory=lambda: _s("DS_INTEGRATION_TOKEN"))
    # 1.4.0 consultant platform: storage root per residency region ("EU=/srv/ds/eu,UK=/srv/ds/uk"), the region this
    # instance serves, and the clamd scanner ("host:port" or "unix:/path"); without one evidence stays "not scanned"
    residency_roots: dict = field(default_factory=lambda: {k.strip().upper(): v.strip() for k, v in
                                  (x.split("=", 1) for x in _s("DS_RESIDENCY_ROOTS").split(",") if "=" in x)})
    region: str = field(default_factory=lambda: _s("DS_REGION", ""))
    clamd: str = field(default_factory=lambda: _s("DS_CLAMD"))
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
        if not self.integration_token:
            itok_file = self.data_dir / "integration_token.txt"
            if itok_file.is_file():
                self.integration_token = itok_file.read_text(encoding="utf-8").strip()
            else:
                self.integration_token = secrets.token_urlsafe(24)
                itok_file.write_text(self.integration_token, encoding="utf-8")
                try:
                    itok_file.chmod(0o600)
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
            "lan_request": {"content": self.lan_content_format, "system": self.lan_system_mode,
                            "json_mode": self.lan_json_mode, "reasoning": self.lan_reasoning or "(not sent)",
                            "max_tokens": self.lan_max_tokens or f"max(requested, {self.lan_min_max_tokens})",
                            "health": self.lan_health},
            "cloud_provider": self.cloud_provider, "cloud_model": self.cloud_model,
            "cloud_key_present": bool(os.environ.get(self.cloud_api_key_env)),
            "council_depth": self.council_depth, "send_mode": self.send_mode,
            "smtp": f"{self.smtp_host}:{self.smtp_port}" if self.smtp_enabled else "outbox only (DS_SMTP_HOST unset)",
            "call_tz": self.call_tz, "public_url": self.public_url,
        }


_settings: Settings | None = None


THEMES = ("deploysmart", "jv", "st", "ta", "tb", "tc")
PARTNER_THEMES = ("jv", "st", "ta", "tb", "tc")
TORK_THEMES = ("ta", "tb", "tc")      # TORK x DeploySmart x SmartTasks designs


def default_partner(theme: str) -> str:
    return "TORK" if theme in TORK_THEMES else ("tok ai" if theme in ("jv", "st") else "")
MIRRORED_THEMES = ("jv",)          # designs whose "auto" layout flow is the mirrored right-to-left frame
def enabled_themes() -> tuple:
    """Designs visitors and admins may use. All six stay registered in THEMES (their CSS, report and e-mail palettes are kept),
    but only these are selectable. DS_THEMES_ENABLED: "tc" (default) | "tc,ta" | "all". Unknown names are ignored; empty -> tc."""
    raw = _s("DS_THEMES_ENABLED", "tc").lower().replace(" ", "")
    if raw in ("all", "*"):
        return THEMES
    return tuple(t for t in THEMES if t in raw.split(",")) or ("tc",)


UI_KEYS = {"theme": THEMES, "flow_setting": ("auto", "ltr", "rtl"), "scale_flow": ("follow", "reading")}


def apply_ui_settings(s) -> dict:
    """Run-time CI chosen in the admin console (data/ui_settings.json) wins over the environment."""
    import json
    p = s.data_dir / "ui_settings.json"
    try:
        d = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    except (OSError, ValueError):
        d = {}
    for k, allowed in UI_KEYS.items():
        allowed = enabled_themes() if k == "theme" else allowed
        if d.get(k) in allowed:
            setattr(s, k, d[k])
    if isinstance(d.get("partner_brand"), str) and len(d["partner_brand"]) <= 40:
        s.partner_brand = d["partner_brand"]
    if s.theme not in enabled_themes():          # a disabled design (from DS_THEME or an old saved choice) never shows
        s.theme = enabled_themes()[0]
    return d


def save_ui_settings(s, theme: str, flow: str, scale: str, partner: str) -> dict:
    import json
    import re
    if theme not in enabled_themes() or flow not in UI_KEYS["flow_setting"] or scale not in UI_KEYS["scale_flow"]:
        raise ValueError("theme / flow / scale not allowed")
    partner = re.sub(r"[<>{}\"`]", "", partner or "").strip()[:40]
    d = {"theme": theme, "flow_setting": flow, "scale_flow": scale, "partner_brand": partner}
    s.data_dir.mkdir(parents=True, exist_ok=True)
    tmp = s.data_dir / "ui_settings.json.tmp"
    tmp.write_text(json.dumps(d, indent=1), encoding="utf-8")
    tmp.replace(s.data_dir / "ui_settings.json")
    apply_ui_settings(s)
    return d


def get_settings(reload: bool = False) -> Settings:
    global _settings
    if _settings is None or reload:
        _load_dotenv(ENGINE_DIR / ".env")
        _settings = Settings()
    return _settings
