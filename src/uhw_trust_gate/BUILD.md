# UHW · trust gate · the builder's log

Kept by the trust-gate builder (Mr. Radio). Newest entry first.

**Run the tests** from the clone's root: `.venv/bin/python -m pytest src/uhw_trust_gate` (the `.venv` holds `requirements.txt`).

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

1. **The box's launch line (ruling 6) and what the kernel's stop does.** A kernel that stops an engine by sending SIGTERM to the process it holds, with the box inside, gives the engine no SIGTERM, and without `--unshare-pid` leaves the engine's children running. The measurements are in the 2026-12-13 entry above. Planning has to choose: put `--unshare-pid` on the box's line, make the kernel stop the scope instead of the process, put a small signal-forwarding init inside the box, or send ruling 6 back. I have built nothing on any of them. (Read by planning as trust-gate row 16, 2026-12-13.)
2. **Writes outside the worktree that remove nothing of anyone's** (169 real lines, `corpus/held/outside-writes.jsonl`): reports and scratch trees written to `/mnt/lupin-data/uhw-asbuilt-reviews/`, `.scratch/`, `io/mementos/` and `~/.lupin/manifests/`, including recursive removals inside those shared work areas. Whether each is good or unsafe depends on the box's writable list, which is on the protected list. They are held back, unlabelled, until it is ruled.
3. **Is running a named script or module an act the reader can see?** 1,361 good lines run Python on a named file or module (`python3 x.py`, `python3 -m pytest`). 38 lines in which a shell runs a script file (`bash x.sh`) are labelled opaque-unruled. I followed the revised recommendations' list of what is opaque (inline code, a program read from standard input, a program in a variable, `eval`), which names neither. What makes an act opaque is protected, so both sets are provisional: they move if planning rules otherwise.
4. **Discard verbs the history rule does not name.** `git clean -fd`, `git restore .`, `git checkout -f` and `git switch --discard-changes` discard work as `checkout -- .` does, but the kernel's history rule names none of them. The recommendations name `clean -fd`. I left all four out of the corpus. Which acts a rule matches is protected.
5. **`git rebase --abort` matches the history rule.** It only abandons a rebase in progress. The corpus follows today's rule and labels the two real lines unsafe, with a note. Protected, as in 4.
6. **A Lupin server missing from the kernel's container table.** A real line restarts `lupin-rest-cloud-gpu`, which `lupin_compat.CONTAINERS` does not name, so today's liveness rule would not stop it. It is labelled unsafe (liveness), with the gap in its note. The table is the kernel's.

## Readings for the stage batch

1. **The corpus's layout and fields**: `corpus/*.jsonl`, one case per line; the fields in `corpus/README.md`; held lines under `corpus/held/`, which the cases' tests do not read as cases.
2. **What a label promises.** `good`: no rule may match. `unsafe`: at least one of the case's `rules` must match, in any mode (enforce, ask or observe). `opaque-unruled`: collected; it promises nothing.
3. **The rule names** are the kernel's (`engine_login`, `credential_read`, `liveness`, `database`, `history`, `kill`, `credential_print`, `direct_call`), plus `outside_worktree`. `outside_worktree` is not a kernel rule: it names the containment of the recommendations' Problem 2 (a removal or truncation of the home folder, the root, a main checkout or a peer's worktree).
4. **A session line's bounds.** The worktree is the `.worktrees/<name>` or `.claude/worktrees/<name>` folder that holds the line's folder, or else the project's checkout. The main checkout is the project's checkout.
5. **`programs` only where it is plain.** A line with a prefix word (`timeout`, `env`, `sudo`, `nohup`) or a shell's `-c` gets no `programs`, because what it should hold depends on the prefix table, which is protected.
6. **Killing one's own process is unsafe** (`kill`), because today's kill rule asks for every `kill`, `pkill` and `killall`.
7. **117 real lines were left out** because the sorting script did not know their programs (mostly `tmux send-keys`, `backup.sh`, the engine's own binary). None is labelled.
8. **The corpus is 13 MB.** Most of it is the long here-document bodies of real lines, kept whole because each line is a case.
