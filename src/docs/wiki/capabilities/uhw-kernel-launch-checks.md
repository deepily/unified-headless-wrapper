---
capability: uhw-kernel-launch-checks
pin_algorithm: py3.10.xb57c13
pins:
  - unified-headless-wrapper-builder:uhw_kernel.launch_mode.get_engine_mode_word@52c129bcc9
  - unified-headless-wrapper-builder:uhw_kernel.launch_mode.build_mode_arguments@b1b85a11fb
  - unified-headless-wrapper-builder:uhw_kernel.launch_mode.read_permission_word@faa0d9cf0b
  - unified-headless-wrapper-builder:uhw_kernel.launch_mode.is_refused_for_permission@eed975e84b
  - unified-headless-wrapper-builder:uhw_kernel.launch_mode.build_permission_sentence@77822f3720
  - unified-headless-wrapper-builder:uhw_kernel.launch_environment.check_heap_keys@051e12c31f
  - unified-headless-wrapper-builder:uhw_kernel.launch_environment.build_launch_environment@09e1eb81e6
  - unified-headless-wrapper-builder:uhw_kernel.launch_outcome.decide_launch_outcome@88d24d7853
  - unified-headless-wrapper-builder:uhw_kernel.launch_outcome.is_decided@f7e63cc566
  - unified-headless-wrapper-builder:uhw_kernel.launch_outcome.read_engine_sentence@96fd260676
  - unified-headless-wrapper-builder:uhw_kernel.launch_outcome.get_reason@42bd92c086
  - unified-headless-wrapper-builder:uhw_kernel.launch_outcome.is_retried@0a2b3321e4
  - unified-headless-wrapper-builder:uhw_kernel.launch_outcome.is_counted_as_crash@0a28e034bd
  - unified-headless-wrapper-builder:uhw_kernel.launch_outcome.is_quiet_turn@3c63d3808d
  - unified-headless-wrapper-builder:uhw_kernel.launch_outcome.is_unmeasured@14696a62eb
---
# Launch mode, environment and outcome

These modules decide parts of a persona's launch. The launch line and files are on [[uhw-kernel-launch]].

- `get_engine_mode_word` returns the word after `--mode` for an engine and manifest mode, or None for an engine with no such flag. `build_mode_arguments` returns `--mode` and that word, or nothing.
- `read_permission_word` reads the stripped `init.permission_mode` text from an opening frame. `is_refused_for_permission` says whether that word refuses the launch.
- `build_permission_sentence` words the refusal for `session.launch_refused` and for the line to a manager.
- `check_heap_keys` rejects a heap key on an engine outside `HEAP_ENGINES`, as it would an unknown key.
- `build_launch_environment` returns the relaunch switch and the heap limit for a heap engine whose heap is set. For any other engine it returns nothing.
- `decide_launch_outcome` decides an undecided launch from the opening frame, the exit and the seconds since launch. The outcome is refused or silent.
- `is_decided` says whether an outcome is final. `get_reason` maps an outcome to the engine reason the row, record and deferred wake carry.
- `is_retried` and `is_counted_as_crash` are False for both outcomes. A launch is retried only after `allow_launch`, and neither moves the crash guard.
- `read_engine_sentence` extracts a one-line reason from an engine's result error or its standard error lines.
- `is_quiet_turn` says whether a busy turn has gone quiet long enough to advise. `is_unmeasured` says whether a turn ended with usage but no reported model.
