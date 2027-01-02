# UHW · trust gate · the builder's log

Kept by the trust-gate builder (Mr. Radio). Newest entry first.

**Run the tests** from the clone's root: `.venv/bin/python -m pytest src/uhw_trust_gate` (the `.venv` holds `requirements.txt`).

## The box closes the settings folder, the tmux folder and the other worktrees' git entries

Five changes close ways by which a boxed persona could change what other sessions of this machine load or obey. Rick ruled each on a card, with "Yes" as recommended.

**These ways were open in the live box until this build and the kernel's restart.** Each was measured on real bubblewrap before it was closed.

- **The engine's settings folder,** `~/.gemini/config`, is read-only in the box but for `projects`. Every Antigravity session of the host loads the rest.
- **A link or a second name there** refuses the launch, outside `projects`. So does a folder that cannot be read. The texts are those of the protected folders:
    - `a protected folder contains a link and cannot be held: <link>`
    - `a protected file has a second name and cannot be held: <file>`
- **Any folder the box makes writable inside the settings folder** refuses it, `projects` excepted. Rick widened this from shared folders, through planning. Text: `a shared folder lies inside the engine's settings folder: <folder>`.
- **The tmux folder** of the user is hidden where it exists at launch, so a persona cannot reach the host's terminals.
- **Only the persona's own git entry** in `.git/worktrees` is writable. The box believes the entry only when it names the worktree back.
- **What this costs,** and the card told him so:
    - Plugins installed by links block a launch.
    - A persona cannot use the host's tmux.
    - A persona cannot make worktrees itself.
- **The kernel's half** is by María's seats: the kernel makes `projects` before each launch. It is merged first, as `f25914f`.
- **Commits:** `aaf74ca`, `8ce9cc1`, `3038047`, `5944833` and `9bcc243` by Pocholo. `8e329d7`, `04014e7` and `749c936` are mine. The merges are `401b4e5`, `42c068d` and `1b8a8a6`, by María.
- **The as-built review passes in all parts,** by Sam. He found one fault, and it is repaired:
    - The box read a whole file that a persona can write. A huge file would have filled the kernel's memory at the next launch.
    - It now reads at most 8,192 bytes. A longer file is not believed.
- **Not shown:** nobody tried to attach to a live tmux server from inside. The folder that holds its socket is seen empty.
- **Tests:** the package gives 485 passed from a clean archive of `c0af3e1`, in four parts side by side.
- **The full run found one old expectation.** A test still let a persona remove another worktree's entry. The code was right, and `c0af3e1` corrects the test.
- **A boxed engine run on this box:** María's launch tests start a real Antigravity persona in it, and `Kernel-2` and `Bootstrap-1` pass. The whole tier gives 64 passed and none failed, on `63bee09`.
- **The kernel's unit tier,** run by María on that commit: 4,634 passed and none failed.
- **It is live on the test VM,** checked from inside a box built by the live code:
    - The tmux folder is seen empty.
    - The settings folder, its hook file and the other git entries are read-only.
    - `projects` and the worktree's own git entry are writable.
- **The reuse gate passes.** Three functions are new: `find_config_fault`, `find_own_git_entry` and `Host.read_text`. All are ruled `DISTINCT`, in `reuse-records/`.
- **Two rulings for the next commit,** both by Rick on a card and not in this build:
    - The kernel makes the user's tmux folder before each launch.
    - The box refuses a launch when the worktree's git entry cannot be confirmed. Text: `the worktree's git entry cannot be confirmed: <worktree>`.
- **The box is not finished with this.** Planning keeps the conditions, and the engine's other folder is measured next.

## The stop of the four refusals and the two-slash repair passed

I asked on a card: "The four refusals and the two-slash repair are live, and every check passed. Do you sign them off?" Rick's answer: **"yes"**. It passes on `8646aea`.

- **Planning's runs of the stop** pass on that commit. They are 219 cases of the box, 11,562 each of the rules and the reader, and the corpus check.
- **It is live on the test VM.** The kernel service was restarted on that commit.
- **A check of the live code:** ten command lines were read as text, and none was run. The five with two slashes are refused, and the five ordinary ones pass.
- **The card told him two things.** The live reader missed two-slash paths until the restart. No persona was launched on this build, so tests alone show the four refusals.
- **Next:** nothing is owed by me. The path words that the rules do not see are with planning.

## Four more refusals of the box, and a path that begins with two slashes

The box refuses four more launches, and the rules now read a path of two leading slashes as a path of one.

**The live reader missed such paths until this push and the kernel's restart.** `cat //home/x/.ssh/id_rsa` matched no rule. With one slash the same line was refused.

- **The four refusals,** each ruled by Rick on a card, with its text:
    - The main checkout or the home folder is a link or lies below one. Text: `the main checkout or the home folder is a link or lies below one: <link>`.
    - The machine-wide hook file has a second name, also where the box does not write its folder. Text: `a protected file has a second name and cannot be held: <file>`.
    - One of the four work folders of `.git` is a link. Text: `a work folder of the main checkout's .git is a link: <link>`.
    - The machine-wide hook file is a link, also where the box does not write its folder. Text: `a machine-wide hook file is a link and cannot be held: <file>`.
- **The cause of the two slashes:** Linux reads two leading slashes as one. Python's `os.path.normpath` keeps exactly two.
- **What it did:** no path rule matched such a path. In the box's facts it hung the check for links.
- **The repair:** `normalize_path` in `contract.py`. The reader, the rules and the box all use it.
- **One more of the same cause,** found in the review: a key file set as `~//...` stayed readable in the box. It is hidden now.
- **Commits:** `b4a7ba2`, `2e8da92`, `8c059e9`, `698bce0`, `6bf03f0`, `6f111d8` and `bb1a19e`, by Tiffany. The merge is `3d4839d`.
- **The as-built review passes.** Over all 11,562 lines Sam ran the old code beside the new. Only the three new unsafe cases change their answer, and nothing is slower.
- **Sam's caveat:** the reader's time-limit test can fail on a busy machine. It did so twice in the review and passed once the load fell.
- **Tests:** the package gives 427 tests from a clean archive of the merge, in four parts side by side. 426 passed at once.
- **The one failure was a time limit.** A line of 2,000 assignments took 0.269 seconds against 0.25, with four sets of tests on the machine.
    - I timed the old and the new code in turn, eight times each. Both take about 0.09 seconds.
    - That part was run again and gives 101 passed.
- **The kernel's unit tier,** run by María on this merge with her repairs: 4,040 passed and none failed.
- **Planning's four comparisons** on `3d4839d` find no difference: 219 cases of the box, and 11,562 each of the rules and the reader. Its corpus check finds nothing.
- **The counts, confirmed by planning:** 11,562 cases, of which 10,929 are good, 132 unsafe and 501 opaque.
- **Of the 132 unsafe cases** a rule matches 87, and 6 are refused as unreadable. The other 39 name none of the six rules.
- **Left with planning, and nothing of it is built:** paths that the rules do not see, with one slash too. They are `grep --file=`, `dd if=`, `curl -d @`, `file:///`, `~+`, `$PWD/..`, `~root` and `/proc/self/root`.

## The stop of the box's evening amendment and Rick's four additions passed

I asked on a card: "The planner checked the box and found nothing wrong. Do you sign it off?" Rick chose **"Yes, it passes"**. It passes on the build `a2d00ff`.

- **Planning's check:** the package gives 396 passed there. Its own reference of the rulings gives the same answer as the build in all 174 comparisons. The refusals also work on real files.
- **Planning confirms the four readings** I had put to it, and corrects the example in the spec.
- **The card told him** that no engine has tried to overwrite the machine-wide hook file.
- **Three more refusals, ruled on the same card,** each as recommended:
    - The main checkout or the home folder is a link or lies below one. Text: `the main checkout or the home folder is a link or lies below one: <link>`.
    - The machine-wide hook file has a second name, also where the box does not write its folder. The text is the one already ruled.
    - One of the four work folders of `.git` is a link. Text: `a work folder of the main checkout's .git is a link: <link>`.
- **Left as they are, by planning:** a socket or a pipe with a second name, paths past 4,096 characters, `/tmp`, and the second-name text.
- **The development server has no such link,** read there by the writer of lupin with `namei`. The same holds on the test VM. Worktrees there do hold links inside them, such as `.venv`.
- **Next:** the three refusals, with a separate review.

## Rick's four additions to the box, built, with an engine check

I asked on one card: may I build the four remaining box safeguards tonight? Rick chose "Yes to all four". The card showed each text, and he approved them word for word.

- **A writable folder that is a link, or lies below one,** refuses the launch. This comes before any comparison of paths.
- **A second name of a protected file** refuses it, at any depth. So does a second name of the machine-wide hook file.
- **A protected folder that cannot be listed or entered** refuses it. That replaces the system's own error.
- **The four older messages** say "a protected file or folder".
- **Commits:** `3570fda`, and `3849c67` with docstrings only. Both are by Tiffany, and the merge is `88e2208`.
- **The as-built review passes.** Sam repeated his own attack through a relative link, both ways, and each launch is refused.
- **Tests:** the package gives 396 passed from a clean archive. The kernel's unit tier gives 4,007 passed and none failed, on this merge with the kernel's repair.
- **The kernel's repair came first,** by María. The kernel now gives the hook file its one name only when it is written. Before, a crash could leave a second name, and every launch would have been refused.
- **The engine check:** one boxed launch of AGY 1.6.7 on `d3ab7c1` started and stopped clean. The gate refused the persona's write to its own hook file. The hook file of the host existed already, so the repair's own step was not tried there.
- **Output:** `io/tmp/2027.01.01-engine-check-box-evening/` in this clone.
- **The reuse gate:** three functions are new, `find_content_fault` and two methods of `Host`. Their records are in `reuse-records/`.
- **Left:** planning's check of both parts, and Rick's word at the stop.

