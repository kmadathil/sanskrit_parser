from indic_transliteration import sanscript
from sanskrit_parser.base.sanskrit_base import SanskritImmutableString
from .operations import adesha
from .maheshvara import ms, isInPratyahara, isSavarna
from sanskrit_parser.generator.pratipadika import *  # noqa: F403


def dirgha(s: str):
    return adesha(s, "aAiIuUfFxX", "AAIIUUFFXX")


def hrasva(s: str):
    return adesha(s, "aAiIuUfFxXeEoO", "aaiiuuffxxiiuu")


def guna(s: str):
    if s in "fF":
        # Uran raparaH
        r = "ar"
    elif s in "xX":
        r = "al"
    else:
        r = adesha(s, "iIuU", "eeoo")
    return r


def vriddhi(s: str):
    if s in "fF":
        # Uran raparaH
        r = "Ar"
    elif s in "xX":
        r = "Al"
    else:
        r = adesha(guna(s), "aeo", "AEO")
    return r


def ikoyan(s: str):
    return adesha(s.lower(),
                  ms.getPratyahara(SanskritImmutableString("ik", sanscript.SLP1)),
                  ms.getPratyahara(SanskritImmutableString("yaR", sanscript.SLP1),
                                   remove_a=True)
                  )


def samprasaranam(s: str):
    return adesha(s,
                  ms.getPratyahara(SanskritImmutableString("yaR", sanscript.SLP1),
                                   remove_a=True),
                  ms.getPratyahara(SanskritImmutableString("ik", sanscript.SLP1))
                  )


def samprasArana_van(lc: str):
    """samprasāraṇa for -v-a-n stems (Svan, yuvan, maGavan) in bha position (SK362 / 6.4.133).
    lc ends in -v-a (the 'n' is held in l by the YAML rule).
    Converts v→u (samprasāraṇa via samprasaranam), then merges with the preceding character:
      - consonant + u  →  consonant + u        (Sva  → Su)
      - u + u          →  ū  (savarna dīrgha)  (yuva → yU)
      - a + u          →  o  (guṇa sandhi)      (maGava → maGo)
    """
    s = samprasaranam(lc[-2])    # v → u
    pred = lc[-3]                # character just before the v
    if isInPratyahara("ac", pred):
        if isSavarna("u", pred):         # u + u → ū  (yuvan)
            return lc[:-3] + dirgha(s)
        else:                            # a + u → o  (maGavan)
            return lc[:-3] + guna(s)
    else:                                # consonant + u  (śvan: S + u)
        return lc[:-2] + s


def ayavayav(s: str):
    if s == "e":
        return "ay"
    elif s == "o":
        return "av"
    elif s == "E":
        return "Ay"
    elif s == "O":
        return "Av"
    else:
        return s


def shcutva(s: str):
    return adesha(s, "stTdDn", "ScCjJY")


def zwutva(s: str):
    return adesha(s, "stTdDn", "zwWqQR")


def jashtva(s: str):
    return adesha(s, "JBGQDjbgqdKPCWTcwtkpSzsh", "jbgqdjbgqdgbjqdjqdgbjqdg")


def chartva(s: str):
    return adesha(s, "kKgGcCjJwWqQtTdDpPbB", "kkkkccccwwwwttttpppp")


def kutva(s: str):
    return adesha(s, "cCjJYh", "kKgGNG")


def kvinKutva(s: str):
    """ku-substitution for kvin-derived stems (8.2.62): kutva extended with:
    - S (ś) → k, q (ḍ) → g: ś-final path (8.2.36 S→ṣ + 8.2.39 ṣ→ḍ, then ḍ→g here)
    - n (dental) → N (velar ṅ): dental n left at pada-end after 8.2.23 deletes c from añc-stems
      (numAgama inserts n; 8.2.23 fires before 8.3.24+8.4.58 can convert n→M→Y)"""
    return adesha(s, "cCjJYhSqn", "kKgGNGkgN")


def vargatritiya(s: str):
    return adesha(s, "kKgGcCjJwWqQtTdDpPbB", "GGGGJJJJQQQQDDDDBBBB")


