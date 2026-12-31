# -*- coding: utf-8 -*-
"""
@author: Karthik Madathil (github: @kmadathil)

"""
from argparse import ArgumentParser, Action

import logging
# First we disable the root logger handlers
rootlogger = logging.getLogger()
for h in rootlogger.handlers:
    rootlogger.removeHandler(h)
rootlogger.addHandler(logging.NullHandler())


import sys
import codecs
from copy import deepcopy

from indic_transliteration import sanscript
from sanskrit_parser.generator.paninian_object import PaninianObject
from sanskrit_parser.generator.prakriya import PrakriyaVakya
from sanskrit_parser.generator.prakriya_factory import PrakriyaFactory
from sanskrit_parser.generator.pratyaya import *  # noqa: F403
from sanskrit_parser.generator.dhatu import *  # noqa: F403
from sanskrit_parser.generator.pratipadika import *  # noqa: F403
from sanskrit_parser.generator.avyaya import *  # noqa: F403, F401
from sanskrit_parser.generator.sutras_yaml import SutraFactory
from sanskrit_parser import enable_file_logger, enable_console_logger

logger = logging.getLogger(__name__)


def run_pp(s, prakriya, sutra_list, verbose=False, tag_display=False):
    pl = [Adya]
    # Assemble list of inputs
    for i in range(len(s)):
        def _gen_obj(s, i):
            if isinstance(s[i], tuple) or isinstance(s[i], list):
                lelem = [_gen_obj(s[i], ii) for (ii, ss) in enumerate(s[i])]
            else:
                lelem = s[i]
            return lelem
        lelem = _gen_obj(s, i)
        pl.append(lelem)
    p = PrakriyaFactory(prakriya, sutra_list, PrakriyaVakya(pl))
    p.execute()
    if verbose:
        p.describe(tag_display=tag_display)
    o = p.output()
    return o


def _default_vigraha_case(words):
    """Prathamā for each --samasa member with no case of its own, except the last: its case
    is the compound's, which the kāraka rules assign (SK532 / 2.3.46 prathamā if it has no
    role)."""
    for w in words[:-1]:
        if not w.hasTag("has_viBakti"):
            w.setTag("viBakti_1")
            w.setTag("has_viBakti")


# Kāraka sentence: assemble tagged participant nouns + verb/particle padas
# (built by the -k/-w options) into one input list and run the engine. The
# AntarangaPrakriya pre-pass assigns kāraka/vibhakti tags and inserts sups.
def prepare_bahuvrihi(words, referent_linga):
    """Tag the --samasa members as a BAHUVRĪHI (bahuvrihi_plan.md B0). The exocentric
    compound declines in an EXTERNAL referent's liṅga (anyapadārtha, SK830/2.2.24), not
    the uttara's. Marks every member ?bahuvrIhi_vivakza (the intent SK830/2.2.28/2.2.26
    gate on) + a default prathamā on each but the last; sets the referent liṅga on the
    uttara (last member), preserving its vigraha femininity as ?uttara_strI (needed by
    the B1 puṁvadbhāva). A strī referent appends strI_abs (ṭāp) so an a-stem uttara
    feminises (पीताम्बर → पीताम्बरा). Returns the (possibly strI_abs-extended) word list."""
    for w in words:
        w.setTag("bahuvrIhi_vivakza")
    _default_vigraha_case(words)
    uttara = words[-1]
    if uttara.hasTag("strI"):
        uttara.setTag("uttara_strI")
    for t in ("pum", "strI", "napum"):
        if uttara.hasTag(t):
            uttara.deleteTag(t)
    uttara.setTag(referent_linga)
    uttara.setTag(f"referent_{referent_linga}")
    if referent_linga == "strI":
        return list(words) + [deepcopy(strI_abs)]  # noqa: F405
    return words


def prepare_dvandva(words, samahara=False):
    """Tag the --samasa members as a DVANDVA (samasa_completion_plan.md D0/D1). The
    itaretara dvandva's vacana is DERIVED — the sum of the members (धव + खदिर → द्विवचन
    धवखदिरौ; three → बहुवचन). Marks each member ?dvandva_vivakza + a default prathamā
    on each but the last. With samahara=True it is a समाहार (aggregate): 2.4.17 स नपुंसकम्
    makes it napuṁsaka ekavacana (वाक् च त्वक् च = वाक्त्वचम्); ?samAhAra is set on the
    uttara (as the composer supplies it for a heterogeneous pair)."""
    for w in words:
        w.setTag("dvandva_vivakza")
    _default_vigraha_case(words)
    if samahara:
        words[-1].setTag("samAhAra")
    return words


