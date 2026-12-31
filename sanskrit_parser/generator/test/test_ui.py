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
