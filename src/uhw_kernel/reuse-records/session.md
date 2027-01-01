# Reuse records of the older functions of `session`

Reviewer: Rachel. Head read: `15ae6d7`. Rulings rest on the source; no capability page was read.

## `session.Session.acknowledge_broadcasts`

The lookup answered `BUDGET_SPENT` and left 28 of 128 entries unchecked.

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.acknowledge_broadcasts :: rs-45d2f4839f :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_broadcast_acknowledger :: RELATED :: Builds the callback it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.acknowledge_broadcasts :: rs-45d2f4839f :: unified-headless-wrapper-builder:uhw_kernel.lupin_compat.build_ack_entry :: UNRELATED :: Payload builders and other requests.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.acknowledge_broadcasts :: rs-45d2f4839f :: unified-headless-wrapper-builder:uhw_kernel.inbox.Inbox :: UNRELATED :: Payload builders and other requests.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.acknowledge_broadcasts :: rs-45d2f4839f :: unified-headless-wrapper-builder:uhw_kernel.inbox.Inbox.acknowledge :: RELATED :: Marks delivered messages seen in the ledger, which is another thing.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.acknowledge_broadcasts :: rs-45d2f4839f :: unified-headless-wrapper-builder:uhw_kernel.session.Session.write_next_turn :: UNRELATED :: Payload builders and other requests.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.acknowledge_broadcasts :: rs-45d2f4839f :: unified-headless-wrapper-builder:uhw_kernel.lupin_compat.write_broadcast_ack :: UNRELATED :: Payload builders and other requests.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.acknowledge_broadcasts :: rs-45d2f4839f :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_receipt_sender :: UNRELATED :: Payload builders and other requests.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.acknowledge_broadcasts :: rs-45d2f4839f :: unified-headless-wrapper-builder:uhw_kernel.socket_catch_up.build_acknowledgement_request :: UNRELATED :: Payload builders and other requests.
RULING unified-headless-wrapper-builder:uhw_kernel.session.Session.acknowledge_broadcasts :: DISTINCT It calls the acknowledger for each broadcast written and records success or failure. :: reuse-receipt: 5ece771e0b8e883e :: search: rs-45d2f4839f
REUSE-OUTCOME 5ece771e0b8e883e :: rs-45d2f4839f :: WROTE_NEW the acknowledgement of written broadcasts :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `session.Session.admit_turn`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.admit_turn :: rs-7d9fe8b16e :: unified-headless-wrapper-builder:uhw_kernel.engine_account.gate_turn :: RELATED :: The gate it asks and the rule behind it.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.admit_turn :: rs-7d9fe8b16e :: unified-headless-wrapper-builder:uhw_kernel.quota_keeper.QuotaKeeper.gate :: RELATED :: The gate it asks and the rule behind it.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.admit_turn :: rs-7d9fe8b16e :: unified-headless-wrapper-builder:uhw_kernel.session.Session.deliver :: RELATED :: Call it before writing.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.admit_turn :: rs-7d9fe8b16e :: unified-headless-wrapper-builder:uhw_kernel.session.Session.write_next_turn :: RELATED :: Call it before writing.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.admit_turn :: rs-7d9fe8b16e :: unified-headless-wrapper-builder:uhw_kernel.admission.defer_wake :: UNRELATED :: Wake deferral and failed launches.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.admit_turn :: rs-7d9fe8b16e :: unified-headless-wrapper-builder:uhw_kernel.deferred_wake.build_deferral_advice :: UNRELATED :: Wake deferral and failed launches.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.admit_turn :: rs-7d9fe8b16e :: unified-headless-wrapper-builder:uhw_kernel.session.Session.decide_failed_launch :: UNRELATED :: Wake deferral and failed launches.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.admit_turn :: rs-7d9fe8b16e :: unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_launch :: UNRELATED :: Wake deferral and failed launches.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.admit_turn :: rs-7d9fe8b16e :: unified-headless-wrapper-builder:uhw_kernel.session.Session.refuse_before_spawn :: UNRELATED :: Wake deferral and failed launches.
RULING unified-headless-wrapper-builder:uhw_kernel.session.Session.admit_turn :: DISTINCT It asks the keeper's gate for this persona and records, defers or holds for a lapsed sign-in. :: reuse-receipt: 9d2e7e598e0c3431 :: search: rs-7d9fe8b16e
REUSE-OUTCOME 9d2e7e598e0c3431 :: rs-7d9fe8b16e :: WROTE_NEW the session's admission of a turn :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `session.Session.ask_vetting`

