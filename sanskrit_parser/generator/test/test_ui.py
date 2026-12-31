# -*- coding: utf-8 -*-
"""Web UI tests (ui/app.py): it imports, its pages render, and the Vākya Composer
derives every samāsa preset.

The import alone is worth a test: app.py names individual stems, so deleting one from
pratipadika.py breaks the UI while every engine test stays green (रमा / निशा, 2026-08).
"""
import pytest

from karaka_list import karaka_tests
from sanskrit_parser.generator.ui import app as ui
from sanskrit_parser.generator.ui.samasa_presets import SAMASA_PRESETS


@pytest.fixture(scope="module")
def client():
    return ui.app.test_client()


def _derive(client, sentence, **options):
    r = client.post("/api/karaka", json={"sentence": sentence, **options})
    assert r.status_code == 200, r.get_json()
    return r.get_json()


@pytest.mark.parametrize("path", ["/", "/karaka", "/karaka/gallery", "/api/objects"])
def test_page_loads(client, path):
    assert client.get(path).status_code == 200


@pytest.mark.parametrize("preset", SAMASA_PRESETS,
                         ids=[f"{p['group']}-{p['dev']}" for p in SAMASA_PRESETS])
def test_samasa_preset(client, preset):
    d = _derive(client, preset["sentence"], **preset["options"])
    assert len(d["compounds"]) == 1
    # A type means the samāsa pre-pass ran; without it the surface could be mere sandhi.
    assert d["compounds"][0]["type"], "no compound formed"
    assert set(d["compounds"][0]["surface"]) == set(preset["expect"])


def test_preset_words_are_selectable():
    inv = ui.KARAKA_INVENTORIES
    stems, words, sems, tags = (
        {i[k] for i in inv[f]} for f, k in
        (("stems", "name"), ("particles", "name"), ("sam_sem_tags", "tag"), ("member_tags", "tag")))
    for p in SAMASA_PRESETS:
        for w in p["sentence"]:
            assert w["word"] in words if "word" in w else w["stem"] in stems
            assert set(w.get("sem", [])) <= sems
            assert set(w.get("tags", [])) <= tags


@pytest.mark.parametrize(
    "case", [c for c in karaka_tests if any(w.get("strI_abs") for w in c["sentence"])],
    ids=lambda c: c["label"])
def test_live_feminine_in_sentence(client, case):
    d = _derive(client, case["sentence"])
    assert [set(w["forms"]) for w in d["words"]] == [set(e["forms"]) for e in case["expect"]]


def test_feminine_referent_affix_stays_with_the_compound(client):
    """The ṭāp of a fem-referent bahuvrīhi goes after its uttara, not after the sentence."""
    members = next(p for p in SAMASA_PRESETS if p["dev"] == "पीताम्बरा")["sentence"]
    d = _derive(client, [*members, {"verb": "gataH"}], referent_linga="strI")
    assert d["compounds"][0]["surface"] == ["पीताम्बरा"]
    assert d["words"][-1]["forms"] == ["गतः"]


def test_ekasesa_role_is_on_the_surviving_member(client):
    preset = next(p for p in SAMASA_PRESETS if p["dev"] == "हंसौ")
    d = _derive(client, preset["sentence"], **preset["options"])
    assert [w["samasa"] for w in d["words"]] == [[], ["ekaSeza_Sizyate"]]


# ── Composer trace: what fired, on what, to what effect, in which order, and why ──────

def _preset(client, dev, **extra):
    p = next(p for p in SAMASA_PRESETS if p["dev"] == dev)
    return _derive(client, p["sentence"], **p["options"], encoding="slp1", **extra)


def _added(step, obj):
    return {t for e in step["effects"] if e["obj"] == obj for t in e["added"]}


def test_fired_karaka_steps_name_their_object_and_effect(client):
    d = _derive(client, [{"stem": "hari", "vacana": 1, "sem": ["semantic_Ipsitatama"]},
                         {"verb": "Bajati"}], encoding="slp1")
    assert [(s["aps"], s["from"], s["verb"]) for s in d["fired"]] == [
        ("1.4.49", "hari", "Bajati"), ("2.3.2", "hari", "Bajati")]
    assert "kAraka_karma" in _added(d["fired"][0], "hari")
    assert "viBakti_2" in _added(d["fired"][1], "hari")