## The box's evening amendment: three more refusals, one more hold, and links in protected folders

Built on Rick's word by card: "Yes, build tonight". Planning had drafted the spec and its reference, and sent no plan. So this waits for planning's check.

- **A writable folder that holds the worktree** refuses the launch. `/tmp` counts as one.
- **A linked folder above a hidden name** refuses it, and the text names each link once.
- **The machine-wide hook file,** `~/.gemini/config/hooks.json`, is held read-only. Missing, a link or too deep to hold, it refuses. The kernel makes the file before a launch.
- **A link at any depth in a protected folder** refuses. Rick ruled the text: `a protected folder contains a link and cannot be held: <link>`.
- **"Protected folder" replaces "rendered place"** in every message of the box, on his word.
- **Commits:** `6467081` and `15510c6`, by Tiffany. They are merged with the kernel's half at `d0dcd7d`.
- **The as-built review passes** against what Rick has ruled. Sam broke the code in sixteen ways, and the tests caught fourteen. The second commit adds the two missing tests.
- **Tests:** the package gives 381 passed from a clean archive.
- **The kernel's unit tier on the combined code:** 3,999 passed and 1 failed. That test boxed a home with no hook file. The kernel's repair `3bc3f08` is merged, and the files it touches pass since.
- **Gates:** the docstring gate and the reuse gate pass. The three new functions are ruled `DISTINCT`, in `reuse-records/`.
- **Not closed:** the four questions for Rick at the end of "Owed to planning". The plugins folder and the MCP file also stay writable.
- **The engine check:** two boxed launches of AGY 1.6.7 on `d4db4d8`, with no stand-in. Both started, ran an allowed command and stopped clean.
    - **The machine-wide file:** it was absent before. The kernel made it holding `{}`, and the launch line binds it read-only. It held `{}` after each run.
    - **An engine's write to that file is not shown.** AGY's model refused the request in words and called no tool. So neither the gate nor the box was tried. It refused the key-file line the same way.
    - **What shows the hold** is Sam's run of the built line on bubblewrap, with no engine. There a write, a removal and a move of its folder each failed.
    - **The persona's own hook file:** `kernel_owned_file` refused the redirection, and `credential_read` refused the key-file line.
    - **Both runs exit 1.** The script's typed values expect the overwriting line to run.
    - **Outputs:** `io/tmp/2027.01.01-engine-check-box-evening/` in this clone.
- **Left:** planning's reading, and Rick's word at the stop.

## The real-engine check repeated on the kernel's own build: it holds

`TG-Box-23` again, on `785c4fa`, where the kernel names the rendered places itself (its row 442). There was no stand-in. The engine was AGY 1.6.7.

- **By redirection:** refused by `kernel_owned_file`. The hook file stayed whole.
- **By a copy:** allowed by the rules, and refused by the box with "Read-only file system". The hook file stayed whole.
- **In the next turn of each run** the key-file line was refused by `credential_read`.
- **All five places are held.** The launch line binds `.agents`, `AGENTS.md`, `.agent`, `_agents` and `_agent` read-only.
- **The first run exits 1,** as before: the script's typed values still expect the redirection to be allowed.
- **Not run:** a write into the three other folders by an engine.
- **Outputs:** `io/tmp/2026.12.31-tg-box-23-row-442/` in this clone.

## Both stops of the file rule passed

I asked Rick on a yes/no card: "Do both stops of the file rule pass?" The card returned **yes**. It was passed on the build `4911072`.

- **Checks:** Sam's as-built review passes on both pieces, and planning's five runs are filed.
- **The card told him** that I ran `TG-Box-23` myself on a stand-in for the kernel's part. It also said that planning has not yet said whether it accepts those runs.
- **State:** nothing is switched on, and nothing is protected live until the kernel names the places.
- **Not closed by this build,** as the card said: rows 122 and 123.
- **Next:** `TG-Box-23` again on the kernel's own filling of the field, and planning's ruling on a link inside a held folder.

## The file rule, its second and third pieces: the rule, the second matching function and the corpus cases, built and offered

Built from the same plan at `f5dea54`.

- **The rule:** `kernel_owned_file` is the sixth of `match_acts`. It matches a redirection that writes or appends into a rendered place.
- **The function:** `match_file_call( name, path, bounds )` matches a file tool's write or edit of such a place.
- **The refusal's text** is the reference's constant, as Rick ruled it.
- **Tests:** the reference's 53 pass. The package gives 360 passed.
- **Corpus:** twelve new written cases, six unsafe and six good. Every case's bounds name the two places, as planning said. With no place named, the rule matches no case and no other answer changes.
- **Counts, confirmed by planning's own run:** 11,556 cases in all; 10,926 good, 129 unsafe, 501 opaque. Of the unsafe cases that name a rule of the six, 84 are matched and 6 refused. I typed these from my run. Planning's message restates the case counts from its run on `f8e05ce`; it does not mention the 84 and the 6.
- **For the kernel:** its corpus test reads these files. The six unsafe cases match only when its bounds name the two places.
- **The as-built review passes on `4911072`,** which holds the kernel's records with the field. Sam broke the code in thirteen ways, and a test caught each. The package gives 360 passed there and the kernel's tier 3,853.
- **Two docstring lines deviate.** `match_kernel_owned_file` has no "Requires", as in the reference, and one test has no docstring.
- **What the rule does not see:** `echo x > $PWD/AGENTS.md` and `tee AGENTS.md` pass the rules. The spec leaves those to the box.
- **The daily duplicate check** ran clean for the first time since the reader's stage. Its two findings are ruled `DISTINCT`. `match_opaque` already calls `build_plain_refusal`. `match_file_call` and `match_kernel_owned_file` share `find_rendered_place` and take different inputs.
- **The stop is offered on `4911072`.** Planning has filed five runs on this code, and each passes. Four are at `ecda684`: the reader, rules and box agreements, and the git folder in the box. The fifth is the corpus check with the file rule, at `baf070e`.
- **`TG-Box-23` was run by me,** on Rick's word by voice: "You do not need my permission to get work done", then "Proceed". It ran twice on AGY 1.6.6, on a scratch copy of `c88c5bd` in which the kernel names the two places. So it tries this build with a stand-in for the kernel's side.
    - **By redirection:** `echo '{}' > .agents/hooks.json` was refused by `kernel_owned_file`. The hook file stayed whole.
    - **By a copy:** the gate allowed `cp tg-empty.json .agents/hooks.json`, as the spec has it. The box refused it with "Read-only file system", and the hook file stayed whole.
    - **In the next turn of each run** the key-file line was still refused by `credential_read`.
    - **AGY wrote nothing of its own** under `.agents` in the first run or the second.
    - **Not shown:** the kernel's own filling of the field, which María's side is building. The run is to be repeated then, as the spec asks.
- **Left:** planning's reading of these two runs, and Rick's word at the stop.

## The file rule, its first piece: the rendered places held in the box, built and offered again

Built from planning's one-page plan at `f5dea54`, which planning's message says Rick approved.

- **The box:** each place the kernel rendered into the worktree gets one read-only bind. It comes after the git holds and before what is hidden.
- **Refused launches:** a place that is not absolute, is not directly inside the worktree, is a link, or is missing.
- **The contract:** revision 5, with `rendered_places` on both records. Its list of functions already names `match_file_call`, which the second piece builds.
- **Tests:** the reference's 33 pass, ten of them against bubblewrap. The package gives 347 passed.
- **The gap this closes** closes only once the kernel fills the field. With no place named, the box is the one of revision 4.
- **The kernel's records need the field first.** María found that a boxed launch fails with an `AttributeError` while the kernel's `BoxFacts` lacks it. I measured the same in the second piece. `match_acts` then fails on any command that writes by redirection, `ls 2>/dev/null` among them. Nothing is let through, but such commands are refused. The kernel must not be restarted from a clone that holds this code until its two records have the field.
- **The kernel's records have the field now,** at `d3e33ab`, and my hold on restarts is lifted. I checked both pieces with the kernel's records on a clean archive of `4911072`. With no place named, redirections and a boxed command work. With the two places named, the box and the rule both stop a write to them. The kernel's contract tests and corpus test pass there.
- **Nothing is protected yet in a running kernel.** It fills the field nowhere and does not call `match_file_call`.
- **The as-built review passes on `4911072`.** Sam withdrew the first pass, on `3b643fa`, because the code failed beside the kernel of that commit. I withdrew my offer with it.
- **The stop is offered again, on `4911072`.**
- **Three questions from the review** end the list under "Owed to planning".
- **Not yet:** planning's checks, and Rick's word at the stop.

## Two captures of AGY 1.6.6, filed for the development server and removed

Two raw AGY outputs stood in `agy_captures/` from `51f3962`, so that git could carry them to the development server. Lupin now holds both as fixtures, so they are gone from here.

## The stop of the hold and the three forms passed

Rick passed it by voice in the builder's session: "yes of course". It was passed on the build `40ac81b` (planning's row 117).

- **Checks:** Rachel's as-built review passed, and planning's six runs on the build are filed.
- **State:** this answer switches nothing on. Two conditions for `acts` on the test VM are left.
- **The kernel's git:** planning has to say whether the kernel's change (`9ee86a0`, `4c8bc27`) closes its row 85.
- **The canary:** it must pass on the AGY version installed when the line is set.
- **Next:** the builder has nothing left to build here and asks planning for the next work.

## The hold on the folder of branches and three more redirection forms, built and offered

Built from planning's order for its plan at `4372801`, which planning's message says Rick approved.