def hal_taddhita_ya_upaDa(lp):
    """True if lp ends in (hal + 'y' + 'a') — the taddhita 'y' sits in upadhā
    position preceded by a consonant. Used by SK472 (6.4.150 हलस्तद्धितस्य) to
    detect the elision context directly on the original stem (e.g. गार्ग्य), so
    6.4.150 does NOT depend on 6.4.148 having already dropped the final 'a'.
    Combined with the engine's 6.4.22 ābhīya asiddhavat, this lets 6.4.148 and
    6.4.150 both fire on the same gārgya snapshot and compose: 148 drops the
    final 'a', 150 drops the upadhā 'y' → gārg, then merge with ī → गार्गी."""
    if len(lp) < 3:
        return False
    return (lp[-1] == 'a' and lp[-2] == 'y' and
            lp[-3] not in 'aAiIuUfFxXeEoO')


def phaDhakhachagha_adesha(r: str):
    """SK475 (7.1.2 आयनेयीनीयियः फढखछघां प्रत्ययादीनाम्): map affix-initial
    फ/ढ/ख/छ/घ → आयन्/एय्/ईन्/ईय्/इय्. ḍh's "eya" carries its own 'a' (Qhak content
    is just "Q"); the other substitutes are consonant-final and the affix's
    inherent 'a' is supplied from rc (e.g. sPa = "Pa")."""
    return {"P": "Ayan", "Q": "eya", "K": "In", "C": "Iy", "G": "iy"}.get(r, r)


def adivriddhi(s: str):
    r = ""
    av = False
    for _s in s:
        if (not av) and isInPratyahara("ac", SanskritImmutableString(_s, encoding=sanscript.SLP1)):
            r = r + vriddhi(_s)
            av = True
        else:
            r = r + _s
    return r


def pAdAdi_AdeSa(s: str):
    d = {
        "pAda": "pad",
        "danta": "dat",
        "nAsikA": "nas",
        "mAsa": "mAs",
        "hfdaya": "hfd",
        "niSA": "niS",
        "asfj": "asan",
        "yUza": "yUzan",
        "doza": "dozan",
        "yakft": "yakan",
        "Sakft": "Sakan",
        "udaka": "udan",
        "Asya": "Asan",
        }
    if s in d:
        return d[s]
    else:
        return s


# FIXME - this is better. debug in SK228
def pAdAdi_AdeSa_r(s):
    d = {
        "pAda": pad,    # noqa: F405
        "danta": dat,    # noqa: F405
        "nAsikA": nas,    # noqa: F405
        "mAsa": mAs,    # noqa: F405
        "hfdaya": hfd,    # noqa: F405
        "niSA": niS,    # noqa: F405
        "asfj": asan,    # noqa: F405
        "yUza": yUzan,    # noqa: F405
        "doza": dozan,    # noqa: F405
        "yakft": yakan,    # noqa: F405
        "Sakft": Sakan,    # noqa: F405
        "udaka": udan,    # noqa: F405
        "Asya": Asan,    # noqa: F405
        }
    if str(s) in d:
        return d[s]
    else:
        return s


# Fixme - anunasika ZSs yrl
def anunasika(s: str):
    if s in "yrlvSZs":
        return s+"~"
    else:
        return adesha(s, "kKgGcCjJwWqQtTdDpPbB", "NNNNYYYYRRRRnnnnmmmm")

def kuk_Tuk(s: str):
    """8.3.28: kuk augment for ṅ (N→k), ṭuk augment for ṇ (R→w/ṭ) before śar."""
    return adesha(s, "NR", "kw")


#kutva for h in han
def han_kutva(lc: str):
    return lc.replace("h","G")

# for Ratva override in han
def anat(s):
    return s != "a"
    
# vyavAya check for razAByAM noRaH samAnapade
def rz_vyavaya_l(s: str):
    i = len(s)-1
    while(i >= 0):
        # ऋवर्णात् नस्य णत्वं वाच्यम्
        if ((s[i] == "r") or (s[i] == "z") or (s[i] == "f")):
            return True
        elif awkupvaNnum(s[i]):
            i = i-1
        else:
            return False
    return False


def rz_vyavaya_r(s: str):
    i = 0
    while(i < len(s)):
        if (s[i] == "n"):
            # Na padAntasya
            if s.hasTag("svAdi"):
                return (i != (len(s) - 1))
            else:
                return True
        elif awkupvaNnum(s[i]):
            i = i+1
        else:
            return False
    return False


# For situations like yUzan + i yUzaRi
def rz_vyavaya_n(s: str):
    if len(s) == 0:
        return False
    if (s[-1] != "n"):
        return False
    i = len(s)-2
    while(i >= 0):
        # ऋवर्णात् नस्य णत्वं वाच्यम्
        if ((s[i] == "r") or (s[i] == "z") or (s[i] == "f")):
            return True
        elif awkupvaNnum(s[i]):
            i = i-1
        else:
            return False
    return False


