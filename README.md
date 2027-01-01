# Unified Headless Wrapper

![The Lupin kernel drawn as a walking castle in cutaway: a top deck of services brokered from the Lupin server, two decks of services the kernel owns, and five build phases in the undercarriage](images/walking-castle-cutaway-systems-as-above-ground-brokered-or-owned-services.png)

*The Lupin kernel as a walking castle. Top deck: what the kernel brokers from the Lupin server on port 7999. Middle decks: what the kernel owns. Undercarriage: the five build phases.*

This repository is scaffolding. It exists to design, measure and build the first version of the **Lupin kernel**: one service per host that runs every Lupin persona as a warm, headless agent process on any of three engines (Claude Code, Jetski and Antigravity (AGY)), each driven as NDJSON on stdin and stdout with one process per conversation. The kernel retires AH4L, the Claude-only ad hoc harness Lupin uses today. The picture is the design in one frame. The kernel owns whatever must be engine-neutral and local to the host: agent processes, identity and roles, conversations, workspaces and configuration, the tool gate, inbox routing, narration, asks and escalation, fleet health and capacity, and the session logs. Everything else it brokers from the running Lupin server over REST and WebSocket instead of building again: notifications, tasks, direct messages and the commons, ticketed asks, the preference learner, files and documents.

The repository is short-lived by design. The work runs in the five phases under the castle: a survey of the three engines' headless behavior (done); a single-persona kernel with the AGY adapter, specified here and built here under `src/uhw_kernel/`; then fleet and crew, a second adapter for Claude Code, and last, parity with AH4L and its excision. Once the Phase 1 acceptance tests (Kernel-1 to Kernel-8) pass, the package relocates to `src/lupin_kernel/` in [deepily/lupin](https://github.com/deepily/lupin), and every later phase is written there. From then on this repository is no longer where the kernel is developed; what it keeps is the record of how the design was reached, one ruled decision at a time.

## Architecture

The diagram is narrower than the picture above: it shows the v0.0.1 prototype wrapper in `src/`, a single-persona loop whose adapters and frame handling the kernel's engine layer reuses.

```mermaid
flowchart TB
    inbox["Utterance inbox"] --> loop["run_persona loop"]
    loop --> speaker["Speaker"]
    loop --> session["Session<br/>one warm process per conversation"]
    session --> store["PersonaStore"]
    session --> cc["ClaudeCode adapter"]
    session --> jf["JetskiFamily adapter"]
    cc <--> claude["claude"]
    jf <--> jet["jetski or agy"]
```

Adapters translate each engine's protocol into one normalized event stream, so nothing above the adapter is engine-specific. Adding an engine means writing one adapter class.

## Status

**Prototype (v0.0.1).** The wrapper passes its test script against a mock engine that replays captured frames. It has not yet been run end to end against a real engine, and the Claude Code interrupt path is unverified.

**Design.** The Lupin kernel is being specified one register item at a time. As of 2026-11-11: decisions D1 to D68 ruled, Phase 0 captures complete, Phase 1 specified (acceptance tests Kernel-1 to Kernel-8), no kernel code written yet. This README does not track progress; [`src/rnd/v0.0.1/00-status.md`](src/rnd/v0.0.1/00-status.md) does. The one exception is the countdown below.

## Where we are: what remains

What stands between today and the end of Phase 1, and after it, by milestone, in the order of work. Refreshed by script at the close of every session, after the status page is written. Planning for the kernel's first eight gates (Kernel-1 to Kernel-8) is done and all eight are built; the countdown that stood here until 2026-12-17 reached 0 of 175 rows.

<!-- tracker:begin (written by src/captures/remaining_work_tracker.py --readme; do not edit by hand) -->

**Phase 1: 27 rows open** (the vetting stage 7, the PiP port 11, the proof workload 0, the relocation 9), and 0 owed now. On the whole page, every later phase included: 157 open, 291 struck; the struck rows carry no milestone, so no count of them is Phase 1's alone. Whatever is wholly done is one line; what is listed is still owed. The rows are those of "Outstanding actions" in `src/rnd/v0.0.1/00-status.md`; the builder's own rows are in its task store, and each build stage's line below is copied from its log (read to its entry of 2027-01-01 02:30).

- **Done** · Phase 1 · planning and the build of Kernel-1 to Kernel-8 (build phases 1 to 6), and the kernel's side of the trust gate's contract (stage 7)

