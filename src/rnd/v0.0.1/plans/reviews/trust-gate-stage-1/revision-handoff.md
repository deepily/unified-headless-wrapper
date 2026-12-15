# Cascade revision handoff: trust gate, stage 1 plan (the act reader)

**For:** the trust gate's planning session, which owns the plan and applies these revisions. **From:** Maya, manager of the cascaded review, 2026-12-14. **State:** final. Passed the Step 9 light review (Cheech, thumbs-up after one revision turn, `handoffs/step9-cheech.md`). The one foundational decision is ruled by Rick: hand-written tests (Section 4).

**Where this sits.** The review's records are in this repository's gitignored `.scratch/tg-stage-1-cascade/`, which a planning session on this host can read. The author (Mr. Radio, the trust-gate builder) could not write the plan or this folder (his loader bounds him to `src/uhw_trust_gate/`), so every revision was sent to the manager as text and filed word for word under `handoffs/`. **Nothing in the plan has been changed by the review.** Planning applies the accepted revisions below, then commits.

## 1. Purpose and the plan reviewed

The plan: `src/rnd/v0.0.1/trust-gate/plans/2026.12.14-plan-stage-1-the-act-reader.md`, reviewed at `1ed664e`, then at `1516387` once planning's own note on the `folder` field (the rules-seam ruling) was committed. Rulings it rests on: the act parser's spec (with its amendment), the reader contract's spec, the rules-seam spec, and the accepted stage batch `batches/stage-1-details.md`. THE GAP named in the plan's head held throughout: no finding below asks the reader to refuse more than it can prove.

## 2. Telemetry

| | |
|---|---|
| Cast | Manager Maya; author Mr. Radio; Stage 1 (usability and reuse) Krishna; Stage 2 (viability and gaps, and Step 0) Cheech; Stage 3 (ownership and language) Sam |
| Wall clock | 16:43 to about 17:40 (system clock), Step 0 through the last re-check |
| Sections | four, the plan's own (A corpus repair, B grammars, C reader, D bar and offer), ratified by the cast without contest |
| Step 0 | failed twice (seven gaps, then ten); passed on Rick's two rulings: a second fix turn, then "start, carrying the leftovers as findings" |
| Findings classified | about 148 lines in `classifications.md` (7 merged as duplicates): 1 foundational, about 129 inconsistencies, about 15 cosmetic. Every finding had a classification before it went to the author |
| Author revisions filed | 16 files plus 2 addenda (`handoffs/*-author.md`) |
| Votes | 1 (A3-1, after three rounds): adopt Sam's text, 4 of 4 |
| Escalations to Rick | 3 decisions, all ruled: Step 0 cap (a second turn); Step 0 leftovers (carry as findings); the independent check (hand-written tests, after two timeouts and one request for more context). Questions for Rick's own click are routed through planning (Section 5) |
| Reuse lookups | ran on both builder clones' indexes; lupin's tree answered SPEND_LEDGER (no claim on lupin made); one kernel-clone lookup spent its budget at 182 of 4,432 entries and the reviewer ruled from source, saying so. No `REUSE NOT CHECKED` line was owed |
| Manager's own corrections | long forms of ruled options (routed to Rick too broadly, then too narrowly; corrected against spec Section 9 by Cheech and Sam); the status log's estimated times ran ahead of the clock (noted in `status.md`) |

## 3. Revisions, in one order

