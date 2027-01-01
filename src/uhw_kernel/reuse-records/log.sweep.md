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

## `log.sweep.build_sweep_settings`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.build_sweep_settings :: rs-93ce3412ab :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.get_required_value :: UNRELATED :: does not build the sweep's settings
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.build_sweep_settings :: rs-93ce3412ab :: unified-headless-wrapper-builder:uhw_kernel.config.engine_account_settings.parse_whole_number_at_least :: UNRELATED :: does not build the sweep's settings
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.build_sweep_settings :: rs-93ce3412ab :: unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.read_kernel_settings :: RELATED :: reads the values it picks
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.build_sweep_settings :: rs-93ce3412ab :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.SweepSettings :: RELATED :: the type it builds
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.build_sweep_settings :: rs-93ce3412ab :: unified-headless-wrapper-builder:uhw_kernel.__main__.RuntimeSettings :: UNRELATED :: does not build the sweep's settings
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.build_sweep_settings :: rs-93ce3412ab :: unified-headless-wrapper-builder:uhw_kernel.__main__.map_runtime_settings :: UNRELATED :: does not build the sweep's settings
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.build_sweep_settings :: rs-93ce3412ab :: unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.get_present_value :: UNRELATED :: does not build the sweep's settings
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.build_sweep_settings :: rs-93ce3412ab :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.MissingConfigKeyError :: UNRELATED :: does not build the sweep's settings
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.build_sweep_settings :: rs-93ce3412ab :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.parse_whole_number :: UNRELATED :: does not build the sweep's settings
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.build_sweep_settings :: rs-93ce3412ab :: unified-headless-wrapper-builder:uhw_kernel.settings_digest.select_kernel_settings :: UNRELATED :: does not build the sweep's settings
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.build_sweep_settings :: rs-93ce3412ab :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not build the sweep's settings
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.build_sweep_settings :: rs-93ce3412ab :: unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.check_relations :: UNRELATED :: does not build the sweep's settings
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.build_sweep_settings :: rs-93ce3412ab :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_kernel_job_actions :: UNRELATED :: does not build the sweep's settings
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.build_sweep_settings :: rs-93ce3412ab :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_whole_folder :: UNRELATED :: does not build the sweep's settings
RULING unified-headless-wrapper-builder:uhw_kernel.log.sweep.build_sweep_settings :: DISTINCT it picks the two sweep values from the read settings into SweepSettings, which no other function does :: reuse-receipt: 13d845080ccdf3c2 :: search: rs-93ce3412ab
REUSE-OUTCOME 13d845080ccdf3c2 :: rs-93ce3412ab :: WROTE_NEW returns the settings object :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `log.sweep.classify_persona_folder`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_persona_folder :: rs-5fb46795cc :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_sweep :: RELATED :: its caller
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_persona_folder :: rs-5fb46795cc :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.get_folder_sweep_reason :: RELATED :: parts it calls
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_persona_folder :: rs-5fb46795cc :: unified-headless-wrapper-builder:uhw_kernel.job_table.build_log_sweep_actions :: UNRELATED :: does not classify a persona's folder
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_persona_folder :: rs-5fb46795cc :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_segments :: RELATED :: parts it calls
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_persona_folder :: rs-5fb46795cc :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.read_folder_time :: RELATED :: parts it calls
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_persona_folder :: rs-5fb46795cc :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.is_past_retention :: UNRELATED :: does not classify a persona's folder
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_persona_folder :: rs-5fb46795cc :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_whole_folder :: RELATED :: parts it calls
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_persona_folder :: rs-5fb46795cc :: unified-headless-wrapper-builder:uhw_kernel.session_log.SessionLog.list_segments :: UNRELATED :: does not classify a persona's folder
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_persona_folder :: rs-5fb46795cc :: unified-headless-wrapper-builder:uhw_kernel.session_log.list_segment_paths :: UNRELATED :: does not classify a persona's folder
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_persona_folder :: rs-5fb46795cc :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.list_folder_files :: UNRELATED :: does not classify a persona's folder
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_persona_folder :: rs-5fb46795cc :: unified-headless-wrapper-builder:uhw_kernel.lifecycle.read_newest_memento_times :: UNRELATED :: does not classify a persona's folder
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_persona_folder :: rs-5fb46795cc :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.read_evidence :: UNRELATED :: does not classify a persona's folder
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_persona_folder :: rs-5fb46795cc :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.__init__ :: UNRELATED :: does not classify a persona's folder
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_persona_folder :: rs-5fb46795cc :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.find_previous_run_records :: UNRELATED :: does not classify a persona's folder
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_persona_folder :: rs-5fb46795cc :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.read_previous_start :: UNRELATED :: does not classify a persona's folder
RULING unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_persona_folder :: DISTINCT it decides one persona folder's rows by the registry state, which no other function does :: reuse-receipt: bdea761e830ed705 :: search: rs-5fb46795cc
REUSE-OUTCOME bdea761e830ed705 :: rs-5fb46795cc :: WROTE_NEW returns unregistered, closed or per-segment rows :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `log.sweep.classify_segments`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_segments :: rs-8167ec6380 :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_persona_folder :: RELATED :: its callers
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_segments :: rs-8167ec6380 :: unified-headless-wrapper-builder:uhw_kernel.job_table.build_log_sweep_actions :: UNRELATED :: does not classify log segments
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_segments :: rs-8167ec6380 :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_sweep :: RELATED :: its callers
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_segments :: rs-8167ec6380 :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.is_past_retention :: RELATED :: parts it calls
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_segments :: rs-8167ec6380 :: unified-headless-wrapper-builder:uhw_kernel.session_log.list_segment_paths :: RELATED :: parts it calls
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_segments :: rs-8167ec6380 :: unified-headless-wrapper-builder:uhw_kernel.session_log.SessionLog.list_segments :: UNRELATED :: does not classify log segments
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_segments :: rs-8167ec6380 :: unified-headless-wrapper-builder:uhw_kernel.cli.sweep_logs :: UNRELATED :: does not classify log segments
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_segments :: rs-8167ec6380 :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.get_age_minutes :: RELATED :: parts it calls
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_segments :: rs-8167ec6380 :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.SweepRow :: UNRELATED :: does not classify log segments
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_segments :: rs-8167ec6380 :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.build_segment_row :: RELATED :: parts it calls
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_segments :: rs-8167ec6380 :: unified-headless-wrapper-builder:uhw_kernel.archive_sweep.classify_archive :: RELATED :: picks archive files by age, with no size cap
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_segments :: rs-8167ec6380 :: unified-headless-wrapper-builder:uhw_kernel.archive_sweep.sweep_archive :: UNRELATED :: does not classify log segments
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_segments :: rs-8167ec6380 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.read_evidence :: UNRELATED :: does not classify log segments
RULING unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_segments :: DISTINCT it picks a log directory's segments by age and then by size cap, which no other function does :: reuse-receipt: 79b58e1b30db2a3d :: search: rs-8167ec6380
REUSE-OUTCOME 79b58e1b30db2a3d :: rs-8167ec6380 :: WROTE_NEW returns rows, sparing the two newest :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `log.sweep.classify_sweep`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_sweep :: rs-3c47395874 :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_persona_folder :: RELATED :: it calls these
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_sweep :: rs-3c47395874 :: unified-headless-wrapper-builder:uhw_kernel.job_table.build_log_sweep_actions :: RELATED :: binds it to apply and preview
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_sweep :: rs-3c47395874 :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.list_folder_files :: UNRELATED :: does not classify a whole sweep
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_sweep :: rs-3c47395874 :: unified-headless-wrapper-builder:uhw_kernel.cli.sweep_logs :: UNRELATED :: does not classify a whole sweep
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_sweep :: rs-3c47395874 :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_segments :: RELATED :: it calls these
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_sweep :: rs-3c47395874 :: unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.preview_run :: UNRELATED :: does not classify a whole sweep
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_sweep :: rs-3c47395874 :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_whole_folder :: UNRELATED :: does not classify a whole sweep
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_sweep :: rs-3c47395874 :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.SweepRow :: UNRELATED :: does not classify a whole sweep
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_sweep :: rs-3c47395874 :: unified-headless-wrapper-builder:uhw_kernel.session_log.SessionLog.list_segments :: UNRELATED :: does not classify a whole sweep
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_sweep :: rs-3c47395874 :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.SweptFile :: UNRELATED :: does not classify a whole sweep
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_sweep :: rs-3c47395874 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.read_evidence :: UNRELATED :: does not classify a whole sweep
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_sweep :: rs-3c47395874 :: unified-headless-wrapper-builder:uhw_kernel.archive_sweep.classify_archive :: UNRELATED :: does not classify a whole sweep
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_sweep :: rs-3c47395874 :: unified-headless-wrapper-builder:uhw_kernel.archive_sweep.sweep_archive :: UNRELATED :: does not classify a whole sweep
RULING unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_sweep :: DISTINCT it walks the personas and kernel log folders into every row a sweep would delete :: reuse-receipt: 39de8271fa4a52bc :: search: rs-3c47395874
REUSE-OUTCOME 39de8271fa4a52bc :: rs-3c47395874 :: WROTE_NEW returns the rows of both :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `log.sweep.classify_whole_folder`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_whole_folder :: rs-3a0a9c4aa0 :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.is_past_retention :: RELATED :: it uses these
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_whole_folder :: rs-3a0a9c4aa0 :: unified-headless-wrapper-builder:uhw_kernel.job_table.build_log_sweep_actions :: UNRELATED :: does not classify a whole folder
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_whole_folder :: rs-3a0a9c4aa0 :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_sweep :: UNRELATED :: does not classify a whole folder
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_whole_folder :: rs-3a0a9c4aa0 :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_persona_folder :: RELATED :: its caller
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_whole_folder :: rs-3a0a9c4aa0 :: unified-headless-wrapper-builder:uhw_kernel.archive_sweep.classify_archive :: UNRELATED :: does not classify a whole folder
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_whole_folder :: rs-3a0a9c4aa0 :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.SweepRow :: RELATED :: it uses these
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_whole_folder :: rs-3a0a9c4aa0 :: unified-headless-wrapper-builder:uhw_kernel.archive_sweep.sweep_archive :: UNRELATED :: does not classify a whole folder
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_whole_folder :: rs-3a0a9c4aa0 :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.get_folder_sweep_reason :: UNRELATED :: does not classify a whole folder
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_whole_folder :: rs-3a0a9c4aa0 :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.SweptFile :: UNRELATED :: does not classify a whole folder
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_whole_folder :: rs-3a0a9c4aa0 :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.build_segment_row :: RELATED :: makes the row of one segment
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_whole_folder :: rs-3a0a9c4aa0 :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_segments :: UNRELATED :: does not classify a whole folder
RULING unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_whole_folder :: DISTINCT it makes the one row of a folder deleted whole when past retention, which no other function does :: reuse-receipt: 766d77dd2dc3a570 :: search: rs-3a0a9c4aa0
REUSE-OUTCOME 766d77dd2dc3a570 :: rs-3a0a9c4aa0 :: WROTE_NEW returns the SweepRow or None :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `log.sweep.get_age_minutes`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.get_age_minutes :: rs-fc1a52ef9d :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.read_file_facts :: RELATED :: gives the modified time
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.get_age_minutes :: rs-fc1a52ef9d :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_reread.get_file_identity :: UNRELATED :: does not compute a file's age
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.get_age_minutes :: rs-fc1a52ef9d :: unified-headless-wrapper-builder:uhw_kernel.config.engine_account_settings.build_lapse_record :: UNRELATED :: does not compute a file's age
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.get_age_minutes :: rs-fc1a52ef9d :: unified-headless-wrapper-builder:uhw_kernel.archive_sweep.classify_archive :: RELATED :: uses this helper
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.get_age_minutes :: rs-fc1a52ef9d :: unified-headless-wrapper-builder:uhw_kernel.kernel_clock.get_now :: UNRELATED :: does not compute a file's age
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.get_age_minutes :: rs-fc1a52ef9d :: unified-headless-wrapper-builder:uhw_kernel.session.Session.describe_open_call :: UNRELATED :: does not compute a file's age
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.get_age_minutes :: rs-fc1a52ef9d :: unified-headless-wrapper-builder:uhw_kernel.lifecycle.read_newest_memento_times :: UNRELATED :: does not compute a file's age
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.get_age_minutes :: rs-fc1a52ef9d :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_persona_folder :: UNRELATED :: does not compute a file's age
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.get_age_minutes :: rs-fc1a52ef9d :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager.init :: UNRELATED :: does not compute a file's age
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.get_age_minutes :: rs-fc1a52ef9d :: unified-headless-wrapper-builder:uhw_kernel.vetting.build_program_key :: UNRELATED :: does not compute a file's age
RULING unified-headless-wrapper-builder:uhw_kernel.log.sweep.get_age_minutes :: DISTINCT it floors a file's age to minutes and returns None for a future time, which no other function does :: reuse-receipt: ba117afdcde0f886 :: search: rs-fc1a52ef9d
REUSE-OUTCOME ba117afdcde0f886 :: rs-fc1a52ef9d :: WROTE_NEW returns the whole minutes or None :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `log.sweep.get_folder_sweep_reason`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.get_folder_sweep_reason :: rs-2d57c4da53 :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_persona_folder :: RELATED :: its caller
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.get_folder_sweep_reason :: rs-2d57c4da53 :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.get_registry_states :: RELATED :: builds the states it reads
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.get_folder_sweep_reason :: rs-2d57c4da53 :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_sweep :: UNRELATED :: does not give a folder's sweep reason
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.get_folder_sweep_reason :: rs-2d57c4da53 :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.SweepRow :: UNRELATED :: does not give a folder's sweep reason
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.get_folder_sweep_reason :: rs-2d57c4da53 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.decide_start_reason :: UNRELATED :: does not give a folder's sweep reason
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.get_folder_sweep_reason :: rs-2d57c4da53 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.read_evidence :: UNRELATED :: does not give a folder's sweep reason
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.get_folder_sweep_reason :: rs-2d57c4da53 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.__init__ :: UNRELATED :: does not give a folder's sweep reason
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.sweep.get_folder_sweep_reason :: rs-2d57c4da53 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.find_previous_run_records :: UNRELATED :: does not give a folder's sweep reason
RULING unified-headless-wrapper-builder:uhw_kernel.log.sweep.get_folder_sweep_reason :: DISTINCT it names why a whole folder may be swept from the registry states, which no other function does :: reuse-receipt: 873798e4616b9bd3 :: search: rs-2d57c4da53
REUSE-OUTCOME 873798e4616b9bd3 :: rs-2d57c4da53 :: WROTE_NEW returns unregistered, closed or None :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```