The lookup answered `BUDGET_SPENT` and left 28 of 128 entries unchecked.

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.ask_vetting :: rs-614b27b0a6 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.check_vetting :: RELATED :: The check it reaches.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.ask_vetting :: rs-614b27b0a6 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.read_engine_version :: UNRELATED :: Other trials, capacity and settings.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.ask_vetting :: rs-614b27b0a6 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_answer :: UNRELATED :: Other trials, capacity and settings.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.ask_vetting :: rs-614b27b0a6 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_vetted_version :: UNRELATED :: Other trials, capacity and settings.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.ask_vetting :: rs-614b27b0a6 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_launch_engine_version :: RELATED :: The reader it reaches.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.ask_vetting :: rs-614b27b0a6 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.launch :: RELATED :: Calls it.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.ask_vetting :: rs-614b27b0a6 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_forced_vetting :: UNRELATED :: Other trials, capacity and settings.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.ask_vetting :: rs-614b27b0a6 :: unified-headless-wrapper-builder:uhw_kernel.session.SessionCollaborators :: UNRELATED :: Other trials, capacity and settings.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.ask_vetting :: rs-614b27b0a6 :: unified-headless-wrapper-builder:uhw_kernel.__main__.run_service :: UNRELATED :: Other trials, capacity and settings.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.ask_vetting :: rs-614b27b0a6 :: unified-headless-wrapper-builder:uhw_kernel.capacity.check_capacity :: UNRELATED :: Other trials, capacity and settings.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.ask_vetting :: rs-614b27b0a6 :: unified-headless-wrapper-builder:uhw_kernel.card_poster.CardPoster.begin_serving :: UNRELATED :: Other trials, capacity and settings.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.ask_vetting :: rs-614b27b0a6 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager.get :: UNRELATED :: Other trials, capacity and settings.
RULING unified-headless-wrapper-builder:uhw_kernel.session.Session.ask_vetting :: DISTINCT It reads the version through the injected reader and then asks the injected check, answering unfinished without a version. :: reuse-receipt: 7e18539cc698d385 :: search: rs-614b27b0a6
REUSE-OUTCOME 7e18539cc698d385 :: rs-614b27b0a6 :: WROTE_NEW the session's question to vetting before a launch :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `session.Session.check_hook`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.check_hook :: rs-42d4339957 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.find_shim_refusal :: RELATED :: The check behind the injected callable.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.check_hook :: rs-42d4339957 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.launch :: RELATED :: Calls it.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.check_hook :: rs-42d4339957 :: unified-headless-wrapper-builder:uhw_kernel.launch.Launch.boxed :: UNRELATED :: Hold tests and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.check_hook :: rs-42d4339957 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.refuse_broken_shim :: RELATED :: The check behind the injected callable.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.check_hook :: rs-42d4339957 :: unified-headless-wrapper-builder:uhw_kernel.turn_end.does_hold_cover :: UNRELATED :: Hold tests and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.check_hook :: rs-42d4339957 :: unified-headless-wrapper-builder:uhw_kernel.turn_end.OwedItem :: UNRELATED :: Hold tests and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.check_hook :: rs-42d4339957 :: unified-headless-wrapper-builder:uhw_kernel.turn_end.evaluate_owed :: UNRELATED :: Hold tests and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.check_hook :: rs-42d4339957 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: Hold tests and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.check_hook :: rs-42d4339957 :: unified-headless-wrapper-builder:uhw_kernel.api.start_after_reply :: UNRELATED :: Hold tests and wiring.
RULING unified-headless-wrapper-builder:uhw_kernel.session.Session.check_hook :: DISTINCT It runs the shim check bare or boxed and turns a boxed failure into a refused launch. :: reuse-receipt: d427dd4297c65320 :: search: rs-42d4339957
REUSE-OUTCOME d427dd4297c65320 :: rs-42d4339957 :: WROTE_NEW the hook check of one launch :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `session.Session.finish_held_turn`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.finish_held_turn :: rs-334b728cf4 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.settle_held :: RELATED :: Steps it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.finish_held_turn :: rs-334b728cf4 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.stop_session :: UNRELATED :: Other process ends and probes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.finish_held_turn :: rs-334b728cf4 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.watch_process :: UNRELATED :: Other process ends and probes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.finish_held_turn :: rs-334b728cf4 :: unified-headless-wrapper-builder:uhw_kernel.session.Session :: UNRELATED :: Other process ends and probes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.finish_held_turn :: rs-334b728cf4 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.end_process_group :: RELATED :: Steps it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.finish_held_turn :: rs-334b728cf4 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.stop :: RELATED :: Stops a session by request with its own escalation.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.finish_held_turn :: rs-334b728cf4 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.AdoptedProcess.wait :: UNRELATED :: Other process ends and probes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.finish_held_turn :: rs-334b728cf4 :: unified-headless-wrapper-builder:uhw_kernel.scope_ending.build_end_commands :: UNRELATED :: Other process ends and probes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.finish_held_turn :: rs-334b728cf4 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.handle_exit :: UNRELATED :: Other process ends and probes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.finish_held_turn :: rs-334b728cf4 :: unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSockets.end :: UNRELATED :: Other process ends and probes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.finish_held_turn :: rs-334b728cf4 :: unified-headless-wrapper-builder:uhw_kernel.__main__.detect_privileged_account :: UNRELATED :: Other process ends and probes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.finish_held_turn :: rs-334b728cf4 :: unified-headless-wrapper-builder:uhw_kernel.__main__.bind_slice :: UNRELATED :: Other process ends and probes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.finish_held_turn :: rs-334b728cf4 :: unified-headless-wrapper-builder:uhw_kernel.__main__.read_host_oomd :: UNRELATED :: Other process ends and probes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.finish_held_turn :: rs-334b728cf4 :: unified-headless-wrapper-builder:uhw_kernel.engine_account_host.run_process :: UNRELATED :: Other process ends and probes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.finish_held_turn :: rs-334b728cf4 :: unified-headless-wrapper-builder:uhw_kernel.scope_ending.run_scope_command :: UNRELATED :: Other process ends and probes.
RULING unified-headless-wrapper-builder:uhw_kernel.session.Session.finish_held_turn :: DISTINCT It waits briefly for the engine to leave, kills it otherwise and settles the held state. :: reuse-receipt: bbaa6e9122f7857b :: search: rs-334b728cf4
REUSE-OUTCOME bbaa6e9122f7857b :: rs-334b728cf4 :: WROTE_NEW the end of a turn that ended held :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `session.Session.get_setting_in_force`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.get_setting_in_force :: rs-e875d7901d :: unified-headless-wrapper-builder:uhw_kernel.manifest.read_persona_setting :: RELATED :: The rule and the host read that the injected callable reaches.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.get_setting_in_force :: rs-e875d7901d :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_setting_in_force :: RELATED :: The rule and the host read that the injected callable reaches.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.get_setting_in_force :: rs-e875d7901d :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_settings :: UNRELATED :: Other setting and configuration reads.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.get_setting_in_force :: rs-e875d7901d :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_reread.AdmissionConfigurationReader._read_pairs :: UNRELATED :: Other setting and configuration reads.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.get_setting_in_force :: rs-e875d7901d :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager.get :: UNRELATED :: Other setting and configuration reads.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.get_setting_in_force :: rs-e875d7901d :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost :: UNRELATED :: Other setting and configuration reads.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.get_setting_in_force :: rs-e875d7901d :: unified-headless-wrapper-builder:uhw_kernel.session.SessionIdentity :: UNRELATED :: Other setting and configuration reads.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.get_setting_in_force :: rs-e875d7901d :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager.in_config :: UNRELATED :: Other setting and configuration reads.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.get_setting_in_force :: rs-e875d7901d :: unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.get_present_value :: UNRELATED :: Other setting and configuration reads.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.get_setting_in_force :: rs-e875d7901d :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: Other setting and configuration reads.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.get_setting_in_force :: rs-e875d7901d :: unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSocket.__init__ :: UNRELATED :: Other setting and configuration reads.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.get_setting_in_force :: rs-e875d7901d :: unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSocket._on_connected :: UNRELATED :: Other setting and configuration reads.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.get_setting_in_force :: rs-e875d7901d :: unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSocket._connect_and_listen :: UNRELATED :: Other setting and configuration reads.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.get_setting_in_force :: rs-e875d7901d :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_session :: UNRELATED :: Other setting and configuration reads.
RULING unified-headless-wrapper-builder:uhw_kernel.session.Session.get_setting_in_force :: DISTINCT It answers from the injected persona-setting reader and falls back to the given default. :: reuse-receipt: 869d53246391a3ae :: search: rs-e875d7901d
REUSE-OUTCOME 869d53246391a3ae :: rs-e875d7901d :: WROTE_NEW one setting in force for a session :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `session.Session.hold`