- **No row open** · Owed now: someone is waiting: an answer, a click or a reading owed today, whatever milestone it falls under

### Phase 1 · the vetting stage's stop (build phase 7)

Closed by: Vetting-1 to Vetting-9 green; Rick's stop. **7 open.**

- **The build:** all six sections built; the real engine's trial passed on its third run (offered commit `809ca99`; her figures). **Rick passed the stop, by voice to the builder, 2026-12-21 at about 18:12; her rows are closed** (her entry of 18:20). Left: the smoke after the switch to `vet`, which waits on lupin's implementer writing the `vet` line for the test VM and on Rick saying it is written; planning's own reading (row 419) and her three items (row 430). **The mini project of the two small gate changes (rows 424 and 425) is built and reviewed (her entry of 20:00: `9ee86a0` and `4c8bc27`; 21 met, 0 deviated; 3824 tests pass, 1 fails for a change of the trust gate's reader; her figures) **and checked by planning on 2026-12-30: as ruled, rows 424 and 425 struck**. **The failing test is rewritten as three and merged (her entry of 2026-12-30 12:22: `2dc0978`; the unit tier 3836 passed, 0 failed; her figures); row 434 struck.** She starts no trial of AGY 1.6.6 without Rick's word (row 436). **Her entry of 13:40: the install script's three checks are built and reviewed (`81e9d31`; row 439, item 2), the contract's revision 5 is in the kernel's records (`0e98a67`), the unit tier 3851 passed, 0 failed (her figures). The kernel's AGY sign-in reads lapsed under the service on AGY 1.6.6; Rick ruled the repair on 2026-12-30 (row 441: AGY's own token-storage variable, to the usage read and every engine), and it is not built.** The boxed test VM tier waits on it. **Her entry of 16:15: nothing built; she measured that a link left at the render's temporary name, or at `.agents`, lets a persona take over the gate's hook file (row 442)** **Her entry of 2026-12-31 12:32, by its heading: the forced vetting trial of AGY 1.6.7 passes (not read or checked by planning, row 448).**.
- [ ] **55** · the kernel's builder · Build the vetting turn's tool question and `compare_vetting_reply` into the vetting run, storing `not_delivered` with the version's entry and leaving …
- [ ] **419** · a UHW session · Planning reads Sections AA, AB and AC of the vetting stage as they are merged, and checks the offer at the stop: the reviewer's as-built records, the …
- [ ] **421** · the kernel's builder · The builder installs and starts the kernel service on the test VM from `97779fe`, runs the real-engine trial of the vetting stage (Section AC, `lupin …
- [ ] **422** · the kernel's builder; planning reads it with row 419 · The builder builds Rick's two rulings on the trial the box stopped, then runs the real-engine trial again: (1) the kernel runs `git init` in a …
- [ ] **423** · a UHW session; Rick if the operator's file is the one to ren · Say which name the chief of staff's manifest has. The kernel looks for `~/.lupin/manifests/chief_of_staff.yaml` and the operator's file on the test …
- [ ] **430** · a UHW session; Rick if (2) turns out to be something he woul · Answer the builder's three items from the trial's third run (her entry of 2026-12-21 16:55, "Owed to planning"): (1) whether planning wants from her …
- [ ] **436** · Rick for the word; a UHW session for the acceptance · Say what the vetting smoke does now that AGY on the test VM is 1.6.6. The builder, 2026-12-30, 11:48, read by her: `agy --version` answers 1.6.6 (the …

### Phase 1 · the PiP port's stop (build phase 8)

Closed by: its plan broken down, reviewed and built; the tests its plan names; Rick's stop. **11 open.**

- **The build:** **the plan was submitted on Rick's word (2026-12-21, 18:43) and its cascaded review is done but for one answer of Rick's** (her entry of 20:20: Sections AK to AP, about 140 findings, 2 foundational; the reviewed plan is `src/rnd/v0.0.1/plans/reviews/stage-8/2026.12.21-plan-stage-8-the-pip-port-reviewed.md`). Nothing is built. **Rick answered the held-message question by voice at about 21:00 (her entry of 21:10): no text in the log and no separate store, the notification system already holding it; his reason covers four kinds of message and not an operator's send or a kernel block, which planning brought back to him.** **Rick ruled it on 2026-12-30: the waiting messages are not kept and one card says which were lost; planning's answers to the review's questions are given (row 435).** Before the build: Rick's approval of the six section rows **Her entry of 2026-12-30 17:25: Rick said yes to the import at about 17:14; the plan's 11 rows are in her store and wait for his approval.** **From her entries of 2026-12-31 and 2027-01-01, read by planning by their headings only but for the newest two: Sections AK and AL and the first part of AM are built and reviewed and not merged; row 442's build and the repair of the leak are merged; the kernel's half of the machine-wide hook file is merged (00:10). The merge of the three parts waits for the builder's clone of PiP (row 428, Rick's run) and then for the skills list and its templates; her questions (12) to (62) wait for planning (row 448).** **Her entry of 2027-01-01 02:30, read in full: the hook file is made with one name from the start (merged `320de01`; the unit tier 4,007 passed, none failed, her figures); both halves of the box's change are live since 06:36 (`a2d00ff`); the reuse lookups of 518 older functions are not begun; the skills list is drafted, 22 skills in four groups, not built.**.
- [ ] **329** · the builder's persona (files the ticket), then the keeper of · The generic cascaded review is amended so that every review writes the line for each new thing (`REUSE-OUTCOME`), in the first round, with the tools' …
- [ ] **362** · a trust-gate session; the kernel session then names it in th · A trust-gate session takes up the kernel's handoff of the thirteen things its Phase 1 build does not hold (twelve classes of the tool approvals table …
- [ ] **420** · a UHW session; the builder for her advice; Rick for what mee · Write out the plan of build phase 8 (stage 8, the convention-kit port) from its outline, and submit it to the cascaded review. The outline stands on …
- [ ] **427** · lupin's implementer on the development server, on Rick's wor · Commit `.lupin/project.yaml` to lupin and deploy it to the test VM. Four lines: `prefix: "[LUPIN]"`, `history_file: history.md`, `todo_file: …
- [ ] **428** · a UHW session for the script and the loader; Rick for the re · Make the builder's clone of planning-is-prompting on the test VM, and give the loader its line. A planning script that makes and checks the clone and …
- [ ] **429** · a UHW session; Rick for the key · Write the narrative of the voice tool server's start for kernel personas, and put its decisions: the role's tools, the gating of each call, the key …
- [ ] **435** · a UHW session; Rick for the held message, for what meets a t · Read the review of the PiP port's plan and answer what it asks. The builder's entry of 2026-12-21 20:20: Sections AK to AP reviewed, about 140 …
- [ ] **438** · a UHW session writes the step; Rick runs it · Write the RUNBOOK step that re-creates, or moves, each persona's worktree cut before lupin's `.lupin/project.yaml` was committed. Planning decided on …
- [ ] **445** · a UHW session, with the PiP port's rendering · Say how a settings file the kernel renders inside a folder the engine may write (`.claude/settings*.json`) is held. The box holds a rendered place …
- [ ] **446** · a UHW session · Change the builder's loader's two words. `03-builder-loader.md` still says "convention-kit port" and "convention kit", once each; Rick's word of …
- [ ] **448** · a UHW session; Rick for whatever of (b) meets a test · Carry in the builder's log from 2026-12-30 23:55 to 2027-01-01 00:10, seventeen entries, and answer what it asks. Read by their headings only on …

- **No row open** · Phase 1 · the proof workload: one AGY persona by voice for one working day on the test VM, no terminal attached

### Phase 1 · the relocation into lupin, which closes Phase 1

Closed by: Kernel-1 to Kernel-8 green again, run from lupin. **9 open.**

- **The build:** not broken down; worked under lupin's own instructions, after the stop of build phase 8.
- [ ] **89** · the Phase 1 builder · List what `lupin_compat.py` stands for when Kernel-8 passes, and say which of those behaviours need a lupin change before an import can replace them …
- [ ] **126** · Rick, with the builder · Prove that the test VM's GitHub credential may write to lupin's repository: the first push of the kernel branch from `/mnt/lupin-data/lupin-kernel` …
- [ ] **127** · Rick, then lupin's implementer · Give lupin's hooks on the test VM an interpreter of Python 3.12 or newer: under the host's 3.10.12 the push gate refuses lupin's own head …
- [ ] **128** · lupin's implementer on the development server, then Rick · Write the overlay change in lupin and deploy it: each of the test server's 20 relative mounts in `docker-compose.vm-test-overlay.yml` as …
- [ ] **130** · a UHW session, then Rick · Write `src/captures/t19_lupin_kernel_clone_setup.sh`, as the builder's clone has one: it makes `/mnt/lupin-data/lupin-kernel` (a full clone from …
- [ ] **131** · Rick · Confirm or rule the details the amendment of 2026-11-23 set without a click: which branch is "the working branch" (highest version, then latest date, …
- [ ] **184** · lupin's implementer (the door), then the kernel's builder (t · Send `payload.engine` (`{ name, version, model }`) on the kernel's posts from the day Lupin's door takes it: `/api/notify` has no `payload` parameter …
- [ ] **385** · the builder, from a note over the bridge · The builder repairs the mark of a turn cut with no drain left: with `kernel stop drain seconds` at 0, a busy engine that is cut reads …
- [ ] **398** · a UHW session, when Phase 1's exit is written · Three things of the turn-end policy are not built in Phase 1 and belong to Phase 2's first stage: the manifest's overrides, the `goal_line` override …

- **No row open** · The handoff to the AGY implementer (gate G1.5): Convention-1 to Convention-9: an AGY implementer follows PiP on one kernel task

### Phase 2 · the fleet, the crew layer and the Move clock

Closed by: the Move inventory run. **38 open.**

- [ ] **1** · Rick · Run the T36 identity inventory on the development server (production key count, cost of one key check, `ptrace_scope`, the account's privilege, the …
- [ ] **3** · lupin's implementer · Declare `cryptography` in lupin's `pyproject.toml` (it ships today only through another package)
- [ ] **4** · lupin's implementer · List, for each route on the eight routers, the parameters that carry a sender, creator or actor, so `require_kernel_grant` collects them all
- [ ] **7** · Rick · Confirm or rule the details D70's spec set without a click: one gate approval backs up to 256 grants for up to 900 seconds; 5 seconds of clock skew; …
- [ ] **8** · Rick · Run the T35 persona-name inventory on the development server
- [ ] **12** · Rick · Run the T19 switch-over inventory on both hosts (only a laptop-clone reading is in)
- [ ] **14** · Rick · Run C18 (tool approval) on all three engines, once per D44 model, after row 13
- [ ] **18** · Rick · Check Unix-socket forwarding through IAP once, from the work laptop
- [ ] **19** · Rick · Confirm that no seat has received a DM grade since 08-19: `grep -rl 'grade for DM' ~/.claude/projects/` on the development server
- [ ] **23** · Rick · Say whether any standing persona runs in a crew role today
- [ ] **24** · Rick, then lupin · `Arnold` has four configuration keys and no pool entry: delete them or lowercase them
- [ ] **30** · lupin's implementer · `doc_lint/sweep_lock.py:159` compares a persona name raw
- [ ] **31** · lupin's implementer · Check whether any screen prints `sender_persona` straight from the row
- [ ] **33** · the kernel's builder · One build-time check that the tool server hashes a call's arguments exactly as the hook saw them; D59's gate claims and D70's grants both find the …
- [ ] **36** · the crew layer · A manager's interrupt tool
- [ ] **37** · a UHW session, after the console exists · Relay a sign-in link to the laptop console
- [ ] **42** · lupin's implementer · Add the key renames to D69's (canonical persona name) lupin change: the 65 `cc session voice persona …` keys and `cc session worker default voice …
- [ ] **43** · lupin's implementer · The other lupin changes of D71, each at its clock: the listener helper accepting both names (Move); `/api/commons/broadcast` and the ratchet check …
- [ ] **44** · a UHW session · Teach `t35_name_seam_inventory.sh` to read the pool and the per-persona keys under either prefix, so it still works after row 42
- [ ] **67** · lupin's implementer · The lupin changes row 28 ruled, at the Move: `session_file_role( persona_id )` in `cosa/rest/persona_role.py` as the only importer of the old manager …
- [ ] **68** · Rick · Confirm or rule the details the row 28 amendment set without a click: four Keep rows in the inventory script (the three task-store files and the …
- [ ] **72** · a UHW session, then Rick if it is a choice · Say how `PUT /fleet/config` writes `lupin-app.ini`: which block it writes when a key is defined in more than one (51 keys are today), and whether it …
- [ ] **73** · a UHW session, then Rick if it is a choice · Say which stage four acceptance tests run in, where their own spec's word maps to none: Console-4 and Console-5 ("after Kernel-8"; the framework's …
- [ ] **75** · the AGY implementer, in the test VM's lupin checkout on the  · The lupin changes row 66 ruled. At the Move: the four path functions into `cosa/utils/fleet_base_dir.py`, thirteen files re-pointed; the task store's …
- [ ] **77** · Rick, one click each · Confirm or rule the details the row 66 amendment set without a click: twenty-eight Keep rows in the inventory script; the roster reader's name …
- [ ] **78** · a UHW session · Establish two facts three of row 66's rulings rest on and no document shows: that the kernel roster's row carries every field the eight session-file …
- [ ] **80** · the AGY implementer, in the test VM's lupin checkout on the  · The lupin changes row 76 ruled. At the Move: `lupin_mcp/fleet_cap_ini_io.py` renamed `cosa/utils/configuration_line_editor.py`, …
- [ ] **81** · Rick · Confirm or rule the details the row 76 amendment set without a click: the module names `cosa/utils/configuration_line_editor.py` and …
- [ ] **82** · a UHW session, then Rick if it is a choice · Say whether the `request_persona` tool (a mid-life voice swap, the last use of the service login besides the check at start) survives the …
- [ ] **171** · Rick · Run `python3 src/captures/t11_mode_fallback_probe.py agy` on the development server, as the account the engines run under, and commit its output …
- [ ] **180** · a UHW session, then Rick if it is a choice · Say what the kernel's roster tells Lupin about the owner, so that Lupin shows a human only their own personas: the stable-id spec's table carries …
- [ ] **185** · a UHW session, then Rick · Bring `cc-listener` under the engine-neutral naming (D71) wherever it still names a Claude Code thing: Rick's note of 2026-12-01, to act on later. …
- [ ] **255** · a UHW session, then Rick · Say who gives a kernel persona its voice name at a spawn outside the tests, and in which phase. `POST /personas` takes one and the tests give `test …
- [ ] **295** · a UHW session, then Rick · Give the stop's wait for a job's run a bound, when a job first becomes a subprocess that can run long (`tree.sweep`, lupin's worktree reaper, after …
- [ ] **296** · the builder or the implementer, then a UHW session · Remove the strict expected failure from Inbox-4's test VM test (`tests/test_inbox_across_a_kill_testvm.py`, the redelivery after a kernel killed at …
- [ ] **318** · a UHW session, at the draft of the stage that proves the cat · Settle what the kernel does after a ledger rebuild that finds no receipt of any direct message: it starts from "now", as on a first run, so a message …
- [ ] **369** · a UHW session, then Rick · Word the `model switched` line with the fallback model's own plan, in the form of a line that opens a persona's own turn
- [ ] **412** · a UHW session, then Rick · Design how a worker reads Lupin's database for ad hoc or analytical work, once ticketing is set up in Phase 2 (Rick, 2026-12-17, 12:45). The gate …

### Phase 3 · the Claude adapter

Closed by: Kernel-1 to Kernel-8 on Claude. **7 open.**

- [ ] **38** · Phase 3 · The Claude adapter's usage meter and error table
- [ ] **47** · the Claude adapter's builder · Teach `src/captures/c14_mcp_wait.py` the third engine (`claude`) and write Timeout-1 on it: the environment read, the 200-second hang cut at 180, the …
- [ ] **49** · a UHW session, then Rick · Claude `auto` mode against the gate: the same task set under skipped permissions and under `auto`, the classifier's blocks counted against the gate's …
- [ ] **90** · a UHW session, then Rick · Name the Claude persona that tests or reviews the Claude adapter in Phase 3: its role, its model (D44, default model per role) and what it is asked, …
- [ ] **98** · a UHW session, then Rick · Decide Claude's notebook tool (`NotebookEdit`) with the Claude adapter's tool table: which roles have it, if any. The role table's notebook row is …
- [ ] **103** · the Claude adapter's builder · Report, from the first headless Claude Code run under the kernel on the test VM, whether anything constrains Claude adapter testing there: D32's …
- [ ] **172** · a UHW session, then Rick · Say whether the Claude adapter checks the permission word of Claude Code's opening frame as the kernel checks AGY's: by the vendor's documented shape …

### Phase 4 and the switch-over

Closed by: the shadow on the development server, parity, the week, the soak. **9 open.**

- [ ] **11** · Rick · Run the T31 dry run (self-test, then a roster snapshot) on both hosts
- [ ] **40** · Rick · Run the T38 naming inventory on the development server, and grep each host's environment files and compose overrides for engine-named variables the …
- [ ] **64** · Rick, with T39 · Rule whether the startup invariant's test for a privileged persona account (passwordless `sudo`, or membership of `docker`; D50 as amended, T16 spec …
- [ ] **134** · Rick · On the development server run the engine-account inventory (`t22_engine_account_inventory.sh`), the meter's shape (`t22_meter_shape.sh`) and the …
- [ ] **148** · a UHW session, then Rick · Say which block each kernel on the development server runs under (the fleet's kernel beside the production Lupin; a test kernel against that host's …
- [ ] **205** · Rick (host run), with the builder's test · Run Capacity-6's negative control where it can pass: on the development server, which has 4 GiB of swap, the same allocator under a cap with no swap …
- [ ] **244** · Rick (host run), or a session on his word · Make the engines' accounts in Lupin wherever else the kernel runs personas, and again on the test VM after any rebuild of the test server's database: …
- [ ] **313** · a UHW session; then the kernel's builder, if a probe follows · Find out how a hook "required by the organization" is registered on the engine, the one registration the vendor's document says fails closed (a …
- [ ] **386** · a UHW session, then Rick · Rule how the acknowledgement's time is compared: it is written in local time with its offset, as Rick ruled for every time, and Lupin's …

### The Delete

Closed by: one commit after the soak. **4 open.**

- [ ] **69** · a UHW session, with row 66 · Classify the 19 files that are not Python (shell scripts, unit files, configuration) and name the hooks tree; the survivors script reads Python …
- [ ] **79** · Rick · Say whether `scripts/sweep_persona_slug_canonicalization.py` has run on every host, or is no longer needed; row 66 deletes it at the Delete
- [ ] **83** · a UHW session · `lupin_mcp/memento_merge_claim.py` is imported only by `reap_memento.py`, which the list deletes: give it a Delete row or name its caller; and look …
- [ ] **84** · the Phase 1 Claude session that ports the kit, or a UHW sess · Find the skills and doctrine that name `self_respin` and re-word them to `respin_request`, with the convention kit (D51, convention parity)

- **No row open** · Beside · the trust gate: a host set to `observe`: the trust gate's own root, `src/rnd/v0.0.1/trust-gate/00-status.md`; the kernel's rows that stand before it

### Beside · the trust gate: a host set to `acts`

Closed by: the trust gate's own root; the kernel's rows that stand before it. **3 open.**

- [ ] **408** · a trust-gate session · A trust-gate session reads the kernel's handoff of 2026-12-17: its act reader gives no act for a bare redirection (`>> ~/.bashrc`); the kernel now …
- [ ] **411** · a trust-gate session · A trust-gate session reads the kernel's handoff on the corpus test: `known` is asked on fourteen good cases (seven for `direct_call`, seven for …
- [ ] **433** · a UHW session, then the kernel's builder; Rick for what meet · Plan the snapshot before a discard, and hand it to the builder. Rick ruled in the trust gate's root (2026-12-21, 17:38) that six git acts that …

### Beside · the trust gate: the box switched on

Closed by: the trust gate's own root; the kernel's rows that stand before it. **3 open.**

- [ ] **442** · a UHW session; Rick for the row's approval and for what meet · Read the trust gate's two handoffs of 2026-12-30 on the file rule and the hook file, and answer the builder on the kernel's side of it. …
- [ ] **444** · a UHW session reads and writes the page; Rick rules · Say whether the kernel can notice a turn in which the engine made tool calls and the gate recorded none, and what it does then. Asked twice by the …
- [ ] **447** · a UHW session reads `launch.build_mandates` and writes the p · Answer the builder's four questions before row 442 merges (her entry of 2026-12-30 17:40, "Owed to planning"; her message of 17:30). (1) to (3): a …

- **66 rows** · No milestone (tickets, host chores, standing rules and questions that hold nothing up): 2, 5, 6, 15, 29, 52, 56, 58, 62, 70, 74, 105, 109, 112, 113, 115, 119, 120, 123, 132, 135, 139, 140, 143, 144, 152, 192, 193, 218, 231, 232, 236, 243, 254, 256, 265, 275, 283, 286, 289, 300, 314, 321, 326, 327, 330, 336, 345, 348, 351, 353, 354, 358, 359, 364, 368, 374, 380, 381, 383, 390, 393, 395, 402, 405, 443

- **No row open** · To be struck once checked: done or overtaken by the record's own account; planning checks each before striking it

<!-- tracker:end -->

## Start here

For a person or a Claude Code session picking up the design work, in this order:

1. [`CLAUDE.md`](CLAUDE.md) and [`AGENTS.md`](AGENTS.md): the loaders for the ruling protocol, so every Claude Code or Antigravity (AGY) session opened in this repo loads it at start.
2. [`src/rnd/v0.0.1/02-ruling-protocol.md`](src/rnd/v0.0.1/02-ruling-protocol.md): **the ruling protocol.** How a register item goes from open to ruled: grounding in the record and the code, the narrative, the one-decision-at-a-time walk-through, recording the ruling, the session close, and the house style rules.
3. [`src/rnd/v0.0.1/00-status.md`](src/rnd/v0.0.1/00-status.md): where the work stands and the next three items. Read first in every session, update last.
4. [`src/rnd/v0.0.1/01-framework.md`](src/rnd/v0.0.1/01-framework.md): the master design. Read the sections the item names, not the whole file.

## Repository layout

```
unified-headless-wrapper/
├── AGENTS.md                     loader for the ruling protocol, Antigravity (AGY)
├── CLAUDE.md                     loader for the ruling protocol, Claude Code
├── README.md                     this file
├── LICENSE                       Apache License 2.0
├── .gitignore
├── hook.ndjson                   empty; committed with "Add hooks", candidate for removal
├── hook_block.ndjson             empty; committed with "Add hooks", candidate for removal
├── images/                       the README's hero image
└── src/
    ├── lupin_headless.py         the v0.0.1 prototype wrapper
    ├── fake_engine.py            mock engine for the prototype
    ├── test_headless.py          scenario script for the prototype
    ├── captures/                 capture and inventory scripts, RUNBOOK.md, out/
    └── rnd/v0.0.1/               the design record
        ├── 00-status.md          where things stand; read first, update last
        ├── 01-framework.md       master design: decisions, components, register
        ├── 02-ruling-protocol.md how each item is ruled and recorded
        ├── chronicle.md          one narrative entry per session
        ├── narratives/           one cold-readable write-up per item
        ├── specs/                one ruled specification per item, plus foundations
        ├── transcripts/          one transcript per session
        ├── evidence/             analyses of capture rounds
        ├── captures/             the first AGY capture bundle, kept with the record
        ├── kernel-explainer/     shareable explainer page and figures
        └── archive/              superseded documents
```

### The prototype: `src/`

| Path | What it is |
|---|---|
| `src/lupin_headless.py` | The wrapper: engine adapters, `Session`, `PersonaStore`, `Speaker` and the single-persona loop |
| `src/fake_engine.py` | Mock engine reproducing the captured stream-json behavior of both protocol families |
| `src/test_headless.py` | Scenario script that drives the wrapper through the mock |

Phase 1 kernel code will be built in this repo at `src/uhw_kernel/` (decision D45) and move to lupin's `src/lupin_kernel/` once Kernel-1 to Kernel-8 pass (D38).

### Captures: `src/captures/`

Scripts that measure engine behavior or inventory a host before a design depends on it. The current invocation is always the top block of [`RUNBOOK.md`](src/captures/RUNBOOK.md).

| Pattern or file | What it is |
|---|---|
| `cNN_<what>.py` / `.sh` | Capture CNN from framework Section 14 (C1 to C20). These spend engine calls |
| `tNN_<what>.py` / `.sh` | Zero-token host inventory or probe for register item TNN (T08, T19, T22, T25, T31, T32) |
| `run_engine.sh`, `agy_round.sh`, `claude_round.sh`, `jetski_followup.sh`, `capabilities_followup.sh`, `capabilities_round2.sh` | Round drivers: run a set of captures for one engine and write one bundle to paste back |
| `common.sh`, `capture_lib.py` | Shared plumbing sourced or imported by the captures |
| `drive.py` | Sends turns to one stream-json engine process, records every frame, summarizes each turn |
| `facts.py` | Reduces a capture's output folder to `facts.json` and a verdict |
| `probe_hook.py`, `probe_mcp.py` | Hook probe and dependency-free MCP server for C1 to C3 |
| `approval_hook.py`, `approval_mcp.py` | Tool-approval hook and the MCP server that plays the human, for C18 |
| `out/` | Results: `<capture>-<engine>-<timestamp>/` per run and `<item>-<host>-<date>.txt` per inventory |

`src/captures/.gitignore` commits only the readable results (bundles, `verdict.txt`, `facts.json`, `results*.tsv`, `spoken*.txt`, `tool-map.tsv`, `version.txt`). Raw frames, hook and MCP logs, engine stderr and MCP configuration backups stay local because they carry full payloads and tokens.

### The design record: `src/rnd/v0.0.1/`

| Path | What it is |
|---|---|
| `00-status.md` | Phase, open items, the next three, the working rhythm and the session log (newest first). Holds no design |
| `01-framework.md` | The master design, and the one document every facet branches out from. Section 1 decisions log (D-numbers); 2 conclusions from reading the code; 3 to 13 design per component (architecture, core types, engine layer, voice in, voice out, tool gate, turn-end policy, fleet, observability, AH4L coverage, persona bootstrap); 14 captures; 15 build phases and gates; 16 fill-in order; 17 risks; 18 Lupin application changes; 19 platform and operations; 20 TODO register (T-numbers); 21 companion documents |
| `02-ruling-protocol.md` | The ruling protocol (see Start here) |
| `chronicle.md` | The design process as narrative, one entry per session, written at its close: what was asked, read, found, corrected and ruled. A reconstruction; the transcripts are the record |
| `narratives/` | `YYYY.MM.DD-tNN-<slug>.md`: the plain-language write-up of one item, readable cold: problems, options with pros, cons and a recommendation, and the decisions table with the rulings |
| `specs/` | `YYYY.MM.DD-tNN-<slug>-spec.md`: the ruled design of one item, with its reference Python module and tests inlined and its acceptance tests; later items append amendment sections rather than rewrite. The October foundations sit beside them: the AH4L capability inventory, the role table, the ticketed-asks spec, the interfaces figure and the Phase 1 kernel and Jetski-family adapter spec. `t22-reference/` is the T22 reference module from before it was inlined, now redundant |
| `transcripts/` | `YYYY.MM.DD-tNN.md`: one per session, written from inside it at its close. Rick's turns verbatim, the assistant's abridged, tool activity in brackets |
| `evidence/` | Written analyses of the capture rounds: Phase 0 parts A (AGY) and B (Jetski), Jetski C11 to C14, the Claude round, the AGY round, AGY capabilities |
| `captures/2026.10.15-agy/` | The first AGY capture bundle (C1 to C4 and the pyramid results), kept beside the evidence that cites it |
| `kernel-explainer/` | A shareable explainer of the Lupin kernel and its four interfaces: `lupin-kernel.html`, four SVG figures, and `build_svgs.py`, which regenerates the figures from `style.inc` |
| `archive/` | Superseded: the 2026-10-12 prototype design document and build order, and the 2026-10-26 design gap review |

### Names used across the record

| Name | Meaning |
|---|---|
| AH4L | The ad hoc harness for Lupin: today's Claude-only harness, which the kernel retires |
| UHW | This repo, the unified headless wrapper |
| Lupin kernel | The host service UHW is designing: one per host, runs every persona, gates every tool call |
| AGY, Jetski | The two Jetski-family engine binaries; AGY runs on the development server and the test VM, Jetski on the work laptop |
| D-numbers | Decisions, framework Section 1 |
| T-numbers | Register items, framework Section 20; one working session (or more) per item |
| C-numbers | Captures, framework Section 14; the script names carry them |
| Kernel-1, Convention-9, Quota-1 … | Acceptance tests and gates, each prefixed with a word saying what it proves |

The working branch is `wip-v0.0.1-2026.10.15-planning-prep`.

## Usage

Requires Python 3.10+ on a POSIX system, with no third-party packages.

```bash
# Talk to an engine; typing while it speaks is a barge-in
python3 src/lupin_headless.py --engine agy --persona alpha

# Run the mock-engine scenarios
cd src && python3 test_headless.py
```

Options: `--engine claude|jetski|agy`, `--persona <id>`, `--system <prompt>`, `--cwd <dir>`, `--skip-permissions` to auto-approve tools, `--new` to forget the persona's stored session.

## License

Apache License 2.0. See [LICENSE](LICENSE).
