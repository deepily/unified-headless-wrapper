---
capability: uhw-kernel-launch-checks
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.launch_mode.get_engine_mode_word@2727aafa8c
  - unified-headless-wrapper-builder:uhw_kernel.launch_mode.build_mode_arguments@39c0297ea3
  - unified-headless-wrapper-builder:uhw_kernel.launch_mode.read_permission_word@5fa33604f5
  - unified-headless-wrapper-builder:uhw_kernel.launch_mode.is_refused_for_permission@4d769e7de9
  - unified-headless-wrapper-builder:uhw_kernel.launch_mode.build_permission_sentence@b13ba105a8
  - unified-headless-wrapper-builder:uhw_kernel.launch_environment.check_heap_keys@830f2bb623
  - unified-headless-wrapper-builder:uhw_kernel.launch_environment.build_launch_environment@d53a6f8017
  - unified-headless-wrapper-builder:uhw_kernel.launch_outcome.decide_launch_outcome@237f9a51e6
  - unified-headless-wrapper-builder:uhw_kernel.launch_outcome.is_decided@ccebdd6bd4
  - unified-headless-wrapper-builder:uhw_kernel.launch_outcome.read_engine_sentence@55b1aea83d
  - unified-headless-wrapper-builder:uhw_kernel.launch_outcome.get_reason@8290411622
  - unified-headless-wrapper-builder:uhw_kernel.launch_outcome.is_retried@5b747bbc7b
  - unified-headless-wrapper-builder:uhw_kernel.launch_outcome.is_counted_as_crash@6a91d29f45
  - unified-headless-wrapper-builder:uhw_kernel.launch_outcome.is_quiet_turn@ceb4075d18
  - unified-headless-wrapper-builder:uhw_kernel.launch_outcome.is_unmeasured@25704e45d7
---
# Launch mode, environment and outcome

These modules decide parts of a persona's launch. The launch line and files are on [[uhw-kernel-launch]].

- `get_engine_mode_word` returns the word after `--mode` for an engine and manifest mode, or None for an engine with no such flag. `build_mode_arguments` returns `--mode` and that word, or nothing.
- `read_permission_word` reads the stripped `init.permission_mode` text from an opening frame. `is_refused_for_permission` says whether that word refuses the launch.
- `build_permission_sentence` words the refusal for `session.launch_refused` and for the line to a manager.
- `check_heap_keys` rejects a heap key on an engine outside `HEAP_ENGINES`, as it would an unknown key.
- `build_launch_environment` returns the relaunch switch and the heap limit for a heap engine whose heap is set. For any other engine it returns nothing.
- `decide_launch_outcome` decides an undecided launch from the opening frame, the exit and the seconds since launch. The outcome is refused or silent.
- `is_decided` says whether an outcome is final. `get_reason` maps an outcome to the engine reason the row, record and deferred wake carry. `REFUSED` and `SILENT` map to their engine reasons. The two vetting words, `engine_vetting_failed` and `engine_vetting_unfinished`, map each to itself.
- `is_retried` and `is_counted_as_crash` are False for both outcomes. A launch is retried only after `allow_launch`, and neither moves the crash guard.
- `read_engine_sentence` extracts a one-line reason from an engine's result error or its standard error lines.
- `is_quiet_turn` says whether a busy turn has gone quiet long enough to advise. `is_unmeasured` says whether a turn ended with usage but no reported model.