def prepare_ekasesa(words):
    """Tag the --samasa members as an EKAŚEṢA (samasa_completion_plan.md E0). Several
    sarūpa (same-form) padas in one vibhakti collapse to a SINGLE surviving pada, which
    takes the summed vacana (राम + राम → रामौ; three → रामाः). Marks each member
    ?ekaSeza_vivakza + a default prathamā on each but the last."""
    for w in words:
        w.setTag("ekaSeza_vivakza")
    _default_vigraha_case(words)
    return words


COMPOUND_TYPES = ("tatpurusha", "bahuvrihi-pum", "bahuvrihi-strI", "bahuvrihi-napum",
                  "dvandva", "samahara", "ekasesa")


def prepare_compound(words, ctype, group):
    """Tag the words between --compound and --end-compound as compound number `group`.
    ?samAsa_gaRa_<group> keeps it apart from its neighbours in the sentence. `ctype` is one of
    COMPOUND_TYPES; "tatpurusha" (also avyayībhāva) leaves the kind to the rules. A strI_abs
    among the words is the affix of the member before it, not a member. Returns the word list,
    with strI_abs added for a feminine referent."""
    members = [w for w in words if not w.hasTag("pratyaya")]
    for w in members:
        w.setTag("samAsa_vivakza")
        w.setTag(f"samAsa_gaRa_{group}")
    if ctype.startswith("bahuvrihi-"):
        # what it returns beyond the members is the referent's strI_abs
        return list(words) + prepare_bahuvrihi(members, ctype.split("-")[1])[len(members):]
    if ctype in ("dvandva", "samahara"):
        prepare_dvandva(members, samahara=ctype == "samahara")
    elif ctype == "ekasesa":
        prepare_ekasesa(members)
    return list(words)


def _one_word(a, b):
    """Whether `b` continues the word `a` is in: a pratyaya, or the same --compound."""
    group = {t for t in a.tags if t.startswith("samAsa_gaRa_")}
    return b.hasTag("pratyaya") or bool(group & set(b.tags))


def run_karaka(words, prakriya, sutra_list, sandhi=False, verbose=False, tag_display=False):
    # A single Adya marks sentence start (added once). By default each word is
    # followed by its own avasAna (isolated per-word forms, no inter-word
    # sandhi); with sandhi=True only a trailing avasAna is added so adjacent
    # words sandhi together. A --compound is one word.
    pl = [Adya]  # noqa: F405
    stem = None
    for w, nxt in zip(words, [*words[1:], None]):
        pl.append(w)
        if not w.hasTag("pratyaya"):
            stem = w       # an affix does not carry the group tag; its stem does
        if not sandhi and not (stem is not None and nxt is not None and _one_word(stem, nxt)):
            pl.append(avasAna)  # noqa: F405
    if sandhi:
        pl.append(avasAna)  # noqa: F405
    for w in words:
        logger.info(f"{w} {w.tags}")
    p = PrakriyaFactory(prakriya, sutra_list, PrakriyaVakya(pl))
    p.execute()
    if verbose:
        p.describe(tag_display=tag_display)
    o = p.output()
    outs = [''.join([str(x) for x in y]) for y in o]
    out_devs = [sanscript.transliterate(s, sanscript.SLP1, sanscript.DEVANAGARI) for s in outs]
    print("Output:")
    for s, d in zip(outs, out_devs):
        print(f"  {d}  ({s})")
    # Per-word kāraka summary from the pre-pass log.
    klog = getattr(p, "karaka_log", [])
    if klog:
        print("Kāraka pre-pass:")
        for e in klog:
            kv = [t for t in e["tags"]
                  if t.startswith("kAraka_")
                  or (t.startswith("viBakti_") and t[8:].isdigit())
                  or t in ("karmapravacanIya", "kp_pUrva", "kp_para",
                           "kp_dvitIyA", "kp_pancamI", "kp_pancamI_pratinidhi",
                           "kp_saptamI",
                           # samāsa role/saṁjñā tags (avyayībhāva + tatpuruṣa pre-pass)
                           "samAsa", "samAsaPurva", "upasarjana",
                           "avyayIBAva", "bahuvrIhi", "dvigu",
                           "tatpuruza", "karmaDAraya", "naY")]
            fired = ", ".join(e["fired"]) if e["fired"] else "—"
            label = "samāsa" if e.get("samasa") else "kāraka"
            print(f"  @{e['index']} ({label}): {', '.join(kv) or 'no tags'}  (fired: {fired})")
    return o


