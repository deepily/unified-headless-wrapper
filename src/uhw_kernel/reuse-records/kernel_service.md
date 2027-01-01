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

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_kernel_job_actions :: rs-9ab4ef2ca3 :: unified-headless-wrapper-builder:uhw_kernel.archive_sweep.sweep_archive :: UNRELATED :: does not build these two job actions
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_kernel_job_actions :: rs-9ab4ef2ca3 :: unified-headless-wrapper-builder:uhw_kernel.archive_sweep.build_archive_sweep_action :: RELATED :: it calls these
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_kernel_job_actions :: rs-9ab4ef2ca3 :: unified-headless-wrapper-builder:uhw_kernel.job_table.build_job_table :: RELATED :: takes the actions
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_kernel_job_actions :: rs-9ab4ef2ca3 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.apply_memento_verify :: RELATED :: the host side of the verify action
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_kernel_job_actions :: rs-9ab4ef2ca3 :: unified-headless-wrapper-builder:uhw_kernel.archive_sweep.classify_archive :: UNRELATED :: does not build these two job actions
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_kernel_job_actions :: rs-9ab4ef2ca3 :: unified-headless-wrapper-builder:uhw_kernel.archive_sweep.get_archive_directory :: RELATED :: it calls these
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_kernel_job_actions :: rs-9ab4ef2ca3 :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_whole_folder :: UNRELATED :: does not build these two job actions
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_kernel_job_actions :: rs-9ab4ef2ca3 :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.apply_sweep :: UNRELATED :: does not build these two job actions
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_kernel_job_actions :: rs-9ab4ef2ca3 :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.is_past_retention :: UNRELATED :: does not build these two job actions
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_kernel_job_actions :: rs-9ab4ef2ca3 :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_persona_folder :: UNRELATED :: does not build these two job actions
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_kernel_job_actions :: rs-9ab4ef2ca3 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not build these two job actions
RULING unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_kernel_job_actions :: DISTINCT it hands the table its two actions built outside it, which no other function does :: reuse-receipt: 2cce641aa8e54fd3 :: search: rs-9ab4ef2ca3
REUSE-OUTCOME 2cce641aa8e54fd3 :: rs-9ab4ef2ca3 :: WROTE_NEW returns the memento verify and archive sweep actions :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `kernel_service.build_start_card`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_start_card :: rs-115ae9d1bc :: unified-headless-wrapper-builder:uhw_kernel.inbox.format_clock :: UNRELATED :: does not build the start card
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_start_card :: rs-115ae9d1bc :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.count_personas :: RELATED :: Words the persona count it puts in the card.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_start_card :: rs-115ae9d1bc :: unified-headless-wrapper-builder:uhw_kernel.kernel_clock.format_time :: UNRELATED :: does not build the start card
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_start_card :: rs-115ae9d1bc :: unified-headless-wrapper-builder:uhw_kernel.quota_keeper.QuotaKeeper.get_clock_words :: UNRELATED :: does not build the start card
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_start_card :: rs-115ae9d1bc :: unified-headless-wrapper-builder:uhw_kernel.quota_keeper.QuotaKeeper.get_moment :: UNRELATED :: does not build the start card
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_start_card :: rs-115ae9d1bc :: unified-headless-wrapper-builder:uhw_kernel.card_post.silence_card :: RELATED :: it calls this to silence the card
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_start_card :: rs-115ae9d1bc :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_application_time :: UNRELATED :: does not build the start card
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_start_card :: rs-115ae9d1bc :: unified-headless-wrapper-builder:uhw_kernel.kernel_clock.format_precise_time :: UNRELATED :: does not build the start card
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_start_card :: rs-115ae9d1bc :: unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_human_card :: RELATED :: Builds the card it returns.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_start_card :: rs-115ae9d1bc :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.decide_start_reason :: RELATED :: Supplies the reason word it is given.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_start_card :: rs-115ae9d1bc :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.queue_restarted_block :: RELATED :: words the restart notice for a persona's session, not the operator's card
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_start_card :: rs-115ae9d1bc :: unified-headless-wrapper-builder:uhw_kernel.session.SessionCollaborators :: UNRELATED :: does not build the start card
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_start_card :: rs-115ae9d1bc :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not build the start card
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_start_card :: rs-115ae9d1bc :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_message_from_frame :: UNRELATED :: does not build the start card
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_start_card :: rs-115ae9d1bc :: unified-headless-wrapper-builder:uhw_kernel.socket_catch_up.build_answer_message :: UNRELATED :: does not build the start card
RULING unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_start_card :: DISTINCT it words the silent card of a start that is not the first, which no other function does :: reuse-receipt: f5006189b2c73d94 :: search: rs-115ae9d1bc
REUSE-OUTCOME f5006189b2c73d94 :: rs-115ae9d1bc :: WROTE_NEW returns the card with reason and persona counts :: 9da055ed-3038-441d-875a-019d134a56eb#diff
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

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.count_running_engines :: rs-0750eda604 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.describe_engines :: UNRELATED :: Lists engine versions and their approval, and counts no running engine.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.count_running_engines :: rs-0750eda604 :: unified-headless-wrapper-builder:uhw_kernel.capacity.get_running_rows :: RELATED :: filters rows by running state, without counting busy ones
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.count_running_engines :: rs-0750eda604 :: unified-headless-wrapper-builder:uhw_kernel.registry.Registry.list_rows :: RELATED :: gives the rows it counts
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.count_running_engines :: rs-0750eda604 :: unified-headless-wrapper-builder:uhw_kernel.lifecycle.is_engine_living :: UNRELATED :: does not count running engines
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.count_running_engines :: rs-0750eda604 :: unified-headless-wrapper-builder:uhw_kernel.quota_turn.is_running :: UNRELATED :: does not count running engines
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.count_running_engines :: rs-0750eda604 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.AdoptedProcess.is_running :: UNRELATED :: does not count running engines
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.count_running_engines :: rs-0750eda604 :: unified-headless-wrapper-builder:uhw_kernel.registry.Registry :: UNRELATED :: does not count running engines
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.count_running_engines :: rs-0750eda604 :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.get_registry_states :: UNRELATED :: does not count running engines
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.count_running_engines :: rs-0750eda604 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.is_process_alive :: UNRELATED :: Tests one process number.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.count_running_engines :: rs-0750eda604 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.ServiceContext :: UNRELATED :: does not count running engines
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.count_running_engines :: rs-0750eda604 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not count running engines
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.count_running_engines :: rs-0750eda604 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.__init__ :: UNRELATED :: does not count running engines
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.count_running_engines :: rs-0750eda604 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.start_open_sockets :: UNRELATED :: does not count running engines
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.count_running_engines :: rs-0750eda604 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.prepare_service :: UNRELATED :: does not count running engines
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.count_running_engines :: rs-0750eda604 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.serve_kernel :: UNRELATED :: does not count running engines
RULING unified-headless-wrapper-builder:uhw_kernel.kernel_service.count_running_engines :: DISTINCT it counts rows with a process and how many are busy for the stop record, which no other function counts :: reuse-receipt: 21d13a9383ba6752 :: search: rs-0750eda604
REUSE-OUTCOME 21d13a9383ba6752 :: rs-0750eda604 :: WROTE_NEW returns the two numbers :: 9da055ed-3038-441d-875a-019d134a56eb#diff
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

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.end_scopes_not_taken_back :: rs-8853ce8121 :: unified-headless-wrapper-builder:uhw_kernel.scope_ending.end_scopes_at_start :: RELATED :: it calls this to end the scopes
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.end_scopes_not_taken_back :: rs-8853ce8121 :: unified-headless-wrapper-builder:uhw_kernel.scope_ending.find_rows_not_taken_back :: UNRELATED :: does not end the scopes of rows not taken back
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.end_scopes_not_taken_back :: rs-8853ce8121 :: unified-headless-wrapper-builder:uhw_kernel.scope_ending.free_scope_before_launch :: UNRELATED :: does not end the scopes of rows not taken back
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.end_scopes_not_taken_back :: rs-8853ce8121 :: unified-headless-wrapper-builder:uhw_kernel.scope_ending.build_scope_ended_record :: UNRELATED :: does not end the scopes of rows not taken back
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.end_scopes_not_taken_back :: rs-8853ce8121 :: unified-headless-wrapper-builder:uhw_kernel.scope_ending.run_scope_command :: UNRELATED :: Runs one command and is given to this only as the runner further down.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.end_scopes_not_taken_back :: rs-8853ce8121 :: unified-headless-wrapper-builder:uhw_kernel.scope_ending.build_end_commands :: UNRELATED :: does not end the scopes of rows not taken back
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.end_scopes_not_taken_back :: rs-8853ce8121 :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.get_registry_states :: UNRELATED :: does not end the scopes of rows not taken back
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.end_scopes_not_taken_back :: rs-8853ce8121 :: unified-headless-wrapper-builder:uhw_kernel.host_scope.find_host_can_scope :: UNRELATED :: does not end the scopes of rows not taken back
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.end_scopes_not_taken_back :: rs-8853ce8121 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.serve_kernel :: UNRELATED :: does not end the scopes of rows not taken back
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.end_scopes_not_taken_back :: rs-8853ce8121 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.adopt :: UNRELATED :: does not end the scopes of rows not taken back
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.end_scopes_not_taken_back :: rs-8853ce8121 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.apply_start_plan :: RELATED :: makes the plan it reads
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.end_scopes_not_taken_back :: rs-8853ce8121 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.prepare_service :: UNRELATED :: does not end the scopes of rows not taken back
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.end_scopes_not_taken_back :: rs-8853ce8121 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.begin_respin :: UNRELATED :: does not end the scopes of rows not taken back
RULING unified-headless-wrapper-builder:uhw_kernel.kernel_service.end_scopes_not_taken_back :: DISTINCT it builds the ids and states from the registry and plan for end_scopes_at_start, which no other function does :: reuse-receipt: 9f53f86149053b9e :: search: rs-8853ce8121
REUSE-OUTCOME 9f53f86149053b9e :: rs-8853ce8121 :: WROTE_NEW passes rows not taken back to end_scopes_at_start :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `kernel_service.find_previous_run_records`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.find_previous_run_records :: rs-c4987fa9a9 :: unified-headless-wrapper-builder:uhw_kernel.log.segment_reader.read_records_newest_first :: RELATED :: yields every complete record newest first, the walk this function writes again
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.find_previous_run_records :: rs-c4987fa9a9 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.read_previous_run :: RELATED :: its callers' side, which use the two records it returns
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.find_previous_run_records :: rs-c4987fa9a9 :: unified-headless-wrapper-builder:uhw_kernel.watch.read_records :: RELATED :: Reads records forward for the watch command and stops at no kernel start.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.find_previous_run_records :: rs-c4987fa9a9 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.read_previous_start :: RELATED :: its callers' side, which use the two records it returns
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.find_previous_run_records :: rs-c4987fa9a9 :: unified-headless-wrapper-builder:uhw_kernel.session_log.SessionLog.list_segments :: RELATED :: List segments, which this lists with its own glob.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.find_previous_run_records :: rs-c4987fa9a9 :: unified-headless-wrapper-builder:uhw_kernel.session_log.list_segment_paths :: RELATED :: List segments, which this lists with its own glob.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.find_previous_run_records :: rs-c4987fa9a9 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.read_evidence :: UNRELATED :: does not find the previous run's records
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.find_previous_run_records :: rs-c4987fa9a9 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.__init__ :: UNRELATED :: does not find the previous run's records
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.find_previous_run_records :: rs-c4987fa9a9 :: unified-headless-wrapper-builder:uhw_kernel.inbox.Inbox.take_envelope :: UNRELATED :: does not find the previous run's records
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.find_previous_run_records :: rs-c4987fa9a9 :: unified-headless-wrapper-builder:uhw_kernel.lifecycle.read_newest_memento_times :: UNRELATED :: does not find the previous run's records
RULING unified-headless-wrapper-builder:uhw_kernel.kernel_service.find_previous_run_records :: EXTEND unified-headless-wrapper-builder:uhw_kernel.log.segment_reader.read_records_newest_first :: reuse-receipt: 64478ab8b96c0d5d
REUSE-OUTCOME 64478ab8b96c0d5d :: rs-c4987fa9a9 :: EXTENDED unified-headless-wrapper-builder:uhw_kernel.log.segment_reader.read_records_newest_first :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `kernel_service.kill_engine`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.kill_engine :: rs-35b62af0fa :: unified-headless-wrapper-builder:uhw_kernel.session.Session.end_process_group_now :: RELATED :: Signal the group of a session's own process object, while this has only a number from a former run.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.kill_engine :: rs-35b62af0fa :: unified-headless-wrapper-builder:uhw_kernel.session.Session.end_process_group :: RELATED :: Signal the group of a session's own process object, while this has only a number from a former run.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.kill_engine :: rs-35b62af0fa :: unified-headless-wrapper-builder:uhw_kernel.lifecycle.is_engine_living :: UNRELATED :: does not kill an engine process
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.kill_engine :: rs-35b62af0fa :: unified-headless-wrapper-builder:uhw_kernel.session.Session :: UNRELATED :: does not kill an engine process
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.kill_engine :: rs-35b62af0fa :: unified-headless-wrapper-builder:uhw_kernel.scope_ending.build_end_commands :: RELATED :: builds the commands that end a scope, not a signal
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.kill_engine :: rs-35b62af0fa :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.settle_rows_in_passage :: RELATED :: its callers' side
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.kill_engine :: rs-35b62af0fa :: unified-headless-wrapper-builder:uhw_kernel.scope_ending.free_scope_name :: UNRELATED :: does not kill an engine process
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.kill_engine :: rs-35b62af0fa :: unified-headless-wrapper-builder:uhw_kernel.session.Session.decide_failed_launch :: RELATED :: Session paths that end an engine for a failed launch or an interrupt.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.kill_engine :: rs-35b62af0fa :: unified-headless-wrapper-builder:uhw_kernel.persona_host.AdoptedProcess.is_running :: UNRELATED :: does not kill an engine process
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.kill_engine :: rs-35b62af0fa :: unified-headless-wrapper-builder:uhw_kernel.session.Session.interrupt :: RELATED :: Session paths that end an engine for a failed launch or an interrupt.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.kill_engine :: rs-35b62af0fa :: unified-headless-wrapper-builder:uhw_kernel.engine_account.gate_turn :: UNRELATED :: does not kill an engine process
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.kill_engine :: rs-35b62af0fa :: unified-headless-wrapper-builder:uhw_kernel.turn_end.decide_turn_end :: UNRELATED :: does not kill an engine process
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.kill_engine :: rs-35b62af0fa :: unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.judge_turn_end :: UNRELATED :: does not kill an engine process
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.kill_engine :: rs-35b62af0fa :: unified-headless-wrapper-builder:uhw_kernel.gate_settlement.build_settle_gate :: UNRELATED :: does not kill an engine process
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.kill_engine :: rs-35b62af0fa :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not kill an engine process
RULING unified-headless-wrapper-builder:uhw_kernel.kernel_service.kill_engine :: DISTINCT it kills an engine's process group, else the process, with no wait, which no other function does :: reuse-receipt: 6c0b8f75176206fa :: search: rs-35b62af0fa
REUSE-OUTCOME 6c0b8f75176206fa :: rs-35b62af0fa :: WROTE_NEW sends SIGKILL and ignores a gone or forbidden process :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `kernel_service.read_boot_id`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.read_boot_id :: rs-49fe1f66b0 :: unified-headless-wrapper-builder:uhw_kernel.file_reading.read_text_file :: RELATED :: returns the raw text or None on OSError, without stripping or catching a decode error
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.read_boot_id :: rs-49fe1f66b0 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_text_file :: RELATED :: raises on error
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.read_boot_id :: rs-49fe1f66b0 :: unified-headless-wrapper-builder:uhw_kernel.rendered_places.read_plain_text :: UNRELATED :: does not read the boot id
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.read_boot_id :: rs-49fe1f66b0 :: unified-headless-wrapper-builder:uhw_kernel.cli.call_kernel :: UNRELATED :: does not read the boot id
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.read_boot_id :: rs-49fe1f66b0 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.prepare_service :: UNRELATED :: does not read the boot id
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.read_boot_id :: rs-49fe1f66b0 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.read_previous_start :: UNRELATED :: does not read the boot id
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.read_boot_id :: rs-49fe1f66b0 :: unified-headless-wrapper-builder:uhw_kernel.engine_account.parse_model_list :: UNRELATED :: does not read the boot id
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.read_boot_id :: rs-49fe1f66b0 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not read the boot id
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.read_boot_id :: rs-49fe1f66b0 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.decide_start_reason :: UNRELATED :: does not read the boot id
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.read_boot_id :: rs-49fe1f66b0 :: unified-headless-wrapper-builder:uhw_kernel.__main__.detect_privileged_account :: UNRELATED :: does not read the boot id
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.read_boot_id :: rs-49fe1f66b0 :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_message_from_frame :: UNRELATED :: does not read the boot id
RULING unified-headless-wrapper-builder:uhw_kernel.kernel_service.read_boot_id :: DISTINCT it reads the boot id stripped, returning None for an unreadable, undecodable or empty file, which the plain readers do not all do :: reuse-receipt: 23bc51a643143db0 :: search: rs-49fe1f66b0
REUSE-OUTCOME 23bc51a643143db0 :: rs-49fe1f66b0 :: WROTE_NEW returns the id or None :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `kernel_service.read_previous_start`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.read_previous_start :: rs-b908838832 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.find_previous_run_records :: RELATED :: it calls this and does the finding there
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.read_previous_start :: rs-b908838832 :: unified-headless-wrapper-builder:uhw_kernel.log.segment_reader.read_records_newest_first :: UNRELATED :: does not read the previous start
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.read_previous_start :: rs-b908838832 :: unified-headless-wrapper-builder:uhw_kernel.watch.read_records :: UNRELATED :: does not read the previous start
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.read_previous_start :: rs-b908838832 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.read_previous_run :: RELATED :: reads another pair of facts from the previous run
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.read_previous_start :: rs-b908838832 :: unified-headless-wrapper-builder:uhw_kernel.session_log.SessionLog.list_segments :: UNRELATED :: does not read the previous start
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.read_previous_start :: rs-b908838832 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.prepare_service :: UNRELATED :: does not read the previous start
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.read_previous_start :: rs-b908838832 :: unified-headless-wrapper-builder:uhw_kernel.session_log.list_segment_paths :: UNRELATED :: does not read the previous start
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.read_previous_start :: rs-b908838832 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_kept_lines :: UNRELATED :: does not read the previous start
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.read_previous_start :: rs-b908838832 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.read_evidence :: UNRELATED :: does not read the previous start
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.read_previous_start :: rs-b908838832 :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_persona_folder :: UNRELATED :: does not read the previous start
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.read_previous_start :: rs-b908838832 :: unified-headless-wrapper-builder:uhw_kernel.socket_frames.read_frame_kind :: UNRELATED :: does not read the previous start
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.read_previous_start :: rs-b908838832 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.__init__ :: UNRELATED :: does not read the previous start
RULING unified-headless-wrapper-builder:uhw_kernel.kernel_service.read_previous_start :: DISTINCT it reduces the previous run's records to the stopping reason and boot id, which no other function does :: reuse-receipt: 49fb567b209c343d :: search: rs-b908838832
REUSE-OUTCOME 49fb567b209c343d :: rs-b908838832 :: WROTE_NEW returns the two facts or None :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `kernel_service.read_stop_result`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.read_stop_result :: rs-b73641d341 :: unified-headless-wrapper-builder:uhw_kernel.file_reading.read_text_file :: RELATED :: read a file and leave it
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.read_stop_result :: rs-b73641d341 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_text_file :: RELATED :: read a file and leave it
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.read_stop_result :: rs-b73641d341 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.prepare_service :: UNRELATED :: does not read and remove the stop result
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.read_stop_result :: rs-b73641d341 :: unified-headless-wrapper-builder:uhw_kernel.rendered_places.read_plain_text :: UNRELATED :: does not read and remove the stop result
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.read_stop_result :: rs-b73641d341 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.__init__ :: UNRELATED :: does not read and remove the stop result
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.read_stop_result :: rs-b73641d341 :: unified-headless-wrapper-builder:uhw_kernel.job_table.build_log_sweep_actions :: UNRELATED :: does not read and remove the stop result
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.read_stop_result :: rs-b73641d341 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not read and remove the stop result
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.read_stop_result :: rs-b73641d341 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_session :: UNRELATED :: does not read and remove the stop result
RULING unified-headless-wrapper-builder:uhw_kernel.kernel_service.read_stop_result :: DISTINCT it reads the first line of the unit's stop result and removes the file, which no reader does :: reuse-receipt: 82253d78854b2165 :: search: rs-b73641d341
REUSE-OUTCOME 82253d78854b2165 :: rs-b73641d341 :: WROTE_NEW returns the word or None and unlinks :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `kernel_service.release_socket_lock`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.release_socket_lock :: rs-e84af59ec5 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.ServiceContext :: RELATED :: holds the descriptor
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.release_socket_lock :: rs-e84af59ec5 :: unified-headless-wrapper-builder:uhw_kernel.control_api.require_release_caller :: UNRELATED :: does not release the socket lock
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.release_socket_lock :: rs-e84af59ec5 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.take_socket_lock :: RELATED :: takes the lock this releases
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.release_socket_lock :: rs-e84af59ec5 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.stop_session :: UNRELATED :: does not release the socket lock
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.release_socket_lock :: rs-e84af59ec5 :: unified-headless-wrapper-builder:uhw_kernel.session.SessionCollaborators :: UNRELATED :: does not release the socket lock
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.release_socket_lock :: rs-e84af59ec5 :: unified-headless-wrapper-builder:uhw_kernel.lupin_compat.write_broadcast_ack :: UNRELATED :: does not release the socket lock
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.release_socket_lock :: rs-e84af59ec5 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.record_process :: UNRELATED :: does not release the socket lock
RULING unified-headless-wrapper-builder:uhw_kernel.kernel_service.release_socket_lock :: DISTINCT it closes the context's socket lock once, which no other function does :: reuse-receipt: e40b8d0a03d325fd :: search: rs-e84af59ec5
REUSE-OUTCOME e40b8d0a03d325fd :: rs-e84af59ec5 :: WROTE_NEW closes the descriptor and clears the field :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `kernel_service.settle_rows_in_passage`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.settle_rows_in_passage :: rs-a3220b7830 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.apply_start_plan :: RELATED :: applies the reattach plan after this
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.settle_rows_in_passage :: rs-a3220b7830 :: unified-headless-wrapper-builder:uhw_kernel.lifecycle.settle_row_in_passage :: RELATED :: parts it calls
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.settle_rows_in_passage :: rs-a3220b7830 :: unified-headless-wrapper-builder:uhw_kernel.lifecycle.is_engine_living :: RELATED :: parts it calls
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.settle_rows_in_passage :: rs-a3220b7830 :: unified-headless-wrapper-builder:uhw_kernel.registry.Registry.update_row :: UNRELATED :: does not settle rows in passage
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.settle_rows_in_passage :: rs-a3220b7830 :: unified-headless-wrapper-builder:uhw_kernel.lifecycle.build_dismissed_fields :: UNRELATED :: does not settle rows in passage
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.settle_rows_in_passage :: rs-a3220b7830 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.write_row :: RELATED :: Writes one session's row, while this settles all rows left in passage.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.settle_rows_in_passage :: rs-a3220b7830 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.kill_engine :: RELATED :: parts it calls
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.settle_rows_in_passage :: rs-a3220b7830 :: unified-headless-wrapper-builder:uhw_kernel.registry.Registry :: UNRELATED :: does not settle rows in passage
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.settle_rows_in_passage :: rs-a3220b7830 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.stop_session :: UNRELATED :: does not settle rows in passage
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.settle_rows_in_passage :: rs-a3220b7830 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.begin_dismissal :: UNRELATED :: does not settle rows in passage
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.settle_rows_in_passage :: rs-a3220b7830 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not settle rows in passage
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.settle_rows_in_passage :: rs-a3220b7830 :: unified-headless-wrapper-builder:uhw_kernel.admission.admit :: UNRELATED :: does not settle rows in passage
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.settle_rows_in_passage :: rs-a3220b7830 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.begin_respin :: UNRELATED :: does not settle rows in passage
RULING unified-headless-wrapper-builder:uhw_kernel.kernel_service.settle_rows_in_passage :: DISTINCT it settles every row left mid-transition by a killed kernel, killing a living engine, which no other function does :: reuse-receipt: 0bfd71da4d398afd :: search: rs-a3220b7830
REUSE-OUTCOME 0bfd71da4d398afd :: rs-a3220b7830 :: WROTE_NEW updates each such row and returns the records :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `kernel_service.stop_every_session`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.stop_every_session :: rs-baee81c15f :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.stop_for_kernel :: RELATED :: it calls this for each persona
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.stop_every_session :: rs-baee81c15f :: unified-headless-wrapper-builder:uhw_kernel.session.Session.stop :: UNRELATED :: does not stop every session
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.stop_every_session :: rs-baee81c15f :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.stop_session :: UNRELATED :: does not stop every session
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.stop_every_session :: rs-baee81c15f :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost :: UNRELATED :: does not stop every session
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.stop_every_session :: rs-baee81c15f :: unified-headless-wrapper-builder:uhw_kernel.lifecycle.get_stop_budget_seconds :: UNRELATED :: does not stop every session
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.stop_every_session :: rs-baee81c15f :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_wake_lock :: UNRELATED :: does not stop every session
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.stop_every_session :: rs-baee81c15f :: unified-headless-wrapper-builder:uhw_kernel.persona_host._Clock.monotonic :: UNRELATED :: does not stop every session
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.stop_every_session :: rs-baee81c15f :: unified-headless-wrapper-builder:uhw_kernel.lifecycle.decide_stop_outcome :: UNRELATED :: does not stop every session
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.stop_every_session :: rs-baee81c15f :: unified-headless-wrapper-builder:uhw_kernel.session.Session :: UNRELATED :: does not stop every session
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.stop_every_session :: rs-baee81c15f :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.main :: UNRELATED :: does not stop every session
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.stop_every_session :: rs-baee81c15f :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.serve_kernel :: RELATED :: its caller
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.stop_every_session :: rs-baee81c15f :: unified-headless-wrapper-builder:uhw_kernel.cli.wait_for_job :: UNRELATED :: does not stop every session
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.stop_every_session :: rs-baee81c15f :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.await_answer :: UNRELATED :: does not stop every session
RULING unified-headless-wrapper-builder:uhw_kernel.kernel_service.stop_every_session :: DISTINCT it stops every live session at once within the drain time left, which no other function does :: reuse-receipt: 05ec644392054dcc :: search: rs-baee81c15f
REUSE-OUTCOME 05ec644392054dcc :: rs-baee81c15f :: WROTE_NEW gathers stop_for_kernel over the host's sessions :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `kernel_service.take_socket_lock`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.take_socket_lock :: rs-5dc72d0226 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.prepare_service :: UNRELATED :: does not take the socket lock
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.take_socket_lock :: rs-5dc72d0226 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.ServiceContext :: UNRELATED :: does not take the socket lock
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.take_socket_lock :: rs-5dc72d0226 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.ServiceRefused :: RELATED :: the refusal it raises
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.take_socket_lock :: rs-5dc72d0226 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.claim_socket :: RELATED :: removes a stale socket file after checking for a live one
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.take_socket_lock :: rs-5dc72d0226 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.apply_start_plan :: UNRELATED :: does not take the socket lock
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.take_socket_lock :: rs-5dc72d0226 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_session :: UNRELATED :: does not take the socket lock
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.take_socket_lock :: rs-5dc72d0226 :: unified-headless-wrapper-builder:uhw_kernel.lifecycle.plan_reattach :: UNRELATED :: does not take the socket lock
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_service.take_socket_lock :: rs-5dc72d0226 :: unified-headless-wrapper-builder:uhw_kernel.lifecycle.find_names_to_release :: UNRELATED :: does not take the socket lock
RULING unified-headless-wrapper-builder:uhw_kernel.kernel_service.take_socket_lock :: DISTINCT it takes the exclusive lock beside the socket and names the other kernel when it is held, which no other function does :: reuse-receipt: 506f92124b7fc063 :: search: rs-5dc72d0226
REUSE-OUTCOME 506f92124b7fc063 :: rs-5dc72d0226 :: WROTE_NEW returns the lock's descriptor or raises ServiceRefused :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```