def awkupvaNnum(s):
    # FIXME handle AN
    return isInPratyahara("aw", s) or isSavarna("ku", s) or isSavarna("pu", s) \
        or (s == "M")


def ratva_string(s, awkupnumvyavaya=False, apply=True):
    """Unified ṇatva helper for both condition check and xform.

    Scans s for every 'n' at position i. A 'n' qualifies if scanning backward
    from i-1 through permissible vyavāya characters we find ṛ/ṣ/r (r, z, f).

    awkupnumvyavaya=False (8.4.1): no intervening characters allowed
    awkupnumvyavaya=True  (8.4.2): aṭkupvāṅnum chars (vowels, ku/pu-class,
                                    anusvara) may intervene

    apply=True  (xform use):       return modified string (n→R where qualifying)
    apply=False (condition check): return bool — True if any 'n' would be changed
    """
    result = list(s)
    changed = False
    for i in range(len(s)):
        if s[i] == 'n':
            # 8.3.24 (naścāpadāntasya jali): n before Jal becomes anusvāra M.
            # That rule has priority; ṇatva must not target such n.
            if i + 1 < len(s) and isInPratyahara('Jal', s[i + 1]):
                continue
            j = i - 1
            while j >= 0:
                if s[j] in ('r', 'z', 'f', 'F'):
                    result[i] = 'R'
                    changed = True
                    break
                elif awkupnumvyavaya and awkupvaNnum(s[j]):
                    j -= 1
                else:
                    break
    if apply:
        return "".join(result)
    else:
        return changed

def has_n_final(s):
    """ Return true if final char is n - to suppress Ratva"""
    return (s[-1]=='n')

def has_ratva_simple(s):
    """Return True if s has ṛ/ṣ/r directly before 'n' (8.4.1, no vyavāya)."""
    return ratva_string(s, awkupnumvyavaya=False, apply=False)


def has_ratva_vyavaya(s):
    """Return True if s has ṛ/ṣ/r before 'n' with aṭkupvāṅnum vyavāya (8.4.2)."""
    return ratva_string(s, awkupnumvyavaya=True, apply=False)


def has_satva_vyavaya(s):
    """Return True if s ends in iṇ/ku with intervening num(M/n)/visarga(H)/śar(S/z/s) (8.3.58)."""
    if not s:
        return False
    i = len(s) - 1
    # Must have at least one vyavāya char (num=M/n, visarga=H, or śar sibilant=S/z/s)
    if s[i] not in ('n', 'H', 'S', 'z', 's'):
        return False
    # Skip all vyavāya chars backward
    while i >= 0 and s[i] in ('n', 'H', 'S', 'z', 's'):
        i -= 1
    # Preceding char must be iṇ or ku-class
    if i >= 0 and (isInPratyahara('iR', s[i]) or isSavarna('ku', s[i])):
        return True
    return False


def anusvara_jhal_string(s, apply=True):
    """8.3.24 naścāpadāntasya jhali: m or n (not at string-final position) → M before Jal.

    Scans s for every m or n at position i (i < len(s)-1). Qualifies when s[i+1] is in
    the Jal pratyahara. Replaces qualifying m/n with M (anusvāra), and splits the string
    after the LAST one, which is the only one 8.4.58 then sees. So an earlier m/n that is
    already the nasal of the stop after it (mb, nD) is left alone: 8.3.24 + 8.4.58 would
    only change it and change it back (कारीषगन्ध्या + बन्धु → कारीषगन्ध्याबन्धुः).

    apply=True  (xform use):       return (string up to the last M, the rest)
    apply=False (condition check): return True if any m/n would be changed
    """
    sites = [i for i in range(len(s) - 1)    # āpadāntasya: exclude final position
             if s[i] in ('m', 'n') and isInPratyahara('Jal', s[i + 1])]
    if not apply:
        return bool(sites)
    result = list(s)
    k = sites[-1] if sites else 0
    for i in sites:
        if i == k or s[i + 1] not in {'m': 'pPbB', 'n': 'tTdD'}[s[i]]:
            result[i] = 'M'
    return "".join(result[0:k+1]), "".join(result[k+1:])


def has_anusvara_jhal(s):
    """Condition check: True if s contains m or n (non-final) before Jal (8.3.24)."""
    return anusvara_jhal_string(s, apply=False)