# Insert all sup vibhaktis one after the other, with avasAnas
# Return results with avasAnas stripped as 8x3 list of lists
def generate_vibhakti(pratipadika, prakriya, sutra_list, verbose=False, tag_display=False):
    r = []
    if isinstance(pratipadika, list):
        pratipadikax = pratipadika [-1]
    else:
        pratipadikax = pratipadika
    for ix, s in enumerate(sups):  # noqa: F405
        # Sarvanāmas (pronouns) have no vocative (sambōdhana = row 8)
        if ix == 7 and pratipadikax.hasTag("sarvanAma"):
            continue
        if verbose:
            logger.info(f"Vibhakti {ix+1} {s}")
        else:
            logger.debug(f"Vibhakti {ix+1} {s}")
        r.append([])
        for jx, ss in enumerate(s):
            # For nitya eka/dvi/bahuvacana, generate only the appropriate
            if (((jx == 0) and pratipadikax.hasTag("nityEkavacana")) or
                ((jx == 1) and pratipadikax.hasTag("nityadvivacana")) or
                ((jx == 2) and pratipadikax.hasTag("nityabahuvacana")) or
                (not (pratipadikax.hasTag("nityEkavacana") or
                      pratipadikax.hasTag("nityadvivacana") or
                      pratipadikax.hasTag("nityabahuvacana")))):
                if prakriya=="AntarangaPrakriya":
                    t = [*pratipadika, ss, avasAna]  # noqa: F405
                else:
                    t = [(pratipadika, ss), avasAna]  # noqa: F405
                _r = run_pp(t, prakriya, sutra_list, verbose, tag_display=tag_display)
                r[-1].append(_r)
                p = [''.join([str(x) for x in y]) for y in _r]
                pp = ", ".join([x.strip('.') for x in p])
                if verbose:
                    logger.info(f"Vacana {jx+1} {ss} {pp}")
                else:
                    logger.debug(f"Vacana {jx+1} {ss} {pp}")
    return r



last_option = False


class CustomAction(Action):
    def __init__(self, option_strings, dest, nargs=None, **kwargs):
        # if nargs is not None:
        #   raise ValueError("nargs not allowed")
        super(CustomAction, self).__init__(option_strings, dest, nargs, **kwargs)
        logger.debug(f"Initializing CustomAction {option_strings}, {dest}")

    def __call__(self, parser, namespace, values, option_string=None):
        logger.debug('%r %r %r' % (namespace, values, option_string))
        global last_option
        assert not last_option, f"Option {option_string} added after avasana"
        if getattr(namespace, self.dest) is None:
            _n = []
            # This tracks the hierarchical input list
            setattr(namespace, self.dest, _n)
            # Last item of this is always the current level of the input
            setattr(namespace, "pointer", [_n])
        if values is not None:
            if isinstance(values, str):
                values = [values]
            for v in values:
                assert v in globals(), f"{v} is not defined!"
                getattr(namespace, "pointer")[-1].append(globals()[v])
        else:
            if option_string == "-o":  # Open
                _l = []
                # Add a new level at the end of current list
                getattr(namespace, "pointer")[-1].append(_l)
                # Designate new list as current list
                getattr(namespace, "pointer").append(_l)
            elif option_string == "-c":  # Close
                # Current is updated to previous
                getattr(namespace, "pointer").pop()
            elif option_string == "-a":  # AvasAna
                # Add avasana
                lav = getattr(namespace, self.dest)
                setattr(namespace, self.dest, [lav, avasAna])  # noqa: F405
                last_option = True
            else:
                logger.error(f"Unrecognized Option {option_string}")


class CustomActionSamasa(Action):
    """Like CustomAction but wraps each looked-up pratipadika with in_compound().

    Used for -m / --samasta-pratipadika: marks the uttara-pada as being in
    compound (samāsa) context by deep-copying and setting the ?samAsa tag.
    """
    def __init__(self, option_strings, dest, nargs=None, **kwargs):
        super(CustomActionSamasa, self).__init__(option_strings, dest, nargs, **kwargs)
        logger.debug(f"Initializing CustomActionSamasa {option_strings}, {dest}")

    def __call__(self, parser, namespace, values, option_string=None):
        logger.debug('%r %r %r' % (namespace, values, option_string))
        global last_option
        assert not last_option, f"Option {option_string} added after avasana"
        if getattr(namespace, self.dest) is None:
            _n = []
            setattr(namespace, self.dest, _n)
            setattr(namespace, "pointer", [_n])
        if isinstance(values, str):
            values = [values]
        for v in values:
            assert v in globals(), f"{v} is not defined!"
            getattr(namespace, "pointer")[-1].append(in_compound(globals()[v]))  # noqa: F405


