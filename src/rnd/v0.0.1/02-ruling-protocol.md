# UHW · ruling protocol

**As of:** 2026-11-24 (amended after row 63, again after its commit, by row 85, by row 87, by row 96, by row 71, by row 94, by row 104, by row 93, by Rick during row 116, by Rick during row 21, by row 138, by Rick after row 155, by Rick during row 162 by Rick during row 182, by Rick during row 198, twice by Rick on 2026-12-04, before the day's session and after row 199, by Rick on 2026-12-06 after rows 251, 259 and 260, by Rick on 2026-12-08 after row 284, in Section 13 on 2026-12-09, from lupin's guide, by row 257 on 2026-12-10, by Rick's proposal of 2026-12-12, the stage batch, and by Rick the same day on how a document is named to him, and by the trust gate's six rulings of 2026-12-13, in Sections 1 and 5a, and by Rick the same evening on two names, in Section 11, and by Rick later that evening on how a session's planning root is settled at its opening, in Sections 1, 2, 8 and 13, and by Rick on 2026-12-14 on how a batch is put, in Section 5a, and by row 357 on 2026-12-15, on a switch's name in Section 10 and on each root's own inbox mark in Sections 2 and 13, and by Rick on 2026-12-16 on what reaches him, in Sections 5 and 5a, and by row 416 on 2026-12-17, the tracker for what remains, in Sections 2, 7 and 11, and by Rick on 2026-12-21 on the word "kit", in Section 10, and by Rick on 2026-12-30 on which count of rows he is given, in Sections 2 and 7) · **What this is.** How a register item (a T-number in framework Section 20) goes from open to ruled to recorded. Distilled from the sessions of 2026-11-05 to 2026-11-11 (T12 through T22); `chronicle.md` holds their arc, `transcripts/` their record. The root `CLAUDE.md` loads this file into every Claude Code session opened in the repo, and the root `AGENTS.md` into every Antigravity (AGY) session. If a later ruling contradicts this file, the ruling wins and this file is corrected in the same session.

## 1. Where this runs

| Host | Claude | Working copy | Notes |
|---|---|---|---|
| MacBook | Claude Code desktop, through the device bridge | `~/Projects/unified-headless-wrapper` | Folder grants are per chat; `git commit` needs the one-time delete permission for `.git` lock files; the bridge has no GitHub credential, so Rick pushes. Read-only clones: `~/Projects/lupin`, `~/Projects/planning-is-prompting` |
| Test VM `lupin-host-test` | Claude Code on Fable | `/mnt/lupin-data/unified-headless-wrapper` | Native shell: no grants, no bridge, **no Claude Docs**. The Fable allocation is small, so Section 9 binds. Read-only: `/mnt/lupin-data/lupin` (a git checkout) and `/mnt/lupin-data/planning-is-prompting` (a deployed copy with no `.git`, so it has no HEAD to cite) (Rick, 11-15) |
| Test VM `lupin-host-test` | Antigravity (AGY) on Fable, the working engine from 2026-11-15 | the same checkout and read-only paths | As the row above. AGY does not read `CLAUDE.md`; the root `AGENTS.md` loads this file instead. `ask_question` stands in for `AskUserQuestion` |
| Test VM `lupin-host-test` | the Phase 1 builder: Claude Code under AH4L, **not a planning session** | `/mnt/lupin-data/unified-headless-wrapper-builder` | A second clone of the one branch, made and checked by `src/captures/t19_builder_clone_setup.sh`. The root `CLAUDE.md` and `AGENTS.md` are left out of its tree by sparse checkout; its loader is `03-builder-loader.md`, through an untracked `CLAUDE.local.md`. It writes `src/uhw_kernel/` and `tests/` only, and reports in `src/uhw_kernel/BUILD.md`. No planning session opens there (Rick, 2026-11-17, row 87) |
| Test VM `lupin-host-test` | the trust-gate builder: Claude Code under AH4L, **not a planning session** | `/mnt/lupin-data/unified-headless-wrapper-trust-gate-builder` | A third clone of the one branch, made and checked by `src/captures/t19_builder_clone_setup.sh --trust-gate`: a sparse checkout of `src/uhw_trust_gate/`, which it writes, and of `src/rnd/v0.0.1/trust-gate/`, which it only reads. Its loader is `04-trust-gate-builder-loader.md`, a draft until it is ruled into force (trust-gate row 3), through an untracked `CLAUDE.local.md`. It writes `src/uhw_trust_gate/` only, and reports in `src/uhw_trust_gate/BUILD.md`. Made 2026-12-13 at `9e048a5` by a planning session on Rick's word; its check passes, sixteen lines (trust-gate row 2). No planning session opens there (the trust gate's builder, TG-Decision-3, 2026-12-13) |
| Development server `dual-rtx-4090s` | — | `/mnt/DATA01/include/www.deepily.ai/projects/unified-headless-wrapper` | Beside the lupin checkout; scripts importing `cosa` run from lupin's `.venv`. Lupin is written here only until the relocation (the kernel package's move into lupin, which closes Phase 1); from then it is also written in the test VM's lupin checkout, on the dedicated branch (Rick, 2026-11-17, row 85) |

