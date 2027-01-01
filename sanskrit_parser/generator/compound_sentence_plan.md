# Compounds inside sentences: plan

Status: **all three phases (K, V, N) done** (2026-12-31).

A compound derived on its own is correct. Three things go wrong when it sits in a sentence:

| Phase | Problem | Example (before the fix) | Should be |
|---|---|---|---|
| K | A kāraka role on a bahuvrīhi, dvandva or ekaśeṣa does not change its case | पीताम्बर + karman → पीताम्बरः | पीताम्बरम् |
| V | With sandhi between words, neighbouring compounds merge | हरिहरौ + हरिहरौ → `harihariharaharAH` | `hariharOhariharO` |
| N | Anusvāra rules garble a member containing म्ब् | अम्बर + अश्व → `MMbarAASvaH` | `ambarASvaH` |

The phases are independent and can land separately, one commit each. All three were tried as
in-memory patches; see [Prototype results](#prototype-results).

New engine tests go in **`test/test_samasa_vakya.py`**. They build `[Adya, …, avasAna]`
directly and run `AntarangaPrakriya`; they do not import the UI or the command line.
Each case checks the member list after the pre-passes, the sūtras fired, and the surface form.
Write the failing cases first in each phase.

## Phase K: kāraka on compounds (DONE)

As built, K2 is wider than planned. `_hand_over_compound_end` runs on **every** reorder, because
SK751 / 2.2.38 lost the case too (कडार + पुरुष as karaṇa gave पुरुषकडारः, now पुरुषकडारेण). It
also hands over the compound's number, which was lost the same way (कृतकृत्याः, पुरुषकडाराः).
A dvandva is the exception: its number is derived from its members.

The plan as written:

**Cause.** The composer and the command line give every member a default prathamā, the last
included. Every vibhakti rule needs `?!has_viBakti`, so SK537 / 2.3.2 and the rest are blocked.

### K1. No default case on the last member (composer and command line)

- `ui/app.py`: `_apply_bahuvrihi`, `_apply_dvandva`, `_apply_ekasesa`.
- `cmd_line.py`: `prepare_bahuvrihi`, `prepare_dvandva`, `prepare_ekasesa`.
- The other members keep the default: it is their vigraha case.
- With no role given, SK532 / 2.3.46 supplies prathamā, so existing output is unchanged.
- `ui/samasa_presets.py`: remove the explicit prathamā from the last member of the five
  bahuvrīhi presets. An explicit case still wins, so a role added to one would do nothing.

### K2. The case stays with the end of the compound (engine)

`_commit_purvanipata` in `antaranga_prakriya.py`. When pūrva-nipāta moves the last member to the
front, its case goes with it and the compound no longer forms: हर + हरि as karman → `hariMharaH`.

- **Dvandva:** give the case to the new last member, reset the moved one to prathamā, and set
  `?swap_viBakti` so `_swap_sups` replaces the ending. Move `?samAhAra` too.
- **Bahuvrīhi:** the handover exists, but any case except prathamā is taken for a vyadhikaraṇa
  member's own. Test for `?vyaDikaraRa` instead, and set `?swap_viBakti`.
- K2 must land with or before K1. K1 alone breaks reordered compounds that work today.

### Engine tests

| Compound | Role | Expected | Covers |
|---|---|---|---|
| पीताम्बर | karman, karaṇa | पीताम्बरम्, पीताम्बरेण | bahuvrīhi |
| कृत्य + कृत (reordered) | karman, karaṇa | कृतकृत्यम्, कृतकृत्येन | SK899 / 2.2.36 |
| the same, feminine referent | karaṇa | कृतकृत्यया | the strī affix stays last |
| कण्ठ + काल | none | कण्ठेकालः | vyadhikaraṇa case is still kept |
| धव + खदिर | karaṇa | धवखदिराभ्याम् | derived dual |
| धव + खदिर + पलाश | karman | धवखदिरपलाशान् | derived plural |
| हर + हरि (reordered) | karaṇa | हरिहराभ्याम् | SK903 / 2.2.32 |
| the same, samāhāra | karaṇa | हरिहरेण | `?samAhAra` moves too |
| राम × 3 | karman | रामान् | ekaśeṣa |
| राजपुरुष | karman | राजपुरुषम् | control, right today |

Use karaṇa wherever the dual is involved: prathamā and dvitīyā look the same there.

### Other tests

- `test_ui.py`: a role on each kind of compound card; every bahuvrīhi preset with a role.
- The `prepare_*` functions: the last member has no `has_viBakti`; an explicit `vN` is kept.
- Update `test_fired_samasa_steps_are_in_firing_order`: 2.3.46 now comes before 2.2.32.

## Phase V: compound boundaries under sandhi (DONE)

As built, it follows the plan. Two details the plan left open:

- A tagged member and an untagged one do **not** match; only two untagged ones do. That is what
  keeps पुत्रः out of राजपुरुषस्य.
- In `--compound`, a `strI_abs` belongs to the member before it, so बहुकुमारीकः works there
  though it does not under `--samasa`. The words of a `--compound` stay together without `--sandhi`.

Seen on the way, not part of this plan, and fixed since: SK125 / 8.4.59 also gave an optional `r~r`
for a final म् before र् (हरिम् + रामः → `harir~rAmaH`). SK124 / 8.4.58, SK125 / 8.4.59 and
SK116 / 8.4.45 now leave र् alone; the sources are cited at the rules and in `test_repha_nasal.py`.

The plan as written:

**Cause.** The samāsa pre-pass pairs every two adjacent members unless an `avasAna` separates them.
With sandhi there is none. It also takes in an ordinary noun after a genitive compound:
राजपुरुषस्य + पुत्रः → `rAjapuruzaputraH`.

### V1. A group tag (engine)

- Each member of a compound carries `?samAsa_gaRa_<n>`, supplied as input like `?samAsa_vivakza`.
- Two members can combine only if their group tags match. **No tag on either (both untagged) counts as a match**,
  so existing inputs and tests behave as before.
- Check it in three places in `antaranga_prakriya.py`: `_purvanipata_sweep`,
  `_samasa_prepass_after_reorder` and `_nest_samasa_members`.
- `samAsaPurva` / `samAsa` cannot do this job. The rules write them, and supplying them as input
  breaks formation. A tag on the last member would also go stale when members are reordered.

### V2. Composer

`run_karaka` in `ui/app.py` tags each compound card with its own group. Remove the "Known limit"
note from its docstring.

### V3. Command line

`--samasa` applies to the whole input, so a verb becomes a member and only one compound is possible.
Add `--compound [tatpurusha|bahuvrihi-pum|bahuvrihi-strI|bahuvrihi-napum|dvandva|samahara|ekasesa]`
and `--end-compound`, used around the `-k` / `-w` words. Leave `--samasa` as it is.

### Engine tests

- Every ordered pair of seven compounds, no `avasAna` between: dvandva, reordered dvandva,
  samāhāra, ekaśeṣa, bahuvrīhi, tatpuruṣa, genitive tatpuruṣa (49 cases). Expect two separate
  units after the pre-passes, and the right surface form.
- राजपुरुषस्य पुत्रः stays two words.
- A three-member dvandva with one group tag still forms one compound.
- Untagged input behaves as today.

### Other tests

- `test_ui.py`: two compounds of the same kind, with sandhi on.
- Command line: two compounds and a verb; the verb must not become a member.

## Phase N: anusvāra before a stop (DONE)

Built with option A for fault 1 and the fix described for fault 2. The analysis below describes the
code before the fix; "Now" in its first table means then.

Two independent faults share one symptom: a nasal before a stop comes out wrong. Fault 1 is the
antādivat one. All forms and steps below are traced from the current code.

| Input | Now | Should be | Fault |
|---|---|---|---|
| अम्बर + अश्व, tatpuruṣa | `MMbarAASvaH` | `ambarASvaH` | 1 |
| अम्बर + ईश, tatpuruṣa | `MMbareeSaH` | `ambareSaH` | 1 |
| देव + अम्बर + अश्व, dvandva | `MMbarAASvadevAH` | `ambarASvadevAH` | 1 |
| पीताम्बरः + पीताम्बरः, sandhi on | `pItAMbaraHpItAmbaraH` | `pItAmbaraHpItAmbaraH` | 2 |
| कारीषगन्ध्या + बन्धु, tatpuruṣa | `kArIzagaMDyAbanDuH` | `kArIzaganDyAbanDuH` | 2 |
| अम्बर + अम्बर, tatpuruṣa | `MMbarAAmbaram` | `ambarAmbaram` | 1, then 2 |
| अम्बर + पुत्र; अश्व + अम्बर | right | | none (controls) |

### Background: how 8.3.24 and 8.4.58 run

SK123 / 8.3.24 (नश्चापदान्तस्य झलि) makes a word-internal म् / न् into anusvāra before a झल्.
SK124 / 8.4.58 (अनुस्वारस्य ययि परसवर्णः) then turns the anusvāra into the nasal of the next stop.
For म्ब् the two cancel out: `mb` → `Mb` → `mb`.

8.4.58 only looks at a boundary between two pieces (`l: M`, `r: _yay`). So 8.3.24 **cuts the word
after the nasal**, and the pieces go through a small derivation of their own. अम्बर + पुत्र:

| Step | Left | Right |
|---|---|---|
| 8.3.24 changes `m` and cuts | `aM` + `bara` | `putraH` |
| 8.4.58, inside the left piece | `am` + `bara` | `putraH` |
| Pieces rejoined | `ambara` | `putraH` |

8.3.24 is one rule with two halves. `xform` gives the part up to the nasal, `insert` gives the rest.
Each computes `anusvara_jhal_string(lc+l)` for itself: `[0]` in `xform`, `[1]` in `insert`.

### Background: what `?antAdivat` is

When two vowels merge into one (SK85 / 6.1.101, SK69 / 6.1.87, and the other rules of the
6.1.84 section), SK75 / 6.1.85 (अन्तादिवच्च) counts the result as both the end of the first word
and the start of the second. The engine has only one place to store it, and uses the right-hand word:
`ambara` + `aSva` → `ambar` + `ASva`.

It makes up for the missing left-hand vowel in three ways:

1. **The tag.** `_apply_antadivat` puts `?antAdivat` on the left piece.
2. **A borrowed vowel.** When a *condition* is checked, `_env` (`sutra.py`) reads the left piece as if
   it still had the vowel: `l` = `A`, `lc` = `ambar`. When a string is *built*, it does not:
   `l` = `r`, `lc` = `amba`. The flag `for_xform=True` selects the second view.
3. **Switched-off rules.** Rules that need both `l` and `r` are disabled on the left piece, since one
   vowel cannot fill both places. That is 121 rules, **8.4.58 among them**. A comment in the code calls
   this safe for rules needing a consonant in `r`, as the right side begins with the shared vowel.

All three describe one boundary, `ambar | ASva`. They mean nothing anywhere else.

### Fault 1: 8.3.24 cuts a word whose last vowel is shared

**Problem.** अम्बर + अश्व, step by step:

| Step | Left | Right |
|---|---|---|
| 6.1.101 | `ambar` `?antAdivat` | `ASvaH` |
| 8.3.24, `xform` half: sees `ambar` | `aM` | `ASvaH` |
| 8.3.24, `insert` half: sees `ambarA` | `aM` + `barA` | `ASvaH` |
| 8.4.58.1, inside the left piece | `MM` + `barA` | `ASvaH` |
| Joined | `MMbarA` | `ASvaH` → `MMbarAASvaH` |

Two things went wrong: a second `A` appeared, and `am` became `MM`.

**Cause.** 8.3.24 opens a new boundary, `aM | bar`, inside the left word, and all three parts of the
antādivat arrangement are applied where they do not belong:

- **1a. The borrowed vowel is copied in.** `Sutra.insert` builds a string, but uses the condition view,
  so it gets `barA`. The real vowel is still on `ASva`, hence `AA`. (`operate`, which runs `xform`,
  correctly passes `for_xform=True`.)
- **1b. The tag goes along with `aM`.** At `aM | bar` the engine now takes `b` for a shared vowel:
  `l` = `b`, `ll` = `M`. That happens to fit 8.4.58.1, a variant meant for a nasal *one place before*
  the end (प्रत्यञ्च्). It rewrites the wrong letters: the `a` is lost, and `M` is doubled.
- **1c. 8.4.58 is still switched off on `aM`.** The rule that should restore `m` cannot run. The
  "safe" assumption above fails here, because the cut puts a real consonant on the right.

Fixing only some of these is not enough:

| Fixed | अम्बर + अश्व |
|---|---|
| nothing | `MMbarAASvaH` |
| 1a | `MMbarASvaH` |
| 1a, 1b | `aMbarASvaH` |
| 1a, 1b, 1c | `ambarASvaH` |

अश्व + अम्बर is right today because the left word, `aSv`, has no nasal. The nasal is in the right-hand
word, and 8.3.24 reaches it only after the two are joined and the tag is gone.

**Why the vowel sandhi comes first.** Both rules match as soon as 2.4.71 has removed the inner case
ending and `ambara` is a pada beside `aSvas`. 8.3.24 is in the tripādī, so by 8.2.1 (पूर्वत्रासिद्धम्)
it is invisible to 6.1.101, which therefore wins. This is the *first* run of 8.3.24, not a repeat; a
repeat is what causes fault 2.

**Two ways to fix it.** Both give every form in the table at the top, together with the fix for fault 2.

- **Option A (chosen): 8.3.24 waits.** Add `?!antAdivat` to its condition. The left word is then
  not cut while its vowel is shared. `join_objects` drops the tag when the words join, and 8.3.24 runs
  on the whole: `ambarASvaH` → `aM` + `barASvaH` → `am` + `barASvaH`. The change is one line.
- **Option B: confine antādivat to its own boundary.** Give `insert` the `for_xform=True` view (1a). In
  `_exec`, take the tag (1b) and the switched-off rules (1c) off the piece before its inner derivation,
  and put them back after. `?pada` and `ru` are already handled that way there.

| | Option A | Option B |
|---|---|---|
| Size | One condition in the YAML | Two places in the engine |
| Rules affected | 8.3.24 only | Every rule with an `insert` (43 entries) |
| When अम्बर's nasal is handled | After joining, one step late | At once, as for अम्बर + पुत्र |
| Protects a future rule that cuts a word | No | Yes |
| Full suite, with the fault 2 fix | Only the two recorded forms below change | The same |

**Is waiting correct?** 8.3.24 applies to the म् of अम्बर either way, and the vowel sandhi does not
touch that म्. Waiting changes the step at which the rule runs, not its result. It does get its turn:
I also traced अम्बराश्वम् + पुत्रः, where a second junction follows at once, and it ran there.

A is recommended because it fixes every known case with the least reach. B is the more faithful model
of 6.1.85 and is worth choosing if more rules will cut words.

### Fault 2: only the last nasal is restored

**Problem.** Joining two words makes a new object with nothing switched off, so 8.3.24 runs once on each
word and **again on the joined whole**. कारीषगन्ध्या + बन्धु:

| Step | Form |
|---|---|
| 8.3.24 on the first word | `kArIzagaM` + `DyA` |
| 8.4.58 | `kArIzagan` + `DyA`: right |
| Words joined, 8.3.24 again | `kArIzagaMDyAbaM` + `DuH` |
| 8.4.58 | `kArIzagaMDyAban` + `DuH`: first nasal lost |

The first word was right until the second pass undid it.

**Cause.** `anusvara_jhal_string` changes *every* nasal that qualifies but cuts only at the *last*.
8.4.58 looks only at the cut, so earlier nasals stay as anusvāra. Any word with two such nasals is
affected; antādivat plays no part.

**Fix.** In `anusvara_jhal_string` (`paribhasha.py`), leave an earlier nasal alone if it already matches
its stop (`m` before p-class, `n` before t-class). 8.3.24 and 8.4.58 together would only change it and
change it back. The last nasal is still changed and cut as now, so the trace still shows both rules.

An earlier nasal that does *not* match its stop still becomes anusvāra and stays so. That is right before
a sibilant or ह्. Before a stop it would be wrong, but no current stem has that pattern except `dfnBU`,
which is exempt from 8.3.24 (`?na_pada`).

### Engine tests

| Input | Expected |
|---|---|
| अम्बर + अश्व, tatpuruṣa | अम्बराश्वः |
| अम्बर + ईश, tatpuruṣa | अम्बरेशः |
| देव + अम्बर + अश्व, dvandva | अम्बराश्वदेवाः |
| अम्बर + अम्बर, tatpuruṣa | अम्बराम्बरम् |
| पीताम्बरः + पीताम्बरः, sandhi on (needs phase V) | पीताम्बरः पीताम्बरः, no anusvāra |

Also unit-test `anusvara_jhal_string` directly: no nasal, one, two matching, and one non-matching
before a matching one.

### Two recorded forms changed

`test/samasa_asraya_list.py`, SK1005 / 6.1.14: कारीषगंधीबन्धु and कारीषगंध्याबन्धुः became
कारीषगन्धीबन्धु and कारीषगन्ध्याबन्धुः. The old forms contained fault 2; within a word 8.4.58 is
obligatory.

## Finishing each phase

1. The new tests pass, and all 42 presets still give their expected forms.
2. The full generator suite passes (about 8 to 10 minutes at `-n 8`).
3. Update `samasa_master.md` and `generator_status.md`.

## Prototype results

In-memory patches, repo unchanged:

| Check | Result |
|---|---|
| Full suite with K1, K2 for dvandva only, V1, N | 8,622 passed, 3 failed |
| Samāsa and UI tests with K2 for bahuvrīhi added | 545 passed, the same 3 failed |
| Full suite on the committed K and V, with phase N option B | 8,732 passed, 2 failed |
| 42 presets, before K2 for bahuvrīhi was added | all as expected |
| 49 compound pairs, before the second N fix | all formed two units; one still had fault 2, since fixed |

The three failures are the two forms in phase N and the UI trace-order test in phase K. The first run
used phase N option A; the two failures under option B are the same two forms.

Not tried at the time: V2, V3, and the full suite with K2 for bahuvrīhi.

## Not covered

- Pūrva-nipāta with three or more members is approximate: शिव + केशव + हरि gives
  शिवहरिकेशवाः, not हरि first. It is so today and does not affect the case.
- A vyadhikaraṇa bahuvrīhi given in reverse order (काल + कण्ठे) cannot also take an outside case,
  because its last member's case is already the vigraha one.
