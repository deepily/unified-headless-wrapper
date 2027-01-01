# Reuse records of the older functions of `kernel_service`

Reviewer: Rachel. Head read: `15ae6d7`. Rulings rest on the source; no capability page was read.

## `kernel_service.build_gate_wiring`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_gate_wiring :: rs-0a84e84059 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_rules :: RELATED :: parts it calls
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_gate_wiring :: rs-0a84e84059 :: unified-headless-wrapper-builder:uhw_kernel.lupin_connection.load_lupin_connection :: RELATED :: parts it calls
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_gate_wiring :: rs-0a84e84059 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.choose_readers :: RELATED :: parts it calls
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_gate_wiring :: rs-0a84e84059 :: unified-headless-wrapper-builder:uhw_kernel.gate_settlement.build_settle_gate :: RELATED :: parts it calls
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_gate_wiring :: rs-0a84e84059 :: unified-headless-wrapper-builder:uhw_kernel.lupin_connection.read_key_file_path :: UNRELATED :: does not wire the gate
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_gate_wiring :: rs-0a84e84059 :: unified-headless-wrapper-builder:uhw_kernel.__main__.load_trust_gate :: UNRELATED :: does not wire the gate
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_gate_wiring :: rs-0a84e84059 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_credential_read :: UNRELATED :: does not wire the gate
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_gate_wiring :: rs-0a84e84059 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_match_rule :: UNRELATED :: does not wire the gate
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_gate_wiring :: rs-0a84e84059 :: unified-headless-wrapper-builder:uhw_kernel.box_host_check.read_key_file_setting :: UNRELATED :: does not wire the gate
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_gate_wiring :: rs-0a84e84059 :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.is_too_long :: UNRELATED :: does not wire the gate
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_gate_wiring :: rs-0a84e84059 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.load_memory :: UNRELATED :: does not wire the gate
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_gate_wiring :: rs-0a84e84059 :: unified-headless-wrapper-builder:uhw_kernel.__main__.resolve_documents_at_start :: RELATED :: another start step
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_gate_wiring :: rs-0a84e84059 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not wire the gate
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_gate_wiring :: rs-0a84e84059 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_quota :: UNRELATED :: does not wire the gate
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_gate_wiring :: rs-0a84e84059 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_reread.load_admission_settings :: UNRELATED :: does not wire the gate
RULING unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_gate_wiring :: DISTINCT it wires the rules, the settle gate and the gate reading for the service from the start state, which no other function does :: reuse-receipt: 553a136acaac96cb :: search: rs-0a84e84059
REUSE-OUTCOME 553a136acaac96cb :: rs-0a84e84059 :: WROTE_NEW returns the three objects :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `kernel_service.build_kernel_job_actions`

The lookup answered `BUDGET_SPENT` and left 28 of 128 entries unchecked.

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_kernel_job_actions :: rs-b09c972dbb :: unified-headless-wrapper-builder:uhw_kernel.archive_sweep.sweep_archive :: UNRELATED :: does not build these two job actions
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_kernel_job_actions :: rs-b09c972dbb :: unified-headless-wrapper-builder:uhw_kernel.archive_sweep.build_archive_sweep_action :: RELATED :: it calls these
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_kernel_job_actions :: rs-b09c972dbb :: unified-headless-wrapper-builder:uhw_kernel.job_table.build_job_table :: RELATED :: takes the actions
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_kernel_job_actions :: rs-b09c972dbb :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.apply_memento_verify :: RELATED :: the host side of the verify action
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_kernel_job_actions :: rs-b09c972dbb :: unified-headless-wrapper-builder:uhw_kernel.archive_sweep.classify_archive :: UNRELATED :: does not build these two job actions
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_kernel_job_actions :: rs-b09c972dbb :: unified-headless-wrapper-builder:uhw_kernel.archive_sweep.get_archive_directory :: RELATED :: it calls these
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_kernel_job_actions :: rs-b09c972dbb :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_whole_folder :: UNRELATED :: does not build these two job actions
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_kernel_job_actions :: rs-b09c972dbb :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.apply_sweep :: UNRELATED :: does not build these two job actions
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_kernel_job_actions :: rs-b09c972dbb :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.is_past_retention :: UNRELATED :: does not build these two job actions
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_kernel_job_actions :: rs-b09c972dbb :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_persona_folder :: UNRELATED :: does not build these two job actions
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_kernel_job_actions :: rs-b09c972dbb :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not build these two job actions
RULING unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_kernel_job_actions :: DISTINCT it hands the table its two actions built outside it, which no other function does :: reuse-receipt: 50afe3f9936abfa4 :: search: rs-b09c972dbb
REUSE-OUTCOME 50afe3f9936abfa4 :: rs-b09c972dbb :: WROTE_NEW returns the memento verify and archive sweep actions :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `kernel_service.build_start_card`

