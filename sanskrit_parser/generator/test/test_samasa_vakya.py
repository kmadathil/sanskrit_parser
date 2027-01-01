# -*- coding: utf-8 -*-
"""Compounds inside a sentence (compound_sentence_plan.md).

The compound takes a kāraka role from a verb, so its case comes from the kāraka rules and
not from the test. That case belongs to the END of the compound, whichever member ends up
there once pūrva-nipāta (SK654 / 2.2.30) has reordered them.

Members other than the last carry their vigraha case; the last carries none, as the
composer and the command line build it. The engine tests build their input here, without
either of them; the command line has its own tests at the end.

With sandhi between words there is no avasAna to separate two compounds. ?samAsa_gaRa_<n>
on the members says which compound each belongs to.
"""
from copy import deepcopy

import pytest
from indic_transliteration import sanscript

from sanskrit_parser.generator import dhatu as _dhatu
from sanskrit_parser.generator import pratipadika as _pratipadika
from sanskrit_parser.generator.antaranga_prakriya import AntarangaPrakriya
from sanskrit_parser.generator.paribhasha import anusvara_jhal_string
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


# ── Neighbours under sandhi ──────────────────────────────────────────────────────────

def _grouped(compound, n):
    for m in compound:
        if not m.hasTag("pratyaya"):
            m.setTag(f"samAsa_gaRa_{n}")
    return compound


def _derive_joined(*words):
    """(units after the pre-passes, surface forms) for words with only sandhi between them.
    A unit is the set of groups in one top-level element that has a member in it."""
    p = AntarangaPrakriya(sutra_list, PrakriyaVakya([Adya, *(o for w in words for o in w), avasAna]))
    units = []
    for x in p._karaka_branches[0]:
        members = [m for m in (x if isinstance(x, list) else [x]) if m.hasTag("prAtipadika")]
        if members:
            units.append({t for m in members for t in m.tags if t.startswith("samAsa_gaRa_")})
    p.execute()
    sep = avasAna.canonical()
    return units, {"".join(x.canonical() for x in o).rstrip(sep) for o in p.output()}


_PAIRED = {
    "dvandva": (dict(stems=["Dava", "Kadira"], kind="dvandva"), "DavaKadirO"),
    "dvandva-reordered": (dict(stems=_HARI_HARA, kind="dvandva"), "hariharO"),
    "samahara": (dict(stems=_HARI_HARA, kind="dvandva", uttara_tags=["samAhAra"]), "hariharam"),
    "ekasesa": (dict(stems=["rAma", "rAma"], kind="ekaSeza"), "rAmO"),
    "bahuvrihi": (dict(stems=_KRTAKRTYA, **_BV), "kftakftyaH"),
    "tatpurusha": (dict(stems=["rAjan", "puruza"], purva=6), "rAjapuruzaH"),
    "tatpurusha-genitive": (dict(stems=["rAjan", "puruza"], purva=6, uttara_vibhakti=6),
                            "rAjapuruzasya"),
}


def _sandhi(a, b):
    """The forms of `a` + `b`, for the few endings and beginnings in _PAIRED."""
    if a.endswith("m"):                                  # 8.3.23, optionally 8.4.59
        # r~ is what the engine gives any final m before r, in plain words too (हरिम् + रामः).
        # Strictly r has no nasal counterpart; drop it here if 8.4.59 is ever narrowed.
        nasal = {"D": "n", "k": "N", "r": "r~"}.get(b[0])
        return {a[:-1] + "M" + b} | ({a[:-1] + nasal + b} if nasal else set())
    if a.endswith("aH") and b[0] in "Dhr":               # 6.1.114, 6.1.87
        return {a[:-2] + "o" + b}
    return {a + b}


@pytest.mark.parametrize("second", _PAIRED)
@pytest.mark.parametrize("first", _PAIRED)
def test_neighbouring_compounds_stay_apart_under_sandhi(first, second):
    (a, sa), (b, sb) = _PAIRED[first], _PAIRED[second]
    units, got = _derive_joined(_grouped(_compound(**a), 1), _grouped(_compound(**b), 2))
    assert units == [{"samAsa_gaRa_1"}, {"samAsa_gaRa_2"}]
    assert got == _sandhi(sa, sb)


def test_three_compounds_in_a_row():
    words = [_grouped(_compound(**_PAIRED["dvandva-reordered"][0]), n) for n in (1, 2, 3)]
    units, got = _derive_joined(*words)
    assert units == [{"samAsa_gaRa_1"}, {"samAsa_gaRa_2"}, {"samAsa_gaRa_3"}]
    assert got == {"hariharO" * 3}


def test_neighbouring_compounds_take_their_own_roles():
    a = _grouped(_compound(_HARI_HARA, "dvandva", role=KARANA), 1)
    b = _grouped(_compound(["rAma"] * 3, "ekaSeza", role=KARMAN), 2)
    assert _derive_joined(a, b)[1] == _sandhi("hariharAByAm", "rAmAn")


def test_optional_order_is_free_in_each_neighbour():
    """SK751 / 2.2.38 forks in each compound, not once for both."""
    words = [_grouped(_compound(["kaqAra", "puruza"], purva_tags=["viSezaRa"], uttara_vibhakti=6), n)
             for n in (1, 2)]
    forms = {"kaqArapuruzasya", "puruzakaqArasya"}
    got = _derive_joined(*words)[1]
    assert {forms_a + forms_b for forms_a in forms for forms_b in forms} >= got
    assert {f + f for f in forms} <= got