def has_ratva_non_at(s):
    """For han-stems (8.4.22): True if s has ṛ/ṣ/r→(aṭkup vyavāya)→n where 'a' does NOT
    directly precede 'n'. Returns True to block ṇatva (non-at-pūrva case);
    returns False when 'a' immediately precedes 'n' (allowing ṇatva in that case)."""
    for i in range(1, len(s)):
        if s[i] == 'n' and s[i-1] != 'a':
            if i + 1 < len(s) and isInPratyahara('Jal', s[i + 1]):
                continue
            j = i - 1
            while j >= 0:
                if s[j] in ('r', 'z', 'f', 'F'):
                    return True
                elif awkupvaNnum(s[j]):
                    j -= 1
                else:
                    break
    return False


def has_kuvarga(s):
    """SK1056/8.4.13 कुमति च — the uttarapada contains a KU-VARGA consonant (क् ख् ग् घ् ङ्).
    कु is the first varga; `kutva`'s own target set is the canonical listing."""
    return any(c in "kKgGN" for c in s)


def dvyac_tryac(s):
    """The द्व्यच्त्र्यज्भ्यामेव vārtika on SK1051/8.4.6 विभाषौषधिवनस्पतिभ्यः — the ओषधि/वनस्पति
    pūrva must have exactly TWO or THREE vowels. दूर्वा (2) and शिरीष (3) qualify; देवदारु (4)
    does not, which is the vārtika's own counter-example नेह देवदारुवनम्.

    Written as a positive helper because the condition grammar has no `$$!` negation."""
    return 2 <= sum(1 for c in s if isInPratyahara("ac", c)) <= 3


def ik_dIrGa_anekAc(s):
    """SK999/6.3.61 इको ह्रस्वोऽङ्यो गालवस्य — the pūrva ends in a LONG इक् (ī / ū / ṝ / ḹ) and
    is ANEKĀC (more than one vowel).

    LONG, because hrasva of an already-short vowel is a no-op — gating on the bare इक्
    pratyāhāra would make the rule fire, and (being a vibhāṣā) FORK the derivation, on every
    i/u-final pūrva in the language (हरि, गिरि, अङ्गुलि …) for no change in surface.

    ANEKĀC, because the sūtra's own vārtika इयङुवङ्भाविनामव्ययानां च न exempts the monosyllabic
    iyaṅ/uvaṅ stems: श्री → श्रीमदः, भ्रू → भ्रूभङ्गः keep their long vowel."""
    if not s or s[-1] not in "IUFX":
        return False
    return sum(1 for c in s if isInPratyahara("ac", c)) > 1


def is_ekac(s):
    """Return True if s contains exactly one vowel (ekāc = monosyllabic stem)."""
    if not s:
        return False
    vowel_count = 0
    vowels = set("aAiIuUfFxXeEoO")
    for ch in s:
        if ch in vowels:
            vowel_count += 1
            if vowel_count > 1:
                return False
    return vowel_count == 1


def is_ftanta(x):
    """True if the element ends in ऋ (SLP1 'f') — the ऋतः arm of SK833/5.4.153 नद्यृतश्च.

    A tag-based test is not enough here: the generator's ?svasrAdi is the FEMININE
    स्वस्रादि gaṇa (मातृ/स्वसृ/दुहितृ/ननान्दृ/यातृ/तिस्/चतस्), so masculine ṛ-stems such as
    पितृ and भ्रातृ were silently excluded even though ऋतः in the sūtra is unrestricted.
    SK895/5.4.157 वन्दिते भ्रातुः presupposes भ्रातृ being in कप्'s scope (its counterexample
    मूर्खभ्रातृकः IS a कप् form), so this predicate is what makes that prohibition meaningful.

    NOTE the window convention: in a (lp|rp) member window `r:` matches the FIRST char of
    the uttara (cf. 6.3.73's `r: _hal`), so there is no condition key for "right element is
    ṛ-FINAL" — hence this helper.
    """
    s = x.canonical() if hasattr(x, "canonical") else str(x)
    return bool(s) and s[-1] == "f"


# ── Pūrva-nipāta (2.2.30–37) member-ordering predicates (samasa_completion_plan.md D2) ──
# env-aware ($$fn(k, env)) helpers for the ?purvanipata sweep: k is the uttara (rp), and
# env['lp'] the pūrva. Each returns True when the uttara should come FIRST (so the sweep
# tags it ?pUrvanipAta and swaps the members). They compare the two window members, so
# they cannot be a plain tag test.
_SLP1_AC = set("aAiIuUfFxXeEoO")   # the ac (vowels)