class CustomActionSamasaTagged(Action):
    """Like CustomActionSamasa but additionally sets one extra tag (e.g. ?dvigu,
    ?bahuvrIhi) on each pratipadika.

    Equivalent to in_context(in_compound(x), <tag>) — used by the --dvigu and
    --bahuvrihi options so the user can mark a compound's uttara-pada with the
    relevant compound-type saṁjñā for testing SK479/480/481/482 etc. from the CLI.
    The ?samAsa tag is added automatically (via in_compound).
    """
    # extra_tag is set per-option via partial / subclass below.
    extra_tag = None

    def __init__(self, option_strings, dest, nargs=None, **kwargs):
        super(CustomActionSamasaTagged, self).__init__(option_strings, dest, nargs, **kwargs)
        logger.debug(f"Initializing CustomActionSamasaTagged ({self.extra_tag}) "
                     f"{option_strings}, {dest}")

    def __call__(self, parser, namespace, values, option_string=None):
        logger.debug('%r %r %r' % (namespace, values, option_string))
        global last_option
        assert not last_option, f"Option {option_string} added after avasana"
        assert self.extra_tag is not None, "extra_tag must be set on subclass"
        if getattr(namespace, self.dest) is None:
            _n = []
            setattr(namespace, self.dest, _n)
            setattr(namespace, "pointer", [_n])
        if isinstance(values, str):
            values = [values]
        for v in values:
            assert v in globals(), f"{v} is not defined!"
            wrapped = in_context(in_compound(globals()[v]), self.extra_tag)  # noqa: F405
            getattr(namespace, "pointer")[-1].append(wrapped)


class CustomActionDvigu(CustomActionSamasaTagged):
    """--dvigu / -D: wrap each pratipadika with ?samAsa + ?dvigu."""
    extra_tag = "dvigu"


class CustomActionBahuvrihi(CustomActionSamasaTagged):
    """--bahuvrihi / -B: wrap each pratipadika with ?samAsa + ?bahuvrIhi."""
    extra_tag = "bahuvrIhi"


class CustomActionPurvaPada(Action):
    """Like CustomAction but wraps each looked-up pratipadika with as_purva_pada().

    Used for -u / --purva-pada: marks a pratipadika as the pūrva-pada in a
    compound by deep-copying and setting the ?samAsaPurva tag.
    """
    def __init__(self, option_strings, dest, nargs=None, **kwargs):
        super(CustomActionPurvaPada, self).__init__(option_strings, dest, nargs, **kwargs)
        logger.debug(f"Initializing CustomActionPurvaPada {option_strings}, {dest}")

    def __call__(self, parser, namespace, values, option_string=None):
        logger.debug('%r %r %r' % (namespace, values, option_string))
        global last_option
        assert not last_option, f"Option {option_string} added after avasana"
        if getattr(namespace, self.dest) is None:
            _n = []
            setattr(namespace, self.dest, _n)
            setattr(namespace, "pointer", [_n])
        if isinstance(values, str):
            values = [values]
        for v in values:
            assert v in globals(), f"{v} is not defined!"
            getattr(namespace, "pointer")[-1].append(as_purva_pada(globals()[v]))  # noqa: F405


class CustomActionKaraka(Action):
    """-k / --karaka <stem> [vacana] [vN] [sem ...]: a kāraka participant noun.

    Builds a deep copy of the predefined pratipadika <stem>, sets vacana_<N>
    (a bare digit token; default vacana_1) and each semantic primitive as a
    semantic_<prim> tag (used as-is if it already starts with "semantic_").
    A `vN` token (or `viBakti_N`) sets an explicit vigraha viBakti_<N> +
    has_viBakti on the member — the pūrva's case in a tatpuruṣa vigraha, e.g.
    `-k rAjan 1 v6` (ṣaṣṭhī rājan) for राजपुरुषः. With --samasa the pūrva sup
    then luks (2.4.71) and the compound declines in the uttara's gender (2.4.26).
    A `?tag` token sets that tag literally on the member (e.g. `-k yaSas 1 ?kap_vivakzA`
    → the 5.4.154 samāsānta कप् intent, giving बहुयशस्कम् in a bahuvrīhi).
    A pUrva/para (or yoga_pUrva/yoga_para) token sets the yoga-word governance
    DIRECTION tag yoga_pUrva/yoga_para — used when this noun is itself a non-kp
    yoga-word (anya/itara/a dik-word in 2.3.29, etc.): pūrva = governs the
    preceding noun, para = the following noun. Harmless on a plain participant.
    Appends to dest="karaka_words" — shared with --word so the sentence word
    order is preserved across the two options. Does NOT touch last_option/pointer.
    """
    _DIRECTIONS = {"pUrva": "yoga_pUrva", "yoga_pUrva": "yoga_pUrva",
                   "para": "yoga_para", "yoga_para": "yoga_para"}

    def __init__(self, option_strings, dest, nargs=None, **kwargs):
        super(CustomActionKaraka, self).__init__(option_strings, dest, nargs, **kwargs)
        logger.debug(f"Initializing CustomActionKaraka {option_strings}, {dest}")

    def __call__(self, parser, namespace, values, option_string=None):
        logger.debug('%r %r %r' % (namespace, values, option_string))
        if getattr(namespace, self.dest) is None:
            setattr(namespace, self.dest, [])
        stem = values[0]
        assert stem in globals(), f"{stem} is not defined!"
        obj = deepcopy(globals()[stem])
        vacana = 1
        vibhakti = None
        sems = []
        for tok in values[1:]:
            if tok.isdigit():
                vacana = int(tok)
            elif tok in self._DIRECTIONS:
                obj.setTag(self._DIRECTIONS[tok])
            elif tok.startswith("v") and tok[1:].isdigit():        # vN → vigraha viBakti_N
                vibhakti = int(tok[1:])
            elif tok.startswith("viBakti_") and tok[8:].isdigit():  # explicit viBakti_N
                vibhakti = int(tok[8:])
            elif tok.startswith("semantic_"):
                sems.append(tok)
            elif tok.startswith("?"):     # ?tag → set an arbitrary tag literally
                obj.setTag(tok[1:])       # e.g. ?kap_vivakzA (5.4.154 samāsānta कप् intent)
            else:
                sems.append("semantic_" + tok)
        obj.setTag(f"vacana_{vacana}")
        if vibhakti is not None:
            obj.setTag(f"viBakti_{vibhakti}")
            obj.setTag("has_viBakti")
        for s in sems:
            obj.setTag(s)
        getattr(namespace, self.dest).append(obj)


