# -*- coding: utf-8 -*-
"""Compounds inside a sentence (compound_sentence_plan.md).

The compound takes a kāraka role from a verb, so its case comes from the kāraka rules and
not from the test. That case belongs to the END of the compound, whichever member ends up
there once pūrva-nipāta (SK654 / 2.2.30) has reordered them.

Members other than the last carry their vigraha case; the last carries none, as the
composer and the command line build it. The engine tests build their input here, without
either of them; the command line has its own test at the end.
"""
from copy import deepcopy

import pytest
from indic_transliteration import sanscript

from sanskrit_parser.generator import dhatu as _dhatu
from sanskrit_parser.generator import pratipadika as _pratipadika
from sanskrit_parser.generator.antaranga_prakriya import AntarangaPrakriya
from sanskrit_parser.generator.prakriya import PrakriyaVakya
from sanskrit_parser.generator.pratyaya import Adya, avasAna, strI_abs

from conftest import sutra_list

KARMAN = "Ipsitatama"      # → SK537 / 2.3.2 dvitīyā
KARANA = "sADakatama"      # → SK561 / 2.3.18 tṛtīyā
_LINGAS = ("pum", "strI", "napum")


def _member(stem, vibhakti=None, tags=(), vacana=1):
    m = deepcopy(getattr(_pratipadika, stem))
    for t in (f"vacana_{vacana}", "samAsa_vivakza", *tags):
        m.setTag(t)
    if vibhakti:
        m.setTag(f"viBakti_{vibhakti}")
        m.setTag("has_viBakti")
    return m


def _compound(stems, kind=None, *, role=None, referent=None, purva=1, purva_tags=(),
              uttara_vibhakti=None, uttara_tags=(), vacana=1):
    """The members of one compound, in input order. `purva` is the vigraha case of every
    member but the last, `vacana` the compound's number (given on its last member)."""
    ms = [_member(s, purva, purva_tags) for s in stems[:-1]]
    ms.append(_member(stems[-1], uttara_vibhakti, uttara_tags, vacana))
    if role:
        ms[-1].setTag(f"semantic_{role}")
    if kind:
        for m in ms:
            m.setTag(f"{kind}_vivakza")
    if referent:
        for t in _LINGAS:
            if ms[-1].hasTag(t):
                ms[-1].deleteTag(t)
        ms[-1].setTag(referent)
        ms[-1].setTag(f"referent_{referent}")
        if referent == "strI":
            ms.append(deepcopy(strI_abs))
    return ms


def _derive(compound):
    """(fired pre-pass sūtras, surface forms of the compound) for `compound Bajati`."""
    p = AntarangaPrakriya(sutra_list, PrakriyaVakya(
        [Adya, *compound, avasAna, deepcopy(_dhatu.Bajati), avasAna]))
    p.execute()
    fired = {aps for e in p.karaka_log for aps in e["fired"]}
    sep = avasAna.canonical()
    return fired, {"".join(x.canonical() for x in o).split(sep)[0] for o in p.output()}