def _canon(o):
    return o.canonical() if hasattr(o, "canonical") else str(o)


def _is_ghi_stem(o):
    """Re-derive the घि saṁjñā (1.4.7 शेषो घ्यसखि) IN THE PRE-PASS. ?Gi is unreadable here:
    1.4.7 is a bahiranga:0 main-scan rule firing at the (stem | sup) window, so no member
    carries ?Gi during the samāsa pre-pass. A ghi stem is short-i/u-final, not sakhi, not
    a strī/nadī. SK903/2.2.32 द्वन्द्वे घि needs this."""
    s = _canon(o)
    if not s or s[-1] not in ("i", "u"):
        return False
    if hasattr(o, "hasTag") and (o.hasTag("saKi") or o.hasTag("strI")):
        return False
    return True


def _is_ajady_adanta(o):
    """अजाद्यदन्त (SK904/2.2.33): vowel-initial (अच्-आदि) AND a-final (अत्-अन्त)."""
    s = _canon(o)
    return bool(s) and s[0] in _SLP1_AC and s[-1] == "a"


def _count_ac(o):
    return sum(1 for ch in _canon(o) if ch in _SLP1_AC)


def rp_is_purva_ghi(k, env):
    """SK903/2.2.32 द्वन्द्वे घि — the ghi member goes first. True when the uttara (rp) is
    ghi and the pūrva (lp) is not, so rp must move to the front (हरिहरौ from हर+हरि)."""
    return _is_ghi_stem(k) and not _is_ghi_stem(env["lp"])


def rp_is_purva_ajady(k, env):
    """SK904/2.2.33 अजाद्यदन्तम् — the vowel-initial a-final member goes first. True when
    the uttara qualifies and the pūrva does not (ईशकृष्णौ from कृष्ण+ईश)."""
    return _is_ajady_adanta(k) and not _is_ajady_adanta(env["lp"])


def rp_is_purva_alpac(k, env):
    """SK905/2.2.34 अल्पाच्तरम् — the member with FEWER vowels (अच्) goes first. True when
    the uttara has strictly fewer vowels than the pūrva (शिवकेशवौ from केशव+शिव)."""
    return _count_ac(k) < _count_ac(env["lp"])


def sarUpa(k, env):
    """सरूप — the two window members have the SAME form (same stem string): राम + राम.
    SK188/1.2.64 सरूपाणामेकशेष (ekaśeṣa) and the bahuvrīhi SK846/2.2.27 सरूपे both need it.
    k is the uttara (rp), env['lp'] the pūrva; a content check no tag can express."""
    return _canon(k) != "" and _canon(k) == _canon(env["lp"])


def lp_has_ratva_cause(lp):
    """Return True if lp contains a ratva cause (r, ṛ=f, ṣ=z) with ONLY vyavāya
    characters (aṭkupvāṅnum) to its right.
    
    Scans left-to-right for r/z/f/F. If found, checks that all characters to its
    right are vyavāya (vowels, ku/pu-class, anusvara). Returns False if any
    non-vyavāya character appears after the ratva cause."""
    if not lp:
        return False
    # Scan right-to-left: find the rightmost ratva cause first.
    # If it fails the vyavāya check, no cause further left can succeed either
    # (the same blocking char would be in its right-hand range too).
    for i in range(len(lp) - 1, -1, -1):
        if lp[i] in ('r', 'f', 'F', 'z'):
            return all(awkupvaNnum(lp[j]) for j in range(i + 1, len(lp)))
    return False


def rp_has_ratva_effect(rp):
    """Return True if rp contains 'n' with ONLY vyavāya characters to its left.
    
    Scans left-to-right for n. If found, checks that all characters to its left
    are vyavāya (vowels, ku/pu-class, anusvara). Returns False if any
    non-vyavāya character appears before the n."""
    if not rp:
        return False
    # Scan left-to-right for n
    for i, ch in enumerate(rp):
        if ch == 'n':
            # Found n at position i
            # Check that all characters to the left are vyavāya
            for j in range(0, i):
                if not awkupvaNnum(rp[j]):
                    return False
            return True
    return False


def Ratva(s):
    return s.replace("n", "R", 1)


def iyuvaN(s):
    if isSavarna("i", s):
        return "iy"
    elif isSavarna("u", s):
        return ("uv")
    else:
        return s


def anekAc_asaMyogapUrva(s):
    if ((len(s) > 2) and (isInPratyahara("hal", s[-2]) and isInPratyahara("hal", s[-3]))):
        return False
    ac = 0
    for sc in s:
        if isInPratyahara("ac", sc):
            ac = ac+1
        if ac > 1:
            return True
    return False


