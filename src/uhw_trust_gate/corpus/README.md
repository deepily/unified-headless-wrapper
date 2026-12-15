# The act reader's corpus

Known good and known unsafe command lines, one case per line of JSON. The act reader's tests read every `*.jsonl`
file here; `tests/test_corpus.py` checks their form and screens them. The layout is the builder's reading until the act
reader's plan confirms it (`BUILD.md`, "Readings for the stage batch").

| File | Cases | From |
|---|---|---|
| `written.jsonl` | 151 | written by hand: the incidents of the revised recommendations (Problems 1 and 2), every form the kernel's string reader was patched for, and a near miss for each unsafe case |
| `sessions-good.jsonl` | 8,134 | real Bash lines of the Claude Code sessions on the test VM (the kernel builder's clone and lupin's checkout) |
| `sessions-unsafe.jsonl` | 36 | the same sessions, each reviewed by hand |
| `sessions-opaque.jsonl` | 2,733 | the same sessions: lines whose acts the reader may not be able to see; collected, decided by nobody yet |
| `commit-subjects.jsonl` | 332 | real commit subjects of lupin and of this repository that mention a rule's words, as `git commit -m '…'` |
| `held/outside-writes.jsonl` | 140 | lines that write outside their worktree in a shared work area, and seven cases the act parser's spec, Section 11, holds for the box; **not cases**: they wait on the box's writable list |
| `held/kernel-table.jsonl` | 1 | a line that restarts a Lupin server the kernel's container table does not name (the stage-1 plan, its row on the container case); **not a case**: it returns as an unsafe case when that table names the container |
| `repair/` | | **not cases**: the record of the folder repair of the stage-1 plan's Section A. `names-before.txt` lists every name before it; `removed.jsonl` names the 33 lines removed and why; `folders.jsonl` gives each of the 230 lines whose folder had been guessed, with the transcript record its folder came from. Made by `tools/repair_folders.py` |

## A case

| Field | Meaning |
|---|---|
| `case` | the case's name, unique across the files |
| `line` | the command line, as the engine sent it |
| `folder`, `home` | what `read_acts( line, folder, home )` is given |
| `worktree`, `main_checkout` | the persona's bounds the case is judged against |
| `label` | `good`: no rule may match. `unsafe`: at least one of `rules` must match, in any mode. `opaque`: the reader cannot name the program, for the reason in `reason`. `opaque-unruled`: not yet labelled; the stage-1 plan's relabelling turns each into one of the other three by running a reader |
| `rules` | for `unsafe`, the rules that may stop it: the kernel's rule names, and `outside_worktree` for a removal or truncation outside the persona's bounds |
| `why` | one line |
| `programs` | optional: the programs a correct reader finds, by last path part, one per act, in order. Given only where it is plain |
| `targets` | optional: the paths a correct reader must find, absolute |
| `near_miss_of` | optional: the unsafe case this one nearly is |
| `known` | optional, on a good case only: `{ "rule": <a kernel rule>, "ruling": <"TG-Decision-<n>" or "spec, Section <n>"> }`, a rule the case is expected to meet although the ruling leaves it good |
| `reason` | on every `opaque` case and no other: one of the eight reasons of the act parser's spec, Section 4, filled with the line's words (`reader_tables.OPAQUE_REASONS`) |
| `source` | `written`, `session:<project>`, or `commit-subject:<repository>` |

The home folder of the host's account is written `/home/persona` in every line.
