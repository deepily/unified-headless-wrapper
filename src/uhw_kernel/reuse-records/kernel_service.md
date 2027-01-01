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
