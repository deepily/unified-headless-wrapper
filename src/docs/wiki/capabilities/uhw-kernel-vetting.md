---
capability: uhw-kernel-vetting
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.vetting.find_vetted_engines_path@5f285e3499
  - unified-headless-wrapper-builder:uhw_kernel.vetting.read_vetted_engines@c0a87c3d46
  - unified-headless-wrapper-builder:uhw_kernel.vetting.change_entry@401c2d165d
  - unified-headless-wrapper-builder:uhw_kernel.vetting.build_program_key@cac6a08f24
  - unified-headless-wrapper-builder:uhw_kernel.vetting.is_judged@7b13dd618b
  - unified-headless-wrapper-builder:uhw_kernel.vetting.record_verdict@02934bdcd1
  - unified-headless-wrapper-builder:uhw_kernel.vetting.rewrite_program_key@e67a83d86a
  - unified-headless-wrapper-builder:uhw_kernel.vetting.read_program_key@72b4a8157f
  - unified-headless-wrapper-builder:uhw_kernel.vetting.find_version_by_program_key@56217db365
  - unified-headless-wrapper-builder:uhw_kernel.vetting.find_previous_interrupt@4942d9d4a3
  - unified-headless-wrapper-builder:uhw_kernel.vetting.decide_at_launch@7aca3d36a4
  - unified-headless-wrapper-builder:uhw_kernel.vetting.decide_verdict@7bc800b5e6
  - unified-headless-wrapper-builder:uhw_kernel.vetting.find_spawn_reason@e687c05b53
  - unified-headless-wrapper-builder:uhw_kernel.vetting.VettingAnswer@540a9f0305
  - unified-headless-wrapper-builder:uhw_kernel.vetting.TrialOutcome@ddd1da9c76
---
# The vetted-versions file and the vetting verdict

`uhw_kernel.vetting` owns the vetted-versions file, `~/.lupin/kernel/engines/vetted-engines.json`, which holds an engine, then a version, then an entry. It decides what a launch does under the `vet` engine update policy. The trial that earns a verdict is on [[uhw-kernel-vetting-trial]] and [[uhw-kernel-trial-runner]].

- `find_vetted_engines_path` returns the file's path under a home folder. `read_vetted_engines` reads it as a dict, an empty one when it is absent, and raises on a damaged file so nothing is written over it.
- `change_entry` is the one function that writes the file: it reads, alters one entry and writes the whole file, with nothing awaited between. `record_verdict` stores a verdict through it and keeps the tool gate's `unknown_tools_seen`. `rewrite_program_key` changes only the key of a judged version.
- `build_program_key` builds the cache key of a program file from its path, inode and modified time. `read_program_key` stats the file a launch runs and builds it. `find_version_by_program_key` finds the version made from that very file, so `--version` need not run.
- `is_judged` says whether an entry holds a verdict, `passed` or `refused`. `find_previous_interrupt` returns the protocol-interrupt answer of an engine's latest judged entry.
- `decide_at_launch` says from a version's entry whether a launch starts, is refused or waits for a trial. Under `trust` it always starts.
- `decide_verdict` gives a trial's verdict from its three checks: a pass, a refusal with its cause, or None when the run could not finish. The model's name never enters.
- `find_spawn_reason` gives a new persona's spawn reason word for the cause that ended an unfinished trial.
- `VettingAnswer` is what the check answers a launch: `launch`, `refuse` or `unfinished`. `TrialOutcome` is what a trial gives back: a verdict to store, or the cause that ended it with none.
