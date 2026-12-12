---
capability: uhw-kernel-log-mapper
pin_algorithm: py3.10.xb57c13
pins:
  - unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_api_refused@3d198a3337
  - unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_engine_login@1b88ae6927
  - unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_worktree@c79db9c252
  - unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_resume_deferred@f75a4230f5
  - unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_watch_memory@e649314f0e
  - unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_interrupt_exit@236b47a3e7
  - unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_job_finished@55c3b18c2c
  - unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level@ff46a3b62d
  - unified-headless-wrapper-builder:uhw_kernel.log.mapper.find_unplaced_kinds@0394382418
  - unified-headless-wrapper-builder:uhw_kernel.log.mapper.find_kinds_placed_twice@b4441f60eb
  - unified-headless-wrapper-builder:uhw_kernel.log.mapper.find_stray_kinds@2f373320e4
  - unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_text@a6755cea8d
  - unified-headless-wrapper-builder:uhw_kernel.log.mapper.map_record@47c946e5ac
  - unified-headless-wrapper-builder:uhw_kernel.log.mapper.is_visible@aceaf4d62b
---
# Log mapper

`uhw_kernel.log.mapper` maps kernel log records to display blocks. It is pure: it has no side effects and does no I/O. The log's retention is on [[uhw-kernel-log-sweep]].

- `map_record` takes one log envelope and returns one block, or None. A kernel block has role `kernel`, a name equal to the record's kind, and a level.
- `get_level` returns the level of a record kind: `alert`, `notice` or `info`.
- `get_level_of_api_refused`, `get_level_of_engine_login`, `get_level_of_worktree`, `get_level_of_resume_deferred`, `get_level_of_watch_memory`, `get_level_of_interrupt_exit` and `get_level_of_job_finished` read a level from a record's data.
- `get_text` follows the adapter's `text_at` path into the raw frame. The mapper knows no engine's frame shape.
- `is_visible` orders the views: conversation, then work, then everything. An alert passes every view.
- Every kind the log writer accepts stands in exactly one of `LEVELS`, `SILENT` or `MAPPED_BY_CONTENT`.
- `find_unplaced_kinds`, `find_kinds_placed_twice` and `find_stray_kinds` check that rule for a unit test.