class CustomActionWord(Action):
    """-w / --word <name> [sem ...] [pUrva|para]: a predefined object by name (verb
    pada like Bajati/sevyate, a plain particle like he, or a karmapravacanīya
    particle like anu_kp), appended as a deep copy. Positional like -k (minus
    vacana): the first token is the object; following tokens are either

      * a governance-DIRECTION token — pUrva / para → which neighbour the word
        governs: the preceding noun for pūrva, the following noun for para, or
      * a semantic sense tag (bare → semantic_<tok>, or used as-is if already
        semantic_-prefixed) — how a karmapravacanīya particle carries its sense.

    The direction maps to a kp_pUrva/kp_para tag when the word is a karmapravacanīya
    usage (a sense was given), else to a yoga_pUrva/yoga_para tag for a non-kp
    yoga-word particle (dakṣiṇataḥ/dakṣiṇena/pañcakṛtvas/hetoḥ/saha…). E.g.
    `-w anu_kp lakzaRa` (anu in the lakṣaṇa sense; kp direction defaults to pūrva),
    `-w anu_kp hIna para` (governs the following noun), or `-w dakziRatas para`
    (atasartha yoga-word governing the following noun). The direction is a USER
    choice, not derived from the sense; if a sense is given and no direction token
    is supplied it defaults to kp_pUrva. Plain particles with no sense and no
    direction (he) get neither. For several words give -w repeatedly
    (`-w he -w antarA`). Shares dest="karaka_words" with --karaka to preserve
    sentence order.
    """
    _DIRECTIONS = {"pUrva": "pUrva", "kp_pUrva": "pUrva", "yoga_pUrva": "pUrva",
                   "para": "para", "kp_para": "para", "yoga_para": "para"}

    def __init__(self, option_strings, dest, nargs=None, **kwargs):
        super(CustomActionWord, self).__init__(option_strings, dest, nargs, **kwargs)
        logger.debug(f"Initializing CustomActionWord {option_strings}, {dest}")

    def __call__(self, parser, namespace, values, option_string=None):
        logger.debug('%r %r %r' % (namespace, values, option_string))
        if getattr(namespace, self.dest) is None:
            setattr(namespace, self.dest, [])
        if isinstance(values, str):
            values = [values]
        name = values[0]
        assert name in globals(), f"{name} is not defined!"
        obj = deepcopy(globals()[name])
        raw_dir = None  # "pUrva" / "para"
        has_sense = False
        for tok in values[1:]:
            if tok in self._DIRECTIONS:
                raw_dir = self._DIRECTIONS[tok]
            else:
                tag = tok if tok.startswith("semantic_") else "semantic_" + tok
                obj.setTag(tag)
                has_sense = True
        # Direction is a user choice (the engine does no inference). A kp particle
        # (sense present) gets kp_<dir>, defaulting to pūrva; a non-kp yoga-word
        # (no sense) with an explicit direction gets yoga_<dir>. Plain particles
        # (no sense, no direction) get nothing.
        if has_sense:
            obj.setTag("kp_" + (raw_dir or "pUrva"))
        elif raw_dir is not None:
            obj.setTag("yoga_" + raw_dir)
        getattr(namespace, self.dest).append(obj)


