# Details batch · stage 5 (Kernel-5, Kernel-8 and the vetting)

**As of:** 2026-12-13 · **State:** open; 7 details (row 340 of "Outstanding actions") · **Put to Rick:** before the plan of stage 5 is submitted to the cascaded review.

**What this is.** One page of small details set without a click, confirmed by Rick in one sitting (ruling protocol, Section 5a). Nothing here touches the protected list (the tool gate's rules and decisions, the signed grants, credentials and key files, a destructive or irreversible act) or changes what its own ruling means; such a detail is a row of "Outstanding actions" and is put individually. The page is put as one question: accept all, or name the rows to put individually. Its recording sets no new details.

## The details

| # | Detail (the value) | Set by (spec and section) | Why, in one line | Source | Rick |
|---|---|---|---|---|---|
| 1 | The shim's self-test runs in `session.py` at each launch, not where the hook file is rendered (`session.py`, line 477) | stage 4's plan, requirement L9 | the function that renders the hook cannot wait for a process | the builder, `BUILD.md`, entry of 2026-12-12 13:30, "Readings for the stage batch" (added 17:10) | |
| 2 | The sentence of the unreachable setting is held twice with the same text (`caller_word.py`, line 15; the shim, line 21) | stage 4's plan, requirement L10 | the shim imports nothing of the kernel, so it keeps its own copy | the builder, `BUILD.md`, entry of 2026-12-12 13:30, "Readings for the stage batch" (added 17:10) | |
| 3 | The two document-turn tests stay in `test_outbound_testvm.py` and are not run once for each engine | stage 4's plan, requirements P5 and P7 | one engine is installed on the test VM | the builder, `BUILD.md`, entry of 2026-12-12 13:30, "Readings for the stage batch" (added 17:10) | |
| 4 | The host guard compares rows and stray files against an empty baseline, so a row open before the test in a registry the test later registers reads as left by the test | stage 4's plan, requirement P6 | errs toward reporting | the builder, `BUILD.md`, entry of 2026-12-12 13:30, "Readings for the stage batch" (added 17:10) | |
| 5 | The host guard applies to every test VM test of every stage, not only stage 4's | stage 4's plan, requirement P6 | wider than asked; it found a row left `dismissing` | the builder, `BUILD.md`, entry of 2026-12-12 13:30, "Readings for the stage batch" (added 17:10) | |
| 6 | The read of the shim's kept lines at a start lives in `main` (`__main__.py`, line 608), not in the function that serves the kernel | stage 4's plan, requirement M8 | still before the control API serves | the builder, `BUILD.md`, entry of 2026-12-12 13:30, "Readings for the stage batch" (added 17:10) | |
| 7 | A stop of the kernel that meets a dismissal under way finishes the row as `closed`, and does not leave `dismissing` for the next start to settle | the Phase 1 spec's amendment of 2026-12-06 (rows 251, 259 and 260) | the registry then matches the log; a repaired bug of hers | the builder, `BUILD.md`, entry of 2026-12-12 13:30, "Readings for the stage batch" (added 17:10) | |