The lookup answered `BUDGET_SPENT` and left 50 of 128 entries unchecked.

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_start_card :: rs-968382c3a4 :: unified-headless-wrapper-builder:uhw_kernel.inbox.format_clock :: UNRELATED :: does not build the start card
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_start_card :: rs-968382c3a4 :: unified-headless-wrapper-builder:uhw_kernel.kernel_clock.format_time :: UNRELATED :: does not build the start card
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_start_card :: rs-968382c3a4 :: unified-headless-wrapper-builder:uhw_kernel.quota_keeper.QuotaKeeper.get_clock_words :: UNRELATED :: does not build the start card
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_start_card :: rs-968382c3a4 :: unified-headless-wrapper-builder:uhw_kernel.quota_keeper.QuotaKeeper.get_moment :: UNRELATED :: does not build the start card
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_start_card :: rs-968382c3a4 :: unified-headless-wrapper-builder:uhw_kernel.card_post.silence_card :: RELATED :: it calls this to silence the card
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_start_card :: rs-968382c3a4 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_application_time :: UNRELATED :: does not build the start card
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_start_card :: rs-968382c3a4 :: unified-headless-wrapper-builder:uhw_kernel.kernel_clock.format_precise_time :: UNRELATED :: does not build the start card
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_start_card :: rs-968382c3a4 :: unified-headless-wrapper-builder:uhw_kernel.quota_turn.build_own_turn_block :: UNRELATED :: does not build the start card
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_start_card :: rs-968382c3a4 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.queue_restarted_block :: RELATED :: words the restart notice for a persona's session, not the operator's card
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_start_card :: rs-968382c3a4 :: unified-headless-wrapper-builder:uhw_kernel.session.SessionCollaborators :: UNRELATED :: does not build the start card
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_start_card :: rs-968382c3a4 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not build the start card
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_start_card :: rs-968382c3a4 :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_message_from_frame :: UNRELATED :: does not build the start card
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_start_card :: rs-968382c3a4 :: unified-headless-wrapper-builder:uhw_kernel.socket_catch_up.build_answer_message :: UNRELATED :: does not build the start card
RULING unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_start_card :: DISTINCT it words the silent card of a start that is not the first, which no other function does :: reuse-receipt: d31b99f8c450e8e0 :: search: rs-968382c3a4
REUSE-OUTCOME d31b99f8c450e8e0 :: rs-968382c3a4 :: WROTE_NEW returns the card with reason and persona counts :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `kernel_service.build_stop_card`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_stop_card :: rs-6f2b156593 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.count_personas :: RELATED :: parts it calls
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_stop_card :: rs-6f2b156593 :: unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_human_card :: RELATED :: parts it calls
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_stop_card :: rs-6f2b156593 :: unified-headless-wrapper-builder:uhw_kernel.card_post.silence_card :: RELATED :: parts it calls
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_stop_card :: rs-6f2b156593 :: unified-headless-wrapper-builder:uhw_kernel.card_post.build_card_query :: UNRELATED :: does not build the stop card
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_stop_card :: rs-6f2b156593 :: unified-headless-wrapper-builder:uhw_kernel.card_poster.CardPoster.post_card :: UNRELATED :: does not build the stop card
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_stop_card :: rs-6f2b156593 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.requeue_crash_block :: UNRELATED :: does not build the stop card
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_stop_card :: rs-6f2b156593 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not build the stop card
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_stop_card :: rs-6f2b156593 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.write_next_turn :: UNRELATED :: does not build the stop card
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_stop_card :: rs-6f2b156593 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.serve_kernel :: RELATED :: its caller
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_stop_card :: rs-6f2b156593 :: unified-headless-wrapper-builder:uhw_kernel.lifecycle.DescriptorStore.__init__ :: UNRELATED :: does not build the stop card
RULING unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_stop_card :: DISTINCT it words the silent card of a plain stop with the drained, cut and killed counts :: reuse-receipt: 4736c6f67b477f6b :: search: rs-6f2b156593
REUSE-OUTCOME 4736c6f67b477f6b :: rs-6f2b156593 :: WROTE_NEW returns the card :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `kernel_service.count_personas`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.count_personas :: rs-79633b99b7 :: unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_count :: RELATED :: it calls this and does the work there
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.count_personas :: rs-79633b99b7 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.parse_whole_number :: UNRELATED :: does not name a count of personas
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.count_personas :: rs-79633b99b7 :: unified-headless-wrapper-builder:uhw_kernel.config.engine_account_settings.parse_whole_number_at_least :: UNRELATED :: does not name a count of personas
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.count_personas :: rs-79633b99b7 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not name a count of personas
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.count_personas :: rs-79633b99b7 :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_sweep :: UNRELATED :: does not name a count of personas
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.count_personas :: rs-79633b99b7 :: unified-headless-wrapper-builder:uhw_kernel.admission.defer_wake :: UNRELATED :: does not name a count of personas
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.count_personas :: rs-79633b99b7 :: unified-headless-wrapper-builder:uhw_kernel.engine_account_host.AccountMonitor.__init__ :: UNRELATED :: does not name a count of personas
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.count_personas :: rs-79633b99b7 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_stop_card :: RELATED :: its caller
RULING unified-headless-wrapper-builder:uhw_kernel.kernel_service.count_personas :: DISTINCT it binds the noun persona to build_count for the kernel's start and stop cards :: reuse-receipt: 0036353c12651038 :: search: rs-79633b99b7
REUSE-OUTCOME 0036353c12651038 :: rs-79633b99b7 :: WROTE_NEW returns the count with persona or personas :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `kernel_service.count_running_engines`