class CustomActionCompound(Action):
    """--compound [type] … --end-compound: the -k / -w words between them form one compound of
    the sentence. Unlike --samasa, the words outside stay out, and there may be several."""

    def __call__(self, parser, namespace, values, option_string=None):
        words = getattr(namespace, self.dest)
        if words is None:
            words = []
            setattr(namespace, self.dest, words)
        start, ctype = getattr(namespace, "open_compound", None) or (None, None)
        if option_string == "--compound":
            if start is not None:
                parser.error("--compound inside another; close it with --end-compound first")
            namespace.open_compound = (len(words), values)
            return
        if start is None:
            parser.error("--end-compound without --compound")
        if sum(not w.hasTag("pratyaya") for w in words[start:]) < 2:
            parser.error("a --compound needs at least two members")
        namespace.compounds = getattr(namespace, "compounds", 0) + 1
        words[start:] = prepare_compound(words[start:], ctype, namespace.compounds)
        namespace.open_compound = None


class CustomActionString(Action):
    def __init__(self, option_strings, dest, nargs=None, encoding=sanscript.SLP1, **kwargs):
        # if nargs is not None:
        #   raise ValueError("nargs not allowed")
        self.encoding = encoding
        super(CustomActionString, self).__init__(option_strings, dest, nargs, **kwargs)
        logger.debug(f"Initializing CustomAction {option_strings}, {dest}")

    def __call__(self, parser, namespace, values, option_string=None):
        global last_option
        assert not last_option, f"Option {option_string} added after avasana"
        encoding = self.encoding

        def _exec(value):
            # Shortcuts for two input tests not using predefined objects
            # If a string in the first place ends with * it's an anga
            # Else it's a pada
            # For everything else, use predefined objects
            if (value[-1] == "*"):
                value = value[:-1]
                value = PaninianObject(value, encoding)  # noqa: F405
                value.setTag("aNga")
            elif (value[-1] == "_"):
                value = value[:-1]
                value = PaninianObject(value, encoding)  # noqa: F405
                value.setTag("pada")
            else:
                value = PaninianObject(value, encoding)  # noqa: F405
            getattr(namespace, "pointer")[-1].append(value)

            logger.debug('%r %r %r' % (namespace, values, option_string))
        if getattr(namespace, self.dest) is None:
            _n = []
            # This tracks the hierarchical input list
            setattr(namespace, self.dest, _n)
            # Last item of this is always the current level of the input
            setattr(namespace, "pointer", [_n])
        if isinstance(values, list):
            for v in values:
                _exec(v)
        else:
            _exec(values)