@pytest.mark.parametrize("putra_first", [False, True])
def test_a_plain_word_beside_a_compound_stays_out(putra_first):
    rajapurusha = _grouped(_compound(["rAjan", "puruza"], purva=6, uttara_vibhakti=6), 1)
    putra = deepcopy(_pratipadika.putra)
    putra.setTag("vacana_1")
    words = [[putra], rajapurusha] if putra_first else [rajapurusha, [putra]]
    units, got = _derive_joined(*words)
    want = [{"samAsa_gaRa_1"}, set()]
    assert units == (want[::-1] if putra_first else want)
    assert got == {"putrorAjapuruzasya" if putra_first else "rAjapuruzasyaputraH"}


@pytest.mark.parametrize("tagged", [True, False])
def test_members_of_one_group_still_combine(tagged):
    """One group tag on all, or, as input had it before the tag, none on any."""
    c = _compound(["Dava", "Kadira", "palASa"], "dvandva")
    units, got = _derive_joined(_grouped(c, 1) if tagged else c)
    assert units == [{"samAsa_gaRa_1"} if tagged else set()]
    assert got == {"DavaKadirapalASAH"}


# ── Nasals before a stop (SK123 / 8.3.24, SK124 / 8.4.58) ─────────────────────────────

_PITAMBARA = dict(stems=["pIta", "ambara"], **_BV)


@pytest.mark.parametrize("compounds,want", [
    # 8.3.24 waits while अम्बर shares its last vowel with the next word (?antAdivat)
    ([dict(stems=["ambara", "aSva"], purva=6)], {"ambarASvaH"}),             # SK85 / 6.1.101
    ([dict(stems=["ambara", "ISa"], purva=6)], {"ambareSaH"}),               # SK69 / 6.1.87
    ([dict(stems=["deva", "ambara", "aSva"], kind="dvandva")], {"ambarASvadevAH"}),
    # … and still applies when another junction follows at once
    ([dict(stems=["ambara", "aSva"], purva=6, uttara_vibhakti=2), dict(stems=_HARI_HARA, kind="dvandva")],
     {"ambarASvaMhariharO"}),
    # several nasals in one word, each restored
    ([dict(stems=["ambara", "ambara"], purva=6)], {"ambarAmbaram"}),
    ([_PITAMBARA, _PITAMBARA], {"pItAmbaraHpItAmbaraH"}),
    # right before the fix too
    ([dict(stems=["ambara", "putra"], purva=6)], {"ambaraputraH"}),
    ([dict(stems=["aSva", "ambara"], purva=6)], {"aSvAmbaram"}),
])
def test_nasal_before_a_stop_is_kept(compounds, want):
    words = [_grouped(_compound(**c), n) for n, c in enumerate(compounds)]
    assert _derive_joined(*words)[1] == want


@pytest.mark.parametrize("word,changed,parts", [
    ("putraH", False, None),
    ("ambara", True, ("aM", "bara")),
    ("pumsaH", True, ("puM", "saH")),
    ("ambarAmbaram", True, ("ambarAM", "baram")),       # the earlier nasal matches its stop
    ("ganDabanDu", True, ("ganDabaM", "Du")),
    ("pumsambara", True, ("puMsaM", "bara")),           # the earlier nasal does not
])
def test_anusvara_jhal_string(word, changed, parts):
    assert anusvara_jhal_string(word, apply=False) is changed
    if changed:
        assert anusvara_jhal_string(word) == parts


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


def _run_command(argv, capsys):
    from sanskrit_parser.generator import cmd_line as cl
    args = cl.get_args(argv.split())
    out = cl.run_karaka(args.karaka_words, args.prakriya, sutra_list, sandhi=args.sandhi)
    capsys.readouterr()
    return {"".join(str(x) for x in o) for o in out}


_HH = "--compound dvandva -k hara 1 -k hari 1"


@pytest.mark.parametrize("argv,want", [
    # the verb is not a member; each compound is a word of its own
    (f"{_HH} sADakatama --end-compound {_HH} --end-compound -w Bajati",
     {"hariharAByAm.hariharO.Bajati."}),
    (f"{_HH} --end-compound {_HH} --end-compound -w Bajati --sandhi", {"hariharOhariharOBajati."}),
    ("--compound -k rAjan 1 v6 -k puruza 1 v6 --end-compound -k putra 1 --sandhi",
     {"rAjapuruzasyaputraH."}),
    ("--compound samahara -k hara 1 -k hari 1 --end-compound --compound ekasesa -k rAma 1 -k rAma 1 "
     "--end-compound", {"hariharam.rAmO."}),
    ("--compound bahuvrihi-strI -k pIta 1 -k ambara 1 sADakatama --end-compound -w Bajati",
     {"pItAmbarayA.Bajati."}),
    # strI_abs belongs to the member before it, the last one too
    ("--compound -k gaura 1 v6 -w strI_abs -k putra 1 --end-compound -w Bajati", {"gOrIputraH.Bajati."}),
    ("--compound bahuvrihi-pum -k bahu 1 -k kumAra 1 -w strI_abs --end-compound -w Bajati",
     {"bahukumArIkaH.Bajati."}),
])
def test_command_line_compounds_in_a_sentence(argv, want, capsys):
    assert _run_command(argv, capsys) == want


@pytest.mark.parametrize("argv,message", [
    ("--compound -k rAjan 1 v6 -k puruza 1", "without --end-compound"),
    ("-k rAjan 1 --end-compound", "without --compound"),
    ("--compound dvandva -k hara 1 --end-compound", "at least two members"),
    (f"{_HH} {_HH} --end-compound --end-compound", "inside another"),
    (f"{_HH} --end-compound --samasa", "cannot be used with"),
])
def test_command_line_rejects_a_malformed_compound(argv, message, capsys):
    from sanskrit_parser.generator import cmd_line as cl
    with pytest.raises(SystemExit):
        cl.get_args(argv.split())
    assert message in capsys.readouterr().err