The lookup answered `BUDGET_SPENT` and left 28 of 128 entries unchecked.

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.count_running_engines :: rs-d61cc90fcd :: unified-headless-wrapper-builder:uhw_kernel.capacity.get_running_rows :: RELATED :: filters rows by running state, without counting busy ones
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.count_running_engines :: rs-d61cc90fcd :: unified-headless-wrapper-builder:uhw_kernel.registry.Registry.list_rows :: RELATED :: gives the rows it counts
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.count_running_engines :: rs-d61cc90fcd :: unified-headless-wrapper-builder:uhw_kernel.lifecycle.is_engine_living :: UNRELATED :: does not count running engines
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.count_running_engines :: rs-d61cc90fcd :: unified-headless-wrapper-builder:uhw_kernel.quota_turn.is_running :: UNRELATED :: does not count running engines
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.count_running_engines :: rs-d61cc90fcd :: unified-headless-wrapper-builder:uhw_kernel.persona_host.AdoptedProcess.is_running :: UNRELATED :: does not count running engines
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.count_running_engines :: rs-d61cc90fcd :: unified-headless-wrapper-builder:uhw_kernel.registry.Registry :: UNRELATED :: does not count running engines
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.count_running_engines :: rs-d61cc90fcd :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.get_registry_states :: UNRELATED :: does not count running engines
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.count_running_engines :: rs-d61cc90fcd :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.ServiceContext :: UNRELATED :: does not count running engines
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.count_running_engines :: rs-d61cc90fcd :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not count running engines
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.count_running_engines :: rs-d61cc90fcd :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.__init__ :: UNRELATED :: does not count running engines
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.count_running_engines :: rs-d61cc90fcd :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.start_open_sockets :: UNRELATED :: does not count running engines
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.count_running_engines :: rs-d61cc90fcd :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.prepare_service :: UNRELATED :: does not count running engines
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.count_running_engines :: rs-d61cc90fcd :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.serve_kernel :: UNRELATED :: does not count running engines
RULING unified-headless-wrapper-builder:uhw_kernel.kernel_service.count_running_engines :: DISTINCT it counts rows with a process and how many are busy for the stop record, which no other function counts :: reuse-receipt: 52f87bc391aeb76d :: search: rs-d61cc90fcd
REUSE-OUTCOME 52f87bc391aeb76d :: rs-d61cc90fcd :: WROTE_NEW returns the two numbers :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `kernel_service.decide_start_reason`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.decide_start_reason :: rs-f96afa224c :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.prepare_service :: RELATED :: its caller
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.decide_start_reason :: rs-f96afa224c :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.read_previous_start :: RELATED :: gives the previous run's facts it reads
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.decide_start_reason :: rs-f96afa224c :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.find_previous_run_records :: UNRELATED :: does not decide the start reason
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.decide_start_reason :: rs-f96afa224c :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.read_previous_run :: UNRELATED :: does not decide the start reason
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.decide_start_reason :: rs-f96afa224c :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not decide the start reason
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.decide_start_reason :: rs-f96afa224c :: unified-headless-wrapper-builder:uhw_kernel.session.Session.requeue_crash_block :: UNRELATED :: does not decide the start reason
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.decide_start_reason :: rs-f96afa224c :: unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_crash_loop_advice :: UNRELATED :: does not decide the start reason
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.decide_start_reason :: rs-f96afa224c :: unified-headless-wrapper-builder:uhw_kernel.manifest.fill_template :: UNRELATED :: does not decide the start reason
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.decide_start_reason :: rs-f96afa224c :: unified-headless-wrapper-builder:uhw_kernel.socket_frames.read_frame_kind :: UNRELATED :: does not decide the start reason
RULING unified-headless-wrapper-builder:uhw_kernel.kernel_service.decide_start_reason :: DISTINCT it names why the kernel starts from the previous run, the boot id and the stop result :: reuse-receipt: 93e99a73b4951e3b :: search: rs-f96afa224c
REUSE-OUTCOME 93e99a73b4951e3b :: rs-f96afa224c :: WROTE_NEW returns boot, restart, stop, watchdog, crash or None :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `kernel_service.end_scopes_not_taken_back`

