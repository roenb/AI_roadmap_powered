"""FS-RMA-001 engine: scoring, branching, weights, targets, gaps, phases, mapping, journey, savings, benchmarks.
Each test names the spec item it covers (FR-x / BR-x / UAT-x) so the traceability matrix can be generated."""
import copy

import pytest

from engine import scoring
from engine.rma import benchmarks as B
from engine.rma import core
from engine.rma import journey as J
from engine.rma import rules as R
from engine.rma import savings as SV
from engine.rma import selfservice as SS
from engine.rma import validate as V

BANK = R.load("questions")
IDX = core.question_index(BANK)


def ctx(level=2, **over):
    base = {"profile": {"0.1": "company_private", "0.2": 120, "0.4": "tech_saas", "0.5": ["EU"], "0.6": "unregulated",
                        "0.7": [], "0.8": ["business_confidential"], "0.13": ["none"], "0.14": "staff_genai",
                        "0.16": "board_no_committee", "0.20": "pilot", "0.21": "partly"},
            "answers": {q: {"level": level, "rationale": "observed in interview"} for q in IDX},
            "scope": {}, "t4": {"4.2": ["genai"]}, "usecases": [], "overrides": []}
    for k, v in over.items():
        if k == "profile":
            base["profile"].update(v)
        else:
            base[k] = v
    return base


# ------------------------------------------------------------------ configuration
def test_shipped_config_is_valid():                                        # FR-3.16.1
    assert V.validate_all() == []


def test_validator_rejects_broken_config():                                 # FR-3.16.2
    mods = copy.deepcopy(R.load("modules"))
    mods["modules"][0]["dependencies"] = [mods["modules"][1]["id"]]
    mods["modules"][1]["dependencies"] = [mods["modules"][0]["id"]]
    mods["modules"][2]["replaces"] = ["no_such_saas"]
    errs = V.validate_store("modules", mods)
    assert any("cycle" in e for e in errs) and any("no_such_saas" in e for e in errs)
    prices = copy.deepcopy(R.load("saas_prices"))
    prices["prices"][0]["source"] = ""
    assert any("source" in e for e in V.validate_store("saas_prices", prices))
    bench = copy.deepcopy(R.load("benchmarks"))
    bench["min_cell_size"] = 2
    assert V.validate_store("benchmarks", bench)


def test_admin_save_versions_and_keeps_history(tmp_path):                   # FR-3.16.4
    R.set_override_dir(tmp_path)
    try:
        doc = copy.deepcopy(R.load("benchmarks"))
        saved = R.save("benchmarks", doc, "admin@test")
        assert "+admin.1" in saved["version"] and saved["_edited_by"] == "admin@test"
        assert (tmp_path / "history" / "benchmarks.0001.json").is_file()
        bad = copy.deepcopy(doc); bad["min_cell_size"] = 1
        with pytest.raises(ValueError):
            R.save("benchmarks", bad, "admin@test")
        assert R.load("benchmarks")["version"] == saved["version"]
    finally:
        R.set_override_dir(None)


# ------------------------------------------------------------------ scoring
def test_compute_is_idempotent():                                           # FR-3.9.1
    c = ctx()
    assert core.compute(c)["fingerprint"] == core.compute(copy.deepcopy(c))["fingerprint"]


def test_na_is_excluded_from_denominator():                                 # BR-11
    c = ctx(level=4)
    c["answers"]["A.1"] = {"na": True}
    c["answers"]["A.2"] = {"level": 2, "rationale": "x"}
    r = core.compute(c)
    assert r["scores"]["domains"]["A"]["score"] == 3.0                     # (2 + 4) / 2, A.1 not counted
    inputs = {i["ref"]: i for i in r["explain"]["domain:A"]["inputs"]}
    assert inputs["A.1"]["excluded"] == "n/a"


def test_scores_stay_on_0_5_scale_and_weights_only_aggregate():             # FR-3.4.3 (deviation locked R7)
    c = ctx(level=5, profile={"0.8": ["PII"]})
    r = core.compute(c)
    assert all(0 <= d["score"] <= 5 for d in r["scores"]["domains"].values())
    assert r["weights"]["B"]["value"] > 1 and r["scores"]["domains"]["B"]["score"] == 5.0
    assert r["weights"]["B"]["contributions"]                              # explainable


