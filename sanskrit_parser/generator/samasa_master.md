# Samāsa — master document

The starting point for everything samāsa in the generator: how compounds are derived, what
is implemented, how to test it, where the code is, and how to try it from the command line
and the web UI. Per-rule detail stays in the plan documents linked below and in
[generator_status.md](generator_status.md).

Figures checked 2026-12-31.

1. [Mechanisms](#1-mechanisms)
2. [Status by prakaraṇa](#2-status-by-prakaraṇa)
3. [Testing](#3-testing)
4. [Files](#4-files)
5. [Command line and UI](#5-command-line-and-ui)

---

## 1. Mechanisms

### 1.1 The order of a derivation

All of this is in [antaranga_prakriya.py](antaranga_prakriya.py). The passes run when an
`AntarangaPrakriya` is constructed; the main scan runs on `execute()`.

| # | Pass | Method | What it does |
|---|---|---|---|
| 1 | Strī advisory | `_stri_advisory_prepass` | Works out which feminine affix a member *would* take and leaves a hint tag. Changes nothing else (§1.6) |
| 2 | Kāraka | `_karaka_prepass` | Runs the `bahiranga: -2` rules on each noun and assigns its vibhakti |
| 3 | Sup insertion | `_insert_sups` | Puts the case ending after each noun. Compounding needs this first (सह सुपा, SK649 / 2.1.4) |
| 4 | Samāsa | `_samasa_prepass` | Runs the `bahiranga: -1` rules on each pair of members (§1.3) |
| 5 | Inner derivation | `__init__` | Derives each compound as a unit of its own |
| 6 | Main scan | `execute` | Runs all remaining rules, including the removal of inner case endings (2.4.71) and all sandhi |

Passes 2–4 do nothing unless the input carries a `semantic_*` tag, a prayoga tag or
`?samAsa_vivakza`, so ordinary declension is unaffected.

### 1.2 What the `bahiranga` levels mean

`bahiranga` is a field on each rule in [sutras_antaranga.yaml](sutras_antaranga.yaml). It
does two jobs:

- **Negative levels select a pass.** Rules at −2 and −1 run only in their own pre-pass and
  never in the main scan.
- **From 0 up, it is a priority.** When several main-scan rules match, an explicit
  `overrides` wins first; otherwise the lower (more antaraṅga) level wins.

| Level | Used for | Examples |
|---|---|---|
| −2 | Kāraka pre-pass: kāraka-saṁjñā and vibhakti | 1.4.49, 2.3.2 |
| −1 | Samāsa pre-pass: forming the compound, member order, samāsānta, pūrvapada changes | 2.1.6, 2.2.24, 5.4.91 |
| 0 | Early saṁjñās | 1.4.17 (pada), 1.4.18 (bha) |
| 1 | Early stem changes | 1.2.47, 6.3.81 |
| 2 | Choice of the feminine affix; loss of inner case endings | 4.1.4, 4.1.5, 2.4.71 |
| 3 | 6.4.14 only | |
| 9 | Default when the field is absent: sandhi and most other rules | |

### 1.3 Inside the samāsa pre-pass

A compound is a run of adjacent members with no avasāna between them, where at least one
member is flagged: `?samAsa_vivakza` (the user wants a compound), `?ekaSeza_vivakza`, or a
`semantic_*` sense that a nitya rule needs.

With sandhi between words there is no avasāna to end one compound and begin the next. Give the
members of each compound the same `?samAsa_gaRa_<n>`: members combine only if their groups match
(`_same_compound`), and a tagged member never takes in an untagged word (राजपुरुषस्य + पुत्रः).

1. **Sweep 1: member order** (`_purvanipata_sweep`, `_commit_purvanipata`). Runs only the
   rules marked `purvanipata: true` and physically moves the winning member to the front.
   If that was the last member, the compound's own case, number and referent gender go to the
   new last member (`_hand_over_compound_end`): हर + हरि in the tṛtīyā → हरिहराभ्याम्.
2. **Sweep 2: formation** (`_samasa_window_fixpoint`). Runs the other −1 rules on each
   (pūrva | uttara) pair until none applies. They assign the compound type and roles
   (`?samAsaPurva`, `?samAsa`, `?upasarjana`) and mark what the next steps should do.
   **An optional rule forks the derivation**, so both forms come out.
3. **Finishing steps**, once per branch, in this order:

| Step | What it does | Example |
|---|---|---|
| `_commit_ekasesa` | Deletes the elided members | राम + राम → रामौ |
| `_commit_samasa_napum` | Makes the compound neuter and locks that gender | पञ्चगवम् |
| `_swap_sups` | Replaces a member's case ending when its case or number changed | अपग्रामम्, धवखदिरौ |
| `_insert_samasanta` | Inserts the samāsānta affix a rule asked for | उपशरदम्, महाराजः |
| `_nest_samasa_members` | Groups the members so the compound resolves as one pada | राजपुरुषेण |

The pattern throughout is that **a rule decides by setting a tag, and Python makes the
structural change**.

### 1.4 Mechanisms, in the order they were added

| Added for | Mechanism | Why it was needed |
|---|---|---|
| **Avyayībhāva** | The samāsa pre-pass, with optional forks | उपचर्म / उपचर्मम् |
| | Case-ending swap | अपग्रामम्: the vigraha pañcamī gives way to the compound's own case |
| | Deferred neuter | Rules can still read the member's own gender during the sweep |
| | Samāsānta insertion (ṭac only at first) | उपशरदम् |
| **Tatpuruṣa** | Member nesting | ṇatva across the compound: राजपुरुषेण, not राजपुरुषेन |
| | 2.4.71 clears `?Ba` | न-lopa in राजपुरुषः |
| | Gender lock (`?samasa_liNga_locked`) | A samāsānta cannot change पञ्चगवम् to पञ्चगवः |
| **Bahuvrīhi** | Referent gender (`?referent_pum` / `strI` / `napum`) | The compound agrees with something outside itself: पीताम्बरः, पीताम्बरा |
| | General samāsānta table (`_SAMASANTA_AFFIXES`) | kap, ṣac, ap, ic, asic, ḍac, ac |
| **Dvandva** | **M1** derived number (1.4.22, 1.4.21) | धवखदिरौ, धवखदिरपलाशाः |
| | **M2** physical pūrva-nipāta | हर + हरि → हरिहरौ |
| **Ekaśeṣa** | **M3** member elision; the last member survives | रामौ, पितरौ |
| **Aluk** | **M4** `?aluk`, which 2.4.71 respects | स्तोकान्मुक्तः, आत्मनेपदम् |
| **Samāsāśraya** | ṇatva trigger carried from one member to the next (`?samasta_Ratva`) | चोरभयेण |
| | `tva` and `matup` as real affixes, plus 8.2.9 | अजत्वम्, अमरावती |

M1–M4 are the names used in [samasa_completion_plan.md](samasa_completion_plan.md) §1.

**Reuse.** M2 later served bahuvrīhi word order (2.2.35–37), where the referent's gender and
case move with the reorder, and the optional कडारपुरुषः / पुरुषकडारः (2.2.38). M4 also made
कण्ठेकालः (6.3.9) possible.

### 1.5 The tags you supply

The CLI flags and the UI controls only set these; the rules do the rest.

| Tag | Meaning |
|---|---|
| `samAsa_vivakza` | These members are meant to form a compound |
| `viBakti_N` | On a non-final member, its case in the vigraha; on the last, the compound's own case |
| `samAsa_gaRa_<n>` | Which compound of the sentence a member belongs to; needed only under sandhi |
| `bahuvrIhi_vivakza` + `referent_*` | Bahuvrīhi, and the referent's gender |
| `dvandva_vivakza`, `samAhAra` | Dvandva, and the aggregate kind |
| `ekaSeza_vivakza` | Ekaśeṣa |
| `viSezaRa`, `saMKyA`, `saMjYA`, `kap_vivakzA`, … | Properties a particular sūtra asks for |

### 1.6 Feminine bases

**The problem.** The feminine affix is chosen at level 2, but the samāsa rules run at −1.
Given कुमार + strī, a rule such as 5.4.153 still saw कुमार and could not know that कुमारी was
coming. The workaround had been to store ready-made feminines, already tagged, in
[pratipadika.py](pratipadika.py).

**The solution: advise early, choose later.** A feminine is written `[base, strI_abs]`, where
`strI_abs` is a placeholder. The advisory pass tries the feminine rules on a *copy* and
records the result on the base. The real choice still happens at level 2. Choosing early
instead would have broken त्रिलोकी, where the affix belongs to the whole compound.

| Hint tag | Meaning |
|---|---|
| `?NI_adv`, `?Ap_adv`, `?UN_adv` | Will take ṅī, āp or ūṅ. An optional rule can give more than one |
| `?strI_adv` | Will be feminine |
| `?puMvat_adv` | Has a masculine counterpart (needed for puṁvadbhāva) |

Consumers read either form, for example `[or, ?NI, ?NI_adv]`, so stored stems still work.

**Changes that came with it**

- **Samāsānta placement:** the affix goes after the member's own feminine affix
  (बहुकुमारीकः) but before the compound's (बहुदण्डिका). `?referent_strI` tells them apart.
- **Moved rules:** 6.3.43, 6.3.61–63 and 6.3.65 moved to the main scan, where the real ī exists.
- **Merging:** joining a base and its feminine affix now drops `?Ba` and respects the gender
  lock (यूकालिक्षम्).
- **Ekaśeṣa:** 1.2.67 and 1.2.73 override 1.2.64, since हंसी and हंस are the same string this early.

**Where it stands.** 17 stored feminines are deleted and derived instead. 30 stems still
carry a feminine tag, each with a reason in
[word_formation_ordering_plan.md](word_formation_ordering_plan.md) §8.

- `strI_pUrva` is gone. It was a copy of `strI` that guarded nothing; use `strI`.
- `kumArI` and `brAhmaRI` are kept on purpose, as controls beside their derived twins.
- **Largest blocked group:** `vaqavA`, `nAsikA`, `prajA`, `meDA`, `jAyA`. Their rules must
  *cancel* the member's affix, and there is no mechanism for that yet.

[ni_ap_derivation_plan.md](ni_ap_derivation_plan.md) has the earlier half of this work.

---

## 2. Status by prakaraṇa

Every sūtra in these ranges is accounted for: implemented, or listed as skipped with a
reason. That is **not** the same as every sūtra being implemented.

| Prakaraṇa | SK | Total | Implemented | Skipped | Plan |
|---|---|---|---|---|---|
| Avyayībhāva | 647–683 | 37 | 31 | 6 | none; see [status](generator_status.md) |
| Tatpuruṣa | 684–828 | 145 | 45 | 104 | [tatpuruza_plan.md](tatpuruza_plan.md) |
| Bahuvrīhi | 829–900 | 72 | 58 | 52 | [bahuvrihi_plan.md](bahuvrihi_plan.md) |
| Dvandva | 901–930 | 30 | 13 | 20 | [samasa_completion_plan.md](samasa_completion_plan.md) |
| Ekaśeṣa | 188, 931–939 | 10 | 6 | 5 | [samasa_completion_plan.md](samasa_completion_plan.md) |
| Sarvasamāsānta | 940–957 | 18 | 6 | 13 | [samasa_completion_plan.md](samasa_completion_plan.md) |
| Aluk | 958–984 | 27 | 7 | 21 | [samasa_completion_plan.md](samasa_completion_plan.md) |
| Samāsāśraya | 985–1071 | 87 | 78 | 21 | [samasa_asraya_plan.md](samasa_asraya_plan.md) |

The columns count rows in the status tables. They can add up to more than the total, because
a partly implemented sūtra is in both. In each plan, **§2a is the as-built account**; for
samāsāśraya it is the Status table.

**Main gaps**

| Prakaraṇa | Not done |
|---|---|
| Avyayībhāva | 2.1.17 तिष्ठद्गु gaṇa, 2.1.18 पारे / मध्ये, 2.1.21 |
| Tatpuruṣa | Upapada compounds (need kṛt), most gati rules, 2.1.33–35, 2.1.42–48, 2.1.53–72, the ṣaṣṭhī restrictions, many samāsānta and gender rules |
| Bahuvrīhi | 6.3.35, 6.3.36, 6.3.39 and the 2.2.35 vārtikas |
| Dvandva | Much of 2.4.3–16, 2.2.31, 8.3.82 (अग्नीषोमौ), 6.3.28, 6.3.30–32 |
| Ekaśeṣa | 1.2.65, 1.2.66 (gotra), 1.2.69, 1.2.71 |
| Sarvasamāsānta | 5.4.69, 5.4.70, most of 5.4.74–85, about 21 of the 5.4.77 nipātanas |
| Aluk | 6.3.8 (परस्मैपदम्), most other saptamī and ṣaṣṭhī rules |
| Samāsāśraya | Rules whose only examples need missing taddhita or kṛt affixes |

**What to do next** (from the status document): affix cancellation for the five stems above,
then the taddhita prakaraṇa from SK1072.

To recheck a range, from the repo root:

```bash
/Users/karthik/venvs/sanskrit/bin/python -m sanskrit_parser.generator.prakarana_audit 684 828
```

---

## 3. Testing

Run the tests from `sanskrit_parser/generator/test`, with `PYTHONPATH` set to the repo root.

**All samāsa tests** (547 tests, about 30 s):

```bash
cd /Users/karthik/personal_projects/sanskrit_parser/sanskrit_parser/generator/test && PYTHONPATH=/Users/karthik/personal_projects/sanskrit_parser /Users/karthik/venvs/sanskrit/bin/pytest -n 8 --dist worksteal test_samasa_*.py test_ekasesa.py
```

**Feminine bases** (55 tests) **and the UI:**

```bash
cd /Users/karthik/personal_projects/sanskrit_parser/sanskrit_parser/generator/test && PYTHONPATH=/Users/karthik/personal_projects/sanskrit_parser /Users/karthik/venvs/sanskrit/bin/pytest -n 8 --dist worksteal test_stri_*.py test_ui.py
```

**The full generator suite** (over 8,500 tests, 7–9 minutes). Run it after any change to a
rule or the engine:

```bash
cd /Users/karthik/personal_projects/sanskrit_parser/sanskrit_parser/generator/test && PYTHONPATH=/Users/karthik/personal_projects/sanskrit_parser /Users/karthik/venvs/sanskrit/bin/pytest -n 8 --dist worksteal
```

| Test file | Tests | Cases come from |
|---|---|---|
| [test_samasa_avyayibhava.py](test/test_samasa_avyayibhava.py) | 31 | `samasa_tests` |
| [test_samasa_tatpurusha.py](test/test_samasa_tatpurusha.py) | 109 | `samasa_tp_tests` (also aluk and samāsānta) |
| [test_samasa_bahuvrihi.py](test/test_samasa_bahuvrihi.py) | 112 | `samasa_bv_tests` |
| [test_samasa_dvandva.py](test/test_samasa_dvandva.py) | 31 | `samasa_dv_tests` |
| [test_ekasesa.py](test/test_ekasesa.py) | 15 | `ekasesa_tests` |
| [test_samasa_asraya.py](test/test_samasa_asraya.py) | 140 | `samasa_asraya_tests` |
| [test_samasa_vakya.py](test/test_samasa_vakya.py) | 109 | in the file: compounds in a sentence, with kāraka roles and beside each other |
| [test_stri_advisory.py](test/test_stri_advisory.py) | 20 | the hint matches the affix really chosen |
| [test_stri_advisory_taddhita.py](test/test_stri_advisory_taddhita.py) | 33 | the same, after a taddhita |
| [test_stri_rule_audit.py](test/test_stri_rule_audit.py) | 2 | which feminine rules can be advised early |
| [test_ui.py](test/test_ui.py) | 53+ | pages load; every composer preset derives |

A samāsa case is checked at three levels: the members' role tags, the sūtras that must (or
must not) fire, and the final form. To run one case, add `-k` with part of its label, for
example `-k hariharO`.

**To add a case,** copy a neighbour in [samasa_list.py](test/samasa_list.py) or
[samasa_asraya_list.py](test/samasa_asraya_list.py). Put both the SK number and the
Aṣṭādhyāyī id in the label.

---

## 4. Files

**Engine and rules**

| File | What to look at |
|---|---|
| [sutras_antaranga.yaml](sutras_antaranga.yaml) | The rules. Search for `id: 2.1.6` (avyayībhāva), `2.1.24` (tatpuruṣa), `2.2.24` (bahuvrīhi), `2.2.29` (dvandva), `1.2.64` (ekaśeṣa), `5.4.77` (sarvasamāsānta), `6.3.2` (aluk), `6.3.101` (samāsāśraya), `2.4.71` (loss of inner case endings), `4.1.4` (feminine) |
| [antaranga_prakriya.py](antaranga_prakriya.py) | The passes: `_stri_advisory_prepass`, `_karaka_prepass`, `_samasa_prepass` and the steps after it |
| [paninian_object.py](paninian_object.py) | `join_objects`: which tags survive when two elements merge |
| [paribhasha.py](paribhasha.py) | The `$$` helpers used in rule conditions |
| [pratipadika.py](pratipadika.py), [avyaya.py](avyaya.py), [pratyaya.py](pratyaya.py) | Stems, particles, affixes |

**Command line, UI and audits**

| File | What it is |
|---|---|
| [cmd_line.py](cmd_line.py) | `prepare_compound`, `prepare_bahuvrihi`, `prepare_dvandva`, `prepare_ekasesa` |
| [ui/app.py](ui/app.py) | `run_karaka` and `_apply_*`, the UI's versions of those |
| [ui/samasa_presets.py](ui/samasa_presets.py) | The composer's samāsa examples |
| [ui/templates/karaka.html](ui/templates/karaka.html) | The composer page |
| [prakarana_audit.py](prakarana_audit.py) | Checks that every sūtra in a range is accounted for |
| [stri_rule_audit.py](stri_rule_audit.py) | Classifies the feminine rules; the engine uses it too |

**Documents**

| Document | Covers |
|---|---|
| [generator_status.md](generator_status.md) | Every sūtra, implemented or skipped, with the reason |
| [tatpuruza_plan.md](tatpuruza_plan.md) | Tatpuruṣa |
| [bahuvrihi_plan.md](bahuvrihi_plan.md) | Bahuvrīhi |
| [samasa_completion_plan.md](samasa_completion_plan.md) | Dvandva, ekaśeṣa, sarvasamāsānta, aluk; M1–M4 |
| [samasa_asraya_plan.md](samasa_asraya_plan.md) | Samāsāśraya |
| [ni_ap_derivation_plan.md](ni_ap_derivation_plan.md) | Deriving feminines instead of storing them |
| [word_formation_ordering_plan.md](word_formation_ordering_plan.md) | The advisory pass; status of each feminine stem |
| [karaka_plan.md](karaka_plan.md) | The kāraka pre-pass that samāsa builds on |
| [compound_sentence_plan.md](compound_sentence_plan.md) | Compounds inside sentences: kāraka roles and neighbours under sandhi, nasals before a stop (all done) |

---

## 5. Command line and UI

### 5.1 Command line

Define this shortcut once per terminal, or add it to `~/.zshrc`:

```bash
sg() { (cd /Users/karthik/personal_projects/sanskrit_parser && PYTHONPATH=$PWD /Users/karthik/venvs/sanskrit/bin/python scripts/sanskrit_generator "$@"); }
```

| Kind | Command | Output |
|---|---|---|
| Avyayībhāva | `sg -w upa_avyaya samIpa -k kfzRa 1 --samasa` | उपकृष्णम् |
| Tatpuruṣa | `sg -k rAjan 1 v6 -k puruza 1 --samasa` | राजपुरुषः |
| Tatpuruṣa, declined | `sg -k rAjan 1 v6 -k puruza 1 v3 --samasa` | राजपुरुषेण |
| Karmadhāraya | `sg -k nIla 1 v1 '?viSezaRa' -k utpala 1 --samasa` | नीलोत्पलम् |
| Nañ | `sg -w naY -k brAhmaRa 1 --samasa` | अब्राह्मणः |
| Bahuvrīhi | `sg -k pIta 1 -k ambara 1 --samasa --referent-linga pum` | पीताम्बरः |
| Bahuvrīhi, feminine | `sg -k pIta 1 -k ambara 1 --samasa --referent-linga strI` | पीताम्बरा |
| Dvandva | `sg -k hara 1 -k hari 1 --samasa --dvandva` | हरिहरौ |
| Dvandva, samāhāra | `sg -k pARi 1 -k pAda 1 --samasa --dvandva --samahara` | पाणिपादम् |
| Ekaśeṣa | `sg -k rAma 1 -k rAma 1 --samasa --ekasesa` | रामौ |
| Samāsānta | `sg -k brahman 1 v6 -k varcas 1 --samasa` | ब्रह्मवर्चसम् |
| Aluk | `sg -k stoka 1 v5 -k mukta 1 --samasa` | स्तोकान्मुक्तः / स्तोकाद्मुक्तः |
| Aluk, caturthī | `sg -k Atman 1 v4 -k pada 1 '?tadarTa_gaRa' --samasa` | आत्मनेपदम् |
| Samāsāśraya | `sg -k hfdaya 1 v6 -k leKa 1 --samasa` | हृल्लेखः |
| Derived feminine as pūrva | `sg -k gaura 1 v6 -w strI_abs -k putra 1 --samasa` | गौरीपुत्रः |
| Derived feminine, full table | `sg -t kumAra -p strI_abs --vibhakti` | कुमारी … |
| Dvigu, full table | `sg -t tri -D loka -p strI_abs --vibhakti` | त्रिलोकी … |

**Reading a member:** `-k <stem> <vacana> [vN] [sense] ['?tag']`, with stems in SLP1. `vN` is
the vigraha case, or on the last member the compound's own case. Leave it out there to let
the kāraka rules decide: prathamā, or the case of the member's role. `-w` is for particles.

**Compounds inside a sentence.** `--samasa` makes every word a member. To keep a verb or another
compound out, put each compound's members between `--compound [type]` and `--end-compound`:

```bash
sg --compound dvandva -k hara 1 -k hari 1 sADakatama --end-compound --compound -k rAjan 1 v6 -k puruza 1 Ipsitatama --end-compound -w Bajati
```

This gives हरिहराभ्याम् । राजपुरुषम् । भजति । Add `--sandhi` to join the words. The types are
`tatpurusha` (the default, also for avyayībhāva), `bahuvrihi-pum`, `bahuvrihi-strI`,
`bahuvrihi-napum`, `dvandva`, `samahara` and `ekasesa`. Do not combine it with `--samasa` or its options.

**Things to watch for**

- Quote `'?tag'`; otherwise zsh treats the `?` as a wildcard.
- **Missing or wrong input gives plain sandhi, not an error.** हर + हरि without `--dvandva`
  gives हरोहरिः. The summary under the output has `(samāsa)` lines when a compound formed.
- `--verbose` prints the whole derivation; adding `--tag-display` shows the tags too.
- **Known limitation:** a derived feminine as the *last* member goes wrong in a bahuvrīhi or
  ekaśeṣa (बहुकुमारकः instead of बहुकुमारीकः), because `--samasa` treats `strI_abs` as a member.
  Use `--compound` or the UI, which handle it, or the stored `kumArI`.

### 5.2 Web UI

```bash
cd /Users/karthik/personal_projects/sanskrit_parser && PYTHONPATH=$PWD /Users/karthik/venvs/sanskrit/bin/python sanskrit_parser/generator/ui/app.py
```

Open the composer at <http://localhost:5001/karaka>. Add `--port` to change the port and
`--debug` to reload when files change.

**The quick way:** under *Examples*, open a samāsa group, click a form, then press *Derive*.
There are 42 examples in nine groups, covering every prakaraṇa above.

**To build your own:**

1. Press *+ Compound*, then add its members with *+ Noun member* or *+ Particle member*.
   Each compound is its own card, so a sentence can hold several.
2. Set the controls for the kind you want:

| Kind | Controls |
|---|---|
| Avyayībhāva | Particle first; pick its *samāsa sense* (such as `samIpa`) |
| Tatpuruṣa | On the first member, set *vibhakti in the vigraha* |
| Karmadhāraya | First member: vibhakti 1 and the property `viSezaRa` |
| Dvigu | First member: `saMKyA`; last: `samAhAra` |
| Nañ | Particle `naY` first, with the sense `1` |
| Bahuvrīhi | Choose a *referent liṅga* |
| Dvandva | Choose *dvandva*; tick *samāhāra* for the aggregate kind |
| Ekaśeṣa | Choose *ekaśeṣa* |
| Aluk, samāsānta, samāsāśraya | As for the underlying compound, plus any property the sūtra needs |
| Feminine member | Tick **+ strī** on the base |

3. To use the compound in a sentence, tick its role (such as `Ipsitatama`) under *semantic
   primitives* on the **last** member, leave that member's vibhakti to the engine, and add a verb.
4. Press *Derive*. The **समासः** card names the compound type. If no type is shown, no
   compound was formed. The two *show …* checkboxes add tags and rule evaluation to the trace.

To add an example, edit [ui/samasa_presets.py](ui/samasa_presets.py). `test_ui.py` picks it
up automatically.
