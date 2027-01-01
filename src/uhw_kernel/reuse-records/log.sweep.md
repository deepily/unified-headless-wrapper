# Reuse records of the older functions of `log.sweep`

Reviewer: Rachel. Head read: `15ae6d7`. Rulings rest on the source; no capability page was read.

## `log.sweep.SweepRow.build_record_data`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.SweepRow.build_record_data :: rs-08c5ebfd93 :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.build_segment_row :: UNRELATED :: does not build a swept row's record data
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.SweepRow.build_record_data :: rs-08c5ebfd93 :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.SweptFile :: UNRELATED :: does not build a swept row's record data
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.SweepRow.build_record_data :: rs-08c5ebfd93 :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_whole_folder :: UNRELATED :: does not build a swept row's record data
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.SweepRow.build_record_data :: rs-08c5ebfd93 :: unified-headless-wrapper-builder:uhw_kernel.cli.format_swept_row :: RELATED :: formats such data as a command line row
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.SweepRow.build_record_data :: rs-08c5ebfd93 :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.SweepRow :: RELATED :: the class it belongs to
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.SweepRow.build_record_data :: rs-08c5ebfd93 :: unified-headless-wrapper-builder:uhw_kernel.job_table.build_log_sweep_actions :: UNRELATED :: does not build a swept row's record data
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.SweepRow.build_record_data :: rs-08c5ebfd93 :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_sweep :: UNRELATED :: does not build a swept row's record data
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.SweepRow.build_record_data :: rs-08c5ebfd93 :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.apply_sweep :: RELATED :: writes the same four fields for what it really deleted
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.SweepRow.build_record_data :: rs-08c5ebfd93 :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_persona_folder :: UNRELATED :: does not build a swept row's record data
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.SweepRow.build_record_data :: rs-08c5ebfd93 :: unified-headless-wrapper-builder:uhw_kernel.archive_sweep.classify_archive :: UNRELATED :: does not build a swept row's record data
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.SweepRow.build_record_data :: rs-08c5ebfd93 :: unified-headless-wrapper-builder:uhw_kernel.archive_sweep.sweep_archive :: UNRELATED :: does not build a swept row's record data
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.SweepRow.build_record_data :: rs-08c5ebfd93 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_launch_with_files :: UNRELATED :: does not build a swept row's record data
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.SweepRow.build_record_data :: rs-08c5ebfd93 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.run :: UNRELATED :: does not build a swept row's record data
RULING unified-headless-wrapper-builder:uhw_kernel.log.sweep.SweepRow.build_record_data :: DISTINCT it words a sweep row as the log.swept data, which no other function does :: reuse-receipt: bb289c7c24cdba26 :: search: rs-08c5ebfd93
REUSE-OUTCOME bb289c7c24cdba26 :: rs-08c5ebfd93 :: WROTE_NEW returns persona, names, bytes and reason :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `log.sweep.apply_sweep`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.apply_sweep :: rs-be8ff73a2e :: unified-headless-wrapper-builder:uhw_kernel.job_table.build_log_sweep_actions :: UNRELATED :: does not apply a log sweep
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.apply_sweep :: rs-be8ff73a2e :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_sweep :: RELATED :: parts it works with
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.apply_sweep :: rs-be8ff73a2e :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.SweepRow.build_record_data :: UNRELATED :: does not apply a log sweep
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.apply_sweep :: rs-be8ff73a2e :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.remove_empty_folders :: RELATED :: parts it works with
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.apply_sweep :: rs-be8ff73a2e :: unified-headless-wrapper-builder:uhw_kernel.cli.sweep_logs :: UNRELATED :: does not apply a log sweep
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.apply_sweep :: rs-be8ff73a2e :: unified-headless-wrapper-builder:uhw_kernel.worktree.remove_empty_folders :: UNRELATED :: does not apply a log sweep
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.apply_sweep :: rs-be8ff73a2e :: unified-headless-wrapper-builder:uhw_kernel.session.Session.record :: UNRELATED :: does not apply a log sweep
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.apply_sweep :: rs-be8ff73a2e :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.SweptFile :: UNRELATED :: does not apply a log sweep
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.apply_sweep :: rs-be8ff73a2e :: unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.write :: UNRELATED :: does not apply a log sweep
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.apply_sweep :: rs-be8ff73a2e :: unified-headless-wrapper-builder:uhw_kernel.archive_sweep.classify_archive :: UNRELATED :: does not apply a log sweep
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.apply_sweep :: rs-be8ff73a2e :: unified-headless-wrapper-builder:uhw_kernel.archive_sweep.sweep_archive :: RELATED :: deletes the archive's files, with no rows or records
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.apply_sweep :: rs-be8ff73a2e :: unified-headless-wrapper-builder:uhw_kernel.engine_account.classify_error :: UNRELATED :: does not apply a log sweep
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.apply_sweep :: rs-be8ff73a2e :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_receipt_sender :: UNRELATED :: does not apply a log sweep
RULING unified-headless-wrapper-builder:uhw_kernel.log.sweep.apply_sweep :: DISTINCT it deletes the log rows' files, removes emptied persona folders and records each row, which no other function does :: reuse-receipt: a1d353ee926e7d96 :: search: rs-be8ff73a2e
REUSE-OUTCOME a1d353ee926e7d96 :: rs-be8ff73a2e :: WROTE_NEW returns deleted, bytes and failed :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `log.sweep.build_segment_row`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.build_segment_row :: rs-2ac0a937aa :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_segments :: RELATED :: its caller
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.build_segment_row :: rs-2ac0a937aa :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.SweptFile :: RELATED :: the types it builds
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.build_segment_row :: rs-2ac0a937aa :: unified-headless-wrapper-builder:uhw_kernel.watch.read_records :: UNRELATED :: does not build a segment's row
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.build_segment_row :: rs-2ac0a937aa :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.SweepRow :: RELATED :: the types it builds
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.build_segment_row :: rs-2ac0a937aa :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_sweep :: UNRELATED :: does not build a segment's row
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.build_segment_row :: rs-2ac0a937aa :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_persona_folder :: UNRELATED :: does not build a segment's row
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.build_segment_row :: rs-2ac0a937aa :: unified-headless-wrapper-builder:uhw_kernel.log.segment_reader.read_records_newest_first :: UNRELATED :: does not build a segment's row
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.build_segment_row :: rs-2ac0a937aa :: unified-headless-wrapper-builder:uhw_kernel.session_log.SessionLog :: UNRELATED :: does not build a segment's row
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.build_segment_row :: rs-2ac0a937aa :: unified-headless-wrapper-builder:uhw_kernel.job_table.build_log_sweep_actions :: UNRELATED :: does not build a segment's row
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.build_segment_row :: rs-2ac0a937aa :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_whole_folder :: RELATED :: builds the row of a whole folder
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.build_segment_row :: rs-2ac0a937aa :: unified-headless-wrapper-builder:uhw_kernel.api.collect_contract_items :: UNRELATED :: does not build a segment's row
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.build_segment_row :: rs-2ac0a937aa :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager.exists :: UNRELATED :: does not build a segment's row
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.build_segment_row :: rs-2ac0a937aa :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.read_answer_data :: UNRELATED :: does not build a segment's row
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.build_segment_row :: rs-2ac0a937aa :: unified-headless-wrapper-builder:uhw_kernel.inbox.build_block :: UNRELATED :: does not build a segment's row
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.build_segment_row :: rs-2ac0a937aa :: unified-headless-wrapper-builder:uhw_kernel.kept_lines.build_record :: UNRELATED :: does not build a segment's row
RULING unified-headless-wrapper-builder:uhw_kernel.log.sweep.build_segment_row :: DISTINCT it builds the one-file row of a segment, which no other function does :: reuse-receipt: 5b3f1eec43cc9ffb :: search: rs-2ac0a937aa
REUSE-OUTCOME 5b3f1eec43cc9ffb :: rs-2ac0a937aa :: WROTE_NEW returns a SweepRow with one SweptFile :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```