def get_args(argv=None):
    """
      Argparse routine.
      Returns args variable
    """

    parser = ArgumentParser(description='Paninian Generator: Prakriti + Pratyaya')
    # String to encode
    parser.add_argument('--debug', action='store_true')
    parser.add_argument('-p', '--pratyaya', nargs="+", dest="inputs", action=CustomAction)
    parser.add_argument('-d', '--dhatu', dest="inputs", action=CustomAction)
    parser.add_argument('-t', '--pratipadika', dest="inputs", action=CustomAction)
    parser.add_argument('-m', '--samasta-pratipadika', nargs="+", dest="inputs", action=CustomActionSamasa)
    parser.add_argument('-u', '--purva-pada', nargs="+", dest="inputs", action=CustomActionPurvaPada)
    parser.add_argument('-D', '--dvigu', nargs="+", dest="inputs", action=CustomActionDvigu,
                        help="Mark uttara-pada(s) as in_compound(...) + ?dvigu (samāsa added automatically)")
    parser.add_argument('-B', '--bahuvrihi', nargs="+", dest="inputs", action=CustomActionBahuvrihi,
                        help="Mark uttara-pada(s) as in_compound(...) + ?bahuvrIhi (samāsa added automatically)")
    parser.add_argument('-s', '--string', nargs="+", dest="inputs", encoding=sanscript.SLP1, action=CustomActionString)
    parser.add_argument('-k', '--karaka', nargs="+", dest="karaka_words", action=CustomActionKaraka,
                        help="Kāraka participant noun: <stem> [vacana] [vN vigraha-vibhakti] "
                             "[semantic_primitive ...] (e.g. -k hari 1 Ipsitatama ; "
                             "-k rAjan 1 v6 --samasa for the ṣaṣṭhī pūrva of राजपुरुषः)")
    parser.add_argument('-w', '--word', nargs="+", dest="karaka_words", action=CustomActionWord,
                        help="Predefined object (verb pada, particle) by name for a kāraka sentence, "
                             "with optional semantic sense tag(s) and a governance-direction token "
                             "(pUrva|para, default pUrva) for a karmapravacanīya particle "
                             "(e.g. -w Bajati ; -w anu_kp lakzaRa ; -w anu_kp hIna para)")
    parser.add_argument("--sandhi", action="store_true",
                        help="Kāraka sentence: apply inter-word sandhi (connected sentence) "
                             "instead of the default avasāna-separated per-word forms")
    parser.add_argument("--samasa", action="store_true",
                        help="Compose the -k/-w members as a samāsa: marks each member "
                             "?samAsa_vivakza, drops karmapravacanīya tags, and runs them "
                             "adjacent (implies --sandhi) so the samāsa pre-pass forms the compound. "
                             "Avyayībhāva: -w upa_avyaya samIpa -k kfzRa 1 --samasa → उपकृष्णम्. "
                             "Tatpuruṣa (pūrva carries a vigraha vibhakti vN): "
                             "-k rAjan 1 v6 -k puruza 1 --samasa → राजपुरुषः (declines normally)")
    parser.add_argument("--referent-linga", dest="referent_linga",
                        choices=["pum", "strI", "napum"], default=None,
                        help="Compose the --samasa members as a BAHUVRĪHI: the exocentric "
                             "compound declines in this EXTERNAL referent's liṅga (anyapadārtha, "
                             "SK830/2.2.24), not the uttara's. Marks members ?bahuvrIhi_vivakza, "
                             "sets the referent liṅga on the uttara (strI appends ṭāp via strI_abs). "
                             "e.g. -k pIta 1 -k ambara 1 --samasa --referent-linga pum → पीताम्बरः; "
                             "--referent-linga strI → पीताम्बरा; napum → पीताम्बरम्.")
    parser.add_argument("--dvandva", action="store_true",
                        help="Compose the --samasa members as a DVANDVA (चार्थे द्वन्द्वः, "
                             "SK901/2.2.29): the itaretara vacana is DERIVED from the member "
                             "count. e.g. -k Dava 1 -k Kadira 1 --samasa --dvandva → धवखदिरौ; "
                             "a third member → धवखदिरपलाशाः (plural).")
    parser.add_argument("--samahara", action="store_true",
                        help="With --dvandva: form a समाहार (aggregate) dvandva — napuṁsaka "
                             "ekavacana (2.4.17 स नपुंसकम्). e.g. -k pARi 1 -k pAda 1 --samasa "
                             "--dvandva --samahara → पाणिपादम्.")
    parser.add_argument("--ekasesa", action="store_true",
                        help="Compose the --samasa members as an EKAŚEṢA (सरूपाणामेकशेष, "
                             "SK188/1.2.64): several same-form padas collapse to one, in the "
                             "summed vacana. e.g. -k rAma 1 -k rAma 1 --samasa --ekasesa → रामौ.")
    parser.add_argument("--compound", nargs="?", dest="karaka_words", action=CustomActionCompound,
                        const="tatpurusha", choices=COMPOUND_TYPES,
                        help="Start a compound inside a sentence; the -k/-w words up to "
                             "--end-compound are its members. The type defaults to tatpurusha, "
                             "which also covers avyayībhāva. Repeatable, with or without --sandhi; "
                             "not with --samasa. e.g. --compound dvandva -k hara 1 -k hari 1 "
                             "sADakatama --end-compound -w Bajati → हरिहराभ्याम् भजति.")
    parser.add_argument("--end-compound", nargs=0, dest="karaka_words",
                        action=CustomActionCompound, help="End the compound begun by --compound")
    parser.add_argument('-o', nargs="?", dest="inputs", action=CustomAction, help="Open bracket")  # Open Brace
    parser.add_argument('-c', nargs="?", dest="inputs", action=CustomAction, help="Close bracket")
    parser.add_argument('-a', nargs="?", dest="inputs", action=CustomAction, help="Avasana")
    parser.add_argument("--vibhakti", action="store_true", help="generate all vibhaktis")
    parser.add_argument("--gen-test", action="store_true", help="generate vibhakti test")
    parser.add_argument("--prakriya", default="AntarangaPrakriya", help="Prakriya type")
    parser.add_argument("--sutra-file", default="sutras_antaranga.yaml", help="Sutra File Name")
    parser.add_argument("--verbose", action="store_true", help="verbose")
    parser.add_argument("--tag-display", action="store_true", help="display tags and its on objects (requires --verbose)")

    args = parser.parse_args(argv)
    if getattr(args, "open_compound", None):
        parser.error("--compound without --end-compound")
    if getattr(args, "compounds", 0) and (args.samasa or args.referent_linga or args.dvandva
                                          or args.samahara or args.ekasesa):
        parser.error("--compound takes the compound's type itself; it cannot be used with "
                     "--samasa, --referent-linga, --dvandva, --samahara or --ekasesa")
    return args