**Apply the files in this order, the order they were filed, and nothing else.** Many files touch more than one section; applying them section by section would put older text back over newer (Cheech's Step 9 light review). Within a file, apply only the rows and items it names; a later file wins wherever two differ. Each file is the author's full replacement text for what it names.

| # | File (under `handoffs/`) | Sections | What it settles |
|---|---|---|---|
| — | `reuse-outcomes-author.md` | — | **Superseded; do not apply.** Replaced by the outcome lines in files 6, 10, 16 and 18 |
| 1 | `step0-revision-author.md` | A, B, D, the stop | Step 0 gaps S0-1 to S0-7: D1 by two readers, never by hand; A6 `known` as `{ rule, ruling }`; A8 `reason` and minimums; D4's script as planning's; B6's last clause and row B9 (open decision 5); D6 kept |
| 2 | `step0-revision-2-author.md` | A, D, the stop | Step 0 re-check gaps R-1 to R-10: case names for A4 to A6; A5 seven held; the canary as a waiting row (its ruling stands); stop clauses 2, 3 and 5 |
| 3 | carried, no file: the three good cases pointing at moved cases drop `near_miss_of` and stay good (R2-1) | A | Step 0 leftover, Rick's yes |
| 4 | `A-stage1-revision-author.md` | A | A1-1 to A1-8: in-place repair keeping names; `corpus/tools/repair_folders.py`; 33 unrecoverable lines removed by name |
| 5 | `B-stage1-revision-author.md` | B | B1-1 to B1-5: B10 (an unknown word keeps its position), one option walker, `reader_tables.py` |
| 6 | `A-stage2-revision-author.md` | A, B | A2-1 to A2-5, Krishna's R1 to R4: 20 held lines enter as `opaque-unruled`; parser libraries in the repair; reasons copied from the reference; twelve outcome lines for A and B |
| 7 | `B-stage2-revision-author.md` | B | B2-1 to B2-9; B2-5 states today's behaviour with five tests |
| 8 | `A-round2-revision-author.md` | A, the stop | A2R-1, A2R-2, A3-2 to A3-6: `corpus/repair/`; names against the before-list; row A9 (Phase 1 creates `reader_tables.py`); planning reads the builder's local commit |
| 9 | `B-round2-revision-author.md` | B | BN-1 to BN-5, B3-1 to B3-7: the ruled prefix table typed into a test |
| 10 | `C-stage1-revision-author.md` | C | C1-1 to C1-8, C13 for `folder`; Section C's outcome lines |
| 11 | `A-round3-revision-author.md` | A | A3-1 (part), A3-3, A3N-1, A3N-2, A2N-1 to A2N-3 |
| 12 | `C-stage2-revision-author.md` | C | C2-1 to C2-6: C14 compound and bare redirections; variables split as bash does; the never-followed list; which commands are acts |
| 13 | `W1-W5-revision-author.md` | B, C, the stop | W-1 (stop clause 1 gains `TG-Rules-1` and `TG-Rules-4`), W-5 (B's "Provides" refreshed) |
| 14 | `B-round3-revision-author.md` | B | BR-1 to BR-5; BR-3 restores today's cluster reading (`nice -n5` read); ruled long forms as stage-batch readings |
| 15 | `D-revision-author.md` | D, the stop | D1-2 to D1-7, D2-1 to D2-3, W-2 to W-4: `corpus/tools/relabel.py`; D4 compares targets and redirects |
| 16 | `D-round2-revision-author.md` | A, D, the stop | D3-0 to D3-4: the Reviewer seat as Rick's second hand-off; a settlements file; at least one act per non-opaque case; why D6 is Rick's; row A10 (removes `programs` from `written-shell-variable-text`); stop clauses 3 and 4 |
| 17 | `C-round3-revision-author.md` | C | C3-1 to C3-4 and the depth ruling: a stack-based walk; `$'\q'` kept; the `cd` rule for branches and loops; no-file, no-environment test |
| 18 | `D-round2-addendum-author.md` | D | D1R-1 to D1R-3: helpers taken whole; the census test; the case-folder sentence dropped |
| 19 | `final-C-D-revision-author.md` | B, C, D | F1 to F6, W-5's stale rows, the no-recursion test, D3-5 |
| 20 | `final-addendum-author.md` | C, D | `relabel.py --corpus`; settlements screened; two items added to C's list of differences |
| 21 | the voted text: "Text to adopt for A3-1's two fixes", end of `A-stage3-sam.md`; its worktree rule cites row 10 of `batches/stage-1-details.md` and `triage.py:63-70` | A | A3-1, voted 4 of 4 |
| 22 | one cosmetic edit, no file: `-a` is a file test only in unary position (end of `C-stage2-cheech.md`) | C | Cheech's last note |
| 23 | `D-ruling-revision-author.md` (its first line's "about 19:20, by voice" is not the ruling's record: Rick ruled by answering the manager's question directly at about 19:26; see Section 4 and `status.md`) | D, the stop | Rick's ruling on D1-1, option 1, hand-written tests: open decision 1 ruled; D4 a regression check; new row D4a and test `TG-Parser-9`; stop clause 3 gains `TG-Parser-9` |
| 24 | `D-ruling-addendum-author.md` | D | DR-1, DR-2 and Cheech's points 3 to 6: the `git push -f` case expects `git`; every expected act records opaque, program, words, targets, redirects and folder; the cases go into the plan as a table |

### The stop, clause by clause, after all of the above

| Clause | Its final text comes from |
|---|---|
| 1 | file 13 (`TG-Rules-1`, `TG-Rules-4` added to the tests named) |
| 2 | file 2, as changed by file 8 (planning reads the builder's local commit), file 11 (a path argument for planning's check) and file 15 (part 1's label counts after D1) |
| 3 | file 16 (a settlements file the script reads), with file 19 (a "build" settlement still listed fails) and file 23 (`TG-Parser-9` passes on every hand-written case) |
| 4 | file 16 (the as-built record, the Reviewer seat on Rick's word) |
| 5 | file 2, as changed by file 8 (planning runs the clone's check) |

### By section

| Section | State | Files |
|---|---|---|
| A, the corpus repaired | closed at all three stages | 1, 2, 3, 4, 6, 8, 11, 16 (row A10), 21 |
| B, the grammars | closed at all three stages | 1, 5, 6, 7, 9, 13, 14, 19 |
| C, the reader | closed at all three stages | 10, 12, 13, 17, 19, 20, 22 |
| D, the bar and the offer | closed at all three stages; D1-1 ruled (hand-written tests) | 1, 2, 15, 16, 18, 19, 20, 23, 24 |

## 4. What the review leaves for Rick

1. **The independent check: ruled.** The build extends the reference reader, so the two-reader comparison cannot see a fault both share. Rick ruled, answering the manager's question directly with full context (about 19:26, 2026-12-14): **hand-written tests**. The comparison (D4) stays as a regression check; a table of hand-written expected results from the spec (D4a), starting with the reviewers' probe lines, is the independent check, enforced by `TG-Parser-9`. Applied by files 23 and 24. An earlier relay of the same pick from Mr. Radio's own card was not taken as the ruling: when the manager asked Rick to confirm it, he answered "neither" and asked for more context, so the question was put to him again in full. Decision row `120472f6-e551-4743-a92b-ebc668af6608`, closed.
2. **Two hand-offs the plan now names:** opening planning's session to run its check and the agreement script on the builder's local commit; and spinning up the as-built Reviewer seat.

## 5. Owed to planning

The full list, with each item's source, is `.scratch/tg-stage-1-cascade/owed-to-planning.md`. Two items need text in the plan before the builder starts:

- **P-1, the contract revision-2 row, before Phase 1's end:** `TG-Rules-1`: the builder's `contract.py` and `tests/test_contract.py` brought to revision 2: `Act.folder` added, `RuleMatch` added as the rules-seam spec's Section 12 writes it, the name `match_acts` declared with no implementation, and `build_opaque_act` given a `folder` argument defaulting to `None`. Without it Phase 1 cannot end: 3 of 9 contract tests already fail against the revision-2 contract file (Cheech, run).
- **N-4, planning's own text:** decision 1 lists six fields (now seven, with `folder`), and "What is built today" describes `contract.py` at revision 1. No author file changes either.

The rest, in short: P-1 above; P-2 and P-10 fix the reference reader's faults the review found (it is the D4 comparator); P-4 update and run the corpus check and write the agreement script; P-5 confirm A5's held lines; P-7 the ruled-table test for the reference's own prefix table; P-12 hand the kernel's blind spot for relative key-file paths to the kernel's stream; P-13 whether the group-`cd` rule should follow bash rather than spec Section 6. **For Rick's own click, through planning:** P-3 clusters ending in a value-taking option; P-6 `xargs -i`, `--replace` and `sudo`'s six value-taking long forms not in the ruled table; P-8 an unquoted expansion the reader cannot expand exactly; P-9 `builtin` as a prefix word. P-11 (deep nesting) was withdrawn.

## 6. Workflow notes (for planning-is-prompting (PiP))

- The author could write neither the plan nor the review's records; filing revisions verbatim by the manager worked but put every revision through one seat. A review whose author is a builder should say at Step 0 who edits the plan.
- Commons was not writable from the manager's seat (permission denied on lupin's `io/commons/`); `status.md` stood in for the topic posts.
- Reviewers often wrote before a revision reached them; asking each to re-check "the latest text, not the earlier rounds" stopped double work.
- The Stage 2 whole-plan read found the stop omitting the contract tests, which no section review saw.
- Routing details touching the trust gate's protected list (what makes an act opaque; which program a rule sees) was the manager's most frequent call, and twice the reviewers corrected it against the spec. Reading the ruled table before routing would have saved both.

## 7. Hand-off statement

Planning applies Section 3 in order (files 1 to 24) to the plan at `1516387`, takes up Section 5, and commits. The builder then builds from the revised plan. **The built code gets an as-built review by the SWE Reviewer** (the plan's D5, a seat that wrote none of it), comparing it with this revised plan; the seat is spun up on Rick's word.
