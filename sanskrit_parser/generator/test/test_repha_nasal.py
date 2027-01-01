"""र् takes no nasal substitute, though it is in यय् and यर्.

SK116 / 8.4.45: Siddhāntakaumudī, स्थानप्रयत्नाभ्यामन्तरतमे स्पर्शे चरितार्थो विधिरयं रेफे न
प्रवर्तते । चतुर्मुखः.
SK124 / 8.4.58, SK125 / 8.4.59: Kāśikā on हयवरट्, न च रेफस्यानुस्वारान्तरतमः सवर्णोऽस्तीति न
भविष्यति 'कुण्डं रथेन', 'वनं रथेन' इत्यत्र.
य्, व् and ल् do have nasal counterparts (SK on 8.4.59: अनुनासिका यवलाः) and keep them.
"""
from copy import deepcopy

import pytest

from sanskrit_parser.generator import avyaya as _avyaya
from sanskrit_parser.generator import dhatu as _dhatu
from sanskrit_parser.generator import pratipadika as _pratipadika
from sanskrit_parser.generator.antaranga_prakriya import AntarangaPrakriya
from sanskrit_parser.generator.prakriya import PrakriyaVakya
from sanskrit_parser.generator.pratyaya import Adya, avasAna

from conftest import sutra_list


def _word(stem, vibhakti, *tags, module=_pratipadika):
    o = deepcopy(getattr(module, stem))
    for t in ("vacana_1", f"viBakti_{vibhakti}", "has_viBakti", *tags):
        o.setTag(t)
    return o


def _forms(*words):
    p = AntarangaPrakriya(sutra_list, PrakriyaVakya([Adya, *words, avasAna]))
    p.execute()
    sep = avasAna.canonical()
    return {"".join(x.canonical() for x in o).rstrip(sep) for o in p.output()}


@pytest.mark.parametrize("second,want", [
    ("rAma", {"hariMrAmaH"}),
    ("loka", {"hariMlokaH", "haril~lokaH"}),
    ("yava", {"hariMyavaH", "hariy~yavaH"}),
    ("vfkza", {"hariMvfkzaH", "hariv~vfkzaH"}),
    ("putra", {"hariMputraH", "harimputraH"}),
])
def test_final_anusvara(second, want):
    """SK124 / 8.4.58 and SK125 / 8.4.59."""
    assert _forms(_word("hari", 2, "semantic_Ipsitatama"), _word(second, 1)) == want


def test_final_repha_before_a_nasal_in_a_compound():
    """SK116 / 8.4.45, with the Siddhāntakaumudī's example. The mm is SK59 / 8.4.46."""
    got = _forms(_word("catur", 1, "samAsa_vivakza", "saMKyA"), _word("muKa", 1, "samAsa_vivakza"))
    assert got == {"caturmuKam", "caturmmuKam"}


def test_final_repha_before_a_nasal_between_words():
    """SK116 / 8.4.45, like the Kāśikā's प्रातर्नयति."""
    got = _forms(_word("prAtar", 1, module=_avyaya), deepcopy(_dhatu.manyate))
    assert got == {"prAtarmanyate", "prAtarmmanyate"}