The lookup answered `BUDGET_SPENT` and left 28 of 128 entries unchecked.

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.end_scopes_not_taken_back :: rs-1b57951f88 :: unified-headless-wrapper-builder:uhw_kernel.scope_ending.end_scopes_at_start :: RELATED :: it calls this to end the scopes
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.end_scopes_not_taken_back :: rs-1b57951f88 :: unified-headless-wrapper-builder:uhw_kernel.scope_ending.find_rows_not_taken_back :: UNRELATED :: does not end the scopes of rows not taken back
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.end_scopes_not_taken_back :: rs-1b57951f88 :: unified-headless-wrapper-builder:uhw_kernel.scope_ending.free_scope_before_launch :: UNRELATED :: does not end the scopes of rows not taken back
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.end_scopes_not_taken_back :: rs-1b57951f88 :: unified-headless-wrapper-builder:uhw_kernel.scope_ending.build_scope_ended_record :: UNRELATED :: does not end the scopes of rows not taken back
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.end_scopes_not_taken_back :: rs-1b57951f88 :: unified-headless-wrapper-builder:uhw_kernel.scope_ending.build_end_commands :: UNRELATED :: does not end the scopes of rows not taken back
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.end_scopes_not_taken_back :: rs-1b57951f88 :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.get_registry_states :: UNRELATED :: does not end the scopes of rows not taken back
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.end_scopes_not_taken_back :: rs-1b57951f88 :: unified-headless-wrapper-builder:uhw_kernel.host_scope.find_host_can_scope :: UNRELATED :: does not end the scopes of rows not taken back
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.end_scopes_not_taken_back :: rs-1b57951f88 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.serve_kernel :: UNRELATED :: does not end the scopes of rows not taken back
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.end_scopes_not_taken_back :: rs-1b57951f88 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.adopt :: UNRELATED :: does not end the scopes of rows not taken back
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.end_scopes_not_taken_back :: rs-1b57951f88 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.apply_start_plan :: RELATED :: makes the plan it reads
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.end_scopes_not_taken_back :: rs-1b57951f88 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.prepare_service :: UNRELATED :: does not end the scopes of rows not taken back
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.end_scopes_not_taken_back :: rs-1b57951f88 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.begin_respin :: UNRELATED :: does not end the scopes of rows not taken back
RULING unified-headless-wrapper-builder:uhw_kernel.kernel_service.end_scopes_not_taken_back :: DISTINCT it builds the ids and states from the registry and plan for end_scopes_at_start, which no other function does :: reuse-receipt: 5826d9b4ddf557a8 :: search: rs-1b57951f88
REUSE-OUTCOME 5826d9b4ddf557a8 :: rs-1b57951f88 :: WROTE_NEW passes rows not taken back to end_scopes_at_start :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `kernel_service.find_previous_run_records`