The lookup answered `BUDGET_SPENT` and left 50 of 128 entries unchecked.

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold :: rs-0ef94f4c98 :: unified-headless-wrapper-builder:uhw_kernel.turn_end.declare_hold :: UNRELATED :: Turn-end holds and other steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold :: rs-0ef94f4c98 :: unified-headless-wrapper-builder:uhw_kernel.turn_end.build_stored_hold :: UNRELATED :: Turn-end holds and other steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold :: rs-0ef94f4c98 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.settle_vetting :: RELATED :: Settles a vetting failure with its own block of the launch.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold :: rs-0ef94f4c98 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_one_trial :: UNRELATED :: Turn-end holds and other steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold :: rs-0ef94f4c98 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.launch :: UNRELATED :: Turn-end holds and other steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold :: rs-0ef94f4c98 :: unified-headless-wrapper-builder:uhw_kernel.quota_turn.QuotaActs :: UNRELATED :: Turn-end holds and other steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold :: rs-0ef94f4c98 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.__init__ :: UNRELATED :: Turn-end holds and other steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold :: rs-0ef94f4c98 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.write_next_turn :: UNRELATED :: Turn-end holds and other steps.
RULING unified-headless-wrapper-builder:uhw_kernel.session.Session.hold :: DISTINCT It blocks the launch for a cause and writes the row's hold fields with the stopped text. :: reuse-receipt: 35c70857daf1f808 :: search: rs-0ef94f4c98
REUSE-OUTCOME 35c70857daf1f808 :: rs-0ef94f4c98 :: WROTE_NEW the session's hold for one cause :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `session.Session.hold_for_login`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_for_login :: rs-50e0e89a20 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.hold :: RELATED :: The steps it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_for_login :: rs-50e0e89a20 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.judge_result :: RELATED :: Call it for a sign-in error.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_for_login :: rs-50e0e89a20 :: unified-headless-wrapper-builder:uhw_kernel.engine_account_host.AccountMonitor.poll :: UNRELATED :: Meter reads, records and interrupt rules.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_for_login :: rs-50e0e89a20 :: unified-headless-wrapper-builder:uhw_kernel.engine_account_host.read_usage_meter :: UNRELATED :: Meter reads, records and interrupt rules.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_for_login :: rs-50e0e89a20 :: unified-headless-wrapper-builder:uhw_kernel.quota_keeper.QuotaKeeper.confirm_lapse :: RELATED :: The steps it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_for_login :: rs-50e0e89a20 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.read_engine_error :: RELATED :: Call it for a sign-in error.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_for_login :: rs-50e0e89a20 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.admit_turn :: UNRELATED :: Meter reads, records and interrupt rules.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_for_login :: rs-50e0e89a20 :: unified-headless-wrapper-builder:uhw_kernel.config.engine_account_settings.build_lapse_record :: UNRELATED :: Meter reads, records and interrupt rules.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_for_login :: rs-50e0e89a20 :: unified-headless-wrapper-builder:uhw_kernel.quota_keeper.QuotaKeeper.is_hold_over :: UNRELATED :: Meter reads, records and interrupt rules.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_for_login :: rs-50e0e89a20 :: unified-headless-wrapper-builder:uhw_kernel.api.HoldBody :: UNRELATED :: Meter reads, records and interrupt rules.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_for_login :: rs-50e0e89a20 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.interrupt :: UNRELATED :: Meter reads, records and interrupt rules.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_for_login :: rs-50e0e89a20 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: Meter reads, records and interrupt rules.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_for_login :: rs-50e0e89a20 :: unified-headless-wrapper-builder:uhw_kernel.control_api.decide_interrupt :: UNRELATED :: Meter reads, records and interrupt rules.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_for_login :: rs-50e0e89a20 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.__init__ :: UNRELATED :: Meter reads, records and interrupt rules.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_for_login :: rs-50e0e89a20 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.write_next_turn :: UNRELATED :: Meter reads, records and interrupt rules.
RULING unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_for_login :: DISTINCT It holds for a lapsed sign-in only when one meter read confirms the lapse. :: reuse-receipt: e8a5136839f1f4f8 :: search: rs-50e0e89a20
REUSE-OUTCOME e8a5136839f1f4f8 :: rs-50e0e89a20 :: WROTE_NEW the hold for login :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `session.Session.hold_for_quota`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_for_quota :: rs-d8f5173089 :: unified-headless-wrapper-builder:uhw_kernel.quota_keeper.QuotaKeeper.declare_exhaustion :: RELATED :: Steps it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_for_quota :: rs-d8f5173089 :: unified-headless-wrapper-builder:uhw_kernel.quota_keeper.QuotaKeeper :: UNRELATED :: Account state and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_for_quota :: rs-d8f5173089 :: unified-headless-wrapper-builder:uhw_kernel.quota_turn.decide_quota_acts :: RELATED :: Steps it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_for_quota :: rs-d8f5173089 :: unified-headless-wrapper-builder:uhw_kernel.quota_turn.QuotaActs :: UNRELATED :: Account state and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_for_quota :: rs-d8f5173089 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.hold :: RELATED :: Steps it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_for_quota :: rs-d8f5173089 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.interrupt :: RELATED :: Steps it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_for_quota :: rs-d8f5173089 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.judge_result :: RELATED :: Call it.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_for_quota :: rs-d8f5173089 :: unified-headless-wrapper-builder:uhw_kernel.engine_account.EngineAccount :: UNRELATED :: Account state and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_for_quota :: rs-d8f5173089 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.read_engine_error :: RELATED :: Call it.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_for_quota :: rs-d8f5173089 :: unified-headless-wrapper-builder:uhw_kernel.control_api.decide_interrupt :: UNRELATED :: Account state and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_for_quota :: rs-d8f5173089 :: unified-headless-wrapper-builder:uhw_kernel.registry.PersonaRow :: UNRELATED :: Account state and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_for_quota :: rs-d8f5173089 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.__init__ :: UNRELATED :: Account state and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_for_quota :: rs-d8f5173089 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_quota_pass :: UNRELATED :: Account state and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_for_quota :: rs-d8f5173089 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.write_next_turn :: UNRELATED :: Account state and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_for_quota :: rs-d8f5173089 :: unified-headless-wrapper-builder:uhw_kernel.inbox.render_envelope :: UNRELATED :: Account state and unrelated steps.
RULING unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_for_quota :: DISTINCT It declares the exhaustion, holds for quota and interrupts a running turn. :: reuse-receipt: e87dd2b122f87ee2 :: search: rs-d8f5173089
REUSE-OUTCOME e87dd2b122f87ee2 :: rs-d8f5173089 :: WROTE_NEW the hold for an exhausted allowance :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `session.Session.hold_for_vetting`

