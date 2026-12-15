# The act reader's corpus

Known good and known unsafe command lines, one case per line of JSON. The act reader's tests read every `*.jsonl`
file here; `tests/test_corpus.py` checks their form and screens them. The layout is the builder's reading until the act
reader's plan confirms it (`BUILD.md`, "Readings for the stage batch").

| File | Cases | From |
|---|---|---|
| `written.jsonl` | 151 | written by hand: the incidents of the revised recommendations (Problems 1 and 2), every form the kernel's string reader was patched for, and a near miss for each unsafe case |
| `sessions-good.jsonl` | 8,134 | real Bash lines of the Claude Code sessions on the test VM (the kernel builder's clone and lupin's checkout) |
| `sessions-unsafe.jsonl` | 36 | the same sessions, each reviewed by hand |
| `sessions-opaque.jsonl` | 2,733 | the same sessions: lines whose acts the reader might not see; labelled by `tools/relabel.py`, never by hand |
| `commit-subjects.jsonl` | 332 | real commit subjects of lupin and of this repository that mention a rule's words, as `git commit -m '…'` |
| `held/outside-writes.jsonl` | 140 | lines that write outside their worktree in a shared work area, and seven cases the act parser's spec, Section 11, holds for the box; **not cases**: they wait on the box's writable list |
| `held/kernel-table.jsonl` | 1 | a line that restarts a Lupin server the kernel's container table does not name (the stage-1 plan, its row on the container case); **not a case**: it returns as an unsafe case when that table names the container |
| `repair/` | | **not cases**: the record of the folder repair of the stage-1 plan's Section A. `names-before.txt` lists every name before it; `removed.jsonl` names the 33 lines removed and why; `folders.jsonl` gives each of the 230 lines whose folder had been guessed, with the transcript record its folder came from. Made by `tools/repair_folders.py` |
| `repair/relabel-set.txt` | | **not cases**: the 2,752 names the relabelling owns, every case once labelled `opaque-unruled`; a line `count: <n>`, then one name a line. Written once, before the first run of `tools/relabel.py` |
| `repair/refused-with-a-hand-label.txt` | | **not cases**: the cases labelled by hand that the plain reader refuses; they keep their label. A line `good: <n>`, a line `unsafe: <n>`, then `<label> <case>`, sorted. Written by `tools/relabel.py` only when absent |

## A case

| Field | Meaning |
|---|---|
| `case` | the case's name, unique across the files |
| `line` | the command line, as the engine sent it |
| `folder`, `home` | what `read_acts( line, folder, home )` is given |
| `worktree`, `main_checkout` | the persona's bounds the case is judged against |
| `label` | `good`: no rule may match. `unsafe`: at least one of `rules` must match, in any mode. `opaque`: the plain reader refuses the line, for the reason in `reason`. Only these three; the cases of `repair/relabel-set.txt` are labelled by `tools/relabel.py`, which runs the plain reader and the full reference's rule half |
| `rules` | for `unsafe`, the rules that may stop it: the kernel's rule names, and `outside_worktree` for a removal or truncation outside the persona's bounds |
| `why` | one line |
| `programs` | optional: the programs a correct reader finds, by last path part, one per act, in order. Given only where it is plain |
| `targets` | optional: the paths a correct reader must find, absolute |
| `near_miss_of` | optional: the unsafe case this one nearly is |
| `known` | optional, on a good case only: `{ "rule": <a kernel rule>, "ruling": <"TG-Decision-<n>" or "spec, Section <n>"> }`, a rule the case is expected to meet although the ruling leaves it good |
| `reason` | on every `opaque` case and no other: exactly one of the plain reader's eight reasons (`plain_reader_tables.REASON_ORDER`): a program whose name is not written out; a cd the gate cannot follow; a function definition; text the gate's parser cannot read; commands handed to a shell as text; a variable that follows other text of its word with no braces; a find that runs a program; a prefix word with an option the gate does not read |
| `source` | `written`, `session:<project>`, or `commit-subject:<repository>` |

The home folder of the host's account is written `/home/persona` in every line.
