# Reuse records of the older functions of `log.mapper`

Reviewer: Rachel. Head read: `15ae6d7`. Rulings rest on the source; no capability page was read.

## `log.mapper.find_kinds_placed_twice`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.find_kinds_placed_twice :: rs-030210742c :: unified-headless-wrapper-builder:uhw_kernel.control_api.identify_caller :: UNRELATED :: does not check the mapper's tables for overlap
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.find_kinds_placed_twice :: rs-030210742c :: unified-headless-wrapper-builder:uhw_kernel.caller_word.mark_record :: UNRELATED :: does not check the mapper's tables for overlap
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.find_kinds_placed_twice :: rs-030210742c :: unified-headless-wrapper-builder:uhw_kernel.control_api.create_application :: UNRELATED :: does not check the mapper's tables for overlap
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.find_kinds_placed_twice :: rs-030210742c :: unified-headless-wrapper-builder:uhw_kernel.control_api.require_gate_caller :: UNRELATED :: does not check the mapper's tables for overlap
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.find_kinds_placed_twice :: rs-030210742c :: unified-headless-wrapper-builder:uhw_kernel.launch.build_format_rules_version :: UNRELATED :: does not check the mapper's tables for overlap
RULING unified-headless-wrapper-builder:uhw_kernel.log.mapper.find_kinds_placed_twice :: DISTINCT it finds kinds listed in more than one of the mapper's three places, and no candidate does :: reuse-receipt: a7706f78ae0547e7 :: search: rs-030210742c
REUSE-OUTCOME a7706f78ae0547e7 :: rs-030210742c :: WROTE_NEW returns them sorted :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `log.mapper.find_stray_kinds`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.find_stray_kinds :: rs-b3567206b3 :: unified-headless-wrapper-builder:uhw_kernel.log.mapper.find_unplaced_kinds :: RELATED :: finds accepted kinds that no table places
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.find_stray_kinds :: rs-b3567206b3 :: unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level :: UNRELATED :: does not find stray kinds
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.find_stray_kinds :: rs-b3567206b3 :: unified-headless-wrapper-builder:uhw_kernel.control_api.build_error_response :: UNRELATED :: does not find stray kinds
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.find_stray_kinds :: rs-b3567206b3 :: unified-headless-wrapper-builder:uhw_kernel.kernel_errors.KernelError.__init__ :: UNRELATED :: does not find stray kinds
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.find_stray_kinds :: rs-b3567206b3 :: unified-headless-wrapper-builder:uhw_kernel.__main__.resolve_documents_at_start :: UNRELATED :: does not find stray kinds
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.find_stray_kinds :: rs-b3567206b3 :: unified-headless-wrapper-builder:uhw_kernel.persona_name.get_display_name :: UNRELATED :: does not find stray kinds
RULING unified-headless-wrapper-builder:uhw_kernel.log.mapper.find_stray_kinds :: DISTINCT it finds placed kinds the log writer does not accept, the opposite difference from find_unplaced_kinds :: reuse-receipt: 08d9fd05509a5196 :: search: rs-b3567206b3
REUSE-OUTCOME 08d9fd05509a5196 :: rs-b3567206b3 :: WROTE_NEW returns the sorted placed kinds missing from the catalogue :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `log.mapper.find_unplaced_kinds`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.find_unplaced_kinds :: rs-33cc4286da :: unified-headless-wrapper-builder:uhw_kernel.log.mapper.find_stray_kinds :: RELATED :: finds the opposite difference
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.find_unplaced_kinds :: rs-33cc4286da :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not find unplaced kinds
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.find_unplaced_kinds :: rs-33cc4286da :: unified-headless-wrapper-builder:uhw_kernel.control_api.build_error_response :: UNRELATED :: does not find unplaced kinds
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.find_unplaced_kinds :: rs-33cc4286da :: unified-headless-wrapper-builder:uhw_kernel.kernel_errors.KernelError.__init__ :: UNRELATED :: does not find unplaced kinds
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.find_unplaced_kinds :: rs-33cc4286da :: unified-headless-wrapper-builder:uhw_kernel.manifest.build_role_tools :: UNRELATED :: does not find unplaced kinds
RULING unified-headless-wrapper-builder:uhw_kernel.log.mapper.find_unplaced_kinds :: DISTINCT it finds accepted kinds that none of the three tables places, which no other function does :: reuse-receipt: 08084bed3bc6e2eb :: search: rs-33cc4286da
REUSE-OUTCOME 08084bed3bc6e2eb :: rs-33cc4286da :: WROTE_NEW returns them sorted :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `log.mapper.get_level`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level :: rs-fbb767e621 :: unified-headless-wrapper-builder:uhw_kernel.outbound_rules.get_level_of_voice_posted :: UNRELATED :: does not look up a kind's level
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level :: rs-fbb767e621 :: unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_job_finished :: RELATED :: are the table's function entries for single kinds
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level :: rs-fbb767e621 :: unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_interrupt_exit :: RELATED :: are the table's function entries for single kinds
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level :: rs-fbb767e621 :: unified-headless-wrapper-builder:uhw_kernel.socket_catch_up.get_socket_level :: UNRELATED :: does not look up a kind's level
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level :: rs-fbb767e621 :: unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_engine_login :: RELATED :: are the table's function entries for single kinds
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level :: rs-fbb767e621 :: unified-headless-wrapper-builder:uhw_kernel.log.mapper.map_record :: RELATED :: uses the level
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level :: rs-fbb767e621 :: unified-headless-wrapper-builder:uhw_kernel.log.mapper._level_of_exit :: UNRELATED :: does not look up a kind's level
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level :: rs-fbb767e621 :: unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_watch_memory :: UNRELATED :: does not look up a kind's level
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level :: rs-fbb767e621 :: unified-headless-wrapper-builder:uhw_kernel.log.mapper._level_of_pressure :: UNRELATED :: does not look up a kind's level
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level :: rs-fbb767e621 :: unified-headless-wrapper-builder:uhw_kernel.job_table.run_on_loop :: UNRELATED :: does not look up a kind's level
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level :: rs-fbb767e621 :: unified-headless-wrapper-builder:uhw_kernel.__main__.load_trust_gate :: UNRELATED :: does not look up a kind's level
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level :: rs-fbb767e621 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.list_contract_differences :: UNRELATED :: does not look up a kind's level
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level :: rs-fbb767e621 :: unified-headless-wrapper-builder:uhw_kernel.gate.decide :: UNRELATED :: does not look up a kind's level
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level :: rs-fbb767e621 :: unified-headless-wrapper-builder:uhw_kernel.gate_settlement.build_settle_gate :: UNRELATED :: does not look up a kind's level
RULING unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level :: DISTINCT it looks a kind up in the levels table and calls an entry that is a function, which no other function does :: reuse-receipt: 5201a606ba0d5650 :: search: rs-fbb767e621
REUSE-OUTCOME 5201a606ba0d5650 :: rs-fbb767e621 :: WROTE_NEW returns the level or None :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `log.mapper.get_level_of_api_refused`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_api_refused :: rs-2580ae69ba :: unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level :: RELATED :: calls it through the table
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_api_refused :: rs-2580ae69ba :: unified-headless-wrapper-builder:uhw_kernel.kernel_errors.KernelError :: UNRELATED :: does not grade an API refusal
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_api_refused :: rs-2580ae69ba :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not grade an API refusal
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_api_refused :: rs-2580ae69ba :: unified-headless-wrapper-builder:uhw_kernel.worktree.find_record_level :: RELATED :: grades another record kind
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_api_refused :: rs-2580ae69ba :: unified-headless-wrapper-builder:uhw_kernel.socket_sign_in.SignInGate.note_answer :: UNRELATED :: does not grade an API refusal
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_api_refused :: rs-2580ae69ba :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.serve_kernel :: UNRELATED :: does not grade an API refusal
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_api_refused :: rs-2580ae69ba :: unified-headless-wrapper-builder:uhw_kernel.control_api.create_application :: UNRELATED :: does not grade an API refusal
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_api_refused :: rs-2580ae69ba :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.build_persona_bounds :: UNRELATED :: does not grade an API refusal
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_api_refused :: rs-2580ae69ba :: unified-headless-wrapper-builder:uhw_kernel.api.KernelServices :: UNRELATED :: does not grade an API refusal
RULING unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_api_refused :: DISTINCT it is the levels table's entry for api.refused, grading by the refusal's code :: reuse-receipt: 64e8dccb0dd36d05 :: search: rs-2580ae69ba
REUSE-OUTCOME 64e8dccb0dd36d05 :: rs-2580ae69ba :: WROTE_NEW returns alert, notice or info :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `log.mapper.get_level_of_engine_login`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_engine_login :: rs-166a53262e :: unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level :: RELATED :: calls it through the table
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_engine_login :: rs-166a53262e :: unified-headless-wrapper-builder:uhw_kernel.engine_account.EngineAccount :: UNRELATED :: does not grade a sign-in record
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_engine_login :: rs-166a53262e :: unified-headless-wrapper-builder:uhw_kernel.config.engine_account_settings.build_lapse_record :: UNRELATED :: does not grade a sign-in record
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_engine_login :: rs-166a53262e :: unified-headless-wrapper-builder:uhw_kernel.engine_account_host.AccountMonitor :: UNRELATED :: does not grade a sign-in record
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_engine_login :: rs-166a53262e :: unified-headless-wrapper-builder:uhw_kernel.engine_account_host.AccountMonitor.poll :: UNRELATED :: does not grade a sign-in record
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_engine_login :: rs-166a53262e :: unified-headless-wrapper-builder:uhw_kernel.engine_account.check_admission :: UNRELATED :: does not grade a sign-in record
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_engine_login :: rs-166a53262e :: unified-headless-wrapper-builder:uhw_kernel.engine_account.gate_turn :: UNRELATED :: does not grade a sign-in record
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_engine_login :: rs-166a53262e :: unified-headless-wrapper-builder:uhw_kernel.quota_keeper.QuotaKeeper.confirm_lapse :: UNRELATED :: does not grade a sign-in record
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_engine_login :: rs-166a53262e :: unified-headless-wrapper-builder:uhw_kernel.session.Session.read_engine_error :: UNRELATED :: does not grade a sign-in record
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_engine_login :: rs-166a53262e :: unified-headless-wrapper-builder:uhw_kernel.engine_account_host.AccountMonitor.build_status :: UNRELATED :: does not grade a sign-in record
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_engine_login :: rs-166a53262e :: unified-headless-wrapper-builder:uhw_kernel.lupin_listener.BaseWebSocketListener._login :: UNRELATED :: does not grade a sign-in record
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_engine_login :: rs-166a53262e :: unified-headless-wrapper-builder:uhw_kernel.lupin_listener.BaseWebSocketListener._connect_and_listen :: UNRELATED :: does not grade a sign-in record
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_engine_login :: rs-166a53262e :: unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSocket.__init__ :: UNRELATED :: does not grade a sign-in record
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_engine_login :: rs-166a53262e :: unified-headless-wrapper-builder:uhw_kernel.control_api.PeerProtocol.connection_made :: UNRELATED :: does not grade a sign-in record
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_engine_login :: rs-166a53262e :: unified-headless-wrapper-builder:uhw_kernel.credential_invariants.read_service_login :: UNRELATED :: does not grade a sign-in record
RULING unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_engine_login :: DISTINCT it is the levels table's entry for an engine sign-in state :: reuse-receipt: c832457e6963795d :: search: rs-166a53262e
REUSE-OUTCOME c832457e6963795d :: rs-166a53262e :: WROTE_NEW returns alert for lapsed, else info :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `log.mapper.get_level_of_interrupt_exit`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_interrupt_exit :: rs-5a0f816f25 :: unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level :: RELATED :: calls it through the table
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_interrupt_exit :: rs-5a0f816f25 :: unified-headless-wrapper-builder:uhw_kernel.log.mapper._level_of_exit :: RELATED :: the like entry for a process exit, on another field
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_interrupt_exit :: rs-5a0f816f25 :: unified-headless-wrapper-builder:uhw_kernel.session.find_exit_signal :: UNRELATED :: does not grade an interrupt exit
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_interrupt_exit :: rs-5a0f816f25 :: unified-headless-wrapper-builder:uhw_kernel.lifecycle.decide_stop_outcome :: UNRELATED :: does not grade an interrupt exit
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_interrupt_exit :: rs-5a0f816f25 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.record_exit :: UNRELATED :: does not grade an interrupt exit
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_interrupt_exit :: rs-5a0f816f25 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.read_stop_result :: UNRELATED :: does not grade an interrupt exit
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_interrupt_exit :: rs-5a0f816f25 :: unified-headless-wrapper-builder:uhw_kernel.interrupt_exit.build_interrupt_exit_record :: UNRELATED :: does not grade an interrupt exit
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_interrupt_exit :: rs-5a0f816f25 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.read_previous_run :: UNRELATED :: does not grade an interrupt exit
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_interrupt_exit :: rs-5a0f816f25 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.watch_process :: UNRELATED :: does not grade an interrupt exit
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_interrupt_exit :: rs-5a0f816f25 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_kills_at_engine_end :: UNRELATED :: does not grade an interrupt exit
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_interrupt_exit :: rs-5a0f816f25 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not grade an interrupt exit
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_interrupt_exit :: rs-5a0f816f25 :: unified-headless-wrapper-builder:uhw_kernel.api.KernelServices :: UNRELATED :: does not grade an interrupt exit
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_interrupt_exit :: rs-5a0f816f25 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.stop :: UNRELATED :: does not grade an interrupt exit
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_interrupt_exit :: rs-5a0f816f25 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_services :: UNRELATED :: does not grade an interrupt exit
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_interrupt_exit :: rs-5a0f816f25 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.interrupt :: UNRELATED :: does not grade an interrupt exit
RULING unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_interrupt_exit :: DISTINCT it is the levels table's entry for an interrupt exit, grading a forced kill :: reuse-receipt: 3ec6cde0de32e906 :: search: rs-5a0f816f25
REUSE-OUTCOME 3ec6cde0de32e906 :: rs-5a0f816f25 :: WROTE_NEW returns notice when forced, else info :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `log.mapper.get_level_of_job_finished`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_job_finished :: rs-92e9c00538 :: unified-headless-wrapper-builder:uhw_kernel.log.mapper._level_of_exit :: RELATED :: like entries for other records
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_job_finished :: rs-92e9c00538 :: unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level :: RELATED :: calls it through the table
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_job_finished :: rs-92e9c00538 :: unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_interrupt_exit :: RELATED :: like entries for other records
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_job_finished :: rs-92e9c00538 :: unified-headless-wrapper-builder:uhw_kernel.worktree.find_record_level :: UNRELATED :: does not grade a finished job
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_job_finished :: rs-92e9c00538 :: unified-headless-wrapper-builder:uhw_kernel.cli.wait_for_job :: UNRELATED :: does not grade a finished job
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_job_finished :: rs-92e9c00538 :: unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.finish_run :: UNRELATED :: does not grade a finished job
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_job_finished :: rs-92e9c00538 :: unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.describe_jobs :: UNRELATED :: does not grade a finished job
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_job_finished :: rs-92e9c00538 :: unified-headless-wrapper-builder:uhw_kernel.log.segment_reader.read_records_newest_first :: UNRELATED :: does not grade a finished job
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_job_finished :: rs-92e9c00538 :: unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_worktree :: UNRELATED :: does not grade a finished job
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_job_finished :: rs-92e9c00538 :: unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_text :: UNRELATED :: does not grade a finished job
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_job_finished :: rs-92e9c00538 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.serve_kernel :: UNRELATED :: does not grade a finished job
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_job_finished :: rs-92e9c00538 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not grade a finished job
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_job_finished :: rs-92e9c00538 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.check_vetting :: UNRELATED :: does not grade a finished job
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_job_finished :: rs-92e9c00538 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_one_trial :: UNRELATED :: does not grade a finished job
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_job_finished :: rs-92e9c00538 :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_broadcast_acknowledger :: UNRELATED :: does not grade a finished job
RULING unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_job_finished :: DISTINCT it is the levels table's entry for a finished job, grading by ok :: reuse-receipt: 5506c833e4f1d7be :: search: rs-92e9c00538
REUSE-OUTCOME 5506c833e4f1d7be :: rs-92e9c00538 :: WROTE_NEW returns info or notice :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `log.mapper.get_level_of_resume_deferred`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_resume_deferred :: rs-875a3399cb :: unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level :: RELATED :: calls it through the table
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_resume_deferred :: rs-875a3399cb :: unified-headless-wrapper-builder:uhw_kernel.quota_keeper.QuotaKeeper.is_hold_over :: UNRELATED :: does not grade a deferred resume
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_resume_deferred :: rs-875a3399cb :: unified-headless-wrapper-builder:uhw_kernel.deferred_wake.build_deferral_advice :: RELATED :: grades an advice for the manager, not the log record
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_resume_deferred :: rs-875a3399cb :: unified-headless-wrapper-builder:uhw_kernel.log.mapper._level_of_pressure :: UNRELATED :: does not grade a deferred resume
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_resume_deferred :: rs-875a3399cb :: unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_text :: UNRELATED :: does not grade a deferred resume
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_resume_deferred :: rs-875a3399cb :: unified-headless-wrapper-builder:uhw_kernel.engine_account.check_admission :: UNRELATED :: does not grade a deferred resume
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_resume_deferred :: rs-875a3399cb :: unified-headless-wrapper-builder:uhw_kernel.quota_turn.is_quota_hold_due :: UNRELATED :: does not grade a deferred resume
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_resume_deferred :: rs-875a3399cb :: unified-headless-wrapper-builder:uhw_kernel.admission.build_resume_deferred_record :: UNRELATED :: does not grade a deferred resume
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_resume_deferred :: rs-875a3399cb :: unified-headless-wrapper-builder:uhw_kernel.quota_keeper.QuotaKeeper.classify :: UNRELATED :: does not grade a deferred resume
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_resume_deferred :: rs-875a3399cb :: unified-headless-wrapper-builder:uhw_kernel.quota_keeper.QuotaKeeper.build_restored_block :: UNRELATED :: does not grade a deferred resume
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_resume_deferred :: rs-875a3399cb :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not grade a deferred resume
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_resume_deferred :: rs-875a3399cb :: unified-headless-wrapper-builder:uhw_kernel.admission.defer_wake :: UNRELATED :: does not grade a deferred resume
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_resume_deferred :: rs-875a3399cb :: unified-headless-wrapper-builder:uhw_kernel.control_api.decide_send_disposition :: UNRELATED :: does not grade a deferred resume
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_resume_deferred :: rs-875a3399cb :: unified-headless-wrapper-builder:uhw_kernel.lupin_compat.build_ack_entry :: UNRELATED :: does not grade a deferred resume
RULING unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_resume_deferred :: DISTINCT it is the levels table's entry for a deferred resume, grading by reason :: reuse-receipt: 5205ec2e2d3a567d :: search: rs-875a3399cb
REUSE-OUTCOME 5205ec2e2d3a567d :: rs-875a3399cb :: WROTE_NEW returns info for quota, else notice :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `log.mapper.get_level_of_watch_memory`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_watch_memory :: rs-5a6aef88a4 :: unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level :: RELATED :: calls it through the table
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_watch_memory :: rs-5a6aef88a4 :: unified-headless-wrapper-builder:uhw_kernel.log.mapper._level_of_pressure :: RELATED :: like entry for another record and field
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_watch_memory :: rs-5a6aef88a4 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.evaluate_memory_lines :: UNRELATED :: does not grade a memory watch record
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_watch_memory :: rs-5a6aef88a4 :: unified-headless-wrapper-builder:uhw_kernel.worktree.find_record_level :: UNRELATED :: does not grade a memory watch record
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_watch_memory :: rs-5a6aef88a4 :: unified-headless-wrapper-builder:uhw_kernel.manager_advice.check_level :: UNRELATED :: does not grade a memory watch record
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_watch_memory :: rs-5a6aef88a4 :: unified-headless-wrapper-builder:uhw_kernel.watch.read_records :: UNRELATED :: does not grade a memory watch record
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_watch_memory :: rs-5a6aef88a4 :: unified-headless-wrapper-builder:uhw_kernel.log.segment_reader.read_records_newest_first :: UNRELATED :: does not grade a memory watch record
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_watch_memory :: rs-5a6aef88a4 :: unified-headless-wrapper-builder:uhw_kernel.watch.render :: UNRELATED :: does not grade a memory watch record
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_watch_memory :: rs-5a6aef88a4 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not grade a memory watch record
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_watch_memory :: rs-5a6aef88a4 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.main :: UNRELATED :: does not grade a memory watch record
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_watch_memory :: rs-5a6aef88a4 :: unified-headless-wrapper-builder:uhw_kernel.caller_word.find_refused_pair :: UNRELATED :: does not grade a memory watch record
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_watch_memory :: rs-5a6aef88a4 :: unified-headless-wrapper-builder:uhw_kernel.launch_outcome.read_engine_sentence :: UNRELATED :: does not grade a memory watch record
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_watch_memory :: rs-5a6aef88a4 :: unified-headless-wrapper-builder:uhw_kernel.redaction.redact :: UNRELATED :: does not grade a memory watch record
RULING unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_watch_memory :: DISTINCT it is the levels table's entry for a memory watch record, carrying the record's own alert :: reuse-receipt: e14b07ad737b3be5 :: search: rs-5a6aef88a4
REUSE-OUTCOME e14b07ad737b3be5 :: rs-5a6aef88a4 :: WROTE_NEW returns alert or notice :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `log.mapper.get_level_of_worktree`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_worktree :: rs-5a8602ca04 :: unified-headless-wrapper-builder:uhw_kernel.worktree.find_record_level :: SAME_JOB :: the function that does all of its work
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_worktree :: rs-5a8602ca04 :: unified-headless-wrapper-builder:uhw_kernel.worktree.create_worktree :: UNRELATED :: does not grade a worktree record
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_worktree :: rs-5a8602ca04 :: unified-headless-wrapper-builder:uhw_kernel.log.mapper._level_of_exit :: UNRELATED :: does not grade a worktree record
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_worktree :: rs-5a8602ca04 :: unified-headless-wrapper-builder:uhw_kernel.worktree.build_record_fields :: UNRELATED :: does not grade a worktree record
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_worktree :: rs-5a8602ca04 :: unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level :: RELATED :: calls it through the table
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_worktree :: rs-5a8602ca04 :: unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_job_finished :: UNRELATED :: does not grade a worktree record
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_worktree :: rs-5a8602ca04 :: unified-headless-wrapper-builder:uhw_kernel.worktree.run_git :: UNRELATED :: does not grade a worktree record
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_worktree :: rs-5a8602ca04 :: unified-headless-wrapper-builder:uhw_kernel.engine_account_host.run_process :: UNRELATED :: does not grade a worktree record
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_worktree :: rs-5a8602ca04 :: unified-headless-wrapper-builder:uhw_kernel.credential_invariants.KernelRefused :: UNRELATED :: does not grade a worktree record
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_worktree :: rs-5a8602ca04 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not grade a worktree record
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_worktree :: rs-5a8602ca04 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.main :: UNRELATED :: does not grade a worktree record
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_worktree :: rs-5a8602ca04 :: unified-headless-wrapper-builder:uhw_kernel.caller_word.find_refused_pair :: UNRELATED :: does not grade a worktree record
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_worktree :: rs-5a8602ca04 :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_receipt_sender :: UNRELATED :: does not grade a worktree record
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_worktree :: rs-5a8602ca04 :: unified-headless-wrapper-builder:uhw_kernel.launch_outcome.read_engine_sentence :: UNRELATED :: does not grade a worktree record
RULING unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level_of_worktree :: DUPLICATE :: reuse-receipt: d75d19d2fd478d92
REUSE-OUTCOME d75d19d2fd478d92 :: rs-5a8602ca04 :: REUSED unified-headless-wrapper-builder:uhw_kernel.worktree.find_record_level :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```