def test_fired_samasa_steps_are_in_firing_order(client):
    d = _preset(client, "हरिहरौ")
    # hari, entered last, has no case of its own: SK532 / 2.3.46 gives the compound prathamā
    assert (d["fired"][0]["aps"], d["fired"][0]["from"]) == ("2.3.46", "hari")
    first, second = d["fired"][1:3]
    # pūrva-nipāta reorders the members before the compound is formed
    assert (first["aps"], first["from"], first["to"]) == ("2.2.32", "hara | hari", "hari | hara")
    assert second["aps"] == "2.2.29"
    assert "dvandva" in _added(second, "hara")


def test_compound_is_derived_before_its_sentence(client):
    """The trace used to open with the final 8.2.66/8.3.15 and only then derive the members."""
    phon = _preset(client, "महाराजः")["phon"]
    in_compound = [bool(s["section"]) for s in phon]
    assert in_compound == sorted(in_compound, reverse=True) and in_compound[0]
    aps = [s["aps"] for s in phon]
    assert aps.index("2.4.71") < aps.index("6.4.144") < aps.index("8.2.66") < aps.index("8.3.15")
    assert phon[-1]["to"] == "mahArAjaH"


def test_vibhasha_branches_are_kept_apart(client):
    d = _preset(client, "हस्तेबन्धः")
    assert [s["section"]["forms"] for s in d["phon"] if s["section"]] \
        == [["hastebanDas"]] * 5 + [["hastabanDas"]] * 5
    assert [s["branch"]["form"] for s in d["phon"] if s["branch"]] == ["hastebanDaH", "hastabanDaH"]
    assert ["6.3.13"] in [s["declined"] for s in d["fired"]]


@pytest.mark.parametrize("dev", ["महाराजः", "हरिहरौ", "हस्तेबन्धः", "रामौ"])
def test_evaluation_explains_every_step(client, dev):
    d, plain = _preset(client, dev, eval=True), _preset(client, dev)
    assert d["branches"] == plain["branches"]
    for s in d["fired"] + d["phon"]:
        recs = {r["aps"]: r for r in s["eval"]["sutras"]}
        # Also for an optional sūtra, which is disabled on its input once it has fired.
        assert recs[s["aps"]]["condition_pass"], s["aps"]
        assert recs[s["aps"]]["condition_detail"], s["aps"]
        failed = [r for r in recs.values() if r["condition_pass"] is False]
        assert any(not c["result"] for r in failed for c in r["condition_detail"])
        for other in s["also"]:
            assert any(other["aps"] in (t["s1"], t["s2"]) for t in s["eval"]["priority_trace"])


# ── Several compounds in one sentence ─────────────────────────────────────────────────

def _compound(dev, **over):
    """A preset as a {"compound": …} sentence item, the form the composer sends."""
    p = next(p for p in SAMASA_PRESETS if p["dev"] == dev)
    o = p["options"]
    return {"compound": p["sentence"], "samahara": o.get("samahara", False),
            "type": "bahuvrihi" if "referent_linga" in o else o.get("samasa_type", ""),
            "referent_linga": o.get("referent_linga"), **over}


@pytest.mark.parametrize("preset", SAMASA_PRESETS,
                         ids=[f"{p['group']}-{p['dev']}" for p in SAMASA_PRESETS])
def test_preset_as_compound_item(client, preset):
    d = _derive(client, [_compound(preset["dev"])])
    assert [set(c["surface"]) for c in d["compounds"]] == [set(preset["expect"])]


