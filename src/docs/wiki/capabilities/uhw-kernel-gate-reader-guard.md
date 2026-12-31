---
capability: uhw-kernel-gate-reader-guard
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.gate_reader.LateCall@b14d2b4773
  - unified-headless-wrapper-builder:uhw_kernel.gate_reader.GuardPool@ea9cef71f3
  - unified-headless-wrapper-builder:uhw_kernel.gate_reader.copy_record@fd3eca7daa
  - unified-headless-wrapper-builder:uhw_kernel.gate_reader.copy_records@6cb8a3f01a
  - unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_guarded@6915e0c5ab
  - unified-headless-wrapper-builder:uhw_kernel.gate_reader.copy_matches@2a952901d1
  - unified-headless-wrapper-builder:uhw_kernel.gate_reader.is_ask_without_key@7cdfa5a459
  - unified-headless-wrapper-builder:uhw_kernel.gate_reader.call_rules@8fbff40188
  - unified-headless-wrapper-builder:uhw_kernel.gate_reader.call_guarded_rules@b44e853b08
  - unified-headless-wrapper-builder:uhw_kernel.gate_reader.build_failed_match@aa3657a16e
  - unified-headless-wrapper-builder:uhw_kernel.gate_reader.join_matches@9cabe582ce
  - unified-headless-wrapper-builder:uhw_kernel.gate_reader.find_witness_difference@7ef2fd3d1c
  - unified-headless-wrapper-builder:uhw_kernel.gate_reader.build_persona_bounds@d0314c27fa
  - unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_text_file@a2cb17523a
  - unified-headless-wrapper-builder:uhw_kernel.gate_reader.GuardPool.run_call@95c09f3ce9
---
# The guard around the trust gate's functions

The trust gate's three functions run in the kernel's process. So `uhw_kernel.gate_reader` runs each one off the event loop, under a deadline, on a pool of its own. A function that fails, runs late or answers wrongly never decides a call in its own words. See [[uhw-kernel-gate-reader]] for the records and [[uhw-kernel-gate-reading]] for the call that uses the guard.

## The pool
- `LateCall` is raised when a guarded call did not answer in its time, or no worker was free for it.
- `GuardPool` runs calls on daemon threads of its own. Its `run_call` runs a function and returns what it returns within the seconds given. A late call keeps its worker until the call ends, since Python cannot stop it. With every worker held by a late call, it calls `report_stuck` and the call is late at once. It raises `LateCall` when no answer came in time or the seconds are not above zero, and whatever the function raises.

## The answers
- `copy_record` returns the kernel's copy of another package's record, or None. The item must be a dataclass with the record's field names in order, each field holding a value of the kernel's type.
- `copy_records` returns the copies of a list of records, or None. None means the answer is not a list, or an item is not the record.
- `read_guarded` calls a deciding reader through the pool and gives its acts. A reader that raises, is late or returns anything but a list of acts gives one opaque act with the reason and the folder given. An empty list for a line that is not blank is a failed reader too: one opaque act for the whole line, with `NO_COMMAND`. A blank line keeps its empty list.
- `copy_matches` returns an answer's matches as the kernel's `RuleMatch` records. It returns None when the answer is not a list of them or a mode is unknown. An answer holding an ask with no key is one match of `gate_rules_failed`, with `KEYLESS_ASK`.
- `is_ask_without_key` says whether a match of the trust gate is an ask with no key. A key is a tuple of at least one item. It assumes nothing of another package's record beyond `mode` and `key`.
- `call_rules` calls `match_acts` through `call_guarded_rules`, which runs a trust gate rule function through the pool; file calls use it too. A function that raises, is late or answers wrongly gives one match of the rule `gate_rules_failed`, in enforce. Its text says the fault is the gate's, not the command's. No rule of the kernel is read in its place. `build_failed_match` builds that one match from a reason.
- `join_matches` joins the matches of a call's lines in the order of the lines, keeping a rule named for two lines once, its first.
- `find_witness_difference` returns the deciding and witness verdicts, each a rule and a mode, when they differ, otherwise None.

## What a persona may touch
- `build_persona_bounds` builds the `PersonaBounds` for one call. Building it reads no file and starts no process. Its process function reads the persona's control group only when a rule calls it, and gives None when the row has none. Its branch function reads the worktree's `.git` and the git folder's `HEAD` through `read_text`. It starts no program, git included. It gives the branch name, or None while the worktree is detached. A `HEAD` that names a ref outside `refs/heads/` gives the text after `ref: `. A `.git` or `HEAD` that is missing or malformed raises `RuntimeError`. The bounds also hold the rendered places of the worktree. `read_text_file` returns a file's text and raises `OSError` when it cannot be read.
