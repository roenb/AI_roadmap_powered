"""Launch lock: only the TC design is selectable; the others stay in the code and can be switched back on."""
import pytest

from engine import config
from engine.tests.test_engine import client, env  # noqa: F401


@pytest.fixture
def lock(monkeypatch):
    monkeypatch.delenv("DS_THEMES_ENABLED", raising=False)
    monkeypatch.delenv("DS_THEME", raising=False)
    return monkeypatch


def test_default_is_tc_only(lock):
    assert config.enabled_themes() == ("tc",)
    assert config.Settings().theme == "tc"


def test_every_design_stays_registered(lock):
    assert config.THEMES == ("deploysmart", "jv", "st", "ta", "tb", "tc")      # nothing deleted, only switched off


@pytest.mark.parametrize("raw,want", [("tc,ta", ("ta", "tc")), ("all", config.THEMES), ("*", config.THEMES),
                                      ("ta, tb", ("ta", "tb")), ("nonsense", ("tc",)), ("", ("tc",)), ("TC", ("tc",))])
def test_env_switch_back_on(lock, raw, want):
    lock.setenv("DS_THEMES_ENABLED", raw)
    assert config.enabled_themes() == want


def _settings(tmp_path):
    s = config.Settings()
    s.data_dir = tmp_path
    return s


def test_a_disabled_theme_from_env_or_old_file_is_clamped_to_tc(lock, tmp_path):
    lock.setenv("DS_THEME", "jv")
    s = _settings(tmp_path)
    (tmp_path / "ui_settings.json").write_text('{"theme": "st", "flow_setting": "auto"}', encoding="utf-8")
    config.apply_ui_settings(s)
    assert s.theme == "tc"


def test_saving_a_disabled_design_is_refused_and_tc_is_allowed(lock, tmp_path):
    s = _settings(tmp_path)
    for t in ("ta", "tb", "st", "jv", "deploysmart"):
        with pytest.raises(ValueError):
            config.save_ui_settings(s, t, "auto", "follow", "")
    config.save_ui_settings(s, "tc", "auto", "follow", "")
    assert s.theme == "tc"


def test_re_enabling_makes_a_saved_choice_usable_again(lock, tmp_path):
    lock.setenv("DS_THEMES_ENABLED", "tc,ta")
    s = _settings(tmp_path)
    config.save_ui_settings(s, "ta", "auto", "follow", "")
    assert s.theme == "ta"
    lock.delenv("DS_THEMES_ENABLED")
    config.apply_ui_settings(s)
    assert s.theme == "tc"                                                      # switched off again, falls back


def test_api_exposes_and_accepts_only_tc(client, lock):
    import engine.app as appmod
    H = {"X-Admin-Token": "test-admin-token"}
    before = appmod.s.theme, appmod.s.flow_setting, appmod.s.scale_flow, appmod.s.partner_brand
    try:
        appmod.s.theme = "jv"                                                   # as if an old setting were loaded
        th = client.get("/api/config").json()["theme"]
        assert th["ids"] == ["tc"] and th["id"] == "tc"
        d = client.get("/api/admin/design", headers=H).json()
        assert d["enabled_themes"] == ["tc"] and len(d["themes"]) == 6          # all still listed, one enabled
        assert client.put("/api/admin/design", headers=H, json={"theme": "ta"}).status_code == 422
        assert client.put("/api/admin/design", headers=H, json={"theme": "tc"}).status_code == 200
    finally:
        appmod.s.theme, appmod.s.flow_setting, appmod.s.scale_flow, appmod.s.partner_brand = before