The lookup answered `BUDGET_SPENT` and left 28 of 128 entries unchecked.

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_for_vetting :: rs-b3085e8192 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_launch :: RELATED :: The shared tail it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_for_vetting :: rs-b3085e8192 :: unified-headless-wrapper-builder:uhw_kernel.admission.defer_wake :: RELATED :: Defers a wake in admission, before any launch.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_for_vetting :: rs-b3085e8192 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.hold :: UNRELATED :: Refusal types and other launch outcomes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_for_vetting :: rs-b3085e8192 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.deliver :: UNRELATED :: Refusal types and other launch outcomes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_for_vetting :: rs-b3085e8192 :: unified-headless-wrapper-builder:uhw_kernel.launch.LaunchRefused :: UNRELATED :: Refusal types and other launch outcomes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_for_vetting :: rs-b3085e8192 :: unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_refused_launch_cause :: UNRELATED :: Refusal types and other launch outcomes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_for_vetting :: rs-b3085e8192 :: unified-headless-wrapper-builder:uhw_kernel.launch.LaunchRefused.__init__ :: UNRELATED :: Refusal types and other launch outcomes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_for_vetting :: rs-b3085e8192 :: unified-headless-wrapper-builder:uhw_kernel.launch_outcome.get_reason :: UNRELATED :: Refusal types and other launch outcomes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_for_vetting :: rs-b3085e8192 :: unified-headless-wrapper-builder:uhw_kernel.persona_name.NameRefused.__init__ :: UNRELATED :: Refusal types and other launch outcomes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_for_vetting :: rs-b3085e8192 :: unified-headless-wrapper-builder:uhw_kernel.admission.build_resume_deferred_record :: UNRELATED :: Refusal types and other launch outcomes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_for_vetting :: rs-b3085e8192 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.admit_turn :: UNRELATED :: Refusal types and other launch outcomes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_for_vetting :: rs-b3085e8192 :: unified-headless-wrapper-builder:uhw_kernel.deferred_wake.build_deferral_advice :: UNRELATED :: Refusal types and other launch outcomes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_for_vetting :: rs-b3085e8192 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.decide_failed_launch :: UNRELATED :: Refusal types and other launch outcomes.
RULING unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_for_vetting :: DISTINCT It records the refused launch, words the vetting advice and holds the launch under the vetting word. :: reuse-receipt: b4277e3d2fa46fbe :: search: rs-b3085e8192
REUSE-OUTCOME b4277e3d2fa46fbe :: rs-b3085e8192 :: WROTE_NEW the hold of a launch on vetting :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `session.Session.hold_launch`

