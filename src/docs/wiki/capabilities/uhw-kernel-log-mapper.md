---
capability: uhw-kernel-log-mapper
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_api_refused@435161bc9d
  - unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_engine_login@7325dbe313
  - unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_worktree@c912644366
  - unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_resume_deferred@9f821bee7f
  - unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_watch_memory@d7fe7aaf87
  - unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_interrupt_exit@30265f7e4d
  - unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_job_finished@87e91b9f32
  - unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level@380456c1af
  - unified-headless-wrapper-builder:uhw_kernel.log.mapper.find_unplaced_kinds@fbd3ec45cc
  - unified-headless-wrapper-builder:uhw_kernel.log.mapper.find_kinds_placed_twice@1a927072e0
  - unified-headless-wrapper-builder:uhw_kernel.log.mapper.find_stray_kinds@c6de91bdc5
  - unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_text@65d10f9825
  - unified-headless-wrapper-builder:uhw_kernel.log.mapper.map_record@7327e1a886
  - unified-headless-wrapper-builder:uhw_kernel.log.mapper.is_visible@b62a1d762c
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
