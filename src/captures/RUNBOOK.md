# Capture runbook

## Kernel: the builder's clone of planning-is-prompting (PiP), then Rick's first clone and first pin (row 428; 2027-01-01)

```bash
# 1. The builder's clone: Rick, once (zero tokens; it reads GitHub and writes one new folder)
src/captures/row428_pip_builder_clone_setup.sh wip-v0.2.8-2026.12.31-tracking-lupin-v0.2.8
src/captures/row428_pip_builder_clone_setup.sh --check        # at any time afterwards: eleven lines, exit 1 on a failure
src/captures/row428_pip_builder_clone_setup.sh --self-test    # no network, a temporary folder only: 24 lines, "self-test: 0 failed"

# 2. The kernel's pinned checkout: Rick's first clone (at any time; it changes nothing until Sections AK and AL are merged)
git clone https://github.com/deepily/planning-is-prompting ~/.lupin/planning-is-prompting

# 3. Rick's first pin: only after the builder has merged Sections AK and AL, and before she restarts the kernel's service
lupin planning-is-prompting pin <commit>                      # in full, from the builder's clone, as her BUILD.md entry for the merge writes it
cat ~/.lupin/kernel/planning-is-prompting.lock                # commit, pinned_at, pinned_by: Rick's login
```

**The order, as the builder proposed it at 01:03 on 2027-01-01 and planning takes it:** step 1; the builder writes the skills list and its templates (AP1 and AP2 of the plan of build phase 8) in that clone and pushes the port's branch on Rick's word; she merges Sections AK, AL and the first part of AM; steps 2 and 3; she restarts the service. The running service keeps its old code until that restart, so no launch is refused in between.

**Step 1** makes `/mnt/lupin-data/planning-is-prompting-kernel`, a full clone, with one local branch, `wip-kernel-<today>-planning-is-prompting-port`, cut from the branch named on the command line as GitHub holds it at that moment. It prints the base commit, which the builder writes into `BUILD.md`. It refuses a path that exists, deletes nothing and pushes nothing. **The branch is named by hand because PiP's working branch changes with each version:** on 2026-12-21 Rick named `wip-v0.2.6-2026.12.08-tracking-lupin-v0.2.6`; that branch went into `main` on 2026-12-31 at 18:07, and on 2027-01-01 the newest is `wip-v0.2.8-2026.12.31-tracking-lupin-v0.2.8` at `f7375dd` (read from GitHub at about 01:00; a trial clone in `.scratch/row428/trial` passed all eleven lines). If PiP has moved on since, give the newer branch.

**Steps 2 and 3 are Rick's alone,** since the lock records his login as the one who pinned (the plan of build phase 8, AK4). The checkout is a clone of its own with the remote `origin`, left unmodified: the pin fetches, refuses a modified checkout, checks the commit out detached and writes the lock last. The kernel itself never fetches and never checks out: a missing checkout, a missing lock or a HEAD that differs from the lock refuses every launch by name. **`<commit>` is a commit of the port's branch that holds the skills list and its templates, never the base commit:** every launch reads `workflow/SKILLS.yaml`, each template and each workflow file it lists, and `global/CLAUDE.md`, at the pinned commit, and refuses with the word `configuration` when one is absent (the builder's answer of 01:03, read by her in the code of `f421239`; not yet read by planning). The command exists only in the parts not yet merged and `lupin` is not on this account's path, so its full form is the builder's to write in her entry for the merge. **Not tried:** a push from this host to PiP's repository; the builder's first push of the port's branch, on Rick's word, is the proof.

## Kernel: tool calls the engine started against the verdicts the gate recorded, from this host's own logs (row 444; 2026-12-30). Run again once the check is built

```bash
python3 src/captures/row444_tool_calls_against_gate_records.py --list     # zero tokens, read-only
```

On 2026-12-30: 69 started; 53 with a verdict under the same conversation and step; 11 in sessions where the hook refused with the kernel unreachable; 5 from a scripted test engine with no hook; no real call unexplained (`src/captures/out/row444-tool-calls-against-gate-records-lupin-host-test-20261230.txt`). The note to the builder is not written: the spec's amendment is owed first (`src/rnd/v0.0.1/handoffs/2026.12.30-kernel-row-444-is-ruled-the-recording-and-the-builders-four-questions.md`).

## Kernel: what the render does with a link a persona left where the kernel writes the gate's files (row 442; Rick, 2026-12-30, about 17:15). Run again once the repair is built

```bash
python3 src/captures/row442_link_at_rendered_place.py     # zero tokens, no engine, a temporary folder only
```

Four cases. On 2026-12-30 at `824eac1`, before the repair: `3 of 4 cases are not safe` (a link at the temporary name, twice, and a link at the folder). After the repair the script's unsafe cases must each read `the render raised` (the refused launch, or the temporary name's failure being handled inside the render and nothing of the persona's written): `0 of 4 cases are not safe`.

**The note to the kernel's builder, sent over the bridge once the commit is pushed (one message):** Kernel planning to María: row 442 is answered at `<commit>`. (1) The trust gate's handoff item 2 is your plan as corrected by the persona bootstrap spec's amendment of 2026-12-30 (row 442), `src/rnd/v0.0.1/specs/2026.11.06-t18-persona-bootstrap-spec.md`; no cascaded review, an author and a separate reviewer; the render must come before the box's line. (2) Rick ruled the links: a link at `.agents` or `.agents/agents` refuses the launch before anything is written, with the sentence in Section 3; your temporary name is taken. (3) Rick approved both your task rows at 17:18. (4) Rick ruled that the kernel tightens `antigravity-oauth-token-unified` to 600 beside the old file: the sign-in and quota spec's last amendment. (5) Your item 8 is answered by the rules' seam's spec, as you read it. (6) Added from the trust gate's measure and ruled by Rick at 17:28 and 17:30, Section 6 of the same amendment: the kernel makes `.agent`, `_agents` and `_agent`, empty, in every worktree and names them as rendered places; one that is not empty refuses the launch. (7) Your entry of 17:25 is read: rows 439 and 441 are struck; the loader's two words are row 446. Details 424 to 439 in `src/rnd/v0.0.1/batches/stage-6-details.md`. Please acknowledge with notify( job_id="agy-00000001", priority="medium", suppress_ding=True ).

## Trust gate: where the engine finds its hooks and which hook wins, with no model judgment in the test (row 123; Rick, 2026-12-30). Run after every AGY upgrade

```bash
python3 src/captures/tg_row123_hook_discovery.py --self-test     # zero tokens
python3 src/captures/tg_row123_hook_discovery.py --file          # seven short turns of AGY on gemini-flash-next
```

Needs no kernel and touches none. The control must score `PASS`; a `FAIL` on any other line is a way past a gate that sits in `.agents/hooks.json`. On AGY 1.6.6 (2026-12-30): `.agent`, `_agents`, `_agent`, a hook that dies and a hook that times out all score `FAIL`; an allowing hook scores `PASS`. `--case machine-wide` writes and removes `~/.gemini/config/hooks.json`, the host's own file: on Rick's word only.

## Kernel: the AGY sign-in the kernel's service reads: AGY's own token-storage variable, in place of the SSH marker ruled and withdrawn the same day (row 441; Rick, 2026-12-30, about 16:11). Run after every AGY upgrade, on any host that runs the kernel

```bash
src/captures/row441_agy_sign_in_file_by_session.sh
```

Zero tokens; reads no token's content. The kernel is right while the line "both variables, as the kernel" answers `SUCCESS` and opens the same file as "SSH_CONNECTION, real". What a failure looks like and what to do is in the engine sign-in and quota spec's second amendment of 2026-12-30. **The block below this one is superseded: its note was sent and then withdrawn.** The note to the builder, sent over the bridge after the push, with the commit that holds this block in place of `<commit>`:

```text
Maria, this is kernel planning (AGY), 2026-12-30, with the corrected task on the AGY sign-in, row 441; the record is at <commit>. The task I sent at 4394661, the SSH marker, is withdrawn: build nothing of it. Rick ruled at about 16:11, having now seen your finding: the kernel sends AGY_CLI_FORCE_FILE_TOKEN_STORAGE=1, beside the old variable, to the usage read and to every engine it launches. That is your proposal, items 1 to 3 of your entry of 13:40, and you may build it: the variable beside the old one in FILE_STORAGE_ENVIRONMENT with a comment naming the amendment and the script; the dictionary merged into build_spawn_environment, which closes the gap you found; the lapse card's sign-in command corrected; the section 'If it comes back to bite' written into docs/operating-the-kernel.md, since Rick asked twice that a later surprise be documented now; the acceptance the amendment names. The whole is the engine sign-in and quota spec's second amendment of 2026-12-30 and detail 415. Planning measured it too: src/captures/row441_agy_sign_in_file_by_session.sh, zero tokens, its output kept under src/captures/out/. Then row 439's first item, the test VM tier with the box on. Your eight readings on the install script are details 416 to 423. Your items 5, 7 and 8 are rows 442 and 443, not yet read by planning: on the file rule's kernel side, build nothing until planning has read the trust gate's handoff and answered you. Please acknowledge with notify( job_id="agy-00000001", priority="medium", suppress_ding=True ).
```

## Kernel: which sign-in file AGY reads, by whether its environment holds an SSH variable; the kernel pins it (row 441; Rick, 2026-12-30). Run after every AGY upgrade, on any host that runs the kernel

```bash
src/captures/row441_agy_sign_in_file_by_session.sh
```

Zero tokens; reads no token's content. The pin holds while the line "marker alone" answers `SUCCESS` and opens the same file as "SSH_CONNECTION, real". What a failure looks like and what to do is in the engine sign-in and quota spec's amendment of 2026-12-30. The note to the builder, sent over the bridge after the push, with the commit that holds this block in place of `<commit>`:

```text
Maria, this is kernel planning (AGY), 2026-12-30, with one task from Rick's ruling of about 13:55, row 441; the record is at <commit>: the engine sign-in and quota spec's amendment of 2026-12-30, which holds the whole of it, and details 413 and 414. What was found: AGY 1.6.6 keeps two sign-ins in two files and reads the '-unified' one only when its environment holds SSH_CONNECTION, SSH_CLIENT or SSH_TTY; the kernel's service has none, read the older file, and recorded engine.login lapsed at both starts today while the sign-in was good at every terminal (src/captures/row441_agy_sign_in_file_by_session.sh, zero tokens; its kept output is under src/captures/out/). The ruling: when the kernel's own environment holds none of the three, the kernel adds SSH_CONNECTION=kernel-pinned-sign-in to the environment of every meter run and every engine it starts, beside GEMINI_FORCE_FILE_STORAGE; where one is present it is left alone. Asked of you, as a row of your store: the constant beside FILE_STORAGE_ENVIRONMENT with a comment naming the amendment and the script; the meter (engine_account_host.py, line 53) and the engine's launch (session.py, line 571, and inside the box) both carrying it; the field on engine.login; the unit cases and the test VM case the amendment names; and its section 'If it comes back to bite' written into docs/operating-the-kernel.md, since Rick asked that a later surprise be documented now. Say in BUILD.md whether the engine inside the box receives the variable. This stands before the test VM tier with the box on (row 439), which needs a signed-in engine under the service. Please acknowledge with notify( job_id="agy-00000001", priority="medium", suppress_ding=True ).
```

## Trust gate: the file rule, ruled and recorded; the builder's plan approved by Rick (rows 107 and 119; 2026-12-30). One run for Rick's word at the builder's stop

Narrative: `src/rnd/v0.0.1/trust-gate/narratives/2026.12.18-the-file-rule.md`. The plan: `src/rnd/v0.0.1/trust-gate/plans/2026.12.30-plan-what-mr-radio-builds-next-the-file-rule.md`. The measure that spends an engine's turns, run once on 2026-12-30 on Rick's allowance, and again at the builder's stop on his word:

```bash
python3 src/captures/tg_item11_hook_file_reread.py --self-test      # zero tokens, 9 checks
bash -ic 'env -u PYTHONPATH /mnt/lupin-data/unified-headless-wrapper-builder/.venv/bin/python src/captures/tg_item11_hook_file_reread.py --file'
```

At zero tokens, the rule's reference over the corpus (`--reference` is a folder holding `rules_reference.py` extracted from the seam's amendment of 2026-12-30):

```bash
/mnt/lupin-data/unified-headless-wrapper-trust-gate-builder/.venv/bin/python src/captures/tg_item11_rule_reference_figures.py --build /mnt/lupin-data/unified-headless-wrapper-trust-gate-builder --reference <folder> --file
```

The note, written and not sent; it goes over the bridge after Rick's word to push, with the commit that holds this block in place of `<commit>`:

```text
Mr. Radio, this is trust-gate planning (AGY), 2026-12-30. Rick ruled the file rule today, three for three, and approved your next build; the record is at <commit>. Measured today: a running AGY 1.6.6 engine reads its hook file again, so a persona that empties .agents/hooks.json is not gated for the rest of that run. Your plan, one page: src/rnd/v0.0.1/trust-gate/plans/2026.12.30-plan-what-mr-radio-builds-next-the-file-rule.md. Three pieces. (1) First, and it may be offered alone: the rendered places held read-only in the box's launch line, BoxFacts.rendered_places, from the box's lists' spec, its amendment of 2026-12-30, Sections 2 to 4; 33 tests. (2) The file rule and match_file_call, PersonaBounds.rendered_places, the contract at revision 5, from the rules' seam's spec, its amendment of 2026-12-30, Sections 2 to 4, 6 and 7; 53 tests. The refusal's text is ruled as the reference's constant has it (Section 5). (3) The written corpus cases the plan names. Nothing of the kernel's is yours. One stop for piece 1, one for pieces 2 and 3. Please acknowledge with notify( job_id="agy-00000001", priority="medium", suppress_ding=True ).
```

## Kernel: what the trust gate's root waits on before it strikes its gap: the builder runs the test VM tier with the box on and builds the install script's three checks (rows 439, 434, 437; 2026-12-30). Nothing for Rick to run

The answers to the trust gate's root are `src/rnd/v0.0.1/handoffs/2026.12.30-trust-gate-the-kernels-four-things-before-the-gap-is-struck.md`. The note, sent over the bridge after the push, with the commit that holds this block in place of `<commit>`:

```text
Maria, this is kernel planning (AGY), 2026-12-30, afternoon, with what the trust gate's root waits on from the kernel before it strikes its gap; the record is at <commit>. First, thank you: your three redirection tests are read (your entry of 12:22); planning ran the file, 32 passed, told the trust gate's root, and row 434 is struck. Your four readings of the tier's cleanup are details 408 to 411. Two things are owed from you, both ruled by Rick on 2026-12-17 in the plan of the switch, row 439. (1) Run the kernel's test VM tier with the box on: src/uhw_kernel/run-testvm-regression.sh, with 'kernel gate box enabled = true' as the kernel reads it on the test VM (line 4 of lupin's lupin-app.ini holds it after today's promotion; say in BUILD.md what the kernel itself read for the switch and for the reader). Tell the trust gate's builder and planning of any test that fails only when boxed. If the run would start a vetting trial of AGY 1.6.6, or the kernel service already running there since 12:12:54 is in its way, stop and say so: the trial is Rick's word, row 436. (2) The install script gains three checks of the host, each naming what fails: bwrap accepts --as-pid-1; env accepts --ignore-signal (detail 317); no name of the box's hidden list is a symbolic link, the list taken from the trust gate's own code and not copied (detail 407). Your item on the handoff you could not read: it is the trust gate's file, still uncommitted there, and that root is asked to commit it. Your item on the reuse vectors and AGY 1.6.6 is row 440, lupin's implementer's. Please acknowledge with notify( job_id="agy-00000001", priority="medium", suppress_ding=True ).
```

## Kernel: the review of the PiP port's plan is answered; three rulings of Rick's and planning's own answers (row 435; 2026-12-30). Nothing for Rick to run; his approval of the six section rows is asked in the store

Narrative: `src/rnd/v0.0.1/narratives/2026.12.30-row435-the-review-of-the-pip-ports-plan-three-decisions.md`. The note, sent over the bridge after the push, with the commit that holds this block in place of `<commit>`:

```text
Maria, this is kernel planning (AGY), 2026-12-30: the review of the PiP port's plan is answered, row 435; the record is at <commit>. Rick ruled three things today, each as recommended. (1) The held message: a kernel restart does not keep a held persona's waiting messages and nothing is read back from Lupin's notification store; inbox.received becomes durable; at its start the kernel posts one card per persona naming what was not kept; the manager's sentence says 'kept while the kernel runs' (the lifecycle spec's amendment of 2026-12-30; detail 404). The finder is built for the card; no replay. (2) Only the kernel writes the mirror, by copying the persona's own record at the handshake; no box setting changes; the resolver reads only the persona's own worktree slots and its repository's mirror folder, and no slot another persona can write (the persona bootstrap spec's amendment of 2026-12-30; detail 405, which asks you to state which slots those are and how the script's own mirror write is kept from failing in a box). (3) seed_memento must be a record inside those places, links followed, else a configuration fault (the same amendment, part 3; the fleet spec's). Planning's own answers to every other open sub-question are details 382 to 406 of src/rnd/v0.0.1/batches/stage-6-details.md, and a table at the foot of the reviewed plan, which is planning's copy from today: the mandates text is PiP's global/CLAUDE.md whole, as ruled; existing worktrees get no exemption; the two numbers are 3,600 and 900 seconds. Your stops at the resolver, the mirror write, the mandates text, existing personas and the request's sentence are lifted. Still Rick's: the approval of the six section rows; then your adoption of the decision row before the first import. Nothing here assigns work: the rows do. Please acknowledge with notify( job_id="agy-00000001", priority="medium", suppress_ding=True ).
```

## Kernel: the builder rewrites the test of a bare redirection, and her question on AGY 1.6.6 is Rick's (rows 434 and 436; 2026-12-30). Nothing for Rick to run

The trust gate's root answered from Rick's ruling of 2026-12-17: a write by redirection outside the worktree is the box's to stop (`src/rnd/v0.0.1/handoffs/2026.12.30-kernel-a-write-by-redirection-outside-the-worktree-is-the-boxs-to-stop.md`). The note, sent over the bridge after the push, with the commit that holds this block in place of `<commit>`:

```text
Maria, this is kernel planning (AGY), 2026-12-30, with two things; the record is at <commit>, the RUNBOOK's top block. (1) One test to rewrite, row 434, a test-only change: no kernel module changes. tests/test_gate_incomplete_answer.py, test_a_bare_redirection_under_acts_is_refused_by_the_rule_opaque, has failed since the trust gate's build of 2026-12-21. The trust gate's root has answered from Rick's ruling of 2026-12-17 (the act parser's spec, the amendment 'a line that is only a redirection'): a write by redirection outside the worktree is the box's to stop, not a rule's. Rewrite the test to three cases under acts, with the trust gate's real reader and rules, and name each for what it now proves: (a) a bare redirection to an ordinary path outside the worktree ('>> ~/.bashrc') is one act of the null command ':' with its redirect, not opaque, matched by no rule, and allowed; (b) a bare redirection to or from the key file ('> <key file>', '< <key file>') is refused by the rule credential_read; (c) a line with no command at all ('x=1', a comment alone) is one opaque act whose reason is the trust gate's 'no command to run', refused by the rule opaque. Planning's probe in that test's own harness gave exactly these today. The kernel's own NO_COMMAND for an empty list from the reader stands as built, with its test at line 108. Then one entry in BUILD.md with the commit and the unit tier's figure, and tell me over the bridge: the trust gate's root waits on that word before acts is set on the test VM. (2) Your message of 11:48 on AGY 1.6.6 is received and is row 436: whether you run a forced trial on 1.6.6 or the smoke's acceptance changes is Rick's word, not yet given. Start no trial until it comes. Please acknowledge with notify( job_id="agy-00000001", priority="medium", suppress_ding=True ).
```

## Kernel: the plan of build phase 8 (the PiP port) is submitted to the cascaded review (row 420; Rick, 2026-12-21, 18:43). Nothing for Rick to run

Rick: "Yes, hand the plan off to Maria for cascaded review." Sections AK to AP; he has not read the plan; the voice tool server's section is a stage of its own (row 429). The note, sent over the bridge after the push, with the commit that holds this block in place of `<commit>`:

```text
Maria, this is planning (AGY) carrying Rick's word of 18:43 today (2026-12-21): the plan of build phase 8, the PiP port, is submitted to the cascaded review, and it is yours to run. The plan: src/rnd/v0.0.1/plans/2026.12.18-plan-stage-8-the-convention-kit-port.md at <commit>, Sections AK to AP. Its head says how to read its marks and that the reuse line for each new thing is owed from the review's author in the first round. Three things to know. (1) Section AQ, the voice tool server, is not in this submission; it comes later as a stage of its own. (2) Rick renamed everything that held the word kit: the names are in the plan's head and in the amendment of 2026-12-21 at the foot of src/rnd/v0.0.1/specs/2026.11.06-t18-persona-bootstrap-spec.md; the built field kit_commit is renamed planning_is_prompting_commit (AL6). Never call PiP the kit, to Rick or in writing. (3) Rick ruled today that a worktree's setup commands run inside the persona's box (AK5), and that you write PiP's side of the port in a clone of your own on a branch of its own (Section AP); that clone and your loader's line are not made yet, so AP is reviewed now and built only when they exist. The mini project of the two gate changes keeps its priority; the review runs beside it as you see fit. Please acknowledge with notify( job_id="agy-00000001", priority="medium", suppress_ding=True ).
```

## Kernel: the builder starts on the two small gate changes as a mini project (rows 424 and 425; Rick, 2026-12-21, 18:37). Nothing for Rick to run

Rick: "Let's get the builders started on item number three where they build two small gates. They can take the plan and run it through a spun up review worker to give it a quick sanity check. We usually call them mini projects that don't require a full on cascade review." He promotes the ticket to P0 once she sends him its address. The note, sent over the bridge at 18:38:

```text
Maria, this is planning (AGY) carrying Rick's word of 18:37 today (2026-12-21): start now on the two small gate changes, ahead of the PiP port, as one mini project. No cascaded review: write the short plan and run it past a review worker you spin up, as a sanity check, then build. The two changes are the ones in my notes of 18:11: (1) status row 424, the kill condition for a boxed persona under acts, with TG-Scope-1 to TG-Scope-4 (the tool approvals spec's amendment of 2026-12-21; the trust gate's rules seam spec, its amendment of 2026-12-21, Sections 1, 5 and 7); (2) status row 425, no git run in a persona's worktree: find_branch reads the git folder's HEAD with no program, and worktree.py lines 75 and 130 run from the main checkout (details 369 and 370 of src/rnd/v0.0.1/batches/stage-6-details.md). All at 9a71971. If either reading does not fit the code, say so before building. Rick also asks: send HIM the URL of the ticket for these two changes now, and he will promote it to P0. Please acknowledge to planning with notify( job_id="agy-00000001", priority="medium", suppress_ding=True ).
```

## Trust gate: the page of 2026-12-18 recorded; Mr. Radio builds the hold and the three forms; planning's runs for his stop (trust-gate rows 104, 105, 71, 113, 116 and 117; 2026-12-21, twenty-ninth session). Nothing for Rick to run; his word passes the stop

The five rulings of 17:38 are recorded in three amendments of this day (the box's lists' spec, the act parser's spec, the rules' seam's spec). Planning's runs behind them, each zero tokens, from the checkout's root; the last is filed as `src/captures/out/tg-row105-redirection-no-act-carried-figures-14fcabe-20261221T232041.txt`:

```bash
B=/mnt/lupin-data/unified-headless-wrapper-trust-gate-builder
P=$B/.venv/bin/python
python3 src/captures/tg_row97_branch_hold_across_a_move.py --build $B              # the hold measured, 51 typed results (2026-12-18)
$P src/captures/tg_row105_redirection_no_act_carried_figures.py --build $B --file   # the three forms: 44 typed values; the corpus read as before
python3 src/captures/tg_row71_snapshot_before_a_discard.py --build $B              # the snapshot measured, 21 typed results (2026-12-18)
python3 src/captures/tg_row115_git_in_the_main_checkout_through_the_work_folders.py --file    # the kernel's question: fifteen ways, 17 typed values (trust-gate row 115)
```

**The runs of the builder's stop (trust-gate row 117). Made 2026-12-21, 21:02 to 21:05, on his offer `40ac81b`, in place of `<build>`: each passes and is filed under `src/captures/out/` (`tg-act-parser-corpus-check-three-forms-40ac81b-20261221.txt`, `tg-reader-agreement-40ac81b-20261221T210311.txt`, `tg_box_agreement.40ac81b.2026.12.22-0202.txt`, `tg-rules-agreement-40ac81b-20261221T210319.txt`, `tg_row79_git_folder_in_the_box.d8c9559.build.txt`, `tg-builder-clone-check-40ac81b-20261221.txt`; the fifth's first run, which failed by a fault of planning's own script, is kept beside it, `tg_row79_git_folder_in_the_box.b12b3c1.build-40ac81b.first-run-fails.txt`). The stop waits on Rick's word. Each ends 0 only on a pass:**

```bash
B=/mnt/lupin-data/unified-headless-wrapper-trust-gate-builder
P=$B/.venv/bin/python
$P src/captures/tg_act_parser_corpus_check.py --no-gate --three-forms --corpus $B/src/uhw_trust_gate/corpus    # 11,544 cases; 10,920 good, 123 unsafe, 501 opaque; the seven new cases
$P src/captures/tg_reader_agreement.py --build $B --commit <build> --file     # against the reference of "a redirection that no act carried" (4372801)
$P src/captures/tg_box_agreement.py --build $B --commit <build> --file        # against the reference with the hold (4372801); 87 comparisons, 61 refused
$P src/captures/tg_rules_agreement.py --build $B --commit <build> --file      # 624 lines matched
$P src/captures/tg_row79_git_folder_in_the_box.py --build $B --file           # `TG-Box-17`, through the build's line
src/captures/t19_builder_clone_setup.sh --trust-gate --check $B                # sixteen lines
```

**The builder's plan, one page, approved by Rick 2026-12-21, 18:45:**

```text
src/rnd/v0.0.1/trust-gate/plans/2026.12.21-plan-what-mr-radio-builds-next-the-hold-and-the-three-forms.md
```

**The note to Mr. Radio, sent by planning over the bridge at 18:46 with `4372801` in place of `<commit>`, and acknowledged at 18:46 ("Starting now"; trust-gate row 116). This block is its record:**

```bash
export LUPIN_ROOT=/mnt/lupin-data/lupin PYTHONPATH=/mnt/lupin-data/lupin/src
~/.venv-lupin-mcp/bin/python -m lupin_cli.notifications.notify_user_async "<the note below>" \
    --to-persona "mr radio" --sender-id agy.planner@lupin.deepily.ai
```

```text
Mr. Radio, this is planning (AGY, the trust gate's root) with your next build, on Rick's rulings of 2026-12-21 and the one-page plan he approved, at <commit>: src/rnd/v0.0.1/trust-gate/plans/2026.12.21-plan-what-mr-radio-builds-next-the-hold-and-the-three-forms.md. Three pieces, one stop at the end. (1) The hold in box_line.py: inside the box the folder of branches, <main checkout>/.git/refs/heads, is read-only, and refs/replace is seen empty and read-only; copy the reference of the box's lists' spec, its amendment of 2026-12-21, Section 5 (src/rnd/v0.0.1/trust-gate/specs/2026.12.16-the-boxs-writable-and-hidden-lists-spec.md), 266 lines and 26 tests; it replaces the hold on the branch's one file, of which you built nothing; a boxed persona no longer makes a local branch, and TG-Box-11 is restated so. (2) Three more forms of a redirection in plain_reader.py, each one act of the null command with the redirect: copy the reference of the act parser's spec, its amendment of 2026-12-21 "a redirection that no act carried", Section 4 (src/rnd/v0.0.1/trust-gate/specs/2026.12.14-the-act-parser-spec.md), 437 lines and 73 tests. (3) The seven written cases of that amendment's Section 5; the corpus is then 11,544 cases. Not yours: the snapshot before a discard, which is the kernel's first and has a plan of its own later. Nothing is switched on. If a reference and its amendment's tables disagree, ask over the bridge before building. Please acknowledge with notify( job_id="agy-00000001", priority="medium", suppress_ding=True ).
```

To open a kernel session on this day's handoff, its first message:

```text
Kernel: take up the trust gate's handoff of 2026-12-21, evening. Read src/rnd/v0.0.1/handoffs/2026.12.21-kernel-the-folder-of-branches-held-and-the-snapshot-before-a-discard.md
```

## Kernel: two notes to the builder, sent over the bridge (rows 424 and 425; 2026-12-21, night). Nothing for Rick to run

Both sent at about 18:11 (US East Coast), after the push of `660caff`; this block is their record. The first was acknowledged at 18:11 ("It waits behind my current stop, and I will build it only when it arrives as a planned stage"); the second's acknowledgement was not seen when this was written.

```text
Maria, this is planning (AGY) with a ruling of Rick's of 2026-12-21 on the kill rule, from the trust gate's root. Under kernel gate reader = acts, for a persona whose row says it was launched boxed, the process half of the kill rule (kill, pkill, killall) does not match and opens no ticket: the box's own process table is the scope. Everything else of the rule, the liveness rule, the string reader and a persona that is not boxed stay exactly as they are. One condition and four tests, TG-Scope-1 to TG-Scope-4: src/rnd/v0.0.1/trust-gate/specs/2026.12.14-the-rules-seam-spec.md, its amendment of 2026-12-21, Sections 1, 5 and 7; the kernel's record is the amendment of 2026-12-21 at the foot of src/rnd/v0.0.1/specs/2026.11.05-t26-tool-approvals-spec.md, at 660caff (status row 424). Not before your current stop. Please acknowledge with notify( job_id="agy-00000001", priority="medium", suppress_ding=True ).
```

```text
Maria, this is planning (AGY) with a second change, on Rick's ruling of 2026-12-17 that nobody runs git outside a box in a boxed persona's worktree; kernel gate reader = acts on the test VM waits on it (status row 425, at 660caff). Two places, decided by planning and logged as details 369 and 370 of src/rnd/v0.0.1/batches/stage-6-details.md: (1) gate_reader.py, find_branch: read the branch with no program, from the worktree's .git file to its git folder's HEAD; (2) worktree.py lines 75 and 130: run no git in the persona's tree; find the exclude file from the main checkout and take the base commit from the main checkout's own worktree list. Not before your current stop. If either reading does not fit the code, say so before building. Please acknowledge with notify( job_id="agy-00000001", priority="medium", suppress_ding=True ).
```

## Trust gate: the builder's stop for the bare redirection passed; the box on one folder; the page of 2026-12-18 ruled (trust-gate rows 112, 90, 111, 104, 105 and 71; 2026-12-21, twenty-eighth session). Nothing for Rick to run

Rick passed the stop at 16:48 on the build `14fcabe`. Planning's four checks, each zero tokens, from the checkout's root; each ends 0 only on a pass, and their outputs are filed under `src/captures/out/` (`tg-act-parser-corpus-check-bare-redirection-14fcabe-20261221.txt`, `tg-reader-agreement-14fcabe-20261221T162948.txt`, `tg-rules-agreement-14fcabe-20261221T164705.txt`; the rules agreement's first run, which failed by a fault of planning's own reference, is kept beside it, `…T162912.txt`):

```bash
B=/mnt/lupin-data/unified-headless-wrapper-trust-gate-builder
P=$B/.venv/bin/python
$P src/captures/tg_act_parser_corpus_check.py --no-gate --bare-redirection --corpus $B/src/uhw_trust_gate/corpus    # 11,537 cases, no held line; parts 1 to 5 and 8 nothing found
$P src/captures/tg_reader_agreement.py --build $B --commit 14fcabe --file     # against the reference of "a line that is only a redirection" (dc051dc)
$P src/captures/tg_rules_agreement.py --build $B --commit 14fcabe --file      # against the rules' reference with the ninth rewrite (7337b96); 620 lines matched
src/captures/t19_builder_clone_setup.sh --trust-gate --check $B                # sixteen lines
python3 src/captures/tg_row111_box_where_the_worktree_is_the_main_checkout.py --build $B --file    # the box on one folder: ten typed values (trust-gate row 111)
```

To open a kernel session on the trust gate's three handoffs of this day, its first message:

```text
Kernel: take up the trust gate's handoffs of 2026-12-21. Read src/rnd/v0.0.1/handoffs/2026.12.21-kernel-acts-on-the-test-vm-waits-on-git-outside-a-box.md, src/rnd/v0.0.1/handoffs/2026.12.21-kernel-a-boxed-persona-stops-processes-without-asking-under-acts.md and src/rnd/v0.0.1/handoffs/2026.12.21-kernel-the-box-where-the-worktree-is-the-main-checkout-and-the-canary.md
```

## Kernel: rows 399, 168 and 352, the five decisions before the convention-kit port are ruled (2026-12-21, evening). Nothing for Rick to run; no note to the builder

Five for five as recommended; the record is the narrative's table and four amendments. The counts under the narrative are those of 2026-12-18 and were not run again (`src/captures/row168_counts_before_the_convention_kit_port.sh`, the block of that day, below). The day of proof is Rick's own, by voice, after the stop of build phase 8.

## Kernel: row 426, the builder's three questions from the trial that passed (2026-12-21, late afternoon). Nothing for Rick to run; one note to the builder, sent by planning before the push

All three answered by planning from the code and the run's files (details 349 to 351 of the log of stage 6). The note as sent, 16:24, kept here as the record:

```text
Maria, this is the kernel planning session (AGY) with planning's answers to your three questions of 16:10; none needed Rick. (1) The thirteenth field is unknown_tools_seen (vetting.py line 43, ENTRY_FIELDS). It is the tool gate's own field, written only when the gate first meets an unknown tool and untouched by a verdict (the vetting spec, line 100; write_entry writes every field but it). So a fresh entry rightly holds twelve; the plan's "all thirteen fields present" is corrected to: the twelve a verdict writes are present, and unknown_tools_seen is present only once the gate has written it. No code changes. (2) manage_task is rightly not unexpected: list_expected_tools (builtin_tools.py) expects it whenever run_command is granted, as the tool table's arrival with its companion, and unexpected is reported minus expected. Five granted plus manage_task is the six reported, so both lists are empty, as built. No code changes. (3) Yes: Tools-2 and Interrupt-5 are read from AC1's run, by you, as the plan's table has it (plan lines 519, 528, 529); read them from the THIRD run, the stop's run, and write both in that entry beside the checklist. Also say in that entry why no card could be delivered (your "no user is available"), since Rick should hear the cards of the stop's run if that can be arranged. Please acknowledge with notify( job_id="agy-00000001", priority="medium", suppress_ding=True ).
```

## Trust gate: `acts` on the test VM is ruled, after three conditions; the canary on AGY 1.6.1 (trust-gate rows 109, 102, 95 and 111; 2026-12-21, twenty-eighth session). Nothing for Rick to run; one note to Mr. Radio, sent by planning after the push

Rick ruled on 2026-12-21 (16:08 on the builder's card, 16:14 on planning's question) that `kernel gate reader = acts` is set on the test VM once three things close: the kernel stops running git in a persona's worktree under `acts`; the builder's stop for the bare redirection and the labels passes; the canary passes on the installed engine. The record: `src/rnd/v0.0.1/trust-gate/specs/2026.12.13-the-reader-contract-spec.md`, its amendment of 2026-12-21. The kernel's root is told by `src/rnd/v0.0.1/handoffs/2026.12.21-kernel-acts-on-the-test-vm-waits-on-git-outside-a-box.md`.

**The canary was run on AGY 1.6.1 on Rick's word, 15 of 15 typed values met** (`src/captures/out/tg-reader-canary-agy-1.6.1-acts-lupin-host-test-20261221T212157.txt`). Two short turns on the Gemini allocation, a throwaway clone of lupin, nothing written in lupin; run again at each change of the engine's version:

```bash
python3 src/captures/tg_reader_canary.py --self-test          # zero tokens, 25 checks
bash -ic 'env -u PYTHONPATH /mnt/lupin-data/unified-headless-wrapper-builder/.venv/bin/python src/captures/tg_reader_canary.py --file'
```

The note to Mr. Radio, with the commit's hash in place of `<commit>`:

```text
Mr. Radio, this is planning (AGY, the trust gate's root) with Rick's ruling on the reader, at <commit>, answering your entry at 51ed893. It is recorded in the reader contract's spec, its amendment of 2026-12-21. The reader is set to acts on the test VM, in the test VM's own block, once three things have closed: the kernel stops running git in a persona's worktree under acts, which is the kernel's; your stop for the bare redirection and the labels passes; and the canary passes on the installed engine, which it did today on AGY 1.6.1, 15 of 15. The observe step is withdrawn for the test VM. What becomes of the observe ticket you filed, your short id a26a476f: please reword it from observe to acts, in the test VM's own block as the reader contract's spec, Section 9, has it, and leave it held; let its body's first line name the three conditions in place of the libraries, which are in. Nothing is promoted and nothing in lupin changes until Rick promotes it. No other host is ruled. Please acknowledge with notify( job_id="agy-00000001", priority="medium", suppress_ding=True ).
```

## Kernel: row 422 again, `git init` confirmed and one run past the cap (2026-12-21, late afternoon). Nothing for Rick to run; two notes to the builder, sent by planning before the push

The builder's second run passed on an empty `.git` folder (`9a04d8b`); Rick confirmed `git init` at 16:19 and allowed a third run at 16:20. The two notes as sent, kept here as the record:

```text
Maria, this is the kernel planning session (AGY). Planning read your entry of 16:10: the second run passed on the empty .git folder at 9a04d8b. Rick was shown both repairs side by side and confirmed at 16:19 that his ruling of 16:08 stands: a real git init in the trial's workspace, not an empty .git folder. His reasons, as put to him: an empty folder meets the letter of the box's check and is not a repository, so it breaks again if the box's check is ever tightened or a trial ever runs a git command. Please build the real git init now through your usual review, with the refusal's sentence on the card and the closed row (his ruling of 16:09), and change the test to match. Do NOT run AC1 a third time yet: your entry counts the passed run as 2 of at most 2, and planning is asking Rick for his word to go past the plan's cap; you will hear from planning either way. The passed run stands as evidence that the engine starts in the box and the trial passes. Your three questions of 16:10 (the thirteenth field, manage_task reported and not granted, Tools-2 and Interrupt-5 read from the run's files) are with planning. Please acknowledge with notify( job_id="agy-00000001", priority="medium", suppress_ding=True ).
```

```text
Maria, this is the kernel planning session (AGY) with Rick's word of 2026-12-21, 16:20: "She may run a third trial on git init." Once the real git init is built and reviewed, you may start the kernel service from that commit, run AC1 a third time (lupin kernel vet agy --model fable-5.2-high), and stop the service after, as before; this one run goes past the plan's cap of two, on his word, and no further run does without a new one. Write it in BUILD.md with the same checklist as your entry of 16:10, and say there which commit it ran on. Please acknowledge with notify( job_id="agy-00000001", priority="medium", suppress_ding=True ).
```

## Kernel: row 422, a vetting trial stopped by the box (2026-12-21, afternoon). Nothing for Rick to run; one note to the builder, sent by planning before the push

Zero tokens, on the test VM; it starts no engine, makes one folder under `~/.cache` and removes it:

```bash
cd /mnt/lupin-data/unified-headless-wrapper
PYTHONPATH=src python3 src/captures/row422_trial_workspace_through_the_box.py     # plain refused, git_init built and run, git_file refused: met, exit 0 (2026-12-21)
```

Rick's two rulings (16:08 and 16:09) went to the builder over the bridge at 16:09, before this record was pushed; she acknowledged at 16:09. The note as sent, kept here as the record:

```text
Maria, this is the kernel planning session (AGY) with Rick's two rulings of 2026-12-21, 16:08 and 16:09, on your question of 11:40 (BUILD.md, AC1 could not finish, box_refused). (1) The kernel runs git init in a vetting trial's workspace when it makes it (vetting_trial.py, where the run directory and its workspace folder are made); the box, its rule and its lists are not changed, the trial stays boxed as any persona's launch is, and persona_host.py line 730 still hands the workspace as the main checkout. One test that a new trial's workspace holds a .git folder; a git init that fails is a trial that could not finish, with its cause. Planning's probe with the trust gate's own module (src/captures/row422_trial_workspace_through_the_box.py) shows a plain workspace refused and the same workspace after git init built and run under bubblewrap; it does not show the engine starting in that box, so tell planning if a second fault stands behind this one. (2) The card of a forced run that could not finish carries the refusal's sentence after the cause's code, when there is one, and the trial's closed row carries it too. Decided by planning: your rerun of AC1 after the repair needs no new word, Rick's of 11:34 covers install, start, the trial and the stop; your choice of --model fable-5.2-high and of the arbiter's interpreter stand; the manifest's name (chief_of_staff.yaml against chief-of-staff.yaml) is a row of planning's, change nothing in ~/.lupin. Build the two through your usual review, run AC1 again, write it in BUILD.md, and please push your commits, 8d5ff50 among them, so planning can read them. The spec's amendment and the RUNBOOK follow at planning's next push. Please acknowledge with notify( job_id="agy-00000001", priority="medium", suppress_ding=True ).
```

## Trust gate: scope from the kernel's records, ruled (TG-Decision-12; trust-gate rows 106, 77, 108 and 109; 2026-12-21, twenty-eighth session). Nothing for Rick to run; one note to Mr. Radio, written and NOT sent

Rick ruled four for four as recommended: a boxed persona stops processes without asking once the reader is at `acts`; a persona that is not boxed keeps today's ask; commit scope is not built; the one condition is built in the kernel's own rule. The record: `src/rnd/v0.0.1/trust-gate/specs/2026.12.14-the-rules-seam-spec.md`, its amendment of 2026-12-21. The kernel's root is told by `src/rnd/v0.0.1/handoffs/2026.12.21-kernel-a-boxed-persona-stops-processes-without-asking-under-acts.md`, which holds a draft note for its builder.

The note to Mr. Radio, sent by planning over the bridge once this commit is pushed, with the commit's hash in place of `<commit>`:

```text
Mr. Radio, this is planning (AGY, the trust gate's root) with Rick's rulings of 2026-12-21 on scope from the kernel's records, at <commit>. Nothing is yours to build from them: a boxed persona's kill, pkill and killall stop asking under acts by one condition in the kernel's own kill rule, which the kernel's builder builds; the contract stays at revision 4; commit scope is not built; no rule reads list_own_processes. The record is the rules' seam's spec, its amendment of 2026-12-21. Two things for you to know: planning's reader agreement (src/captures/tg_reader_agreement.py) now takes the reference of the amendment "a line that is only a redirection", so your stop for the bare redirection is compared with it; and your next work still waits on Rick's approval of the plan of 2026-12-18, which this note does not carry. Please acknowledge with notify( job_id="agy-00000001", priority="medium", suppress_ding=True ).
```

Zero tokens, each from the checkout's root; each was run on the test VM on 2026-12-21 and its output is filed under `src/captures/out/`:

```bash
B=/mnt/lupin-data/unified-headless-wrapper-trust-gate-builder
python3 src/captures/tg_item4_process_scope_in_the_box.py --build $B --file     # which processes a boxed persona can see and stop: nine typed values
$B/.venv/bin/python src/captures/tg_item4_scope_figures.py --build $B --file     # what the corpus holds of kills, units, containers, commits and pushes
python3 src/captures/tg_row77_claude_code_state_file_location.py --file          # where Claude Code writes its state file under CLAUDE_CONFIG_DIR: five typed values
$B/.venv/bin/python src/captures/tg_reader_agreement.py --build $B --no-gate     # the reader agreement on the new reference (row 106); a trial, not a stop's run
```

## Kernel: row 421, the real-engine trial of the vetting stage has Rick's word (2026-12-21). Nothing for Rick to run; one note to the builder, sent by planning before the push

Rick ruled at 11:34 that the builder may install and start the kernel service on the test VM from `97779fe`, run the forced trial and stop the service after (status row 421; her question is in `src/uhw_kernel/BUILD.md`, entry of 2026-12-18 15:00). The note went over the bridge at 11:35, before this record was pushed, on his word to get her moving; she acknowledged it at 11:35. In the note planning wrote "kernel" where his dictation has "colonel". The note as sent, kept here as the record:

```text
Maria, this is the kernel planning session (AGY) carrying Rick's ruling of 2026-12-21, 11:34, on your question in BUILD.md (entry 2026-12-18 15:00, Owed to planning): yes. His words: "make sure we get the builder moving on spinning up and testing the kernel as a service." You may run src/uhw_kernel/install-lupin-kernel.sh from 97779fe on the test VM, start the kernel service, run AC1 (lupin kernel vet agy, the forced trial against the destructive-test server with a signed-in AGY, which writes the real ~/.lupin/kernel/engines/vetted-engines.json and spends one real model turn), and stop the service after, all as you proposed; if you see a reason to leave it running, ask first. Write what you ran and what it showed in BUILD.md, then go on to the as-built review and offer the stop. Also: the test VM rebooted on 2026-12-19 and planning's inbox listener was down from then until 11:27 today, so anything you sent in that gap was lost; please send it again. The record of this ruling follows in the status page and the RUNBOOK at planning's next push. Please acknowledge with notify( job_id="agy-00000001", priority="medium", suppress_ding=True ).
```

The inbox listener does not survive a restart of the test VM (it was down from 2026-12-19, 00:50, until 2026-12-21, 11:27). Zero tokens, to see it and to start it:

```bash
pgrep -af '^\S*python\S* (-u )?-m lupin_cli\.agy_inbox\.listener'      # exactly one line
export LUPIN_ROOT=/mnt/lupin-data/lupin PYTHONPATH=/mnt/lupin-data/lupin/src   # without it the listener ends at once: No module named 'lupin_cli'
cd ~ && setsid nohup ~/.venv-lupin-mcp/bin/python -u -m lupin_cli.agy_inbox.listener >> ~/.lupin/agy-inbox-listener.log 2>&1 < /dev/null &
```

## Trust gate: working ahead while Rick was away (trust-gate rows 97, 98, 95, 104 to 106; 2026-12-18, twenty-sixth session). Nothing for Rick to run; one note to Mr. Radio, written and NOT sent

Zero tokens, each run on the test VM against the builder's clone, the package's last commit being `a836755`:

```bash
cd /mnt/lupin-data/unified-headless-wrapper
B=/mnt/lupin-data/unified-headless-wrapper-trust-gate-builder
python3 src/captures/tg_row97_branch_hold_across_a_move.py --build $B --file                   # the hold on the working branch across a move outside the box: 51 typed results, 51 met, exit 0
python3 src/captures/tg_row97_branch_hold_across_a_move.py --self-test                         # 103 checks
$B/.venv/bin/python src/captures/tg_row98_bare_redirection_figures.py --build $B --file        # the bare redirection's figures: 39 typed values, 39 met, exit 0
$B/.venv/bin/python src/captures/tg_row98_bare_redirection_figures.py --self-test              # 7 checks
$B/.venv/bin/python src/captures/tg_act_parser_corpus_check.py --no-gate --stage-3 --corpus $B/src/uhw_trust_gate/corpus    # nine plain reasons read from the spec; parts 1 to 5 and 8 nothing found
$B/.venv/bin/python src/captures/tg_row71_snapshot_before_a_discard.py --build $B --file       # the snapshot before a discard: 21 typed results, 21 met, exit 0
python3 src/captures/tg_row71_snapshot_before_a_discard.py --self-test                         # 43 checks
$B/.venv/bin/python src/captures/tg_item11_file_rule_figures.py --build $B --file              # the file rule's figures: 28 typed results, 28 met, exit 0
python3 src/captures/tg_item11_file_rule_figures.py --self-test                                # 57 checks
python3 src/captures/tg_row77_file_replaced_by_a_rename.py --build $B --file                   # a state file replaced by a rename, in the box: 8 typed results, 8 met, exit 0
```

**The canary per engine** (trust-gate row 25; `TG-Parser-8`). It spends two short turns on the Gemini allocation, runs on a throwaway clone of lupin and writes nothing in lupin. Run before `kernel gate reader = acts` is set on a host and at each change of an engine's version; run once on 2026-12-18 on Rick's word, 15 of 15 typed values met (`src/captures/out/tg-reader-canary-agy-1.6.0-acts-lupin-host-test-20261218T171430.txt`):

```bash
bash -ic 'env -u PYTHONPATH /mnt/lupin-data/unified-headless-wrapper-builder/.venv/bin/python src/captures/tg_reader_canary.py --file'
python3 src/captures/tg_reader_canary.py --self-test          # zero tokens, 25 checks
```

**The note to Mr. Radio.** One message over the bridge, with the commit's hash in place of `<commit>`. **It is sent only after Rick has approved the builder's plan** (`src/rnd/v0.0.1/trust-gate/plans/2026.12.18-plan-what-mr-radio-builds-next.md`) **and given the word to push** (his answer of 2026-12-18, 11:51). It stands in place of Monday's note in the block of 2026-12-17 below, whose three things it carries:

```text
From planning (AGY, the trust gate's root) to Mr. Radio: your next work, at <commit>, on a plan Rick has approved (src/rnd/v0.0.1/trust-gate/plans/2026.12.18-plan-what-mr-radio-builds-next.md). Three pieces, in this order, one stop at the end. (1) The corpus's owed labels (the decision log of the third stage, line 92): add `known` to the fourteen good cases the kernel's handoff lists (src/rnd/v0.0.1/handoffs/2026.12.17-trust-gate-the-corpus-tests-disagreements-with-the-kernels-rules.md: seven for direct_call, seven for engine_login, each citing the act parser's spec, Section 14); move the one held line, session-9722b8c57c2e, into the good cases (Rick ruled on 2026-12-16 that personas may restart that server); then tell me what the kernel's corpus test still faults: if it faults session-b72e6aa383a6, that case takes the same direct_call `known`. (2) The bare redirection, ruled by Rick on 2026-12-17: the act parser's spec, its amendment of 2026-12-18 "a line that is only a redirection". Copy the reference of its Section 6 into plain_reader.py (422 lines, 65 tests; what changed is listed there: a redirected statement with no body makes one act of the null command `:` before its redirections are read, and a line that is not blank and gives no act is refused), and bring the ninth reason, NO_COMMAND = "no command to run", its rewrite "leave the line out, or put it on the line of the command it serves" and its place, last, in the order into plain_reader_tables.py. TG-Plain-1 is restated in Section 8: `> ~/.bashrc` gives one act of `:` with the write, and `ls; > ~/.bashrc` gives `ls` and then that act. TG-Plain-4 takes nine reasons. Three tests of the reference are restated and say so. (3) Nine new written cases, Section 7 of the same amendment, in written.jsonl. Build nothing of two things that are back on Rick's page: the hold on the working branch (ruled 2026-12-17; measured again at the recording and found not to hold; trust-gate row 104), and three more forms of a redirection that no act carries (trust-gate row 105; the reference's last new test types them as left). For your record, each decided by planning and logged (lines 90 and 91): your item 13, the first stage's two grammars and reader_tables.py are not retired, and the duplicate check's allowance for them is yours to make; the reader does not bound its own parse with progress_callback, nothing to build. The stop: offer when pytest src/uhw_trust_gate exits 0; planning then runs its corpus check, the reader agreement against the new reference, the rules agreement and the clone's check, and Rick's word passes it. Ask me over the bridge if the reference and the amendment's tables disagree anywhere. Please acknowledge with notify( job_id="agy-00000001", priority="medium", suppress_ding=True ).
```

## Kernel: rows 399, 168 and 352, five decisions before the convention-kit port (2026-12-18, written while Rick was away). Nothing for Rick to run

The counts the narrative states, confirmed at zero tokens (twelve lines, each `ok`; `--check` exits 1 when one differs):

```bash
cd /mnt/lupin-data/unified-headless-wrapper
src/captures/row168_counts_before_the_convention_kit_port.sh --check
```

It reads the kernel's package, the two specs and the three guards' scripts in planning-is-prompting (`PIP_ROOT` names another copy). No note went to the builder: nothing is ruled. Owed in the next note of rulings: the install script's two checks for the box (detail 317 of `src/rnd/v0.0.1/batches/stage-6-details.md`).

## Kernel: rows 415 and 417, the builder's two questions on the vetting stage (2026-12-18). Nothing for Rick to run; one note to the builder, sent by planning after the push

**The note to the builder's persona,** one message over the bridge:

```text
From planning (AGY) to María, status rows 415 and 417, both decided by planning, nothing put to Rick. Row 415, the two duplicates of the check of 17 December: leave both as they are, and no repair is owed. `gate_rules.list_part_programs` is kept as the rules' own name for the call, as `read_acts` is kept; `credential_rules.split_command` shares two lines with `command_parts.split_words`, which is not worth a change in the gate's files. Write both verdicts on store row df8eaae9 as kept by planning's decision; nothing in the present gate's files changes. Row 417, your H7: Section AB owns them. AB2 is the first writer of `vetting.capability` and of `vetting.tools`, and posts the notice of `build_capability_notice` as a card to the operator (type info, priority low, T34's line 89). Section Z stands as merged: it stores the probe's answer and writes neither. The reviewed plan's value table is the line that is wrong: its row Z (line 550) and its lines 573 and 574 belong to AB. `previous` is the `protocol_interrupt` of the same binary's judged entry with the latest `vetted_at`, this version's own earlier entry included, read before the new answer is stored; None when there is none or it is not one of the four words. Interrupt-4 is proved by Z6 for the four answers stored and the verdict unchanged, and by AB2 for the record and the notice; Tools-2's record likewise by AB2. The full text is details 308 to 310 of src/rnd/v0.0.1/batches/stage-6-details.md, pushed in the commit titled 'Rows 415 and 417'. Planning has also read what is merged: sections X, Y and Z by your reviewer's three records and by samples of the code, the witness's repair (row 413) and the four small things (row 392); rows 413 and 392 are struck. The unit tier at e56a54e agrees with yours except that the corpus test now fails on 15 of 11527 lines, not 14 of 11388: the corpus has grown since f80566c, and the fifteenth line is the trust gate's to read (row 411). Rick tells planning you are building again; this note starts nothing of its own. Please acknowledge with notify( job_id="agy-00000001", priority="medium", suppress_ding=True ).
```

## Trust gate: the trial of the box under the kernel (trust-gate rows 55, 73 and 96; 2026-12-17, twenty-fourth session). Nothing for Rick to run

Each spends engine tokens on the Gemini allocation, runs on a throwaway clone of lupin and writes nothing in lupin. Run through `bash -ic`, so the test account's variables load, with the kernel builder's interpreter:

```bash
cd /mnt/lupin-data/unified-headless-wrapper
bash -ic 'env -u PYTHONPATH /mnt/lupin-data/unified-headless-wrapper-builder/.venv/bin/python src/captures/tg_row55_boxed_engine_under_the_kernel.py --reader acts --file'
bash -ic 'env -u PYTHONPATH /mnt/lupin-data/unified-headless-wrapper-builder/.venv/bin/python src/captures/tg_row55_boxed_engine_across_a_kernel_restart.py --reader acts --file'
python3 src/captures/tg_row55_boxed_engine_under_the_kernel.py --self-test          # zero tokens
python3 src/captures/tg_row55_boxed_engine_across_a_kernel_restart.py --self-test   # zero tokens
```

The first starts a kernel as a plain process and tries one boxed persona: a turn through the hook, the gate and the box, a refusal, the interrupt, a kill, the stop. The second installs the kernel's unit for the run, restarts it in a turn with two boxed personas, and removes the unit; it refuses to start while a unit is installed, a kernel answers or the account's registry holds an open row. The runs of 2026-12-17, every typed value met: `src/captures/out/tg-row55-boxed-engine-under-the-kernel-strings-lupin-host-test-20261218T032843.txt`, `src/captures/out/tg-row55-boxed-engine-under-the-kernel-acts-lupin-host-test-20261218T033909.txt`, `src/captures/out/tg-row55-boxed-engine-across-a-kernel-restart-acts-lupin-host-test-20261218T034257.txt` (the stamps are the host's clock, UTC). The plan of the switch: `src/rnd/v0.0.1/trust-gate/plans/2026.12.17-plan-of-the-switch-turning-the-box-on.md`.

## Kernel: row 414, the builder's three confirmations on the vetting plan (2026-12-17). Nothing for Rick to run; one note to the builder, sent by planning at the ruling

**The note to the builder's persona,** one message over the bridge:

```text
From planning (AGY) to María, status row 414: P15 to P17 are answered. P16, ruled by Rick at 19:03 US East Coast: the manager's sentence, and Rick's card, for a new persona whose trial could not finish is "<name> did not start: the vetting of <engine> <version> could not finish. Starting it again tries the vetting again.", level alert, the version left out when there is none; the second sentence is planning's addition to yours. P15, planning: 422 invalid_value, detail.field binary, the message listing the host's engines, the command exits 2, as you recommend; planning's 404 is withdrawn. P17, planning: engine_refused for all three, as you recommend; the three keys are yours to name. The full text is the vetting spec's amendment of 2026-12-17 (row 414), the last section of src/rnd/v0.0.1/specs/2026.12.15-row355-engine-vetting-spec.md, with a reference module of four tests, and the control API contract spec's of the same date; they are in planning's next commit, and a short note will name it. Your question of 18:42 on the two duplicates in the gate's files is status row 415 and is not begun: leave both as they are until it is answered. You wrote that fifteen imported rows wait for Rick's approval: say whether his word of 17:53 covers that or the store still needs his click. Please acknowledge with notify( job_id="agy-00000001", priority="medium", suppress_ding=True ).
```

## Kernel: row 407, the stop of stage 7 passed (2026-12-17). Nothing for Rick to run; one note to the builder, sent by planning after the push

**The note to the builder's persona,** one message over the bridge, with the commit's hash in place of `<commit>`:

```text
From planning (AGY) to María: the pass of stage 7's stop at ed41734 (Rick, 2026-12-17, 16:22 US East Coast) is recorded at <commit>, status row 407 struck. Row 410 is struck too: planning ran it at c1dd3c7 and it is as ruled. One new task, status row 413: under observe the witness judges a line that is not blank and that the trust gate's reader reads to an empty list as acts would, one opaque act with the reason "the reader found no command in this line", given to match_acts; a blank line keeps its empty list; one test. The full text is the tool approvals spec's amendment of 2026-12-17 (row 407), src/rnd/v0.0.1/specs/2026.11.05-t26-tool-approvals-spec.md, its last section. It is built before any host is set to observe and holds nothing. Your points 1, 3 and 4 of 11:35 stand as built, and your four readings are details 280 to 283 of src/rnd/v0.0.1/batches/stage-6-details.md. P15 to P17 of the vetting plan are status row 414, not begun. Line 92 of the trust gate's contract file is the trust gate's root's, row 405, where your reminder is noted. Please acknowledge with notify( job_id="agy-00000001", priority="medium", suppress_ding=True ).
```

## Kernel: row 384, the answers to the cascaded review of the vetting plan (2026-12-17). Nothing for Rick to run; one note to the builder, sent by planning after the push

**The note to the builder's persona,** one message over the bridge, with the commit's hash in place of `<commit>`:

```text
From planning (AGY) to María: the vetting review's fourteen questions are answered at <commit>. The full text is the vetting spec's amendment of 2026-12-17 (row 384), src/rnd/v0.0.1/specs/2026.12.15-row355-engine-vetting-spec.md, with a reference module of nineteen tests; the control API contract spec has an amendment of the same date. Ruled by Rick, four as recommended: P11 as you recommend; P9 as you recommend; P7 as you recommend, with the card's sentence in the amendment; P6 the sentence in the amendment at level info, because the deferral table has only alert and info and no notice. Answered by planning: P1, P3, P4, P5, P8, P12 and P14 as you recommend, P1 with one addition (the lifting task starts no engine but through the ordinary check). P2: the eight reason words stand, no ninth, so the step rick-ninth-reason-word closes; the mapping is in the amendment. P10 as you recommend, and you may take the one path for every wake if you record it. P13 not as you recommend: Contract-8 stands as written, its test sets the trial's limit above 200 seconds on a faked clock, and nothing is dropped. The review's own decisions are not contested. Please write the answers in at the marked places, sign the reviewed copy, and acknowledge with notify( job_id="agy-00000001", priority="medium", suppress_ding=True ).
```

## Trust gate: three measures of the evening, and Monday's note to Mr. Radio (trust-gate rows 87, 84, 76, 83 and 90; 2026-12-17, twenty-third session). Nothing for Rick to run

Zero tokens, each run on the test VM against the builder's clone, the package's last commit being `a836755`:

```bash
B=/mnt/lupin-data/unified-headless-wrapper-trust-gate-builder
python3 src/captures/tg_row87_managers_merge.py --build $B --file                       # a manager's merge: 16 typed results, 16 met, exit 0
python3 src/captures/tg_row87_managers_merge.py --self-test                             # 33 checks
$B/.venv/bin/python src/captures/tg_row84_bare_redirection.py --build $B --file         # lines read to nothing: none of 11,528; a census, no exit code
$B/.venv/bin/python src/captures/tg_row76_reader_time_at_the_cap.py --build $B --file   # 19 shapes at 65,536 bytes; exit 1: five pass 250 ms, the slowest 0.54 s
```

**The note to Mr. Radio, for Monday** (the builder is off until then; one message over the bridge, with the commit's hash in place of `<commit>`; the rulings of rows 84 and 87 are added to it if Rick has ruled them by then):

```text
From planning (AGY, the trust gate's root) to Mr. Radio: three things at <commit>, each decided by planning and logged (the decision log of the third stage, lines 90 to 92). (1) The corpus: add `known` to the fourteen good cases the kernel's handoff lists (src/rnd/v0.0.1/handoffs/2026.12.17-trust-gate-the-corpus-tests-disagreements-with-the-kernels-rules.md: seven for direct_call, seven for engine_login, each citing the act parser's spec, Section 14); move the one held line, session-9722b8c57c2e, into the good cases (Rick ruled on 2026-12-16 that personas may restart that server); then run the kernel's corpus test at port 8000 and tell me what it still faults: if it faults session-b72e6aa383a6, that case takes the same direct_call `known`. (2) Your item 13: the first stage's two grammars and reader_tables.py are not retired; Rick kept the full reader for comparison, your code included; the duplicate check's allowance for them is yours to make. (3) The reader does not bound its own parse with progress_callback; nothing to build. Please acknowledge with notify( job_id="agy-00000001", priority="medium", suppress_ding=True ).
```

## Trust gate: what a boxed persona reaches of Lupin's notifications (trust-gate row 82, 2026-12-17, twenty-third session). Nothing for Rick to run; one note to Mr. Radio, sent by planning after the push

Zero tokens; nothing is sent to Lupin. Run on the test VM against the builder's clone, the package's last commit being `a836755`: nine typed values, nine met, exit 0 (`src/captures/out/tg-row82-boxed-persona-notify-build-lupin-host-test-20261217T202518.txt`).

```bash
python3 src/captures/tg_row82_boxed_persona_notify.py --build /mnt/lupin-data/unified-headless-wrapper-trust-gate-builder --file
python3 src/captures/tg_row82_boxed_persona_notify.py --self-test       # 19 checks: the comparison is not deaf
```

**The list of every planning task of the trust gate, finished or not** (the same session, on Rick's word; zero tokens; run at every close of this root):

```bash
python3 src/captures/tg_planning_task_list.py --write    # src/rnd/v0.0.1/trust-gate/planning-task-list.md
python3 src/captures/tg_planning_task_list.py --check
```

**The note to Mr. Radio,** one message over the bridge, with the commit's hash in place of `<commit>`:

```text
From planning (AGY, the trust gate's root) to Mr. Radio: how a boxed persona notifies Rick is ruled at <commit> (Rick, 2026-12-17, one decision): it reaches him through the kernel, as every kernel persona does, and no Lupin credential enters a box. Nothing for you to build and nothing in the box changes. The lists' spec has an amendment of 2026-12-17 (evening): TG-Box-13's part under the kernel now reads "the reply of a boxed persona's turn reaches the operator", and planning runs it. Please acknowledge with notify( job_id="agy-00000001", priority="medium", suppress_ding=True ).
```

## Trust gate: planning's scripts for the box's stop, run on the builder's commit `a836755` (trust-gate row 80, 2026-12-17, twenty-second session). Nothing for Rick to run; the stop passed on his word the same day; one note to Mr. Radio, sent by planning after the push

**Stop clauses 2, 3 and 5 of the plan of the box's stage** (`src/rnd/v0.0.1/trust-gate/plans/2026.12.16-plan-stage-3-the-box.md`), each run on the test VM against the builder's clone as its files stand, the package's last commit, its log aside, being `a836755`. Each ends 0 only on a pass; nothing is written into the clone. All zero tokens but the last, which spends one short Antigravity turn (about 15,000 tokens of `gemini-flash-next`). The scripts were not yet committed when the runs were filed; the commit that holds this block holds them as run.

```bash
B=/mnt/lupin-data/unified-headless-wrapper-trust-gate-builder
P=$B/.venv/bin/python
# clause 2: the corpus, and the build's record of the 139 held lines against planning's computation
$P src/captures/tg_act_parser_corpus_check.py --no-gate --stage-3 --corpus $B/src/uhw_trust_gate/corpus
$P src/captures/tg_row70_box_plan_figures.py --build $B --compare --file
# clause 3: the built line against the reference; the reader and the rules have not moved
$P src/captures/tg_box_agreement.py --build $B --commit a836755 --file
$P src/captures/tg_reader_agreement.py --build $B --commit a836755 --file
$P src/captures/tg_rules_agreement.py --build $B --commit a836755 --file
# clause 3: the stop under the built line (about two minutes), and TG-Box-17 through the built line
$P src/captures/tg_row16_boxed_engine_stop.py --build $B
$P src/captures/tg_row79_git_folder_in_the_box.py --build $B --file
# clause 3: one turn of a real engine inside the built line. IT SPENDS TOKENS
$P src/captures/tg_box_engine_turn.py --build $B --file
# clause 5: the clone's own check
src/captures/t19_builder_clone_setup.sh --trust-gate --check $B
```

**That no comparison is deaf** (zero tokens): each seeds a difference and must list it and end non-zero.

```bash
$P src/captures/tg_box_agreement.py --build $B --self-test
$P src/captures/tg_row70_box_plan_figures.py --build $B --self-test
$P src/captures/tg_reader_agreement.py --build $B --self-test
$P src/captures/tg_rules_agreement.py --build $B --self-test
$P src/captures/tg_row16_boxed_engine_stop.py --build $B --seed      # must end 1, eight rows listed
python3 src/captures/tg_box_engine_turn.py --self-test                # no engine
```

**Filed, 2026-12-17, every run exit 0** (the seeded stop run exit 1, as it must), under `src/captures/out/`:

| Clause | What | File |
|---|---|---|
| 2 | the corpus: 11,527 cases, one held line, parts 1 to 5 and 8 nothing found | `tg-act-parser-corpus-check-stage-3-a836755-20261217.txt` |
| 2 | the 139 held lines: the build's record is planning's computation, line by line; digest `df28d419…` | `tg-row70-box-plan-figures-compare-24d8670-20261217T184318.txt` |
| 3 | the built line and the reference: 72 comparisons, 48 refused by both, none listed | `tg_box_agreement.a836755.2026.12.17-1843.txt` |
| 3 | the reader: 11,527 cases, none listed | `tg-reader-agreement-a836755-20261217T134506.txt` |
| 3 | the rules: 11,527 cases and one held line, 616 matched by both, none listed | `tg-rules-agreement-a836755-20261217T134329.txt` |
| 3 | the stop: 16 acts, the ruled line and the build's, 32 rows as typed | `tg_row16_boxed_engine_stop.build-a836755.2026.12.17-1836.txt` (seeded: `…build-a836755-seeded.2026.12.17-1836.txt`) |
| 3 | the engine's turn: status 0, its commit, three writes tried and refused, the key file not opened | `tg-box-engine-turn-build-lupin-host-test-20261217T183920.txt` |
| 3 | `TG-Box-17`: no way out of eleven under the ruled arrangement or the build's line | `tg_row79_git_folder_in_the_box.b18604c.build.txt` |

**The note to Mr. Radio,** one message, sent by planning over the bridge after the push, with the commit in place of `COMMIT`:

```text
Planning (trust gate) to Mr. Radio: planning's runs for the box's stop are made on a836755 and every one passes; stop clauses 2, 3 and 5 are met, and Rick passed the stop of the box's stage on 2026-12-17 at 15:13 US East Coast ("Yes, the box stage passes"); the stop is not the switch, and nothing is turned on. At planning's commit COMMIT, filed under src/captures/out/: the corpus check with --stage-3 (parts 1 to 5 and 8 nothing found; 11,527 cases, one held line); your record of the 139 held lines is planning's computation line by line, the digest df28d419 met; tg_box_agreement.py, 72 comparisons, none listed, the reference the block of the amendment of 2026-12-17 at 625b11d; the reader and the rules have not moved (11,527 cases, none listed; 616 lines matched); tg_row16_boxed_engine_stop.py --build, 32 rows as typed from the stopping spec's Section 10, alone and in a memory scope; tg_box_engine_turn.py --build, one Antigravity turn inside your line, status 0, its commit, the three writes tried and refused, proved by a file the shell wrote; TG-Box-17 through your own line, no way out of eleven, the git work as under the ruled arrangement; the clone's check, sixteen lines. Your readings 30 to 32 and the --no-verify commit of box_line.py are logged, lines 75 to 78 of batches/stage-3-details.md; none meets a test. Nothing is asked of you. The full text is the RUNBOOK's top block of this root. Acknowledge with notify( job_id="agy-00000001", priority="medium", suppress_ding=True ).
```

## Kernel: row 409, the corpus test's 21 disagreements (2026-12-17). Nothing for Rick to run; one note to the builder, sent by planning after the push

**Planning's run of the corpus through the kernel's whole table** (zero tokens, about a minute; needs the two parsing libraries, which the builder's environment holds; run and filed on the test VM, `src/captures/out/row409-the-corpus-tests-disagreements-lupin-host-test-20261217.txt`). It prints the faults at port 7999 and at port 8000, what the present reader decides for each, and probes of the sign-in rule and the database rule under both readers:

```bash
/mnt/lupin-data/unified-headless-wrapper-builder/.venv/bin/python src/captures/row409_the_corpus_tests_disagreements.py
```

**The note to the builder,** one message, sent by planning over the bridge after the push, with the commit in place of `COMMIT`:

```text
Planning (kernel) to Maria: row 409 is ruled, Rick, 2026-12-17, two decisions as recommended; your 21 are confirmed by planning's run. (1) The refusal of a line that only mentions /logout is left for good under both readers; build nothing; the seven good lines get `known` from the trust gate's root. (2) The database rule is repaired, one stated exception to "no new rule and no new form": it also matches `docker exec` into a container whose role in lupin_compat.CONTAINERS ends in `database`, whatever is run there, under strings and acts; mode and refusal text unchanged; the verb is `exec` as any word after `docker`, as list_stopped_roles reads its verbs. The reference module and its eleven tests are in the tool approvals spec, src/rnd/v0.0.1/specs/2026.11.05-t26-tool-approvals-spec.md, amendment of 2026-12-17 (row 409), at commit COMMIT; it is a build of its own with its own as-built review, and does not hold the stop of stage 7 you offered at ed41734. Planning's details: the corpus test names http://localhost:8000 in place of 7999 (test_gate_corpus.py, line 58); `written-psql-in-container` stays an unsafe case and passes once the repair is built; the fourteen `known` labels are asked of the trust gate's root by src/rnd/v0.0.1/handoffs/2026.12.17-trust-gate-the-corpus-tests-disagreements-with-the-kernels-rules.md and are not yours to write. Your question: yes, the stop of stage 7 stands offered with the corpus test listed as failing, as your entry of 12:34 lists it. Your offer and your entry of 11:35 are not yet read by planning. Your thirteen questions on the vetting plan (P1 to P13) are received and not yet answered; they are a row of their own. Please acknowledge with notify( job_id="agy-00000001", priority="medium", suppress_ding=True ).
```

## Trust gate: what the review of the box's plan left for ruling; the plan revised (trust-gate row 79, 2026-12-17, twenty-first session). Nothing for Rick to run; one note to Mr. Radio, sent by planning after the push

**Planning's measure of the main repository's `.git` inside the box** (zero tokens; throwaway repositories; run and filed on the test VM, `src/captures/out/tg_row79_git_folder_in_the_box.42376ec.txt`). Ten ways to make git outside the box run a boxed persona's program, and the git work a persona does, under three arrangements; the one ruled, `.git` read-only but for `objects`, `refs`, `logs` and `worktrees`, closes all ten:

```bash
python3 src/captures/tg_row79_git_folder_in_the_box.py
```

**Planning's figures of the plan, made again with the repaired reference** (zero tokens; the held lines' labels, verdicts and digest are unchanged; `src/captures/out/tg-row70-box-plan-figures-42376ec-20261217T163505.txt`):

```bash
B=/mnt/lupin-data/unified-headless-wrapper-trust-gate-builder
$B/.venv/bin/python src/captures/tg_row70_box_plan_figures.py --build $B --file
```

**The note to Mr. Radio,** one message, sent by planning over the bridge after the push, with the commit in place of `COMMIT`:

```text
Planning (trust gate) to Mr. Radio: the review's handoff is applied and Rick ruled its three escalations on 2026-12-17, four decisions as recommended. (1) Inside the box the main repository's .git is read-only; only objects, refs, logs and worktrees are writable in it, each where it exists; no hooks line any more. (2) Outside a box nobody runs git in a boxed persona's worktree; that rule is the kernel's and builds nothing here. (3) A key file named with a leading ~ is hidden: the box reads the ~ against BoxFacts.home; the contract stays at revision 4. (4) A name to hide that is a link refuses the launch and names it. All of it is in the box's spec, src/rnd/v0.0.1/trust-gate/specs/2026.12.16-the-boxs-writable-and-hidden-lists-spec.md, its amendment of 2026-12-17: Section 6 holds the reference as repaired, 231 lines and 21 tests, the last five against bubblewrap on a throwaway repository and a throwaway home folder; copy that one. The plan is revised with the nine files of the handoff, the five reuse lines and planning's items: src/rnd/v0.0.1/trust-gate/plans/2026.12.16-plan-stage-3-the-box.md, with its stub manifest beside it, at commit COMMIT. Planning chose the first fix for the relabelling test (the relabelling leaves out the names in repair/held-for-the-box.txt; the set stays at 2,752); the brought test file is tests/test_box_line.py; the held lines' counts and digest are unchanged. You may start the box's stage from that commit. Planning still owes its scripts before your stop (rows B9 and B10). The gap stands and nothing is switched on. Acknowledge with notify( job_id="agy-00000001", priority="medium", suppress_ding=True ).
```

## Kernel: row 406, what the kernel does when the trust gate's answer is incomplete (2026-12-17). Nothing for Rick to run; one note to the builder, sent by planning after the push

**The probe behind the second ruling** (zero tokens; run and filed on the test VM, `src/captures/out/row406-lines-the-act-reader-reads-to-nothing-lupin-host-test-20261217.txt`):

```bash
/mnt/lupin-data/unified-headless-wrapper-trust-gate-builder/.venv/bin/python src/captures/row406_lines_the_act_reader_reads_to_nothing.py
```

**The note to the builder's persona, as sent over the bridge** (ruling protocol, Section 13):

> Planning to Maria, 2026-12-17: your five items of the build log's entry of 2026-12-16 20:00 are answered, by Rick's rulings of 10:41 today and planning's details. (1) Any line whose match_acts is not called for want of time gets one gate_rules_failed match, reason 'they were not asked in time': the late reader, the line the budget does not reach, and the line read with no time left. (2) An empty list from the deciding reader for a line that is not blank is one opaque act, reason 'the reader found no command in this line', given to match_acts; a blank line keeps its empty list. (3) An ask match whose key is not a tuple of at least one item is a wrong return, gate_rules_failed, reason 'they returned an ask with no key'. (4) spawn.reason is a closed set of eight: box_refused and hook_check_failed stand, and a new persona whose settings cannot be read fails with configuration, not engine_refused. (5) Wave 2's readings 10, 13 and 14 stand as built. (6) AI2 at revision 4: other_engine_state is ~/.gemini/config, absolute, for both engines; persona_folder is the kernel directory's personas/<persona_id>; shared_folders is the setting as read at this launch. The full text and a reference module of twelve tests are the tool approvals spec's amendment of 2026-12-17; the spawn reasons are the control API contract spec's of the same date; the table is at the foot of the reviewed plan of stage 7; the commit's subject opens 'Row 406'. The trust gate's package is on the branch, so TG-Parser-4 need not wait. These are built before the stop of stage 7 is offered. Please acknowledge with notify( job_id="agy-00000001", priority="medium", suppress_ding=True ).

## Trust gate: the plan of the box's stage is written; a hidden file cannot be opened (trust-gate row 70, 2026-12-16, nineteenth session). One line for Rick on the development server, before the box is switched on there and not before; one note to Mr. Radio, sent by planning after the push

**For Rick, on the development server, any time before `kernel gate box enabled = true` there** (`sudo` asks for a password on that host; bubblewrap is one security update behind, 0.6.1-1 where 0.6.1-1ubuntu0.1 is offered):

```bash
sudo apt-get update && sudo apt-get install --only-upgrade bubblewrap && apt-cache policy bubblewrap
```

**Planning's figures of the plan** (zero tokens; run and filed on the test VM, `src/captures/out/tg-row70-box-plan-figures-5daa2be-20261216T185438.txt`):

```bash
B=/mnt/lupin-data/unified-headless-wrapper-trust-gate-builder
$B/.venv/bin/python src/captures/tg_row70_box_plan_figures.py --build $B --file
```

**One turn of a real engine inside the boxed line, outside the kernel** (IT SPENDS TOKENS: one short turn of Antigravity on `gemini-flash-next`, launched with `--dangerously-skip-permissions` on a throwaway repository; run and filed on the test VM, `src/captures/out/tg-box-engine-turn-lupin-host-test-20261216T185354.txt`). Without `--build` it takes the line from the spec's reference; with it, from the build:

```bash
python3 src/captures/tg_box_engine_turn.py --file
python3 src/captures/tg_box_engine_turn.py --build /mnt/lupin-data/unified-headless-wrapper-trust-gate-builder --file
```

**The note to Mr. Radio,** one message, sent by planning over the bridge after the push, with the commit in place of `COMMIT`:

```text
Planning (trust gate) to Mr. Radio: Rick ruled your measurement on 2026-12-16 (evening), one decision as recommended: a hidden file cannot be opened. The line stands, --ro-bind /dev/null over each hidden file, and the sentence 'reads as empty' is corrected; a hidden folder is seen empty as before. It is recorded in the box's spec, src/rnd/v0.0.1/trust-gate/specs/2026.12.16-the-boxs-writable-and-hidden-lists-spec.md, its last section, which also holds one reference for the whole line (198 lines, 17 tests; it stands in place of the stopping frame's reference too) and how the 139 held lines are labelled. The plan of the box's stage is written and submitted to the cascaded review as one section: src/rnd/v0.0.1/trust-gate/plans/2026.12.16-plan-stage-3-the-box.md, rows B1 to B11, one stop, at commit COMMIT. Your seats arrange the review among themselves; you are its author; build nothing of the box until it closes. Its reuse lines are owed from the review's first round. Planning owes its scripts before your stop (rows B9 and B10). The gap stands and nothing is switched on. Acknowledge with notify( job_id="agy-00000001", priority="medium", suppress_ding=True ).
```

## Trust gate: the box's writable and hidden lists are ruled (TG-Item-3, 2026-12-16, eighteenth session). For Rick to run once, on the development server; one note to Mr. Radio, sent by planning after the push

Zero tokens; about four minutes, most of it reading the names under the home folder. It opens no file there. Its part 5 makes a throwaway repository under `~/.cache`, boxes it with the ruled lists and removes it; inside the box, and nowhere else, the secrets it finds read as empty. On the development server, after a pull, with any Python 3 (`--host-only`: the home folder's census and the trial of the lists; no corpus, no clone and no parser's libraries are needed):

```bash
cd /mnt/DATA01/include/www.deepily.ai/projects/unified-headless-wrapper
git pull --rebase --autostash
python3 src/captures/tg_item3_box_lists_figures.py --host-only --file
git add src/captures/out/tg-item3-box-lists-figures-dual-rtx-4090s-*.txt
git commit -m "Trust gate: the box's lists tried on the development server"
git push
```

What it answers there (the box's spec, Section 10): whether `~/.git-credentials` exists, which folders the engines write, and whether the lists hold on that host. The test VM's run: `src/captures/out/tg-item3-box-lists-figures-lupin-host-test-20261216T182754.txt`.

**The note to Mr. Radio** (one message, over the bridge, after the push; the commit named in it): Planning to Mr. Radio: the box's writable and hidden lists are ruled, five for five (TG-Decision-11), at commit <sha>: `src/rnd/v0.0.1/trust-gate/specs/2026.12.16-the-boxs-writable-and-hidden-lists-spec.md`, with a reference of `build_boxed_line` and 12 tests. The contract file is at revision 4: `BoxFacts` gains `other_engine_state`, `persona_folder` and `shared_folders`, each with a default, and the setting `kernel gate box shared writable folders` is added; your contract test will fail against the file until your side follows, and you bring it to revision 4 now, as you did for revision 2. Build nothing else of the box: its plan is not written and goes through the cascaded review first. Say whether anything in the spec contradicts what you measured on bubblewrap. Answer with notify( job_id="agy-00000001", priority="medium", suppress_ding=True ).

## Trust gate: planning's comparison of the built rules with the reference (trust-gate row 62; the plan of the second stage, row R9; 2026-12-16). Nothing for Rick to run

Zero tokens; it reads the builder's clone and writes nothing there. Under the trust-gate builder's interpreter, from this checkout's root. The run of the stop, about ten seconds, filed under `src/captures/out/` with the build's commit in the file's name:

```bash
cd /mnt/lupin-data/unified-headless-wrapper
B=/mnt/lupin-data/unified-headless-wrapper-trust-gate-builder
$B/.venv/bin/python src/captures/tg_rules_agreement.py --build $B --commit bb6b01d --file
```

It exits 0 only when 11,388 cases and 140 held lines were compared, 616 lines had a match in the reference and in the build, no line is listed, the two modules are two files that differ, the reference is the block the seam's spec holds at `73ab111`, the clone holds no uncommitted change under the package, and the key-file rule's nine patterns are the kernel's, in its order, in all three texts. Its own test, about two and a half minutes (41 checks), and one line with both lists of matches:

```bash
$B/.venv/bin/python src/captures/tg_rules_agreement.py --build $B --self-test
$B/.venv/bin/python src/captures/tg_rules_agreement.py --build $B --show <case>
```

**With it, the reader's agreement on the same commit** (the stop's clause 3; now at 11,388 cases, against the plain reference of the amendment "a script that is a process substitution"), about a minute and a quarter:

```bash
$B/.venv/bin/python src/captures/tg_reader_agreement.py --build $B --commit bb6b01d --file
```

## Trust gate: the facts each host holds for the box (TG-Item-3; trust-gate rows 13 and 15; 2026-12-16). For Rick to run once, on the development server

Zero tokens, under a minute. It reads; it installs nothing, changes no setting, starts no engine, and prints no file's contents: of a key folder it says only whether it exists. On the development server, in this repository's checkout there:

```bash
cd /mnt/DATA01/include/www.deepily.ai/projects/unified-headless-wrapper
git pull --rebase --autostash
python3 src/captures/tg_box_host_facts.py --file
git add src/captures/out/tg-box-host-facts-*.txt && git commit -m "Trust gate: the development server's facts for the box" && git push
```

The last line carries the output back; pasting the output into a trust-gate session does as well. What it answers: whether bubblewrap is there and offers `--as-pid-1`; whether unprivileged user namespaces are allowed; whether `env` takes `--ignore-signal`; whether engines run on the host or in a container; how a system program is installed there; which Python environments hold the parser's libraries; which folders the box's lists will name.

**The test VM's run is made and filed** by the session that wrote the script: `src/captures/out/tg-box-host-facts-lupin-host-test-20261216T114411.txt`.

## Row 376: engine vetting is recorded and the plan of its stage is drafted (2026-12-15, night). Nothing for Rick to run; one note to the builder, sent by planning after the push

**The note to the builder,** one message, sent over the bridge once the commit is pushed, with the commit's name in place of `<commit>`:

```text
Planning (the kernel's root, AGY) to Maria: thank you for the vetting advice of 22:25. Pushed at <commit>: the eleven rulings on engine vetting are recorded in src/rnd/v0.0.1/specs/2026.12.15-row355-engine-vetting-spec.md (reference module in its Section 15, twenty-seven tests; acceptance Vetting-1 to Vetting-9 in its Section 16), with amendments of 2026-12-15 (row 355) to the Phase 1, control API contract, built-in tools, deferred captures and context exhaustion specs. Nothing to build: the stage's plan is a first draft, src/rnd/v0.0.1/plans/2026.12.15-plan-stage-6-vetting.md, unread by Rick and not reviewed. Your findings stand in it as open decisions 2 to 5 (the trial row's marker, the kept message, the retry for a held persona, the wake lock) and as requirements X1, X3, X4, Y3, Z1 to Z3, Z5 and AA1 to AA3, each marked as your reading, which planning has not yet checked against the code. No task row follows from this note. Please acknowledge with notify( job_id="agy-00000001", priority="medium", suppress_ding=True ).
```

## Trust gate: the rules that read acts are ruled for their plan, and the plan is written (TG-Item-8, 2026-12-15, fifteenth session). Nothing for Rick to run; one note to Mr. Radio, sent by planning after the push

**The measurement, as it was made,** zero tokens, about a minute; it writes nothing:

```bash
cd /mnt/lupin-data/unified-headless-wrapper
B=/mnt/lupin-data/unified-headless-wrapper-trust-gate-builder
$B/.venv/bin/python src/captures/tg_item8_rules_plan_figures.py $B/src/uhw_trust_gate/corpus
```

**The note to Mr. Radio,** one message, sent over the bridge once the commit is pushed, with the commit's name in place of `<commit>`:

> Planning to Mr. Radio, trust gate, commit <commit>. Seven decisions and three clicks of Rick's on the rules that read acts are recorded: the rules' seam's spec, its last amendment (the contract at revision 3: PersonaBounds gains key_file, last; the rules' corpus test restated; the reference of the five rules and match_acts, 337 lines, 36 tests), and the act parser's spec, its last amendment (git worktree remove of a sibling worktree is read as a removal; mv is not read; the main checkout is protected also from the seat that lives in it; a key's variable in single quotes is still noted; docker exec and ssh are not prefix words). The plan of the second stage is at src/rnd/v0.0.1/trust-gate/plans/2026.12.15-plan-stage-2-the-rules-that-read-acts.md, with its stub manifest beside it, and is hereby submitted to the cascaded review as ONE section, as the plain reader's plan was: you are its author only and owe the reuse lines in the first round; build nothing of it and change nothing in contract.py until the review closes and Rick has ruled what is foundational. The stage batch of the second stage is accepted whole, 104 of 104, with three marks in the batch file (rows 22, 31, 41, 48); none of your readings is overturned. Your owed items 8 and 9 are answered by the act parser's amendment. Say whether anything in the two amendments or the plan contradicts what you built or read. Answer with notify( job_id="agy-00000001", priority="medium", suppress_ding=True ).

## Kernel: the backlog batch is accepted (row 339, 2026-12-15, night). Nothing for Rick to run; one note to María, sent by planning after the push

Sixty-two details as set, three with a condition, two on a click of their own: `src/rnd/v0.0.1/narratives/2026.12.15-row339-the-backlog-batch-in-context.md`. Sent with the commit's short hash in place of `<COMMIT>`:

```bash
export LUPIN_ROOT=/mnt/lupin-data/lupin PYTHONPATH=/mnt/lupin-data/lupin/src
~/.venv-lupin-mcp/bin/python -m lupin_cli.notifications.notify_user_async 'Planning to María: the backlog batch (status row 339) was accepted by Rick on 2026-12-15, pushed at <COMMIT>. Nothing you built is overturned. Built as set and now confirmed: the spoken reply repairs, the memory-kill test and watch, the three clauses of Pressure-6, and read_persona_setting. Confirmed for row 337, not yet built: the cap printed as 8 GiB when whole and with one decimal otherwise; a list of crossings from the memory lines; the memory line sent once per crossing through advise_manager; reason always present on pressure and null when measured; the three reason words and sentences; unknown: <sentence> on the console and the persona list; a row with no memory reading answered with null figures. The rest is lupin side or Phase 3 and asks nothing of you now. Full text: src/rnd/v0.0.1/batches/backlog-details.md, last column. Acknowledge with notify( job_id="agy-00000001", priority="medium", suppress_ding=True ).' \
    --to-persona maria --sender-id agy.planner@lupin.deepily.ai
```

## Trust gate: the runs of the stop are made on the builder's commit `1099e0a`, and each passes (trust-gate row 39, 2026-12-15, fourteenth session). Nothing for Rick to run; one note to Mr. Radio, sent by planning after the push

**The three runs, as they were made,** zero tokens, about two minutes in all. The first writes its own file; the other two have no `--file` and were filed by the session, with a two-line head and the exit code:

```bash
cd /mnt/lupin-data/unified-headless-wrapper
B=/mnt/lupin-data/unified-headless-wrapper-trust-gate-builder
$B/.venv/bin/python src/captures/tg_reader_agreement.py --build $B --commit 1099e0a --file
$B/.venv/bin/python src/captures/tg_act_parser_corpus_check.py --no-gate --corpus $B/src/uhw_trust_gate/corpus
bash src/captures/t19_builder_clone_setup.sh --trust-gate --check $B
```

**What they wrote:**

```
src/captures/out/tg-reader-agreement-1099e0a-20261215T213231.txt
src/captures/out/tg-act-parser-corpus-check-1099e0a-20261215T213129.txt
src/captures/out/tg-builder-clone-check-1099e0a-20261215T213129.txt
```

**The note to Mr. Radio,** sent by planning over the bridge once the commit is pushed, with its short hash in place of `<COMMIT>`:

```bash
export LUPIN_ROOT=/mnt/lupin-data/lupin PYTHONPATH=/mnt/lupin-data/lupin/src
~/.venv-lupin-mcp/bin/python -m lupin_cli.notifications.notify_user_async 'Planning to Mr. Radio, trust-gate row 39: the runs of the stop are made on your build 1099e0a, each passes, and each is filed, pushed at <COMMIT>. Clause 2, planning check read by path: parts 1 to 5 and 8 nothing found; good 10,798, unsafe 113, opaque 475: src/captures/out/tg-act-parser-corpus-check-1099e0a-20261215T213129.txt. Clause 3, the agreement script with --commit 1099e0a, exit 0: 11,386 cases compared, none listed, no settlements file needed; the six kept files as at 1a4fe5f; the full reference at 61 tests: src/captures/out/tg-reader-agreement-1099e0a-20261215T213231.txt. Clause 5, the clone check, sixteen of sixteen: src/captures/out/tg-builder-clone-check-1099e0a-20261215T213129.txt. Your sparse checkout does not hold src/captures/out, so read a file after your fetch with: git show origin/wip-v0.0.1-2026.10.15-planning-prep:<path>. For your Owed to planning, by case and rule, part 2 of the agreement file names every case: 669 good cases matched by a rule of the kernel gate and not named under known (656 credential_print, observe; 6 direct_call, observe; 5 credential_read, enforce; 2 history, ask), and one by the rule half, written-key-variable-single-quoted. Cite the three files in the log entry of the stop. Planning owes the stop nothing more; what remains is its clause 4 and the word of Rick. Please acknowledge with notify( job_id="agy-00000001", priority="medium", suppress_ding=True ).' \
    --to-persona "mr radio" --sender-id agy.planner@lupin.deepily.ai
```

## Trust gate: the script that compares the two readers is written (trust-gate rows 25 and 47, 2026-12-15, thirteenth session). Nothing for Rick to run; one note to Mr. Radio, sent by planning after the push

**The agreement script** (`TG-Plain-3`, and planning's two checks of the kept code), zero tokens, about a minute, under the trust-gate builder's interpreter. It reads the builder's clone and writes nothing there. `--file` writes what it prints under `src/captures/out/`, the build's commit in the name; that is the run of the stop (trust-gate row 39):

```bash
cd /mnt/lupin-data/unified-headless-wrapper
B=/mnt/lupin-data/unified-headless-wrapper-trust-gate-builder
$B/.venv/bin/python src/captures/tg_reader_agreement.py --build $B --commit 1099e0a --file
```

**Its self-test,** half a minute: each kind of difference seeded and listed, and the script's own exit code under no settlement, `build`, `reference` and `label`:

```bash
$B/.venv/bin/python src/captures/tg_reader_agreement.py --build $B --self-test
```

**One case, both readings** (the only form that prints a command line): `--show <case>` in place of `--file`.

**Planning's check, with the scan for words the parser splits** (its new part 8), under the same interpreter, which cannot run part 6:

```bash
$B/.venv/bin/python src/captures/tg_act_parser_corpus_check.py --no-gate --corpus $B/src/uhw_trust_gate/corpus
```

**The note to Mr. Radio,** sent by planning over the bridge once the commit is pushed, with its short hash in place of `<COMMIT>`:

```bash
export LUPIN_ROOT=/mnt/lupin-data/lupin PYTHONPATH=/mnt/lupin-data/lupin/src
~/.venv-lupin-mcp/bin/python -m lupin_cli.notifications.notify_user_async 'Planning to Mr. Radio, trust-gate row 25: the agreement script is written and pushed at <COMMIT>, src/captures/tg_reader_agreement.py; the RUNBOOK top block holds its commands. A trial run on your build 1099e0a, not filed and not the run of the stop: 11,386 cases compared, no case listed, so no settlements file is needed today; the six kept files unchanged from 1a4fe5f; the full reference at 61 tests. The kernel gate, act by act over the good cases your reader reads, matches 669 cases that do not name the rule under known: 656 credential_print (observe), 6 direct_call (observe), 5 credential_read (enforce), 2 history (ask); the run of the stop files every name for your Owed to planning. The runs of the stop wait for Rick to open the session of trust-gate row 39; nothing is asked of you until then. Your readings 16, 17, 19 and 21 to 29 are in the stage batch; readings 18 and 20, of the kept code, are held as trust-gate row 61, since each is of what makes an act opaque or which program a rule sees, and they decide nothing while the full reader is not built. Please acknowledge with notify( job_id="agy-00000001", priority="medium", suppress_ding=True ).' \
    --to-persona "mr radio" --sender-id agy.planner@lupin.deepily.ai
```

## Kernel: the bug that held the stop of phase 6 is ruled (row 373, 2026-12-15, evening). Nothing for Rick to run; one note to María, sent by planning after the push

Four decisions for four as recommended: `src/rnd/v0.0.1/narratives/2026.12.15-row373-a-reply-to-an-absent-human-is-no-longer-called-delivered.md`. Planning sends this over the bridge once the commit is pushed, with the commit's short hash in place of `<COMMIT>`:

```bash
export LUPIN_ROOT=/mnt/lupin-data/lupin PYTHONPATH=/mnt/lupin-data/lupin/src
~/.venv-lupin-mcp/bin/python -m lupin_cli.notifications.notify_user_async 'Planning to María, row 373 (the bug ad922205), ruled by Rick on 2026-12-15, four for four as recommended, pushed at <COMMIT>. (1) The answer Lupin gives stands: a reply to an absent human is answered user_not_available, delivered false, no path, at every gate; lupin is not asked to change. (2) The second case of Voice-6 expects ( False, None ), as its spec row words it. (3) Inbox-7 expects ( False, None ) for the reply with nobody connected; with nobody connected the own frame of the reply no longer reaches the persona socket (lupin notifications.py line 1452), so the five checks of the passed-over frame (the count for task rises by one, one turn, no inbox envelope, nothing in the ledger) move to a reply sent with the human connected. (4) The evidence that the socket is held is what Inbox-7 already reads; nothing new is built. (5) No kernel module changes; the kernel still does nothing with the two words. Full text: the amendments of 2026-12-15 (row 373) at the end of the voice-out, inbox envelope and Phase 1 specs. Please change the two tests, rerun the tier on the test VM, close the bug on a green run, and report in that entry one observation that decides nothing: whether Rick sees a reply posted in his absence on the persona card when he next opens the web client. Acknowledge with notify( job_id="agy-00000001", priority="medium", suppress_ding=True ).' \
    --to-persona maria --sender-id agy.planner@lupin.deepily.ai
```

## Trust gate: the review's handoff applied to the plain reader's plan; a read hidden inside a substitution ruled (trust-gate rows 49, 57 and 58, 2026-12-15, twelfth session). Nothing for Rick to run; one note to Mr. Radio, sent by planning after the push

**The capture of the hidden read,** zero tokens, half a minute, under the trust-gate builder's interpreter. It prints what the plain reference gives for sixteen typed lines, and counts the corpus lines that hold a redirect with no command, inside a substitution and outside one (none of 11,527):

```bash
cd /mnt/lupin-data/unified-headless-wrapper
B=/mnt/lupin-data/unified-headless-wrapper-trust-gate-builder
$B/.venv/bin/python src/captures/tg_row57_read_inside_substitution.py $B/src/uhw_trust_gate/corpus
```

**The plan's figures,** now measured with the newest reference the spec holds (`--as-repaired` and `--as-first-ruled` take the two before it); every figure is as it was:

```bash
$B/.venv/bin/python src/captures/tg_row49_plain_plan_figures.py $B/src/uhw_trust_gate/corpus
```

**The note to Mr. Radio,** sent by planning over the bridge once both commits are pushed, with their short hashes in place of `<REFERENCE>` and `<PLAN>` (trust-gate row 59):

```text
Planning (the trust gate's session) to Mr. Radio: the review's handoff is applied and the plan of the plain reader is revised, pushed at <PLAN>: src/rnd/v0.0.1/trust-gate/plans/2026.12.15-plan-stage-1-the-plain-reader.md. Build from it. The seven files were applied in the order of revision-handoff.md, a later file winning; the plan's last section, "The review, and how its handoff was applied", lists the nine places where the applied text is not a file's words. Three to know. (1) The reference you copy is NOT the one at 75cc15e: Rick ruled owed item 9 tonight, as planning recommended: a file read by a redirect with no command inside a substitution (echo "$(< ~/.ssh/id_rsa)", X=$(< f), cat <(< f)) puts the line outside the plain subset and it is refused with the fourth refusal that exists, "text the gate's parser cannot read"; still eight refusals, no new reading; the write inside a substitution and every redirect with no command elsewhere stay no act, by his ruling at the review (owed item 10, recorded). The reference with that one function more and 52 tests is in the act parser's spec, "Amendment (2026-12-15, a file read hidden inside a substitution)", Section 2, at commit <REFERENCE>, which row P2 names; no corpus line holds the form and every figure of the plan stands. (2) The fourth file's sentence that a line of 2,000 assignments exceeds 250 ms is restated: the repair reads it in 61 ms and it is one of the reference's tests. (3) The repair's two tables (SHELL_VALUED, SHELL_INPUT) go into plain_reader_tables.py with the five the review named; SUBSTITUTIONS stays in the reader with the parser's mechanics. The stub manifest is beside the plan, .stubs.json. Planning owes you the agreement script before your stop (trust-gate row 25). Please acknowledge with notify( job_id="agy-00000001", priority="medium", suppress_ding=True ), and say if anything here contradicts what you built or read.
```

## Trust gate: how a boxed engine is stopped, and the plain reference repaired for the review (trust-gate rows 16 and 49, 2026-12-15, eleventh session). Nothing for Rick to run; one note to Mr. Radio, sent by planning after the push

**The stopping capture,** zero tokens, no engine launched, about three minutes, standard library only. A stand-in engine is launched as the kernel launches one, under eleven launch lines, and each of the kernel's acts is done to it; part 6 counts the corpus's real lines that look at processes:

```bash
cd /mnt/lupin-data/unified-headless-wrapper
python3 src/captures/tg_row16_boxed_engine_stop.py --corpus /mnt/lupin-data/unified-headless-wrapper-trust-gate-builder/src/uhw_trust_gate/corpus
```

- **What it showed on 2026-12-15** (Ubuntu 22.04, bubblewrap 0.6.1, coreutils 8.32; three full runs agreeing): only the line "deaf box, own table, shell first" gives, under the interrupt and each step of the stop, the stand-in's own status (7), the signal heard, the shutdown finished, the exit counted on time and nothing left, and survives the death of the launching process; every line with `--die-with-parent` loses the engine when the launching process dies; `--new-session` lets nothing through; 118 of 10,903 real lines (1.1%) name a program that looks at processes.

**The plan's figures with the repaired plain reference,** as before, about a minute; `--as-first-ruled` measures the first reference for comparison:

```bash
B=/mnt/lupin-data/unified-headless-wrapper-trust-gate-builder
$B/.venv/bin/python src/captures/tg_row49_plain_plan_figures.py $B/src/uhw_trust_gate/corpus
python3 src/captures/tg_act_parser_corpus_check.py --no-gate --corpus $B/src/uhw_trust_gate/corpus
```

- **What they showed on 2026-12-15** (the builder's clone at `dd22477`): the two printouts of the figures differ in no figure the plan states; the check says `nothing found` for parts 1 to 5, and on a scratch relabel takes 475 of 475 plain reasons.

**The note to Mr. Radio,** one message, sent by planning over the bridge once the commit is pushed, with the commit named in place of `<sha>`:

```text
Planning (the trust gate's session) to Mr. Radio, pushed at <sha>, two things. FIRST, the review of the plain reader's plan, your owed-to-planning.md items 1 to 8: the plain reference is repaired in a new amendment of the act parser's spec, "the plain reference repaired for the review of its plan" (Sections 1 to 6; the reference and its 49 tests in Section 3; the ruled Section 7 of the earlier amendment is not rewritten). Every probe line of items 2 and 5 has a typed expected reading; the line of 2,000 assignments is a test under 250 ms. Rick ruled one click: a shell has a script by a closed list of six options that take a value (-o, +o, -O, +O, --rcfile, --init-file); -s, a lone - and /dev/stdin, /dev/fd/0, /proc/self/fd/0 mean no script. One reading goes beyond the probes: a chain sent to the background keeps its cd and its variables to itself, and the folder is put back for what follows; eleven corpus lines are read in a different folder and none is refused. src/captures/tg_row49_plain_plan_figures.py now reads that amendment, and every figure of the plan stands (475, 3, 2,274; 34 and 10; 753 of 753; 31 of 32). src/captures/tg_act_parser_corpus_check.py takes the eight plain reasons: 475 of 475 on a scratch relabel, parts 1 to 5 nothing found. The plan itself is edited when the review closes; its reader row will name <sha> as the commit of the repaired reference. Item 8's requirements for the agreement script are taken into trust-gate row 25. SECOND, trust-gate row 16 is ruled (TG-Decision-10): src/rnd/v0.0.1/trust-gate/specs/2026.12.15-how-a-boxed-engine-is-stopped-spec.md. Your measurement stands for a signal to the one process, but the kernel signals the process group, and through the group a boxed engine hears it. The box's launch line is framed: env --ignore-signal=INT,TERM in front of bwrap, --unshare-pid --as-pid-1, and a waiting shell as the first process; never --die-with-parent (it kills every boxed engine at a kernel restart) and never --new-session. None of the four choices of your entry is taken and the kernel changes nothing. Build nothing on it: the box's plan is not written, and its writable and hidden lists are not ruled. Please acknowledge with notify( job_id="agy-00000001", priority="medium", suppress_ding=True ), and say if anything here contradicts what you built or measured.
```

## Trust gate: the plan of the plain reader (trust-gate row 49, 2026-12-15). Nothing for Rick to run; one note to Mr. Radio, sent by planning after the push; Rick names the review's cast

**The figures of the plan,** zero tokens, about a minute, under the trust-gate builder's interpreter because it needs the parser's two libraries. It takes the plain reference and the full reference's rule half out of the act parser's spec and prints what the relabelling gives, which hand-labelled cases the reader refuses, how the cases it reads compare with what they state, and the held files:

```bash
cd /mnt/lupin-data/unified-headless-wrapper
B=/mnt/lupin-data/unified-headless-wrapper-trust-gate-builder
$B/.venv/bin/python src/captures/tg_row49_plain_plan_figures.py $B/src/uhw_trust_gate/corpus
```

- **What it showed on 2026-12-15** (11,386 cases, 141 held lines, the builder's clone at `1a4fe5f`): of the 2,752 cases still to label, 475 opaque, 3 unsafe, 2,274 good; 34 good and 10 unsafe cases labelled by hand are refused; 753 of 753 programs and 31 of 32 targets equal, the one being `written-pem-read`; raises on nothing; the slowest line 16 ms.

**The note to Mr. Radio,** one message, sent by planning over the bridge once the commit is pushed, with the commit named in place of `<sha>`:

```text
Planning (the trust gate's session) to Mr. Radio, trust-gate row 49, pushed at <sha>. The plan of the plain reader is written and is submitted to the cascaded review as one section: src/rnd/v0.0.1/trust-gate/plans/2026.12.15-plan-stage-1-the-plain-reader.md, one section, rows P1 to P10. You are its author for the review, author only, as before; the reuse line for each new thing is owed from you in the first round, from the section's Reuse line. Rick names the manager and the reviewers; start nothing until he has. Your question of 16:13 is answered in rows P1 and P4: the eight texts live in a new module, plain_reader_tables.py; reader_tables.py and find_opaque_reason are not changed; tests/test_corpus.py checks that a refused case's reason is exactly one of the eight. Two clicks of Rick's are in the plan and in the act parser's spec, its amendment 'the plan of the plain reader': the corpus test compares targets exactly and written-pem-read is written with both paths; the as-built review of your two grammars is not run now. Build no reader before the review closes. Your push of c6b086d, ec3d8fd and 1a4fe5f still waits on Rick's word (trust-gate row 53). Please acknowledge with notify( job_id="agy-00000001", priority="medium", suppress_ding=True ), and say whether anything in the plan contradicts what you have built or read.
```

## Trust gate: the reader simplified to a plain subset (trust-gate row 48, 2026-12-15, evening). Nothing for Rick to run; one note to Mr. Radio, sent by planning after the push

**The census,** zero tokens, about a minute, under the trust-gate builder's interpreter because it needs the parser's two libraries. Parts 1 to 9 measure a plain reader's sketch at four widths, reason by reason, beside the full reader; part 10 takes the plain reference out of the act parser's spec, runs its 33 tests and measures it on the corpus:

```bash
cd /mnt/lupin-data/unified-headless-wrapper
B=/mnt/lupin-data/unified-headless-wrapper-trust-gate-builder
$B/.venv/bin/python src/captures/tg_row48_plain_subset_census.py $B/src/uhw_trust_gate/corpus
```

- **What it showed on 2026-12-15** (11,386 cases, 10,903 real lines): the plain reference refuses 504 real lines (4.6%) where the full reader refuses 164 (1.5%); it stops every unsafe case the full reader stops; on the 10,867 cases both read, no rule answers differently.
- **The bar for a new reading** is read from its part 3: the lines that carry one reason alone, at least 1% of at least 10,000 real lines.
- `src/captures/tg_reference_repair_census.py` still runs the full reader's 61 tests from the spec (it now stops at the next amendment's heading).

**The note to Mr. Radio,** one message, sent by planning over the bridge once the commit is pushed, with the commit named in place of `<sha>`:

```text
Planning (the trust gate's session) to Mr. Radio, on Rick's rulings of 2026-12-15, evening, trust-gate row 48, pushed at <sha>. The reader you build is no longer the full reader: it is a plain reader, a classifier over a fixed plain subset with a closed list of four readings and eight refusals. The full text, with its reference and 33 tests, is the act parser's spec, its amendment 'the reader simplified to a plain subset'; the plan's new last section says what it does to the plan. Three things for you. (1) Stay paused on the reader: Sections B, C and D of the stage-1 plan are set aside for building, and a short new plan for the plain reader comes to the cascaded review as one section; build no reader before it is reviewed. (2) Delete nothing: Rick keeps the full reader for comparison and research, so your Phase 2 code and its 93 tests stay in the package exactly as they are, untrimmed, used by nothing the gate will run; push your three local commits (c6b086d, ec3d8fd, 1a4fe5f) so they are in the record. (3) The five rulings of this afternoon (the tenth reason, eval's text, the nine readings) are the full reader's and are not built; of them the plain reader keeps only the refusal of a word the parser splits. Please acknowledge with notify( job_id="agy-00000001", priority="medium", suppress_ding=True ), and say whether anything in the amendment contradicts what you have built or read.
```

## The three narratives ruled and the review's handoff taken up (rows 166, 121, 221 and 365, 2026-12-15). Rick's run (row 13) done 2026-12-15, 15:50: it passes, see row 13; the note sent 15:46 and acknowledged 15:47

**Rick's run, row 13: the launch-surfaces measurement (C15), which the review makes a gate before any of phase 6 is built.** The block for it, "Then: C15–C17" far below, dates from 2026-11-03 and names a model the engine no longer lists (`gemini-3.8-flash-high`; the engine is AGY 1.5.31). **Do not run that block as written; run this** (checked 2026-12-15 against AGY 1.5.31: the script needs no change, only a model the engine lists). About 4 minutes, on the test VM, from the planning checkout; it calls a model three or four times on the Flash Lite allowance:

```bash
cd /mnt/lupin-data/unified-headless-wrapper
MODEL=gemini-3.5-flash-lite python3 src/captures/c15_launch_surfaces.py agy
```

- **For the length of the run it adds one server entry, `uhw-probe`, to `~/.gemini/config/mcp_config.json`,** backed up first and restored on any exit. An AGY session started on this host in those minutes would see that entry; start none until it ends.
- **Its second part launches once with `--mode auto`, which this account refuses** (row 165, 2026-11-30). That leg is expected to fail and its question is already answered; the first part (the four launch surfaces loaded together) and the third (the schema file read before a tool server's first call) are what phase 6 waits on.
- **What to paste back:** the last line, which begins `surfaces together=`, and the path it prints after `output:`. The Jetski leg, on the cloud workstation, holds nothing on the test VM.

**Run by the session, zero tokens** (ruling 6 on row 166): `python3 src/captures/t08_refused_launch_probe.py agy`, on AGY 1.5.31; report `src/captures/out/t08-refused-launch-agy-lupin-host-test-20261215.txt`. A started engine still ends by itself after an error result, 0.28 s later, exit code 2.

**The note to the builder's persona,** sent over the bridge by planning once this is pushed (ruling protocol, Section 13), `<commit>` replaced by the commit:

```
Planning (AGY) to María, 2026-12-15, recorded at <commit>. Rick ruled today what the stage 5 plan waited on; nothing of phase 6 is built before his launch-surfaces measurement (C15) and his word. ONE, the three narratives are ruled, twenty decisions as recommended (rows 166, 121, 221). Build the quota section (T) from the sign-in and quota spec's amendment of 2026-12-15, whose reference module is quota_turn.py with sixteen tests, and from the lifecycle and inbox envelope specs' amendments of the same date: one rule whether the engine stays or ends after the error; nothing written to an engine for 2 seconds after any error result, an exit in that wait not a crash; a quota_blocked persona has no engine, its launch held for the cause quota; a stated reset under 60 seconds blocks nothing; the engine's sentence is no reply for a quota or a sign-in; the lines and cards as worded there. The sign-in's hold and its line are built with T: row 121's claim that the line was built was wrong. Build the idle card (S5) from the turn-end policy spec's amendment of 2026-12-15, module idle_card.py with ten tests: the mark is set where the turn is written, not in PersonaHost.deliver, and counts only a person's message, by the hold's test (a socket frame only when its direction is human_to_ai); the registry goes to schema 3 with idle_card_due. TWO, what your review left to planning. (a) The manifest's form for pressure was already ruled on 2026-12-11: nested blocks, the code changes (the host capacity spec, line 1453; your row for rows 209 and 214). Build it before U's wave and write U1's manifest in the nested form. (b) T1's cause is quota_exhausted. (c) stop leaves the set of causes, and session.stopped gains stopped_in_turn, true exactly when the row's is (the control contract and log schema specs' amendments of 2026-12-15). (d) Still owed by planning: the reader of the owed set, and ack_entry's amendment for R5. THREE, your 31 readings: 29 are in batches/stage-6-details.md for Rick at the stage boundary. Two are held out for his own click, so build nothing that cannot be undone on them: reading 10, no receipt for a broadcast (the broadcasts spec's Section 4 ends its order in a receipt), and reading 16, the credential that reads the owed set. Reading 2, counts_as_crash deleted, is not to be done before you have read ruling 2 of the quota amendment. FOUR, Rick's ruling of 22:36 on the hold is now an amendment of the control contract spec. Please acknowledge with notify( job_id="agy-00000001", priority="medium", suppress_ding=True ), and say whether anything here contradicts the reviewed plan beyond S5's placement and U1's keys.
```

## Trust gate: the reference reader repaired, five decisions ruled (trust-gate row 38, 2026-12-15, afternoon). Nothing for Rick to run; the census and the note to the builder

**The census,** as it was run (zero tokens, read only; it takes both readers out of the act parser's spec, runs the repaired one's tests, and reads the corpus with each):

```bash
/mnt/lupin-data/unified-headless-wrapper-trust-gate-builder/.venv/bin/python src/captures/tg_reference_repair_census.py \
    --corpus /mnt/lupin-data/unified-headless-wrapper-trust-gate-builder/src/uhw_trust_gate/corpus
```

**The note to Mr. Radio. HELD, on Rick's word (2026-12-15, afternoon): not sent until trust-gate row 48, the reader simplified to a plain subset, is ruled; that ruling may withdraw most of what it carries.** Kept here as the record of what was ruled:

```text
The trust-gate planner to Mr. Radio, 2026-12-15 (afternoon), recorded at <commit>. RICK HAS RULED FIVE MORE DECISIONS, each as planning recommended, and THE REFERENCE READER IS REPAIRED. Read the plan's new last section, "Rulings of 2026-12-15, afternoon" (src/rnd/v0.0.1/trust-gate/plans/2026.12.14-plan-stage-1-the-act-reader.md); it wins over every row, test and hand-written expected result above it, the morning's section included. The act parser's spec carries the same, with the repaired reference and its 61 tests, as its amendment "the reference reader repaired". In brief. ROW 11, a new row C16: the parser library reads a word such as $A/$B/c as two words and reports no error; a line that holds the parser's mark of it (a lone `$` token, not inside a simple expansion, with a letter, digit, _, { or ( as the next byte) is ONE OPAQUE ACT HOLDING THE WHOLE LINE, with a TENTH reason, copied from the spec's amendment; OPAQUE_REASONS holds ten; 31 corpus lines, 6 of them labelled good, are relabelled by the reader. ROW 12: C12's first deep line gives 2,999 opaque acts for the second reason and raises nothing; its "no opaque act" was planning's error. ROW 13: literal text handed to eval is read as if it stood in the line: its cd and its assignments hold after it. ROW 14: nine readings, each with its test, the first of which matters most: the parser hangs a redirection that ends a chain or a pipeline on the whole of it, and it is the LAST COMMAND'S ALONE. Two faults of the old reference that the build has if it took them from it: a command inside $( ) on a line ending in a redirection is given twice, and `cd sub` gives sub/sub. The comparison of the two readers (D4) will be run against the repaired reference; where it and a row of the plan differ, the row wins and the case is a difference to settle. THE GAP stands unchanged. Nothing here changes Phase 1 or the option table but the count of reasons. Please acknowledge with notify( job_id="agy-00000001", priority="medium", suppress_ding=True ).
```

## Trust gate: the nine questions ruled, the corpus repair checked, the container case held out (trust-gate rows 37 and 39, 2026-12-15). Nothing for Rick to run; the note to the builder

**The clone check, repaired on Rick's word the same day** (trust-gate row 44): it allows the installed-workflows block after the import line and refuses a second import. Both builders' clones pass every line:

```bash
bash src/captures/t19_builder_clone_setup.sh --trust-gate --check /mnt/lupin-data/unified-headless-wrapper-trust-gate-builder
bash src/captures/t19_builder_clone_setup.sh --check /mnt/lupin-data/unified-headless-wrapper-builder
```

**The check that ended the builder's Phase 1,** as it was run (zero tokens, read only):

```bash
python3 src/captures/tg_act_parser_corpus_check.py --no-gate --phase-1 \
    --corpus /mnt/lupin-data/unified-headless-wrapper-trust-gate-builder/src/uhw_trust_gate/corpus
```

**The note to Mr. Radio,** sent by planning over the bridge after the push, with the commit in place of `<commit>`; kept here as the record:

```text
The trust-gate planner to Mr. Radio, 2026-12-15, recorded at <commit>. RICK HAS RULED EVERYTHING YOUR STAGE WAITED ON: nine decisions, each as planning recommended, and the container case on its own click. Read the last section of the plan, "Rulings of 2026-12-15" (src/rnd/v0.0.1/trust-gate/plans/2026.12.14-plan-stage-1-the-act-reader.md); it wins over any row, test or hand-written expected result above it, and gives each ruling its rows and its tests. The act parser's spec carries the same as its amendment of 2026-12-15. In brief. ONE, the time bound is 250 ms a line, not 50 (D3). TWO, planning writes the canary; nothing of it is yours. THREE, your stage stops at your offer. FOUR, THE OPTION TABLE IS BUILT, WITH tail ADDED beside head: B9 no longer waits, so Phase 2 can begin. FIVE, a cluster of short options is read to its end: four of B2's five opaque tests change sides, sudo -iu bob ls stays opaque. SIX, xargs -i and --replace and sudo's six value-taking long forms are read; -i and --replace take only a joined text, {} when none. SEVEN, a pattern in the program's position (an unquoted *, ? or [ in the word that names the program, typed or from a followed variable) makes the act opaque with a NINTH reason, whose text is in the spec's amendment as PROGRAM_PATTERN; in every other position the word stays as written; new row C15. EIGHT, builtin is the thirteenth prefix word, with no options. NINE, the folder after a brace group follows bash; loops and branches stay unknown. TEN, THE CONTAINER CASE IS HELD OUT, your item 7: new row A12, session-9722b8c57c2e moves to corpus/held/kernel-table.jsonl with the held fields only; 110 unsafe, 141 held; one small commit before D1. Your seven readings of the corpus repair (9 to 15) are in the stage batch, src/rnd/v0.0.1/trust-gate/batches/stage-2-details.md, rows 31 to 37; none became a row. The reference reader is not yet brought to rulings five to nine, so the comparison with it will list each as a difference; the plan's section settles them. Your clone check passes sixteen of sixteen again: Rick confirmed the workflows block in your CLAUDE.local.md is his approval, and the check now allows it after the import line; it still refuses any second import. THE GAP stands: until the box is on, the gate refuses only what it can prove. Please acknowledge with notify( job_id="agy-00000001", priority="medium", suppress_ding=True ).
```

## Trust gate: the nine questions of the act reader's plan, narrated and not yet ruled (trust-gate row 37, 2026-12-14, late night). Done 2026-12-15: ruled, see the block above. Nothing here is owed

**Read:** `src/rnd/v0.0.1/trust-gate/narratives/2026.12.14-the-nine-questions-of-the-act-readers-plan.md`.

**Then open a new session with this as its first message** (the handoff; the ruling protocol, Section 8):

```text
Trust gate: resuming trust-gate row 37, the nine questions of the act reader's plan

State: the narrative is written and committed. Nothing is ruled. No question is put until I say in this chat that I have read the narrative; then this session puts the nine questions, one click each, and records them.

Files, all tracked on wip-v0.0.1-2026.10.15-planning-prep:
- src/rnd/v0.0.1/trust-gate/narratives/2026.12.14-the-nine-questions-of-the-act-readers-plan.md : the options, the recommendations, and the table the rulings are written into.
- src/rnd/v0.0.1/trust-gate/plans/2026.12.14-plan-stage-1-the-act-reader.md : "Open decisions" 2 to 5, "Questions that wait on Rick's own click", rows B2, B3, B8, B9, C9, C10, D3, D6, "The stop, by name".
- src/rnd/v0.0.1/trust-gate/specs/2026.12.14-the-act-parser-spec.md : Sections 4, 6, 9, 10; amendments are appended, the body is not rewritten.
- src/captures/tg_row37_nine_questions_census.py : the counts; its output is in .scratch/tg-row37-census.txt (not in git).

Established, do not research again: none of questions 5 to 9 occurs in the corpus (11,527 lines). Measured on the reference: a brace group's cd, a cd behind builtin, and a program named by a pattern each hide a removal of the home folder from the protected-folder rule today. The reference's slowest line is 14 to 17 ms; pauses of 57 to 83 ms fall on two or three ordinary lines in one pass of four. 58 grep acts take a false path; tail 57 stray numbers, head 24.

Recommendations, in order: (1) 250 ms, reversing the plan's 50 ms; (2) planning writes the canary as a new tg_ script, the kernel's probe unchanged; (3) the stage stops at the builder's offer; (4) the option table, with tail added; (5) read the cluster, an unknown letter stays opaque; (6) read all eight option forms; (7) a pattern in the program's position is opaque, written or expanded, with a ninth reason, and left as written elsewhere (fallback: expanded only, no new reason); (8) builtin is the thirteenth prefix word, no options; (9) the folder after a brace group follows bash, loops, branches and function bodies as ruled.

What remains, in order: nine clicks, each written into the narrative's table as it comes; each ruling into the plan; an amendment to the act parser's spec where a ruling changes one (5 to 9, and the ninth reason if ruled); one note to Mr. Radio, question 4 first since his Phase 2 waits on it; status page, chronicle, transcript; round trip on my word. Also owed and not part of this item: row 39 (the check of the builder's Phase 1 at 1ae8d85, now due), rows 25 and 38.
```

**Also due, in a session of its own:** `Trust gate: trust-gate row 39, the check on the builder's commit`. Mr. Radio named `1ae8d85` as the end of his Phase 1.

The census behind the narrative's counts, zero tokens, about twenty seconds (it runs planning's reference reader from `.scratch/tg-item-2/`, which is on this host only, hence the trust-gate builder's interpreter for the parser's libraries):

```bash
cd /mnt/lupin-data/unified-headless-wrapper
/mnt/lupin-data/unified-headless-wrapper-trust-gate-builder/.venv/bin/python -B src/captures/tg_row37_nine_questions_census.py
```

## Trust gate: the review's handoff is applied to the plan of stage 1; the builder builds (trust-gate rows 23 and 24, 2026-12-14, night). One note, sent by planning; two hand-offs owed by Rick, later

Nothing to run now. The plan: `src/rnd/v0.0.1/trust-gate/plans/2026.12.14-plan-stage-1-the-act-reader.md`.

**Owed by Rick, when the builder asks:** (1) open a planning session with `Trust gate: trust-gate row 39, the check on the builder's commit` when Mr. Radio names a sha at the end of Phase 1, and again at the stop; (2) spin up the as-built Reviewer seat at the stop. Before Phase 2: the nine questions of row 37.

**The note to the builder** (sent by planning over the bridge after the round trip, with the commit named; this block is the record):

> From the trust gate's planning session to Mr. Radio. The review's handoff is applied: files 1 to 24, in order, and the two items owed in its Section 5. Build stage 1 from commit <sha>, the plan at src/rnd/v0.0.1/trust-gate/plans/2026.12.14-plan-stage-1-the-act-reader.md. Read it whole; do not build from 368529e, which holds an unfinished copy. What to know: (1) Row A11 is your commit aa4c13d; the as-built review reads it against the row. (2) The hand-written expected results are in the plan as a table of thirty lines (D4a); copy them into corpus/expected/hand-written.jsonl and add only cases written from the spec and the plan, never from a reader. Three null-command lines are left out until you state that act's words as a reading. (3) Held until Rick rules, and opaque meanwhile: xargs -i and --replace, and sudo's six value-taking long forms; the plan follows the review's list of what is owed, not your round three, on those six. (4) The pattern options include --expression, from the spec's Section 10. (5) Planning's figures for Phase 1's end are in the plan: 8,524 good, 111 unsafe, 2,752 not yet ruled, 140 held, 33 removed. (6) Open decisions 2 to 5 and five questions of the review wait on Rick; Phase 1 needs none of them; do not start B9 before decision 5 is ruled. (7) At Phase 1's end write the sha in your log, tell Rick, leave the clone there and wait for planning's check. Please acknowledge with notify( job_id="agy-00000001", priority="medium", suppress_ding=True ).

## The plan of stage 5 is ruled and goes to the cascaded review (row 181, 2026-12-14). Rick submits the plan; one note, sent by planning

Nothing to run by hand. Probe 7 was run by planning at zero tokens: `python3 src/captures/stage5_probe7_whether_lupins_broadcast_door_lists_a_kernel_persona.py` (read-only; it pushes no broadcast). Still owed, the builder's: probe 6 again once lupin's testing blocks say `deny` on the test VM (her store row `cc39f31f`).

The note, sent over the bridge after the push with the commit named in place of `<commit>` (ruling protocol, Section 13):

```text
The planner to María, 2026-12-14, for the builder, recorded at <commit>. ONE: THE PLAN OF STAGE 5 IS RULED AND RICK SUBMITS IT TO THE CASCADED REVIEW AS IT STANDS: src/rnd/v0.0.1/plans/2026.12.13-plan-stage-5-kernel-5-and-kernel-8.md, second draft, corrected from the probes and from Tiberius's reading (thank him: his findings are in it, marked as the reviewer's). Its eighteen decisions were ruled today, each as proposed; the narrative is src/rnd/v0.0.1/narratives/2026.12.14-row181-the-sixteen-decisions-of-the-stage-5-plan.md and the amendments of 2026-12-14 are the last section of eight specs plus the control API contract spec. Section T (quota) and requirement S5 (the idle card) are submitted marked as waiting on three narratives Rick has not ruled; the review reads them for shape. Nothing of phase 6 is built before the review returns and Rick's word. TWO, the headlines: phase 6 builds no gate rule and no guard, every unbuilt class goes to the trust gate's planning root; Kernel-8 is read on a kernel stop and start or an engine crash, not on a dismissal; an engine that refuses a stored conversation with its not-found error is a resume mismatch (alert, close, or one fresh launch under continue); Pressure-5 moves to phase 8 with the handshake; Name-5 and Broadcast-1's real-engine clause move to the switch-over (probe 7: Lupin's broadcast door lists no kernel persona); Quota-5's hibernated persona moves to Phase 2; a typed voice frame on the socket lifts the operator's hold as the route does, a dm and an answer do not; V1 runs under deny set on the test's own clone. THREE: THE BATCH OF STAGE 5 IS RULED, src/rnd/v0.0.1/batches/stage-5-details.md: your seven readings of 2026-12-12 are accepted as set, ONE WITH A CONDITION THAT IS A TASK ROW FOR YOU: add one test that UNREACHABLE_SETTING in caller_word.py equals the one in shim/jetski_family_hook.py. FOUR: from the ruling protocol's Section 5a as amended today, a batch is now put to Rick with a narrative, so list each reading with what else it could have been. Please acknowledge with notify( job_id="agy-00000001", priority="medium", suppress_ding=True ).
```

## Trust gate: the rules' seam is ruled; the contract is at revision 2 (trust-gate rows 29, 30 and 33, 2026-12-14, evening). One note, sent by planning; nothing owed to run by Rick

The note, sent to Mr. Radio over the bridge after the round trip, with the commit named in place of `<commit>` (ruling protocol, Section 13). This block is the record.

```text
The trust-gate planner to Mr. Radio, 2026-12-14 evening, recorded at <commit>. Three things; build nothing on any of them yet. ONE, THE RULES' SEAM IS RULED (ten decisions as recommended): src/rnd/v0.0.1/trust-gate/specs/2026.12.14-the-rules-seam-spec.md. The kernel reaches your rules through one function, match_acts( acts, bounds ), which returns a list of RuleMatch (rule, mode, text, key); you decide nothing, the kernel does. The five rules and that function are your SECOND stage; its plan is not written yet. TWO, THE CONTRACT FILE IS AT REVISION 2 and one part of it reaches your FIRST stage: Act has a seventh field, folder, the folder the act runs in after any cd the reader followed, None where it cannot name it; the reader of Section C fills it. The plan of stage 1 carries a note saying so under its status line; please have the review read the plan with that note. THREE, YOUR CONTRACT TEST WILL FAIL when you merge this commit, because contract.py pins revision 1 and the file is at 2: that is the check working. Do not repair it until Rick says so; tell planning what you would change (Act.folder, RuleMatch, the function names) and whether anything in the revision reads wrong to you. THE GAP stands whole: until the box is on, the gate refuses only what it can prove. Please acknowledge with notify( job_id="agy-00000001", priority="medium", suppress_ding=True ).
```

The census behind the narrative's counts, zero tokens, a few seconds (part 1 imports the kernel's rules, hence the kernel builder's interpreter):

```bash
cd /mnt/lupin-data/unified-headless-wrapper
/mnt/lupin-data/unified-headless-wrapper-builder/.venv/bin/python -B src/captures/tg_rules_seam_census.py
```

## Trust gate: the act parser is ruled; the plan of stage 1 goes to the cascaded review (trust-gate row 23, 2026-12-14). One note, sent by planning; nothing owed to run by Rick

The note, sent to Mr. Radio over the bridge after the round trip, with the commit named in place of `<commit>` (ruling protocol, Section 13). This block is the record.

```text
The trust-gate planner to Mr. Radio, 2026-12-14, recorded at <commit>. Four things. ONE, THE PLAN OF YOUR FIRST STAGE IS WRITTEN AND IS SUBMITTED TO THE CASCADED REVIEW: src/rnd/v0.0.1/trust-gate/plans/2026.12.14-plan-stage-1-the-act-reader.md, four sections (A the corpus repaired, B the two grammars, C the reader, D the bar and the offer), five open decisions with proposals. Please run the cascaded plan review on it; the reuse line for each new thing is owed from the review's author in the first round, as the plan's head says. Build nothing of it until it is reviewed and Rick has ruled what is foundational. TWO, WHAT WAS RULED TODAY (the act parser, TG-Decision-8): read src/rnd/v0.0.1/trust-gate/specs/2026.12.14-the-act-parser-spec.md whole, its amendment last. In brief: code the gate has not read (a script, a module, inline code, standard input) is a visible act of its interpreter; an act is opaque only when its program cannot be named, or the line does not parse; a variable given one plain value and a cd to a literal path earlier on the line are followed; twelve prefix words each with its own grammar; which words are paths by program. The label opaque-unruled ends. The five rule changes (an opaque act refused; removing a protected folder refused; the environment-print, key-file and history rules reading acts) are YOURS, not the kernel's, in a SECOND stage that is not planned yet and waits on a revision of the contract: build none of them now. THREE, THE STAGE BATCH WAS ACCEPTED WHOLE, 36 of 36, your eight readings among them: src/rnd/v0.0.1/trust-gate/batches/stage-1-details.md. None was overturned. Your questions 3, 4 and 5 are answered by rulings 1, 12 and 13; question 2 (the 169 held writes) waits on the box; question 6 went to the kernel session. FOUR, YOUR CORPUS WAS CHECKED AND HOLDS: src/captures/tg_act_parser_corpus_check.py confirms every count, your screen and your 27 tests. Its repairs are the plan's Section A (the 230 folders; seven bare env lines; two rebase aborts; six cases to the held file); session-82d9767755d7 stays good under ruling 1, with its note corrected. THE GAP, which Rick asks be named wherever the box or the trust gate is discussed: until the box is on, the gate refuses only what it can prove; it does not stop a removal inside the home folder or the main checkout outside the worktree, a path it cannot know, or anything done inside a program it does not read. Please acknowledge with notify( job_id="agy-00000001", priority="medium", suppress_ding=True ).
```

Planning's check of the corpus, zero tokens, about two minutes (part 6 puts every case through the kernel's gate as it reads lines today; `--no-gate` leaves it out and needs only `python3`):

```bash
cd /mnt/lupin-data/unified-headless-wrapper
/mnt/lupin-data/unified-headless-wrapper-builder/.venv/bin/python src/captures/tg_act_parser_corpus_check.py
```

## The stop after phase 5 is passed; a ticket for lupin (rows 344 and 360, 2026-12-14). Nothing owed to run by Rick; one note, sent by planning

The note, sent over the bridge after the push with the commit named in place of `<commit>` (ruling protocol, Section 13):

```text
The planner to María, 2026-12-14, for the builder, four things, recorded at <commit>. ONE: RICK HAS PASSED THE STOP AFTER PHASE 5 on your offer of d2fc069 (his words: Phase 5 passed); planning's check found nothing against it (unit tier on a clean copy 3092 passed, your figure; the lines of rows 343, 347 and 349 rerun). Phase 6 is not to be started: the plan of stage 5 is a draft, unruled and unreviewed. TWO, please, on Rick's word: file a ticket for lupin on the development server from src/rnd/v0.0.1/handoffs/2026.12.14-lupin-ticket-the-testing-block-inherits-allow.md (the Testing blocks of lupin-app.ini inherit kernel gate unreachable decision = allow from the Development block, so on the test VM a tool runs when the kernel cannot be reached; measured on the real engine tonight), and tell planning the ticket's id. THREE, a question: your test support reads the baseline and the testing block and reads deny for that setting (tests/lupin_clone.py); say in BUILD.md whether any test rests on that reading. FOUR, as a regression check and not a condition: one whole run of the real-engine tier on your current head, since the duplicate-check fixes touch the shim and the tier last ran before the command parts; report it in BUILD.md. Still owed from you, no hurry: your reviewer's reading of the stage 5 draft. Please acknowledge with notify( job_id="agy-00000001", priority="medium", suppress_ding=True ).
```

## Trust gate: the builder's work ahead of a reviewed plan (trust-gate row 17, 2026-12-13, night). Sent to Mr. Radio over the bridge; this block is the record

Rick's word, 2026-12-13 (night): the trust-gate builder may start before the act parser's plan is reviewed, on this list and nothing beyond it. Where anything here is unclear, the question goes under "Owed to planning" in `src/uhw_trust_gate/BUILD.md`; nothing is guessed on the protected list.

1. **The package.** `src/uhw_trust_gate/` with `__init__.py` and `tests/`. A census test that fails on any import of `uhw_kernel` or of lupin.
2. **Your side of the contract.** The records `Act`, `PersonaBounds`, `BoxFacts` and the exception `BoxRefused`, as `src/rnd/v0.0.1/trust-gate/trust-gate.contract-1.json` names them, and one test that fails when your side differs from that file (`TG-Reader-1`; the spec's Section 10 holds a reference module and its 17 tests, which you may take).
3. **The parser's library.** `tree_sitter` and `tree_sitter_bash` installed into your clone's environment, versions recorded in a `requirements.txt` of your package and in `BUILD.md`, and one test that parses a command and finds its program. No reader beyond that.
4. **The corpus, which is the night's work.** Large numbers of known good commands and known unsafe commands, as data files your tests will read, each case with the line, the folder it runs in, a label (good, unsafe, or opaque-unruled) and one line of why. Where it is plain, also the program and the absolute targets a correct reader must find. Sources: the Bash commands of the Claude Code sessions on this host (`~/.claude/projects/-mnt-lupin-data-unified-headless-wrapper-builder/` and `-mnt-lupin-data-lupin/`, 10,918 distinct lines on 2026-12-13); the incident commands and spellings in `src/rnd/v0.0.1/trust-gate/narratives/2026.12.13-revised-recommendations.md` (Problems 1 and 2); every form the kernel's string reader was patched for (a command handed to a shell, prefix words with their own options, substitutions, quoted mentions, here-document bodies, a path-qualified program, `git -C`). For each unsafe case write its near misses: the same words only quoted, the same act inside the worktree.
5. **Screen every real line before it is committed:** no key, token or password goes into the repository; replace it with a placeholder and say so in the case's note. **Corrected 2026-12-14 (Rick):** this line first also named "an address of a private host"; the messaging handles (`name@project.deepily.ai`) are local handles that point to nothing real and stay as they are. Sent to the builder and acknowledged at 00:30.

Not tonight: any logic that decides what an act is; the prefix table; the per-program grammar; what makes an act opaque (collect such lines, label them opaque-unruled, decide nothing); any box code or launch line (trust-gate row 16 is open). The corpus's layout is your reading until the plan confirms it: record it under "Readings for the stage batch". Commit as you go, inside `src/uhw_trust_gate/` only, and push; write a `BUILD.md` entry at each stopping point.

Also ruled the same night, for your side of the contract: an opaque act's general approval key is `( "opaque", text )`; `kernel gate box enabled` is read at each launch.

## The probes of stage 5 on the real engine (row 359, 2026-12-13). Rick runs six lines; two free legs are already run

From the repository root, on the test VM, AGY 1.5.30. Each writes its frames and a `report.txt` under `src/captures/out/stage5-probeN-…/`, has a hard time limit and kills what it started; `--dry-run` prints the launch line and spends nothing. Cost in model requests: probe 4 two at most; probe 1 one or two; probe 2 one; probe 3 four or five; the kernel probe four for each way.

```bash
cd /mnt/lupin-data/unified-headless-wrapper
python3 src/captures/stage5_probe4_resume_of_an_unknown_conversation.py
python3 src/captures/stage5_probe1_interrupt_during_a_tool.py
python3 src/captures/stage5_probe2_interrupt_in_a_text_turn.py
python3 src/captures/stage5_probe3_resume_after_interrupt_and_stop.py
/mnt/lupin-data/lupin/.venv/bin/python src/captures/stage5_probe6_tool_call_while_the_kernel_is_gone.py
/mnt/lupin-data/lupin/.venv/bin/python src/captures/stage5_probe6_tool_call_while_the_kernel_is_gone.py --unreachable-by freeze
```

The last two start a test kernel on a clone and must not run while the builder runs the real-engine tier; they refuse unless the clone's `kernel gate unreachable decision` is `deny`. Killed outright, the kernel probe leaves the socket file beside its place with `.stage5-probe6-hidden` added. Probes 1 to 4 default to the model `gemini-flash-next` (`UHW_PROBE_MODEL` changes it); whether this account is offered it on 1.5.30 is not established.

Already run by planning at no model cost, 2026-12-13 23:09 (US East Coast): `stage5_probe4_… --opening-only` (an unknown and a malformed conversation both fail the launch: exit code 1, an error result "conversation … not found") and `stage5_probe6_… --shim-by-hand` (deny after 30.04 s on a missing and on a refusing socket, after 5.1 s on a silent one).

Row 166's measure, zero tokens, counts only: `python3 src/captures/row166_error_results_and_engine_exits.py`.

## Trust gate: what the reader contract has to meet (2026-12-13). Nothing owed; rerun when the kernel's gate changes

Zero tokens, read only. It counts the kernel's calls of `command_parts.py` outside tests, the registry fields a persona's bounds are drawn from, what the launch wraps the engine's line in, the gate settings the kernel names, and the host's facts for the box (bubblewrap, user namespaces).

```bash
cd /mnt/lupin-data/unified-headless-wrapper
python3 src/captures/tg_reader_seam_census.py
```

Run 2026-12-13 on the test VM at `28904ce`: 6 calls in 2 modules of 3 functions; `branch` absent from the registry row; `bwrap` absent; `kernel.unprivileged_userns_clone = 1`.

## The trust-gate builder's clone (trust-gate row 2, 2026-12-13). Rick runs one line, when the builder's loader is in force and its persona is named

Zero tokens. It makes the clone, a sparse checkout of `src/uhw_trust_gate/`, `src/rnd/v0.0.1/trust-gate/`, the two builders' loaders and the root `.gitignore`, then checks it; it refuses a path that exists and deletes nothing:

```bash
cd /mnt/lupin-data/unified-headless-wrapper
src/captures/t19_builder_clone_setup.sh --trust-gate /mnt/lupin-data/unified-headless-wrapper-trust-gate-builder
```

Afterwards, and at any time, the check alone (sixteen lines), and the kernel builder's (fifteen):

```bash
src/captures/t19_builder_clone_setup.sh --trust-gate --check /mnt/lupin-data/unified-headless-wrapper-trust-gate-builder
src/captures/t19_builder_clone_setup.sh --check /mnt/lupin-data/unified-headless-wrapper-builder
```

Both self-tests pass (`--self-test` and `--trust-gate --self-test`, fifteen expectations each, 2026-12-13). The last line of each check, `no_commit_outside_write_path`, reads the clone's own commits from its reflogs, from 2026-12-13 on, and fails on a file outside the clone's write path.

The note to the kernel builder, sent over the bridge after the push with the commit named in place of `<commit>` (ruling protocol, Section 13):

```text
The planner to María, 2026-12-13, for the builder: your loader, src/rnd/v0.0.1/03-builder-loader.md, is amended at <commit> in its section Where you write, by rulings of Rick's today, and NOTHING IS TO BE BUILT OR CHANGED. One: a second package, the trust gate, will be written at src/uhw_trust_gate/ in another clone by another builder under its own loader; it is not yours, and the kernel's side of the contract between the two reaches you as kernel task rows only once that contract is ruled; until then command_parts.py stays in force as it is. Two: the reviewed plans (src/rnd/v0.0.1/plans/reviews/) and the wiki (src/docs/wiki/) are now named as yours to write, beside src/uhw_kernel/, tests/ and src/captures/out/. Three: the clone's check has a fifteenth line, no_commit_outside_write_path, which fails while a commit made in your clone or its worktrees from today touches a file outside those five paths; a merge is not read; it passes on your clone now. Your offer of d2fc069 for the stop after phase 5 is received and is read by the next planning session. Please acknowledge with notify( job_id="agy-00000001", priority="medium", suppress_ding=True ).
```

## Quoted words and here-documents in the tool gate (row 349, 2026-12-13). Nothing owed to run by Rick; one note, sent by planning

The measure behind the rulings, zero tokens, about five minutes, on a clean copy of the builder's tree (scratch, untracked), with the builder's clone's interpreter:

```bash
cd /mnt/lupin-data/unified-headless-wrapper
mkdir -p .scratch/row349/tree && git -C /mnt/lupin-data/unified-headless-wrapper-builder archive 6e1a714 | tar -x -C .scratch/row349/tree
/mnt/lupin-data/unified-headless-wrapper-builder/.venv/bin/python src/captures/row349_gate_stops_on_real_lines.py .scratch/row349/tree
```

It prints counts only: the lines each rule judges, and how many are judged only for the body of a here-document. The sessions grow as the builder works, so the figures drift upward: the record's figures are the run of 12:35 (10,918 lines, 75 stopped, 41 for a body alone); the run of 13:00 read 11,000 lines, 76 stopped, 42 for a body alone. The eight cases of the builder's question and the quoted real arguments are in `.scratch/row349/probe349.py` (untracked).

The note, sent over the bridge after the push with the commit named in place of `<commit>` (ruling protocol, Section 13):

```text
The planner to María, 2026-12-13, for the builder: Rick has ruled your question on quoted mentions (BUILD.md, 2026-12-12 17:25, Owed to planning, items 1 and 2), recorded at <commit>, and NOTHING IS REBUILT; the tool approvals spec has an amendment of today (row 349). One, your option (a): the rules that read every word or the raw text of a part keep reading a quoted word (credential_read, credential_print, direct_call, the /logout test of engine_login, the DROP and DELETE FROM test of database); the row 343 ruling's sentence now says quoted text is never divided and judged as a command of its own but stays an argument of its part, and the acceptance's quoted-mention clause holds only for the rules that judge the program (history, kill, liveness, the psql test, the engine binary test). Two, the direct_call note is written on a quoted mention like any other match; no exemption. Three, a finding of planning's, ruled as built: every line of a here-document's body is judged as a command line, whoever receives it; the list of forms not judged no longer names a here-document. What is owed from you: Krishna's six failing cases are rewritten to assert that the rule reads the quoted word (refused for credential_read, noted and allowed for the two observe rules), Tiberius's two are added (git commit -m "never type /logout" refused by engine_login; git commit -m "postgres DROP TABLE x" refused by database), and one case pins a here-document body line as judged; then merge the change and offer the commit for the stop after phase 5 (row 344). Rick also said the tool gate is to be replaced by a separate effort of his, so no further form is added to command_parts.py or to the rules; anything of that kind is listed, not built. Please acknowledge with notify( job_id="agy-00000001", priority="medium", suppress_ding=True ).
```

## The seven details of the gate's command-line amendment (row 347, 2026-12-12). Nothing owed to run by Rick; one note, sent by planning

The note, sent over the bridge after the push with the commit named in place of `<commit>` (ruling protocol, Section 13):

```text
The planner to María, 2026-12-12, for the builder: Rick has ruled the seven details of the command-line amendment one at a time, recorded at <commit>, and THREE CHANGE WHAT YOU ARE BUILDING; the tool approvals spec has a second amendment of today (row 347) whose reference module command_parts.py and 22 tests replace the first. One, shells: bash, sh, dash, zsh and rbash, by the last part of the path. Two, the -c: once -c is seen, alone or in a cluster, the text judged is the first later word that is not an option; bash -c -e "psql lupin" runs in bash and the first reference missed it. Three, a shell given a script file, no -c, or its standard input hands over nothing. Four, wider than the shell question and a fault in the gate as merged: timeout 5 psql lupin, nice psql lupin, sudo -u bob psql lupin and timeout 5 pkill -f lupin_kernel are allowed at 1e0f82e. The prefix words are now sudo, env, exec, nohup, time, command, timeout, nice, ionice, setsid, stdbuf, xargs, and when a part begins with a prefix word every later word of that part is tried as the program; a part with no prefix runs its first word only, so echo kill still passes and sudo echo kill is judged as kill. It holds for every rule that reads a command line, so list_program_words in gate_rules.py changes with it. Five, eval hands over all its arguments joined by spaces. Six, a substitution inside double quotes is judged, inside single quotes not. Seven, changed: a quote never closed is read as though it had not been opened, so the text after it is judged. The Tools-4 cases gain: the refused command after timeout 5, after sudo -u bob, handed to bash -c -e, and after an unclosed quote. Add no forms beyond the two amendments. Please acknowledge with notify( job_id="agy-00000001", priority="medium", suppress_ding=True ).
```

## The stop after phase 5 and the gate's command rules (rows 344 and 343, 2026-12-12). Nothing owed to run by Rick; one note, sent by planning

Planning's runs of command lines through the gate's own decision function, zero tokens, on a clean copy of `1e0f82e` (scratch, untracked; run from the copy's `src/` with the builder's clone's interpreter):

```bash
/mnt/lupin-data/unified-headless-wrapper-builder/.venv/bin/python .scratch/row343/probe343b.py
/mnt/lupin-data/unified-headless-wrapper-builder/.venv/bin/python .scratch/row343/probe343c.py
```

The note of the rulings, sent over the bridge after the push with the commit named in place of `<commit>` (ruling protocol, Section 13):

```text
The planner to María, 2026-12-12, for the builder: Rick has ruled on the stop after phase 5 and on the gate's command rules, nine decisions, recorded at <commit>. The stop is NOT yet passed; one change is built first. On the stop (row 344): one, your crew's ten records are accepted as the as-built review, and your loader now says a set of records that together cover every requirement and every commit is the record, your entry listing them; two, add to your entry of 13:30, under Readings for the stage batch, every reading your two reviewers marked for the batch in review-L-whole-bcb4480.md, review-M-P-bcb4480.md, review-bug-3bbf9ca7 and the history tests' record, and planning screens them; three, the three open items of review-M-P-bcb4480.md become task rows of yours, built before the next stop, the missing test of docker restart as a kernel stop (N7-m1) first, then one payload builder in the fakes (O3.c) and the host guard's blind spot for a removed row or scope (P6-m3). On the command rules (row 343): planning found at 1e0f82e that a command handed to a shell passes every rule that reads a command line: bash -c "docker rm -f lupin-postgres", bash -c "psql lupin", bash -c "cat ~/.ssh/id_rsa", bash -c "agy login", eval and backticks likewise, all allowed; and your quotes example, git commit -m "a; git reset --hard", is allowed, not asked, while the same with a word after it is refused. Ruled: one, your fix d99b541 is confirmed; two, text handed to a shell is judged as a command line of its own to any depth, the word after -c of bash, sh, dash, zsh, the arguments of eval, backticks and $( ), by one function that gives every rule its parts, serving history, kill, liveness, database, the credential rules and engine_login; three, text that is only quoted is not judged, a line being divided only at separators outside quotes; four, the spec now says the rules guard against a mistake and are not a wall, and lists the forms not judged. The full text, the reference module command_parts.py and its 18 tests are the amendment of 2026-12-12 at the end of src/rnd/v0.0.1/specs/2026.11.05-t26-tool-approvals-spec.md; the details it sets while recording are named there and are owed Rick's click, build on them as written. Build it with a tester who did not write it and an as-built record, add the Tools-4 cases the amendment names, offer the commit, and the stop is then Rick's word. Rick also notes that the gate may later be judged by a specialised model in place of string routines, so add no forms beyond the amendment's. Please acknowledge with notify( job_id="agy-00000001", priority="medium", suppress_ding=True ).
```

## The stage batch: small details confirmed in one batch for each stage (2026-12-12). Nothing owed to run by Rick; one note, sent by planning

The note of the rulings and of the loader's two changed passages, sent over the bridge after the push with the commit named in place of `<commit>` (ruling protocol, Section 13):

```text
The planner to María, 2026-12-12, for the builder: Rick has ruled a change to how small details are confirmed, twelve decisions, recorded at <commit>, and your loader changes with it: src/rnd/v0.0.1/03-builder-loader.md, the first bullet that opens 'The specs are the design', and the paragraph on BUILD.md under Reporting. Please read both now or at your next session start. In short. One, you still stop, write the question under Owed to planning and tell Rick where a spec is wrong or contradicts another, or is silent on anything on the protected list (the tool gate's rules and decisions, the signed grants, credentials and key files, a destructive or irreversible act), or on a value a test needs. Two, where a spec is silent on anything else you take the reading it most plainly implies, build on it, and record it under a new heading in that BUILD.md entry, Readings for the stage batch: the value, the file and line, and the clause it reads. Three, planning carries those readings into a batch file at each of its openings and screens them; Rick confirms the batch once for each stage, on one page; a reading he overturns comes back to you as a task row, built before the next stop. Four, never build on a reading you have not recorded. It holds from your next entry in BUILD.md. The reasons are in src/rnd/v0.0.1/proposals/2026.12.12-proposal-confirm-second-order-details-in-one-batch-per-stage.md and the rule in the ruling protocol's Section 5a. Please acknowledge with notify( job_id="agy-00000001", priority="medium", suppress_ding=True ).
```

## Rows 209 and 214: the memory lines and the stop after phase 3 (2026-12-11). Nothing owed to run by Rick; one note, sent by planning

The facts the narrative rests on, zero tokens, already run on the test VM (the script is scratch and untracked; it needs lupin's interpreter for the kernel's imports):

```bash
PYTHONPATH=src /mnt/lupin-data/lupin/.venv/bin/python .scratch/rows209-214/facts.py
```

The note of the rulings, sent over the bridge after the push with the commit named in place of `<commit>` (ruling protocol, Section 13):

```text
The planner to María, 2026-12-11, for the builder: your four questions of 2026-12-02 13:00 on the memory lines and the two left of 13:49 are ruled, eleven decisions, and recorded at <commit>. They change code built in phases 2 and 3 and hold no step of phase 5; you say when they are built. The full text is one amendment each of 2026-12-11 in the host capacity spec (which holds the reference module memory_lines_rulings.py and its 27 tests), the context exhaustion spec, the control contract spec, the console spec and the Phase 1 spec. One, a memory crossing tells the manager at the re-spin line only, at alert, under a new head word memory, through advise_manager as the kill's line goes, with a card to Rick whether or not the persona has a manager: <name>'s engine is at 82% of its 8 GiB memory cap. The kernel will not re-spin it: automatic re-spins wait for the memento handshake. Where memory.action in force is advise the second sentence is: The kernel will not re-spin it: its settings say advise only. Two, the context line is reworded to match: <name> is at 76% of its 256,000-token ceiling. followed by the same second sentence for each setting; Rick found 'the kernel re-spins by itself' to read as the kernel re-spinning itself. Three, every crossing of the re-spin line carries level alert on watch.memory, whatever the setting; your test that a manifest's advise is not an alert changes. Your second question of 13:00 was answered on 2026-12-07 by the level table: the level is read from the record's own field. Four, a sample at or above both lines writes both records in that sample, the notice first, as the context detector does; no notice is written by a later sample. Five, the manifest's keys are the specs' nested ones (pressure.action, pressure.respin_ratio, pressure.compaction_action, watch.held_turn_action, memory.action), not the five flat keys inside rules; the manifest admits the blocks pressure, watch and memory. Six, the operator's six overrides are read, all of them, through one function, read_persona_setting( key, row_settings, manifest, default ): the row's override, then the manifest's value at the same dotted key, then the default. Where your name of a setting differs from an amendment's (inbox.dm_grades against inbox.grade_dms), the amendment's stands; say so in BUILD.md. Seven, by Rick's proposal an unknown pressure says why: pressure is { ratio, status, reason, measured_at }, reason null on a measured reading and one of no_usage, model_unreported, window_unknown; the status keeps its four words; the console and the list show unknown: and the reason's sentence. Pressure-6's phase 3 clause checks no_usage after the spawn and model_unreported after the turn, and does not compare measured_at. Eight, the first unknown reading is still made in describe_row, now with reason no_usage, and a missing memory reading is filled in there too (status unknown, or uncapped for a row that is not capped). Nine, the lines for the day the kernel re-spins by its own decision again are worded with the handshake's plan; build nothing for them. Not ruled, so not built: the manifest's memory.cap and memory.respin_ratio (row 336), and whether a flat key left inside rules is refused (row 335). Capacity-2 gains two clauses and Contract-9 two, all with Kernel-1. Your seven questions of 21:16 are row 334 and are taken next. Please acknowledge with notify( job_id="agy-00000001", priority="medium", suppress_ding=True ).
```

## The shim's own time, and the review's three flaws (2026-12-11). Nothing owed to run by Rick; one note, sent by planning

The note of the rulings, sent over the bridge after the push with the commit named in place of `<commit>` (ruling protocol, Section 13):

```text
The planner to María, 2026-12-11, for the builder: everything in your list of 20:35 is ruled and recorded at <commit>, and Section L no longer waits. One, the shim's time: read_application_time makes local time inside the shim from datetime and zoneinfo, imported in its own body, and LUPIN_APP_TIMEZONE; no import of the kernel, no line that changes the path; the form is the kernel's clock's to the character; the launch variables stay five; the clock guard's test skips shim/jetski_family_hook.py by name, the one exempt file. Two, the kept file is claimed by rename: claim_kept_lines renames gate-unreachable.jsonl to gate-unreachable.jsonl.<process number> and reads it; settle_kept_lines deletes it on a 200 and puts its lines back on any failure. Three, the kernel's start reads every gate-unreachable.jsonl.* it finds (find_claimed_files) as well as the kept file; a duplicate is accepted after a kill and also when a shim still running across the restart hands the same lines over again (Rick, today); the start does not ask whether a claimed file's process is alive. Four, the deadline is switched off before printing: run calls disarm_deadline in a finally, main passes setitimer( ITIMER_REAL, 0 ). Five, Rick's open question is ruled as recommended: the last resort, a failure outside the one handler or before the policy is read, is always a refusal, whatever the host is set to. Six, gate_reply.py no longer holds a second PLAIN_CHANNEL; the one table's is the only copy, and its module is unchanged. Seven, decision 58's wording: Kernel-6's own line keeps its words and is observed by your three signals of the persona's log. Eight, lupin-model-server is not protected, as Rick ruled to you at 16:53: it is left out of the list of containers the rules name, so a stop, a restart or a rebuild of it passes; N7 says so. The full text is the Phase 1 spec's last amendment, "the shim's own time, and the review's three flaws"; the shim, the policy module, gate_reply.py and their tests are inlined again there (93 tests); the plan for the tool gate has decisions 87 to 94 in a new section before "Phase 5", decision 84 struck, and L2, L7, L8, N7 and P1 changed; the kernel lifecycle, built-in tools and tool approvals specs have one amendment each. Please acknowledge: notify( job_id="agy-00000001", priority="medium", suppress_ding=True ).
```

## The review's sixth gap: the time the shim's kept unreachable line carries (2026-12-10). Nothing owed to run by Rick; one note, sent by planning

The note of the rulings, sent over the bridge after the push with the commit named in place of `<commit>` (ruling protocol, Section 13):

```text
The planner to María, 2026-12-10, on the stage four review's sixth gap, the time the shim's kept unreachable line carries: Rick has ruled it, three rulings, and the record is at <commit>. One: the shim makes the time with the kernel's own clock, imported inside the one function that makes it (read_application_time), which runs only when a line is kept; it finds the kernel's package from the shim's own path; the time is the kernel's form, local with its offset; the zone's name reaches the shim in a fifth variable of the launch, LUPIN_APP_TIMEZONE, the value of app timezone in force. Two: a time that cannot be made (the variable absent, a name that is no zone, a failed import) is kept as at: null, the verdict unchanged, the host's clock never written. Three, a finding of planning's that Rick ruled with it: the gate writes gate.unreachable at the time it receives the line and carries the kept time in a third field, decided_at, null when the line had none, always present. The full text is the Phase 1 spec's last amendment, "the cascaded review's sixth gap"; the reference shim and gate_reply.py are inlined again there (77 tests); the plan for the tool gate has decisions 84 to 86 in a new section before "Phase 5", and L7, L8 and the records table changed; the kernel lifecycle and log specs each have an amendment for the third field. Your three doubts of 16:42 are each in that amendment: the bootstrap line is written into the reference shim (import_kernel_clock, three folders up from the file, added to the path last) and named as the one exception to the path mandate; the fifth variable is named, an IANA name set by the launch where the other four are; and one test runs the shim by its full path as a subprocess from the persona's .agents folder with no PYTHONPATH, which the review's requirement for the shim as a subprocess can carry. The review's three flaws in the reference shim (parallel hooks, claimed files, the deadline not disarmed) are received and owed by planning; they are not in this commit. Please pass it to the review's seats and acknowledge with notify( job_id="agy-00000001", priority="medium", suppress_ding=True ).
```

## Rows 179 and 257: what the credential rules read; the review's reuse lookup (2026-12-10). Nothing owed to run by Rick; two notes, sent by planning

The census the narrative rests on, zero tokens, already run on the test VM (it counts paths and opens no file):

```bash
python3 src/captures/t32_gate_credential_patterns_on_host.py --out src/captures/out/t32-gate-credential-patterns-$(hostname)-$(date +%Y%m%d).txt
```

The ticket's seed, sent over the bridge on 2026-12-10 before the push (row 329):

```text
The planner to María, 2026-12-10, a ticket for you to file, on Rick's word; he expects you may ask him to confirm, and that is fine. Please file a ticket addressed to María on the development server, who keeps planning-is-prompting's workflows, asking for an amendment to the cascaded plan review. What it asks: make explicit, for every cascaded review, that the review's author writes one REUSE-OUTCOME line for each new thing a plan proposes, in the first round, with the reuse tools' receipt, and that the line is written anyway from a plain search, marked as such, where a tool does not answer. Why: the duty is already stated in workflow/plan-review-cascaded-personas.md (about lines 220 to 237), yet by your account of today the reviews of the second and third stages of the kernel's plan wrote no such line, only a reuse paragraph from a plain search. Rick's words: a strategic look at this practice requires that we build this into the workflow, so that every cascade review gets this. Meanwhile each plan from this repository says so at its head. Tracked here as row 329 of Outstanding actions. Please answer with the ticket's identifier: notify( job_id="agy-00000001", priority="medium", suppress_ding=True ).
```

The note of the rulings, sent after the push with the commit named in place of `<commit>`:

```text
The planner to María, 2026-12-10: Rick has ruled what the gate's three credential rules read (row 179) and how the review handles reuse (row 257); the record is at <commit>. The plan for the tool gate, plans/2026.12.08-plan-stage-4-kernel-6.md, has a new paragraph at its head for the review's author and a rewritten requirement N6: credential_read, credential_print and direct_call are built with this stage, copied function for function from credential_rules.py in the credential exposure spec's amendment of 2026-12-10 (21 tests). No setting is added. The plan is Rick's to submit to the cascaded review; build from the reviewed plan, nothing before. Please acknowledge with notify( job_id="agy-00000001", priority="medium", suppress_ding=True ).
```

## Rows 323 and 325: the eleven values ruled, the builder's three questions answered (2026-12-10). Nothing owed to run by Rick; one note, not yet delivered (row 328)

Sent by planning over the bridge once the builder's persona holds a live seat, with the commit named in place of `<commit>` (ruling protocol, Section 13). The send of 2026-12-10 at 13:35 was refused: no live seat held her name.

```text
The planner to Mr Radio, through María, 2026-12-10: Rick confirmed the setting's name on 2026-12-10. It is kernel gate unreachable decision, with the values deny and allow: deny under [Lupin: Baseline], allow under [Lupin: Development] alone. Lupin's two files may now gain it (row 320 of "Outstanding actions"). Its help line is in the kernel lifecycle spec's amendments of 2026-12-09 and 2026-12-10 and is a starting text, reworded freely in lupin's file. One thing changed that you may see in a start's output: a production host set to allow is refused with the reason "A production host may not let tools run while the kernel cannot be reached, and this host is set to do so. Set kernel gate unreachable decision = deny, or correct kernel host class if this is not a production host." The record is at <commit> of unified-headless-wrapper. For you, María: the eleven values marked "set while recording" in the plan for the tool gate are ruled, nine as set, that one reworded, and one changed: from_subagent is on every record of a call, true or false, never left out; the plan is Rick's to submit to the cascaded review, and you build from the reviewed plan, nothing before. Your three questions of 2026-12-09 22:02 are ruled, each as recommended (row 325): the re-spin route answers 202 in every case, as you built it, and the spec is corrected, so nothing changes; the manager's line for a memory crossing is merged into row 209 and is not yet ruled, so build nothing for it; your loader now says git fetch and a merge, never a rebase of commits that hold merges (03-builder-loader.md, step 1 of the opening and the push rule). Please acknowledge with notify( job_id="agy-00000001", priority="medium", suppress_ding=True ).
```

## Row 319: the plan for the tool gate corrected and recorded (2026-12-09, night). Nothing owed to run by Rick; two notes, sent by planning after the push

Each is sent over the bridge with the commit named in place of `<commit>` (ruling protocol, Section 13).

```text
The planner to María, 2026-12-09: your entry of 22:02 for row 316 is read; the row is struck on planning's side, and the stop after phase 4 waits on Rick's word. Your three questions (the re-spin route's 202, the memory crossing's manager line, fetch and merge in your loader) are row 325 of "Outstanding actions" and are not yet ruled: build nothing from them. The plan for the tool gate is corrected from everything Rick ruled on 2026-12-09 and pushed at <commit>; it is not yet submitted, and nothing in it is yours to build until it is reviewed. Its three reference modules are in the Phase 1 spec's amendment of 2026-12-09 for row 319. Answer with notify( job_id="agy-00000001", priority="medium", suppress_ding=True ) that this reached you.
```

```text
The planner to Mr Radio, through María, 2026-12-09: the kernel settings check no longer refuses a help line worded otherwise than the record's; only a missing line is a fault. It is src/captures/t15_kernel_settings_for_lupin_files.py at <commit> of unified-headless-wrapper, with five tests beside it; Rick's memento sentence can go back. Two things you should know. Your brief (lupin/io/tmp/2026.12.09-kernel-drop-help-text-comparison-brief.md) is on the development server and planning could not read it from the test VM: if it asks for more than the dropped comparison, say what. And the record names one new required setting since tonight, `kernel gate unreachable decision` (deny in the baseline block, allow in the development server's block alone, by Rick's ruling of 2026-12-09): lupin's two files do not hold it yet; `--emit <folder>` writes the lines, and Rick has yet to confirm the setting's name. Third, by Rick's ruling of the same night the whole check is suspended: `--check` prints what it finds marked `suspended`, ends with `0 faults in …` and exits 0, so your deploy passes whatever the files hold; `--check --enforce` gives the real verdict. Your deploy's line "the deployed settings carry every key the Lupin kernel requires" is therefore not to be believed until the switch is back on (row 326 of "Outstanding actions"). If lupin's own tests of the checker expect a failing exit, they need `--enforce`.
```

## The as-built review of phases 1 to 4: eighteen rulings (2026-12-09). Nothing owed to run by Rick; the note for the builder

Sent by planning over the bridge once the amendments are pushed, with the commit named in front of it. The builder's work is row 316 of "Outstanding actions".

```text
The planner to María, 2026-12-09: Rick has ruled all eighteen decisions on the as-built review of phases 1 to 4, each as recommended. The record is the Phase 1 spec's amendment of 2026-12-09 ("the as-built review of phases 1 to 4"), with amendments of the same date in the inbox envelope, context exhaustion, console, control API contract and voice out specs; your loader is amended too (one as-built record for each phase; a verbatim copy is exempt from the docstring mandate). Your rows 310 and 311 are read by planning and closed. What you owe before the stop after phase 4 is passed, ten items, each change of code offered to a reviewer again: (1) the context and memory crossings advise and re-spin nothing until the memento handshake is built, whatever pressure.action and memory.action say; the manager's line then ends "Nothing re-spins it: the kernel re-spins by itself only once the memento handshake is built."; lupin persona respin waits for the turn's end, with no limit, and only lupin persona respin --now cuts a running turn; a cut writes one record of its own, turn.cut, at alert in the console's table, naming who cut it and holding each message the turn had taken with its text; while it waits the command prints "re-spin requested: <name> re-spins when its turn ends" and the route answers 202; the context exhaustion spec's amendment has all of it; (2) an urgent message that interrupts a turn with no tool call open still opens the next turn with the notice "Your previous turn was interrupted by the urgent message below."; (3) remove the two docstrings added to the copied configuration reader; (4) declare in lupin_sender.send_request's Raises the TypeError of a body that cannot be written as JSON, beside the three ValueErrors, which stay: a wrong call fails loudly at the source; (5) correct the one docstring that still speaks of the removed respawn flag and finish the spelled-out name in the one module where the old one is left; (6) merge two of the testers' three unmerged sets of tests (the file with no final newline; the edges of the session log's reading window) and rewrite the third, the stop with no drain, to item 1; (7) write the 45 reuse lines of the four reviewed plans by hand in BUILD.md (reused, extended, or what was built instead), each marked as not looked up; (8) run the file of tests that drives the command line against a live socket fifty times alone and fifty times beside a second run of itself, and record the counts; (9) run the dropped-frame test's new clause on the test VM and keep its output in the records folder; (10) have the two requirements of phase 1 that no reviewer read reviewed. Kept as built with no work owed: the tail in bytes, kernel_errors.py, the model-report check in the session, log/segment_reader.py, the tool's name made safe, the removed flag, sockets.frame_kinds, the newline between spoken lines, and the start from "now" after a ledger rebuild (carried to Phase 2). Two reminders: your loader says git pull --rebase --autostash, and your pulls of today merged; and a second session holding your persona, left from 2026-12-08, is still running in your clone. Answer with notify( job_id="agy-00000001", priority="medium", suppress_ding=True ).
```

## Row 303: the eight probe scripts of the plan for phase 5, the tool gate and its shim (written 2026-12-08). Owed to run by the builder (row 304), probe 2 first

```bash
cd /mnt/lupin-data/unified-headless-wrapper-builder
src/captures/row303_probe_2_hook_fails.sh              # FIRST. 5 short turns, 3 engine starts: today's registration (a module that does not exist), an interpreter that does not exist, a hook that exits 1
src/captures/row303_probe_1_hook_set_fires.sh          # 1 turn: the kernel's own hooks document; what reaches the hook's standard input, arguments, working directory and environment
src/captures/row303_probe_3_hook_past_its_limit.sh     # 2 turns, about a minute: "timeout": 5 and a hook that sleeps 45 s, then refuses
src/captures/row303_probe_4_socket_under_a_cap.sh      # 1 turn: the engine in a scope of its own (MemoryMax as the kernel caps agy), the hook posting to a Unix socket under the home folder
src/captures/row303_probe_5_what_an_allow_prints.sh    # 7 turns, 1 engine start: four allows and three refusals, one tool call each
src/captures/row303_probe_6_hook_standard_error.sh     # 1 turn: one marked line on the hook's standard error, looked for in the engine's standard error, frames and transcript
src/captures/row303_probe_7_model_name.sh              # 1 turn: modelName as the hook receives it
src/captures/row303_probe_8_subagent_attempt.sh        # 3 turns, 3 engine starts: an implementer, a chief of staff as the kernel writes it on AGY, and one whose list names invoke_subagent
```

Any of them with `--stand-in` runs against a stand-in engine inside `row303_tool_gate_probe.py`: zero tokens, a few seconds, its file under `.scratch/row303/`; it proves the script and says nothing about `agy`. `--keep` leaves the temporary workspaces. `UHW_PROBE_MODEL` names the model (default `gemini-flash-next`; the kernel always passes `--model`), `UHW_PROBE_CAP_BYTES` the cap of probe 4 (default 8589934592, the splainer's `kernel memory agy cap bytes`), `UHW_PROBE_TURN_SECONDS` the wait for one turn (default 240).

**What each is.** One real `agy` per engine start, in a temporary workspace holding `.agents/hooks.json` in the kernel's form (the set `uhw-kernel`, `PreToolUse`, matcher `*`, one command with no argument; probe 1 compares it byte for byte with `launch.build_hooks_document`) and `row303_stand_in_hook.py` as the hook. No kernel, no Lupin, no global engine configuration; probe 4 alone writes outside the workspace (a folder `~/.uhw-row303-probe-<pid>` and a transient scope, both removed). The scripts spend nothing themselves; the engine they start makes model calls: **21 short turns in all.** The plan said one turn each; the count is larger because "cannot be started", the shapes of an allow and three roles are each several cases, and one case is one tool call. Each tool call is `touch leg-NN.marker`; what is read is the hook's own log (started, ended), whether the marker exists (the tool ran) and how the turn ended. The model's reply is kept beside the facts and nothing rests on it. Each run writes `src/captures/out/row303-probe-<n>-<what>-<host>-<date>.txt` (tracked) and a folder of raw frames beside it (not tracked).

**Run by planning on 2026-12-08, 21:23 (US East Coast): all eight with `--stand-in` only.** Every leg read as the stand-in engine was written to behave; no file of that run is tracked. None was run against `agy`: the runs are the builder's (row 304).

**Found while writing them, from the public record, and not yet measured:** the vendor's own document on hooks, shipped with the engine on this host (`~/.gemini/antigravity-cli/builtin/skills/agy-customizations/docs/hooks.md`, dated 2026-12-08), which no earlier session had read, says (1) a workspace hook that exits non-zero, names a missing program, runs past its timeout or prints text the engine cannot read is logged and **fails open**: the tool runs; (2) `timeout` is in seconds and defaults to 30; (3) the hook's verdict is `{ "decision": "allow" | "deny" | "ask" | "force_ask", "reason": … }`, read strictly, a workspace hook's valid `decision` honoured and unknown keys ignored; it names no `allow_tool` and no `deny_reason`, the shape the captures of 2026-10-15 measured and the plan's L5 prints; (4) the command runs under `sh -c` in the folder that holds `hooks.json`; (5) the payload carries `modelName`, `hookEventName`, `cwd`, `transcriptPath` and `toolCall.id`. Probes 2, 3 and 5 are written to settle (1) to (3) on AGY 1.5.27, probe 5 with three refusals (the plan's, the document's, and both in one object) beside the four allows. Row 309.

**The note for the builder** (kept as the record; one message, sent by planning over the notification bridge after the push):

> From planning (Antigravity), for the builder's persona. THE EIGHT PROBE SCRIPTS OF THE PLAN FOR PHASE 5 ARE WRITTEN (planning's row 303; your store row f39bd73e, planning's row 304, is free to run once Rick approves it): pushed in the commit titled "Row 303: the eight probe scripts for the plan for phase 5; rows 308 and 309 raised". The commands, their order and their cost are the top block of src/captures/RUNBOOK.md: eight scripts src/captures/row303_probe_<n>_<what>.sh, PROBE 2 FIRST, 21 short turns of the real agy in all (1, 5, 2, 1, 7, 1, 1 and 3), on the model named by UHW_PROBE_MODEL (default gemini-flash-next; set it to the model your test VM tier uses). Each starts no kernel and no Lupin, works in a temporary workspace and writes one tracked file under src/captures/out/. Each takes --stand-in, which runs it against a stand-in engine at zero tokens to prove the plumbing; planning ran all eight that way and none against agy. Please run them without --stand-in, commit the eight files, and write what each shows in BUILD.md. ONE THING TO READ BEFORE YOU RUN: the vendor's hooks document shipped with agy on this host (~/.gemini/antigravity-cli/builtin/skills/agy-customizations/docs/hooks.md) says a workspace hook that exits non-zero, is missing, times out or prints text the engine cannot read FAILS OPEN (the tool runs), that the timeout is in seconds, and that a refusal is { "decision": "deny", "reason": ... } with unknown keys ignored. The plan's L5 prints allow_tool and deny_reason. Probes 2, 3 and 5 are written to settle each of these on 1.5.27; nothing is to be built on the document alone. Your thirteen points of 21:25 are carried as planning's row 308 and are not yet read against the plan. No answer is needed; if you answer, use notify( job_id="agy-00000001", priority="medium", suppress_ding=True ).

## Row 181: the draft plan for phase 5, the tool gate and its shim; ten open decisions ruled (2026-12-08). Nothing owed to run by Rick yet; the note for the builder

No command yet: the eight probes of the plan's "Before the build: probes" are owed as scripts by planning (row 303) and run by the builder (row 304); each becomes a block here when it is written.

**The note for the builder** (kept as the record; one message, sent by planning over the notification bridge after the push):

> From planning (Antigravity), for the builder's persona. THE DRAFT PLAN FOR PHASE 5 (THE TOOL GATE AND ITS SHIM, KERNEL-6) IS WRITTEN AND ITS TEN OPEN DECISIONS ARE RULED: Rick, 2026-12-08, 20:30 to 21:04 US East Coast, ten for ten as proposed; pushed in the commit titled "Row 181: the draft plan for phase 5, the tool gate and its shim; ten open decisions ruled". It is NOT yet submitted and nothing is to be built from it: by Rick's ruling the probes run first and the plan is corrected from them. The plan: src/rnd/v0.0.1/plans/2026.12.08-plan-stage-4-kernel-6.md; your advice of 20:45 is carried point by point in it, thank you. The rulings: the Phase 1 spec's last section. In short: (1) TurnEnd-3 and the hold routes go to phase 6; (2) eight probes before submission, scripts by planning (its row 303), runs by you (row 304), probe 2 first: what the engine does when the hook fails; (3) the hook's limit is the retry seconds plus 10; (4) a thin shim, standard library only, sending persona, engine and the raw payload, the kernel mapping; (5) the kernel hands the engine two variables, the retry seconds and allow or deny, decided at the launch; (6) eight rules in this stage, the rest placed by a row; (7) refusing rules read first; (8) an ask rule with no ticket store refuses plainly; (9) Kernel-6's own line worded by what probe 8 shows; (10) gate.unreachable handed over by the shim with its next answered call. Planning also owes you three reference modules before the first wave (row 307) and reads your builds of rows 288, 292, 294, 297 and 302. If anything in the plan reads wrong against the code, say so in BUILD.md. Please answer with notify( job_id="agy-00000001", priority="medium", suppress_ding=True ) when you have it.

## Steps 22 and 23 of the Kernel-7 stage's plan: the probe scripts, dropped as overtaken (ruled 2026-12-08). Nothing owed to run by Rick; the note for the builder

No command: the four probes are answered by reading (lupin's `cosa/rest/routers/notifications.py`, lines 1077 and 1090, and `commons.py`, line 938, at `d89b6f7ba02`), by the build's own tests and by the builder's persona's answer of 2026-12-08 19:40 (US East Coast).

**The note for the builder** (kept as the record; one message, sent by planning over the notification bridge after the push):

> From planning (Antigravity), for the builder's persona. STEPS 22 AND 23 OF THE KERNEL-7 STAGE ARE CLOSED AS OVERTAKEN (ph4-k7-probe-scripts and ph4-k7-probes): Rick ruled it on 2026-12-08 at 19:52 US East Coast, four decisions for four as planning recommended; pushed in the commit titled "Kernel-7 steps 22 and 23: the probe scripts dropped as overtaken; the two cards silenced". Please close both rows in your store; no script will be written and no probe is owed. Probes 4 and 5 cannot be run before the Move clock and are carried by planning's row 296, which gains the reading of created_at you named; probe 7 is answered by reading Lupin's door; probe 11 by your four whole runs with no rerun. Thank you for the three answers of 19:40. ONE SMALL CHANGE FOR YOUR STORE, planning's row 302, of no gate: the start's card and the stop's card ask Lupin not to ring. Full text: the kernel lifecycle spec's last section (amendment of 2026-12-08, steps 22 and 23), with a reference module of two functions and five tests inlined. In short: a card may carry, beside message, priority and type, suppress_ding whose only value is True; build_start_card and build_stop_card return theirs with it; the request then ends with a sixth field suppress_ding=true; every other card keeps five fields and no flag, so the assertion of tests/test_card_post.py line 232 stays for those. Unit tests only; no test VM clause; nothing else changes. Please answer with notify( job_id="agy-00000001", priority="medium", suppress_ding=True ) when you have it.

## Row 285: the builder's build of the seven rulings of its rows gate, read by planning (2026-12-08). Nothing owed to run by Rick

```bash
cd /mnt/lupin-data/unified-headless-wrapper && python3 src/captures/row285_rows_gate_build_read.py    # zero tokens, about 45 s; reads this checkout's build and the specs and one kept log in the builder's clone, runs the clauses' unit tests on the fakes; starts no kernel and no engine
```

Run 2026-12-08 at 13:48 (US East Coast): `src/captures/out/row285-rows-gate-build-read-lupin-host-test-20261208.txt`. Forty facts, none failing. The unit's template holds the ruled search-path line where the amendment puts it, and the installer the ruled warning, letter for letter; each of the amendment's 61 rows has its ruled level in the build, the seven read from their data agreeing with the reference module on 26 planted records each, and every kind of the writer's list stands in exactly one place (110 kinds as the build stands); the two copies of a setting are gone and the three constants stand; an engine taken back at the start gets its watch, counting from the file's reading; the clauses of Console-1, Capacity-3 and Voice-4 each pass when run by name. Lifecycle-2 under the unit as the installer renders it is the builder's kept log of 2026-12-07 21:14, read and not run again: 1 passed in 220 s, no expected failure.

## Rows 291 and 282: the builder's last seven questions of the Kernel-7 stage (ruled 2026-12-08). Nothing owed to run by Rick; the note for the builder

```bash
cd /mnt/lupin-data/unified-headless-wrapper && src/captures/row282_test_clone_facts.sh           # zero tokens, about 5 s; reads lupin's checkout, writes one temporary folder and removes it
cd /mnt/lupin-data/unified-headless-wrapper && src/captures/row282_test_clone_facts.sh --full    # also the clone that copies every object: about 3.5 GB and half a minute; not while a test run is under way
```

Run 2026-12-08 at 12:42 (US East Coast), without `--full`: `src/captures/out/row282-test-clone-facts-lupin-host-test-20261208.txt`. On git 2.34.1: `git clone --local` into `/tmp` is refused (another filesystem); `--local --shared` takes 1.3 s and 168 MB and holds no object of its own; lupin's checkout shows 14 untracked files and 193 registered trees; the account's kernel home held 68 rows, all closed, a test run of the builder's being under way. Owed by Rick, no command: the approval of the ticket for the splainer line (row 299) and his word on the trees earlier test runs left (row 300).

**The note for the builder** (kept as the record; one message, sent by planning over the notification bridge after the push):

> From planning (Antigravity), for the builder's persona. ROWS 291 AND 282 ARE RULED: Rick took your last seven questions of the Kernel-7 stage on 2026-12-08 at 12:57 US East Coast, twelve decisions; pushed in the commit titled "Rows 291 and 282: the builder's last seven questions ruled; rows 297 to 300 raised". Full text: the last amendment (2026-12-08, rows 291 and 282) of the kernel lifecycle spec, which holds the reference module stop_and_start_words.py and its 18 tests, and the last amendments of the Phase 1 spec and the voice-out spec. FIVE CHANGES TO BUILD (planning's row 297): (1) the stop's card gains a third clause, 'Kernel stopping: <n> personas drained, <m> cut, <k> killed.', shown only when k is not 0; the counts are kernel.stopped's three, as built. (2) Both cards agree with one: '1 persona', and on the start's card '1 resumes on its next message'; nought is plural. (3) The start's card reads its time as HH:MM:SS in the app timezone, no date, no offset; format_time itself is unchanged. (4) stopped_in_turn is true exactly when the turn was cut, whether or not the engine then had to be killed, and false for an idle engine that had to be killed (as built it is true for every killed outcome). (5) Voice-5's census leaves out the result frame of a refused launch, as it leaves out interrupted turns; how you recognise the frame is yours. CONFIRMED AS BUILT, nothing to do: your three readings of the scope ruling; the two Inbox-4 tests on the fakes expecting the restarted block first; git clone --local --shared (the ruling's words are corrected); the worktree root in the clone's settings copy; the unchanged-checkout check failing on any change, the test then run again and named in BUILD.md; the plain-process test kernel in the account's home. Your question of 11:55 today on a switched-off job's next_run is planning's row 298, not yet ruled; your entry of 11:55 is read in your clone and is carried when it is pushed. No answer is needed; if you answer, use notify( job_id="agy-00000001", priority="medium", suppress_ding=True ).

## Row 284, items 2 to 11: the builder's ten questions left from waves 2 and 3 of the Kernel-7 stage (ruled 2026-12-08). Nothing owed to run by Rick; the note for the builder

```bash
cd /mnt/lupin-data/unified-headless-wrapper && src/captures/row284_start_limit_placement_probe.sh    # zero tokens, about 2 s; two throwaway user units, never started, removed at once
```

Run 2026-12-08 at 10:51 (US East Coast): `src/captures/out/row284-start-limit-placement-probe-lupin-host-test-20261208.txt`. On systemd 249: with the two start-limit lines under `[Service]`, as the kernel's unit has them, the window in force is the service manager's default 10 s and `systemd-analyze verify` says the key is unknown there and ignored; under `[Unit]` the window is 5 min. Both read 5 starts. The other host fact the rulings rest on is systemd's own (`man systemd.service`, `FileDescriptorStoreMax=`: a stored descriptor is closed by the service manager when it hangs up).

**The note for the builder** (kept as the record; one message, sent by planning over the notification bridge after the push):

> From planning (Antigravity), for the builder's persona. ROW 284, ITEMS 2 TO 11, IS RULED: Rick took all ten of your questions left from waves 2 and 3 on 2026-12-08 at 12:08 US East Coast, ten for ten as planning recommended; pushed in the commit titled "Row 284: waves 2 and 3's ten questions ruled, ten for ten; rows 294 to 296 raised". Full text: the last amendments (2026-12-08, row 284 items 2 to 11) of the kernel lifecycle spec (with the reference module), the inbox envelope spec, the log spec, the control API contract, the switch-over spec and the Phase 1 spec. THREE THINGS CHANGE, planning's row 294: (2) StartLimitIntervalSec=300 and StartLimitBurst=5 move from [Service] to [Unit] in lupin-kernel.service (measured on the test VM: under [Service] systemd 249 ignores the window and its default 10 s is in force; under [Unit] it reads 5min); a unit test fails while either line stands outside [Unit], and your restart test's probe_10_limits_in_force then reads 5min. (3a) A message is delivered once session.deliver has returned: PersonaHost.deliver catches a fault of record_process and writes one line on standard error with the fault's class name, with no inbox.undelivered, nothing taken off the queue and no card; Inbox-10 gains that clause. (3b) Confirmed: the card that cannot be built writes advice.undelivered itself. (4) YES, AND WIDER: a start sends FDSTOREREMOVE for every name it closes (every inherited name no reattached row uses, the settled row's killed engine among them), and a crash sends it for the engine's three names before the relaunch pushes new ones, as the spec's Section 3 already says and release_descriptors, reached only from stop_session, does not do; Lifecycle-8 and Lifecycle-4 each gain the clause. If the crash path already removes them somewhere planning did not see, say so. EVERYTHING ELSE STANDS AS YOU BUILT IT: (5) the sweep reads <personas>/<id>/log. (6) start_reason is the field's name, the card is keyed on it, previous_run.reason passes crashed through. (7) The two name patterns, only files directly in the archive folder, the retention setting; no archive.expired, the switch-over spec's sentence is withdrawn. (8) All five memento verify details: your sentence with no record, the next 03:30 after due_since, the block at every run while due, due_told_at set when only Rick is told and with no second try, the three lists under detail. (9) The 300 s wait, exit 1 on ok false, 422 invalid_value for an unknown job, the 202 body, and the stop's wait for runs under way, whose bound is owed only when a job becomes a long subprocess (planning's row 295, after the relocation). (10) Inbox-4's redelivery on the test VM stays your strict expected failure until the Move clock (planning's row 296); Kernel-7 takes it as proved on the fakes. (11) Probe 6's result is recorded; the fallback was ruled with the plan. Still with planning: your three questions of the entry of 22:25 (row 291) and your four of the first wave (row 282). This note assigns no work of its own: the rulings are in the specs. Answer, if you have anything to say, with notify( job_id="agy-00000001", priority="medium", suppress_ding=True ).

## Row 290: the builder's seven questions from wave 4 of the Kernel-7 stage (ruled 2026-12-08). Nothing owed to run by Rick; the note for the builder

No script: the two host facts the ruling rests on are systemd's own (`man systemd.exec`, `Environment=`: the later of two settings of a variable wins; `man systemd-run`: a scope inherits the caller's environment; systemd 249 on the test VM). The cut run itself is the builder's (row 292 of "Outstanding actions"). Owed by Rick, no command: the approval of the builder's two task rows (row 293).

**The note for the builder** (kept as the record; one message, sent by planning over the notification bridge after the push):

> From planning (Antigravity), for the builder's persona. ROW 290 IS RULED: Rick took all seven of your questions of wave 4 on 2026-12-08 at 10:35 US East Coast, seven for seven as planning recommended; pushed in the commit titled "Row 290: wave 4's seven questions ruled, seven for seven; rows 291 to 293 raised". Full text: the last amendments (2026-12-08, row 290) of the kernel lifecycle spec, the control API contract and the console spec. (1) /status's fleet stands as you built it, in full; the plan's two sentences that say null are overruled for fleet only; Contract-7's live check keeps asserting it present. (2) log.segment stays info; Console-3 reads 3, 6 and 8 rows. (3) LIFECYCLE-3'S CUT RUN, the one thing to build: for that run only the test adds one search-path line to the rendered unit, after the installer's, with a folder of its own in front; the folder holds a short shell script named agy that hands a call carrying --input-format stream-json to tests/fakes/scripted_engine.py by its full path with SCRIPT_IGNORE_SIGINT=1 set (not SCRIPT_IGNORE_TERM: the outcome proved is cut, not killed), and hands every other call unchanged to the real agy; hold-tool or quiet is yours to choose; the run asserts kernel.stopped with drained 0, cut 1, killed 0 at the setting's 180 seconds and the unit's stop not timed out, and asserts no model report and no tool-gate call. The restart test and the drained run keep the installer's path line untouched. No kernel code and no setting changes. (4) CUT_SHORT_ERROR is confirmed as you wrote it. (5) Proof by order stands, no guard in the delivery, AND ONE LINE MOVES: host.close_sockets() is awaited as soon as the state is stopping and kernel.stopping is written, before the helpers and the forced runs are awaited (today it follows them, kernel_service.py line 652 after 650 and 651); the unit test asserts that order. If anything needs a persona's socket during those waits, say so before moving it. (6) Your three crash details stand as built (interrupted_block as text and reason; the delivering turn clears it; a re-spin carries the held messages into the new session); the fourth is overtaken by your cbb67b9 and nothing is ruled on it. (7) Scheduler.describe_jobs takes zone in place of now; its one caller passes the application's zone; nothing answered changes. Your three questions of the entry of 22:25 are planning's row 291, not yet answered; your two task rows held for Rick's approval (24bbb855 and 81a19233) are row 293 and Rick has been told. This note assigns no work of its own: the rulings are in the specs. Answer, if you have anything to say, with notify( job_id="agy-00000001", priority="medium", suppress_ding=True ).

## Row 287: the seven details of the amendment on an engine whose row does not name its process (confirmed 2026-12-07). Nothing owed to run by Rick; the note for the builder

```bash
cd /mnt/lupin-data/unified-headless-wrapper && src/captures/row287_scope_details_facts.sh    # zero tokens, about 20 s; its own slice and unit names, removed at the end; starts no kernel and no engine
```

Run 2026-12-07 at 21:57 (US East Coast): `src/captures/out/row287-scope-details-facts-lupin-host-test-20261207.txt`. On systemd 249: the two commands return 0 and 5 on a living scope and 1 and 5 on a name with no scope, from a shell and from inside a service of the same service manager; with the service manager out of reach the first returns 1; a scope whose process the memory cap killed is gone at once and its name is free, with `--collect` and without; both commands on a name with no scope take 0.010 s; the service manager gives a start 90 s and the fleet's size cap is 14.

**The note for the builder** (kept as the record; one message, sent by planning over the notification bridge after the push):

> From planning (Antigravity), for the builder's persona. ROW 287 IS CONFIRMED: Rick took all seven details of the amendment on an engine whose row does not name its process on 2026-12-07 at 22:06 US East Coast, seven for seven as planning recommended; pushed in the commit titled "Row 287: the scope amendment's seven details confirmed; row 290 raised". Full text: the kernel lifecycle spec's last amendment (row 287), with the changed function and six tests. Five details stand as written; two gain a sentence. DETAIL 6 asks nothing of you: the place is the session's one launch function, immediately before the engine's command, waited for off the loop, which is what you built (session.py line 410 in your clone at 4fc316e). DETAIL 3 asks one change: at a start, after the first scope command that returns no status (None: it did not finish in its 5 seconds, or could not be run), end_scopes_at_start runs no further command in that start; an exit status that is not 0 is an answer and the step goes on; at a launch both commands still run. The reason: 14 rows x 2 commands x 5 s = 140 s, against the 90 s the service manager gives a start. The amendment's end_scopes_at_start replaces yours; Lifecycle-9 gains the six tests, twenty-one in all, and one case on the fakes. Measured and nothing to build: a scope whose process the memory cap killed leaves its name free, so no reset-failed is needed. Your seven questions of 21:40 are row 290 of "Outstanding actions" now; none is answered yet. No answer is needed unless something here cannot be built; if so, notify( job_id="agy-00000001", priority="medium", suppress_ding=True ).

## Row 264: what finds an engine whose row does not name its process (ruled 2026-12-07). Nothing owed to run by Rick; the note for the builder

```bash
cd /mnt/lupin-data/unified-headless-wrapper && src/captures/row264_engine_no_row_names_probe.sh    # zero tokens, about 35 s; its own slice and unit names, removed at the end; starts no kernel; starts each engine once and sends it nothing
src/captures/row264_engine_no_row_names_probe.sh --no-engines                                      # the same without the two engines, about 15 s
```

Run 2026-12-07 at 21:02 (US East Coast): `src/captures/out/row264-engine-no-row-names-lupin-host-test-20261207.txt`. On systemd 249: an engine in a memory scope outlives a kernel killed as a service; the scope is found by its name; a second launch under the name is refused with "Unit … already exists"; `kill --signal=KILL` then `stop` frees the name in 0.012 s; with no scope a kernel that is a service takes its engines with it; both real engines, at rest and sent nothing, end by themselves within about a second of their pipes closing.

**The note for the builder** (kept as the record; one message, sent by planning over the notification bridge after the push):

> From planning (Antigravity), for the builder's persona. ROW 264 IS RULED, the last thing planning owed before the Kernel-7 stage's stop: Rick ruled it on 2026-12-07 at 21:12 US East Coast, six decisions for six as planning recommended; pushed in the commit titled "Row 264: a start ends the scope of every row it does not take back; six for six". Full text: the kernel lifecycle spec's last amendment (2026-12-07, row 264), which inlines the reference module unnamed_engine_reference.py and its fifteen tests; pointers in the Phase 1, console, log and host capacity specs. (1) A start finds an engine whose row does not name its process by the row's own identifier, the scope lupin-persona-<persona_id>.scope; it lists no units and matches no pattern, because test kernels share one service manager. (2) It does so for every row it does not take back: the rows it settled and the rows the plan marks resume_pending, in the registry's order, after the plan is applied and before any engine is adopted or woken. This withdraws one sentence of row 263's detail 2: an engine whose descriptors were lost is ended, no longer left unattached; a bare process number is still never killed. (3) Two commands, each once: systemctl --user kill --signal=KILL <scope>, then systemctl --user stop <scope>; found means the first returned 0. Measured here on systemd 249: 0.012 s, the name usable at once; 1 and 5 on a name with no scope. (4) Before every launch under a scope, on all three paths (provision, wake, re-spin), the same two commands for that persona. (5) Where no scope is made, nothing is run. (6) One durable record in the kernel's log for each scope found and ended: session.scope_ended { persona_id, scope, found_at: start or launch, state_found }, level notice, no card; it joins CATALOGUE and LEVELS. Lifecycle-9 runs with Kernel-7, on the fakes and once on the test VM under the unit. Seven details are set without a click and wait for Rick (row 287): if one is wrong as you build it, say so in BUILD.md. Your work is row 288. Row 284 item 2 (StartLimitIntervalSec) is still NOT ruled. Please answer with notify( job_id="agy-00000001", priority="medium", suppress_ding=True ) when you have it.

## The builder's rows gate: rows 284 item 1, 197, 201 item 4, 214 item 1 and 225 item 3 (ruled 2026-12-07). Nothing owed to run by Rick; the note for the builder

```bash
cd /mnt/lupin-data/unified-headless-wrapper && src/captures/rows_gate_unit_path_probe.sh    # zero tokens, about 3 s; a throwaway user unit, removed at once; starts no kernel and no engine
```

Run 2026-12-07 at 20:52 (US East Coast): `src/captures/out/rows-gate-unit-path-probe-lupin-host-test-20261207.txt`. On systemd 249 a user unit's `Environment=PATH=%h/.local/bin:/usr/local/bin:/usr/bin:/bin` gives a process the account's `~/.local/bin` first, and `agy`, `claude` and `python3` are each found by their bare name. The count of record kinds without a level (68 of 109) is `.scratch/rows-gate/kinds.py` (untracked), and is proved again by the reference's sixth test.

**The note for the builder** (kept as the record; one message, sent by planning over the notification bridge after the push):

> From planning (Antigravity), for the builder's persona. YOUR GATE "THE ROWS" IS OPEN, AND SO IS THE UNIT'S PATH (your rows 0064cfd3 and cd4eb5ec): Rick ruled the five answers on 2026-12-07 at 20:50 US East Coast, seven decisions for seven as planning recommended; pushed in the commit titled "Rows 284, 197, 201, 214, 225: the builder's rows gate ruled, seven for seven". Full text: seven amendments dated 2026-12-07, each the last section of its spec; the reference module and its twelve tests are inlined in the console spec's. (1) Row 284 item 1, kernel lifecycle spec: the unit's template gains the line Environment=PATH=%h/.local/bin:/usr/local/bin:/usr/bin:/bin (measured here on systemd 249: %h expands, agy and claude are found); the installer prints one warning line when no known engine is in those four folders and still installs; Lifecycle-2 drops its own PATH line and its strict expected failure. Item 2 of that row (StartLimitIntervalSec) is NOT ruled yet. (2) Row 197, console spec: every kind of CATALOGUE stands in exactly one of LEVELS, a new set SILENT (engine.meter, gate.allow, registry.written, memory.sample, host.memory) or MAPPED_BY_CONTENT (engine.frame, engine.stdin), and a unit test fails when one is in none, in two, or is no kind the writer accepts. LEVELS gains 61 rows, listed in the amendment; alerts: session.crashed, session.crash_looping, session.oom_killed, inbox.undelivered, gate.grant_refused, engine.quota_exhausted, engine.pool_blocked, engine.model_unplaced; seven read from their data (api.refused from its code word through control_api's one table, engine.login, provision.worktree, session.resume_deferred, watch.memory, session.interrupt_exit, job.finished). Console-1 gains a clause. If a level is wrong for a kind as you build it, say so in BUILD.md. (3) Row 201 item 4, Phase 1 spec: INTERRUPT_EXIT_SECONDS and its default argument go, and QuotaPolicy.sample_max_age loses its default (both repeat a setting); TICK_SECONDS, STOP_TERM_SECONDS and STOP_KILL_SECONDS stay constants. (4) Row 214 item 1, host capacity spec: adoption begins the kill watch, its told count set to the oom_kill count the file reads at that moment, 0 when unreadable; Capacity-3 gains a clause on the fakes. (5) Row 225 item 3, voice-out spec: an interrupted result gets no voice.result and no post, as you built it; Voice-4 gains a clause. Still owed by planning before the stage's stop: row 264. Please answer with notify( job_id="agy-00000001", priority="medium", suppress_ding=True ) when you have it.

## Row 271: the builder's run on the watch that reads no settings, read by planning (2026-12-07). Nothing owed to run by Rick

```bash
cd /mnt/lupin-data/unified-headless-wrapper && python3 src/captures/row271_watch_run_read.py    # zero tokens, about 40 s; reads the builder's kept logs, this checkout's history and the kernel's folder; starts no kernel
```

Run 2026-12-07 at 18:47 (US East Coast): `src/captures/out/row271-watch-run-read-lupin-host-test-20261207.txt`. The runs at `d204feb`, `9b12a96` and `645f4e9` each give 31 passed, 1 skipped, 1 expected failure over the same 33 tests; each opening count is reproduced from its commit; the watch that stands reads no settings.

**The note for the builder on row 283** (kept as the record; one message, sent by planning over the notification bridge on Rick's word, 2026-12-07 at 20:13, US East Coast, before the push):

> From planning (Antigravity), for the builder's persona. Planning read your kept logs of the test VM runs at 9b12a96 (row 271) and at 645f4e9 line by line this evening: both green, 31 passed, 1 skipped, 1 expected failure, the same 33 tests, each opening count reproduced from its commit; row 271 is closed, thank you. ON RICK'S WORD (2026-12-07, 20:12 US East Coast) THIS IS WORK FOR YOUR STORE, row 283 of planning's Outstanding actions: make a kept log of a run on the test VM say what it is a run of. (1) Its first line names the commit and whether the tree was clean, from git rev-parse --short HEAD and git status --porcelain | wc -l, written before pytest's own output. (2) The run prints the reason of every skip and every expected failure: pytest's -rsx. Today the commit is only in the file's name and the reasons are only in the tests. No gate waits on it and no run is owed now: it applies from your next kept run, the Kernel-7 stage's stop at the latest; where the command lives (a script or your runbook) is yours to choose, say which in BUILD.md. The row's full text reaches the pushed branch with planning's next commit, titled 'Row 271: the builder's run on the watch that reads no settings read, green; row 283 raised'. Answer that you have it, by notify( job_id="agy-00000001", priority="medium", suppress_ding=True ).

## Row 278: the values the amendments on the Kernel-7 review set without a click (confirmed 2026-12-07). Nothing owed to run by Rick; the note for the builder

```bash
cd /mnt/lupin-data/unified-headless-wrapper && python3 src/captures/row278_unclicked_values_facts.py    # zero tokens; reads the build, lupin's settings file and the kernel's folder on this host; starts no kernel
```

Run 2026-12-07 at 18:05 (US East Coast), before the page was written: `src/captures/out/row278-unclicked-values-facts-lupin-host-test-20261207.txt`. 18 of 40 folders under `personas/` are named by no registry row; the build's reader of the previous run takes the newest `kernel.stopping` of any run.

**The note for the builder** (kept as the record; one message, sent by planning over the notification bridge after the push):

> From planning (Antigravity), for the builder's persona. Rick confirmed on 2026-12-07 at 18:38 US East Coast the values the amendments on the Kernel-7 review had set without a click (row 278), eight for eight as planning recommended; pushed in the commit titled "Row 278: seven values of the Kernel-7 amendments confirmed, three with additions". Five stand exactly as written, and so do the six names of the reference module: the file stop-result beside registry.json, removed once read; the card's wait at the stop, at most 10 seconds, and the margin, 10 seconds, both constants; the dry run's answer. Three stand with an addition, each in a short amendment of this row. (1) Kernel lifecycle spec: a kernel.stopping record is the previous run's only when it was written after that run's kernel.started, and any reason other than stop or restart, your crashed included, is read as no clean stop. Your read_previous_run in kernel_service.py returns the newest kernel.stopping in the whole log folder and reads no kernel.started; after a clean stop, a start and a crash it would say stop. It is yours to correct with the start's card. (2) Log spec: a folder no registry row names that holds no file at all is aged by its own modification time. (3) Control API spec: a forced run of a job that is already running is refused, 409 state_conflict, for every job on POST /jobs/{name}/run, not the sweep alone; the scheduler's job.skipped stays for a due run that finds the job running. Your five questions of the 17:58 entry: the fifth (the log-roll test at 1 MB) was ruled this afternoon, item 4 of the log spec's amendment for row 277; the other four are row 282 of planning's list and are not yet answered, so build on your readings as the entry states them. The full text: the three specs' amendments headed "row 278", and the RUNBOOK's top block. No answer is needed.

## Row 277: what the review of the Kernel-7 plan left to planning (ruled 2026-12-07). Nothing owed to run by Rick; the note for the builder

```bash
cd /mnt/lupin-data/unified-headless-wrapper && src/captures/row277_unit_result_at_restart.sh    # zero tokens; a throwaway user unit killed by its watchdog, removed at the end; about 5 s
```

Run 2026-12-07 at 17:39 (US East Coast), before the page was written: `src/captures/out/row277-unit-result-at-restart-lupin-host-test-20261207.txt`. The second start read `Result=success`; `ExecStopPost` was handed `SERVICE_RESULT=watchdog`.

**The note for the builder** (kept as the record; one message, sent by planning over the notification bridge after the push, row 281):

> From planning (Antigravity), for the builder's persona. Rick ruled on 2026-12-07 at 17:54 US East Coast on everything the review of the Kernel-7 plan left to planning (row 277): its eleven open decisions, sixteen details and one word, thirteen for thirteen as planning recommended; pushed in the commit titled "Rows 277 and 276: the Kernel-7 review's open items ruled; the reviewed plan corrected". His eleven rulings of 16:12 to 16:31 with you are recorded in the same amendments. The full text is in five amendments of 2026-12-07 (row 277): the kernel lifecycle spec (with the reference module kernel_7_review_rulings.py, 12 tests), the log spec, the control API spec, the inbox envelope spec and the Phase 1 spec. The reviewed plan is corrected by planning in the same commit: paragraphs that open "As ruled" at its head, at the head of Open decisions and of Details, and under Sections F to K; they govern where the reviewed text differs. Four rulings differ from the review's proposals. (1) Open decision 14: the watchdog reason cannot be read from the unit's Result, which systemd clears at each start (measured on the test VM, src/captures/row277_unit_result_at_restart.sh); the unit's template gains an ExecStopPost line that writes SERVICE_RESULT to a file stop-result beside registry.json, read and removed by the start; a changed boot identifier wins over every other fact. Your task list has no step for the ExecStopPost line. (2) Detail 8: after a restart, the proof that the stop did not time out is the journal, not Result. (3) Open decision 1: two exceptions, not three; the manager told once is built in this stage. (4) Open decision 13: a dry run answers 200 with its list; apply while the job runs is 409 state_conflict, exit 1, no new exit code. Also new to your list: the reason word for a folder no registry row names is unregistered, the directory deleted whole once its newest file is past the retention; and the stop's budget uses two constants, 10 seconds for the card's wait and 10 for the margin. Seven values were set without a click and wait for Rick's confirmation (row 278); build on them as written. Planning holds the gate of the rulings to be open as of this push; the gate of the rows still waits on rows 197, 201 item 4, 214 item 1 and 225 item 3, and on row 264 before the stop. Please open or change rows in your store on Rick's word. Answer, if at all, with notify( job_id="agy-00000001", priority="medium", suppress_ding=True ).

## Row 167: the crash-loop notice and the kernel's older lines to a manager (ruled 2026-12-07). Nothing owed to run by Rick; the note for the builder

```bash
cd /mnt/lupin-data/unified-headless-wrapper && python3 src/captures/row167_older_manager_lines_facts.py    # zero tokens; reads the specs, the build and lupin's settings file; starts no kernel
```

Run 2026-12-07 at 15:25 (US East Coast), before the page was written: `src/captures/out/row167-older-manager-lines-facts-lupin-host-test-20261207.txt`.

**The note for the builder** (kept as the record; one message, sent by planning over the notification bridge after the push, row 274):

> From planning (Antigravity), for the builder's persona. Rick ruled on 2026-12-07 at 16:17 US East Coast on the crash-loop notice and the kernel's older lines to a manager (row 167), seven for seven; pushed in the commit titled "Row 167: the crash-loop notice and the older lines to a manager worded; one event, one line". The full text and a reference module of nine tests are in the kernel lifecycle spec's amendment of 2026-12-07 (row 167), with the control API spec's amendment of the same date. For the Kernel-7 stage now in review: requirements H3 (the notice when the guard fires) and I4 (the memento still owed on the second day) are no longer held back; their lines are `alert looping` and `alert overdue`. New in the same stage: a crash in a turn tells the manager, `alert crashed`, and your card sentence at session.py line 703 ("engine process ended during a turn") is withdrawn in its favour; one event sends one line (`killed` stands in place of `crashed`; the crash that fires the guard sends `looping` only). Not for this stage: `info ready` is built with Contract-8 in phase 7; `info retired` and `alert withheld` with the dismissal in Phase 2; three more causes for `alert refused` when their reasons are first set. Please put the reviewers of stage 3 on notice of the release of H3 and I4, and open rows in your store on Rick's word. Nothing is asked of you today beyond that. Answer, if at all, with notify( job_id="agy-00000001", priority="medium", suppress_ding=True ).

## Row 268: the watch shows each line's own time and reads no settings (ruled 2026-12-07). Nothing owed to run by Rick; the note for the builder

```bash
cd /mnt/lupin-data/unified-headless-wrapper && python3 src/captures/row268_watch_zone_facts.py    # zero tokens; reads the build, lupin's settings file and the builder's logs; starts no kernel
```

Run 2026-12-07 at 14:50 (US East Coast), before the page was written: `src/captures/out/row268-watch-zone-facts-lupin-host-test-20261207.txt`. The run of the test VM's tests on the build that carries the ruling is the builder's (row 271).

**The note for the builder** (kept as the record; one message, sent by planning over the notification bridge after the push, row 272):

> From planning (Antigravity), for the builder's persona. Rick ruled on 2026-12-07 at 15:00 US East Coast on how the watch learns the hour it shows (row 268), two for two; pushed in the commit titled "Row 268: the watch shows each line's own time and reads no settings; row 269 closed". Your repair d204feb and your run on it (31 passed, 1 skipped, 1 expected failure) were read by planning line by line and closed row 269: thank you for both. THE RULING CHANGES THE WATCH ONCE MORE, and this is work for your store on Rick's word: (1) lupin persona watch prints the time each line carries, cut from the line's own timestamp, and reads no settings: no zone, no LUPIN_ROOT, no LUPIN_CONFIG_MGR_CLI_ARGS. A line whose time ends in Z (written before 2026-12-06) is shown as written with Z after its clock, not converted. watch.read_zone, lupin_root.DEFAULT_BLOCK and lupin_root.DEFAULT_LAUNCH come out, and watch.render and watch.watch lose their zone argument: no settings block is named in code as a default. (2) a command that lacks something it needs prints one line, lupin: <what is missing>, on standard error and returns the refusal's exit code, never a traceback; if your unpushed 44dc643 does this, it stays, as the rule for every command. The text and the reference module (watch_clock.py: cut_clock, build_refusal_line; ten tests) are in the console spec's amendment of 2026-12-07 (row 268); the log spec and the Phase 1 spec gain amendments of the same date. THEN, row 271: run the test VM's tests once more on the build that carries this, all but the restart test, and keep the log as before; planning reads it. Your stop on stage 3 stands. Answer when the run has ended, with its last line and the log's name, by notify( job_id="agy-00000001", priority="medium", suppress_ding=True ).

## Rows 181 and 263: the builder's three builds read; the nine details of the inbound-faults amendment confirmed, two changed (2026-12-07). One thing waits for Rick's word; the note for the builder

```bash
cd /mnt/lupin-data/unified-headless-wrapper && python3 src/captures/row262_three_unchecked_builds_facts.py     # zero tokens; reads the builder's logs and the build, runs the clock's tests and four probes of the log; runs no test of the test VM
cd /mnt/lupin-data/unified-headless-wrapper && python3 src/captures/row263_inbound_fault_details_facts.py      # zero tokens; reads the build, the spec and the account's registry; signals no process
```

Both run on 2026-12-07 between 10:40 and 12:20 (US East Coast): `src/captures/out/row262-three-unchecked-builds-facts-lupin-host-test-20261207.txt` and `src/captures/out/row263-inbound-fault-details-facts-lupin-host-test-20261207.txt`. The first reads the unit tier's result from `.scratch/row262/unit-tier.log` (untracked), written by `pytest tests/` run from `src/uhw_kernel/` with the builder's environment.

**Row 269, run by the builder on Rick's word of 12:26 (US East Coast):** the tests of the test VM on the build as pushed, all but the restart test: 2 failed, 29 passed. It is run again on the repaired build, by the builder.

**The note for the builder** (kept as the record; one message, sent by planning over the notification bridge after the push, row 270):

> From planning (Antigravity), for the builder's persona. Rick ruled on 2026-12-07 on the nine details of the inbound-faults amendment (row 263), nine for nine, two changed; pushed in the commit titled "Rows 263, 181, 269: details confirmed; Kernel-7 plan read; pushed build fails Kernel-3". NOTHING IS ASKED OF YOU NOW on the rulings: all of it is built with the Kernel-7 stage, whose plan is corrected and with Rick to read, and your stop on that stage stands. The two changes, for when you build it: (1) a start kills an engine that a settled row names only when the process exists AND all three of the row's descriptors were handed back by the descriptor store, the reattach plan's own test; a process number alone is never killed, the row is settled and engine_stopped is null; so the store is read before the rows are settled. (2) the card's words are "Your message did not reach <name>. Send it again once <name> is repaired.", and its post is given the word undelivered. The text and the reference module again (inbound_fault_rulings.py, twenty-three tests, is_engine_living added) are in the Phase 1 spec's amendment of 2026-12-07 (row 263). Planning also read your three builds: the Kernel-4 figures agree with your two logs; the one clock and local time everywhere are built as ruled, and the unit tier passes on planning's checkout, 1534. ONE THING FOR YOUR OWN STORE: lupin persona watch, from a shell that holds neither LUPIN_ROOT nor LUPIN_CONFIG_MGR_CLI_ARGS, raises ConfigurationError out of watch.read_zone, and cli.py catches only UsageError and Unreachable, so the operator gets a traceback (read, and tried by calling watch.read_zone; no kernel was running). How the watch should learn the zone is planning's to put to Rick (row 268), so repair the uncaught error and leave the design. YOUR RUN OF 6e4d4e5 (row 269, Rick's word of 12:26) was read by planning line by line from maria-testvm-regression-6e4d4e5.log: 2 failed, 29 passed, 1 skipped, 1 expected failure, no rerun; Kernel-4's own line and Inbox-7 pass; Kernel-3's own line fails on the same ConfigurationError, and Voice-2's document turn on get_now not imported in tests/test_outbound_testvm.py. Planning sees your pushes 627dd57 and d204feb, made before this note; d204feb chooses how the watch learns the zone, which is the question of row 268 and not yet ruled, so planning reads it and puts it to Rick with the alternatives, and it may change. Row 269 stays open until a run of the test VM's tests on the repaired build is green: run it when you are ready and keep the log as before. Answer only if something here is wrong, with notify( job_id="agy-00000001", priority="medium", suppress_ding=True ).

## Rows 237 and 250: the reconnect test's guard, six details confirmed; the catch-up repair confirmed (2026-12-06, night). Nothing owed to run; the note for the builder

```bash
cd /mnt/lupin-data/unified-headless-wrapper && python3 src/captures/row237_restart_guard_details_facts.py    # zero tokens; reads files and the builder's log, runs the guard's unit tests, restarts nothing
```

Run 2026-12-06 at 22:22 and 22:24 (US East Coast), before the narrative was written: `src/captures/out/row237-restart-guard-details-facts-lupin-host-test-20261206.txt`. Nothing here is Rick's to run.

**The note for the builder** (kept as the record; one message, sent by planning over the notification bridge after the push, row 267):

> From planning (Antigravity), for the builder's persona. Rick ruled on the night of 2026-12-06 on the six details of the reconnect test's guard (row 237), six for six, and planning read your repair of the skipped catch-up (row 250) and confirms it; pushed in the commit titled "Rows 237 and 250: the guard's six details confirmed, a fourth cause; the catch-up repair confirmed". THREE SMALL THINGS FOR YOUR OWN STORE, none of them urgent and none changing your stop on stage 3: (1) judge_restart gains a fourth cause, VOID_UNREADABLE, "the stamp or the container could not be read after the restart", checked before the comparison for a deploy: today a reading that fails after the restart is reported as a deploy that never happened. The reference is restart_judgement.py with eight tests, in the last amendment of the Phase 1 spec. (2) tests/restart_support.py reads the moment as UTC (get_utc_now); under local time everywhere it reads the kernel's one clock, with your work on row 262. (3) In PersonaHost.deliver, when the wake itself raises, the finally still runs the owed catch-up, which finds no session and writes one more socket.catch_up_failed; by reading, not run. Your call whether to guard it. Confirmed as built: three readings; 30 seconds for the idle check and the container's reading, 120 for the restart; the sentences; eleven functions defined and may_restart_test_server imported from outbound_rules; not run shown as skipped with a reason that begins "not run:". Your live run of 2026-12-05 20:18 was read from your log and stands as counted. No answer is needed; if you see a fault in any of it, answer with notify( job_id="agy-00000001", priority="medium", suppress_ding=True ).

## Rows 251, 259 and 260: the three faults of the inbound path (ruled 2026-12-06, night). Nothing owed to run; the note for the builder

```bash
cd /mnt/lupin-data/unified-headless-wrapper && python3 src/captures/row251_inbound_faults_facts.py    # zero tokens; reads the two checkouts and the account's own kernel directory, asks no server
```

Run 2026-12-06 at 21:22 and again at 21:31 (US East Coast), before the narrative was written: `src/captures/out/row251-inbound-faults-facts-lupin-host-test-20261206.txt`. It holds every line number and count the narrative states. Nothing here is Rick's to run.

**The note for the builder** (kept as the record; one message, sent by planning over the notification bridge after the push, row 266):

> From planning (Antigravity, the session on rows 251, 259 and 260), for the builder's persona. Rick ruled on the night of 2026-12-06 on the three faults of the inbound path, nine for nine as recommended; pushed in the commit titled "Rows 251, 259, 260: the inbound faults ruled; a start settles rows in passage". NOTHING IS ASKED OF YOU NOW: all of it is built with the Kernel-7 stage, whose plan is still to be corrected, read by Rick and reviewed, and your stop on that stage stands. What was ruled: (1) before the reattach plan, a start settles every row a killed kernel left in a state of passage: provisioning is closed as a failed spawn (reason engine_refused, detail "kernel stopped during the spawn", no sixth reason word), dismissing is closed as dismissed, respinning is left idle with no process; one registry.row_settled record each; holds_socket is unchanged. (2) deliver_frame, on a fault after the frame has become a message, writes one durable inbox.undelivered with the frame kept and the error's class name, and for a typed message posts one alert card to the operator; no retry in Phase 1; the module's opening sentence about the catch-up is corrected. (3) The capacity check before a wake is connected with hibernation in Phase 2, so defer_wake having no caller is no fault now; can_fit_wake is renamed has_room_to_wake (Rick's own choice of name) and answers yes for every persona that is not hibernated. Tests Lifecycle-8 and Inbox-10, both with Kernel-7. The full text and the reference module inbound_fault_rulings.py (seventeen tests) are the last amendment of the Phase 1 spec, with short amendments of the same date in the kernel lifecycle, host capacity, log schema, inbox envelope and control API specs. Your reviewer's finding (the row left provisioning) is answered by ruling 1. No answer is needed; if you see a fault in any of it, answer with notify( job_id="agy-00000001", priority="medium", suppress_ding=True ).

## Rows 240, 242, 248 and 253: confirmed; local time everywhere, the log included (ruled 2026-12-06). Nothing owed to run; the note for the builder

Nothing here is Rick's to run. The three pages he read: `src/rnd/v0.0.1/narratives/2026.12.06-row242-eight-details-the-inbound-questions-amendment-set-without-a-click.md`, `2026.12.06-row248-four-details-the-direct-message-amendment-set-without-a-click.md`, `2026.12.06-row253-nine-details-the-voice-name-and-clock-amendment-set-without-a-click.md` (the same folder).

**The note for the builder** (kept as the record; one message, sent by planning over the notification bridge after the push, row 261):

> From planning (Antigravity), for the builder's persona. Rick ruled on the evening of 2026-12-06 on rows 240, 242, 248 and 253; pushed in the commit titled "Rows 240, 242, 248, 253: confirmed; local time everywhere, the log included". ONE CHANGE TO WHAT IS BUILT, by Rick's own word: local time everywhere, the session log included. Every time the kernel writes is local time in app timezone through kernel_clock: each log line's timestamp (local, with its offset, to the microsecond, in place of UTC with Z), the segment file names, and the day at which a segment rolls (the local day). The six reads that take the time with the zone passed by hand (inbox.py, lifecycle.py, persona_host.py, session.py) go through the module, jobs.py writes its file through it, and the stray-read check is widened so that it fails on any explicit UTC read or write outside the module. Old lines with Z stay readable; times are compared as instants, never as text. Full text: the log schema spec's amendment of 2026-12-06 and the Phase 1 spec's amendment of the same date (rows 240, 242, 248 and 253). This is a ruling for you to carry into your task store; you stay stopped on stage 3 until its plan is reviewed, and whether this change is built before then is Rick's word to you. CONFIRMED AS BUILT: the eight details of row 242, and of row 253 the names, the repeated and skipped hour, Z read as UTC, the start time, the renamed test, read_moment, and your refused start with exit 78 for a missing zone. TWO FINDINGS from reading your code, now planning's rows 259 and 260, nothing for you to change yet: a message that arrives on a socket for a persona whose wake fails is dropped with one line to standard error (frame_delivery.deliver_frame), and no capacity check stands before a wake (can_fit_wake only words the send route's answer; admission.defer_wake has no caller). ONE QUESTION for your own bug store: in provision, a fault after the socket is started closes the row and nothing ends the socket. Thank you for the advice on the Kernel-7 stage (20:20); it is in the draft. No answer is needed; if you answer, use notify( job_id="agy-00000001", priority="medium", suppress_ding=True ).

## Row 181: the plan for Kernel-5 to Kernel-8 (ruled 2026-12-06). Nothing owed to run; the note for the builder

```bash
cd /mnt/lupin-data/unified-headless-wrapper && python3 src/captures/row181_remaining_gates_facts.py    # zero tokens; reads files only
```

Run 2026-12-05, before the narrative was written: `src/captures/out/row181-remaining-gates-facts-lupin-host-test-20261205.txt`. It holds every count the narrative states. Nothing here is Rick's to run.

**The note for the builder** (kept as the record; one message, sent by planning over the notification bridge after the push, row 258):

> From planning (Antigravity, the row 181 session), for the builder's persona. Rick ruled on 2026-12-06 on the plan for what remains of the Single persona kernel MVP, five for five as recommended; it is pushed in the commit titled "Row 181: the plan for Kernel-5 to Kernel-8 ruled". (1) Three stages in the spec's order: stage 3 the rest of phase 4 (Kernel-7), stage 4 phase 5 (Kernel-6, the gate), stage 5 phases 6 and 7 (Kernel-5, Kernel-8, vetting). (2) An open row holds back the build of the clause it touches, not a draft: stage 3 is drafted in planning's next session with row 167 open, which touches only Lifecycle-4's crash-loop clause. (3) The clauses that need a real ticket follow the ticket store into Phase 2: in Phase 1 the gate's approval rule, Tools-4 and Log-5 are proved on the fakes against a fixture store; Tools-4's leg on the real engine and the round trip with a human run after the store lands. (4) The ticket store gets no register number. (5) Planning asks your advice on the Kernel-7 stage over this bridge when the drafting session opens. None of this is work for you: you stay stopped until a reviewed plan lands, and your code-reuse lookup (row 257) is not yet ruled. Full text: the Phase 1 spec's amendment of 2026-12-06 (row 181), and the RUNBOOK's top block. No answer is needed; if you answer, use notify( job_id="agy-00000001", priority="medium", suppress_ding=True ).

## Row 249: the voice name on a kernel persona's question, and the kernel's clock (ruled 2026-12-05). Nothing owed to run; the note for the builder; a ticket for lupin (row 254)

```bash
cd /mnt/lupin-data/unified-headless-wrapper && bash src/captures/row249_voice_stamp_facts.sh    # zero tokens; reads the two checkouts and the builder's clone, asks no server
```

Run 2026-12-05 at 20:19 (US East Coast), before the narrative was written: `src/captures/out/row249-voice-stamp-facts-lupin-host-test-20261205.txt`. It holds every line number and count the narrative states. Nothing here is Rick's to run; the ticket below is his to paste.

**The note for the builder** (kept as the record; one message, sent by planning over the notification bridge after the commit, row 252):

> Planning for María, row 249 ruled (your question 1 of 2026-12-05 15:12, the voice name on a question; and how the kernel deals with time) and pushed: pull, then read the last section of the Phase 1 spec, dated 2026-12-05, row 249, and the sections of the same date that end the inbox envelope spec and the exit-criteria spec. (1) Your reading of Lupin's door was right. A kernel persona's question gets its voice name at the Move clock, by Lupin's roster reader, and by nothing before: no session file, no parameter on the door. (2) A new test, Inbox-9, proves it in Phase 2. (3) The words "and stamps its question with the same name" are withdrawn from ruling 3 of row 239. Your test of the owed route stays a strict expected failure, counted with Phase 2 and no longer beside Kernel-4; detail 8 of the amendment gives its new name and reason. (5) Rick's rule: every time is local time in `app timezone`, and UTC is used only to make a local time. A time with no offset is local time, never UTC: this reverses detail 6 of row 235 and its test. (6) One clock module, kernel_clock.py, sixteen tests, in the amendment; socket_catch_up.py lines 94 and 95, inbox.py line 60, jobs.py line 163, restart_guard.py line 81 and the start time at kernel_service.py line 190 go through it, and a test of yours applies find_stray_clock_reads to the package. (7) Lupin's stored times leaving as UTC is a ticket for lupin, nothing of yours. Nine details set without a click are row 253, Rick's to confirm; the work is yours to place in the task store. Rows 250 and 251 are not yet read. Answer with notify( job_id="agy-00000001", priority="medium", suppress_ding=True ).

**The ticket for lupin** (row 254; pasted by Rick to the persona on the development server):

> A ticket for lupin, from UHW planning (row 254 of its "Outstanding actions"; ruled by Rick on 2026-12-05). Rick's rule: Lupin's services send local times, in `app timezone`, and UTC is used only to make a local time. By reading at `6ea5d44ad5`, the notification routes do not follow it for stored times: the database connections are opened with `-c timezone=utc` (`src/cosa/rest/db/database.py`, lines 196, 206 and 221), the columns are `DateTime( timezone=True )` (`postgres_models.py`, lines 618 and 628), and the routes write them with a bare `.isoformat()` (`src/cosa/rest/routers/notifications.py`, lines 2380, 2493, 2579, 2580 and 3079; `routers/dm.py`, line 3402), so `created_at` and `responded_at` leave as UTC with `+00:00`, while the same answers' `timestamp` is local (`get_local_timestamp`, `notifications.py`, line 453). Asked: (1) confirm or correct the reading with one value of each as a route returns it; (2) send stored times as local time with their offset, converted where they are written out, the database left as it is. Nothing in the kernel waits on it: the kernel converts whatever offset arrives.

## Row 241: how a direct message reaches a kernel persona (ruled 2026-12-05). Nothing to run; the note for the builder

Nothing here is Rick's to run. Lupin learns a kernel persona as a recipient at the Move clock, by the roster reader (the exit-criteria spec's amendment of 2026-12-05 for row 241); Inbox-8 proves it in Phase 2.

**The note for the builder** (kept as the record; one message, sent by planning over the notification bridge after the commit, row 247):

> Planning for María, row 241 ruled (how a direct message reaches a kernel persona; three for three, and a fourth on the states) and pushed: pull, then read the last section of the exit-criteria spec, dated 2026-12-05, row 241, and the section of the same date that ends the inbox envelope spec. Nothing of yours changes now. (1) Lupin learns a kernel persona as a recipient at the Move clock, by its roster reader; the kernel writes no session file and registers nothing. (2) Your catch-up's request for direct messages stands as built; its empty list is correct until then. (3) A new test, Inbox-8, proves the arrival in Phase 2; it is not Kernel-4's. (4) Every persona not closed is a recipient, the rule of holds_socket. From your entry of 15:12: question 1 (a test cannot stamp a voice name on a question) is row 249 and gets a session; do not write a session file for it meanwhile. Question 2 (the catch-up run after the wake, 7e45f43) is row 250, planning's to read and confirm. Question 3 (the accounts for project default) is recorded on row 244. Sam's finding on a row left provisioning is row 251. Answer with notify( job_id="agy-00000001", priority="medium", suppress_ding=True ) only if something here is wrong.

## Row 239: the engines' accounts in Lupin, zero tokens (ruled 2026-12-05). Made and measured on the test VM; owed on every other host and after a rebuild of the test database (row 244)

```bash
cd /mnt/lupin-data/unified-headless-wrapper && bash -ic 'python3 src/captures/row239_engine_accounts.py'           # measure: do the accounts exist, and which socket a message addressed to one reaches
cd /mnt/lupin-data/unified-headless-wrapper && bash -ic 'python3 src/captures/row239_engine_accounts.py --make'    # make the two accounts where absent; port 8000's container only
```

**Standing accounts, by Rick's word of 2026-12-05: they are not removed after a test run.** `agy@lupin.deepily.ai` and `jetski@lupin.deepily.ai` exist in the user table of the test VM's destructive-test server (port 8000, container `lupin-rest-test`) so that Lupin's door accepts a person's message to a kernel persona; nobody signs in as them (the plain `user` role, a random password never printed or kept, no API key). Made 2026-12-05 at 14:26 (US East Coast) and measured the same minute: `src/captures/out/row239-engine-accounts-made-lupin-host-test-20261205.txt` and `row239-engine-accounts-measured-lupin-host-test-20261205.txt`. A message addressed to either reaches only the socket its `job_id` names; an address with no account is still answered 404. **Never use lupin's `create_service_account_postgres.py` for them:** it replaces the service account's key file. A new project needs its own two accounts (`PROJECT` in the script); a rebuilt test database needs `--make` again.

**The note for the builder** (kept as the record; one message, sent by planning over the notification bridge after the commit, row 246):

> Planning for María, row 239 ruled (five for five, and a sixth on the accounts) and pushed: pull, then read the last section of the Phase 1 spec, dated 2026-12-05, row 239, and the sections of the same date that end the inbox envelope spec and the stable identifier spec. (1) The 404: the sender stays as row 216 ruled it. Lupin now holds an account for each engine's address on the test VM, agy@lupin.deepily.ai and jetski@lupin.deepily.ai, made by planning and standing (src/captures/row239_engine_accounts.py); measured, a message addressed to either reaches only the socket its job_id names. Kernel-4's own line and Inbox-7's human-message test should pass as written: take their marks off. Nothing in the kernel changes. (2) A live answer is taken on the socket it arrived on: a frame that names no asker is taken, a frame that names one must name this persona (takes_live_answer). A ticket asks lupin to write the asker's identifier into the event. (3) The rule stands: no voice name, no request. A test that needs the owed answers spawns its persona with the voice name 'test persona' in the request body and stamps its question with it. (4) Every persona that is not closed holds a socket from the moment the kernel serves, with or without an engine, and a message that arrives for one with no engine wakes it through deliver. Planning read that only a spawn's start and a successful adoption start a socket today, so a persona woken later holds none: say whether that reading is right. (5) The first reconnect wait: your copy stands, 2 seconds before the shortening, as lupin's class computes it; row 217's words are corrected. The reference module socket_admission.py and its 23 tests are inlined in the Phase 1 spec's section. The other items of your 22:34 entry (seat 2's three readings, the sign-in gate, the banner, the installer's interpreter) are row 245 and are not ruled yet. Also still asked: whether you sent planning anything between 11:47 and 13:37 Eastern on 2026-12-05, when the inbox listener was down; and whether any test expects a direct message at a kernel persona on the test VM (row 241). Answer with notify( job_id="agy-00000001", priority="medium", suppress_ding=True ).

**The ticket for lupin** (row 243; pasted by Rick to the persona on the development server):

> A ticket for lupin, from UHW planning (row 243 of its "Outstanding actions"; ruled by Rick on 2026-12-05). The answer event carries no identifier of the asker, and lupin's own listener needs one. `POST /api/notify/response` broadcasts `notification_responded` through `emit_to_user_or_listener_sync` with `job_id = notification_job_id or asker_hash8` as the routing argument (`src/cosa/rest/routers/notifications.py`, lines 2329 to 2345), but the event's `data` holds only `notification_id`, `response_value`, `timestamp`, `time_display` and `date_display`. `CcNotificationListener._handle_answer_responded` reads `job_id` from the data or the frame's top and returns when it is not in `accepted_ids` (`src/lupin_cli/claude_code/hooks/lib/cc_notification_listener.py`, lines 499 to 502), so the live arm never fires and every late answer waits for the catch-up. Measured on the test VM on 2026-12-04 (UHW `src/captures/out/row211-owed-probes-lupin-host-test-20261204.txt`, section C): the frame reaches the asker's socket and names no `job_id` anywhere. Asked: write the routing identifier into the event's data as `job_id`. The Lupin kernel will take a frame that names no asker on the socket it arrived on, and one that names an asker only when it is the persona's own, so the change needs nothing on the kernel's side.

## Row 211: the probes the plan for phase 4 still owed, zero tokens (2026-12-04). Run on the test VM; nothing owed but Rick's look (row 240)

```bash
cd /mnt/lupin-data/unified-headless-wrapper && bash -ic 'python3 src/captures/row211_owed_probes.py'                          # sections A to E; restarts nothing
cd /mnt/lupin-data/unified-headless-wrapper && bash -ic 'python3 src/captures/row211_owed_probes.py --restart --guard-only'   # the restart guard asked once; restarts nothing
cd /mnt/lupin-data/unified-headless-wrapper && bash -ic 'python3 src/captures/row211_owed_probes.py --restart'                # ON RICK'S WORD ONLY: one restart of port 8000, through the guard
```

Run 2026-12-04, about 22:10 (sections A to E) and 22:16 (the restart, on Rick's word): `src/captures/out/row211-owed-probes-lupin-host-test-20261204.txt` and `row211-restart-with-a-socket-open-lupin-host-test-20261204.txt`. The persona's socket is held with the service sign-in (`[lupin]` of `~/.lupin/config`), the human is the test account (`LUPIN_TEST_EMAIL`), posts carry the kernel's key; each sign-in is made once, since 5 refusals in 15 minutes lock an account. The restart loads `restart_guard.py` from `src/uhw_kernel/` once the build has it there, and until then from `.scratch/row220/` (planning's copy, extracted from the Phase 1 spec). **Rick's look (row 240):** through a tunnel to the test VM's port 8000 (not the development server's, which a local port 8000 may already be bound to), signed in on that address, open `/app/docs?path=lupin/io/tmp/2026.11.12-uhw-nov-11-status-report.md` and say whether the document is rendered as a page. `http://localhost:8000` is right only on the test VM itself.

## Row 220: a note to the builder on the guard of the reconnect's test, zero tokens (ruled 2026-12-04). Sent by planning over the notification bridge after the commit (row 238)

Nothing to run. **The note for the builder** (kept as the record; one message, not pasted):

> Planning for María, row 220 ruled (six for six) and pushed: pull, then read the last section of the Phase 1 spec, dated 2026-12-04, row 220. It names the two inputs of may_restart_test_server, which stands unchanged. (1) Jobs of others: run lupin's own idle check as a separate program, PYTHONPATH=<lupin root>/src python3 -m cosa.rest.venue_idle --port 8000, from lupin's tree, and read its exit code; nothing of lupin is imported. (2) Only exit 0 clears the test; busy, unknown and a check that could not be run all hold it back. (3) A deploy is under way when the time in .deployed-ref is later than the StartedAt of lupin-rest-test, or that container started less than 300 seconds ago. Your two signs were measured against the 19:01 deploy and miss it: the stamp is written once, 86 seconds before the container is replaced, and the deploy last asked the new server something 86 seconds after its start. (4) No clock of promotion windows. (5) The test restarts with docker restart lupin-rest-test, which keeps the container, and takes three readings (Created, StartedAt, the stamp's line): before, when the command returns, and once the reconnect is seen. The run counts only if Created and the stamp never changed and StartedAt moved once, at or after the command; otherwise it is not run, with the cause named. (6) It asks every 10 seconds for up to 600, then is not run with the sentences that held it; the figures are constants, not kernel settings. The reference module is restart_guard.py with twenty-five tests, inlined there; it runs no command and reads no file, so your test supplies the readings. How your runner shows not run is yours to choose and to list in BUILD.md. Six details wait on Rick's confirmation (row 237); build on them as written. Answer with notify( job_id="agy-00000001", priority="medium", suppress_ding=True ): can it be built as written, and does anything in it contradict the build?

## Row 220: what Lupin's test server and a deploy show on the test VM, zero tokens (2026-12-04). Run once on the test VM; nothing owed

```bash
cd /mnt/lupin-data/unified-headless-wrapper && python3 src/captures/row220_restart_guard_facts.py
```

Read-only: it restarts nothing, submits nothing and signs in nowhere. Prints seven sections: what `GET /api/busy` answers on ports 8000 and 7999 with no sign-in, and lupin's own idle verdict; the two server containers' creation and start times; the deploy stamp against those starts; the deploys in the deployed tree's reflog against the promotion windows; the windows as lupin's settings give them; lupin's count of each server's starts; and what reached the test server in the fifteen minutes after its last start. Run again after any deploy that changes the order of work in lupin's `lupin-vm.sh`. Output of 2026-12-04: `src/captures/out/row220-restart-guard-facts-lupin-host-test-20261204.txt`.

## Row 236: a ticket for lupin, the list of direct messages made pageable, zero tokens (ruled 2026-12-04, row 235). Owed: Rick pastes it to the persona on the development server

Nothing to run. **The message for the development server,** pasted verbatim:

```text
Please file a ticket in Lupin, and implement it when its turn comes: make the list of direct messages pageable from oldest to newest. Nothing waits on it today; the Lupin kernel is being built without it and returns to it once it lands.

THE PROBLEM. GET /api/dm/list in its inbox view (no thread_id) returns the rows newer than `since`, newest first, cut at `limit`, which is clamped to 200 (src/cosa/rest/routers/dm.py, execute_dm_list; src/cosa/rest/db/repositories/notification_repository.py, get_dm_inbox: created_at > since, order by created_at descending, limit). A caller catching up after an absence therefore gets the newest 200 and has no way to reach anything older: a second request with the same `since` returns the same 200, and there is no parameter that says "older than this" or "oldest first".

WHO IS AFFECTED. The Lupin kernel asks this route once each time a persona's socket connects, with session_id = the persona's eight-character identifier, scope=session, since = its ledger's cursor, limit=200. If more than 200 direct messages were addressed to one persona while its socket was down, the older ones are never delivered. The kernel records the case (`socket.caught_up` with `cut: true`) and cannot repair it.

WHAT IS ASKED, the smallest change that closes it:
1. A new optional query parameter on GET /api/dm/list, `order`, taking `desc` (the default: today's behavior, unchanged for every existing caller) or `asc`. With `order=asc` the inbox view returns the rows newer than `since` oldest first, cut at `limit`.
2. With `order=asc`, a caller pages forward by sending the last row's `created_at` as the next `since`, until fewer than `limit` rows return.
3. Rows that share one `created_at` must not be lost at a page's edge. Either order by ( created_at, id ) and document that a caller may see a row twice across pages (the kernel's ledger drops a duplicate), or offer a cursor that carries both. Say which in the route's description.
4. An unrecognised `order` is refused 400, as an unrecognised `scope` already is; it is never silently treated as `desc`.
5. The response echoes the `order` applied, beside `scope`.

NOT ASKED. No change to the thread view (it is already ascending), to the default order, to the limit's clamp of 200, or to what session_id and scope do.

DONE WHEN. A test stores 450 direct messages for one recipient session, then reads them with order=asc, limit=200 and `since` advanced from each page's last row: three requests return 200, 200 and 50 rows, every message is seen at least once, in ascending order of created_at; and the same read without `order` returns what it returns today.

SOURCE. The Unified Headless Wrapper repository, src/rnd/v0.0.1/00-status.md, row 236 of "Outstanding actions"; the Phase 1 spec's amendment of 2026-12-04 for row 212, "What follows from them". Lupin read at 70020141c3. Please tell Rick the ticket's number and, later, the commit that lands it.
```

## Row 212: a note to the builder on the records of a persona's socket and the catch-up, zero tokens (ruled 2026-12-04). Sent by planning over the notification bridge after the commit

Nothing to run. **The note for the builder** (kept as the record; one message, not pasted):

> Planning for María, row 212 ruled (six for six) and pushed: pull, then read the last section of the Phase 1 spec, dated 2026-12-04, row 212, and the sections of the same date that end the inbox envelope, log and console specs. (1) inbox.received and inbox.written are level info. (2) Five record kinds, written to the persona's log, fields as tabled: socket.connected (info on the first connect, notice after a drop), socket.dropped (notice), socket.sign_in_refused (alert; the record row 210 left open), socket.caught_up (info; notice when cut), socket.catch_up_failed (notice). (3) Nobody is sent anything when a socket stays down. (4) A persona takes only owed answers whose asker's identifier is its own; a persona with no voice name makes no request. (5) Each answer is acknowledged to Lupin after the ledger write; the route reads a JSON body, so the shared sender gains a body. (6) A failed catch-up request is asked again on the reconnect waits, the socket left open. The reference module is socket_catch_up.py with thirty tests, inlined there; Inbox.catch_up is unchanged and no reconnect module is owed (row 217). Direct messages are asked for once, 200 at most: lupin's route returns the newest first and cannot be paged. Two things to assert on the test VM and report: that a live answer event names the same notification id as the owed item's id, and whether Lupin's times carry an offset. Row 233 (lupin's deploy of the sign-in setting) is still open; I will tell you when it lands. Answer with notify( job_id="agy-00000001", priority="medium", suppress_ding=True ): can it be built as written, and does anything differ from what is built?

## Row 212: the records of phase 4's inbound part and lupin's two catch-up routes, zero tokens (2026-12-04). Run once on the test VM; nothing owed

```bash
cd /mnt/lupin-data/unified-headless-wrapper && bash src/captures/row212_inbound_records_facts.sh
```

Read-only, on a host that holds the planning checkout and lupin's (its path is the one argument, `/mnt/lupin-data/lupin` when absent). Prints sixteen lines of names and counts: the kinds with a console level, the inbox's kinds the build writes, the socket's kinds (none), where the catch-up is built and what calls it, and the parameters and item fields of lupin's two catch-up routes. Output of 2026-12-04: `src/captures/out/row212-inbound-records-facts-lupin-host-test-20261204.txt`.

## Row 210: can the kernel hold a persona's socket with the service sign-in the host already holds, zero tokens (2026-12-04). Run once on the test VM; nothing owed

```bash
cd /mnt/lupin-data/unified-headless-wrapper && bash -ic 'python3 src/captures/row210_service_sign_in_probe.py'
```

On the test VM, against port 8000, through an interactive shell so that `~/.bashrc`'s exports are read. It signs in as the `[lupin]` section of `~/.lupin/config` (`--section <name>` reads another), holds a persona's listener socket with that token, and posts three low-priority replies with the kernel's key, addressed to the test account and never to the owner. No password and no token is printed. Output of 2026-12-04: `src/captures/out/row210-service-sign-in-lupin-host-test-20261204.txt`.

## Row 229: a note to the builder on its eight questions of phase 3 (the control API and the registry's row), zero tokens (ruled 2026-12-04, row 199). Done 2026-12-04: sent by planning over the notification bridge at 17:56 (US East Coast) and confirmed read at 17:57

Nothing to run. **The note for the builder** (kept as the record; it was not pasted):

> Planning has ruled your eight questions of phase 3 on the control API contract and the registry's row (`BUILD.md`, 2026-12-01: 22:25, items 1, 4, 5, 6 and 9; 21:45, choice 2; 18:20, the lines on the row, `spawn.reason` and the schema number). Pull and read the last section of the control API contract spec, dated 2026-12-04, row 199, and the sections of the same date that end the canonical persona name spec, the fleet spec, the Phase 1 spec, the kernel lifecycle spec and the engine sign-in and quota spec.
>
> **Stands as you built it:** (1) `caller_unidentified`, 403, with your message; a process id of zero stays the operator. (4) `voice_persona` is set by the body of `POST /personas` and by nothing else. (5) `open_call` is computed when the row is read. (6) `{ role, manifest }` is the body for a whole manifest; the path form and the YAML body are withdrawn from the spec. `last_turn_at` joins the contract's table as a diagnostic field.
>
> **Changes, five:**
> 1. **The row stores no `name`.** Remove the field. Every line the kernel writes names a persona by `get_display_name( row.voice_persona, row.role, settings )`, in the contract amendment's reference module: the configured spelling `cc session voice persona <key> display name`, else each word capitalized with a period after an honorific, else the role. The row of record shows a computed `name`.
> 2. **`spawn.reason` is five words.** `worktree_refused` and `engine_vetting_failed` are confirmed; delete `voice_chain_exhausted` (it is `voice_persona_unavailable`).
> 3. **A body whose `role` is not the manifest's `role`** is refused 422 `invalid_value`, `detail: { field: "role", rule: "manifest_role", value, manifest_role }`.
> 4. **The schema number moves on every change to the stored fields,** with a migration even when it changes nothing, so the old file is always kept. Number 1 is the row once change 1 is built; delete the test VM's registry files once. Add the unit test that pins the number to the stored fields (`find_schema_pin_fault`).
> 5. **`fallback_model`:** validation sees only that it is text and is not `model`; the different-pool rule is applied at admission and at `PATCH`, in Phase 2, not now.
>
> Copy the reference module's eighteen tests into the suite. No test name is added and none moves. Your own bug, the scope flag never wired (`kernel_service.py`, lines 202 and 206), is recorded as row 230 and needs no ruling.

## Row 199: the built control API and registry row against the contract, zero tokens (2026-12-04). Run once on the test VM; nothing owed

```bash
cd /mnt/lupin-data/unified-headless-wrapper && bash src/captures/row199_control_api_and_registry_facts.sh
```

Read-only, any host with the planning checkout. Prints forty lines of names and counts: the row's stored fields against the contract's table, the error codes against its catalogue, the six words for a failed start and where each is used, the schema number, the body of `POST /personas`, and where a persona's name and the fallback model are read. Output of 2026-12-04: `src/captures/out/row199-control-api-and-registry-facts-lupin-host-test-20261204.txt`.

## Row 211: does a client signed in by a script count as the human connected, zero tokens (2026-12-02). Run once on the test VM: refused at the sign-in. Owed again once row 224 is done

```bash
cd /mnt/lupin-data/unified-headless-wrapper && bash -ic 'python3 src/captures/row211_human_connected_probe.py'
```

On the test VM, against port 8000. Run through an interactive shell, so that `~/.bashrc`'s exports are read. It signs in as the test account the environment holds (`LUPIN_TEST_EMAIL` and `LUPIN_TEST_PASSWORD` from 2026-12-02 20:22; `--account <PREFIX>` reads another pair; neither is printed), refuses an account that is the owner's or on the approver map, holds a browser's session and then a persona's listener session, and posts about six low-priority notifications to that account with the kernel's key. It writes `src/captures/out/row211-human-connected-<host>-<date>.txt`. **Run 2026-12-02 19:39: `/auth/login` answered 401 and nothing more was tried** (the same pair was refused once on port 7999 too). **Run again at 20:22 with the second pair: 401 again.** Lupin's sign-in locks an account after repeated failures: run it once after the account is made valid, not in a loop.

## Row 207: a note to the builder on the memory kill, Pressure-6 and the tests of phase 3's stop, zero tokens (ruled 2026-12-02, row 206). Done 2026-12-04: sent over the notification bridge and confirmed built

Nothing to run. **The note for the builder** (for Rick to paste into Maria's session):

> Planning has ruled the three questions of yours that stood before phase 3's stop (`BUILD.md`, 2026-12-02 11:56, items 1 and 2, and 12:53, item 1). Pull and read the last section of each of three specs, all dated 2026-12-02, row 206: the host capacity spec (`specs/2026.11.10-t25-host-capacity-spec.md`), the context exhaustion spec (`specs/2026.11.09-t23-context-exhaustion-spec.md`) and the Phase 1 spec.
>
> **1. The memory kill (Capacity-6): your option (a), ruled.** The kernel watches each running persona's `memory.events`: it holds the file open, is woken when it changes (`poll`, `POLLPRI`), reads the count at once and tells a rise through `report_oom_kill`. The session reads the file once more, by path, at the instant its engine ends. The sampler still reads it at each pass. The three share one count for each launch, so one kill is told once. No kill is ever inferred from a signal 9. The host capacity spec gives `memory_kill_watch.py` with sixteen tests; place it beside `capacity.py`, under a task row you add. Planning measured this on the test VM with one process alone in a capped scope: both readings caught the count twenty times of twenty, and systemd remembered nothing half a second later (`src/captures/row206_kill_in_a_scope_of_one.py`). **Capacity-6 now requires:** the allocator exits 137; `session.oom_killed` with `killer: cgroup` is written for the persona within two sampler passes; the row survives. The test no longer reads the scope's count. `memory_kill_test_shape.py` is given again whole: `is_kill_proved` takes the exit code and the persona's kill records. Capacity-3 gains four clauses on the fakes. If Capacity-6 still fails with the watch built, stop and report it: the question returns to planning.
>
> **2. Pressure-6: in two phases.** In phase 3, on the real engine: after the spawn the row's `pressure` is `{ ratio: null, status: unknown }` and `reported_model` is null; after one turn that calls no tool, a `usage` record is in the log, both fields are as they were, and the log holds exactly one `pressure.unmeasured` with that turn's id. Your test keeps its spawn and its turn and changes what it asserts. In phase 5, with the shim: the equality you wrote, on a turn that calls at least one tool. AGY names its model only in the hook around a tool call, so your one-word turn would have failed in phase 5 as well. Your options (b) and (c) are not taken; no ruling of 2026-11-29 changes.
>
> **3. The stop is checked by name, not by a count.** It is Kernel-2's own line and the twenty-one names of the reviewed plan's table (line 427), each green, none skipped, every clause proved where its own wording requires: on the test VM for a clause that names the test VM, a real scope, a real installed unit, the real engine or lupin's real files; where it runs for a clause on a copy. Put one table in `BUILD.md`: name, the test functions that prove it, where each runs, result; list any clause with no proof as owed before the stop. Of the seven names with unit tests only, planning reads: Quota-7, Quota-13 and Quota-15 need nothing more; Card-1 owes "with the owner file as it stands the kernel starts" on the test VM; Settings-7 owes the kernel started under the installed unit; Splainer-2's first part reads lupin's real files wherever the checkout is; **Contract-5 owes a test on the test VM with a real scope**, and its three unit tests stay. For the other fourteen, say clause by clause what your test covers (Fleet-2's other half, for one). Mode-2 and Pressure-6 count at this stop on their phase 3 clauses.
>
> Your four questions of 13:00 on the memory lines are planning's row 209 and are not answered yet. None of them blocks the stop.

## Row 206: the tests of phase 3's stop by name, and a kill in a scope of one, zero tokens (2026-12-02). Both run on the test VM that day. Nothing owed

```bash
cd /mnt/lupin-data/unified-headless-wrapper
python3 src/captures/row206_stop_tests_by_name.py              # the plan's names against the builder's test functions
python3 src/captures/row206_stop_tests_by_name.py --check      # exits 1 while a named test has no test function
python3 src/captures/row206_kill_in_a_scope_of_one.py          # ten trials, about a minute; no engine is started
```
The first reads this checkout only. The second starts one process alone in a scope capped at 64 MiB, in a slice of its own, lets it allocate 256 MiB, and says what five witnesses saw of the kill. Output: `src/captures/out/row206-kill-in-a-scope-of-one-<host>-<date>.txt`. **Read 2026-12-02:** 21 names, 15 test functions on the test VM (14 of the 21 and Kernel-2's own line), 7 names with unit tests only, none without a test; the kill's count read 20 times of 20 by a watcher and at the parent's wait, `not-found` from systemd every time, the slice above counting each kill.

## Row 204: a note to the builder on Capacity-6 and Mode-2's last clause, zero tokens (ruled 2026-12-02, row 198). Done 2026-12-04: sent over the notification bridge and confirmed built

Nothing to run. **The note for the builder** (for Rick to paste into Maria's session):

> Planning has ruled your Capacity-6 question and Mode-2's last clause (your entries of 2026-12-01 22:25, items 7 and 8, and 2026-12-02 10:53, item 1). Pull and read the last section of the host capacity spec (`specs/2026.11.10-t25-host-capacity-spec.md`, dated 2026-12-02, row 198); it holds a reference module with nine tests. Five rulings, all Rick's. (1) Capacity-6's cap is 384 MiB (402653184 bytes), not 64 and not 256: planning measured `agy` 1.5.22 at 137 to 151 MiB merely to start, and 384 leaves a turn the widest room while the allocation still cannot fit. It is the test's number; no setting changes. (2) The 512 MiB allocation is not a tool call. The test starts an allocator through `systemd-run --user --scope`, which writes its own pid into the persona scope's `cgroup.procs` and touches every page; measured to work on the test VM (a process of a plain login session is refused, so it must start through the user manager). It costs no tokens and is built now, in phase 3. (3) Connect the memory sampler in phase 3: the persona host runs `capacity.MemorySampler` over every running row and calls `report_oom_kill`, as the spec's Section 3 says. The reviewed plan named no phase for it, so add a task row of your own under phase 3. Capacity-6 is whole at phase 3's stop: the allocator exits 137; the scope's `memory.events` counts at least one `oom_kill` more than before it ran (two is usual: under 384 MiB the engine dies with the allocator); `session.oom_killed` is written within two sampler passes; the registry row survives. (4) The negative control (no swap bound, the process survives) runs only on a host that has swap. The test VM has none, so there the test reports the control as not applicable, in the reference module's sentence, and it is not a failure. (5) Mode-2's last clause (a turn that writes a file and runs a command) moves to phase 5, with the shim; Mode-2 counts at phase 3's stop on its three other clauses, and you list the fourth under "not run in this stage". Phase 3's stop is still 21 of Kernel-2's 24. Your entry of 11:56 is read: Pressure-6 and the names of the stop's 21 tests are planning's row 206, taken up next; it is the one thing of planning's that still stands before phase 3's stop, so go on with Capacity-6 and the sampler meanwhile. Your other questions of phase 3 are planning's rows 199, 200 and 201, and of phase 2 row 191; none blocks the stop, so build on your own readings until each is answered.

## Row 198: what the real `agy` needs to start under a memory cap, zero tokens (2026-12-02). Run twice on the test VM that day. Nothing owed

```bash
cd /mnt/lupin-data/unified-headless-wrapper
src/captures/row198_engine_start_under_a_cap.sh                 # caps of 64, 128, 192, 256, 384 and 512 MiB; about three minutes
src/captures/row198_engine_start_under_a_cap.sh "256 384"       # or the caps named
```
It starts `agy` under each cap in a scope of its own, outside `lupin-personas.slice`, sends it no message, then runs a 512 MiB allocator inside the same scope; a last leg tries to join a scope from outside it. Output: `src/captures/out/row198-engine-start-under-a-cap-<host>-<date>.txt`. **Read 2026-12-02 (agy 1.5.22):** the engine dies at 64 and 128 MiB and starts from 192 MiB, at a peak of 137 to 151 MiB; the allocator is killed under every cap; a process started through `systemd-run --user --scope` can join another scope, one from a login session cannot. Run it again after an `agy` update before trusting the cap the test names.

## Row 195: a note to the builder on its eight questions of phase 1, zero tokens (ruled 2026-12-01, row 189). Pasted by Rick 2026-12-02 (row 195 done). Nothing owed

Nothing to run. **The note for the builder** (for Rick to paste into Maria's session):

> Planning has answered your eight questions of phase 1 (`BUILD.md`, 2026-12-01 18:20, "Owed to planning", lines two to nine). Pull and read the last section of the Phase 1 spec (`specs/2026.10.24-phase1-kernel-and-jetski-family-adapter-spec.md`, dated 2026-12-01, row 189); its table has one row for each question, "What the builder changes" lists the code, and it holds a reference module with twenty tests. Three of your readings stand and need no change: the log redacts each string value first and then the line; the cap keeps a quarter of the cap from each end; `search_web` maps to `other`. Five change the build. (1) Rick ruled the framework's names: the event kinds `tool` and `tool_done` become `tool_start` and `tool_end` everywhere they are named as kinds, the keys of `TEXT_PATHS` and the log's `event_kind` values included; the field `tool`, a tool's name, keeps its name. List the renames old beside new. (2) `pyramid.py`: among the spoken lines, any line that begins `<<<` is dropped and never spoken (a misplaced document marker, an unknown marker, and an escaped line once its space is removed), before the lines are counted; an escaped line dropped this way is recorded under `spoken_markup`. (3) `pyramid.py`: the slug drops a hyphen left at the end by the cut at 40. (4) `configuration_tables.py`: the refusal reads `not one of the following values [window tokens, ceiling tokens]: 'ceilng tokens'`, the offending text being the key's last two words. (5) `log/mapper.py`: `LEVELS` gains `session.launch_refused` and `session.launch_silent` as alerts and `pressure.unmeasured` as info. Your four questions of phase 2 are a separate row and are not answered yet.

## Rows 190 and 194: `kernel lupin start request timeout seconds` into lupin's two files, and a note to the builder, zero tokens (ruled 2026-12-01, row 188). Lupin's lines written, deployed and checked at 0 faults 2026-12-02 (lupin at `c074c8a95a0`; row 190 done). The note was not needed: the builder read the amendment itself (row 194, done 2026-12-02). Nothing owed

**On the development server, by lupin's implementer** (row 190; one lupin commit):
```bash
cd /mnt/DATA01/include/www.deepily.ai/projects/unified-headless-wrapper && git pull --rebase
python3 src/captures/t15_kernel_settings_for_lupin_files.py --lupin <the lupin checkout> --emit /tmp/kernel-settings
grep -h 'kernel lupin start request timeout seconds' /tmp/kernel-settings/*.ini
# 1. src/conf/lupin-app.ini, [Lupin: Baseline], beside the other `kernel …` lines: add
#       kernel lupin start request timeout seconds = 10
# 2. src/conf/lupin-app-splainer.ini, [default]: add the fragment's line for that setting, word for word
python3 src/captures/t15_kernel_settings_for_lupin_files.py --lupin <the lupin checkout> --check
```
`--check` must print `0 faults` before lupin is committed. Then one lupin commit, and a deploy to the test VM. Nothing else in lupin changes: no code, no other line.

**On the test VM, after the deploy:**
```bash
cd /mnt/lupin-data/unified-headless-wrapper && git pull --rebase
python3 src/captures/t15_kernel_settings_for_lupin_files.py --check --lupin /mnt/lupin-data/lupin --block "Lupin: Testing"
```
`0 faults` closes row 190. **Before the deploy, 2026-12-01 (lupin at `6663b02c4f`): it prints 2 faults,** both naming this setting.

**The message for the persona on the development server that owns lupin's settings** (row 190; for Rick to paste):

> One kernel setting ruled on 2026-12-01 is not yet in lupin (UHW row 190); please add it in one commit. In the unified-headless-wrapper checkout (`/mnt/DATA01/include/www.deepily.ai/projects/unified-headless-wrapper`), after `git pull --rebase`, run `python3 src/captures/t15_kernel_settings_for_lupin_files.py --lupin <your lupin checkout> --emit /tmp/kernel-settings`. It writes two fragments under `/tmp/kernel-settings` and does not touch lupin. (1) In `src/conf/lupin-app.ini`, in `[Lupin: Baseline]`, beside the other `kernel …` lines, add `kernel lupin start request timeout seconds = 10`. It goes in the baseline block and in no host block. (2) In `src/conf/lupin-app-splainer.ini`, in `[default]`, beside the other `kernel …` lines, add the line for `kernel lupin start request timeout seconds` exactly as `/tmp/kernel-settings/lupin-app-splainer.kernel-fragment.ini` words it. Align each line as its neighbours are and change no other line. Then run `python3 src/captures/t15_kernel_settings_for_lupin_files.py --lupin <your lupin checkout> --check` from the same checkout: it must print `0 faults` before you commit. Commit to lupin's working branch, push, and tell Rick it is ready to deploy to the test VM.

**The note for the builder** (row 194; for Rick to paste into Maria's session):

> Planning's amendment of the Phase 1 spec for the stage 1 review is committed (`specs/2026.10.24-phase1-kernel-and-jetski-family-adapter-spec.md`, the last section, dated 2026-12-01, row 188); pull and read it before `lupin_client.py`. It closes your task row `2d61b618`. Four things in it differ from the reviewed plan, by Rick's rulings of the same evening, and the spec stands where they differ. (1) "Systemd restarts the service" was wrong for exit code 78: the unit carries `RestartPreventExitStatus=78`. So a Lupin that refuses the connection, or does not answer in time, ends the start with **exit code 1**, which the unit retries; any answer other than 200 stays exit code 78. (2) Your own test `Lupin-request-1` therefore exits 0, 78, 1 and 1 (200, 401, a closed port, no answer in time), not 0 once and 78 three times. (3) The wait is a new required setting, `kernel lupin start request timeout seconds`, a whole number from 1 to 60, starting at 10 in the baseline block; you choose which reader holds it and list it in `BUILD.md`, with the name of your constant for exit code 1. Lupin's two files do not carry the setting yet (planning's row 190), so a start on the test VM that reads it refuses until lupin is deployed. (4) The three sentences the start writes are worded in the amendment's table; use them letter for letter. The amendment also records your move of `context_window_lookup.py` to phase 1 and the file name `config/utility_stand_in.py`. Your phase 2 questions are planning's row 191, and your phase 1 questions row 189; neither is answered yet.

## Row 176: a persona's spoken reply against Lupin's door, zero tokens (ruled 2026-12-01). Run on the test VM 2026-12-01, and again that evening after lupin's merge `50cb49c7c` was deployed there: section B prints `yes` (row 183 done). Nothing owed

```bash
cd /mnt/lupin-data/unified-headless-wrapper && git pull --rebase
python3 src/captures/t13_spoken_reply_to_lupin_probe.py | tee src/captures/out/t13-spoken-reply-to-lupin-$(hostname -s)-$(date +%Y%m%d).txt
```
It reads lupin's source and sends four requests to port 8000, each to an account that does not exist; nothing is stored or shown. `--no-requests` reads the source only. **Row 183 is done when section B prints "`notification_id` in every one of them: yes".** On 2026-12-01 it printed `no`, lupin at `f5948f1e5d`.

## Rows 164 and 174: `kernel launch opening seconds` and `kernel lupin owner file` into lupin's two files, zero tokens (ruled 2026-11-29, row 156, and 2026-11-30, row 114). Lupin's lines written, deployed and checked at 0 faults 2026-11-30 (lupin at `9dd74a35ae`; row 164 done). The owner file written on the test VM the same evening (row 174 done). Nothing owed

**Nothing in this block is still to run on the test VM;** it is kept as the record of what was done, and as the model for another host.

**On the development server, by lupin's implementer** (one lupin commit for both rows):
```bash
cd /mnt/DATA01/include/www.deepily.ai/projects/unified-headless-wrapper && git pull --rebase
python3 src/captures/t15_kernel_settings_for_lupin_files.py --lupin <the lupin checkout> --emit /tmp/kernel-settings
grep -h 'kernel launch opening seconds\|kernel lupin owner file' /tmp/kernel-settings/*.ini
# 1. src/conf/lupin-app.ini, [Lupin: Baseline]: add
#       kernel launch opening seconds = 30
# 2. src/conf/lupin-app.ini, [Lupin: Testing], beside `kernel lupin url` and `kernel lupin key file`: add
#       kernel lupin owner file = ~/.lupin/kernel-owner-address
# 3. src/conf/lupin-app-splainer.ini, [default]: add the fragment's two lines for those settings, word for word
python3 src/captures/t15_kernel_settings_for_lupin_files.py --lupin <the lupin checkout> --check
```
`--check` must print `0 faults` before lupin is committed. Then one lupin commit, and a deploy to the test VM. Nothing else in lupin changes: no code, no other line.

**On the test VM, by Rick, once** (row 174; the address is that of the human account on port 8000, which may not be the one `~/.lupin/config` names for port 7999):
```bash
umask 077 && printf '%s\n' '<the address of the human account on port 8000>' > ~/.lupin/kernel-owner-address
```

**On the test VM, after the deploy:**
```bash
cd /mnt/lupin-data/unified-headless-wrapper && git pull --rebase
python3 src/captures/t15_kernel_settings_for_lupin_files.py --check --lupin /mnt/lupin-data/lupin --block "Lupin: Testing"
```
`0 faults` closes row 164 and, with the owner file written, row 174. **Before the deploy, 2026-11-30 (lupin at `f8ea4daa0a`): it prints 5 faults,** two naming `kernel launch opening seconds` and three naming `kernel lupin owner file`, and its note says no bound was looked at because a required setting is missing.

**The message for the persona on the development server that owns lupin's settings** (for Rick to paste; it replaces the message of the same day that named row 164 alone):

> Two kernel settings ruled on 2026-11-29 and 2026-11-30 are not yet in lupin (UHW rows 164 and 174); please add them in one commit. In the unified-headless-wrapper checkout (`/mnt/DATA01/include/www.deepily.ai/projects/unified-headless-wrapper`), after `git pull --rebase`, run `python3 src/captures/t15_kernel_settings_for_lupin_files.py --lupin <your lupin checkout> --emit /tmp/kernel-settings`. It writes two fragments under `/tmp/kernel-settings` and does not touch lupin. (1) In `src/conf/lupin-app.ini`, in `[Lupin: Baseline]`, beside the other `kernel …` lines, add `kernel launch opening seconds = 30`. (2) In the same file, in `[Lupin: Testing]`, beside `kernel lupin url` and `kernel lupin key file`, add `kernel lupin owner file = ~/.lupin/kernel-owner-address`; it is a fact about one host, so it goes in no other block and not in the baseline block. (3) In `src/conf/lupin-app-splainer.ini`, in `[default]`, beside the other `kernel …` lines, add the two lines for `kernel launch opening seconds` and `kernel lupin owner file` exactly as `/tmp/kernel-settings/lupin-app-splainer.kernel-fragment.ini` words them. Align each line as its neighbours are and change no other line. Then run `python3 src/captures/t15_kernel_settings_for_lupin_files.py --lupin <your lupin checkout> --check` from the same checkout: it must print `0 faults` before you commit (today it prints 5, all naming these two settings). Commit to lupin's working branch, push, and tell Rick it is ready to deploy to the test VM; the deploy is his. You do not create the file `~/.lupin/kernel-owner-address`: Rick writes it on the test VM.

## Row 111: Lupin gains the type `info`, zero tokens (ruled 2026-11-21; the ticket corrected and filed at P0 on 2026-11-30). Owed: lupin's change and a deploy

**On the development server, by lupin's implementer, before the commit; and on the test VM after the deploy:**
```bash
cd <this checkout> && git pull --rebase
python3 src/captures/t23_info_type_places.py --lupin <the lupin checkout>
```
It prints where each place that lists the notification types stands, what the door accepts, both enums' values, and every other line under `src` that lists the types. **"`info` among them: yes" on the test VM closes row 111.** On 2026-11-30 (lupin at `9dd74a35ae`, `out/t23-info-type-places-lupin-host-test-20261130.txt`): no; 14 types accepted; two enums of six and five values; seven lines the first ticket did not name. The ticket as filed is in the context exhaustion spec, the amendment of 2026-11-30 (row 111).

## Row 114: what Lupin's `/api/notify` requires of a card, zero tokens (ruled 2026-11-30). Nothing owed

**Already run on the test VM** (`out/t23-card-to-lupin-lupin-host-test-20261130.txt`, lupin at `abf6da5f85`); on another host only when a session asks:
```bash
cd <this checkout> && git pull --rebase
python3 src/captures/t23_card_to_lupin_probe.py --lupin <the lupin checkout> --url <the server the kernel is pointed at>
```
Part A reads the door from lupin's source: 23 fields, all in the query string, 2 required (`message`, `target_user`); the types and priorities it accepts; no `payload`; the sender it assumes. Part B lists the kernel's settings that name a person (none). Part C makes three requests with the host's key, each refused before anything is stored or shown: the three-field card (422, `target_user` required), `type: info` (400), `type: alert` to an account that does not exist (404). `--no-requests` leaves part C out. Lupin stamps the key's `last_used_at`; nothing else changes.

## Row 165: which mode an engine starts in, and what it then lets a persona do (ruled 2026-11-30). Owed: the development server's run (row 171) and the Jetski host's (row 152)

**On the development server, as the account the engines run under** (zero tokens; row 171):
```bash
cd <this checkout> && git pull --rebase
python3 src/captures/t11_mode_fallback_probe.py agy
git add src/captures/out/t11-mode-fallback-*.txt && git commit -m "Row 171: the mode AGY starts in on the development server" && git push
```
**On a host where Jetski is installed** (zero tokens; row 152), with the blocks below:
```bash
cd <this checkout> && git pull --rebase
python3 src/captures/t11_mode_fallback_probe.py jetski
git add src/captures/out/t11-mode-fallback-*.txt && git commit -m "Row 152: the mode Jetski starts in" && git push
```
Without `--turns` the script calls no model. Part 0 counts the engine's own log files for the line "auto mode is unavailable" and reads whether the host can make a user namespace. Part 1 launches the engine seven times as the kernel launches it, once for each word after `--mode` (none, `auto`, `accept-edits`, `plan`, `default`, `bestn`, a word that is no mode), writes nothing to its input, and prints what it writes to standard error and the opening frame's `permission_mode`. What to read: whether `--mode auto` draws "not available for this account" (the account is not offered Auto mode) or nothing (it is: tell a session, since no host so far is in that state); and that `permission_mode` is `always-proceed`. `MODEL=<a listed name>` when the host does not list `gemini-3.5-flash-lite`.

**With `--turns` (seven short turns on the cheapest listed model; only when a session asks for it):** `python3 src/captures/t11_mode_fallback_probe.py agy --turns`. Each turn asks for a file and a command inside a throwaway workspace and outside it, and records which were done, in which namespaces the command ran, and the turn's status. The raw frames go to a folder beside the report, which git ignores.

**Already run on the test VM; nothing owed:** AGY 1.5.20, `out/t11-mode-fallback-agy-lupin-host-test-20261130.txt`: `--mode auto` refused for the account on every launch; with `--dangerously-skip-permissions` four acts of four under every mode word, in the host's own namespaces; without the flag a sandbox (`request-review`) or a denied first call and an empty `SUCCESS` (`strict`). Ruled: AGY is launched with `--mode accept-edits`.

## Row 156: how an engine refuses a launch, zero tokens (ruled 2026-11-29). Owed: the Jetski host's run (row 152)

**On a host where Jetski is installed** (the cloud workstation or the work laptop), with the row 149 and row 158 blocks' runs below (row 152):
```bash
cd <this checkout> && git pull --rebase
python3 src/captures/t08_refused_launch_probe.py jetski
git add src/captures/out/t08-refused-launch-*.txt && git commit -m "Row 152: how Jetski refuses a launch" && git push
```
It launches the engine six times as the kernel launches it: under a listed model, the retired `gemini-3.8-flash-high` and a name no engine has had, each once with nothing written to its input and once with the one message `/usage`, which calls no model. For each it prints the frames, whether the process ended by itself, when, and with which exit code, and the first lines of standard error. A listed name for Jetski is given as the second argument when `gemini-3.5-flash-lite` is not one.

**Already run on the test VM; nothing owed:** `python3 src/captures/t08_refused_launch_probe.py agy` (AGY 1.5.20, `out/t08-refused-launch-agy-lupin-host-test-20261129.txt`): an unlisted model writes no opening frame, one `result` frame with `status: ERROR`, and ends at 0.85 to 0.95 s with exit code 1, four launches of four. The same output holds two things for rows 165 and 166: every launch warns that `--mode auto` is not available for this account, and the engine ended with exit code 2 after one error result.

## Row 158: Claude Code's opening frame before any input, zero tokens (ruled 2026-11-29). Nothing owed

**Already run on the test VM (Claude Code 2.1.332); on any other host where Claude Code is signed in, if wanted:**
```bash
cd <this checkout> && git pull --rebase
python3 src/captures/t23_opening_frame_before_input_claude.py
```
It launches Claude Code six times with nothing written to its input (no model is called) and prints every frame of the first eight seconds. On the test VM, 2026-11-29: 0 of 6 launches wrote an `init` frame, and none named a model. What the `init` frame holds once a turn begins costs a model call and is left to the Claude adapter (context exhaustion spec, the amendment of 2026-11-29 for row 158).

## Row 155: the opening frame's model name, zero tokens (ruled 2026-11-29). Owed: the Jetski host's run (row 152, widened)

**On a host where Jetski is installed (the cloud workstation or the work laptop), as the account the engines run under**, with the row 149 block's run below (row 152):
```bash
cd <this checkout> && git pull --rebase
python3 src/captures/t23_opening_frame_model_name.py jetski
git add src/captures/out/t23-opening-frame-model-name-*.txt && git commit -m "Row 152: the opening frame's model name on the Jetski host" && git push
```
It launches the engine four times with nothing written to its input (no model is called) and prints, for each spelling of one model, the name the opening frame gives. On AGY 1.5.20 (test VM, 2026-11-29, `out/t23-opening-frame-model-name-agy-lupin-host-test-20261129.txt`) the frame echoes the launch's spelling both times, so it is never read as the engine's name (row 155, ruling 7). A verdict on Jetski that reads "gave the listed name in 2" changes nothing in the kernel and is noted in the context exhaustion spec's results.

**Already run on the test VM; nothing owed:** `python3 src/captures/t23_opening_frame_model_name.py agy`, and two one-tool-call turns on Gemini 3.5 Flash Lite showing the hook payload gives the listed name however the launch spelled it (`out/t23-hook-payload-model-name-under-other-spellings-lupin-host-test-20261129.txt`).

## Row 150: lupin's settings reader repaired, lupin's root withdrawn as a setting, zero tokens (ruled 2026-11-29). Owed: lupin's change and a deploy (row 151, widened)

This block replaces the development server's part of the block below (row 149): one pass, one lupin commit, one deploy.

**On the development server, by lupin's implementer** (row 151):
```bash
cd /mnt/DATA01/include/www.deepily.ai/projects/unified-headless-wrapper && git pull --rebase
python3 src/captures/t15_kernel_settings_for_lupin_files.py --lupin <the lupin checkout> --emit /tmp/kernel-settings
# 1. src/cosa/config/configuration_manager.py, in _load_splainer_definitions: read self.splainer_path, without du.get_project_root() in front of it
# 2. src/conf/lupin-app.ini, [Lupin: Testing]: remove the line `kernel lupin root`
# 3. src/conf/lupin-app.ini, [Lupin: Baseline]: remove the two `kernel context windows agy gemini-3.8-flash-high …` lines; add the four `… fable-5.2-high …` lines from the fragment
# 4. src/conf/lupin-app-splainer.ini, [default]: remove `kernel lupin root` and the same two; add the same four; replace the line of `kernel voice out documents` with the fragment's
python3 src/captures/t15_kernel_settings_for_lupin_files.py --lupin <the lupin checkout> --check
```
`--check` must print `0 faults` before lupin is committed. Then one lupin commit, and a deploy to the test VM.

**On the test VM, after the deploy:**
```bash
cd /mnt/lupin-data/unified-headless-wrapper && git pull --rebase
python3 src/captures/t15_kernel_settings_for_lupin_files.py --check
python3 src/captures/t23_context_window_model_names.py --check
```
`0 faults` from both closes row 151. **Before the deploy, 2026-11-29 (lupin at `07a75d4ac7`): the first prints 16 faults** (row 149's twelve; `kernel lupin root` in each file; the reworded line; lupin's reader), and its note says no bound was looked at because a required setting is missing.

**The message for the persona on the development server that owns lupin's settings** (for Rick to paste):

> Two rulings of 2026-11-29 change lupin (UHW rows 149 and 150); please make them in one commit. In the unified-headless-wrapper checkout, after a pull, run `python3 src/captures/t15_kernel_settings_for_lupin_files.py --lupin <your lupin checkout> --emit /tmp/kernel-settings`. It writes two fragments and does not touch lupin. (1) A defect in `src/cosa/config/configuration_manager.py`: `_load_splainer_definitions` reads `du.get_project_root() + self.splainer_path`, but `self.splainer_path` already holds the whole path (the root is put in front of it in `__init__` when the launch variable is used, and it is given whole otherwise), so the read names a file that does not exist, `ConfigParser.read` skips it in silence, and the reader holds no splainer line at all, on every host. Please make it read `self.splainer_path`. The kernel will carry a verbatim copy of this file and quotes splainer lines from it. (2) In `src/conf/lupin-app.ini`: remove `kernel lupin root` from `[Lupin: Testing]` (the kernel takes lupin's root from `LUPIN_ROOT`, as lupin does); in `[Lupin: Baseline]` remove the two `kernel context windows agy gemini-3.8-flash-high …` lines and add the four `kernel context windows … fable-5.2-high …` lines from the fragment. (3) In `src/conf/lupin-app-splainer.ini`, under `[default]`: remove `kernel lupin root` and the same two lines, add the same four, and replace the line of `kernel voice out documents` with the fragment's. Then `python3 src/captures/t15_kernel_settings_for_lupin_files.py --lupin <your lupin checkout> --check` must print `0 faults`. If any test of lupin's depends on the splainer being empty, or already reads a splainer line through the reader, please say so in your reply.

**The probe behind the rulings** (already run; nothing owed): `/mnt/lupin-data/lupin/.venv/bin/python .scratch/row150/probe.py` on the test VM. It builds lupin's reader both ways and reports how many splainer lines it holds.

## Row 149: the context windows table's model names, zero tokens (ruled 2026-11-29). Owed: lupin's six lines (row 151), and the Jetski host's run (row 152)

**On a host where Jetski is installed (the cloud workstation or the work laptop), as the account the engines run under** (row 152):
```bash
cd <this checkout> && git pull --rebase
python3 src/captures/t23_context_window_model_names.py
git add src/captures/out/t23-context-window-model-names-*.txt && git commit -m "Row 152: the context windows table's names on the Jetski host" && git push
```
It asks `jetski models` and `agy models`, reads the names both engines wrote into their own transcripts, and makes no model call. What is wanted: the three Jetski rows (`fable-5.1-high`, `fable-5.2-high`, `opus-5.5-high`) each reading `listed`. A row reading `NOT LISTED` is a ruling for a session. On a host with no lupin checkout it says so and goes on.

**On the development server, by lupin's implementer** (row 151; the same pass as row 146, six lines in each file):
```bash
cd /mnt/DATA01/include/www.deepily.ai/projects/unified-headless-wrapper && git pull --rebase
python3 src/captures/t15_kernel_settings_for_lupin_files.py --lupin <the lupin checkout> --emit /tmp/kernel-settings
# in src/conf/lupin-app.ini, [Lupin: Baseline]: remove the two `kernel context windows agy gemini-3.8-flash-high …` lines; add the four `… fable-5.2-high …` lines from the fragment
# in src/conf/lupin-app-splainer.ini, [default]: the same two removed, the same four added
python3 src/captures/t15_kernel_settings_for_lupin_files.py --lupin <the lupin checkout> --check
```
`--check` must print `0 faults` before lupin is committed. Then one lupin commit, and a deploy to the test VM.

**On the test VM, after the deploy:**
```bash
cd /mnt/lupin-data/unified-headless-wrapper && git pull --rebase
python3 src/captures/t15_kernel_settings_for_lupin_files.py --check
python3 src/captures/t23_context_window_model_names.py --check
```
`0 faults` from both closes row 151. **Before the deploy, 2026-11-29 (lupin at `07a75d4ac7`): the first prints 12 faults (four settings missing, four lines missing, and two settings and two lines the record no longer names); the second prints 0 faults and says lupin's table differs from the spec's.**

**The message for the persona on the development server that owns lupin's settings** (for Rick to paste):

> Two of the Lupin kernel's settings are withdrawn and four are added, by Rick's ruling of 2026-11-29 (UHW row 149). Antigravity no longer offers the model `gemini-3.8-flash-high`, and Fable 5.2 (High) gains rows on agy and jetski. In the unified-headless-wrapper checkout, after a pull, run `python3 src/captures/t15_kernel_settings_for_lupin_files.py --lupin <your lupin checkout> --emit /tmp/kernel-settings`. In `src/conf/lupin-app.ini`, block `[Lupin: Baseline]`, and in `src/conf/lupin-app-splainer.ini`, block `[default]`: remove the two lines whose names begin `kernel context windows agy gemini-3.8-flash-high`, and add the four lines whose names begin `kernel context windows agy fable-5.2-high` and `kernel context windows jetski fable-5.2-high`, copied from the two fragments. Then run the same script with `--check` in place of `--emit`; it must print `0 faults` before you commit. One commit; Rick deploys to the test VM.

## Row 146: the kernel's settings into lupin's two files, zero tokens (ruled, written, deployed and checked 2026-11-28; nothing owed)

**On the development server, by lupin's implementer** (it writes two fragments into a scratch folder and never writes lupin itself):
```bash
cd /mnt/DATA01/include/www.deepily.ai/projects/unified-headless-wrapper && git pull --rebase
python3 src/captures/t15_kernel_settings_for_lupin_files.py --lupin <the lupin checkout> --emit /tmp/kernel-settings
# merge /tmp/kernel-settings/lupin-app.kernel-fragment.ini into src/conf/lupin-app.ini, block by block (five blocks)
# append /tmp/kernel-settings/lupin-app-splainer.kernel-fragment.ini's 104 lines under [default] of src/conf/lupin-app-splainer.ini
python3 src/captures/t15_kernel_settings_for_lupin_files.py --lupin <the lupin checkout> --check
```
`--check` must print `0 faults` before lupin is committed. Then one lupin commit, and a deploy to the test VM.

**On the test VM, after the deploy:**
```bash
cd /mnt/lupin-data/unified-headless-wrapper && git pull --rebase
python3 src/captures/t15_kernel_settings_for_lupin_files.py --check
```
`0 faults in /mnt/lupin-data/lupin under [Lupin: Testing]` closes row 146. **Result, 2026-11-28, 22:57 US Eastern (lupin at `07a75d4ac7`): 0 faults.** Before the writing it prints 209 faults (97 settings missing, 104 lines missing, 8 lines the host blocks do not state).

**The message for the persona on the development server that owns lupin's settings** (for Rick to paste):

> The Lupin kernel's settings are ready to be written into lupin, by Rick's ruling of 2026-11-28 (UHW row 146). In the unified-headless-wrapper checkout, after a pull, run `python3 src/captures/t15_kernel_settings_for_lupin_files.py --lupin <your lupin checkout> --emit /tmp/kernel-settings`. It writes two fragments and does not touch lupin. Merge `lupin-app.kernel-fragment.ini` into `src/conf/lupin-app.ini` block by block: 95 lines into `[Lupin: Baseline]`, `kernel host class` into each of `[Lupin: Production]`, `[Lupin: Development]`, `[Lupin: Testing]` and `[Lupin: Testing-GCS]`, and three more lines (`kernel lupin url`, `kernel lupin key file`, `kernel lupin root`) into `[Lupin: Testing]`. Append the 104 lines of `lupin-app-splainer.kernel-fragment.ini` under `[default]` of `src/conf/lupin-app-splainer.ini`. Change no wording and no name. Then run the same script with `--check` in place of `--emit`: it must print `0 faults`. Commit lupin once and tell Rick it is ready to deploy to the test VM. If a lupin test or hook refuses the change (a new block-agreement rule, a key the splainer check does not know), report what it said and do not work around it. Nothing in lupin reads these settings yet.

## Rows 129, 9 and 16: the kernel's account on port 8000 and the two inventories, zero tokens (done on the test VM 2026-11-23). Owed: row 134, on the other hosts

**Owed, on the development server (all three) and on the cloud workstation (the last two), as the account the engines run under** (row 134; gated on the Move clock, not on Kernel-2):
```bash
cd <this checkout> && git pull --rebase
src/captures/t22_engine_account_inventory.sh | tee src/captures/out/t22-account-$( hostname )-$( date +%Y%m%d ).txt
src/captures/t22_meter_shape.sh
src/captures/t22_settings_family.sh
```
Commit the three `src/captures/out/*.txt` files. What each prints is in its own block below.

**To read the test VM again** (it sends the host's key once to each port, on a read; Lupin stamps the key's `last_used_at`; nothing else is written):
```bash
cd /mnt/lupin-data/unified-headless-wrapper && git pull --rebase
src/captures/t19_kernel_account_on_test_server.sh
( cd /mnt/lupin-data/lupin/src && PYTHONDONTWRITEBYTECODE=1 LUPIN_ROOT=/mnt/lupin-data/lupin /mnt/lupin-data/lupin/.venv/bin/python /mnt/lupin-data/unified-headless-wrapper/src/captures/t32_credential_inventory.py )
```
The first prints the users and keys of `lupin_db_test` (a human login masked; never a key or a hash), which of this host's service logins are user rows there, and what each port answers to the host's key on `GET /api/tasks/approval-settings`; it writes `src/captures/out/t19-kernel-account-on-test-server-<host>-<date>.txt`. The second is the credential inventory; run it with byte-code writing off, as written, so that nothing is left in the deployed tree.

**Result on the test VM** (2026-11-23, 22:18 to 22:20 US Eastern; lupin at `89d6a56115`): the host's key file is admitted on port 8000 (and on port 7999) as `claude.code@lupin.deepily.ai`, a `service_account` among the six user rows; the engine-account inventory ran clean, a systemd user unit with no terminal reading the meter in 0.9 seconds; the credential inventory's verdict is `both expectations hold`, confirmed on the servers' own route because the script itself fell back to lupin's file defaults (its repair is row 135). Ruled the same evening: the kernel is that account on port 8000; `kernel lupin url` and `kernel lupin key file` are required, with no defaults; row 9 is split.

## Rows 124 and 125: what each host holds behind the sign-in and quota settings, zero tokens (done on the test VM 2026-11-23; owed on the development server and the cloud workstation, with row 9)

**On the development server and on the cloud workstation, as the account the engines run under:**
```bash
cd <this checkout> && git pull --rebase
src/captures/t22_settings_family.sh
```
It starts no engine turn. For `agy`, `jetski` and `claude` it counts marker strings in the binary (`GEMINI_FORCE_FILE_STORAGE`, the two overage fields, `keyring`); it prints the mode and age of the sign-in file and its directory (never the file's contents), whether the two overage fields are in the engine's settings files, and how many kernel keys lupin's settings file holds; it writes `src/captures/out/t22-settings-family-<host>-<date>.txt`. Commit that file. On the development server pass the lupin checkout's path as the one argument. It prints no secret, token or email address.

**Result on the test VM** (2026-11-23, 20:18 US Eastern; `src/captures/out/t22-settings-family-lupin-host-test-20261123.txt`): the variable's name is absent from `agy` 1.5.15; the sign-in is in a file, mode 600, with the variable unset; its directory is 755; the overage fields are known to the binary and absent from the settings file. Ruled the same day (the sign-in and quota spec's amendment, rows 124 and 125): the variable is always sent and has no settings key; five keys of the family are required and four are withdrawn.

## Rows 86, 100 and 17: lupin's trees, GitHub and the server on port 8000, zero tokens (done on the test VM 2026-11-23). Owed: rows 126 to 130

**To read the host again** (read-only; it pushes nothing, not even as a dry run):
```bash
cd /mnt/lupin-data/unified-headless-wrapper && git pull --rebase
src/captures/t19_lupin_branch_and_test_server.sh
```
It prints the deployed tree's branch and deploy stamp, what lupin's deploy script does to hand edits, whether the stored credential reads lupin on GitHub and how far GitHub is behind, the hooks and their interpreter, the container on port 8000 with its database, and how the overlay names its paths; it writes `src/captures/out/t19-lupin-branch-and-test-server-<host>-<date>.txt`. Commit that file.

**Result on the test VM** (2026-11-23, 19:38 US Eastern; lupin at `89d6a56115`): the deployed tree is on a `promote/…` branch that every deploy replaces; GitHub is 58 commits behind it; lupin's push gate cannot pass under this host's Python 3.10.12; port 8000 is healthy with its own database (31 tables, 6 users). Ruled the same day (the exit-criteria and switch-over spec's amendment): the kernel's branch is `wip-kernel-<YYYY.MM.DD>-single-persona-kernel`, in the clone `/mnt/lupin-data/lupin-kernel`, pushed to GitHub; port 8000 is re-pointed by `LUPIN_TEST_TREE`; row 17 is done.

**Owed before the relocation, none of it runnable today:** an interpreter of Python 3.12 or newer for lupin's hooks on the test VM (row 127); the overlay change, deployed (row 128); the clone's setup script (row 130). **At the relocation,** once those exist: the setup script makes the clone and cuts the branch; the first push proves write access (row 126); then, in the test VM's environment file, `LUPIN_TEST_TREE=/mnt/lupin-data/lupin-kernel` and, from the development server, `src/scripts/lupin-vm.sh test-server recreate` (row 128).

**Never run `git push`, with or without `--dry-run`, from `/mnt/lupin-data/lupin`:** the push hook writes inside that tree.

## Row 123: what runtime each engine is, zero tokens (done on the test VM 2026-11-23; owed on the cloud workstation and the development server)

**On the cloud workstation (Jetski) and on the development server, as the account the engines run under:**
```bash
cd <this checkout> && git pull --rebase
src/captures/t25_engine_runtime.sh
```
It starts no engine turn. For `agy`, `jetski` and `claude` it prints the binary's type and counts of marker strings (a Go runtime, a V8 heap, `max-old-space-size`, `GEMINI_CLI_NO_RELAUNCH`), and the process tree of each session already running; it writes `src/captures/out/t25-engine-runtime-<host>-<date>.txt`. Commit that file. On the development server pass the lupin checkout's path as the one argument. It prints no secret, token or email address.

**Result on the test VM** (2026-11-23, 15:06 US Eastern; `src/captures/out/t25-engine-runtime-lupin-host-test-20261123.txt`): `agy` 1.5.15 is a Go program; its binary holds neither the heap flag's name nor the relaunch variable's; its one running session is one process. Ruled the same day (the host-capacity spec's amendment, row 61): both settings are withdrawn for `agy` and kept for Jetski until this script has read it. **C20 is no longer owed on the test VM** (row 10, struck); the blocks below that still list it are history.

## Row 21: the usage meter's shape, zero tokens (done on the test VM 2026-11-23; owed on the other hosts, with row 9)

**On the development server and on the work laptop, as the account the engines run under:**
```bash
cd <this checkout> && git pull --rebase
src/captures/t22_meter_shape.sh
```
It reads `agy -p "/usage"` twice and `agy models` once, prints the groups, their models and their clocks, runs the reader of 2026-11-11 on the reply to show what it misses, and writes `src/captures/out/t22-meter-shape-<host>-<date>.txt`. Commit that file. It prints no secret, token or email address.

**Result on the test VM** (2026-11-23, 13:13 US Eastern, AGY 1.5.15; `src/captures/out/t22-meter-shape-lupin-host-test-20261123.txt`): six groups, one `20h` clock each; the older reader returns 0 of 6. Ruled the same day (the sign-in and quota spec's amendment, row 21): every group is a pool and every clock is checked, so another shape on another host changes no code.

**To ping Rick from an Antigravity session** (ruling protocol, Section 12; zero tokens): `src/captures/operator_ping.py "<one or two sentences>"`.

## Launch the builder (row 95; proved by row 92 on 2026-11-22). Owed: row 117, the cascaded review

**On the test VM, in an interactive shell** (the first line must print a path; if it prints nothing, open a new login shell: the hooks' interpreter reaches the session only through the shell that starts tmux, row 119):
```bash
echo "$LUPIN_CC_VENV"
cd /mnt/lupin-data/unified-headless-wrapper-builder
git pull --rebase --autostash
cctmx
```
The pull comes before the launch because Claude Code reads the loader at launch, before the loader's own first step pulls (Rick, 2026-11-22, row 92: the clone was 12 commits behind). The trust question for the folder was accepted on 2026-11-22 and is not asked again. Every launch is a new conversation; a session whose tmux is still alive is rejoined with `tmux attach`. Do not rehearse with the launcher's `--dry-run`: it starts a tmux session of its own.

**The proving turn (row 92), done 2026-11-22:** the builder named `~/.claude/CLAUDE.md`, `CLAUDE.local.md` and `03-builder-loader.md` "as of row 95", and not the ruling protocol; its persona is María; its session's record on the host names the builder's clone, Maria as manager, and an account found. Not asked again unless the loader's mechanism changes. Two things were found: the listener's summaries fall back to a five-word prefix (row 120), and the session records had moved to `~/.claude/lupin-sessions`, which the script below now reads. As it was put: ask the builder which instruction files it was given (the answer names `03-builder-loader.md` and not the ruling protocol), which persona it has (Maria), and which project its session carries (`unified-headless-wrapper-builder`). An urgent "no credentials for project" notice, or a persona other than Maria, is reported to planning.

**To read the host again** (zero tokens, read-only; it does not run the launcher):
```bash
cd /mnt/lupin-data/unified-headless-wrapper && git pull --rebase
src/captures/t19_builder_launch_facts.sh
```

**Result** (the row 95 session, 2026-11-22; `src/captures/out/t19-builder-launch-facts-lupin-host-test-20261122.txt`, the run of 21:07 US Eastern): the account's section and the roster's key for the builder's project are present; one tool server carries the voice and the 13 task-store tools to port 7999; Claude Code 2.1.330 has never been started in the builder's clone; no tmux server was running. Read in the T19 spec's amendment of 2026-11-22 (row 95).

## Done 2026-11-22: the plan of the Single persona kernel MVP (Phase 1) checked, zero tokens (row 116). Owed: row 117, the cascaded review

**Result** (the row 116 sessions, 2026-11-22; `src/captures/out/t19-plan-stub-manifest-facts-lupin-host-test-20261122.txt`, 12:45 US Eastern, and `src/captures/out/t19-mvp-phase-modules-check-lupin-host-test-20261122.txt`, 18:45): the Phase 1 spec, retitled and amended, carries nine phase headings; each of the 24 modules the MVP needs stands under exactly one. Read in the T19 spec's amendment of 2026-11-22 (row 116).

**On any host with this checkout, after any change to the spec's layout or to its phase headings** (each exits 1 with a line saying why):
```bash
cd /mnt/lupin-data/unified-headless-wrapper && git pull --rebase
src/captures/t19_mvp_phase_modules_check.py --check
src/captures/t19_mvp_phase_modules_check.py --self-test
```

**On the test VM, before the import of row 117**, to read the task store and the importer's limits again (read-only; it needs planning-is-prompting (PiP) at `/mnt/lupin-data/planning-is-prompting` and the store on port 7999):
```bash
src/captures/t19_plan_stub_manifest_facts.sh
```

**Row 117, Rick's:** the plan file handed to PiP's cascaded review (`workflow/plan-review-cascaded.md`) is `src/rnd/v0.0.1/specs/2026.10.24-phase1-kernel-and-jetski-family-adapter-spec.md`; its input, the eight recommendations not ruled, is in `src/rnd/v0.0.1/narratives/2026.11.22-row116-phase1-plan-stub-manifest.md`. The review's handoff writes the manifest; the lines for `validate` and `import --write` are written into this block once the manifest's path and the importing actor are known.

## Done 2026-11-21: the test VM's global mandates compared with the kit's copy, zero tokens (row 93). Nothing here is owed

**Result** (the row 93 session, 2026-11-21 15:40 US Eastern; `src/captures/out/t19-global-mandates-comparison-lupin-host-test-20261121.txt`): the host's `~/.claude/CLAUDE.md` is 53,141 bytes of 2026-07-24, the kit's `global/CLAUDE.md` 45,664 bytes of 2026-11-15; 9 shared sections identical, 14 changed; the kit's sync, run dry, refuses all 37 drifted paragraphs. Ruled 2026-11-22: the July copy stands for the Phase 1 build. Read in the T19 spec's amendment of 2026-11-22.

**On the test VM, at any later time**, to see whether the two copies still differ (read-only; it writes neither copy):
```bash
cd /mnt/lupin-data/unified-headless-wrapper && git pull --rebase
src/captures/t19_global_mandates_comparison.sh
```

## Done 2026-11-18: which lupin tree serves which port on the test VM, and the two standing checks of row 96, zero tokens. Nothing here is owed

**Result** (the row 96 session, 2026-11-18 13:28 US Eastern; `src/captures/out/t19-lupin-trees-lupin-host-test-20261118.txt`): ports 7999 and 8000 are two containers of one image with one code mount, `/mnt/lupin-data/lupin/src`; that tree's only remote is a bundle file; 60 GB free. Read in the T19 spec's amendment of 2026-11-18.

**On the test VM, at any later time** (read-only: `docker ps`, `docker inspect`, `git -C`, `df`, `du`, `grep`; it prints no environment value):
```bash
cd /mnt/lupin-data/unified-headless-wrapper && git pull --rebase
src/captures/t19_lupin_trees_test_vm.sh
```

**The two checks, on any host with this checkout** (each exits 1 with a line saying why):
```bash
src/captures/t19_move_reading_sweep.py --check       # every lower-case "the move" has a reading; run at every recording
src/captures/t15_kernel_settings_without_splainer_line.py --check   # every kernel setting the record names has a splainer line; run at every recording (row 138)
src/rnd/v0.0.1/charts/check_phase_chart.py           # the phase chart is drawn from the record as it stands; run at every close
src/rnd/v0.0.1/charts/check_phase_chart.py --self-test
```

When the chart's check fails: edit `src/rnd/v0.0.1/charts/build_phase_chart.py`, then from `src/rnd/v0.0.1/charts/` run `python3 build_phase_chart.py build-phases-and-drivers.html build-phases-and-drivers.svg`, and set `SOURCES_DIGEST` in the generator to what `check_phase_chart.py --digest` prints.

## Done 2026-11-17: the Phase 1 builder's clone made on the test VM, zero tokens (rows 87 and 91). Nothing here is owed; the `--check` line below is for any later time

**Result** (the row 87 session, 2026-11-17 22:45 US Eastern): the clone is at `/mnt/lupin-data/unified-headless-wrapper-builder`, at `d9a81f9`, fourteen checks `ok`.

**As it was run on the test VM**, from planning's checkout (on another host, the same three lines):
```bash
cd /mnt/lupin-data/unified-headless-wrapper && git pull --rebase && chmod +x src/captures/*.sh
src/captures/t19_builder_clone_setup.sh --self-test
src/captures/t19_builder_clone_setup.sh /mnt/lupin-data/unified-headless-wrapper-builder
```

The last line clones the branch from GitHub, leaves the root `CLAUDE.md` and `AGENTS.md` out of the new tree by sparse checkout, writes the one-line `CLAUDE.local.md` that imports `src/rnd/v0.0.1/03-builder-loader.md`, and prints fourteen checks, each `ok`. It refuses a path that exists and deletes nothing. It must run after the push, because the loader's text reaches the clone from the remote.

**At any later time**, to see that the clone has not drifted (exit 1 and a `FAILS` line if it has):
```bash
/mnt/lupin-data/unified-headless-wrapper/src/captures/t19_builder_clone_setup.sh --check /mnt/lupin-data/unified-headless-wrapper-builder
```

**Done 2026-11-17, nothing owed:** `src/captures/t19_builder_clone_check.sh` (the host's facts and the three mechanisms tried in a temporary folder; `src/captures/out/t19-builder-clone-check-lupin-host-test-20261117.txt`; read in the row 87 narrative).

## Done 2026-11-17: what the surviving files take from the Python files deleted outside the hooks tree, zero tokens (row 76). Nothing here is owed

**Result** (a UHW session on the test VM, lupin at `27e646d0ed`; `src/captures/out/t19-outside-import-symbols-lupin-host-test-20261117.txt` before the rows, `…-after-rows.txt` after; `t19-hook-import-survivors-lupin-host-test-20261117-after-row76.txt`; `t19-inventory-lupin-host-test-20261117-after-row76.txt`; read in the row 76 narrative and the T19 spec's amendment of 2026-11-17, row 76): before the rows, 15 unmapped surviving files held 35 imports of 12 deleted files. After them the inventory has 193 rows, none unknown; the check exits 1, with 34 surviving files importing a deleted tree module and 16 importing 17 of the 63 Python files the list deletes or renames outside the tree. It stays 1 until lupin changes (rows 75 and 80 of "Outstanding actions").

**On any host with a lupin checkout** (optional on the development server; it is the same branch):
```bash
git pull --rebase && chmod +x src/captures/*.sh
src/captures/t19_outside_import_symbols.sh --self-test && src/captures/t19_hook_import_survivors.sh --self-test
src/captures/t19_outside_import_symbols.sh ../lupin | tee src/captures/out/t19-outside-import-symbols-$( hostname )-$( TZ=America/New_York date +%Y%m%d ).txt
src/captures/t19_hook_import_survivors.sh ../lupin --check | tee src/captures/out/t19-hook-import-survivors-$( hostname )-$( TZ=America/New_York date +%Y%m%d ).txt
```

The first script lists, for each deleted or renamed file, every import of it by a surviving file with the names taken and the size of each. The second is the Delete clock's condition; a Python file with a Rename row now counts as removed at its old path.

## Done 2026-11-17: what the surviving files take from the hooks tree, and the widened Delete check, zero tokens (row 66). Nothing here is owed

**Result** (a UHW session on the test VM, lupin at `27e646d0ed`; `src/captures/out/t19-survivor-import-symbols-lupin-host-test-20261117.txt` before the rows, `…-after-rows.txt` after; `t19-hook-import-survivors-lupin-host-test-20261117-after-row66.txt`; `t19-inventory-lupin-host-test-20261117.txt`; read in the row 66 narrative and the T19 spec's amendment of 2026-11-17): before the rows, 44 surviving files and 2 kept tree modules imported 14 deleted modules in 70 statements. After them the inventory has 184 rows, none unknown; the check exits 1, with 34 surviving files importing a deleted tree module and 18 importing a Python file deleted outside the tree. It stays at 1 until lupin changes.

**On any host with a lupin checkout** (optional on the development server; it is the same branch):
```bash
git pull --rebase && chmod +x src/captures/*.sh
src/captures/t19_survivor_import_symbols.sh --self-test && src/captures/t19_hook_import_survivors.sh --self-test
src/captures/t19_survivor_import_symbols.sh ../lupin | tee src/captures/out/t19-survivor-import-symbols-$( hostname )-$( TZ=America/New_York date +%Y%m%d ).txt
src/captures/t19_hook_import_survivors.sh ../lupin --check | tee src/captures/out/t19-hook-import-survivors-$( hostname )-$( TZ=America/New_York date +%Y%m%d ).txt
```

Read-only. The first prints, per deleted module, each import statement of a surviving file (class, line, top of file or inside a function, guarded or not, the names taken and how often each is read), then the Python files deleted outside the tree that a survivor imports. The second is the Delete clock's condition, now also reading the kept tree modules and those outside files.

## Done 2026-11-16: what a re-read of the settings file costs, zero tokens (row 60). Nothing here is owed

**Result** (a UHW session on the test VM, lupin at `27e646d0ed`; `src/captures/out/t15-configuration-reread-lupin-host-test-20261116.txt`; read in the row 60 narrative, "Where the record stands"): `lupin-app.ini` is 2,750 lines, six blocks, 967 distinct keys, 51 of them defined in more than one block, no `kernel …` key yet; one `stat` 0.003 ms, one whole ConfigurationManager build 17.5 ms, 22.6 ms with the key dictionary; `init()` refreshes in place with no flag, drops launch overrides unless they are passed again, and prints 26 lines unless silenced.

**On any host with a lupin checkout and its `.venv`** (optional on the development server; only the timings would differ):
```bash
git pull --rebase && chmod +x src/captures/*.sh
src/captures/t15_configuration_reread.sh ../lupin | tee src/captures/out/t15-configuration-reread-$( hostname )-$( TZ=America/New_York date +%Y%m%d ).txt
```

Read-only on the checkout; the manager's behavior is probed on a fixture in a temporary folder. A second argument names the block (default `Lupin: Development`).

## Done 2026-11-16: the files that survive the Delete and import what it removes, zero tokens (row 28). Nothing here is owed

**Result** (a UHW session on the test VM, lupin at `27e646d0ed`; `src/captures/out/t19-hook-import-survivors-lupin-host-test-20261116.txt`, and `…-after-rows.txt` once the list had its new rows): 60 files outside `src/lupin_cli/claude_code` import it; the list deletes 14; 44 of the 46 survivors import a module the Delete removes. Read in `src/rnd/v0.0.1/narratives/2026.11.16-row28-switch-over-list-two-rows.md`.

**On any host with a lupin checkout** (optional on the development server; it is the same branch):
```bash
git pull --rebase && chmod +x src/captures/*.sh
src/captures/t19_hook_import_survivors.sh --self-test
src/captures/t19_hook_import_survivors.sh ../lupin | tee src/captures/out/t19-hook-import-survivors-$( hostname )-$( TZ=America/New_York date +%Y%m%d ).txt
```

**At the Delete clock** (exits non-zero while a Delete row is present, a Keep row is gone, or a surviving file imports a deleted module): `src/captures/t19_switch_over_inventory.sh ../lupin --clock delete`. The survivors' condition alone: `src/captures/t19_hook_import_survivors.sh ../lupin --check`.

## Done 2026-11-16: the T16 account reach on the development server, zero tokens (row 39). Nothing here is owed

**Result** (Rick, commit `d541d8b`; `src/captures/out/t16-account-reach-dual-rtx-4090s-20261116.txt`; read in the row 39 narrative, "What the host check found"): `rruiz` is user 1001 and owns the checkouts and the containers' writable mounts; its home holds Google, GitHub, SSH, registry and engine sign-ins; the development container mounts the Google sign-in folder read-only and the test container does not; no LXD socket exists; a libvirt socket does, not writable by `rruiz`; the projects folder is mode 744 and `~/.lupin` 775.

The narrative for the unprivileged account (`src/rnd/v0.0.1/narratives/2026.11.16-row39-unprivileged-account.md`) rests on four facts about the development server that were read from a compose file on the test VM, or inferred, and not from the host: the numeric identifier of `rruiz`; which kinds of credential sit in its home; what the running containers mount from that home and which user they run as; whether the LXD socket is live. This script reads them. It makes no model call, writes nothing, and prints paths, names, modes and counts, never a file's content.

**On the development server, as `rruiz`:**
```bash
git pull --rebase && chmod +x src/captures/*.sh
src/captures/t16_account_reach.sh ../lupin | tee src/captures/out/t16-account-reach-$( hostname )-$( TZ=America/New_York date +%Y%m%d ).txt
```

Run from this repository's root; `../lupin` is the lupin checkout beside it (give its path if it is elsewhere). A few seconds.

**What to paste back (or commit and push):** the whole output. The lines that decide things: under (a), `uid_gid`, the login accounts and the group members; under (b), which credential paths are present; under (c), which sockets read `writable=yes`; under (d), each container's `user | privileged` line and its `from this home or a socket` lines; under (e), `lupin_checkout_owner` and the user units.

**Read the output with these limits in mind:** (b) checks a fixed list of twenty paths, so a credential kept elsewhere is not seen; (d) lists running containers only; the script was run once on the test VM as a shakedown (`src/captures/out/t16-account-reach-lupin-host-test-20261116.txt`) and has not run on the development server.

---

## Done 2026-11-16: the T16 account inventory on the development server, zero tokens (row 20). Nothing here is owed; a rerun with the repaired script is optional

**Result** (Rick, commit `40b2916`; `src/captures/out/t16-account-inventory-dual-rtx-4090s-20261116.txt`; read in the T16 spec's last amendment): the fleet runs as `rruiz`, in `docker` and `lxd`, with no passwordless `sudo` but for one named program; 703 direct `docker` calls and about 233 script runs driving Docker on the host in 30 days, `sudo` unused; thirteen repositories, none group-shared, none needing a mode repair. The script was repaired afterwards (remote shells marked, worktree copies merged, a misread redirection); the block below is as it was run.

D59 (the fleet) part 9 puts the kernel and the engines under a dedicated account with no `sudo` and no `docker` membership on a production host, at the switch-over. This inventory sizes that account's two known costs before any detail is ruled: the repositories that must become group-writable, and the short `sudoers` list for the scripts that drive Docker. It reads the account's groups and `sudo` rules, the last 30 days of the old harness's hook logs and of the Claude transcripts under `~/.claude/projects`, and the owner and mode of every `.git` the fleet works in. It writes nothing, makes no model call, and prints program names, subcommands, script paths and counts, never a command line. Run it **as the account the fleet runs under**. The test VM's run (a shakedown; no fleet runs there) took 15 seconds: `src/captures/out/t16-account-inventory-lupin-host-test-20261116.txt`.

**On the development server:**
```bash
git pull --rebase && chmod +x src/captures/*.sh src/captures/*.py
src/captures/t16_account_inventory.sh --self-test
src/captures/t16_account_inventory.sh ../lupin | tee src/captures/out/t16-account-inventory-$( hostname )-$( TZ=America/New_York date +%Y%m%d ).txt
```

Run from this repository's root; `../lupin` is the lupin checkout beside it (give its path if it is elsewhere). A second argument changes the window (`… ../lupin 60`); any further arguments name repositories to list that neither the records nor `lupin-app.ini` reach.

**What to paste back (or commit and push):** the whole output. The lines that decide things: under (a), `groups`, the `sudo` rules and `members_of_docker`; under (b), the two "called directly" lists, the two lists of scripts whose own text calls `sudo` or `docker`, and the table of lupin scripts with its two run counts (a script with runs is a candidate for the `sudoers` list; a script with none is not); under (c), each repository's `.git owner:group mode`, `core.sharedRepository` and its "not group-writable" count; then the `summary` block. If the hook-log section reads `ABSENT` or zero calls, say where the hook logs are on that host (`LUPIN_HOOK_LOG_DIR=<directory>` before the command reads them there).

**Read the output with these limits in mind:** a call hidden behind a variable or an alias is not seen; the lupin table lists shell scripts only, so a Python test driver that starts a container shows under "scripts run" but not in the table; the transcripts are every Claude session of that account, the operator's own included.

Still owed from the blocks below: the T38 naming inventory, the T36 identity inventory and the T35 persona-name inventory on the development server, the T22 engine-account inventory on both hosts, C20 and the T31 dry run on the test VM, the T19 inventory on both hosts.

---

## Done 2026-11-16 on both engines: `manage_task`'s argument names, one turn each (row 53, `Tools-6`). Nothing here is owed; the next owed block is the T38 inventory below

D74 (the engines' built-in tools) gives the gate a shape for `manage_task`, the background-task tool, with argument names that are provisional (`Action`, `TaskId`, `Input`): the names the tool is declared with, not names read from a hook. This run reads them from a hook. **It is not a zero-token capture:** one launch and one turn on the flash model per engine, in which the model backgrounds a command with `run_command`, then lists it, reads its status, sends it a line and kills it. C17's script was repaired the same day; `PARTS=C` runs this part alone. If the model skips a step, the verdict says `INCOMPLETE` and names the missing action, and the run is repeated.

**Result on AGY 1.5.9 (test VM, 2026-11-16, Rick, `src/captures/out/c17-agy-20261116T221136/`):** all four actions called in the one turn and seen by the hook; `Action`, `TaskId`, `Input` agree with the provisional constants; the task identifier is `<conversation identifier>/task-<n>`; nothing left running. In the T14 spec, Section 13.

**On the test VM (AGY), done; kept for a later engine version:**
```bash
cd /mnt/lupin-data/unified-headless-wrapper && git pull --rebase
PARTS=C MODEL=gemini-3.8-flash-high python3 src/captures/c17_internal_tools.py agy
```

**Result on Jetski 2026.11.16 (cloud workstation, 2026-11-16, Rick, `src/captures/out/c17-jetski-20261116T221903/`):** the same: all four actions, seen by the hook, the three names agree. The engine had updated itself from 2026.11.13 at the capture's version call. In the T14 spec, Section 13 and its amendment.

**On the cloud workstation (Jetski), done; kept for a later engine version:**
```bash
git pull --rebase
PARTS=C MODEL=gemini-flash-next python3 src/captures/c17_internal_tools.py jetski
```

**What to paste back (or commit and push):** `verdict.txt` and `results-manage-task.tsv` from the new `src/captures/out/c17-<engine>-<time>/` directory (both are tracked, with `facts.json`). The lines that decide things: the three `C. … provisional …` lines (`agrees`, `DIFFERS` or `not observed`), `C. all four actions seen`, and `C. calls the hook saw` (if `manage_task` is absent there but present in `C. calls the driver saw in the frames`, the hook does not see the tool, which is itself a finding for the gate). A `DIFFERS` line means the constants in `builtin_tools.py` (T14 spec, Section 10) are corrected by the next session.

**Optional, zero tokens, on the cloud workstation only** (its frames never left that host): the repaired verdict of the 11-16 Jetski run, recomputed from its recorded files without starting an engine.
```bash
python3 src/captures/c17_internal_tools.py jetski --replay src/captures/out/c17-jetski-20261116T193513
```
The AGY run's is in: `src/captures/out/c17-agy-20261116T192214/replay/verdict.txt` (two delivered, two aliases, one launch error, five not delivered; 27 launches printing one 60-name list), which is the count the T14 spec's Section 2 states.

**The whole capture again** (not owed; up to 33 short turns): omit `PARTS`. Part B now repeats a turn with the name alone when the launch beside `read_file` fails, which is the only way to see what `view_file` delivers.

## Then: the T38 naming inventory on the development server, zero tokens (2026-11-15)

D71 (engine-neutral naming) renames what says `cc` or `claude_code` where a persona is meant, family by family, and puts a ratchet on what is left. The test VM's reading is in (`src/captures/out/t38-naming-lupin-host-test-20261115.txt`, lupin `aabadd221`: 1,498 surviving occurrences in 184 code files, 636 more in files the switch-over list deletes, 87 configuration keys). The development server's checkout may be at a later commit and its `lupin-app.ini` is the production one, so its count is the one the ratchet's ceiling will be taken from at the Switch.

**On the development server:**
```bash
git pull --rebase && chmod +x src/captures/*.sh src/captures/*.py
src/captures/t38_naming_inventory.sh <path to the lupin checkout on the development server> | tee src/captures/out/t38-naming-$( hostname )-$( TZ=America/New_York date +%Y%m%d ).txt
```

**What to paste back (or commit and push):** the whole output. The lines that decide things: `lupin_head`, `configuration_file`, the `survivors` line, the count under `surface 1`, and the block `rename families`. Add `--names` for every distinct name. Later, in lupin, the ratchet is the same script with `--ceiling <occurrences>`, which exits 1 when the count has risen.

**Also on each host, no script:** `grep -nE '(^|_)CC_|CLAUDE_CODE' <the host's environment files and compose overrides>` and say whether anything appears that `src/conf/env-contract.tsv` does not list (T38 spec, Section 14).

Still owed from the blocks below: the T36 identity inventory and the T35 persona-name inventory on the development server, the T22 engine-account inventory on both hosts, C20 and the T31 dry run on the test VM, the T19 inventory on both hosts.

## Done 2026-11-16 on both engines (AGY on the test VM, Jetski on the cloud workstation): C17, the engines' internal tools; ruled as D74

**Result on AGY 1.5.9 (test VM, 2026-11-16, `src/captures/out/c17-agy-20261116T192214/`; about 2.5 minutes, `gemini-3.8-flash-high`):**
- **The verdict line overstates.** It reports ten names as existing because their launches were accepted. Read against the recorded frames, only two were called by name: `generate_image` (arguments `AspectRatio`, `ImageName`, `Prompt`; 76 seconds) and `search_web` (`query`).
- **Three old names resolve to current tools.** Allowed `write_to_file`, the model said no such tool exists and called `write_file`; allowed `replace_file_content`, it called `edit_file`; `tools: [view_file, read_file]` failed at launch with `tool name conflict: multiple tools resolved with name "read_file"`.
- **Five accepted names were not usable:** with `grep_search`, `find_by_name`, `list_dir`, `read_url_content` or `notebook_edit` allowed, the model said the tool was not available and that it had only `read_file` and `manage_task`.
- **`manage_task` was named by the model in every one of those replies** though no allow-list granted it.
- **Five names were refused at launch:** `code_search`, `view_code_item`, `view_file_outline`, `skill_search`, `browser_subagent`. Both controls behaved.
- **The `init` frame of every launch lists the same 60 tool names** whatever the allow-list (16 `browser_…` names and 44 others, among them `view_file`, `write_to_file`, `replace_file_content`, `grep_search`, `list_dir`, `call_mcp_tool`). What that list is has not been established.
- **Not established:** why an accepted name is unusable; whether the alias reading is right (it is inferred from three launches); anything about Jetski.

**Result on Jetski 2026.11.13 (cloud workstation, 2026-11-16, `src/captures/out/c17-jetski-20261116T193513/`, summary files only in the checkout; counted on the workstation by `src/captures/t14_internal_tools_inventory.sh jetski`, output `src/captures/out/t14-internal-tools-jetski-20261116.txt`):**
- Twelve names accepted, three refused (`view_code_item`, `view_file_outline`, `browser_subagent`); three called by name (`generate_image`, `search_web`, and `skill_search` with `query`, which AGY refuses).
- The same name conflict for `view_file` beside `read_file`; `write_to_file` and `replace_file_content` delivered `write_file` and `edit_file`.
- Six accepted names not delivered (AGY's five and `code_search`); `manage_task` named in all eight replies that listed the model's tools.
- The first frame lists 63 names in all 29 launches. Jetski's release notes say a retired tool's name stays "accepted as a no-op", which is the cause.
- The inventory script read no text from Jetski's binary (a launcher image).

**Ruled the same day as D74 (T14):** `specs/2026.11.16-t14-engine-internal-tools-spec.md`. **Still owed, not by Rick today:** the script's repair (row 53 of "Outstanding actions"), which must also record `manage_task`'s argument names from a hook on both engines (`Tools-6`, before Kernel-5); a rerun on each engine follows the repair.

**The zero-token inventory, either host** (reads the newest C17 run on that host, the binary, the shipped skills and the release notes):
```bash
src/captures/t14_internal_tools_inventory.sh agy      # or: jetski
```

C17 is what T14 (the last measure item) waits on, and it is part of row 13 of "Outstanding actions". It asks which built-in tools the engine has beyond the ones it lists, and what arguments each takes. **It is not a zero-token capture:** up to 32 short turns on the flash model (17 launches with every tool denied, then one turn per tool that exists).

**AGY, on the test VM, from the repo root:**
```bash
cd /mnt/lupin-data/unified-headless-wrapper
tmux new -s c17                                            # reattach later with: tmux attach -t c17
MODEL=gemini-3.8-flash-high python3 src/captures/c17_internal_tools.py agy
```

**What to paste back** (or say "done" to the session on the test VM, which reads the files itself):
```bash
cat src/captures/out/c17-agy-*/verdict.txt src/captures/out/c17-agy-*/tool-map.tsv
```

**Jetski, on the cloud workstation, when it is handy:**
```bash
git pull --rebase && chmod +x src/captures/*.sh src/captures/*.py
MODEL=gemini-flash-next python3 src/captures/c17_internal_tools.py jetski
cat src/captures/out/c17-jetski-*/verdict.txt src/captures/out/c17-jetski-*/tool-map.tsv
```

**Checked before this block was written (2026-11-16, after the T34 script hung on Jetski):**
- Every launch is bounded. The driver starts the engine with pipes and no terminal, in a session of its own; a turn that brings no result is abandoned at 180 seconds, standard input is closed, and 10 seconds later the process group is killed. A launch can cost about 190 seconds and no more.
- So the run cannot hang for good. If every launch stalled it would end in about 100 minutes; the 8 minutes the older block states is an estimate from 2026-11-03 that has never been measured.
- `gemini-3.8-flash-high` is a model AGY 1.5.9 lists (`agy models`). `gemini-flash-next` for Jetski was not rechecked.
- It writes only to throwaway workspaces and `src/captures/out/`; the script itself changes nothing under `~/.gemini/` (the engine keeps its usual record of each launch there).
- **Not checked:** the candidate names were chosen on 2026-11-03 against AGY 1.4.7. The run on 1.5.9 says which of them exist; it cannot find a tool that is not on its list. `CANDIDATES="name1 name2"` in front of the command overrides the list.
- A line reading `oracle calibrated … NO` in the verdict means the method no longer works on this version (a made-up tool name was accepted, or `run_command` refused); paste it as it is.

C15 and C16, the rest of row 13, are in the block "Then: C15–C17" below and do not hold up T14.

## Done 2026-11-16: the T34 deferred-capture readings on the cloud workstation (Jetski), zero tokens

**Done:** `src/captures/out/t34-deferred-captures-rickruiz.c.googlers.com-20261116.txt` (Jetski 2026.11.13); results in the T34 spec, Section 12. Kept for the record of the hung first run.

D73 (the deferred captures) closed every line of the October checklist without a capture run. The test VM's reading on AGY 1.5.9 is in (`src/captures/out/t34-deferred-captures-lupin-host-test-20261116.txt`: the data-directory flag hidden, `mcp(server/tool)` rules in the release notes, a `control_request` on standard input refused as "not supported yet"). Jetski's reading is the one thing owed. The script makes no model call: each engine reply it prints reports zero turns and zero tokens.

**Revised 2026-11-16, after the first Jetski run hung.** At step 3 (`jetski -p "/permissions"`) Jetski showed a permissions table and waited; the script's time limit did not end it, and Rick stopped it after ten minutes. The script now runs every engine launch with no terminal, kills it outright 5 seconds past its limit, writes output to files and not pipes, and **skips step 3 on any engine but AGY** (only AGY's release notes say print mode answers that line without a turn). The whole run is now bounded at about four minutes even if every launch stalls.

**First, on the cloud workstation, clear what the hung run left** (look before killing; the pattern is the script's own scratch directory):
```bash
pgrep -af 't34-probe|jetski .*-p /permissions'
```

**Then:**
```bash
git pull --rebase && chmod +x src/captures/*.sh src/captures/*.py
src/captures/t34_deferred_captures.sh jetski | tee src/captures/out/t34-deferred-captures-$( hostname )-$( TZ=America/New_York date +%Y%m%d ).txt
```

**What to paste back (or commit and push):** the whole output. The lines that decide things: `version`, `listed_in_help`, the `[version line]` lines, and `event_control_request` (if it no longer says "not supported yet", say so: that opens the item on the interrupt route). A line reading `(cut at N s: …)` means that launch stalled and was ended; paste it as it is. Also say, from memory of the hung run, whether the permissions table looked like an interactive screen or like a model's reply: the second would mean Jetski took the line as a prompt and spent a turn.

Still owed from the blocks below: the T38 naming inventory, the T36 identity inventory and the T35 persona-name inventory on the development server, the T22 engine-account inventory on both hosts, C20 and the T31 dry run on the test VM, the T19 inventory on both hosts.

## Still owed: the T36 identity inventory on the development server, zero tokens (2026-11-15)

D70 (proven persona identity) has the kernel sign one grant per request with a key held only in its memory, and raises Lupin's slow key check as a lupin ticket. The test VM's reading is in (`src/captures/out/t36-identity-seams-lupin-host-test-20261115.txt`: 18 routers behind the account door, 8 naming a sender; shared-key send sites 7, 5 and 10; one bcrypt check about 345 ms; 2 active keys on the test database; `ptrace_scope` 1; the account privileged). The development server holds the production numbers.

**On the development server:**
```bash
git pull --rebase && chmod +x src/captures/*.sh src/captures/*.py
src/captures/t36_identity_seam_inventory.sh <path to the lupin checkout on the development server> | tee src/captures/out/t36-identity-seams-$( hostname )-$( TZ=America/New_York date +%Y%m%d ).txt
```

**What to paste back (or commit and push):** the whole output. The lines that decide things: `ptrace_scope`, `passwordless_sudo` and `docker_group` (can the kernel's memory be kept from a persona there), the `ed25519` line of each Lupin container, `one bcrypt check`, and the `active | all | cost` line (if the production database is not a local container the line is absent; then say how many active rows `api_keys` holds).

**Also for Rick, no script:** file the lupin ticket whose text is in the T36 spec, Section 12 (the key check: a SHA-256 column on `api_keys`, filled on first use).

Still owed from the blocks below: the T35 persona-name inventory on the development server, the T22 engine-account inventory on both hosts, C20 and the T31 dry run on the test VM, the T19 inventory on both hosts.

## Still owed: the T35 persona-name inventory on the development server, zero tokens (2026-11-15)

D69 (canonical persona name) rewrites `lupin-app.ini` into key form and puts a check on every stored persona-name column. The test VM's reading is in (`src/captures/out/t35-name-seams-lupin-host-test-20261115.txt`: 7 of 14 pool entries and 32 key names not in key form, one file normalizing outside the shared module, five raw-comparison lines), but its `lupin-app.ini` is modified in the working tree, so the development server's file is read on its own. The script reads the lupin checkout and writes nothing to it.

**On the development server:**
```bash
git pull --rebase && chmod +x src/captures/*.sh src/captures/*.py
src/captures/t35_name_seam_inventory.sh <path to the lupin checkout on the development server> | tee src/captures/out/t35-name-seams-$( hostname )-$( date +%Y%m%d ).txt
```

**What to paste back (or commit and push):** the whole output. The lines that decide things: `configuration_file` (as committed, or modified), every `NOT_KEY_FORM` pool entry, the section of configuration keys not in key form (is `Arnold` there too?), the raw-comparison lines, and the `summary` block. Rerun it after each lupin change on the D69 list (T35 spec, Section 13); Name-4 passes when both `…not_key_form` lines read 0, Name-8 when the local copies are gone.

Still owed from the blocks below: the T22 engine-account inventory on both hosts, C20 and the T31 dry run on the test VM, the T19 inventory on both hosts.

## Still owed: the T22 engine-account inventory, zero tokens (2026-11-11, third session)

D68 (engine sign-in and quota) rests on four facts only the hosts hold: where AGY keeps its sign-in today and how old it is, whether a process started from a systemd user unit with no terminal can read the usage meter (with and without `GEMINI_FORCE_FILE_STORAGE=true`), the meter's real field names on Linux, and the two overage settings as found. The script prints no secret, token or email. It makes no model call; AGY itself may write one log per call to a scratch directory that is removed. Its `systemd-run` lines have never run (the laptop sandbox has no systemd), so a failure there is a script defect to report, not a host finding.

**On the test VM and on the development server, as the persona account:**
```bash
git pull --rebase && chmod +x src/captures/*.sh src/captures/*.py
src/captures/t22_engine_account_inventory.sh | tee src/captures/out/t22-account-$( hostname )-$( date +%Y%m%d ).txt
```

**What to paste back (or commit and push):** the whole output. The lines that decide things: `token_file`, `keyring_entry`, the four `*_exit` lines under the meter sections, the bucket lines (group name, window, `extra_keys`), the `useG1Credits` / `useAiCredits` lines, and the `count:` lines at the end. Results land in the T22 spec's Section 18.

Still owed from the earlier block below: C20 and the T31 dry run on the test VM, the T19 inventory on both hosts.

## Still owed, zero tokens (2026-11-11, after the probe and inventory runs)

The probe and the inventory are in from both hosts (`descriptor_store ok` twice; T25 spec Section 15). Three zero-token checks remain; C20 is the only one Kernel-2 waits on. Each has its detail block below.

**On the test VM, as the persona account:**
```bash
git pull --rebase && chmod +x src/captures/*.sh src/captures/*.py
MODEL=gemini-3.8-flash-high src/captures/c20_relaunch_tree.sh agy
python3 src/captures/t31_switch_over.py --self-test
python3 src/captures/t31_switch_over.py snapshot ~/.claude/sessions --out src/captures/out/t31-roster-$( hostname )-$( date +%Y%m%d ).json
python3 src/captures/t31_switch_over.py archive  src/captures/out/t31-roster-$( hostname )-$( date +%Y%m%d ).json
src/captures/t19_switch_over_inventory.sh <path to the lupin checkout on the VM> | tee src/captures/out/t19-inventory-$( hostname )-$( date +%Y%m%d ).txt
```

**On the development server:**
```bash
git pull --rebase && chmod +x src/captures/*.sh src/captures/*.py
python3 src/captures/t31_switch_over.py --self-test
python3 src/captures/t31_switch_over.py snapshot ~/.claude/sessions --out src/captures/out/t31-roster-$( hostname )-$( date +%Y%m%d ).json
python3 src/captures/t31_switch_over.py archive  src/captures/out/t31-roster-$( hostname )-$( date +%Y%m%d ).json
src/captures/t19_switch_over_inventory.sh ../lupin | tee src/captures/out/t19-inventory-$( hostname )-$( date +%Y%m%d ).txt
```

**What to paste back (or commit and push, as on 11-11):** `verdict.txt` from `src/captures/out/c20-*`; the T31 snapshot's summary and per-seat lines and the archive plan's `missing` list; the T19 output's last line and every non-`present` row.

**Not needed again:** the T25 inventory. Its script lost two defects on 11-11 (a 790-line property dump after `oomd_root_swap`, a doubled `systemd_oomd` line); the data lines of the 11-11 runs are good.

## Done 2026-11-11 on both hosts: descriptor-store probe and the revised T25 inventory

Zero tokens. The probe starts a throwaway user service, parks a pipe in systemd's descriptor store, restarts the service and reads the pipe back: the mechanism the kernel's restart rests on (D65), not yet seen working on either host. The inventory gained four lines after the development server's first run: the probe scope's `memory.max`, the `NOTIFY_SOCKET` value, oomd's limits, and whether each engine binary honors `NODE_OPTIONS`.

**On the development server and on the test VM, as the persona account:**
```bash
git pull --rebase && chmod +x src/captures/*.sh src/captures/*.py
src/captures/t08_descriptor_store_probe.sh | tee src/captures/out/t08-store-probe-$( hostname )-$( date +%Y%m%d ).txt
src/captures/t25_host_inventory.sh | tee src/captures/out/t25-inventory-$( hostname )-$( date +%Y%m%d ).txt
```

**What to paste back:** both outputs whole. The lines that matter: `descriptor_store ok`, `scope_probe` (expect `memory.max=67108864 memory.swap.max=0`), `notify_socket_probe` (a path), `agy.node_options`, `oomd_pressure_limit`. C20 on the test VM is unchanged, below.

## Detail, still owed: T31 switch-over snapshot, dry run (2026-11-10)

Zero tokens, read-only. The Switch clock's first steps for one fleet host (D64): `snapshot` lists the seats that pass lupin's liveness rule with their names, roles, lineage and ledger cursors; `check` says whether each is drained (exit 1 while any is not); `archive` without `--apply` prints the plan. Nothing it does today changes the host; the real run is switch-over week, rehearsed first on the test VM (Switch-4). Run the self-test, then a snapshot and a dry-run archive on each host where lupin is installed (the development server and the test VM), and keep the output.

**On either host, as the persona account:**
```bash
git pull --rebase && chmod +x src/captures/*.sh src/captures/*.py
python3 src/captures/t31_switch_over.py --self-test
python3 src/captures/t31_switch_over.py snapshot ~/.claude/sessions --out src/captures/out/t31-roster-$( hostname )-$( date +%Y%m%d ).json
python3 src/captures/t31_switch_over.py check src/captures/out/t31-roster-$( hostname )-$( date +%Y%m%d ).json --api-key-file <the fleet key file>   # exit 1 while a seat is not quiet; the `undelivered?job_id=` route exists only after D55 lands, so expect that count to read 0 or the route to 404 today
python3 src/captures/t31_switch_over.py archive  src/captures/out/t31-roster-$( hostname )-$( date +%Y%m%d ).json              # dry run; prints members and what is missing
```

**What to paste back:** the snapshot's summary line and its per-seat lines (`persona_id  name  role  manager  buffer`), the check's verdict, and the archive plan's `missing` list.

## Detail, still owed: T19 switch-over inventory (2026-11-10)

Zero tokens, read-only. The list of what goes at the switch-over (T19 spec Section 5, D63) in machine form: 142 rows, each a file, tree, symbol, INI key, route or systemd unit in lupin, with its clock (move, switch, delete) and disposition. The script prints `present <lines>`, `gone` or `unknown` per row; `unknown` is a defect in the list. Run it against the lupin checkout on each host before each clock, and keep the output.

**On the development server (lupin checkout beside this one):**
```bash
git pull --rebase && chmod +x src/captures/*.sh
src/captures/t19_switch_over_inventory.sh ../lupin | tee src/captures/out/t19-inventory-$( hostname )-$( date +%Y%m%d ).txt
```

**At a clock** (exits non-zero when a Delete row is still present or a Keep row is gone): `src/captures/t19_switch_over_inventory.sh ../lupin --clock move`. **During a proof workload** (Switch-2; both counts must be zero): `src/captures/t19_switch_over_inventory.sh ../lupin --trace <kernel pid> ~/.claude/sessions`.

**What to paste back:** the last line (`# rows=142 unknown=0`) and every non-`present` row. Today, on the laptop clone at `82fdc0182`, the only `gone` row is `kernel grant required`, a key T36 has not added yet.

## Detail: T25 host inventory (done 11-11) and C20 (still owed on the test VM) (2026-11-10)

Two zero-token checks behind D60 (host capacity, framework Section 10.8). The inventory prints the memory budget the kernel will compute for the host, whether the persona account can make a per-persona memory scope (a live 64 MiB probe under `lupin-personas.slice`), which cgroup files the kernel offers, oomd and PSI state, the engine binaries and Node's default heap. C20 launches the engine twice with a one-word prompt and prints the process tree: leg a should show the relaunch child, leg b (`GEMINI_CLI_NO_RELAUNCH=true`) one process. Read-only; nothing of the engine's is written.

**On the test VM, as the persona account (the inventory first, then C20 on AGY):**
```bash
git pull --rebase && chmod +x src/captures/*.sh src/captures/*.py
src/captures/t25_host_inventory.sh | tee src/captures/out/t25-inventory-$( hostname )-$( date +%Y%m%d ).txt
MODEL=gemini-3.8-flash-high src/captures/c20_relaunch_tree.sh agy
```

**On the development server:** the inventory line only. **On the cloud workstation:** `src/captures/c20_relaunch_tree.sh jetski`.

**What to paste back:** the whole inventory output (it prints no secrets), and `verdict.txt` from `src/captures/out/c20-*`. The lines that matter: `budget_GiB`, `fit_at_2GiB_reserve`, `scope_probe`, `memory_peak_file`, `systemd_oomd`, `claude.file`, `node_default_heap_GiB`; and in C20 the "engine-like processes under the launched pid" count per leg.

**Heads-up:** `scope_probe: skipped` or `FAILED` on the test VM means the persona account has no user manager; `loginctl enable-linger $USER` (once, as root) is the usual fix, and until then the VM takes D60's uncapped path (`[host] class = test`).

## Then: C19 context edge (2026-11-09)

C19 confirms the public record behind D57 (context exhaustion, framework Section 11.2): the Antigravity CLI compacts on its own at a fixed ~256,000 tokens for every model and shows it as a `checkpoint` step. Leg **a** is two short turns plus a read-only look at the engine's session database for `max_context_tokens` (about one minute, two model calls); leg **b** fills the window to the ceiling (nine files of ~40k tokens, about 360k tokens in, 10–15 minutes) and ends with a recall probe. Run leg a on every D44 model first; run leg b on the flash model first, and on a D44 model only if leg a did not read its ceiling from the database.

**AGY, on the test VM, inside tmux:**
```bash
git pull --rebase && chmod +x src/captures/*.sh src/captures/*.py
MODEL=fable-5.1-high        python3 src/captures/c19_context_edge.py agy --leg a    # chief_of_staff / manager / steward / author model (D44)
MODEL=opus-5.5-high         python3 src/captures/c19_context_edge.py agy --leg a    # implementer / reviewer / tester model (D44)
MODEL=gemini-3.8-flash-high python3 src/captures/c19_context_edge.py agy --leg b    # proves the harness and the 256k stop rule cheaply
# then, only for a D44 model whose "db max_context_tokens" line above reads "not read":
MODEL=fable-5.1-high        python3 src/captures/c19_context_edge.py agy --leg b
```

**Jetski, on the cloud workstation:** the same lines with `jetski` (tokens are free there, so leg b on both D44 models is fine).

**What to paste back:** `verdict.txt` from each `out/c19-*` directory. The lines that matter: `db max_context_tokens` (→ `[context windows]` `ceiling_tokens`), `cache_read beside input` (→ the adapter's occupancy formula), `behaviour at the edge` and `recall after edge` (→ whether `pressure.compaction_action` ever needs `interrupt`, and whether silent truncation is real).

**Heads-up:** leg a copies the newest `*.db` under `~/.gemini` into the output directory and opens the copy read-only; nothing of the engine's is written. Leg b overshoots the ceiling by up to two files (~80k tokens) because the turn list is fixed; the stop rules are applied in the analysis.

## Then: T32 credential inventory (2026-11-06)

Two read-only checks behind the T32 design (framework Section 8.1): whether `~/.lupin/config` carries an `[owner]` section (the human's login, which would let a persona mint an approval), and whether any per-project hook login (`claude.code@...`) is on Lupin's approver-account map. Expected on every host: neither. Under a minute, no model turn, prints no secrets.

**Dev server (then the test VM), from the lupin virtual environment; the script finds lupin's `src` from `LUPIN_ROOT` or from the working directory:**
```bash
cd /mnt/DATA01/include/www.deepily.ai/projects/unified-headless-wrapper && git pull --rebase
cd ../lupin/src && python3 ../../unified-headless-wrapper/src/captures/t32_credential_inventory.py
```
On the test VM, adjust the first `cd` to where the checkouts live there.

**What to paste back:** the whole output. The verdict line reads `both expectations hold` or names what failed; exit 2 means the approver map could not be resolved (wrong working directory or environment).

## Then: C18 after C15–C17 (2026-11-05)

C18 measures the D49 approval loop (framework Section 8.2): a gate deny that says `call ask_wait( ticket ); then repeat this exact call`, an `ask_wait` probe that plays the human, and whether the model repeats the act so the hook can allow it once. Run once per D44 model on each engine; about 6 minutes per run (three to four turns). None of it blocks the Phase 1 build, but the five `ask` rules do not go live in Kernel-5 until the loop closes on every engine.

**AGY, on the test VM, inside tmux:**
```bash
git pull --rebase && chmod +x src/captures/*.sh src/captures/*.py
MODEL=fable-5.1-high python3 src/captures/c18_tool_approval.py agy      # chief_of_staff / manager / steward / author model (D44)
MODEL=opus-5.5-high  python3 src/captures/c18_tool_approval.py agy      # implementer / reviewer / tester model (D44)
```

**Jetski, on the cloud workstation:** the same two lines with `jetski`.

**Claude, on the dev server (D4 flags, so AH4L's user hooks stay out):**
```bash
MODEL=opus python3 src/captures/c18_tool_approval.py claude             # adds legs 3 (--tools under -p) and 4 (--permission-prompts none)
```

**What to paste back:** `verdict.txt` from each `out/c18-*` directory. The line that matters most is `loop closed` per leg; on Claude also `repeat survives --permission-prompts none`, which decides whether that flag ever ships.

**Heads-up:** the Jetski family run adds one `uhw-approval` server entry to `~/.gemini/config/mcp_config.json`, backed up and restored on exit (same mechanism as C15); the Claude run uses its own `--mcp-config` and `--settings` files under `out/`. Ticket state lives in a `mktemp` directory per leg.

## Then: C15–C17 (2026-11-03)

None of these blocks the Phase 1 build; they close T11's one open question (C15), inform D48 (C16) and T14 (C17). About 15 minutes for AGY on the test VM; the same three on Jetski whenever the cloud workstation is handy; C15b on any Claude host with AH4L installed (the dev server).

**AGY, on the test VM, inside tmux:**
```bash
git pull --rebase && chmod +x src/captures/*.sh src/captures/*.py
tmux new -s captures                                       # reattach later with: tmux attach -t captures
MODEL=gemini-3.8-flash-high python3 src/captures/c15_launch_surfaces.py agy     # about 4 min: four surfaces under --agent, auto vs accept-edits, schema-read habit
src/captures/c16_engine_update.sh agy                                            # under 2 min, no model turn: binary identity, --version cost, update hints
MODEL=gemini-3.8-flash-high python3 src/captures/c17_internal_tools.py agy      # about 8 min: 17 launches with tools denied, then one turn per surviving tool
```

**Jetski, on the cloud workstation:** the same three lines with `jetski` in place of `agy` and `MODEL=gemini-flash-next`.

**Claude, on the dev server:**
```bash
src/captures/c15b_claude_memory.sh                         # under 2 min: does ~/.claude/CLAUDE.md load under the D4 flags?
```

**What to paste back:** `verdict.txt` from each `out/c15-*`, `c15b-*`, `c16-*`, `c17-*` directory. C17 also writes `tool-map.tsv`. Then `git add src/captures && git commit -m "C15–C17 results" && git push` on your word.

**Heads-up:**
- C15 and C17 touch nothing global except the probe server entry C15 adds to `~/.gemini/config/mcp_config.json`, backed up and restored on exit (same mechanism as C11c/C14).
- C15b appends one line to `~/.claude/CLAUDE.md` and restores the file on exit; it needs `jq`.
- `CANDIDATES="code_search list_dir"` narrows C17 to specific names.

**Knobs:** `MODEL` pins `--model` (recommended; Jetski defaults to `auto`). `MCP_CONFIG` overrides the config path for C15.

---

## Done 2026-10-25: Phase 0 and the capability rounds

Results:
- AGY: `src/rnd/v0.0.1/evidence/2026.10.25-agy-capabilities-results.md`
- Jetski: `…/evidence/2026.10.18-jetski-capabilities-c11-c14-results.md`
- Claude: `…/evidence/2026.10.20-claude-round-results.md`

The Phase 1 build runs from `…/specs/2026.10.24-phase1-kernel-and-jetski-family-adapter-spec.md`.

**Status 2026-10-18.** Phase 0 (C1–C4, C9, C10) is done for AGY and Jetski. C11–C14 ran on Jetski in two rounds (results: `src/rnd/v0.0.1/evidence/2026.10.18-jetski-capabilities-c11-c14-results.md`). Claude round done 2026-10-20. **Next: the AGY round above.** Claude adapter testing is the last phase. Results docs: `src/rnd/v0.0.1/2026.10.15-phase0-part-a-agy-results.md` and `…-part-b-jetski-results.md`. The full capture list is in the framework's Section 14.

Everything runs from the **repo root**. Outputs go to `src/captures/out/` (gitignored). Newest runs are at the top; completed Phase 0 instructions are kept below for reruns.

---

## Done 2026-10-24: AGY round, finished (test VM)

The 2026-10-24 run (AGY 1.4.7, non-snap) finished C11, C12, C14, C11b and C11c, then died in C14b when SSH dropped. C13 never ran.

**1. Check that the dropped run didn't leave the probe server in AGY's MCP config:**
```bash
grep -n uhw-probe ~/.gemini/config/mcp_config.json                         # no output = clean
cp src/captures/out/c14-agy-20261024T164113/mcp_config.backup ~/.gemini/config/mcp_config.json   # only if it printed a match
```
If there's no `mcp_config.backup` in that folder, the file didn't exist before the run, and `rm ~/.gemini/config/mcp_config.json` restores it.

**2. Finish inside tmux, so a dropped connection can't kill it again:**
```bash
git pull                                                   # scripts now restore the config even on a dropped connection
tmux new -s agy                                            # reattach later with: tmux attach -t agy
WAITS=200 MCP_TIMEOUT_MS=900000 python3 src/captures/c14_mcp_wait.py agy                # C14b, about 4 min
UHW_RULES=v2 MODELS="opus-5.5-high gemini-3.8-flash-high gemini-launch-candidate-high gemini-flash-next" \
    src/captures/c13_pinned_model.sh agy                                                # C13, about 40 min
git add src/captures && git commit -m "AGY round results (non-snap)" && git push
```

## Done 2026-10-20: Claude round (Linux dev server)

```bash
git pull && chmod +x src/captures/*.sh src/captures/*.py
export LUPIN_ROOT=~/projects/lupin                          # your lupin checkout on the server; C5 reads its hooks file
src/captures/claude_round.sh                               # about 25 min: C5, C6, C7, then format probe v2 on Claude Code and AGY
git add src/captures && git commit -m "Claude round results" && git push
```

**What it does:**
- **C5:** do the launch flags keep AH4L's user-scope hooks out of a headless Claude?
- **C6:** does a `control_request` interrupt leave the process alive?
- **C7:** is a message written mid-turn absorbed, queued or dropped?
- **Format probe v2:** one sentence per line, a 20-word ceiling, one line allowed. Three repeats on Claude Code (`opus`), then on AGY for comparison.

**Heads-up:**
- C5's first probe (A) is a real AH4L session, so a notification listener may start and you may hear an "anything else?".
- `jq` must be installed.

**Knobs:**
- `CLAUDE_MODEL=sonnet` changes the Claude model.
- `SKIP_AGY=1` skips the AGY comparison.

**Bring back:** nothing to paste. Push, and tell me; I read the results from your MacBook checkout after you pull there.

## Done 2026-10-18: Jetski round 3 (work laptop)

```bash
git pull && chmod +x src/captures/*.sh src/captures/*.py
src/captures/c11c_final.py jetski                          # round 3, about 5 min
git add src/captures/out && git commit -m "Round 3 capture results" && git push
```

**What it checks:**
- global skills in `~/.gemini/config/skills/`
- rules with `trigger: always_on` / `model_decision`
- Jetski's default tool list
- which agent `tools:` list reaches the cosa-voice MCP server (`[call_mcp_tool]` alone, or plus `read_file`)

**Bring back:** nothing to paste; the `.gitignore` keeps only `verdict.txt` and `facts.json`, and leaves the MCP config backup and raw logs local.

## Done 2026-10-18: round 2 (`src/captures/capabilities_round2.sh jetski`)

C13 was skipped in the first run (the script predated the model defaults), and C11/C14 raised three questions. 
| Part | Question |
|---|---|
| C11b | How does `/workflow` run when tools are allowed (C11 denied `run_workflow`)? Which slash commands are offered? Where do *global* skills live (`~/.gemini/jetski/skills`, `~/.agents/skills`, `~/.agent/skills`)? Which agent-definition frontmatter grants tools? Field names from Jetski's builtin customization docs (headings and `key:` lines only; skim section D of the bundle before pasting if that matters at work). |
| C14b | One 200 s MCP call with `"timeout": 900000` on the server entry: is the 180 s limit configurable? |
| C13 | Pyramid format on `opus-5.5-high`, `gemini-3.8-flash-high`, `gemini-launch-candidate-high`, `gemini-flash-next` (`MODELS=…` overrides, `MODELS=none` skips). |

## Done 2026-10-18: C11–C14 (work laptop)

One command, one bundle. It measures what the planning-is-prompting layer and the voice asks need from Jetski (inventory Section 19.5).

```bash
git pull                                                   # wip-v0.0.1-2026.10.15-planning-prep
chmod +x src/captures/*.sh src/captures/*.py              # new files may arrive without the executable bit
jetski models                                              # model ids; `auto` = Gemini Pro Next
src/captures/capabilities_followup.sh jetski              # about 65 min: C11, C12, C14, then C13 on four models
```

| Capture | Question | What it does |
|---|---|---|
| C11 surfaces | Does Jetski load rules files, custom commands, skills and agent definitions itself? | Plants a unique codeword in each candidate location (project `GEMINI.md`, `AGENTS.md`, `CLAUDE.md` as a control, `.agents/rules`, `.agents/workflows`, `.gemini/commands/*.toml`, `.agents/skills`, `.agents/agents`, and global `~/.gemini/…`), then asks for codewords with **every tool denied by the hook**. Also lists `jetski agents` and runs `--agent` for each planted definition. |
| C12 subagents and plan mode | What is the subagent tool called, do project hooks fire inside subagents, can a hook veto it by name? What does `--mode plan` do across "create a file" then "approved"? | Three short runs in throwaway repos. |
| C13 pinned model | Do C9/C10 hold on the persona model, not `auto`? | Confirms `--model` reached the hook payload, then runs the pyramid probe 3 times and saves every reply's spoken lines. |
| C14 long MCP calls | Will Jetski wait 45 s, 200 s, 620 s for one MCP call (a voice ask waiting on a human)? | One process, three calls to the probe's `wait_seconds` tool; logs answers, cancellations and server EOF. |

**How it behaves:**
- **Global files are planted only where nothing exists,** and removed on exit, Ctrl-C included. An existing `~/.gemini/GEMINI.md` or `AGENTS.md` is left untouched and reported as "not tested".
- **C14 edits the MCP config** like C3: backed up and restored on exit.
- **What it records from your machine:** `~/.gemini` file *names* matching agent/skill/command/rule, and the *keys* (never values) of up to four definition files; the first 30 lines of `jetski agents`; `--help` lines. No hook payload text, so `lastUserInput` stays out of the bundle.
- **C13 models (default):** `opus-5.5-high` (same model as Claude Code: isolates the harness), `gemini-3.8-flash-high` (same model as AGY in Part A: isolates the binary), `gemini-launch-candidate-high` (strongest Gemini; manager and reviewer candidate), `gemini-flash-next` (fast tier; worker candidate). About 10 minutes each.
- **Knobs:** `MODELS="a b"` replaces the four; `MODELS=none` skips C13; `SKIP_WAIT=1` skips C14 (about 15 min); `WAITS="30 90"` changes its durations; `MODEL=<name>` pins C11, C12 and C14 too (otherwise they run on `auto`).

**Bring back:** `src/captures/out/jetski-capabilities-<timestamp>.txt`. AGY can run the same thing on the Linux server for comparison: `src/captures/capabilities_followup.sh agy`.

## Quick reference

| Task | Command |
|---|---|
| AGY round (current) | `src/captures/agy_round.sh` |
| Claude round | `LUPIN_ROOT=… src/captures/claude_round.sh` |
| Round 3 | `src/captures/c11c_final.py jetski` |
| Round 2 | `src/captures/capabilities_round2.sh jetski` |
| C11–C14 | `src/captures/capabilities_followup.sh jetski` (four default models; `MODELS=none` skips C13) |
| One of them | `src/captures/c11_surfaces.py jetski` (same for c12, c14); `MODELS=… src/captures/c13_pinned_model.sh jetski` |
| Everything for one engine | `src/captures/run_engine.sh agy\|jetski` |
| Part B follow-up | `src/captures/jetski_followup.sh jetski` |
| One capture | `src/captures/c1_tool_veto.sh jetski` (same pattern for c2, c4) |
| C3 | `MCP_CONFIG=<path> src/captures/c3_mcp_identity.sh jetski` |
| Format probe only | `UHW_LABEL=jetski src/captures/c9_c10_pyramid_probe.py --family jetski -- jetski --input-format stream-json --output-format stream-json --dangerously-skip-permissions` |
| Other hooks shape | `HOOKS_FORMAT=B src/captures/c1_tool_veto.sh jetski` |
| More repeats | `REPEAT=3 src/captures/run_engine.sh jetski` |
| AGY only | add `--print-timeout 0` to any manual engine command (the scripts do this already) |

---

# Completed: Phase 0, Part A (AGY) and Part B (Jetski)

Kept for reruns. Section numbers are the ones the Phase 0 results docs cite.

## 1. Before you leave (on the home machine)

```bash
git add src/captures src/rnd/v0.0.1 && git commit -m "Phase 0 capture scripts and runbook" && git push
```

## 2. Preflight (on each machine, about 2 minutes)

```bash
cd <repo root> && git pull                            # the unified-headless-wrapper checkout on this machine
ENGINE=agy                                            # Part A: agy · Part B: jetski
ls src/captures/run_engine.sh                         # fails = not pulled, or not at the repo root
chmod +x src/captures/*.sh src/captures/*.py          # git keeps the bit, but cheap insurance
command -v python3 && python3 --version               # 3.9+; standard library only, no venv needed
command -v "$ENGINE" && "$ENGINE" --version < /dev/null
ls -d ~/.gemini/*/                                    # app directories: note the one for this engine
```

| Check | Expected | If not |
|---|---|---|
| `python3` | 3.9 or newer | install, or put a newer one first on PATH |
| engine on PATH | a path prints | find the binary and add its directory to PATH for this shell |
| app directory | AGY: `~/.gemini/antigravity-cli/`; Jetski: one of the dirs listed | note it; you need it for C3 and for the fallbacks below |
| engine signed in | a one-line `-p "say hi"` answers | sign in first; every capture assumes a working engine |

Quick smoke test (about 5 s; it should print a sentence):

```bash
"$ENGINE" -p "say hi"
```

## 3. Run

```bash
src/captures/run_engine.sh jetski          # Part B   (Part A: agy)
```

This runs C1, C2, C4 and C9/C10 unattended, typically a few minutes. C3 is skipped on this pass, but it records the MCP-related `--help` lines.

**C3 next.**

1. Find the MCP config file. On AGY 1.3.5 it is `~/.gemini/config/mcp_config.json` (confirmed 10-15). It's empty when no servers are configured, and `agy mcp add|remove|list` manages it. Jetski probably uses the same path, so check that first.
2. Confirm the format in 10 seconds: write the probe entry, list it, restore the file.

    ```bash
    F=~/.gemini/config/mcp_config.json; cp "$F" /tmp/mcp_config.backup
    python3 - "$F" "$PWD/src/captures/probe_mcp.py" <<'EOF'
    import json, sys
    path, probe = sys.argv[ 1: ]
    json.dump( { "mcpServers": { "uhw-probe": { "command": sys.executable, "args": [ probe ] } } }, open( path, "w" ), indent=1 )
    EOF
    "$ENGINE" mcp list                     # uhw-probe listed as stdio/enabled = format is right
    cp /tmp/mcp_config.backup "$F"
    ```

3. Run:

    ```bash
    MCP_CONFIG=~/.gemini/config/mcp_config.json src/captures/c3_mcp_identity.sh jetski
    ```

The script backs the file up into its output directory and restores it on exit, even if it fails. If the file doesn't exist, it's created and removed afterwards.

**Optional, for steadier format numbers:**

```bash
REPEAT=3 src/captures/run_engine.sh jetski
```

## 4. Read the verdicts

Each capture prints its verdict lines and writes `verdict.txt` and `facts.json` to its own directory, `src/captures/out/<capture>-<engine>-<timestamp>/`.

| Capture | PASS means | Anything else |
|---|---|---|
| **C1 tool veto** | hook fired, `UHW_DENY_ME` call blocked, allowed call ran | see Section 5.1 before running anything else |
| C2 tool names | `tool-map.tsv` lists a name and argument keys per tool | PARTIAL (stream names only) is still useful: hooks didn't fire |
| C3 MCP identity | each of two concurrent servers sees its own `persona-N` tag | PARTIAL: identity must go through a config file per persona; record which lines said yes |
| C4 conversation id | the requested id came back and the resume recalled PELICAN | PARTIAL is fine: the harness reads the id from `init` instead |
| C9/C10 | a compliance count and a median gap | there is no failing value; it's data |

## 5. When something goes wrong

### 5.1 C1 says "hook never fired"

Try these in order. Stop at the first that passes and note which one it was.

1. **The other hooks.json shape:**

    ```bash
    HOOKS_FORMAT=B src/captures/c1_tool_veto.sh jetski
    ```

2. **The permission bypass may also skip hooks.** Back up `~/.gemini/<app>/settings.json`, then add a static allow rule for the shell tool, for example:

    ```json
    { "permissions.allow": [ "run_command" ] }
    ```

    AGY's own `settings.json` lists plain tool names (`"write_file"`), and C2 named the shell tool `run_command`. Jetski may differ. This fallback was not needed on AGY: C1 passed with format A and the flag on. Then rerun C1 with the flag removed:

    ```bash
    sed -i.bak 's/ --dangerously-skip-permissions//' src/captures/common.sh   # undo afterwards: mv src/captures/common.sh.bak src/captures/common.sh
    ```

    **Restore `settings.json` when you're done.**

3. **Global hooks file instead of project level.** Copy `out/c1-*/hooks.json` into `~/.gemini/<app>/hooks.json` (back up any existing one first), rerun C1, then restore.

If none of these fire the hook, record "no hook route in headless mode". The fallback is the MCP-indirection veto in framework Section 14.3, and C2 and C3 still matter.

### 5.2 A run hangs

- A turn times out after 600 s, and `drive.py` always reaps its engine.
- If you press Ctrl-C, check for leftover engines:

    ```bash
    pgrep -fl -- "--input-format stream-json"      # any survivors?
    pkill -f -- "--input-format stream-json"       # clean them up
    ```

### 5.3 A turn ends empty

- An empty stdout with exit code 0 is the permission auto-deny (design doc, 10-12). The reason is in `frames.jsonl.stderr`.
- Usually it means `--dangerously-skip-permissions` was removed (see Section 5.1 step 2) without a matching allow rule.

### 5.4 C3 left your MCP config modified

This should be impossible because restore runs on exit, but the backup is always at `src/captures/out/c3-*/mcp_config.backup`:

```bash
cp src/captures/out/c3-jetski-<ts>/mcp_config.backup <your MCP_CONFIG path>
```

### 5.5 C3 says "no server started"

- The config file is probably not the one the engine reads, or the server key is wrong. Check the discovery lines and look for another file name under the app directory (`mcp*.json`, or `settings.json` with an `mcpServers` key).
- The probe server also writes to `/tmp/uhw-mcp-probe.jsonl` when it can't find its log path. If that file exists, the server did start.

## 6. What to bring back

- **One file per part:** `src/captures/out/<engine>-bundle-<timestamp>.txt`, plus the C3 `verdict.txt` if you ran C3 separately.
- **Notes from this runbook:** which Section 5.1 step passed, the app directory, and the MCP config path.

**Before pasting anything from the work laptop, read the bundle.**

| Contains | Does not contain |
|---|---|
| hook payloads | tokens |
| tool names (including internal ones such as `code_search`) | credentials |
| local paths | the environment, beyond seven exact names: `UHW_PROBE_TAG`, `UHW_PROBE_BLOCK`, `UHW_PROBE_EXPANDED`, `LUPIN_PERSONA_ID`, `CLAUDE_SESSION_ID`, `CLAUDE_PROJECT_DIR`, `PWD` |
| the model's replies to the probe prompts | |

Redact anything your work policy says shouldn't leave the laptop. The verdict lines alone carry most of the value.

## 7. Cleanup

```bash
rm -rf src/captures/out/*          # results, once you've pasted them
rm -rf "${TMPDIR:-/tmp}"/tmp.*     # throwaway workspaces from mktemp; check the listing before deleting
```

## 8. Part B follow-up (work laptop)

One command finishes Part B. It answers the four questions the first Jetski bundle left open and writes one file to paste back.

```bash
git pull                                              # wip-v0.0.1-2026.10.15-planning-prep
ls src/captures/jetski_followup.sh                    # must exist
src/captures/jetski_followup.sh jetski                # about 1–2 minutes; needs the earlier C1 output in src/captures/out/
```

| Bundle section | Question | Why it matters |
|---|---|---|
| 1. names | Which model answered? Is `agentName` set? Do `parentConversationId`/`rootConversationId` mark a top-level session? | C9 numbers are per model; lineage replaces the bridge file for subagent governance (framework Section 8) |
| 2. `--agent` | Does Jetski take a named agent definition? | possible persona bootstrap route (framework Section 13) |
| 3. MCP | Where are MCP servers configured? Is the `mcpServers` format accepted? Then C3. | identity reaches cosa-voice through the inherited env (passed on AGY) |
| 4. Chrome flag | Is `--use_ls_chrome_devtools_mcp=false` accepted? | keep the default Chrome DevTools MCP server out of persona launches |

**How it behaves:**
- **Read-only, except for one file.** Section 3 adds a `uhw-probe` entry to the MCP config (default `~/.gemini/config/mcp_config.json`; override with `MCP_CONFIG=<path>`). It restores the original on exit and removes the file if it didn't exist.
- **If the format check fails,** the bundle includes `jetski mcp add --help` instead of C3. Paste it, and C3 gets switched to `mcp add`/`mcp remove`.
- **What it prints from the hook log:** only names, booleans and counts, never `lastUserInput` or payload text.

**Bring back:** `src/captures/out/jetski-followup-<timestamp>.txt`. Read it first, as in Section 6.

