# -*- coding: utf-8 -*-
"""Samāsa example presets for the Vākya Composer (/karaka).

Pure data, no engine imports. app.py hands it to the template, and
test/test_ui.py runs every entry through POST /api/karaka and compares the
compound with "expect", so a preset cannot silently stop deriving.

Each entry:
  group    : heading the preset is listed under
  dev      : button text
  note     : sūtra(s), by SK number and Aṣṭādhyāyī id
  expect   : every surface form the compound yields (optional rules fork)
  sentence : /api/karaka word specs (see app._build_word); all are members
  options  : compound-level request fields (referent_linga / samasa_type / samahara)
"""


def _n(stem, vibhakti=0, **kw):
    """A noun member; vibhakti is its vigraha vibhakti (0 = leave to the engine).
    Leave the last member at 0, or the compound cannot take the case of a kāraka role."""
    spec = {"stem": stem, "vacana": 1, "samasa": True, **kw}
    if vibhakti:
        spec["vibhakti"] = vibhakti
    return spec


def _w(word, *sem):
    """An avyaya member."""
    return {"word": word, "samasa": True, "sem": list(sem)}


def _p(group, dev, note, sentence, expect=None, **options):
    return {"group": group, "dev": dev, "note": note, "sentence": sentence,
            "expect": expect or [dev], "options": options}


_AVY = "Avyayībhāva"
_TAT = "Tatpuruṣa"
_KAR = "Karmadhāraya, dvigu, nañ, prādi"
_BAH = "Bahuvrīhi"
_DVA = "Dvandva"
_EKA = "Ekaśeṣa"
_ANT = "Samāsānta"
_ALU = "Aluk"
_ASR = "Samāsāśraya"