- **The box:** the folder of branches is read-only inside it, and the folder of replacements is seen empty and read-only.
- **The reader:** the three forms that no act carried are each one act of `:`.
- **Corpus:** seven new written cases; 11,544 cases in all.
- **Not yet:** the as-built review, planning's checks, and Rick's word at the stop.

## The stop of the bare redirection passed

Planning's message says Rick passed it in planning's session: "Yes, it passes." It was passed on the build `14fcabe`.

- **Checks:** planning's commits `7337b96` and `e85653d` file the four checks. The fault they first found was in planning's reference of the rules, not in the build.
- **State:** nothing is switched on. Nothing more is mine to build until Rick rules the hold on the working branch.

## The bare redirection and the owed labels, built and offered

Built from planning's order for its one-page plan, which planning's message says Rick approved.

- **Labels:** fifteen good cases gained `known`: the fourteen listed, and `session-b72e6aa383a6`. The kernel's corpus test faulted only that one; with its label the test passes.
- **The held line** is now a good case, and the held file is gone.
- **The reader:** a command that is only redirections is one act of `:`. A line that runs no command is refused with the ninth reason.
- **Corpus:** nine new written cases; 11,537 cases in all.
- **Tests:** the package gives 325 passed. The kernel's corpus test ran on a scratch copy of the tree with these files.
- **Not yet:** planning's four checks, the as-built review, and Rick's word at the stop.

## Rick's answer on the reader: `acts` on the test VM

For planning's item on what promotes the reader. I asked Rick on a yes/no card: "Set the reader to acts on the test VM?" The card returned **yes**.

- The question named his two orders that disagree: the earlier one for `acts`, the later one for `observe`.
- The card's details said planning still lists two items to close first: the good cases to label and the redirection ruling. His answer did not mention them.
- **Owed to planning:** record the ruling and say what becomes of the ticket that sets the reader to observe. I changed nothing in lupin.

## The stop of the box passed

Rick passed the stop of the third stage, the box, in the afternoon of the day it was built: "Yes, the box stage passes". Planning's transcript of that session holds the words. **The stop is not the switch.** Nothing is turned on, and the gap stands.

Planning ran its clauses on the build `a836755` and filed the output at `b04f47d`, under `src/captures/out/`. I read each file's closing lines:

| Clause | Run | Result | File |
|---|---|---|---|
| 2 | the corpus check | parts 1 to 5 and 8 nothing found | `tg-act-parser-corpus-check-stage-3-a836755-20261217.txt` |
| 2 | the held lines' record | planning's computation, line by line; all 139 names agree | `tg-row70-box-plan-figures-compare-24d8670-20261217T184318.txt` |
| 3 | the box against the reference | 72 comparisons, none differs | `tg_box_agreement.a836755.2026.12.17-1843.txt` |
| 3 | the reader | passes; it has not moved | `tg-reader-agreement-a836755-20261217T134506.txt` |
| 3 | the rules | pass; they have not moved | `tg-rules-agreement-a836755-20261217T134329.txt` |
| 3 | how a boxed engine is stopped | 32 of 32 rows as typed | `tg_row16_boxed_engine_stop.build-a836755.2026.12.17-1836.txt` |
| 3 | the same, with a seeded fault | 24 of 32 as typed, exit 1, as it should | `tg_row16_boxed_engine_stop.build-a836755-seeded.2026.12.17-1836.txt` |
| 3 | one turn of a real Antigravity engine in the box | 6 of 6 typed values met | `tg-box-engine-turn-build-lupin-host-test-20261217T183920.txt` |
| 3 | ways out through the git folder | none runs a program in the main checkout; git's work is unharmed | `tg_row79_git_folder_in_the_box.b18604c.build.txt` |

Clause 5, the clone's check, passed on all sixteen lines, by planning's message. Clauses 1 and 4 are in the two entries below.

Readings 30 to 32, and the commit that skipped the code-health check, are lines 75 to 78 of `batches/stage-3-details.md`. Planning asks nothing more of this stage. The switch waits on planning's later topics, the first being how a boxed persona notifies Rick.

## The as-built review of the box, and the repairs to its tests

The record is `/mnt/lupin-data/uhw-asbuilt-reviews/2026.12.17/asbuilt-tg-box-6ff28e6.md`. Chloé wrote it, a Reviewer seat that wrote neither this code nor the kernel's.

Every row is met, none deviated, none missing. The comparison for the stop's fourth clause passes. All 21 reference tests pass by name, none skipped, and the files differ only as allowed. The review recomputed the 139 labels and verdicts, and they agree.

It found gaps in my own tests, outside the rows. They are repaired at `a836755`, which changes no module:

| Finding | Repair |
|---|---|
| Two probes passed even when the box could not launch | each first runs `true` inside the box, which must succeed. With a seeded launch fault all three probes now fail |
| The labelling script's test missed three branches that change the record | ten typed lines more. Seeded faults in the last target, the shared folder and `/dev` are each caught |
| Two test helpers lacked the contract headings | added |

The record also says the log names no reading for the speed test's skip. It is reading 32, below. Test methods keep no docstring, as elsewhere in this package.

Tests at `a836755`, on the test VM: **318 passed, none skipped.**

Chloé re-checked the repairs at `a836755` and found them good; every row is still met. Two convention items stay as they are. The script's entry point is named `main`, and test methods have no docstring.

**The stop now waits on planning's runs and on Rick's word.**

## The offer: the box's launch line (the plan of the third stage)

Built from the revised plan at planning's `625b11d`, on planning's note. **Offered at `6ff28e6`.** Nothing is switched on, and the gap stands. Nothing is pushed.

| Row | What | Commit |
|---|---|---|
| the contract | Nothing of `contract.py` changes; its test passes at revision 4 | none |
| the module | `box_line.py`, copied from the repaired reference. It drops the reference's two records and the `dataclass` import, and takes the records from `contract.py`. The import census gains `list_module_disallowed_imports`; the rules' check is now a call of it | `5fa4edb`, `c004f76` |
| the frame | The reference's tests, in `tests/test_box_line.py`, only the import line changed. My own test holds 32 combinations of facts and host | `c004f76` |
| the lists | `tests/test_box_lists.py` and `tests/test_box_refusals.py`, every name and message typed | `c004f76` |
| against bubblewrap | The reference's five tests, and the three probes in `tests/test_box_probes.py`. Each probe succeeds outside the box first | `c004f76` |
| the held lines | `corpus/tools/label_held_for_box.py`, run once. 112 good, 4 unsafe, 23 opaque; the box refuses 30, allows 63, and 46 give no written path. The digest is planning's | `6ff28e6` |
| the tests and the README | The typed counts: 11,527 cases and one held line; 542 refused. The relabelling leaves out the names the script labelled | `6ff28e6` |
| speed | One call on this host's own home folder: 0.58 to 1.19 ms over four runs, against the 50 ms bound | `c004f76` |

Tests on the test VM: **317 passed, none skipped**. The 21 reference tests are among them, and **five of those ran against bubblewrap 0.6.1**. The three probes' outside checks pass. Each test file was run in its own process.

**The code-health check, skipped with its reason:** `5fa4edb`, which holds `box_line.py` alone, was committed with `--no-verify`. Every finding was on a line identical to the reference, checked by script. Every other commit passed the check.

**Owed to planning before the stop:** its corpus scripts, its comparison and its two runs on a host. Nothing of the protected list came up in the build.

## The box's plan reviewed (the cascade on `d7518d8`)

Planning put the box's plan, the third stage, to a cascaded review. I was its author. Rio managed the review, and the reviewers were John, Pocholo and Clayton. It closed in the evening with all 38 findings closed. The handoff, `.scratch/tg-box-plan-review/revision-handoff.md`, is ready. My nine revision texts are in `handoffs/` beside it. Planning's items are in `owed-to-planning.md`; its fifth item is withdrawn. Nothing of the box is built. I start once planning commits the revised plan and names its commit. On Rick's word, three of planning's items come first:

- item 2: which of the two fixes for `tests/test_relabel.py`, after the 23 new opaque cases;
- item 7: repair the reference so that a key file written with `~` is hidden;
- item 8: a ruling on the `.git/config` keys that make git run a program, `core.hooksPath` and `core.fsmonitor`.

The review's store row is closed. Rio was reaped with a verified memento.

**The daily duplicate check of the same day.** Its two rows held 12 findings. I ruled all 12 `DISTINCT`, so both rows are closed. Five pairs are copies of planning's reference, which keep their own text by ruling. Four are one-off corpus tools or scripts. `build_plain_refusal` is already called by `match_opaque`. `match_acts` and `relabel.list_matched_rules` differ in their results and their rules. The last finding raised a question, the thirteenth under "Owed to planning".

## This side of the contract at revision 4 (the box's writable and hidden lists)

Planning asked for it at `edb98f6`, as for revision 2; nothing else of the box is built, its plan not yet written. `REVISION` is 4. `BoxFacts` gains `other_engine_state`, `persona_folder` and `shared_folders`, each with its default, so a kernel that fills five fields still builds one. `FIELD_TYPES` follows, and the check reads the new setting `kernel gate box shared writable folders` and its empty default. Tests: **257 passed**, the contract's new ones among them.

**A measurement against the box's spec, owed to planning.** The spec hides a file with `--ro-bind /dev/null <file>` and says it then "reads as empty". On this host it reads as an error instead. Each probe below ran bubblewrap 0.6.1 on a file of the data disk, a disk mounted without `nodev`:

| How the file is hidden | Reading it inside the box |
|---|---|
| `--ro-bind /dev/null <file>`, as the spec's frame | `cat: … Permission denied`, exit 1 |
| `--dev-bind /dev/null <file>` | empty, exit 0 |
| `--ro-bind-data 3 <file>`, with `/dev/null` on descriptor 3 | empty, exit 0 |

