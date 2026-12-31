# Compounds inside sentences: plan

Status: **phases K and V done, N planned** (2026-12-31).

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

Seen on the way, not part of this plan: SK125 / 8.4.59 also gives an optional `r~r` for a final म्
before र् (हरिम् + रामः → `harir~rAmaH`), though र् has no nasal counterpart.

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

## Phase N: anusvāra before a stop

Two faults in SK123 / 8.3.24 and SK124 / 8.4.58, both in how the string is split.

1. **Shared vowel.** After SK85 / 6.1.101 or SK69 / 6.1.87 the joined vowel sits on the right-hand
   piece, and the left is tagged `?antAdivat`. 8.3.24 then sees that vowel as its own and copies it
   in, and the tag passes to the split pieces.
   **Fix:** add `?!antAdivat` to the condition of 8.3.24. It still applies once the pieces join.
2. **Several nasals in one word.** 8.3.24 changes every म् / न् before a stop but splits at the last,
   so 8.4.58 restores only that one: `pItAMbaraHpItAmbaraH`.
   **Fix:** in `anusvara_jhal_string` (`paribhasha.py`), leave an earlier nasal alone when it
   already matches its stop (म् before p-class, न् before t-class). The two rules would only change
   it and change it back.

Making `insert()` use the bare string was also tried. It fixes only half of fault 1
(`MMbarASvaH`), so it is not proposed.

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

### Two recorded forms change

`test/samasa_asraya_list.py`, SK1005 / 6.1.14: कारीषगंधीबन्धु and कारीषगंध्याबन्धुः become
कारीषगन्धीबन्धु and कारीषगन्ध्याबन्धुः. The recorded forms contain fault 2; within a word 8.4.58 is
obligatory. **To be confirmed before editing.**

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
| 42 presets, before K2 for bahuvrīhi was added | all as expected |
| 49 compound pairs, before the second N fix | all formed two units; one still had fault 2, since fixed |

The three failures are the two forms in phase N and the UI trace-order test in phase K.

Not tried at the time: V2, V3, and the full suite with K2 for bahuvrīhi.

## Not covered

- Pūrva-nipāta with three or more members is approximate: शिव + केशव + हरि gives
  शिवहरिकेशवाः, not हरि first. It is so today and does not affect the case.
- A vyadhikaraṇa bahuvrīhi given in reverse order (काल + कण्ठे) cannot also take an outside case,
  because its last member's case is already the vigraha one.
