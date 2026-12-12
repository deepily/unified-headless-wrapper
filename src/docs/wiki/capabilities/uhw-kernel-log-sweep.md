---
capability: uhw-kernel-log-sweep
pin_algorithm: py3.10.xb57c13
pins:
  - unified-headless-wrapper-builder:uhw_kernel.log.sweep.SweepSettings@4ace273ed7
  - unified-headless-wrapper-builder:uhw_kernel.log.sweep.SweptFile@5d419d686f
  - unified-headless-wrapper-builder:uhw_kernel.log.sweep.SweepRow@47844cedb2
  - unified-headless-wrapper-builder:uhw_kernel.log.sweep.SweepRow.build_record_data@5296c8d60e
  - unified-headless-wrapper-builder:uhw_kernel.log.sweep.build_sweep_settings@b28b7b21c0
  - unified-headless-wrapper-builder:uhw_kernel.log.sweep.get_registry_states@f6b638f776
  - unified-headless-wrapper-builder:uhw_kernel.log.sweep.get_folder_sweep_reason@c936786e3e
  - unified-headless-wrapper-builder:uhw_kernel.log.sweep.read_file_facts@59f4546ae2
  - unified-headless-wrapper-builder:uhw_kernel.log.sweep.read_folder_time@0ef043de80
  - unified-headless-wrapper-builder:uhw_kernel.log.sweep.get_age_minutes@efa8ced822
  - unified-headless-wrapper-builder:uhw_kernel.log.sweep.is_past_retention@bb35775713
  - unified-headless-wrapper-builder:uhw_kernel.log.sweep.list_folder_files@7edf7d6f0a
  - unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_whole_folder@86fb3d4c54
  - unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_segments@8c2ff89eb6
  - unified-headless-wrapper-builder:uhw_kernel.log.sweep.build_segment_row@256c0ebe7a
  - unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_persona_folder@073b360829
  - unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_sweep@1cb5b04cc6
  - unified-headless-wrapper-builder:uhw_kernel.log.sweep.remove_empty_folders@b8ca332bca
  - unified-headless-wrapper-builder:uhw_kernel.log.sweep.apply_sweep@33c218c427
  - unified-headless-wrapper-builder:uhw_kernel.log.segment_reader.read_records_newest_first@a740acd69f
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