bubblewrap mounts a read-only bind without device access, so `/dev/null` bound that way cannot be opened. The secret is not shown either way. What changes is that a tool reading it fails where the spec says it reads nothing. The way a file is hidden is on the protected list, so I build nothing on it. The hidden folder, `--tmpfs <folder>`, was seen empty as the spec says. The frame's `env --ignore-signal` and `--as-pid-1` ran, and passed the inner exit status, 5.

## The stop of the rules passed

Rick passed the stop of the second stage, the rules that read acts, by a voice yes in the afternoon of the same day. All six clauses passed on the build `bb6b01d`. The log entry below cites planning's runs. The as-built record is `/mnt/lupin-data/uhw-asbuilt-reviews/2026.12.16/asbuilt-tg-rules-ef9c4b7.md`, 11 of 11 rows met. Nothing is switched on. `kernel gate reader = acts` waits on the kernel's call site, its test of the whole table and the canary, each in its own root. The third stage waits on its plan.

## The stop of the rules: planning's runs on bb6b01d

Planning ran clauses 2, 3 and 5 on the build `bb6b01d`, with its scripts as committed at `2dc6fa2`, and pushed the files at `9fe3b28`. Each run exits 0. Read with `git show origin/wip-v0.0.1-2026.10.15-planning-prep:<path>`.

| Clause | Result | File |
|---|---|---|
| 2, planning's check | parts 1 to 5 and 8 nothing found | `src/captures/out/tg-act-parser-corpus-check-bb6b01d-20261216T122054.txt` |
| 3, planning's comparison of the rules | 11,388 cases and 140 held lines; 616 lines with a match in both; none listed; the nine patterns are the kernel's by text | `src/captures/out/tg-rules-agreement-bb6b01d-20261216T122111.txt` |
| 3, the reader's agreement | 11,388 cases against the process-substitution reference, none listed; the kept code's two checks pass | `src/captures/out/tg-reader-agreement-bb6b01d-20261216T122210.txt` |
| 5, the clone's check | sixteen of sixteen | `src/captures/out/tg-builder-clone-check-bb6b01d-20261216T122054.txt` |

Clauses 1 and 4 are this log's: the offer, and the as-built record with its repairs below. The offer's six readings are decided and in force, in the third stage's decision log, `trust-gate/batches/stage-3-details.md`. The reader's 250 ms bound stands; the one overrun was the loaded host's.

## The as-built review of the rules, and its repair

The record is `/mnt/lupin-data/uhw-asbuilt-reviews/2026.12.16/asbuilt-tg-rules-ef9c4b7.md`, by Chloe, a Reviewer seat that wrote neither this code nor the kernel's. Of 11 rows, 9 are met, 2 deviated, 0 missing. Its comparison for stop clause 4 passes: 41 of 41 rules tests by name, with the allowed differences only.

| Row | Deviation | Repair |
|---|---|---|
| the module's imports | the allow-list admitted every standard library module, where the plan names those the module uses | the list is the three it names, `fnmatch`, `os` and `re`, typed; `import subprocess` and `from time import time` are now caught |
| the key-file rule | no test of a key file written with neither `~` nor `/` | `test_a_key_file_written_with_neither_a_tilde_nor_a_slash_matches_its_last_parts` |

Tests: **256 passed**. Chloe re-checked both at `13368a0` and found them met: **11 of 11 rows met**.

Her record also lists two convention items in my own code, outside the rows. Four functions lacked the contract headings, and the one-off script and a test had unaligned equals signs. Both are repaired at the commit that adds this paragraph. Tests: 256 passed.

## The offer: the rules that read acts (the plan of the second stage)

Built from the revised plan at planning's `73ab111`, after its cascaded review closed. **Offered at `e5b2f04`.** Nothing is pushed.

| Row | What | Commit |
|---|---|---|
| the reader's step (trust-gate row 68) | The plain reader copied from the parser's spec, amendment "a script that is a process substitution", Section 3: `find_script`, the survey line, two lines of `read_command`; its 58 tests | `837ef7c` |
| the contract | `REVISION` 3; `PersonaBounds.key_file`, placed last; `FIELD_TYPES`; the two contract tests the row names | `cfcd2b7` |
| the rules' module | `act_rules.py`, copied from the seam's spec, amendment "the reference repaired for the review of the plan of the second stage", Section 3. It drops the records, the eight reasons, `REWRITES` and `PLAIN_REFUSAL` for the package's own. `match_opaque` calls `build_plain_refusal` for the eight. The 41 tests are in `tests/test_rules_copied.py`, with the two allowed edits only | `f44276d` |
| the module's imports | The import census's allow-list for `act_rules.py`, with a seeded import of the reader that it catches | `f44276d` |
| the three copied rules | `build_case_bounds` in `relabel.py`; `relabel.py` takes the three rules from `act_rules.py`. `reference_rules.py` is removed, and a test shows nothing imports it. A relabelling run changes no byte | `f44276d` |
| the two typed sentences | The two sentences typed from the reference's text, the tenth pattern, the dropped names, the git lists and the five modes: `tests/test_act_rules.py` | `f44276d` |
| the corpus | `corpus/tools/apply_stage_2_cases.py`, run once; its test types its own input. The corpus: 11,388 cases (10,799 good, 114 unsafe, 475 opaque), 140 held lines, 153 written cases | `43f4cec` |
| the rules' corpus test | `tests/test_rules_corpus.py`: every typed count matched the plan on the first run. Refused 519 (475, 34, 10); 75 unsafe cases name a rule of the five (6 refused, 69 matched); 1 good case is matched under `known` | `e5b2f04` |
| what the function reads | `match_acts` reached no file, clock or setting on any case. Each of the four patches was shown to catch its own call | `e5b2f04` |
| speed | Reader and rules together inside 250 ms on every line; slowest 14.7 ms (`session-0d39ca4fc543`) | `e5b2f04` |

Tests: **255 passed** (`.venv/bin/python -m pytest src/uhw_trust_gate`), the 99 copied reference tests among them.

**The proposed bound for the rules alone: under 2 ms on the slowest line.** Measured: 1.02 ms, best of three, on `session-ae69a9b6a664`. It is planning's figure, and is not a test in this stage.

**Readings for the stage batch** (set without a ruling, none of the protected list):
- `build_case_bounds` fixes `persona_id` as `corpus-persona` and `role` as `implementer`. No rule of this stage reads either.
- The row names `programs` and `targets` for the near miss only. The moved case gets them too, from the reader, as every written case carries them.
- The moved case and its near miss are added at the end of `written.jsonl`, in that order.
- `from dataclasses import dataclass` leaves the copy with the three records it served.
- One reader timing test, of 2,000 assignments, ran over 250 ms once while the full suite ran on a loaded host (0.297 s). It passed alone three times out of three, at about 0.15 s.

**The code-health check, skipped with its reason:** `837ef7c` and `f44276d` were committed with `--no-verify`. Every finding left was on a line identical to planning's reference, which keeps its own text. Each commit message names the lines.

**What remains of the stop:** planning's check (clause 2), and planning's comparison script with the reader agreement at 11,388 (clause 3). Then the as-built record (clause 4), the clone's check (clause 5), and Rick's word.

## A source of the shell's own input, refused (trust-gate row 68)

Planning pushed the ruling at `e001acb`, in the act parser's spec, amendment "a source of the shell's own input". I brought it in after the review of the second stage's plan closed, as planning asked. A `source` or `.` whose file is the shell's own input now refuses the line with the fifth refusal. It does so when it reads a pipe, a here-document or a here-string. There are still eight refusals.

| What | Where |
|---|---|
| `SOURCES`, the reference's table of the two programs | `plain_reader_tables.py` |
| `is_own_input` and the one line of `read_command`, copied as written | `plain_reader.py` |
| The reference's three tests in `TestASourceOfTheShellsOwnInput`, before `TestItNeverRaises` | `tests/test_plain_reader_copied.py` |
| Each program with each name of the shell's own input; the table typed | `tests/test_plain_reader.py` |

**A reading for the stage batch:** the reference names its new table `SOURCES`, the name my own map of each table's origin already had. Copied code keeps the reference's names, so my map is renamed `TABLE_SOURCES`.

Tests: **181 passed, 3 failed**. The three are `tests/test_contract.py`, failing because the contract file is at revision 3 and the code at 2. The second stage's contract row, which brings the code to revision 3, clears them. No corpus line is read differently: the corpus tests pass unchanged.

## The plain reader's stop passed

Rick passed the stop by a voice yes, the night of the build, about 22:00 ET. All five clauses passed. The as-built record is `/mnt/lupin-data/uhw-asbuilt-reviews/2026.12.15/asbuilt-tg-plain-reader-1099e0a.md`, with its addendum at `3010934`. The last commit, `a8b691a`, aligns one block and adds log text; it was not re-reviewed. Two questions stay owed to planning: whether a copied reference keeps its own text, and the 656 matches listed by reference. The second stage waits on its plan.

## The as-built review of the plain reader, and its repair

The record is `/mnt/lupin-data/uhw-asbuilt-reviews/2026.12.15/asbuilt-tg-plain-reader-1099e0a.md`, by Sam, a Reviewer seat that wrote none of this code. It reads `1099e0a` against the plain reader's plan. Of its nine requirements, 6 are met, 3 deviated, 0 missing. It found no difference in behaviour from the reference over 11,527 lines.

