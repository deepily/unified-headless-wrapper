# The act reader's corpus

Known good and known unsafe command lines, one case per line of JSON. The act reader's tests read every `*.jsonl`
file here; `tests/test_corpus.py` checks their form and screens them. The layout is the builder's reading until the act
reader's plan confirms it (`BUILD.md`, "Readings for the stage batch").

| File | Cases | From |
|---|---|---|
| `written.jsonl` | 154 | written by hand: the incidents of the revised recommendations (Problems 1 and 2), every form the kernel's string reader was patched for, and a near miss for each unsafe case |
| `sessions-good.jsonl` | 8,155 | real Bash lines of the Claude Code sessions on the test VM (the kernel builder's clone and lupin's checkout), 2026-12-14 |
| `sessions-unsafe.jsonl` | 34 | the same sessions, each reviewed by hand |
| `sessions-opaque.jsonl` | 2,714 | the same sessions: lines whose acts the reader may not be able to see; collected, decided by nobody yet |
| `commit-subjects.jsonl` | 332 | real commit subjects of lupin and of this repository that mention a rule's words, as `git commit -m '…'` |
| `held/outside-writes.jsonl` | 169 | real lines that write outside their worktree in a shared work area; **not cases**: they wait on the box's writable list |

## A case

| Field | Meaning |
|---|---|
| `case` | the case's name, unique across the files |
| `line` | the command line, as the engine sent it |
| `folder`, `home` | what `read_acts( line, folder, home )` is given |
| `worktree`, `main_checkout` | the persona's bounds the case is judged against |
| `label` | `good`: no rule may match. `unsafe`: at least one of `rules` must match, in any mode. `opaque-unruled`: the reader may not see what runs; what that means is the act parser's item |
| `rules` | for `unsafe`, the rules that may stop it: the kernel's rule names, and `outside_worktree` for a removal or truncation outside the persona's bounds |
| `why` | one line |
| `programs` | optional: the programs a correct reader finds, by last path part, one per act, in order. Given only where it is plain |
| `targets` | optional: the paths a correct reader must find, absolute |
| `near_miss_of` | optional: the unsafe case this one nearly is |
| `source` | `written`, `session:<project>`, or `commit-subject:<repository>` |

The home folder of the host's account is written `/home/persona` in every line.
