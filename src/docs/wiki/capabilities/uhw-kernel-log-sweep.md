---
capability: uhw-kernel-log-sweep
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.log.sweep.SweepSettings@141f3cf122
  - unified-headless-wrapper-builder:uhw_kernel.log.sweep.SweptFile@02a0c29654
  - unified-headless-wrapper-builder:uhw_kernel.log.sweep.SweepRow@32e97319b8
  - unified-headless-wrapper-builder:uhw_kernel.log.sweep.SweepRow.build_record_data@bc60ea42fb
  - unified-headless-wrapper-builder:uhw_kernel.log.sweep.build_sweep_settings@3ece668e65
  - unified-headless-wrapper-builder:uhw_kernel.log.sweep.get_registry_states@ffbaeb4e8f
  - unified-headless-wrapper-builder:uhw_kernel.log.sweep.get_folder_sweep_reason@4e3b5c9143
  - unified-headless-wrapper-builder:uhw_kernel.log.sweep.read_file_facts@864a0baedc
  - unified-headless-wrapper-builder:uhw_kernel.log.sweep.read_folder_time@a3973fb25c
  - unified-headless-wrapper-builder:uhw_kernel.log.sweep.get_age_minutes@f19a01c0d1
  - unified-headless-wrapper-builder:uhw_kernel.log.sweep.is_past_retention@02041c4a7f
  - unified-headless-wrapper-builder:uhw_kernel.log.sweep.list_folder_files@c684a24e23
  - unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_whole_folder@8d8481c846
  - unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_segments@084574c405
  - unified-headless-wrapper-builder:uhw_kernel.log.sweep.build_segment_row@57b13d3fbf
  - unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_persona_folder@ea8cdc0ce0
  - unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_sweep@bcfa297852
  - unified-headless-wrapper-builder:uhw_kernel.log.sweep.remove_empty_folders@f7cd3d58fb
  - unified-headless-wrapper-builder:uhw_kernel.log.sweep.apply_sweep@ef8a9ce903
  - unified-headless-wrapper-builder:uhw_kernel.log.segment_reader.read_records_newest_first@5ca3c740ef
---
# Log sweep and segment reader

`uhw_kernel.log.sweep` decides what retention deletes from the persona logs and the kernel log. `classify_sweep` is the one classifier of the dry run and the apply, so the two cannot differ.

- `SweepSettings` holds the two settings the sweep reads once. `build_sweep_settings` builds it from values the start already checked.
- `SweepRow` is one classified deletion, a segment or a whole folder. `SweptFile` is one file it would delete. `build_record_data` builds the row's `log.swept` data.
- The reasons are `age`, `cap`, `closed` and `unregistered`. The two newest segments of a log survive age and cap.
- `get_registry_states` maps each persona a registry row names to its state.
- `classify_persona_folder` makes the rows of one persona folder. `classify_segments` sweeps a log directory's segments by age, then by the size cap. `build_segment_row` makes one segment's row.
- `get_folder_sweep_reason` returns why a whole folder may go, or None. `classify_whole_folder` makes the one row of such a folder.
- `read_file_facts` and `read_folder_time` read a modification time and size without following a link. `list_folder_files` lists every file, links included as files.
- `get_age_minutes` floors an age to whole minutes. `is_past_retention` says whether an age is past the retention. A file whose time is unreadable or in the future is kept.
- `remove_empty_folders` removes a folder and its empty subfolders, deepest first.
- `apply_sweep` deletes only the files the rows list and writes one `log.swept` for each row.
- `read_records_newest_first` yields complete JSON object records, newest segment and newest line first.