The lookup answered `BUDGET_SPENT` and left 28 of 128 entries unchecked.

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.find_previous_run_records :: rs-a0d86a9f6d :: unified-headless-wrapper-builder:uhw_kernel.log.segment_reader.read_records_newest_first :: RELATED :: yields every complete record newest first, the walk this function writes again
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.find_previous_run_records :: rs-a0d86a9f6d :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.read_previous_run :: RELATED :: its callers' side, which use the two records it returns
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.find_previous_run_records :: rs-a0d86a9f6d :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.read_previous_start :: RELATED :: its callers' side, which use the two records it returns
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.find_previous_run_records :: rs-a0d86a9f6d :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.read_evidence :: UNRELATED :: does not find the previous run's records
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.find_previous_run_records :: rs-a0d86a9f6d :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.__init__ :: UNRELATED :: does not find the previous run's records
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.find_previous_run_records :: rs-a0d86a9f6d :: unified-headless-wrapper-builder:uhw_kernel.inbox.Inbox.take_envelope :: UNRELATED :: does not find the previous run's records
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.find_previous_run_records :: rs-a0d86a9f6d :: unified-headless-wrapper-builder:uhw_kernel.lifecycle.read_newest_memento_times :: UNRELATED :: does not find the previous run's records
RULING unified-headless-wrapper-builder:uhw_kernel.kernel_service.find_previous_run_records :: EXTEND unified-headless-wrapper-builder:uhw_kernel.log.segment_reader.read_records_newest_first :: reuse-receipt: 00958018aad7f1ac
REUSE-OUTCOME 00958018aad7f1ac :: rs-a0d86a9f6d :: EXTENDED unified-headless-wrapper-builder:uhw_kernel.log.segment_reader.read_records_newest_first :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `kernel_service.kill_engine`

The lookup answered `BUDGET_SPENT` and left 28 of 128 entries unchecked.

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.kill_engine :: rs-adfcad5075 :: unified-headless-wrapper-builder:uhw_kernel.lifecycle.is_engine_living :: UNRELATED :: does not kill an engine process
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.kill_engine :: rs-adfcad5075 :: unified-headless-wrapper-builder:uhw_kernel.session.Session :: UNRELATED :: does not kill an engine process
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.kill_engine :: rs-adfcad5075 :: unified-headless-wrapper-builder:uhw_kernel.scope_ending.build_end_commands :: RELATED :: builds the commands that end a scope, not a signal
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.kill_engine :: rs-adfcad5075 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.settle_rows_in_passage :: RELATED :: its callers' side
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.kill_engine :: rs-adfcad5075 :: unified-headless-wrapper-builder:uhw_kernel.scope_ending.free_scope_name :: UNRELATED :: does not kill an engine process
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.kill_engine :: rs-adfcad5075 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.AdoptedProcess.is_running :: UNRELATED :: does not kill an engine process
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.kill_engine :: rs-adfcad5075 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.stop_session :: UNRELATED :: does not kill an engine process
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.kill_engine :: rs-adfcad5075 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.is_process_alive :: UNRELATED :: does not kill an engine process
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.kill_engine :: rs-adfcad5075 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.AdoptedProcess :: UNRELATED :: does not kill an engine process
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.kill_engine :: rs-adfcad5075 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.apply_start_plan :: RELATED :: its callers' side
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.kill_engine :: rs-adfcad5075 :: unified-headless-wrapper-builder:uhw_kernel.engine_account.gate_turn :: UNRELATED :: does not kill an engine process
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.kill_engine :: rs-adfcad5075 :: unified-headless-wrapper-builder:uhw_kernel.turn_end.decide_turn_end :: UNRELATED :: does not kill an engine process
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.kill_engine :: rs-adfcad5075 :: unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.judge_turn_end :: UNRELATED :: does not kill an engine process
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.kill_engine :: rs-adfcad5075 :: unified-headless-wrapper-builder:uhw_kernel.gate_settlement.build_settle_gate :: UNRELATED :: does not kill an engine process
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.kill_engine :: rs-adfcad5075 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not kill an engine process
RULING unified-headless-wrapper-builder:uhw_kernel.kernel_service.kill_engine :: DISTINCT it kills an engine's process group, else the process, with no wait, which no other function does :: reuse-receipt: 7dc18305b679995f :: search: rs-adfcad5075
REUSE-OUTCOME 7dc18305b679995f :: rs-adfcad5075 :: WROTE_NEW sends SIGKILL and ignores a gone or forbidden process :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```