The lookup answered `BUDGET_SPENT` and left 28 of 128 entries unchecked.

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_launch :: rs-471b100fcd :: unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_for_vetting :: RELATED :: Calls it.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_launch :: rs-471b100fcd :: unified-headless-wrapper-builder:uhw_kernel.session.Session.hold :: UNRELATED :: Holds, waits and delivery.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_launch :: rs-471b100fcd :: unified-headless-wrapper-builder:uhw_kernel.session.Session.finish_held_turn :: UNRELATED :: Holds, waits and delivery.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_launch :: rs-471b100fcd :: unified-headless-wrapper-builder:uhw_kernel.admission.defer_wake :: UNRELATED :: Holds, waits and delivery.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_launch :: rs-471b100fcd :: unified-headless-wrapper-builder:uhw_kernel.deferred_wake.build_deferral_advice :: UNRELATED :: Holds, waits and delivery.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_launch :: rs-471b100fcd :: unified-headless-wrapper-builder:uhw_kernel.session.Session.decide_failed_launch :: UNRELATED :: Holds, waits and delivery.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_launch :: rs-471b100fcd :: unified-headless-wrapper-builder:uhw_kernel.session.Session.deliver :: UNRELATED :: Holds, waits and delivery.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_launch :: rs-471b100fcd :: unified-headless-wrapper-builder:uhw_kernel.session.Session.refuse_before_spawn :: RELATED :: Ends a refused launch too, by another path.
RULING unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_launch :: DISTINCT It clears the process, blocks the cause, records the deferral, advises and sets idle. :: reuse-receipt: 96d5dce9d5a9bcbb :: search: rs-471b100fcd
REUSE-OUTCOME 96d5dce9d5a9bcbb :: rs-471b100fcd :: WROTE_NEW the common end of a held launch :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `session.Session.is_still_idle`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.is_still_idle :: rs-f0add4673e :: unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.judge_turn_end :: RELATED :: Use it around a verdict.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.is_still_idle :: rs-f0add4673e :: unified-headless-wrapper-builder:uhw_kernel.session.Session.watch_turn :: UNRELATED :: Watches, holds and log mapping.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.is_still_idle :: rs-f0add4673e :: unified-headless-wrapper-builder:uhw_kernel.session.Session.judge_turn_end :: RELATED :: Use it around a verdict.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.is_still_idle :: rs-f0add4673e :: unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge :: UNRELATED :: Watches, holds and log mapping.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.is_still_idle :: rs-f0add4673e :: unified-headless-wrapper-builder:uhw_kernel.turn_end.is_hold_live :: UNRELATED :: Watches, holds and log mapping.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.is_still_idle :: rs-f0add4673e :: unified-headless-wrapper-builder:uhw_kernel.session.Session.deliver :: UNRELATED :: Watches, holds and log mapping.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.is_still_idle :: rs-f0add4673e :: unified-headless-wrapper-builder:uhw_kernel.turn_end.decide_turn_end :: UNRELATED :: Watches, holds and log mapping.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.is_still_idle :: rs-f0add4673e :: unified-headless-wrapper-builder:uhw_kernel.session.Session.describe_open_call :: UNRELATED :: Watches, holds and log mapping.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.is_still_idle :: rs-f0add4673e :: unified-headless-wrapper-builder:uhw_kernel.turn_end.TurnEndState :: UNRELATED :: Watches, holds and log mapping.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.is_still_idle :: rs-f0add4673e :: unified-headless-wrapper-builder:uhw_kernel.session.Session.handle_result :: UNRELATED :: Watches, holds and log mapping.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.is_still_idle :: rs-f0add4673e :: unified-headless-wrapper-builder:uhw_kernel.log.mapper.map_record :: UNRELATED :: Watches, holds and log mapping.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.is_still_idle :: rs-f0add4673e :: unified-headless-wrapper-builder:uhw_kernel.pyramid.parse_pyramid :: UNRELATED :: Watches, holds and log mapping.
RULING unified-headless-wrapper-builder:uhw_kernel.session.Session.is_still_idle :: DISTINCT It answers whether the turn-end policy may still act, from the error wait, state, queue, stop and launch block. :: reuse-receipt: 55e0cfa12d678679 :: search: rs-f0add4673e
REUSE-OUTCOME 55e0cfa12d678679 :: rs-f0add4673e :: WROTE_NEW the session's still-idle test :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `session.Session.is_vetting`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.is_vetting :: rs-1b0709c7d2 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.ask_vetting :: RELATED :: Runs only when this is true.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.is_vetting :: rs-1b0709c7d2 :: unified-headless-wrapper-builder:uhw_kernel.vetting.decide_at_launch :: UNRELATED :: Vetting decisions and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.is_vetting :: rs-1b0709c7d2 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.is_vetting :: RELATED :: The host's test of the policy alone.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.is_vetting :: rs-1b0709c7d2 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_policy :: UNRELATED :: Vetting decisions and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.is_vetting :: rs-1b0709c7d2 :: unified-headless-wrapper-builder:uhw_kernel.vetting.VettingAnswer :: UNRELATED :: Vetting decisions and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.is_vetting :: rs-1b0709c7d2 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.check_vetting :: UNRELATED :: Vetting decisions and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.is_vetting :: rs-1b0709c7d2 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_trial_collaborators :: UNRELATED :: Vetting decisions and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.is_vetting :: rs-1b0709c7d2 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.read_evidence :: UNRELATED :: Vetting decisions and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.is_vetting :: rs-1b0709c7d2 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_one_trial :: UNRELATED :: Vetting decisions and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.is_vetting :: rs-1b0709c7d2 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_start_card :: UNRELATED :: Vetting decisions and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.is_vetting :: rs-1b0709c7d2 :: unified-headless-wrapper-builder:uhw_kernel.lifecycle.find_names_to_release :: UNRELATED :: Vetting decisions and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.is_vetting :: rs-1b0709c7d2 :: unified-headless-wrapper-builder:uhw_kernel.turn_end.does_hold_cover :: UNRELATED :: Vetting decisions and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.is_vetting :: rs-1b0709c7d2 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.prepare_service :: UNRELATED :: Vetting decisions and unrelated steps.
RULING unified-headless-wrapper-builder:uhw_kernel.session.Session.is_vetting :: DISTINCT It also requires the session to have a check_vetting, so the trial's own session answers no. :: reuse-receipt: 9b8e5fc8a0242a73 :: search: rs-1b0709c7d2
REUSE-OUTCOME 9b8e5fc8a0242a73 :: rs-1b0709c7d2 :: WROTE_NEW the session's test that a launch is vetted :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `session.Session.is_waiting_after_error`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.is_waiting_after_error :: rs-9af74f29f9 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.wait_after_error :: RELATED :: Runs the wait it reports on.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.is_waiting_after_error :: rs-9af74f29f9 :: unified-headless-wrapper-builder:uhw_kernel.quota_turn.decide_after_error_result :: RELATED :: Decides the next step after an error result.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.is_waiting_after_error :: rs-9af74f29f9 :: unified-headless-wrapper-builder:uhw_kernel.session.Session :: UNRELATED :: Other waits and requests.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.is_waiting_after_error :: rs-9af74f29f9 :: unified-headless-wrapper-builder:uhw_kernel.launch_outcome.is_decided :: UNRELATED :: Other waits and requests.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.is_waiting_after_error :: rs-9af74f29f9 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.wait_for_result :: UNRELATED :: Other waits and requests.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.is_waiting_after_error :: rs-9af74f29f9 :: unified-headless-wrapper-builder:uhw_kernel.restart_guard.wait_until_clear :: UNRELATED :: Other waits and requests.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.is_waiting_after_error :: rs-9af74f29f9 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.handle_result :: UNRELATED :: Other waits and requests.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.is_waiting_after_error :: rs-9af74f29f9 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.await_launch_outcome :: UNRELATED :: Other waits and requests.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.is_waiting_after_error :: rs-9af74f29f9 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.has_open_call :: UNRELATED :: Other waits and requests.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.is_waiting_after_error :: rs-9af74f29f9 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.handle_event :: UNRELATED :: Other waits and requests.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.is_waiting_after_error :: rs-9af74f29f9 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: Other waits and requests.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.is_waiting_after_error :: rs-9af74f29f9 :: unified-headless-wrapper-builder:uhw_kernel.control_api.create_application :: UNRELATED :: Other waits and requests.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.is_waiting_after_error :: rs-9af74f29f9 :: unified-headless-wrapper-builder:uhw_kernel.lupin_client.read_approver_accounts :: UNRELATED :: Other waits and requests.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.is_waiting_after_error :: rs-9af74f29f9 :: unified-headless-wrapper-builder:uhw_kernel.cli.call_kernel :: UNRELATED :: Other waits and requests.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.is_waiting_after_error :: rs-9af74f29f9 :: unified-headless-wrapper-builder:uhw_kernel.lupin_sender.send_request :: UNRELATED :: Other waits and requests.
RULING unified-headless-wrapper-builder:uhw_kernel.session.Session.is_waiting_after_error :: DISTINCT It says whether this session's error wait task is still running. :: reuse-receipt: ef85292843cb8f42 :: search: rs-9af74f29f9
REUSE-OUTCOME ef85292843cb8f42 :: rs-9af74f29f9 :: WROTE_NEW the test of a running error wait :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `session.Session.judge_result`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.judge_result :: rs-1949f43c4e :: unified-headless-wrapper-builder:uhw_kernel.quota_keeper.QuotaKeeper.note_result :: RELATED :: Steps it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.judge_result :: rs-1949f43c4e :: unified-headless-wrapper-builder:uhw_kernel.engine_account.EngineAccount.note_good_turn :: UNRELATED :: Account counters and classification inside the keeper.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.judge_result :: rs-1949f43c4e :: unified-headless-wrapper-builder:uhw_kernel.engine_account.EngineAccount.note_refused_429 :: UNRELATED :: Account counters and classification inside the keeper.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.judge_result :: rs-1949f43c4e :: unified-headless-wrapper-builder:uhw_kernel.engine_account.classify_error :: UNRELATED :: Account counters and classification inside the keeper.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.judge_result :: rs-1949f43c4e :: unified-headless-wrapper-builder:uhw_kernel.session.Session.read_engine_error :: RELATED :: The same dispatch from a class to a hold, for an error step during a turn.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.judge_result :: rs-1949f43c4e :: unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_for_quota :: RELATED :: Steps it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.judge_result :: rs-1949f43c4e :: unified-headless-wrapper-builder:uhw_kernel.quota_keeper.QuotaKeeper.classify :: RELATED :: Steps it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.judge_result :: rs-1949f43c4e :: unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_for_login :: RELATED :: Steps it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.judge_result :: rs-1949f43c4e :: unified-headless-wrapper-builder:uhw_kernel.quota_keeper.QuotaKeeper.confirm_lapse :: UNRELATED :: Account counters and classification inside the keeper.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.judge_result :: rs-1949f43c4e :: unified-headless-wrapper-builder:uhw_kernel.quota_keeper.QuotaKeeper.is_hold_over :: UNRELATED :: Account counters and classification inside the keeper.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.judge_result :: rs-1949f43c4e :: unified-headless-wrapper-builder:uhw_kernel.lupin_listener.BaseWebSocketListener._login :: UNRELATED :: Account counters and classification inside the keeper.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.judge_result :: rs-1949f43c4e :: unified-headless-wrapper-builder:uhw_kernel.quota_keeper.QuotaKeeper.declare_exhaustion :: UNRELATED :: Account counters and classification inside the keeper.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.judge_result :: rs-1949f43c4e :: unified-headless-wrapper-builder:uhw_kernel.quota_turn.apply_short_reset_rule :: UNRELATED :: Account counters and classification inside the keeper.
RULING unified-headless-wrapper-builder:uhw_kernel.session.Session.judge_result :: DISTINCT It classes a finished turn's error, counts a bare 429 and holds by the class. :: reuse-receipt: 70957be68f64c2ff :: search: rs-1949f43c4e
REUSE-OUTCOME 70957be68f64c2ff :: rs-1949f43c4e :: WROTE_NEW the judgement of a turn's result :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `session.Session.judge_turn_end`