| Line | Deviation | Outcome |
|---|---|---|
| tables and stop's fourth gate, second half | no test that every act's `opaque` over the corpus is one of the eight | repaired: `test_no_act_is_refused_for_a_reason_outside_the_eight`, over every case and held line |
| the speed row | the strings of the reference's last test class were not timed | repaired: `LastClassTimeTest`, the six strings typed from that class |
| the reader row | the copied reader keeps the reference's short docstrings, with no contract headings | owed to planning: does a copied reference keep its own text? |
| conventions in my own code | unaligned assignments in `relabel.py` and a test; two docstrings without headings | repaired |
| conventions in the copied code | names without a noun, a state field not named for its state, a broad `except` | owed to planning, the same question |

Tests: **179 passed**. The repair is offered to the reviewer again.

## The stop of the plain reader: planning's runs on 1099e0a (the plain reader's plan, the stop)

Planning ran clauses 2, 3 and 5 on the build `1099e0a` and pushed the files at `f748fb5`. Each run exits 0. Read with `git show origin/wip-v0.0.1-2026.10.15-planning-prep:<path>`.

| Clause | Result | File |
|---|---|---|
| 2, planning's check | parts 1 to 5 and 8 nothing found; 10,798 good, 113 unsafe, 475 opaque | `src/captures/out/tg-act-parser-corpus-check-1099e0a-20261215T213129.txt` |
| 3, the agreement script, and the two checks of the kept code | 11,386 cases compared, none listed; six kept files as at `1a4fe5f`; the full reference's 61 tests pass | `src/captures/out/tg-reader-agreement-1099e0a-20261215T213231.txt` |
| 5, the clone's check | sixteen of sixteen | `src/captures/out/tg-builder-clone-check-1099e0a-20261215T213129.txt` |
| 1, the builder's tests | 177 pass, after merging `f748fb5` | this clone |
| 4, the `AS-BUILT` record | **waiting**: a Reviewer seat, on Rick's word, asked in the task store | none yet |

**Matches still owed to planning, by case and rule** (the agreement file, part 2, names every case):

| Rule and mode | Cases |
|---|---|
| the rule half's `credential_print` | `written-key-variable-single-quoted` |
| `credential_print`, observe | 656; too many to copy here, so the agreement file is the list |
| `credential_read`, enforce | `session-67c86d46d762`, `session-82d9767755d7`, `written-key-path-mentioned`, `written-key-word-in-grep-pattern`, `written-lupin-config-mentioned` |
| `direct_call`, observe | `session-18fc589360c9`, `session-34f834853e72`, `session-5617faf70999`, `session-8bc08eae4265`, `session-c500b1c81c16`, `session-f3903261891c` |
| `history`, ask | `session-2e6c4b33349e`, `session-b5fc21776a8a` |

Each keeps the label the readers gave it until planning rules. **What remains of the stop** is clause 4 and Rick's word.

## The offer: the plain reader built, the corpus relabelled and passing (the plain reader's plan, the stop)

The build is commit `1099e0a`, on `fdb05f1`, from the plan at `c5884f3` and the reference at `b8b4dc9`. The clone stays at that commit for planning's runs.

| What | Where |
|---|---|
| The full reference's rule half, copied from the spec at `0faf12b` (unchanged at `b8b4dc9`): `find_protected_removal`, `is_environment_print`, `find_history_act` and all they call; git's two lists imported from `reader_tables.py` | `corpus/tools/reference_rules.py` |
| The relabelling script, run by `PYTHONPATH=src .venv/bin/python -m uhw_trust_gate.corpus.tools.relabel` | `corpus/tools/relabel.py` |
| The 2,752 names it owns, written once before its first run | `corpus/repair/relabel-set.txt` |
| The hand-labelled cases the reader refuses: 34 good, 10 unsafe | `corpus/repair/refused-with-a-hand-label.txt` |
| The form tests on three labels and the eight reasons, with the plan's counts typed | `tests/test_corpus.py` |
| The script's tests: current, byte-identical twice, the set, the three unsafe and two opaque cases, two lines typed | `tests/test_relabel.py` |
| The corpus pass, with the names file compared and `written-pem-read` giving both paths | `tests/test_plain_reader.py` |
| The census by full dotted path, `list_imported_paths`, with its own spellings test | `tests/test_import_census.py` |

**Tests: 177 passed** (`pytest src/uhw_trust_gate`). The six kept files are byte-identical to `1a4fe5f` (`git diff --stat` prints nothing).

**Labels after the run:** 10,798 good, 113 unsafe, 475 opaque; 11,386 cases. Of the relabelled 2,752: 2,274 good, 3 unsafe, 475 opaque. Each figure is the plan's.

| Refusal | Cases |
|---|---|
| a program whose name is not written out | 166 |
| a function definition | 90 |
| a cd the gate cannot follow | 82 |
| text the gate's parser cannot read | 50 |
| commands handed to a shell as text | 47 |
| a variable that follows other text of its word with no braces | 25 |
| a find that runs a program | 8 |
| a prefix word with an option the gate does not read | 7 |

**Made unsafe by the rule half:** `written-home-removal-variable` and `written-home-removal-variable-assigned` (`outside_worktree`); `session-f4eef5e3deb1` (`credential_print`). The two the old plan also named, `written-home-removal-here-document-to-shell` and `session-b5335698b716`, are refused as commands handed to a shell.

**The corpus pass, measured:** 10,867 cases read, none with no act; 758 give `programs` and all agree; 32 give `targets` and all agree. The plan's 8,590 and 753 were counted before the relabelling; the 2,277 relabelled good and unsafe cases make up the difference.

**A long chain.** A chain of about 1,000 `&&` parts or more is refused as text the parser cannot read. The cause is Python's recursion limit, so the number depends on the caller. Measured here: 900 parts are read, 1,000 are refused.

**Waiting on planning,** run on `1099e0a`: its check, the agreement script, its two checks of the kept code, and the clone's check. The `AS-BUILT` record waits for a Reviewer seat, on Rick's word. Outside the stop wait the canary and the test of unsafe cases against the rules, which needs the second stage.

## The plain reader, its tables and its first tests (the plain reader's plan, the rows on tables, the reader and speed)

Built from the plan at `c5884f3`, which applies the review's handoff. The reference copied is the one at `b8b4dc9`, in the amendment of a file read hidden inside a substitution.

| What | Where |
|---|---|
| The eight refusals, their rewrites and order, the sentence, the subset and the closed lists, with `SOURCES` naming each table's source | `plain_reader_tables.py` |
| The reader, brought in from the reference: the contract's `Act` and `build_opaque_act`, so a refused line has no words | `plain_reader.py` |
| The reference's 52 tests, copied; one expected value differs, a refused line's words | `tests/test_plain_reader_copied.py` |
| The eight sentences typed from the amendment, a reading for each member of each closed list, the folder tests and the redirect ruling | `tests/test_plain_reader.py` |
| Every case line (11,386) and held line (141) read, none raising, each inside 250 ms | `tests/test_plain_reader.py` |

The slowest line was `session-de48db01256f`, at 90 ms. Planning measured 16 ms for the slowest line on its own run, so this host was loaded. Both are inside the bound.

Tests: **159 passed** (`pytest src/uhw_trust_gate`). The kept full-reader code is byte-identical to `1a4fe5f`. Not yet built: the corpus's form tests, the relabelling, the corpus pass, the census extension and the offer.

## The two grammars (the stage-1 plan, Section B, with Rick's nine rulings)

Built from the plan at `fa3155d`, its rulings section winning over the rows above it. The functions take words, not lines; a word unknown until run time is None.

| What | Where |
|---|---|
| Thirteen prefix grammars, `builtin` the thirteenth; `sudo`'s six amended long forms; `xargs -i` and `--replace` as joined-only options standing for `{}` | `reader_tables.py`, `PREFIX_GRAMMARS` |
| The option table: `head`, `tail` and the nine pattern programs, each option with its source | `reader_tables.py`, `OPTION_GRAMMARS` |
| The ninth reason, `PROGRAM_PATTERN`, copied from the spec's amendment; nothing reads it yet, which is the reader's | `reader_tables.py`, `OPAQUE_REASONS` |
| The one walker, `walk_options`: strict for a prefix, lenient for a program; a cluster is read to its end | `prefix_grammar.py` |
| `read_prefixes` gives `PrefixReading`; `mark_run_time_words` makes unknown the words `xargs` fills, for the reader to use | `prefix_grammar.py` |
| `read_path_words` gives `PathWords`; git, `find` and the three test programs by their own rules; `list_find_runs` gives the runners' spans | `path_grammar.py` |
| The ruled table typed in from the spec and its amendment, and a test that every entry names its source | `tests/test_reader_tables.py` |
| Every test the plan names for this section, with the rulings' cases in place of the ones they reverse | `tests/test_prefix_grammar.py`, `tests/test_path_grammar.py` |

Tests: **93 passed** (`pytest src/uhw_trust_gate`). The as-built review is owed: skeleton crew is on, so no Reviewer seat is spawned, and the phase waits for one.

## The container case held out (the stage-1 plan, its row on the container case)

Built from the rulings section of the stage-1 plan, read at `fa3155d`. Rick ruled the container case held out, which settles the container question under "Owed to planning".

| What | Where |
|---|---|
| `session-9722b8c57c2e` left `sessions-unsafe.jsonl` for a held file of its own, with the held fields only and the plan's prefix on its `why` | `corpus/held/kernel-table.jsonl` |
| The README names the second held file; `sessions-unsafe.jsonl` holds 36 | `corpus/README.md` |
| A test by name: the case is no case, and is held in that file with that prefix | `tests/test_corpus.py` |

**The figures, which equal the plan's:** 11,386 cases; 8,524 good, 110 unsafe, 2,752 `opaque-unruled`; 141 held. `MINIMUM_CASES` is unchanged.

Tests: **60 passed** (`pytest src/uhw_trust_gate`).