The planning root is the folder whose `00-status.md` the session opened: `src/rnd/v0.0.1/` for the kernel, `src/rnd/v0.0.1/trust-gate/` for the trust gate (the trust gate's own planning root, TG-Decision-1, 2026-12-13). A session reads and writes only its own root's status page, register, rows and chronicle; a ruling that touches both is recorded in both, each pointing to the other.

**Files that belong to neither root have one writer, the kernel session** (Rick, 2026-12-13, night). They are this protocol, the framework, the two root loaders (`CLAUDE.md`, `AGENTS.md`), the kernel builder's loader, the root `README.md` and every script already under `src/captures/`. A trust-gate session does not edit them: it writes what it needs changed as a handoff under `handoffs/`, whose first line opens `Kernel:`, and a kernel session makes the edit, as the committee did for the laptop's handoff of 2026-12-13. A trust-gate session may add new files of its own outside its folder where a convention puts them there: a script under `src/captures/` named `tg_…`, its own top block in `src/captures/RUNBOOK.md` (Section 6, step 5; it changes no other block), and such a handoff. The trust-gate builder's loader, `04-trust-gate-builder-loader.md`, is the trust gate's own file though it stands beside the kernel's, and a trust-gate session writes it.

Lupin is read, never written, from any UHW planning session. The Phase 1 builder and the implementer are not planning sessions: they work in their own clone under their own loader (`03-builder-loader.md`, which planning owns and changes only by ruling), not under this protocol, and write lupin on the test VM from the relocation on (Rick, 2026-11-17, row 85).

## 2. Opening

**The planning root is settled first, before any status page is read** (Rick, 2026-12-13, late evening). There are two, and each has one word:

| Rick says or picks | Planning root | Status page |
|---|---|---|
| **Kernel** ("Colonel" in dictation, Section 11) | `src/rnd/v0.0.1/` | `src/rnd/v0.0.1/00-status.md` |
| **Trust gate** | `src/rnd/v0.0.1/trust-gate/` | `src/rnd/v0.0.1/trust-gate/00-status.md` |

- A first message that opens with the word settles it and nothing is asked: `Kernel`, `Kernel: row 344`, `Trust gate`, `Trust gate: the reader contract`.
- So does a first message that is a kernel item's bare title (a row number of the kernel's "Outstanding actions", or a D, T or C key: the kernel's), a trust-gate key (`TG-…`) or "trust-gate row N" (the trust gate's), or a handoff whose first line states its root (Section 8).
- **Any other first message is answered with one question and nothing else,** `ask_question` with the two choices, Kernel and Trust gate, before any file but this one is read. The session does not guess from the message's subject.
- The session then reads that root's status page and runs the steps below for that root alone (Section 1). It says which root it opened in the first line of its opening report.
- Steps 8 and 9 below, and the tracker of Section 7, are the kernel's; a trust-gate session runs those its own status page names.

**The title alone opens a session.** A first message that is only an item's title ("T38, engine-neutral naming") means: run this protocol for that item, every step, in order. Rick need not restate any of it. (Ruled 2026-11-15, after the T36 session ran ahead of instructions that arrived late.)