def cmd_line():
    # Windows doesn't work correctly without this
    sys.stdout = codecs.getwriter("utf-8")(sys.stdout.detach())
    # Logging
    enable_console_logger()
    args = get_args()
    sutra_list = SutraFactory(args.sutra_file)
    if args.debug:
        enable_file_logger(level=logging.DEBUG)
    # Kāraka sentence path (-k / -w): assemble a tagged sentence and run it
    # through the engine, which does the kāraka pre-pass + sup insertion.
    if getattr(args, "karaka_words", None):
        sandhi = args.sandhi
        if getattr(args, "samasa", False):
            # Samāsa (avyayībhāva or tatpuruṣa): mark each member ?samAsa_vivakza
            # (the intent tag the samāsa pre-pass scans for) and run the members
            # adjacent so the samāsa pre-pass + main scan form one compound. For a
            # tatpuruṣa the pūrva already carries its vigraha viBakti_N (via -k … vN),
            # so the pre-pass matches the relevant vibhakti-tatpuruṣa rule. A kp direction
            # (kp_pUrva/kp_para) the user set on a kp-sense avyaya is KEPT — the
            # pañcamī-governing avyayībhāvas (2.1.12/2.1.13: apa/pari + varjana,
            # āṅ + maryAdā) need it so the kāraka layer assigns the noun pañcamī
            # (1.4.88/89 → 2.3.10 → viBakti_5). A bare kp_* with no kp sense is
            # inert, so keeping it is harmless for the nitya samīpa-type cases.
            for w in args.karaka_words:
                w.setTag("samAsa_vivakza")
            sandhi = True
            if getattr(args, "referent_linga", None):
                args.karaka_words = prepare_bahuvrihi(args.karaka_words,
                                                      args.referent_linga)
            elif getattr(args, "dvandva", False):
                args.karaka_words = prepare_dvandva(
                    args.karaka_words, getattr(args, "samahara", False))
            elif getattr(args, "ekasesa", False):
                args.karaka_words = prepare_ekasesa(args.karaka_words)
        run_karaka(args.karaka_words, args.prakriya, sutra_list,
                   sandhi=sandhi, verbose=args.verbose,
                   tag_display=args.tag_display)
        return
    logger.info(f"Inputs {args.inputs}")
    for i in args.inputs:
        def _i(x):
            if isinstance(x, list):
                for _x in x:
                    _i(_x)
            else:
                logger.info(f"{x} {x.tags}")
        _i(i)
    logger.info("End Inputs")
    if args.vibhakti:
        if args.prakriya=="AntarangaPrakriya":    # We can handle multiple inputs
            pp = args.inputs
        elif ((len(args.inputs) != 1) or (not isinstance(args.inputs[0], Pratipadika))):  # noqa: F405
            logger.info(f"Need a single pratipadika for vibhaktis, got {len(args.inputs)} inputs, first one of type {type(args.inputs[0])}")
            logger.info("Simplifying")
            r = run_pp(args.inputs, args.prakriya, sutra_list, args.verbose, tag_display=args.tag_display)
            logger.debug(f"Output: {[''.join([str(x) for x in y]) for y in r]}")
            assert len(r) == 1, "Got multiple outputs"
            pp = PaninianObject.join_objects(r)
            logger.info(f"Output {pp} {pp.tags}")
        else:
            pp = args.inputs[0]
        r = generate_vibhakti(pp,  args.prakriya, sutra_list, args.verbose, tag_display=args.tag_display)
        print("Output")
        if args.gen_test:
            rr = [[[y[0].transcoded(sanscript.DEVANAGARI).strip('।') for y in va] if len(va) > 1
                   else va[0][0].transcoded(sanscript.DEVANAGARI).strip('।') for va in vi] for vi in r]
            print(f"prAtipadika[\"{str(pp)}\"] = {str(pp)}")
            print(f"viBakti[\"{str(pp)}\"] = [")
            for vi in rr:
                print(f"{vi},")
            print("]")
        else:
            for ix, vi in enumerate(r):
                print(f"{', '.join(['/'.join([''.join([x.transcoded(sanscript.DEVANAGARI) for x in y]).strip('।') for y in va]) for va in vi])}")
    else:
        r = run_pp(args.inputs, args.prakriya, sutra_list, args.verbose, tag_display=args.tag_display)
        print(f"Output: {[''.join([str(x) for x in y]) for y in r]}")