SAMASA_PRESETS = [
    _p(_AVY, "उपकृष्णम्", "SK652 / 2.1.6 — upa + kṛṣṇa (samīpa)",
       [_w("upa_avyaya", "semantic_samIpa"), _n("kfzRa")]),
    _p(_AVY, "यथाशक्ति", "SK661 / 2.1.7 — yathā + śakti",
       [_w("yaTA", "semantic_yaTArTa"), _n("Sakti")]),
    _p(_AVY, "प्रत्यग्नि", "SK668 / 2.1.14 — prati + agni (optional compound)",
       [_w("prati_avyaya"), _n("agni")]),
    _p(_AVY, "अनुगङ्गम्", "SK670 / 2.1.16 — anu + gaṅgā (derived feminine)",
       [_w("anu_avyaya", "semantic_AyAma"), _n("gaNga", strI_abs=True)]),
    _p(_AVY, "उपशरदम्", "SK677 / 5.4.107 — upa + śarad, ṭac samāsānta",
       [_w("upa_avyaya", "semantic_samIpa"), _n("Sarad")]),

    _p(_TAT, "कृष्णश्रितः", "SK686 / 2.1.24 — dvitīyā",
       [_n("kfzRa", 2), _n("Srita")]),
    _p(_TAT, "अहिहतः", "SK694 / 2.1.32 — tṛtīyā",
       [_n("ahi", 3), _n("hata")]),
    _p(_TAT, "धान्यार्थः", "SK698 / 2.1.36 — caturthī",
       [_n("DAnya", 4), _n("arTa")]),
    _p(_TAT, "चोरभयम्", "SK699 / 2.1.37 — pañcamī",
       [_n("cora", 5), _n("Baya")]),
    _p(_TAT, "राजपुरुषः", "SK702 / 2.2.8 — ṣaṣṭhī",
       [_n("rAjan", 6), _n("puruza")]),
    _p(_TAT, "राजपुरुषेण", "SK702 / 2.2.8 — the same compound in the tṛtīyā",
       [_n("rAjan", 6), _n("puruza", 3)]),
    _p(_TAT, "अक्षशौण्डः", "SK717 / 2.1.40 — saptamī",
       [_n("akza", 7), _n("SORqa")]),

    _p(_KAR, "नीलोत्पलम्", "SK736 / 2.1.57 — viśeṣaṇa karmadhāraya",
       [_n("nIla", 1, tags=["viSezaRa"]), _n("utpala")]),
    _p(_KAR, "पञ्चगवम्", "SK731 / 2.4.1 — dvigu (samāhāra)",
       [_n("paYcan", tags=["saMKyA"]), _n("go", tags=["samAhAra"])]),
    _p(_KAR, "अब्राह्मणः", "SK757 / 6.3.73 — nañ",
       [_w("naY", "semantic_1"), _n("brAhmaRa")]),
    _p(_KAR, "प्राचार्यः", "SK761 / 2.2.18 — prādi",
       [_n("pra", sem=["semantic_1"]), _n("AcArya")]),

    _p(_BAH, "पीताम्बरः", "SK830 / 2.2.24 — masculine referent",
       [_n("pIta", 1), _n("ambara")], referent_linga="pum"),
    _p(_BAH, "पीताम्बरा", "SK830 / 2.2.24 — feminine referent",
       [_n("pIta", 1), _n("ambara")], referent_linga="strI"),
    _p(_BAH, "बहुयशस्कः", "SK891 / 5.4.154 — optional kap, chosen here",
       [_n("bahu", 1), _n("yaSas", tags=["kap_vivakzA"])], referent_linga="pum"),
    _p(_BAH, "बहुकुमारीकः", "SK833 / 5.4.153 — kap after a derived feminine",
       [_n("bahu", 1), _n("kumAra", strI_abs=True)], referent_linga="pum"),
    _p(_BAH, "स्त्रीप्रमाणः", "SK832 / 5.4.116 — strī + pramāṇī",
       [_n("strI", 1), _n("pramARI")], referent_linga="pum"),

    _p(_DVA, "धवखदिरौ", "SK901 / 2.2.29 — itaretara, two members",
       [_n("Dava"), _n("Kadira")], samasa_type="dvandva"),
    _p(_DVA, "धवखदिरपलाशाः", "SK901 / 2.2.29 — itaretara, three members",
       [_n("Dava"), _n("Kadira"), _n("palASa")], samasa_type="dvandva"),
    _p(_DVA, "हरिहरौ", "SK903 / 2.2.32 — entered hara + hari, then reordered",
       [_n("hara"), _n("hari")], samasa_type="dvandva"),
    _p(_DVA, "मातापितरौ", "SK921 / 6.3.25 — ānaṅ",
       [_n("mAtf", tags=["vidyAyoni"]), _n("pitf", tags=["vidyAyoni"])],
       samasa_type="dvandva"),
    _p(_DVA, "पाणिपादम्", "SK906 / 2.4.2 — samāhāra",
       [_n("pARi", tags=["prANyaNga"]), _n("pAda", tags=["prANyaNga"])],
       samasa_type="dvandva"),
    _p(_DVA, "वाक्त्वचम्", "SK930 / 5.4.106 — samāhāra by choice, ṭac samāsānta",
       [_n("vAc"), _n("tvac")], samasa_type="dvandva", samahara=True),

    _p(_EKA, "रामौ", "SK188 / 1.2.64 — rāma + rāma",
       [_n("rAma"), _n("rAma")], samasa_type="ekasesa"),
    _p(_EKA, "रामाः", "SK188 / 1.2.64 — rāma, three times",
       [_n("rAma"), _n("rAma"), _n("rAma")], samasa_type="ekasesa"),
    _p(_EKA, "हंसौ", "SK933 / 1.2.67 — haṁsī + haṁsa, the masculine remains",
       [_n("haMsa", tags=["tallakzaRa"], strI_abs=True),
        _n("haMsa", tags=["tallakzaRa"])], samasa_type="ekasesa"),
    _p(_EKA, "पितरौ", "SK936 / 1.2.70 — mātṛ + pitṛ",
       [_n("mAtf"), _n("pitf")], samasa_type="ekasesa"),

    _p(_ANT, "ब्रह्मवर्चसम्", "SK946 / 5.4.78 — ac",
       [_n("brahman", 6), _n("varcas")]),
    _p(_ANT, "महाराजः", "SK788 / 5.4.91 — ṭac, with SK807 / 6.3.46 mahat → mahā",
       [_n("mahat", 1, tags=["viSezaRa"]), _n("rAjan")]),
    _p(_ANT, "अराजा", "SK956 / 5.4.71 — no samāsānta after nañ",
       [_w("naY", "semantic_1"), _n("rAjan")]),

    _p(_ALU, "स्तोकान्मुक्तः", "SK959 / 6.3.2 — pañcamī kept",
       [_n("stoka", 5), _n("mukta")], ["स्तोकान्मुक्तः", "स्तोकाद्मुक्तः"]),
    _p(_ALU, "ओजसाकृतम्", "SK960 / 6.3.3 — tṛtīyā kept",
       [_n("ojas", 3), _n("kfta")]),
    _p(_ALU, "आत्मनेपदम्", "SK964 / 6.3.7 — caturthī kept",
       [_n("Atman", 4), _n("pada", tags=["tadarTa_gaRa"])]),
    _p(_ALU, "हस्तेबन्धः", "SK971 / 6.3.13 — saptamī optionally kept",
       [_n("hasta", 7), _n("banDa")], ["हस्तेबन्धः", "हस्तबन्धः"]),
    _p(_ALU, "चौरस्यकुलम्", "SK979 / 6.3.21 — ṣaṣṭhī kept in abuse (ākrośa)",
       [_n("cOra", 6, tags=["AkroSa"]), _n("kula")]),

    _p(_ASR, "हृल्लेखः", "SK988 / 6.3.50 — hṛdaya → hṛd",
       [_n("hfdaya", 6), _n("leKa")]),
    _p(_ASR, "कदश्वः", "SK1027 / 6.3.101 — ku → kat before a vowel",
       [_n("ku", sem=["semantic_1"]), _n("aSva")]),
    _p(_ASR, "ब्राह्मणिगोत्रम्", "SK985 / 6.3.43 — ī shortened (derived feminine)",
       [_n("brAhmaRa", 6, strI_abs=True), _n("gotra")]),
]