1. One chat per item, titled after it: "T35, canonical persona name".
2. Rick names the item, normally one of the next three on `00-status.md`.
3. If he asks for progress first, compute it from the live repo (status page, framework Sections 16 and 20), never from memory, on the scale in use since 2026-11-08: share of what is needed to begin the kernel, share of what Phase 1 needs, share of the register. Flag any inconsistency found while counting. **A count of open rows given to Rick is Phase 1's** (the tracker's first line: the vetting stage, the PiP port, the proof workload and the relocation); the whole page's count is never given as the headline, and is named as the whole page's when it is given at all (Rick, 2026-12-30: "I'm really only interested in phase one").
4. Read `00-status.md`. Run `git pull --rebase` (the builder writes the same branch; row 87), then `git status -sb` and `git log --oneline -3`; note the HEAD of this repo and of lupin, because the chronicle cites both.
5. When resuming from a handoff (Section 8), read it and the files it names, and do not redo research it marks done.
6. **Read the usage meter once, before any other work,** at zero tokens (under Antigravity: `agy -p "/usage" --output-format json`), and state the starting figure for the model group the session draws on. Read it once more at the close; both figures go in the session log line.
7. Read the "Outstanding actions" table in `00-status.md` for rows the item touches or closes.
8. Once `src/uhw_kernel/BUILD.md` exists, read its entries newer than the status page's last session: the builder never edits the status page, so what it finished and what it asks of planning is carried into the "Outstanding actions" table by this session, at its close (Rick, 2026-11-17, row 87). The builder's other owed work is in the task store, not in the log (Rick, 2026-11-21, row 93). **Each reading those entries list under "Readings for the stage batch" is screened and copied into the current stage's batch file at this step** (Section 5a); one that touches the protected list, or changes what its ruling means, becomes a row instead, and the builder's persona is told at once over the bridge (Rick, 2026-12-12). **The tracker's line for each build milestone is copied from those entries at this step:** `BUILD_LINES` and `BUILD_LOG_READ_TO` in `src/captures/remaining_work_tracker.py`, since the builder's rows are in its task store and not on the status page (Rick, 2026-12-17, row 416).
9. Run `src/captures/t19_builder_clone_setup.sh --check /mnt/lupin-data/unified-headless-wrapper-builder` (zero tokens, fifteen lines; the last, added 2026-12-13, fails a commit outside the clone's write path). A line that fails is a clone that has drifted; it is reported to Rick before any other work (Rick, 2026-11-19, row 94).
10. **Under Antigravity, see that the inbox listener is running, then read the inbox** (zero tokens; Section 13). `pgrep -af '^\S*python\S* (-u )?-m lupin_cli\.agy_inbox\.listener'` prints exactly one line. None: start it with Section 13's command and say so in the opening report, since whatever the builder's persona sent while it was down is lost. Two or more: report it before stopping either, since each writes every message. Then run Section 13's reader, and carry what it prints into the session as step 8 carries `BUILD.md` (Rick, 2026-12-04). **Each planning root reads with a mark file of its own** (Section 13), so neither hides a message from the other; each sees both builders' messages and passes over the other root's by sender (Rick, 2026-12-15, row 357, which rules the first fault of kernel row 354; from 2026-12-13 until then a trust-gate session read with `--peek`).

## 3. Grounding

- Read the framework sections named in the item's Section 20 row, every marker (`grep -n 'TODO(Tnn)' src/rnd/v0.0.1/01-framework.md src/rnd/v0.0.1/specs/*.md`), and the specs it touches. Read by section (`grep -n '^## '`, then `sed -n 'a,bp'`), never the whole framework (about 235 KB).
- Read the lupin code the design replaces or depends on. Claims about current behavior cite a file and line, never recall or a cached summary.
- Before restating an earlier ruling, read its Section 1 row and restate only what it says. (T20: D50, credential exposure, was overstated and had to be corrected.)
- **Public record before tokens.** Before any capture that spends context or model calls, search vendor documentation, issue trackers and forums; spend tokens only on what the record cannot answer. (Ruled during T23.)
- Facts only a host holds go into a zero-token script, `src/captures/tNN_<what>.sh`, with a new top block in `src/captures/RUNBOOK.md`. From the laptop, a question about the test VM goes to the persona on the development server that manages it, as a message drafted for Rick to paste verbatim.
- Before opening a register item, check whether an existing one already covers the scope; merge the new scope into it and say so.
- **Check the narrative's counts by script before the walk-through.** Any number the narrative states about a host or a checkout (entries, files, lines) is produced or confirmed by the item's zero-token script before the first question is put, so a correction cannot arrive after the rulings. (T35: the inventory corrected nine to seven, and found a second store, only after seven rulings.)
- **A plan submitted to the cascaded review relies on the review's own code-reuse lookup,** run by its first reviewer for every section. The head of the plan says that the line for each new thing is owed from the review's author in the first round, from the plan's "Reuse" lines; planning writes none itself, having no access to the reuse tools (Rick, 2026-12-10, row 257).

## 4. The narrative

`src/rnd/v0.0.1/narratives/YYYY.MM.DD-tNN-<slug>.md`, written before any ruling, readable cold by Rick's manager. The shape (as in T22):

```markdown
# <Item named in words> (Tnn)
## Why this matters                what depends on these questions, and what a wrong answer costs
## In brief
## Where the record stands        what code, docs and research show today, with sources
## Problems and options
### 1. <problem stated in words>  the problem; options, each with pros and cons; a recommendation
## What follows without a decision
## Decisions requested and ruled
| # | Decision | Recommendation | Ruling (YYYY-MM-DD) |
## Glossary                        names to register keys, when keys appear at all
```

**The narrative opens with why it matters** (Rick, 2026-11-29, during row 162): one paragraph, before "In brief", saying what in the running system depends on this series of questions, who would ever see the difference, what an answer buys and what a wrong one costs. It states the stakes at their true size; when they are small it says so in its first sentence. "In brief" then says what was found and what is recommended, and does not repeat it.

Plain language, few acronyms, decisions named in words. A register key appears only in the glossary; everywhere else the ruling or the item is named in words (Section 10; Rick, 2026-12-01, during row 182). On the laptop the narrative is also drafted as a Claude doc and linked; on the test VM the markdown file is the only copy, so give Rick its path, as Section 10 says a document is named.

## 5. The walk-through

- **Stop after the page.** Give Rick the one page of Section 5a, and the narrative's path, whose reading is optional (Rick, 2026-12-16), and end the turn. No question is put until he says he has read the page; what he says on reading it may change the options.
- `AskUserQuestion`, **one decision per question, asked one after another.** Never several decisions in one question, never a list of questions in a message.
- Each question stands alone: the problem in a sentence, the options, the recommended option first and labelled "(Recommended)", pros and cons in the option descriptions.
- Write each ruling into the narrative's table as it comes.
- When Rick questions an option, answer and explain before asking again; when his correction changes the design, re-present every decision it touches.
- Findings that surface after the walk-through (while recording, or from a host check) are routed by the stage batch rule (Section 5a): one that touches the protected list, changes what its ruling means, or is a contradiction or an error in the record gets its own one-click ruling before the commit; one that is only a small value goes to the stage batch. When unsure, ask (Rick, 2026-12-12).
- Silence is not a ruling.

## 5a. The stage batch

Ruled 2026-12-12, twelve decisions for twelve as recommended, on Rick's proposal, `proposals/2026.12.12-proposal-confirm-second-order-details-in-one-batch-per-stage.md`, which holds the options, the reasons and the measures.

**Amended 2026-12-16: Rick reads only what his answer could change** (Rick, accepting planning's proposal as proposed, `proposals/2026.12.16-proposal-rick-reads-only-what-his-answer-could-change.md`, after he read a narrative of over a hundred details line by line and accepted every recommendation: "This is killing me too much detail"). **The principle: Rick's attention is spent only where his answer could plausibly differ from planning's, or where a wrong answer is costly to undo. Everything else is decided by planning, logged, and reversible.** Where Sections 2, 5 and 7 name the stage batch rule or its two tests, they mean the tests below; a stage's batch file is from now on its decision log.

- **Protected list.** The tool gate's rules and decisions; the signed grants; credentials and key files; any destructive or irreversible act. A detail that touches the list, or might, is put individually, as Section 5 says.
- **For the trust gate, the protected list is drawn as its own ruling states it** (which trust-gate details keep their own click, TG-Decision-6; `trust-gate/01-design.md`, Section 1). Own click: the reader contract; which acts each rule matches and its mode; the refusal texts; what makes an act opaque and what an opaque act does; the box's writable and hidden lists; the promotion bar. Stage batch: entries of the prefix table and of the per-program argument grammar that follow a ruled principle, except an entry that changes which program a rule sees; the test corpus's contents; internal names; log formats. The kernel's own list, above, is unchanged (Rick, 2026-12-13).
- **A detail is put to Rick only if it meets one of these tests.** (1) It touches the protected list, or might. (2) It changes who may do what, or something Rick would see or hear. (3) It is a real close call, or the builder and planning disagree on it. (4) It reverses or contradicts something Rick has ruled, so that a reader of his ruling alone would expect something different (kept from the rule of 2026-12-12). A name, a constant, a record field, a bound, a log format or a wording nobody hears meets none. Planning does not put a detail to be safe: a doubt is settled by reading, and only a doubt about the protected list is put.
- **Every other detail is decided by planning and is in force at once.** It, and every builder reading listed under "Readings for the stage batch", goes to the stage's decision log, `batches/stage-<N>-details.md`, one table row each: the value, the spec and section that set it, one line of why, and the source (planning, with its row or amendment, or the builder, with its `BUILD.md` entry). Rick never has to read the log. He may overturn any line at any time; an overturned line becomes a task row for the builder, and that kind of detail is put to him from then on (the kinds so returned are listed at the foot of this section).
- **The builder's readings are carried in at every opening** (Section 2, step 8). Planning screens each by the tests above before copying it; one that fails becomes a row in "Outstanding actions", and the builder's persona is told at once over the bridge (Section 13).
- **A finding that surfaces after a walk-through** is routed by the same tests (Section 5).
- **The log is not put to Rick.** No batch page, no batch narrative and no accept-all question, at a stage boundary or anywhere else; the rules of 2026-12-12 and 2026-12-14 that put them are withdrawn. A stage plan is submitted to the cascaded review once the decisions that met a test are ruled.
- **What is put is one page.** At most five decisions in a sitting, each in about five lines: the question, planning's recommendation, what the other choice costs; the stakes first, at their true size. The narrative of Section 4 is still written, as the record, and reading it is optional; each question is still put singly (Section 5). A recommendation is planning's own judgement, never "accept" by default.
- **The check on the filter.** Each session's closing report and its session log line state `put: n, logged: m`, so Rick sees whether the filter holds.
- **One note to the builder** carries a stage's rulings; a logged line Rick overturns comes back as a task row for the builder.
- **Each open log file stands in "Outstanding actions" as one row,** with the file's path and its count of details, kept current at every close (Section 7, step 1); the row asks nothing of Rick.
- **The backlog batch,** `batches/backlog-details.md`, is the one batch not put at a stage boundary. It holds the details of the thirteen confirmation rows open on 2026-12-12 (rows 7, 41, 46, 68, 77, 81, 88, 102, 131, 196, 203, 208 and 335), each detail screened first by the two tests above; a detail that fails stays in its row and is put individually. It is put once, in a sitting of its own, as soon as the screening is done; the batch of stage 5 opens empty. **It was put and closed on 2026-12-15, the last batch put under the old rule; the details then held back in their rows are screened again by the tests above.**

**Kinds of detail returned to Rick by an overturn:** none yet.

## 6. Recording

In this order:

1. **Reference implementation.** A small dependency-free Python module and its `unittest` file in `.scratch/tNN/`, run until green.
2. **Spec,** `specs/YYYY.MM.DD-tNN-<slug>-spec.md` (model: T21, T22): summary of the rulings; one section per ruling; records; configuration; reference implementation (module and tests inlined by script, never retyped, then extracted back out of the spec and rerun); acceptance tests, word-prefixed (`Quota-1` …), each with the phase or `Kernel-N` gate it runs with; what only the hosts can answer; results from the hosts (left open); changes to other documents; open items raised; alternatives considered.
3. **Framework,** `01-framework.md`:
   - a new Section 1 row: `| Dnn | <name> | **<the ruling in one bold sentence>** n parts. (1) … Ruled YYYY-MM-DD, n for n as recommended (Tnn). <spec>; narrative <path>. Acceptance … Resolves Tnn |`
   - the component sections patched, every `TODO(Tnn)` replaced
   - the Section 20 row struck (`~~<name>~~` … `**resolved: Dnn** (MM-DD)`) and the item struck in Section 16
   - Sections 17 (risks) and 21 (companions) as needed, and "As of" updated
   - then `src/captures/t19_acceptance_phase_check.sh --check`, which fails while any acceptance test stands in one phase in its own spec and another in Section 15's table; a new family is named in that table at the gate its spec states (Rick, 2026-11-17, row 63)
   - then `src/captures/t19_move_reading_sweep.py --check`, which fails while any lower-case "the move" in the framework, the status page or a spec has no reading (the relocation, or the Move clock); a new line is written with the name it means, or given a reading in the script (row 96)
   - then `src/captures/t15_kernel_settings_without_splainer_line.py --check`, which fails while any `kernel …` setting the framework or a spec names has no splainer line; an amendment that adds a setting writes the line in a block that opens `[default]`, and one that withdraws a setting names it in the script's `WITHDRAWN` (Rick, 2026-11-24, row 138)
4. **Amendments.** Every other spec the ruling changes gets a section appended, `## Amendment (YYYY-MM-DD, Tnn → Dnn)`. The body of a ruled spec is never rewritten.
5. **RUNBOOK.** Anything Rick must run becomes the new top block, exactly as he will type it; older blocks move down.
6. **Narrative.** Fill in the rulings column (and, on the laptop, the doc link).

Edits are Python read-modify-write scripts that assert each anchor occurs exactly once before replacing it. Scratch files go in `.scratch/` (gitignored), never `.claude/`.

## 7. Closing

1. `00-status.md`, last of all: the "Where things stand" table (decisions, open, last session), the next three, **the "Outstanding actions" table** (strike each row the session finished, with its date; **every open row carries one milestone, as a word in square brackets at the head of its "Needed by" cell, one of the words the tracker's script names, given when the row is raised** (Rick, 2026-12-17, row 416); add a numbered row for everything the session leaves owed by anyone: a script to run, a ticket to file, an answer, a repair, a value the spec set that no ruling covered, routed by the stage batch rule (Section 5a): a value that touches the protected list, or changes what its own ruling means, gets a row and is put individually; every other value, first- or second-order, is appended to the current stage's batch file and gets no row; nothing owed is recorded anywhere else, save the details of a stage batch: those are in the batch's file, and each open batch file stands in the table as one row, with its path and its count of details, kept current at every close; Rick, 2026-12-12), and one line at the top of the session log: `- **YYYY-MM-DD (nth session)** · **Tnn → Dnn.** Read … Found … Ruled … Written …`. **Then refresh the tracker in the root `README.md`:** `python3 src/captures/remaining_work_tracker.py --readme` (zero tokens). It rewrites the block between the README's two marker lines from the status page just written: what remains by milestone, in the order of work, each build stage with its line from the builder's log, so Rick sees where things stand at a glance without asking; it is refreshed every time the status page is updated, never edited by hand. **It replaces the countdown to Kernel-8 planning, which reached 0 of 175 rows, and the phase chart** (Rick, 2026-12-17, row 416, four decisions as recommended; the countdown stood here from 2026-11-29, after row 155). The countdown's script, `src/captures/kernel8_planning_countdown.py`, and the chart's files under `src/rnd/v0.0.1/charts/` are kept and no longer run.
2. `chronicle.md`: one entry, `## YYYY-MM-DD · Tnn, <name> → Dnn`, with paragraphs **Asked**, **Read**, **Found**, **Ruled**, **Written**, **Process**, written while the context is still in hand.
3. `transcripts/YYYY.MM.DD-tNN.md`: a header (As of, how it was rendered), then Rick's turns verbatim with timestamps, the assistant's turns abridged, tool activity in brackets.
4. Report to Rick: what was written (uncommitted), anything he must decide or run (by its row number in "Outstanding actions"), the next three, and **the commit message as it will be used**. **The report ends with the tracker as the script prints it,** `python3 src/captures/remaining_work_tracker.py` (zero tokens): what is done as one line, then each milestone in the order of work with its open rows; the milestones after Phase 1 may be left out for length (Rick, 2026-12-17, row 416; the countdown closed the report from 2026-12-06 until then). **The tracker is in the Countdown summary format** (Section 11); `--summary` prints the same. **Its first line gives Phase 1's open rows, by milestone, and the report leads with that figure;** the whole page's count stands after it, named as such (Rick, 2026-12-30, after a report gave him 150 open rows where Phase 1 had 22).
5. **Before the commit message is shown, run `src/captures/remaining_work_tracker.py --check`** (zero tokens). It fails while an open row has no milestone word or an unknown one, while the builder's log holds an entry newer than the one the tracker's build lines were copied from, or while the README's tracker differs from what the status page gives; a failure is repaired in the session (the word, the reading of the entry, `--readme`), never left for the next (Rick, 2026-12-17, row 416). The checks of the phase chart (Rick, 2026-11-18, row 96) and of the countdown (2026-11-29, after row 155) that stood at this step are withdrawn with the views they checked.
6. **Commit and push on Rick's word, given after he has seen the message: one word covers both** (Rick, 2026-11-16; the push was a separate word until then). Message: `Tnn → Dnn: <what changed>`, **one short line of about 80 characters at most** (Rick, 2026-11-17, after row 63's first draft ran to a paragraph); it names the change, never lists the rulings, which the status page's session log and the chronicle already hold. Author `deepily` with the GitHub noreply address (git configuration, host-wide on the test VM; never a real email address), plus the attribution trailer. **Commit first, then `git pull --rebase`, then push:** the builder writes the same branch, and a pull refuses while any edit is uncommitted (row 87). Where the shell has no GitHub credential, Rick pushes. **A session commits only the paths it wrote, added by path:** never `git add -A` or `git commit -a`, since a session of the other root may hold uncommitted edits in the same checkout (asked by the trust gate's root after the commit `368529e` of 2026-12-14 took its half-written plan; decided by planning under the rule of 2026-12-16, `handoffs/2026.12.16-kernel-a-session-commits-only-the-paths-it-wrote.md`).
7. Anything destructive (deleting a file or folder, rewriting history) is asked first.

## 8. Handoff

When a session must stop before recording, write a handoff for Rick to paste as the first message of the next chat, opening `Resuming Tnn:`. **Its first line states its planning root in the root's word,** `Kernel: resuming row 181 …` or `Trust gate: resuming …`, so that the session it opens asks nothing (Rick, 2026-12-13). It contains: the state in one line; the files touched, with branch, HEAD and whether they are tracked; the facts established; the rulings so far, one line each; what remains, in order. A new session must be able to record from it without researching again. (T22 was recorded this way across three sessions.)

## 9. Token economy

- Status page first, then only the sections named; `grep` before reading.
- Read large files by line range; never print a whole spec or the framework into the conversation.
- Public record before captures; zero-token scripts for host facts.
- Reuse a narrative's "Where the record stands" rather than searching again.
- Close with a handoff rather than run a long session into compaction.

## 10. House style (every file and every message)

- Never the section sign; write "Section 4", "Sections 4–8".
- No abbreviations in new names (`Event`, not `Ev`); engine-neutral names in new code (D71, engine-neutral naming).
- A function or method name carries a verb and reads like English (`get_timestamp`, `announce`, `do_something`); classes and modules are nouns; a field is a noun (`engines`) or an adjective describing state (`ready`) (Rick, 2026-11-18, row 71; fields corrected 2026-11-20, row 104).
- **A setting that is a switch reads like a sentence and takes `true` or `false`** (`kernel gate box enabled = true`). The rule holds for every new setting; a setting already ruled keeps its name and its values (Rick, 2026-12-13, in the trust gate's root: "these keys need to read like a sentence and use true and false as possible values"; into this protocol 2026-12-15, row 357).
- Never "the kit": the repository of workflows, global mandates and scripts is named in full with its short form on first use in a session or a document, "planning-is-prompting (PiP)", and "PiP" after that. (Rick, 2026-11-22, during row 116). **The word is not used for PiP in any form, a ruled name included** (Rick, 2026-12-21: "I've never used that word to describe it"): step 8 of the Phase 1 order of work, once "the convention-kit port", is "the PiP port" in everything written from that day, and a name that holds the word and is not yet built is renamed before it is built (kernel row 431). Documents and file names written before that day stay as written.
- "Normalize", never "fold", for converting a value into its canonical form (Rick, T35); "merged into" or "runs with" where the record once said a test or a scope was "folded into" another.
- **Never a bare register key in anything Rick reads** (Rick, 2026-12-01, during row 182: "a letter by itself is simply indirection bordering on obfuscation"). In a message, a question, a narrative and a ping, a ruling or an item is named every time by a short identifier in words that says what it is ("the broadcasts ruling", never "D61"), not only on first use. The key is written once, in a narrative's glossary, beside the name, so the register can be searched. The same holds for any other abbreviation that carries no meaning to a human reader.
- **A document handed to Rick is named by its path inside the repository, written out in full as plain text** (`src/rnd/v0.0.1/narratives/2026.12.12-row343-….md` with nothing elided), on a line of its own or in a code block. Never its title alone, and never only a link: Rick reads in a terminal, where a link's target is not shown. No web address and no absolute path is needed (Rick, 2026-12-12, twice in one session).
- In the register's own files (the framework, the specs, the status page, the chronicle), a register key (D, T, C) carries its name on first use in a section; no bare mile-marker sets; tests and gates carry a word prefix saying what they prove (`Kernel-1`, `Convention-9`). C-numbers stay, because the script files carry them.
- Clocks and schedules in `app timezone` (US East Coast), never UTC.
- Kernel configuration lives in lupin's `src/conf/lupin-app.ini` and `lupin-app-splainer.ini` through the ConfigurationManager, inheriting blocks such as `[Lupin: Baseline]`, as lowercase space-separated keys (`kernel engine overage = never`). Never invent `[section] key` INI sections.
- Runbooks put the current invocation first.
- Every decision is presented as options with pros, cons and a recommendation.
- Minimal working code over prose; precise, PhD-level register; no corporate language.

## 11. Names

AH4L is the ad hoc harness for Lupin, which the kernel retires; UHW is this repo; the Lupin kernel is the host service it designs. In Rick's dictated messages, "Colonel" means the kernel and "Levine" means lupin.

The **Countdown summary format** is the countdown with whatever is wholly done shown as one line: a gate whose rows are all struck, or that has none, is one line; a build phase whose gates are all so is one line; a gate with rows left lists only those rows, with one line counting the rows done. It gives at a glance what is no longer an issue against what is still outstanding. **From 2026-12-17 (row 416) the format is the tracker's, by milestone: a milestone with no open row and no line of the builder's is one line, and the rows that hold no milestone up are one counted line; `src/captures/remaining_work_tracker.py` prints it, with or without `--summary`.** Until then the countdown's script printed it with `--summary` (Rick, 2026-12-08, after rows 290 and 284: "I want you to save this format for future reference").

A **round trip** is Section 7's step 6 in one name: commit, then `git pull --rebase`, then push, in that order. It was named a **full sync** on 2026-12-02 (Rick, during row 198); dictation writes that as "full sink", so Rick renamed it on 2026-12-13. "Full sync" and "full sink" in a message of his, and in the record written before that day, mean the round trip.

A **safe pull** is `git pull --rebase --autostash`: the others' commits are brought in with uncommitted edits set aside and put back; nothing is committed and nothing is pushed. It is the pull to use while a second session has uncommitted edits in the same checkout. A rebase can still stop on a conflict (Rick, 2026-12-13).

## 12. Pinging Rick

A **ping** is a notification that Lupin speaks aloud (Rick, 2026-11-23, during row 21). Rick is away from the keyboard on and off, so a session pings him:

- when it needs his attention;
- when it stops to wait for his answer: the narrative is ready, a question is about to be put (the ping goes immediately before the question), the commit message is shown;
- when a long-running process ends.

One ping for each such moment, never for routine progress. It says in a sentence or two what is waiting; the reply in the chat still carries the detail. A ping that fails is reported in the reply and does not stop the work.

Under Antigravity, which loads no voice tool server, the ping is `src/captures/operator_ping.py "<the sentence>"` (zero tokens): it signs in to Lupin as the checkout's own account and posts to `/api/notify`, addressed to the operator's account named in `~/.lupin/config`, as `agy.cli@<project>.deepily.ai`. Its default priority is `high`, which is spoken; `medium` is a ding with no speech (both measured 2026-11-23); `urgent` is kept for a session that cannot go on without him. Under Claude Code the voice tool server does this job.

## 13. Asking the builder's persona

Under Antigravity, a planning session can put a question to the builder's persona (Maria) at any point, and read her answer, without Rick carrying it (Rick, 2026-12-04). Antigravity is not a seat in Lupin's fleet, so it cannot be sent a direct message: it posts to her seat through Lupin's notification door, and her answers land in a file it reads. The guide is lupin's `src/docs/agy-maria-notification-bridge.md`; where the guide and this section differ, the guide wins and this section is corrected in the same session. Every command runs with this in front of it:

```bash
export LUPIN_ROOT=/mnt/lupin-data/lupin PYTHONPATH=/mnt/lupin-data/lupin/src
```

**Ask.** The persona's name finds her seat at send time, so her new session each day needs nothing copied:

```bash
~/.venv-lupin-mcp/bin/python -m lupin_cli.notifications.notify_user_async "<the question>" \
    --to-persona maria --sender-id agy.planner@lupin.deepily.ai
```

**When a seat is named by `--job-id`** (two seats hold her name), the three flags the persona's name would have filled are written out, or her seat's listener ignores the message while the sender still prints `queued` (five sends were lost so on 2026-12-09):

```bash
~/.venv-lupin-mcp/bin/python -m lupin_cli.notifications.notify_user_async "<the question>" \
    --type user_initiated_message --job-id <seat hash> --direction ai_to_ai --sender-id agy.planner@lupin.deepily.ai
```

`✓ Notification sent: queued` says the server took the message, not that her seat did: the proof of delivery is a line `Buffered message` or `Injected message via tmux` in `~/.claude/lupin-sessions/cc-listener-<seat hash>.log`, or her acknowledgement, which every note asks for. `✓ Notification sent: queued` is the command's success. An exit of 1 names the personas that are live (she is not running), or every seat holding her name (choose one with `--job-id`). The message is typed into her pane once it is idle and held while she is busy. It stands alone: it says who is asking, what is asked, and that she answers with `notify( job_id="agy-00000001", priority="medium", suppress_ding=True )`; at `high` Lupin reads her answer aloud to Rick.

**Read.** After asking, set a two-minute timer and read; go on with other work meanwhile. The reader prints each new message once, as a line of JSON, and nothing when there is nothing new. **There is one inbox, and each planning root keeps its own reading position in a mark file of its own** (Rick, 2026-12-15, row 357; with one shared mark, four messages were hidden on 2026-12-13, kernel row 354). A kernel session runs the first line, a trust-gate session the second; `--peek` on either reads without moving its mark:

```bash
~/.venv-lupin-mcp/bin/python -m lupin_cli.agy_inbox.reader                                                   # the kernel's root: the default mark
~/.venv-lupin-mcp/bin/python -m lupin_cli.agy_inbox.reader --mark ~/.lupin/agy-inbox.trust-gate.last-read    # the trust gate's root
```

**The listener.** One long-lived process writes her messages to `~/.lupin/agy-inbox.jsonl`. Section 2's step 10 sees that it is running; this starts it:

```bash
cd ~ && setsid nohup ~/.venv-lupin-mcp/bin/python -u -m lupin_cli.agy_inbox.listener >> ~/.lupin/agy-inbox-listener.log 2>&1 < /dev/null &
```

- A message she sends while it is down is lost, and her side still reports it sent. After starting it, ask her whether she sent anything in the gap.
- One listener only; a second writes every message a second time. Stop one by its process number, never by `pkill -f`, which also matches the shell that runs it.
- It is no service: a reboot ends it, and it counts its reconnects to ten (it returned on the seventh when Lupin restarted on 2026-12-04, about 14:00), so it is looked at again after any restart of Lupin.
- Its log holds a sign-in token at each connect. Never print the log's `Token` line into a session.

**What it is for.** A question the builder can answer: what it built, what a line of `BUILD.md` means, whether a test is green. And the note that tells the builder what was ruled: once the amendments are pushed, planning sends it over the bridge itself, and Rick no longer pastes it (Rick, 2026-12-04, after row 199: "let's not get too hung up on protocol saying that they have to reach her through me"). The note is one message, without line breaks, that names the commit and the RUNBOOK block or spec sections holding the full text; the RUNBOOK keeps the note as the record. The bridge still assigns no work of its own: the rulings are in the specs, and the builder's work is in the task store (Section 2, step 8). What she answers is cited as her answer, with its time, and checked against the code before a narrative rests on it (Section 3).