def test_converted_answers_are_flagged():                                   # 0-4 -> 0-5 mapping
    c = ctx()
    c["answers"]["A.1"] = {"level": 3.75, "converted": True}
    r = core.compute(c)
    inp = next(i for i in r["explain"]["domain:A"]["inputs"] if i["ref"] == "A.1")
    assert inp.get("converted") is True


def test_provisional_when_less_than_80_percent_answered():                  # FR-3.4.6
    c = ctx()
    for q in list(c["answers"])[: len(c["answers"]) // 2]:
        c["answers"].pop(q)
    r = core.compute(c)
    assert r["scores"]["posture"]["provisional"] is True and r["completion"] < 0.8
    assert core.compute(ctx())["scores"]["posture"]["provisional"] is False


# ------------------------------------------------------------------ branching
def test_tier0_always_in_scope_and_no_ai_skips_tier4():                     # FR-3.1.2, BR no-AI
    r = core.compute(ctx(scope={"tiers": [1, 2]}))
    assert 0 in r["scope"]["tiers"]
    r = core.compute(ctx(profile={"0.14": "none"}))
    assert any(l["rule"] == "BR-NO-AI-SKIP-T4" for l in r["branching_log"])
    assert r["scope"]["tier_modes"]["tier4"] == "optional"


def test_financial_services_adds_extended_domains_and_logs_why():            # FR-3.2.4, UAT-02
    r = core.compute(ctx(profile={"0.4": "financial_services_bank", "0.6": "regulated_prudential"}))
    fired = [l for l in r["branching_log"] if l["rule"] == "BR-FS-EXTENDED"]
    assert fired and fired[0]["why"]
    assert {"K", "L", "M"} <= set(r["scope"]["domains"])


def test_board_aspirational_caps_board_target():                            # BR board
    r = core.compute(ctx(level=0, profile={"0.16": "none"}))
    board = [g for g in r["gaps"] if g["tier"] == "tier3" and g["group"] == "board"]
    assert board and all(g["target"] <= 3 for g in board)


# ------------------------------------------------------------------ overrides
def test_override_needs_20_char_rationale_and_stays_visible():              # BR-03, BR-14
    short = {"kind": "answer", "key": "A.1", "value": 5, "rationale": "because"}
    r = core.compute(ctx(overrides=[short]))
    assert r["overrides"] == []
    ok = {"kind": "answer", "key": "A.1", "value": 5, "rationale": "evidence: signed policy v3 seen on site", "by": "c1"}
    r = core.compute(ctx(overrides=[ok]))
    assert r["overrides"][0]["key"] == "A.1"
    inp = next(i for i in r["explain"]["domain:A"]["inputs"] if i["ref"] == "A.1")
    assert inp["overridden"] and inp["original"] == 2


def test_domain_score_override_keeps_computed_value():                       # FR-3.4.7
    o = {"kind": "domain_score", "key": "A", "value": 4, "rationale": "pen test report 2026 shows strong controls"}
    r = core.compute(ctx(overrides=[o]))
    ex = r["explain"]["domain:A"]
    assert ex["computed"] == 2.0 and ex["value"] == 4.0 and ex["overridden"]


# ------------------------------------------------------------------ gaps, phases, ranking
def test_gap_register_severity_and_phase_rationale():                       # FR-3.5.x, FR-3.8.x
    r = core.compute(ctx(level=0, profile={"0.6": "regulated_conduct", "0.8": ["PII"]}))
    assert r["gaps"]
    for g in r["gaps"]:
        assert g["severity"] in ("critical", "high", "medium")
        assert g["phase"] in (1, 2, 3, 4) and g["phase_rationale"] and g["rank_explain"]
    assert any(g["severity"] == "critical" for g in r["gaps"])


def test_no_gap_when_at_target():
    assert core.compute(ctx(level=5))["gaps"] == []


def test_dependency_cycle_rejected_and_prerequisite_moved_forward():         # BR-05
    r0 = core.compute(ctx(level=1))
    ids = [g["id"] for g in r0["gaps"]]
    late = max(r0["gaps"], key=lambda g: g["phase"])
    early = min(r0["gaps"], key=lambda g: g["phase"])
    assert early["phase"] < late["phase"]
    r = core.compute(ctx(level=1, dependencies=[(early["id"], late["id"])]))
    moved = next(g for g in r["gaps"] if g["id"] == late["id"])
    assert moved["phase"] <= early["phase"] and "depends on it" in moved["phase_rationale"]
    r = core.compute(ctx(level=1, dependencies=[(ids[0], ids[1]), (ids[1], ids[0])]))
    assert r["dependency_errors"] and "cycle" in r["dependency_errors"][0]


def test_top10_respects_pins():                                             # FR-3.8.5
    r0 = core.compute(ctx(level=1))
    last = r0["gaps"][-1]["id"]
    r = core.compute(ctx(level=1, pins=[last]))
    assert r["top10"][0] == last and len(r["top10"]) == 10


def test_unmapped_gaps_are_marked_bespoke():                                # FR-3.12.3
    r = core.compute(ctx(level=0))
    for gid in r["unmapped_gaps"]:
        g = next(x for x in r["gaps"] if x["id"] == gid)
        assert g["mapping"] == "bespoke/custom"


# ------------------------------------------------------------------ AI
def test_ai_use_case_tiering():                                             # FR-3.6.3, FR-3.6.4
    assert core.classify_usecase({"purpose_class": "social_scoring"}, {})["tier"] == "prohibited"
    assert core.classify_usecase({"purpose_class": "recruitment"}, {})["tier"] == "high"
    assert core.classify_usecase({"purpose_class": "chatbot"}, {})["tier"] == "limited"
    assert core.classify_usecase({"purpose_class": "internal_summary"}, {})["tier"] == "minimal"


def test_shadow_ai_flag():                                                  # FR-3.6.6
    c = ctx(profile={"0.8": ["PII"], "0.14": "staff_genai"})
    c["answers"]["4.7"] = {"level": 1, "rationale": "no policy yet"}
    r = core.compute(c)
    assert "shadow_ai" in r["ai"]["flags"] and r["ai"]["shadow_ai"]["phase"] == 1


def test_agentic_checklist_only_for_agentic():                              # FR-3.6.7
    assert core.compute(ctx())["ai"]["agentic_checklist"] == []
    r = core.compute(ctx(t4={"4.2": ["genai", "agentic"]}))
    assert len(r["ai"]["agentic_checklist"]) == 6


def test_obligations_derived_from_jurisdiction_and_data():                  # FR-3.2.3
    r = core.compute(ctx(profile={"0.5": ["EU"], "0.8": ["PII"], "0.14": "own_ai_systems"}))
    sources = {o["source"] for o in r["obligations"]}
    assert {"GDPR", "EU_AI_ACT"} <= sources


# ------------------------------------------------------------------ journey
def test_journey_stage_is_capped_by_evidence():
    weak = {"policy": 0, "accountability": 0, "inventory": 0, "monitoring": 0, "incidents": 0,
            "in_use": False, "production": False, "scaled": False}
    j = J.assess("scale", weak)
    assert j["evidence_stage"] == 1 and j["stage"] == 2 and j["disagreement"] and j["track"] == "A"
    strong = {"policy": 4, "accountability": 4, "inventory": 4, "monitoring": 4, "incidents": 4,
              "in_use": True, "production": True, "scaled": True}
    assert J.assess("explore", strong)["stage"] == 1                       # self-declared caps too
    assert J.assess(None, strong)["stage"] == 5


def test_journey_tracks():
    assert J.track_for(2, "yes") == "A"
    assert J.track_for(3, "yes") == "B" and J.track_for(3, "no") == "A+"
    assert J.track_for(4, "no") == "A+" and J.track_for(4, "partly") == "B"
    assert J.track_for(5, None) == "C"


def test_rma_result_carries_journey():
    r = core.compute(ctx())
    assert r["journey"]["self_declared"] == 3 and r["journey"]["criteria"]


# ------------------------------------------------------------------ savings
PRICED = [{"id": "ST-DESK", "name": "Desk", "replaces": ["m365_business_standard", "notion_plus"],
           "price": {"amount": 5, "currency": "USD", "unit": "per_user_month", "status": "confirmed"}, "install_days": 2},
          {"id": "ST-WEB", "name": "Web", "replaces": ["webflow_premium_site"],
           "price": {"amount": 10, "currency": "USD", "unit": "per_site_month", "status": "confirmed"}},
          {"id": "ST-ALT", "name": "Alt", "replaces": ["m365_business_standard"],
           "price": {"amount": 1, "currency": "USD", "unit": "per_user_month", "status": "confirmed"}}]


def test_savings_only_for_selected_saas():
    s = SV.estimate(tools=["salesforce"], employees=100)
    assert s["status"] == "no_selected_saas" and s["lines"] == []
    s = SV.estimate(tools=["m365"], employees=100, modules=PRICED)
    assert [l["saas"] for l in s["lines"]] == ["m365_business_standard"]


def test_savings_line_counted_once_and_spend_overrides_list_price():
    s = SV.estimate(tools=["m365", "webflow"], spend={"webflow_premium_site": 120}, employees=10, modules=PRICED)
    assert s["status"] == "ok"
    lines = {l["saas"]: l for l in s["lines"]}
    assert len(s["lines"]) == 2                                            # m365 once although two modules replace it
    assert lines["m365_business_standard"]["current_annual"] == 14 * 7 * 12  # 10 x 0.7 seats
    assert lines["webflow_premium_site"]["current_annual"] == 120 and "customer" in lines["webflow_premium_site"]["basis"]
    assert s["new_total"] == 5 * 7 * 12 + 10 * 12
    assert s["annual_saving"] == round(14 * 7 * 12 + 120 - (5 * 7 * 12 + 10 * 12), 2)
    assert all(l["source"].startswith("http") and l["checked"] for l in s["lines"])


def test_savings_hidden_while_prices_are_placeholders():
    s = SV.estimate(tools=["m365"], employees=50)                           # shipped catalogue = placeholders
    assert s["status"] == "prices_pending" and "annual_saving" not in s


def test_savings_currency_mismatch_hidden_without_rate():
    eur = copy.deepcopy(PRICED)
    for m in eur:
        m["price"]["currency"] = "EUR"
    s = SV.estimate(tools=["m365"], employees=10, modules=eur)
    assert s["status"] == "currency_mismatch"
    s = SV.estimate(tools=["m365"], employees=10, modules=eur, options={"fx": {"USD->EUR": 0.9}})
    assert s["status"] == "ok" and s["currency"] == "EUR"


# ------------------------------------------------------------------ benchmarks
def test_benchmark_needs_five_records():
    recs = [{"sector": "Retail", "size": "small", "dims": {"data": 40 + i}} for i in range(4)]
    assert B.compare({"data": 50}, "Retail", "small", recs, key=lambda r: r["dims"])["available"] is False
    recs.append({"sector": "Retail", "size": "small", "dims": {"data": 60}})
    out = B.compare({"data": 50}, "Retail", "small", recs, key=lambda r: r["dims"])
    assert out["available"] and out["n"] == 5 and out["rows"][0]["benchmark"] == 42


# ------------------------------------------------------------------ round 8 fixes (locked in arbitration R8)
def test_loaded_store_cannot_be_corrupted_by_a_caller():                    # R8 rules-immutable
    R.load("modules")["modules"].clear()
    assert R.load("modules")["modules"]


def test_m365_is_never_counted_as_fully_replaced_by_default():               # R8 savings-share
    mods = copy.deepcopy(R.load("modules")["modules"])
    for m in mods:
        m["price"] = {"amount": 1, "currency": "USD", "unit": "per_user_month", "status": "test"}
    s = SV.estimate(tools=["m365"], employees=10, modules=mods)
    ln = s["lines"][0]
    assert ln["replace_share"] < 1 and ln["replaceable_annual"] < ln["current_annual"]
    assert s["replaceable_total"] == ln["replaceable_annual"]
    assert any(a["key"] == "replace_share" for a in s["assumptions"])


def test_installation_stated_as_excluded_without_day_rate():
    s = SV.estimate(tools=["m365"], employees=10, modules=PRICED)
    assert any(a["key"] == "installation" and a["value"] == "excluded" for a in s["assumptions"])
    s = SV.estimate(tools=["m365"], employees=10, modules=PRICED, options={"day_rate": 800})
    assert not any(a["key"] == "installation" for a in s["assumptions"])


def test_customer_spend_keeps_its_currency():                                 # R8 spend-currency
    s = SV.estimate(tools=["webflow"], spend={"webflow_premium_site": 300}, modules=PRICED, spend_currency="EUR")
    assert s["status"] == "currency_mismatch" and s["lines"][0]["currency"] == "EUR"
    assert SS.clean_fields({"spend_currency": "EUR"})["spend_currency"] == "EUR"
    assert "spend_currency" not in SS.clean_fields({"spend_currency": "BTC"})


def test_peer_benchmark_from_store_excludes_self_and_other_kinds():         # R8 benchmarks-own-aggregate
    class FakeStore:
        def list(self, n):
            rows = [{"id": f"a{i}", "status": "done", "profile": {"industry": "Retail", "size": "50-249"},
                     "result": {"dimensions": [{"id": "data", "score": 40 + i}]}} for i in range(5)]
            rows.append({"id": "x", "status": "done", "profile": {"assessment": "security", "industry": "Retail", "size": "50-249"},
                         "result": {"dimensions": [{"id": "data", "score": 99}]}})
            return rows
    recs = SS.peer_records(FakeStore(), "a0", "readiness")
    assert len(recs) == 4 and all(r["dims"]["data"] != 99 for r in recs)
    assert B.compare({"data": 50}, "Retail", "50-249", recs, key=lambda r: r["dims"])["available"] is False   # 4 < 5
    recs = SS.peer_records(FakeStore(), "new", "readiness")
    out = B.compare({"data": 50}, "Retail", "50-249", recs, key=lambda r: r["dims"])
    assert out["available"] and out["n"] == 5 and out["rows"][0]["benchmark"] == 42


# ------------------------------------------------------------------ localisation
def test_rma_translations_complete_in_7_languages():
    from engine.rma import l10n
    assert l10n.validate() == []


def test_localised_addresses_use_localised_recommendation_titles():
    from engine import i18n
    from engine.rma import l10n
    ans = {q["id"]: 0 for d in scoring.DIMENSIONS for q in d["questions"]}
    res = scoring.score(ans, {}).to_dict()
    jp = SS.analyse("readiness", {"journey": {}}, ans, res)
    de = i18n.result("de", res)
    out = l10n.localise("de", jp, l10n.titles_from(de))
    de_titles = set(l10n.titles_from(de).values())
    shown = [a for m in out["solution"]["modules"] for a in m["addresses"]]
    assert shown and all(a in de_titles for a in shown)
    assert out["labels"]["title"] == "Wo Sie auf Ihrem KI-Weg stehen" and out["journey"]["stage_name"]


# ------------------------------------------------------------------ self-service
def test_selfservice_fields_are_whitelisted():
    f = SS.clean_fields({"journey_stage": "hack", "knows_solution": "maybe", "saas_spend": {"m365_business_standard": -5,
                         "notion_plus": "120", "evil": 9}, "saas_confirmed": ["notion_plus", "x"], "seats": 0})
    assert f == {"saas_confirmed": ["notion_plus"], "saas_spend": {"notion_plus": 120.0}}


def test_selfservice_readiness_end_to_end():
    ans = {q["id"]: 1 for d in scoring.DIMENSIONS for q in d["questions"]}
    prof = {"industry": "Other", "size": "50-249", "tools": ["webflow"],
            "journey": SS.clean_fields({"journey_stage": "integrate", "knows_solution": "no"})}
    res = scoring.score(ans, prof).to_dict()
    out = SS.analyse("readiness", prof, ans, res)
    assert out["journey"]["stage"] <= 3 and out["journey"]["track"] in ("A", "A+")
    assert out["solution"]["mode"] == "documentation_and_selection" and out["solution"]["install_days"] is None
    assert out["solution"]["modules"] and out["savings"]["lines"][0]["saas"] == "webflow_premium_site"
    assert out["benchmark"]["available"] is False