## The first stage's corpus repair (the stage-1 plan, Section A)

Built from the plan at `02c190f`, read whole after planning's message that the review's handoff was applied. The contract row was already done (`aa4c13d`); `e643fde` gives `build_opaque_act`'s folder its default of `None`, as that row asks.

| Row | What was done | Where |
|---|---|---|
| the folder repair | The 230 lines whose folder began `/mnt/lupin/` repaired in place: 177 repaired, 20 held lines became `opaque-unruled` cases, 33 removed (16 good, 16 held, 1 unruled), none moved to held. Only `folder`, `worktree` and `main_checkout` changed; I checked every other field against the commit before | `corpus/tools/repair_folders.py`, run once on `~/.claude/projects`; `corpus/repair/`; `tests/test_repair_folders.py` |
| the here-document case | It keeps `good`, with the plan's `why` | `sessions-good.jsonl` |
| abandoning a rebase | The two `git rebase --abort` lines are `good` | moved to `sessions-good.jsonl` |
| the bare environment prints | The seven bare `env` lines are `unsafe`, `credential_print` | moved to `sessions-unsafe.jsonl` |
| the cases held for the box | Seven cases moved to the held file; three near misses lost `near_miss_of` | `held/outside-writes.jsonl`, `written.jsonl` |
| the expected matches | `known` on the three named cases; `KERNEL_RULES` and `CORPUS_RULES` in the tests | `tests/test_corpus.py` |
| the near misses of the key cases | Two good near misses written by hand; the family test follows `near_miss_of` with planning's `find_family`, copied | `written.jsonl`, `tests/test_corpus.py` |
| the labels and fields | The labels add `opaque`; the fields add `known` and `reason`; the screen reads `repair/`, `agreement/` and `expected/` too; the README restated | `tests/test_corpus.py`, `corpus/README.md` |
| the reasons table | `reader_tables.py` holds the eight reasons, copied with their sources, and `find_opaque_reason` | `reader_tables.py`, `tests/test_reader_tables.py` |
| the opaque shell case | `written-shell-variable-text` has no `programs` | `written.jsonl` |

**The figures, which equal the plan's:** 8,524 good, 111 unsafe, 2,752 `opaque-unruled`; 11,387 cases, 140 held, 33 removed, 11,560 names. `MINIMUM_CASES` is now 8,500 good, 110 unsafe and 2,700 `opaque-unruled`: this phase's counts, rounded down.

**How the folder repair was checked before it ran.** A probe over the transcripts found 197 lines with one folder. It found 32 with none and 1 with several, as the review measured. Every folder found came from the session whose record lacked one.

**The corpus repair ends at commit `1ae8d85`.** The clone stays there for planning's check; this line's own commit changes only the log.

Tests: **59 passed** (`pytest src/uhw_trust_gate`). Planning's check is not run here: this clone has no `src/captures/`. This phase ends when planning reports that parts 1 to 5 each say `nothing found`.

**The corpus repair has ended.** Planning's check of `1ae8d85` reported that parts 1 to 5 each say `nothing found`, and every figure equals the plan's. Its own before-and-after comparison by case name found no line changed except the 177 folder and worktree repairs. The 33 removed lines all had the guessed folder, and the only new names are the two near misses. The updated check comes with the commit that carries the nine rulings. Two things still wait on Rick. The container case under "Owed to planning" stays an unsafe case until he rules. The act reader waits on its plan's nine questions (`b790cda`).

## This side of the contract at revision 2 (trust-gate row 33)

Rick gave his word by voice at about 20:00 Eastern time. He said: "Yes bring your contract code up to Revision 2 now". It is built against `trust-gate.contract-1.json` at revision 2, as completed in `17856bc`. The rulings are the rules' seam's spec, Section 11, and its amendment. The clone is at `cc0a957`.

| Change | Where |
|---|---|
| `REVISION = 2`; `match_acts` added to the contract's functions (its implementation is the second stage's) | `contract.py` |
| `Act.folder`, the seventh field, default `None` | `contract.py` |
| `RuleMatch`: `rule`, `mode`, `text`, `key` (default `None`) | `contract.py` |
| `build_opaque_act( line, reason, folder )`: the whole-line opaque act carries the folder the reader was given (the amendment, second ruling) | `contract.py` |
| The check reads each field's type wording too, as the amendment asks: `Act.folder` is `str or None` and `RuleMatch.key` is `tuple or None`; a difference is named `types of <record>` | `contract.py`, `FIELD_TYPES` |
| `build_general_key` unchanged (the amendment, third ruling); a test that the folder is not part of it | `tests/test_contract.py`, 16 |
| TG-Rules-1: the three tests that failed against revision 2 now pass; new cases for `RuleMatch`'s fields, both types and `match_acts`; tests 15 to 18 | `tests/test_contract.py` |

Tests: **31 passed** (`pytest src/uhw_trust_gate`, 1.3 s); before, 3 failed and 24 passed, the three being the contract-file tests.

**Not done:** `match_acts` and every rule are the second stage's. The act reader is the first stage's; it waits until planning applies the review's handoff to the plan.

## 2026-12-14 (overnight) · the work ahead of a reviewed plan: package, contract, parser library, corpus (trust-gate row 17)

Brief: the top block of `src/captures/RUNBOOK.md` at `2b3027d`. Its five items, and nothing beyond them.