def saMyogapUrvaVamanta(lp):
    """True if lp ends in hal+[v,m]+a+n — saMyoga ending in v or m immediately precedes 'an'."""
    if len(lp) < 4:
        return False
    return (lp[-1] == 'n' and lp[-2] == 'a' and
            lp[-3] in ['v', 'm'] and isInPratyahara('hal', lp[-4]))


def asaMyogopaDa(s):
    """SK510 (4.1.54 असंयोगोपधात्): True iff the upadhā (the consonant before the
    final vowel) is NOT itself preceded by another consonant — i.e. the upadhā is a
    single consonant, not a saṃyoga (conjunct). केश (...ś+a) → True; गुल्फ (...l+ph+a,
    a conjunct lph before 'a') → False; चन्द्रमुख (...kh+a) → True."""
    if len(s) < 2:
        return False
    if not isInPratyahara('hal', s[-2]):   # upadhā must be a consonant
        return False
    if len(s) < 3:
        return True                        # single consonant + final vowel
    return not isInPratyahara('hal', s[-3])  # conjunct (hal before the upadhā) → saṃyoga


def bahvac(s):
    """SK512 (4.1.56 बह्वचः): True iff the word has THREE or more vowels (बहु-अच्).
    जघन (j-a-gh-a-n-a, 3 vowels) → True; केश (k-e-ś-a, 2 vowels = dvyac) → False —
    so SK512 blocks जघन but not केश (which keeps its SK510 ṅīṣ → अतिकेशी)."""
    return sum(1 for ch in s if isInPratyahara('ac', ch)) >= 3


def ticAdesha_adri(s):
    """SK418: replace ṭi (final portion from last vowel onwards) of s with 'adri'."""
    for i in range(len(s)-1, -1, -1):
        if isInPratyahara('ac', SanskritImmutableString(s[i], encoding=sanscript.SLP1)):
            return s[:i] + "adri"
    return s  # fallback: no vowel found


def endsWith_pAd(lp):
    """True if lp ends in the compound-form of pāda (pAd = pād without terminal a).
    Used in SK414 (6.4.130): pāda → pad when anga is bha."""
    return len(lp) >= 3 and lp[-3:] == "pAd"


def manAnta(s):
    """True if s ends in the literal sequence 'man' (the man-affix: sīman, dāman, …).
    Used in SK459 (4.1.11 मनः) / SK461 to act on man-final stems."""
    return len(s) >= 3 and s[-3:] == "man"


def aka_anta(s):
    """SK463 (7.3.44): True if s ends in 'aka' (literal). Used together with
    ?ka_pratyaya to confirm the 'a' before pratyaya-k exists so the idādeśa
    a→i can fire (sarva+kan → sarvaka → sarvika)."""
    return len(s) >= 3 and s[-3:] == "aka"


def yas_ka_anta(s):
    """SK464 (7.3.45 न यासयोः): True if s ends in a yad-/tad-class ka-stem.
    Pāṇini's "yas" = ya (from yad) + sa (from tad via t→s). In the engine
    pipeline, 7.2.106 (तदोः सः सावनन्त्ययोः) fires only before सु, so at the
    SK463 (7.3.44) firing window the tad-stem is still 'ta' — not 'sa'.
    We therefore match yaka, taka, AND saka (the latter for safety in case
    t→s ever fires earlier in a future refactor)."""
    return len(s) >= 4 and s[-4:] in ("yaka", "taka", "saka")


def upaDAlopI(lp):
    """True if lp is an upadhā-lopin an-final stem: ends in 'an' and 6.4.134
    (अल्लोपोऽनः) al-lopa is NOT blocked by 6.4.137 (न संयोगाद्वमन्तात्).
    Encodes 6.4.134's applicability as a precondition for SK462 (4.1.28),
    which gives optional ṅīp only to upadhālopin an-bahuvrīhi
    (बहुराजन्→बहुराज्ञी; excludes बहुयज्वन्, where 6.4.137 blocks al-lopa)."""
    return len(lp) >= 2 and lp[-2:] == "an" and not saMyogapUrvaVamanta(lp)


def ns_upadha_hrasva(lp):
    """True if lp ends in hrasva-vowel + n + s (upadhā is short before -ns cluster).
    Used in SK317 (6.4.10) block 1 to prevent firing when upadhā is already dīrgha
    (e.g. after SK425 has lengthened śreyas → śreyās before nUM → śreyāns)."""
    return (len(lp) >= 3 and lp[-1] == 's' and lp[-2] == 'n' and
            lp[-3] in ['a', 'i', 'u', 'f', 'x'])