# (label, compound arguments, sūtras that must fire, surface). The dual is tested in the
# tṛtīyā: its prathamā and dvitīyā look the same, so they would hide a lost case.
_BV = dict(kind="bahuvrIhi", referent="pum")
_HARI_HARA = ["hara", "hari"]       # reordered by SK903 / 2.2.32
_KRTAKRTYA = ["kftya", "kfta"]      # reordered by SK899 / 2.2.36
_CASES = [
    ("tatpurusha-karman", dict(stems=["rAjan", "puruza"], purva=6, role=KARMAN),
     ["2.3.2", "2.2.8"], "राजपुरुषम्"),
    ("bahuvrihi-no-role", dict(stems=["pIta", "ambara"], **_BV), ["2.3.46", "2.2.24"], "पीताम्बरः"),
    ("bahuvrihi-karman", dict(stems=["pIta", "ambara"], role=KARMAN, **_BV),
     ["2.3.2", "2.2.24"], "पीताम्बरम्"),
    ("bahuvrihi-karana", dict(stems=["pIta", "ambara"], role=KARANA, **_BV),
     ["2.3.18", "2.2.24"], "पीताम्बरेण"),
    ("bahuvrihi-reordered-no-role", dict(stems=_KRTAKRTYA, **_BV), ["2.2.36", "2.2.24"], "कृतकृत्यः"),
    ("bahuvrihi-reordered-karman", dict(stems=_KRTAKRTYA, role=KARMAN, **_BV),
     ["2.3.2", "2.2.36", "2.2.24"], "कृतकृत्यम्"),
    ("bahuvrihi-reordered-karana", dict(stems=_KRTAKRTYA, role=KARANA, **_BV),
     ["2.3.18", "2.2.36", "2.2.24"], "कृतकृत्येन"),
    ("bahuvrihi-reordered-fem-karana",
     dict(stems=_KRTAKRTYA, role=KARANA, kind="bahuvrIhi", referent="strI"),
     ["2.3.18", "2.2.36", "2.2.24"], "कृतकृत्यया"),
    ("bahuvrihi-reordered-plural", dict(stems=_KRTAKRTYA, vacana=3, **_BV),
     ["2.2.36", "2.2.24"], "कृतकृत्याः"),
    ("bahuvrihi-reordered-plural-karman", dict(stems=_KRTAKRTYA, vacana=3, role=KARMAN, **_BV),
     ["2.3.2", "2.2.36", "2.2.24"], "कृतकृत्यान्"),
    ("vyadhikarana-karman",
     dict(stems=["kaRWa", "kAla"], purva=7, purva_tags=["saMjYA", "vyaDikaraRa"], role=KARMAN, **_BV),
     ["2.3.2", "2.2.24", "6.3.9"], "कण्ठेकालम्"),
    # कण्ठे is moved, and keeps its own saptamī
    ("vyadhikarana-reordered",
     dict(stems=["kAla", "kaRWa"], uttara_vibhakti=7, uttara_tags=["saMjYA", "vyaDikaraRa"], **_BV),
     ["2.2.35", "2.2.24", "6.3.9"], "कण्ठेकालः"),
    ("dvandva-karana", dict(stems=["Dava", "Kadira"], kind="dvandva", role=KARANA),
     ["2.3.18", "2.2.29", "1.4.22"], "धवखदिराभ्याम्"),
    ("dvandva-three-karman", dict(stems=["Dava", "Kadira", "palASa"], kind="dvandva", role=KARMAN),
     ["2.3.2", "2.2.29", "1.4.21"], "धवखदिरपलाशान्"),
    ("dvandva-reordered-karman", dict(stems=_HARI_HARA, kind="dvandva", role=KARMAN),
     ["2.3.2", "2.2.32", "2.2.29"], "हरिहरौ"),
    ("dvandva-reordered-karana", dict(stems=_HARI_HARA, kind="dvandva", role=KARANA),
     ["2.3.18", "2.2.32", "2.2.29", "1.4.22"], "हरिहराभ्याम्"),
    ("samahara-reordered-karana",
     dict(stems=_HARI_HARA, kind="dvandva", role=KARANA, uttara_tags=["samAhAra"]),
     ["2.3.18", "2.2.32", "2.2.29", "2.4.17"], "हरिहरेण"),
    # SK751 / 2.2.38 is optional: one branch is reordered, the other is not
    ("karmadharaya-reordered-karana",
     dict(stems=["kaqAra", "puruza"], purva_tags=["viSezaRa"], role=KARANA),
     ["2.3.18", "2.2.38", "2.1.57"], ["कडारपुरुषेण", "पुरुषकडारेण"]),
    ("karmadharaya-reordered-plural",
     dict(stems=["kaqAra", "puruza"], purva_tags=["viSezaRa"], vacana=3),
     ["2.2.38", "2.1.57"], ["कडारपुरुषाः", "पुरुषकडाराः"]),
    ("ekasesa-karman", dict(stems=["rAma"] * 3, kind="ekaSeza", role=KARMAN),
     ["2.3.2", "1.2.64", "1.4.21"], "रामान्"),
]


@pytest.mark.parametrize("args,fired,want", [c[1:] for c in _CASES], ids=[c[0] for c in _CASES])
def test_compound_takes_the_case_of_its_role(args, fired, want):
    got_fired, got = _derive(_compound(**args))
    assert set(fired) <= got_fired
    want = want if isinstance(want, list) else [want]
    assert got == {sanscript.transliterate(w, sanscript.DEVANAGARI, sanscript.SLP1) for w in want}


# ── The command line builds the same input ───────────────────────────────────────────

@pytest.mark.parametrize("argv,want", [
    # no role: prathamā still, now from SK532 / 2.3.46 and not from a default
    ("-k pIta 1 -k ambara 1 --referent-linga pum", "पीताम्बरः"),
    ("-k hara 1 -k hari 1 --dvandva", "हरिहरौ"),
    # a role on the last member
    ("-k pIta 1 -k ambara 1 Ipsitatama --referent-linga pum", "पीताम्बरम्"),
    ("-k hara 1 -k hari 1 sADakatama --dvandva", "हरिहराभ्याम्"),
    ("-k rAma 1 -k rAma 1 -k rAma 1 Ipsitatama --ekasesa", "रामान्"),
    # an explicit case is kept
    ("-k pIta 1 -k ambara 1 v3 --referent-linga pum", "पीताम्बरेण"),
    ("-k hara 1 -k hari 1 v3 --dvandva", "हरिहराभ्याम्"),
])
def test_command_line_leaves_the_last_case_to_the_engine(argv, want):
    from sanskrit_parser.generator import cmd_line as cl
    args = cl.get_args([*argv.split(), "--samasa"])
    for w in args.karaka_words:          # the --samasa loop
        w.setTag("samAsa_vivakza")
    if args.referent_linga:
        words = cl.prepare_bahuvrihi(args.karaka_words, args.referent_linga)
    elif args.dvandva:
        words = cl.prepare_dvandva(args.karaka_words, args.samahara)
    else:
        words = cl.prepare_ekasesa(args.karaka_words)
    _, got = _derive(words)
    assert got == {sanscript.transliterate(want, sanscript.DEVANAGARI, sanscript.SLP1)}