def test_compounds_of_different_kinds_in_one_sentence(client):
    devs = ["हरिहरौ", "महाराजः", "पीताम्बरा", "रामौ", "हंसौ", "वाक्त्वचम्"]
    d = _derive(client, [_compound(dev) for dev in devs[:3]] + [{"verb": "gataH"}]
                + [_compound(dev) for dev in devs[3:]])
    assert [c["surface"] for c in d["compounds"]] == [[dev] for dev in devs]
    assert [c["type"] for c in d["compounds"]] == [
        ["dvandva"], ["karmaDAraya", "tatpuruza"], ["bahuvrIhi"],
        ["ekaSeza_Sizyate"], ["ekaSeza_Sizyate"], ["dvandva"]]
    assert d["branches"] == ["हरिहरौ महाराजः पीताम्बरा गतः रामौ हंसौ वाक्त्वचम्"]


def test_neighbouring_compounds_of_one_kind_stay_apart(client):
    d = _derive(client, [_compound("हरिहरौ"), _compound("हरिहरौ")])
    assert d["branches"] == ["हरिहरौ हरिहरौ"]


@pytest.mark.parametrize("dev", ["हरिहरौ", "रामौ", "वाक्त्वचम्"])
def test_neighbouring_compounds_stay_apart_under_sandhi(client, dev):
    d = _derive(client, [_compound(dev), _compound(dev)], sandhi=True)
    want = {"वाक्त्वचम्": ["वाक्त्वचंवाक्त्वचम्", "वाक्त्वचव्ँवाक्त्वचम्"]}.get(dev, [dev + dev])
    assert set(d["branches"]) <= set(want) and want[0] in d["branches"]
    assert len(d["compounds"]) == 2


def test_plain_word_after_a_genitive_compound_stays_out_under_sandhi(client):
    c = _compound("राजपुरुषः")
    *rest, last = c["compound"]
    c["compound"] = [*rest, {**last, "vibhakti": 6}]
    d = _derive(client, [c, {"stem": "putra"}], sandhi=True)
    assert d["branches"] == ["राजपुरुषस्यपुत्रः"]


@pytest.mark.parametrize("dev,karman,karana", [
    ("राजपुरुषः", "राजपुरुषम्", "राजपुरुषेण"),
    ("पीताम्बरः", "पीताम्बरम्", "पीताम्बरेण"),
    ("पीताम्बरा", "पीताम्बराम्", "पीताम्बरया"),
    ("बहुयशस्कः", "बहुयशस्कम्", "बहुयशस्केन"),
    ("बहुकुमारीकः", "बहुकुमारीकम्", "बहुकुमारीकेण"),
    ("स्त्रीप्रमाणः", "स्त्रीप्रमाणम्", "स्त्रीप्रमाणेन"),
    ("धवखदिरौ", "धवखदिरौ", "धवखदिराभ्याम्"),
    ("हरिहरौ", "हरिहरौ", "हरिहराभ्याम्"),
    ("वाक्त्वचम्", "वाक्त्वचम्", "वाक्त्वचेन"),
    ("रामाः", "रामान्", "रामैः")])
def test_kaaraka_role_sets_the_case_of_a_compound(client, dev, karman, karana):
    for sem, want in (("Ipsitatama", karman), ("sADakatama", karana)):
        c = _compound(dev)
        *rest, last = c["compound"]
        c["compound"] = [*rest, {**last, "sem": [f"semantic_{sem}"]}]
        d = _derive(client, [c, {"verb": "Bajati"}])
        assert d["compounds"][0]["surface"] == [want]


def test_roles_follow_reordered_members(client):
    """2.2.32 puts hari first, though it was entered last: it is the pūrvapada."""
    d = _derive(client, [_compound("हरिहरौ")], encoding="slp1")
    assert {w["input"]: "samAsaPurva" in w["samasa"] for w in d["words"]} == {"hara": False, "hari": True}


@pytest.mark.parametrize("item", [
    {"compound": [{"stem": "rAma"}]},
    {"compound": [{"stem": "rAma"}, {"verb": "gataH"}]},
    _compound("रामौ", type="nonesuch"),
    _compound("पीताम्बरः", referent_linga=None)],
    ids=["one member", "verb member", "bad type", "bahuvrihi without referent"])
def test_bad_compound_is_rejected(client, item):
    r = client.post("/api/karaka", json={"sentence": [item]})
    assert r.status_code == 400 and "Sentence error" in r.get_json()["error"]