def tyadAdiHasTorD(lp):
    """True if lp (tyadAdi after 7.2.102, so ending in 'a') has a t or d in non-final position.
    Used in 7.2.106 condition to confirm a t/d exists for s-substitution."""
    return any(c in ('t', 'd') for c in lp[:-1])


def replaceTorDwithS(lc):
    """Replace the rightmost t or d in lc with s (7.2.106 tadoḥ saḥ sāvanantyyayoḥ).
    Handles all tyadAdi stems after 7.2.102 has applied (final d/s → a).
    When the preceding vowel is in iR (includes e, o, i, u, …), the substitute is z (ṣ)
    per 8.3.59 (ādeśapratyayayoḥ) applied eagerly — the 's' ādeśa is embedded in lp
    content after this xform and cannot be reached by the outer 8.3.59 rule."""
    for i in range(len(lc) - 1, -1, -1):
        if lc[i] in ('t', 'd'):
            sub = 'z' if (i > 0 and isInPratyahara('iR', lc[i - 1])) else 's'
            return lc[:i] + sub + lc[i + 1:]
    return lc


def has_adas_amu(s):
    """SK419 (8.2.80) condition check: True if pada contains 'ad'+vowel.
    Accepts both str and PaninianObject (calls .canonical() if needed).
    'ade' is included; SK438 (8.2.81) overrides 8.2.80 in bahuvacana (producing
    amī instead of amū). Outside bahuvacana — e.g. fem-du adas where 7.1.18 +
    6.1.87 produce 'ade' — 8.2.80 fires and correctly yields amū."""
    if hasattr(s, 'canonical'):
        s = s.canonical()
    long_vowels = set('AIUFXeEoO')
    short_vowels = set('aiufx')
    all_vowels = long_vowels | short_vowels
    for i in range(len(s) - 2):
        if s[i] == 'a' and s[i+1] == 'd' and s[i+2] in all_vowels:
            return True
    return False


def adas_amu_stem(s):
    """SK419 (8.2.80) xform helper: return replacement stem 'amu' (short) or 'amU' (long).
    Finds 'ad'+vowel in s and returns the amu/amU stem only (no suffix).
    'e' is treated as long — for fem-du adas the merged stem 'ade' yields 'amU'."""
    long_vowels = set('AIUFXeEoO')
    short_vowels = set('aiufx')
    all_vowels = long_vowels | short_vowels
    for i in range(len(s) - 2):
        if s[i] == 'a' and s[i+1] == 'd' and s[i+2] in all_vowels:
            return 'amU' if s[i+2] in long_vowels else 'amu'
    return s


def adas_suffix(s):
    """SK419 (8.2.80) insert helper: return the suffix portion after 'ad'+vowel.
    Used with insert: l to re-expose the suffix for downstream sandhi rules.
    When the post-'ad' vowel is 'e' (fem-du path), the suffix consumed itself
    into the vowel via 7.1.18 + 6.1.87, so there is no remaining suffix tail."""
    long_vowels = set('AIUFXeEoO')
    short_vowels = set('aiufx')
    all_vowels = long_vowels | short_vowels
    for i in range(len(s) - 2):
        if s[i] == 'a' and s[i+1] == 'd' and s[i+2] in all_vowels:
            return s[i+3:]
    return ''


def adas_suffix_tagged(s):
    """SK419 (8.2.80) insert helper: return the suffix as a PaninianObject tagged ?pratyaya.
    This allows 8.3.59 (ṣatva: ādeśapratyayayoḥ) to fire at the amu|suffix junction,
    converting s→ṣ in smE/smAt/sya/smin after u."""
    from indic_transliteration import sanscript
    suffix = adas_suffix(s)
    po = PaninianObject(suffix, encoding=sanscript.SLP1)
    po.setTag("pratyaya")
    return po


def has_adas_ami(s):
    """SK438 (8.2.81) condition check: True if pada contains 'ade'.
    Accepts both str and PaninianObject (calls .canonical() if needed)."""
    if hasattr(s, 'canonical'):
        s = s.canonical()
    return 'ade' in s


def adas_ami(s):
    """SK438 (8.2.81) xform: within an adas pada, replace 'ade' → 'amI' (= amī, nom/acc/voc pl)."""
    idx = s.find('ade')
    if idx >= 0:
        return s[:idx] + 'amI' + s[idx+3:]
    return s