The lookup answered `BUDGET_SPENT` and left 28 of 128 entries unchecked.

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.judge_turn_end :: rs-d2d0f6273b :: unified-headless-wrapper-builder:uhw_kernel.session.Session.is_still_idle :: RELATED :: The guard it uses.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.judge_turn_end :: rs-d2d0f6273b :: unified-headless-wrapper-builder:uhw_kernel.session.Session :: UNRELATED :: Judges for sessionless personas and other steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.judge_turn_end :: rs-d2d0f6273b :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_turn_end_judge :: UNRELATED :: Judges for sessionless personas and other steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.judge_turn_end :: rs-d2d0f6273b :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.send_poke :: RELATED :: Delivers a poke for a persona through the host.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.judge_turn_end :: rs-d2d0f6273b :: unified-headless-wrapper-builder:uhw_kernel.session.Session.watch_turn :: UNRELATED :: Judges for sessionless personas and other steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.judge_turn_end :: rs-d2d0f6273b :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.play :: UNRELATED :: Judges for sessionless personas and other steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.judge_turn_end :: rs-d2d0f6273b :: unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSocket.deliver_caught_up :: UNRELATED :: Judges for sessionless personas and other steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.judge_turn_end :: rs-d2d0f6273b :: unified-headless-wrapper-builder:uhw_kernel.reply_post.read_answer :: UNRELATED :: Judges for sessionless personas and other steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.judge_turn_end :: rs-d2d0f6273b :: unified-headless-wrapper-builder:uhw_kernel.log.mapper.map_record :: UNRELATED :: Judges for sessionless personas and other steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.judge_turn_end :: rs-d2d0f6273b :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.write_block :: UNRELATED :: Judges for sessionless personas and other steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.judge_turn_end :: rs-d2d0f6273b :: unified-headless-wrapper-builder:uhw_kernel.notifications.build_voice_posted :: UNRELATED :: Judges for sessionless personas and other steps.
RULING unified-headless-wrapper-builder:uhw_kernel.session.Session.judge_turn_end :: DISTINCT It asks the injected judge for one verdict while idle and reports a failure without ending the session. :: reuse-receipt: 7d6103270b179d1d :: search: rs-d2d0f6273b
REUSE-OUTCOME 7d6103270b179d1d :: rs-d2d0f6273b :: WROTE_NEW the session's turn-end verdict :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `session.Session.read_engine_error`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.read_engine_error :: rs-ee880becdc :: unified-headless-wrapper-builder:uhw_kernel.engine_account.classify_error :: UNRELATED :: Parsers and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.read_engine_error :: rs-ee880becdc :: unified-headless-wrapper-builder:uhw_kernel.session.Session.judge_result :: RELATED :: The same dispatch for a turn's result, with counting of bare refusals.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.read_engine_error :: rs-ee880becdc :: unified-headless-wrapper-builder:uhw_kernel.quota_keeper.QuotaKeeper.classify :: RELATED :: Steps it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.read_engine_error :: rs-ee880becdc :: unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_for_quota :: RELATED :: Steps it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.read_engine_error :: rs-ee880becdc :: unified-headless-wrapper-builder:uhw_kernel.session.Session.pump_standard_error :: RELATED :: Feeds it the standard error lines.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.read_engine_error :: rs-ee880becdc :: unified-headless-wrapper-builder:uhw_kernel.quota_keeper.QuotaKeeper.confirm_lapse :: UNRELATED :: Parsers and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.read_engine_error :: rs-ee880becdc :: unified-headless-wrapper-builder:uhw_kernel.quota_keeper.QuotaKeeper.is_hold_over :: UNRELATED :: Parsers and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.read_engine_error :: rs-ee880becdc :: unified-headless-wrapper-builder:uhw_kernel.engine_account.parse_reset_seconds :: UNRELATED :: Parsers and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.read_engine_error :: rs-ee880becdc :: unified-headless-wrapper-builder:uhw_kernel.quota_turn.QuotaActs :: UNRELATED :: Parsers and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.read_engine_error :: rs-ee880becdc :: unified-headless-wrapper-builder:uhw_kernel.launch_outcome.read_engine_sentence :: UNRELATED :: Parsers and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.read_engine_error :: rs-ee880becdc :: unified-headless-wrapper-builder:uhw_kernel.log.mapper.map_record :: UNRELATED :: Parsers and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.read_engine_error :: rs-ee880becdc :: unified-headless-wrapper-builder:uhw_kernel.lupin_listener.BaseWebSocketListener._connect_and_listen :: UNRELATED :: Parsers and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.read_engine_error :: rs-ee880becdc :: unified-headless-wrapper-builder:uhw_kernel.pyramid.parse_pyramid :: UNRELATED :: Parsers and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.read_engine_error :: rs-ee880becdc :: unified-headless-wrapper-builder:uhw_kernel.card_poster.CardPoster.begin_serving :: UNRELATED :: Parsers and unrelated steps.
RULING unified-headless-wrapper-builder:uhw_kernel.session.Session.read_engine_error :: DISTINCT It classes the text of an error step or stderr line and holds for quota or sign-in. :: reuse-receipt: 6d7c267b13c806db :: search: rs-ee880becdc
REUSE-OUTCOME 6d7c267b13c806db :: rs-ee880becdc :: WROTE_NEW the action on engine error text :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `session.Session.read_stopped_text`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.read_stopped_text :: rs-f578b8d64c :: unified-headless-wrapper-builder:uhw_kernel.lifecycle.build_crash_block :: UNRELATED :: Crash blocks, vetting and command line waits.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.read_stopped_text :: rs-f578b8d64c :: unified-headless-wrapper-builder:uhw_kernel.session.Session.record_turn_cut :: RELATED :: Records the cut turn's messages, another use of the same list.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.read_stopped_text :: rs-f578b8d64c :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_inbox :: UNRELATED :: Crash blocks, vetting and command line waits.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.read_stopped_text :: rs-f578b8d64c :: unified-headless-wrapper-builder:uhw_kernel.session.Session.requeue_crash_block :: UNRELATED :: Crash blocks, vetting and command line waits.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.read_stopped_text :: rs-f578b8d64c :: unified-headless-wrapper-builder:uhw_kernel.inbox.render_envelope :: RELATED :: Renders an envelope for writing.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.read_stopped_text :: rs-f578b8d64c :: unified-headless-wrapper-builder:uhw_kernel.cli.wait_for_job :: UNRELATED :: Crash blocks, vetting and command line waits.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.read_stopped_text :: rs-f578b8d64c :: unified-headless-wrapper-builder:uhw_kernel.session.Session.__init__ :: UNRELATED :: Crash blocks, vetting and command line waits.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.read_stopped_text :: rs-f578b8d64c :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.check_vetting :: UNRELATED :: Crash blocks, vetting and command line waits.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.read_stopped_text :: rs-f578b8d64c :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_one_trial :: UNRELATED :: Crash blocks, vetting and command line waits.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.read_stopped_text :: rs-f578b8d64c :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.tell_unfinished :: UNRELATED :: Crash blocks, vetting and command line waits.
RULING unified-headless-wrapper-builder:uhw_kernel.session.Session.read_stopped_text :: DISTINCT It rebuilds the headers and texts of the messages in flight, using carried text for kernel blocks. :: reuse-receipt: b60b174c5317545f :: search: rs-f578b8d64c
REUSE-OUTCOME b60b174c5317545f :: rs-f578b8d64c :: WROTE_NEW the text of the stopped turn :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```