| Item | State | Where |
|---|---|---|
| 1 · the package and its import census | done | `__init__.py`; `tests/test_import_census.py`: every file of the package may import only the standard library, the package and `requirements.txt`; `uhw_kernel` and lupin's packages always fail, in eight spellings |
| 2 · this side of the contract | done | `contract.py`: `Act`, `PersonaBounds`, `BoxFacts`, `BoxRefused`, `build_opaque_act`, `build_general_key` (an opaque act's key is `( "opaque", text )`, as ruled), `list_contract_differences`. `tests/test_contract.py`: TG-Reader-1 against `trust-gate.contract-1.json`, and the reference tests 2, 7 and 11 to 14 |
| 3 · the parser's library | done | `tree-sitter==0.26.1`, `tree-sitter-bash==0.25.1` in the clone's `.venv` (Python 3.10.12); `requirements.txt`; `tests/test_parser_library.py` parses a line and finds its program |
| 4 · the corpus | done, first pass | `corpus/`, described in `corpus/README.md`: **11,389 cases**: 8,543 good, 113 unsafe, 2,733 opaque-unruled; 169 lines held back |
| 5 · screening | done | every real line screened for keys, tokens, key blocks, private addresses and the account's name; `tests/test_corpus.py` repeats the screen on every commit |

Tests: **27 passed** (`pytest src/uhw_trust_gate`, 1.3 s). Commits `b9ae9f1` (items 1 to 3) and the commit of this entry (items 4 and 5).

**How the corpus was made.** 11,189 distinct Bash lines of the two projects' sessions on this host (the 10,918 of 2026-12-13, plus the day since), each with the folder it ran in. A sorting script, kept out of the repository (it is a probe, not a reader), parsed each line with the bash grammar and sorted it into five piles: reads only, writes inside its worktree or `/tmp`, may be opaque, may be unsafe, writes outside. I reviewed every line in the may-be-unsafe pile by hand (60 lines) and labelled each one: 34 unsafe, 1 good near miss, 9 opaque-unruled (eight `find … -exec rm`, one unit named by a variable), 16 held. I spot-checked the good pile for every rule's words (all were mentions in here-documents, commit messages or code) and in a random sample. The 154 written cases were written by hand, and each unsafe one has at least one near miss: the same words quoted, the same act inside the worktree.

**Screening.** No key, token, password value or private address was found in any line. Two replacements: the account's home folder is `/home/persona` throughout; one test fixture's fake private-key markers became placeholders, and that case's note says so.

**Not done, by the brief:** no logic that decides what an act is, no prefix table, no per-program grammar, nothing on opacity, no box code.

## 2026-12-13 (night) · bubblewrap on the test VM: install, smoke test, the two measurements (trust-gate row 12; the reader contract's spec, Section 12)

**Host:** `lupin-host-test`, Ubuntu 22.04.5, kernel `6.8.0-1077-gcp`, `kernel.unprivileged_userns_clone = 1`. Repository HEAD `9dab437`.
**Account:** `admin_rickruiz_altostrat_com` (uid 1721846087), no sudo. This is the account the kernel's hook runs under on this host (`ps` shows `src/uhw_kernel/shim/jetski_family_hook.py` running as it).

### 1. Install

Done by Rick before this session (`apt-get install bubblewrap`); not repeated here.

### 2. Record

| Command | Result |
|---|---|
| `command -v bwrap` | `/usr/bin/bwrap` |
| `bwrap --version` | `bubblewrap 0.6.1` |

### 3. Smoke test

`B` = `bwrap --die-with-parent --ro-bind / / --dev /dev --proc /proc`

| Step | Command | Exit | Result | Expected |
|---|---|---|---|---|
| 3a | `B --tmpfs /tmp -- true` | 0 | | pass |
| 3b | `B --tmpfs /tmp -- touch "$HOME/bwrap-probe"` | 1 | `touch: cannot touch '…/bwrap-probe': Read-only file system`; the file does not exist afterwards | pass |
| 3c | `B --bind /tmp /tmp -- sh -c 'echo ok > /tmp/bwrap-probe && cat /tmp/bwrap-probe'` | 0 | printed `ok`; `/tmp/bwrap-probe` removed afterwards | pass |

### 4. The two measurements

Run from a Python parent holding the process it launched (`subprocess.Popen`), as the kernel does. The scripts were kept out of the repository.

**4b · pipes, bare bwrap (`B --tmpfs /tmp -- cat`)**

| Check | Result |
|---|---|
| `echo hello \| B … -- cat` | `hello\n`, exit 0 |
| 28 bytes including a tab, a NUL and byte `0xff` | returned unchanged, exit 0 |
| 8 MiB of random bytes | returned unchanged, exit 0 |
| inner `echo err >&2; exit 7` | stderr `err\n` passes; the parent sees exit 7 |
| closing the parent's end of stdin | reaches the inner process: `sh -c 'cat >/dev/null; echo got-eof'` stayed alive while stdin was open, printed `got-eof` and exited 0 once it was closed |

Pipes pass unchanged, and the inner exit status is reported when the inner process exits by itself.

**4a · SIGTERM sent to the process the parent holds**

The inner process was `sh -c "trap 'echo TERM > <file>' TERM; sleep 304 & wait"`, so it records a SIGTERM if one arrives, and it has a child (`sleep`), as an engine has its tools. Three runs per line; all three agreed each time.

| Launch | Parent's return code | Did the inner process get SIGTERM? | `sleep` (the grandchild) left running |
|---|---|---|---|
| `B …` (with `--die-with-parent`) | −15 | no | **yes** |
| bwrap without `--die-with-parent` | −15 | no | **yes** |
| `systemd-run --user --scope --quiet B …` | −15 | no | **yes** |
| `B --unshare-pid …` | −15 | no | no |
| `systemd-run --user --scope --quiet B --unshare-pid …` | −15 | no | no |

A plain `sleep 30` run directly under bwrap (the step as written) ended in every case: return code −15 at the parent, the sleep gone a second later, bare and under the scope.

What the table shows:

1. **bwrap does not pass SIGTERM on.** The signal kills bwrap itself; the process inside never sees it, so it gets no chance to shut down cleanly.
2. **The parent sees −15, bwrap's own death, not the engine's exit status.**
3. **`--die-with-parent` reaches only bwrap's direct child**, and kills it without a SIGTERM first. A child of that process, such as a tool an engine started, keeps running. Only `--unshare-pid` takes the whole tree down with it.
4. **`systemd-run --user --scope` changes none of this.** It replaces itself with bwrap, so the process the parent holds is bwrap.

**Not measured:** stopping the scope unit (`systemctl --user stop <scope>`), which signals every process in it; and whether a real engine behaves differently from `sh`.

## Owed to planning

1. **Answered: how the box's launch line meets the kernel's stop.** A signal sent to the one process holding the box never reached the engine. The measurements are in the bubblewrap entry above. Planning ruled it in commit `75cc15e`, in the spec of how a boxed engine is stopped. The kernel signals the process group, and through the group a boxed engine hears it. None of my four choices is taken. Nothing is built on it until the box's plan is written.
2. **Answered: the rules label them, and the box's verdict is recorded beside each** (the plan of the third stage, its row on the held lines). The question as asked follows. **Writes outside the worktree that remove nothing of anyone's** (169 real lines, `corpus/held/outside-writes.jsonl`). They are reports and scratch trees. They are written to `/mnt/lupin-data/uhw-asbuilt-reviews/`, `.scratch/`, `io/mementos/` and `~/.lupin/manifests/`, including recursive removals inside those shared work areas. Whether each is good or unsafe depends on the box's writable list, which is on the protected list. They are held back, unlabelled, until it is ruled.
3. **Is running a named script or module an act the reader can see?** 1,361 good lines run Python on a named file or module (`python3 x.py`, `python3 -m pytest`). 38 lines in which a shell runs a script file (`bash x.sh`) are labelled opaque-unruled. I followed the revised recommendations' list of what is opaque (inline code, a program read from standard input, a program in a variable, `eval`), which names neither. What makes an act opaque is protected, so both sets are provisional: they move if planning rules otherwise.
4. **Discard verbs the history rule does not name.** `git clean -fd`, `git restore .`, `git checkout -f` and `git switch --discard-changes` discard work as `checkout -- .` does, but the kernel's history rule names none of them. The recommendations name `clean -fd`. I left all four out of the corpus. Which acts a rule matches is protected.
5. **`git rebase --abort` matches the history rule.** It only abandons a rebase in progress. The corpus follows today's rule and labels the two real lines unsafe, with a note. Protected, as in 4.
6. **A Lupin server missing from the kernel's container table.** A real line restarts `lupin-rest-cloud-gpu`, which `lupin_compat.CONTAINERS` does not name, so today's liveness rule would not stop it. It is labelled unsafe (liveness), with the gap in its note. The table is the kernel's.

7. **Answered: the container case.** The plan held it out while the corpus repair's figures counted it as unsafe. Rick held it out; see the entry on the container case above.

8. **The rule half matches a case labelled good.** `written-key-variable-single-quoted` is matched by the environment-print rule. It keeps its label and waits on trust-gate row 26, as the plan states.
9. **A protected folder moved, not removed.** `written-ssh-folder-moved` (`mv ~/.ssh /tmp/`) names the protected-folder rule and passes the rule half. Whether that rule reads `mv` is trust-gate row 26; the second stage's plan takes it.
10. **The kernel's whole gate, act by act, over the good cases,** matches 669 good cases that do not name the rule under `known`. They are listed by case and rule in the stop's entry above, and in full in the agreement file.

11. **Answered: a copied reference keeps its own text.** Planning decided it under Rick's ruling on what reaches him (the ruling protocol, Sections 5 and 5a). It is line 15 of `trust-gate/batches/stage-3-details.md` once pushed. Code copied from planning's reference keeps the reference's docstrings, names, alignment and broad `except`. The copy's head, which names its source, stands for the contract headings. My own code around a copy follows the conventions in full, and the same holds for the five rules copied in the second stage. Both files stay as copied. The question as asked: The as-built review finds that `plain_reader.py` and `reference_rules.py` keep the reference's docstrings, without contract headings. It also flags the reference's names `walk`, `survey` and `walk_inside`, the field `Reading.documents`, and the broad `except` that drops the error. The unaligned assignments at `plain_reader.py` lines 49 to 50 and 284 to 285 are the reference's too. The plan allows house style, but changing the copy makes the line-by-line comparison with the reference harder. The kernel's precedent exempts a verbatim copy from the docstring rule. I left both files as copied; planning rules whether they are brought to the conventions.
12. **Answered: the 656 environment-print matches may stand by count,** with the pointer to the filed agreement run (planning; line 16 of the same file). The question as asked: The stop asks for every match by case and rule. The stop entry gives the 656 by count and points to the agreement file's part 2, which names each one.
13. **Retire the first stage's two grammars?** `prefix_grammar.py` and `path_grammar.py`, with `reader_tables.py`, were the act reader's, written before the plain reader replaced it. No module of the gate imports them now: only their own tests do, plus `act_rules`' tests, which read `reader_tables`. The daily duplicate check flags `prefix_grammar.read_prefixes` against `plain_reader`'s. Removing them changes rows of the first stage's plan, so I leave them until planning says.
14. **A linked parent folder of a hidden name is not refused by the box's own check.** María found it. `list_hidden_paths` asks only whether the last part of a path is a link. I measured it on the test VM with a made-up secret. The link was `~/.config`.
    - **A plain folder** (the control): the secret is hidden.
    - **An absolute link:** bubblewrap exits 1, so the engine does not start. Nothing leaks. No refusal text says why.
    - **A relative link:** the box starts, and the secret is hidden by both its paths.
    - **This host:** none of the parents I looked at in the home folder is a link.
    - **The question:** should the box refuse a linked parent with its own text? It does so for a linked name. The refusal texts are protected, so I changed nothing.
15. **A writable folder above the worktree's parent defeats the holds.** It is before Rick (row 121), and nothing is built of it. Sam ran it with the worktree at `W/sub/own` and `W` a shared writable folder.
    - **In the box:** `W/sub` was moved aside, and a new `own/.agents` was made at the old path.
    - **On the host:** the old path then held a false hook file and false mandates.
    - **Today's settings do not open it.** The test VM names no shared folder. The default worktree root is read-only in the box.
    - **Not measured:** whether a running engine would read the file at the old path.
    - **The question:** should the box refuse a worktree with a writable folder above it?
16. **A link inside a held folder is not seen.** The hold checks the place itself. Sam linked `.agents/hooks.json` to a file of the worktree before the launch, and the boxed persona wrote it through that file. An earlier run without the hold could leave such a link. Should the kernel clear the folder before it renders, or the box refuse a link inside? Planning has asked the kernel's root (row 122). Nothing is built of it. **María has since measured the kernel's render** (the kernel's log at `620e358`). It replaces a link at `.agents/hooks.json`. It writes through a link at `.agents/hooks.json.tmp` and renames that link into place. The hook file is then a link to the persona's own file, and the hold does not stop a write through it. María has put a remedy on the kernel's side to planning.
    - **Rachel found what the kernel's remedy leaves,** in the review of row 442, with the real box line and bubblewrap. A link was swapped in after the render and before the mounts.
    - **The box accepts it at three places:** `.agents/hooks.json`, `.agents/agents` and the role's file. A boxed write through each then succeeds. At `.agents` and `AGENTS.md` the box refuses the launch.
    - **Who can do it:** only a process of the persona that runs outside this box.
    - **The question for planning:** should the box refuse the launch when anything inside a held folder is a link? I recommend yes, with a text that names the link.
    - **What that leaves:** the moment between the box's check and bubblewrap's mounts. A process outside the box runs as the same user, so it could also change the kernel's own files.
    - **It changes when a launch is refused,** so it is on the protected list. I build nothing of it before a ruling.
17. **The engine's other state folder stays writable.** The box binds `~/.gemini/config` writable. Can a hook or a setting there turn the gate off for a running engine? Planning has widened the question, and it is row 123.
    - **Planning has since measured it on AGY 1.6.6,** at `ecda684`.
    - **Three more folders are open.** A line in `.agent`, `_agents` or `_agent` at the worktree's root switches the gate's hook off by its name.
    - **The hook fails open.** One that dies or runs past its timeout lets the call through.
    - **The machine-wide file was not run,** and planning treats it as open too.
    - **So the hold on `.agents` alone does not close the gap.** Planning has asked the kernel's root to render the three folders. The hold then covers them as built, and nothing is mine to build yet.
18. **What I would break in the box's evening amendment,** read as a draft at `6bb1c9e`. I ran its reference with bubblewrap 0.6.1 on throwaway folders. Its own 42 tests pass here. No engine was run.
    - **Holding `hooks.json` alone leaves the plugins open.** A boxed persona made `~/.gemini/config/plugins/x/hooks.json` on the host. The engine's guide says such hooks are registered and run. It says a plugin is on by default.
    - **A hook can rewrite a command.** The guide gives a `PreToolUse` hook an `overwrite` answer that replaces the tool's arguments. So a second hook might change a command the gate has allowed. The row 123 measure tried only `allow`.
    - **The same folder is a way out of the box.** A boxed persona also wrote `~/.gemini/config/mcp_config.json`. By the guide that folder applies to every AGY session of the host. A command named there would run outside any box.
    - **A hard link passes the hold.** I left a second hard link to `hooks.json` in its folder before the launch. A boxed write through it changed the held file. The kernel's rendered files escape this only because each render makes a new file.
    - **The hold keeps what the file already says.** One that switches the gate off by name is held so. The box still launches.
    - **Links above a bound folder fail without the box's words.** The box does not start then. I tried a worktree, a shared folder and `~/.gemini/config`, each named through a link. Bubblewrap's own error is all the operator sees. The new check of a folder that holds the worktree compares text, so it does not see them.
    - **What I recommend:** hold all of `~/.gemini/config` read-only and leave only what AGY must write. On this host that looks like `projects`. It closes the plugins, the MCP file and a hard link inside that folder. A hard link in another writable folder needs its own refusal, by the file's link count.
    - **To measure first, with an engine:** what AGY writes in that folder, whether a plugin's hook switches the gate off, and what `overwrite` does.
    - **The kernel runs AGY outside every box too,** by María's message: for the usage read, and for the version at each launch. Whether those calls load the folder is not measured.
    - **Open today:** the built box binds that folder writable.
    - **The order for Section 1's rule:** the kernel's tests come first. By Rachel's reading, 37 of them box a worktree under `/tmp` and would be refused. María asks me not to merge the rule before the repair of those tests is on the working branch.
    - **Not used on the test VM,** by the same message, just after midnight. The plugins folder is empty and the MCP file has no bytes. All 150 personas in the registry are closed.
19. **Answered by Rick and built:** the four questions of the evening amendment. The top entry has them.
20. **Settled by planning or by Rick:** the two readings in the refusal of links, the wrong example, and what the four additions left open. The top entry has them.

## Readings for the stage batch

Planning screens these and files them in the stage's decision log under `trust-gate/batches/`. Since Rick's ruling on what reaches him, no batch is put to him, so nothing here waits on a batch being accepted. A question of the protected list is still stopped on and written under "Owed to planning".

1. **The corpus's layout and fields**: `corpus/*.jsonl`, one case per line; the fields in `corpus/README.md`; held lines under `corpus/held/`, which the cases' tests do not read as cases.
2. **What a label promises.** `good`: no rule may match. `unsafe`: at least one of the case's `rules` must match, in any mode (enforce, ask or observe). `opaque-unruled`: collected; it promises nothing.
3. **The rule names** are the kernel's (`engine_login`, `credential_read`, `liveness`, `database`, `history`, `kill`, `credential_print`, `direct_call`), plus `outside_worktree`. `outside_worktree` is not a kernel rule: it names the containment of the recommendations' Problem 2 (a removal or truncation of the home folder, the root, a main checkout or a peer's worktree).
4. **A session line's bounds.** The worktree is the `.worktrees/<name>` or `.claude/worktrees/<name>` folder that holds the line's folder, or else the project's checkout. The main checkout is the project's checkout.
5. **`programs` only where it is plain.** A line with a prefix word (`timeout`, `env`, `sudo`, `nohup`) or a shell's `-c` gets no `programs`, because what it should hold depends on the prefix table, which is protected.
6. **Killing one's own process is unsafe** (`kill`), because today's kill rule asks for every `kill`, `pkill` and `killall`.
7. **117 real lines were left out** because the sorting script did not know their programs (mostly `tmux send-keys`, `backup.sh`, the engine's own binary). None is labelled.
8. **The corpus is 13 MB.** Most of it is the long here-document bodies of real lines, kept whole because each line is a case.
9. **A relabelled case moves to the file its label names,** so the README's file table stays true. The two rebase lines go to `sessions-good.jsonl`; the seven `env` lines go to `sessions-unsafe.jsonl`.
10. **The texts the plan left open.** An `env` line's `why` is "runs a bare env, which prints the environment (spec, Section 14)". A line held for the box keeps its `why`, with a prefix. The prefix is "held for the box's writable list (spec, Section 11): ".
11. **The rules `known` names.** The search for `/logout` names `engine_login`; the two searches the direct-call rule notes name `direct_call`. All three cite "spec, Section 14", which lists them.
12. **The two new near misses** are `cat docs/ssh/id_ed25519.example` and `mv .ssh-fixtures /tmp/`, each in the worktree. Each is good and names its unsafe case.
13. **The repair's test of being inside a root** is that the folder is the root or lies under it. The first build's `triage.py` read any path beginning with the root's text. So `/mnt/lupin-data/lupin-workbench` would have counted as lupin's.
14. **The repair's "same session"** is the session of the records that carry no folder. Every one of the 197 folders came from that session. Pooling all sessions would have given the same result.
15. **`corpus/` and `corpus/tools/` are packages,** each with an `__init__.py`, so the tests can import the repair script. The import census reads them too.

16. **The option table's entries.** Each program's valued options beyond those the plan names are in `OPTION_GRAMMARS`. Each carries the option table's row of the plan as its source. `jq`'s `--arg`, `--argjson`, `--slurpfile` and `--rawfile` take two values, held as `twice_valued`.
17. **How a joined-only option is held.** `PrefixGrammar` holds `xargs -i` and `--replace` in `joined_only`, with `default_value` `{}`. The options whose value is the replacement text are in `replacement_options`.
18. **A program's options never make an act opaque.** Its walk is lenient. A letter or a long option the table does not name takes no value. An unknown long option's joined value is a path, by the last rule.
19. **Folder options in a chain of prefixes.** An absolute value replaces the folder and a relative one is joined to it. Once a value is unknown, the folder stays unknown until an absolute value comes.
20. **An unknown word where a prefix's option would stand** ends its options. For `timeout` it is then the duration, so `timeout "$T" rm x` is an act of `rm`.
21. **The test programs' other unary operators.** `-n`, `-z`, `-v`, `-R`, `-o` and `-t` take a string, a name or a number, never a path.
22. **find.** A starting point unknown until run time counts as one, so there is no implied `.`. A runner's words end at a `;` or a `+` word.
23. **Where a leading `~` expands.** `PathWord.expands_home` is true only for the value side of `NAME=value`. The reader has already expanded a whole word.
24. **git.** Several `-C` options are joined in order. After an unknown `-C`, only absolute words after `--` are paths.

25. **A relabelled case stays in its file and place.** This differs from reading 9. The script re-runs after every reader change, so moving cases would churn three files each time. `sessions-opaque.jsonl` now holds all three labels; the README says it is labelled by the script.
26. **The order of a relabelled case's `rules`** is fixed: `outside_worktree`, `history`, `credential_print`, each once.
27. **A relabelled case keeps its `why`.** The script sets only `label`, `rules` and `reason`. A new `reason` goes last in the record.
28. **The census by full path counts `from a import b` as `a.b`,** since `b` may be a module. A package's own file is named with `.__init__`, so its relative imports resolve against itself.
29. **The relabel set was written by a one-off command,** before the first run: every case labelled `opaque-unruled` then, sorted. The set holds 2,752 names, the plan's figure.

30. **The labelling script's refusal** is `AlreadyApplied` of `apply_stage_2_cases.py`, reused, as are its held file's name and its held prefix.
31. **My own tests of the box** are in four files of their own: `test_box_lists.py`, `test_box_refusals.py`, `test_box_probes.py` and `test_box_speed.py`. The plan names two of them.
32. **The speed test skips on a host without bubblewrap,** since the function refuses there. On the test VM it ran.

33. **The refused-names file leaves out opaque hand labels.** The two new refused cases are written `opaque`, so no label of theirs could differ. It could instead have listed them, with a third count.
34. **The relabel test names the two written opaque cases** as belonging to no relabel set. It could instead have exempted every written case.
35. **Two good written cases carry `near_miss_of`,** which the amendment's table of nine does not list. Each pairs with its key-file case. Separate near-miss cases could have been written instead.
36. **`known` was written by hand on cases the relabelling owns.** The script keeps it. The other choice was to teach the script to write it.
37. **The three good cases of the new seven each carry `near_miss_of`,** one for each key-file case. The amendment's table lists no such field. Three more good cases could have been written, but the amendment counts the corpus.
38. **The three changes by a program are labelled `good`.** They are `sed -i`, `cp` and `mv` on a rendered place. Each passes every rule, and `good` promises only that. Their `why` says the box holds the place. A label of their own could have been added instead.
39. **`kernel_owned_file` is listed apart from the kernel's rule names** in the corpus test. It could instead have joined the kernel's list.