def numAgama(s):
    lastac = -1
    lens = len(s)
    for j in range(lens):
        jj = -1*(j+1)
        if isInPratyahara("ac", s[jj]):  # Backwards
            lastac = lens + jj
            break
    if lastac == lens-1:
        r = s + "n"
    elif lastac > -1:
        r = s[:lastac+1] + "n" + s[lastac+1:]
    else:
        r = s
    return r


# aco'ntyAdi wi
def wilopa(s):
    lastac = -1
    lens = len(s)
    for j in range(lens):
        jj = -1*(j+1)
        if isInPratyahara("ac", s[jj]):  # Backwards
            lastac = lens + jj
            break
    if lastac > -1:
        r = s[:lastac]
    else:
        r = s
    return r


def adi(s, x):
    return s[0] == x


def dAdi(s):
    return adi(s, "d")


def ekAcDAtu(s):
    ac_count = len([x for x in s if isInPratyahara("ac", x)])
    return ac_count == 1


def baSoBaz(s):
    for j in range(len(s)):
        if isInPratyahara("baS", s[j]):  # Backwards
            break
    return s[0:j]+adesha(s[j], "bgwd", "BGWD")+s[j+1:]


def druhAdi(ss):
    s = str(ss)
    return ((s == "druh") or (s == "muh") or (s == "snih") or (s == "snuh"))


def notnull(s):
    if hasattr(s, 'canonical'):      # Suggested by Claude Code
        return s.canonical() != ""
    return ((s is not None) and (s != ""))


def null(s):
    if hasattr(s, 'canonical'):
        return s.canonical() == ""
    return (s is None) or (s == "")


# sUtra: adeN guRaH
def is_guna(s: str):
    so = SanskritImmutableString(s, encoding=sanscript.SLP1)
    at = "a"
    eng = SanskritImmutableString("eN", encoding=sanscript.SLP1)
    return (s == at) or ms.isInPratyahara(eng, so)


# sUtra: vRdDirAdEc
def is_vriddhi(s: str):
    so = SanskritImmutableString(s, encoding=sanscript.SLP1)
    aat = "A"
    aich = SanskritImmutableString("Ec", encoding=sanscript.SLP1)
    return (s == aat) or ms.isInPratyahara(aich, so)

# daSca d check
def idam_d_p(s):
    return ("d" in s)


# ── samāsa-ajādi detection (env-aware: read the pūrva-pada at env["llp"]) ──────
# The ajādi gaṇa's *compound* members are detected structurally by the (pūrva,
# uttara) canonical pair, rather than baking ?ajAdi onto the uttara word (which
# would wrongly make every phala/puṣpa compound ajādi — e.g. the jāti dāsīphalī).
# Plain canonical strings, not objects.
_AJADI_SAMASTA = {
    # phala-ending (gaṇa items 15–20)
    ("sam", "Pala"), ("Bastra", "Pala"), ("ajina", "Pala"),
    ("SaRa", "Pala"), ("piRqa", "Pala"), ("tri", "Pala"),
    # puṣpa-ending (gaṇa items 21–26)
    ("sat", "puzpa"), ("prAk", "puzpa"), ("kARqa", "puzpa"),
    ("prAnta", "puzpa"), ("Sata", "puzpa"), ("eka", "puzpa"),
    # lyuṬ (items 13–14) — no derivation needed, just the pair
    ("pUrva", "apaharaRa"), ("apara", "apaharaRa"),
    # nañ (item 34) and deva-viś (item 30)
    ("a", "mUla"), ("deva", "viS"),
}


def ajAdi_samasta(lp, env):
    """True if the compound (pūrva = env['llp'], uttara = lp) is a samāsa-ajādi.

    Env-aware helper: process_yaml passes (lp, env) to 2-arg `$$` helpers. With
    luk_sup between the padas, the pūrva-pada is visible as-is at env['llp'].
    """
    return (env["llp"].canonical(), lp.canonical()) in _AJADI_SAMASTA


def ajAdi_in_Dvigu(lp, env):
    """True for a Dvigu compound whose (pūrva, uttara) is a phala/puṣpa samāsa-ajādi.

    Vasu restricts the Dvigu-prabalatva (4.1.4.2 over 4.1.21) to the phala/puṣpa
    subgroup, so reuse `ajAdi_samasta` and additionally require the ?dvigu tag.
    """
    return lp.hasTag("dvigu") and ajAdi_samasta(lp, env)
