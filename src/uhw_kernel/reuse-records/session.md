# Reuse records of the older functions of `session`

Reviewer: Tiffany. Head read: `15ae6d7`. Rulings rest on the source; no capability page was read.

## `session.Session.acknowledge_broadcasts`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.acknowledge_broadcasts :: rs-9fa223d85f :: unified-headless-wrapper-builder:uhw_kernel.session.Session.write_next_turn :: UNRELATED :: Payload builders and other requests.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.acknowledge_broadcasts :: rs-9fa223d85f :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_broadcast_acknowledger :: RELATED :: Builds the callback it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.acknowledge_broadcasts :: rs-9fa223d85f :: unified-headless-wrapper-builder:uhw_kernel.lupin_compat.build_ack_entry :: UNRELATED :: Payload builders and other requests.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.acknowledge_broadcasts :: rs-9fa223d85f :: unified-headless-wrapper-builder:uhw_kernel.inbox.Inbox :: UNRELATED :: Payload builders and other requests.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.acknowledge_broadcasts :: rs-9fa223d85f :: unified-headless-wrapper-builder:uhw_kernel.inbox.Inbox.acknowledge :: RELATED :: Marks delivered messages seen in the ledger, which is another thing.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.acknowledge_broadcasts :: rs-9fa223d85f :: unified-headless-wrapper-builder:uhw_kernel.lupin_compat.write_broadcast_ack :: UNRELATED :: Payload builders and other requests.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.acknowledge_broadcasts :: rs-9fa223d85f :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_receipt_sender :: UNRELATED :: Payload builders and other requests.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.acknowledge_broadcasts :: rs-9fa223d85f :: unified-headless-wrapper-builder:uhw_kernel.socket_catch_up.build_acknowledgement_request :: UNRELATED :: Payload builders and other requests.
RULING unified-headless-wrapper-builder:uhw_kernel.session.Session.acknowledge_broadcasts :: DISTINCT It calls the acknowledger for each broadcast written and records success or failure. :: reuse-receipt: 95ab17fd5ef15c6c :: search: rs-9fa223d85f
REUSE-OUTCOME 95ab17fd5ef15c6c :: rs-9fa223d85f :: WROTE_NEW the acknowledgement of written broadcasts :: 9da055ed-3038-441d-875a-019d134a56eb#diff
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

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.ask_vetting :: rs-8b79114e38 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.check_vetting :: RELATED :: The check it reaches.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.ask_vetting :: rs-8b79114e38 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.read_engine_version :: UNRELATED :: Other trials, capacity and settings.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.ask_vetting :: rs-8b79114e38 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_answer :: UNRELATED :: Other trials, capacity and settings.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.ask_vetting :: rs-8b79114e38 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_vetted_version :: UNRELATED :: Other trials, capacity and settings.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.ask_vetting :: rs-8b79114e38 :: unified-headless-wrapper-builder:uhw_kernel.vetting.find_version_by_program_key :: UNRELATED :: Looks up a version by program key and asks no check.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.ask_vetting :: rs-8b79114e38 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_launch_engine_version :: RELATED :: The reader it reaches.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.ask_vetting :: rs-8b79114e38 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.launch :: RELATED :: Calls it.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.ask_vetting :: rs-8b79114e38 :: unified-headless-wrapper-builder:uhw_kernel.vetting.VettingAnswer :: RELATED :: The answer it returns without a version.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.ask_vetting :: rs-8b79114e38 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_forced_vetting :: UNRELATED :: Other trials, capacity and settings.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.ask_vetting :: rs-8b79114e38 :: unified-headless-wrapper-builder:uhw_kernel.session.SessionCollaborators :: UNRELATED :: Other trials, capacity and settings.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.ask_vetting :: rs-8b79114e38 :: unified-headless-wrapper-builder:uhw_kernel.__main__.run_service :: UNRELATED :: Other trials, capacity and settings.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.ask_vetting :: rs-8b79114e38 :: unified-headless-wrapper-builder:uhw_kernel.capacity.check_capacity :: UNRELATED :: Other trials, capacity and settings.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.ask_vetting :: rs-8b79114e38 :: unified-headless-wrapper-builder:uhw_kernel.card_poster.CardPoster.begin_serving :: UNRELATED :: Other trials, capacity and settings.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.ask_vetting :: rs-8b79114e38 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager.get :: UNRELATED :: Other trials, capacity and settings.
RULING unified-headless-wrapper-builder:uhw_kernel.session.Session.ask_vetting :: DISTINCT It reads the version through the injected reader and then asks the injected check, answering unfinished without a version. :: reuse-receipt: ad3cc423b567287f :: search: rs-8b79114e38
REUSE-OUTCOME ad3cc423b567287f :: rs-8b79114e38 :: WROTE_NEW the session's question to vetting before a launch :: 9da055ed-3038-441d-875a-019d134a56eb#diff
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

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold :: rs-facdd5c1f5 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_launch :: RELATED :: End or hold a launch under their own cause words.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold :: rs-facdd5c1f5 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_for_vetting :: RELATED :: End or hold a launch under their own cause words.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold :: rs-facdd5c1f5 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_session :: UNRELATED :: Builds a session object.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold :: rs-facdd5c1f5 :: unified-headless-wrapper-builder:uhw_kernel.turn_end.declare_hold :: UNRELATED :: Turn-end holds and other steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold :: rs-facdd5c1f5 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_for_login :: RELATED :: Calls it for a lapsed sign-in.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold :: rs-facdd5c1f5 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_for_quota :: RELATED :: Calls it for an exhausted allowance.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold :: rs-facdd5c1f5 :: unified-headless-wrapper-builder:uhw_kernel.turn_end.build_stored_hold :: UNRELATED :: Turn-end holds and other steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold :: rs-facdd5c1f5 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.settle_vetting :: RELATED :: Settles a vetting failure with its own block of the launch.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold :: rs-facdd5c1f5 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.deliver :: UNRELATED :: Delivers a message and holds nothing.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold :: rs-facdd5c1f5 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_one_trial :: UNRELATED :: Turn-end holds and other steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold :: rs-facdd5c1f5 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.launch :: UNRELATED :: Turn-end holds and other steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold :: rs-facdd5c1f5 :: unified-headless-wrapper-builder:uhw_kernel.quota_turn.QuotaActs :: UNRELATED :: Turn-end holds and other steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold :: rs-facdd5c1f5 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.__init__ :: UNRELATED :: Turn-end holds and other steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold :: rs-facdd5c1f5 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.write_next_turn :: UNRELATED :: Turn-end holds and other steps.
RULING unified-headless-wrapper-builder:uhw_kernel.session.Session.hold :: DISTINCT It blocks the launch for a cause and writes the row's hold fields with the stopped text. :: reuse-receipt: 79509500a472afcb :: search: rs-facdd5c1f5
REUSE-OUTCOME 79509500a472afcb :: rs-facdd5c1f5 :: WROTE_NEW the session's hold for one cause :: 9da055ed-3038-441d-875a-019d134a56eb#diff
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

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_for_vetting :: rs-96e47549b0 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.settle_vetting :: RELATED :: The settlement that calls it and the refusal path beside it.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_for_vetting :: rs-96e47549b0 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_launch :: RELATED :: The shared tail it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_for_vetting :: rs-96e47549b0 :: unified-headless-wrapper-builder:uhw_kernel.admission.defer_wake :: RELATED :: Defers a wake in admission, before any launch.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_for_vetting :: rs-96e47549b0 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.hold :: UNRELATED :: Refusal types and other launch outcomes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_for_vetting :: rs-96e47549b0 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.deliver :: UNRELATED :: Refusal types and other launch outcomes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_for_vetting :: rs-96e47549b0 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.refuse_before_spawn :: RELATED :: The settlement that calls it and the refusal path beside it.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_for_vetting :: rs-96e47549b0 :: unified-headless-wrapper-builder:uhw_kernel.launch.LaunchRefused :: UNRELATED :: Refusal types and other launch outcomes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_for_vetting :: rs-96e47549b0 :: unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_refused_launch_cause :: UNRELATED :: Refusal types and other launch outcomes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_for_vetting :: rs-96e47549b0 :: unified-headless-wrapper-builder:uhw_kernel.vetting.decide_at_launch :: UNRELATED :: Decides from a stored entry and holds nothing.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_for_vetting :: rs-96e47549b0 :: unified-headless-wrapper-builder:uhw_kernel.launch.LaunchRefused.__init__ :: UNRELATED :: Refusal types and other launch outcomes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_for_vetting :: rs-96e47549b0 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.admit_turn :: UNRELATED :: Refusal types and other launch outcomes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_for_vetting :: rs-96e47549b0 :: unified-headless-wrapper-builder:uhw_kernel.deferred_wake.build_deferral_advice :: UNRELATED :: Refusal types and other launch outcomes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_for_vetting :: rs-96e47549b0 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.decide_failed_launch :: UNRELATED :: Refusal types and other launch outcomes.
RULING unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_for_vetting :: DISTINCT It records the refused launch, words the vetting advice and holds the launch under the vetting word. :: reuse-receipt: 703fe410682b6663 :: search: rs-96e47549b0
REUSE-OUTCOME 703fe410682b6663 :: rs-96e47549b0 :: WROTE_NEW the hold of a launch on vetting :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `session.Session.hold_launch`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_launch :: rs-7fe065232c :: unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_for_vetting :: RELATED :: Calls it.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_launch :: rs-7fe065232c :: unified-headless-wrapper-builder:uhw_kernel.session.Session.hold :: UNRELATED :: Holds, waits and delivery.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_launch :: rs-7fe065232c :: unified-headless-wrapper-builder:uhw_kernel.session.Session.settle_held :: RELATED :: Settles a held persona whose engine ran, with another state.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_launch :: rs-7fe065232c :: unified-headless-wrapper-builder:uhw_kernel.session.Session.refuse_before_spawn :: RELATED :: Ends a refused launch too, by another path.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_launch :: rs-7fe065232c :: unified-headless-wrapper-builder:uhw_kernel.session.Session.reset_launch_state :: UNRELATED :: Clears launch flags before a new launch.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_launch :: rs-7fe065232c :: unified-headless-wrapper-builder:uhw_kernel.session.Session.set_state :: RELATED :: The state change it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_launch :: rs-7fe065232c :: unified-headless-wrapper-builder:uhw_kernel.session.Session.finish_held_turn :: UNRELATED :: Holds, waits and delivery.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_launch :: rs-7fe065232c :: unified-headless-wrapper-builder:uhw_kernel.admission.defer_wake :: UNRELATED :: Holds, waits and delivery.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_launch :: rs-7fe065232c :: unified-headless-wrapper-builder:uhw_kernel.deferred_wake.build_deferral_advice :: UNRELATED :: Holds, waits and delivery.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_launch :: rs-7fe065232c :: unified-headless-wrapper-builder:uhw_kernel.session.Session.decide_failed_launch :: UNRELATED :: Holds, waits and delivery.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_launch :: rs-7fe065232c :: unified-headless-wrapper-builder:uhw_kernel.session.Session.deliver :: UNRELATED :: Holds, waits and delivery.
RULING unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_launch :: DISTINCT It clears the process, blocks the cause, records the deferral, advises and sets idle. :: reuse-receipt: 5f5e3da6e3bdb994 :: search: rs-7fe065232c
REUSE-OUTCOME 5f5e3da6e3bdb994 :: rs-7fe065232c :: WROTE_NEW the common end of a held launch :: 9da055ed-3038-441d-875a-019d134a56eb#diff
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

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.judge_turn_end :: rs-d9eb87030b :: unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.judge_turn_end :: RELATED :: The judge it asks.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.judge_turn_end :: rs-d9eb87030b :: unified-headless-wrapper-builder:uhw_kernel.session.Session.is_still_idle :: RELATED :: The guard it uses.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.judge_turn_end :: rs-d9eb87030b :: unified-headless-wrapper-builder:uhw_kernel.session.Session :: UNRELATED :: Judges for sessionless personas and other steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.judge_turn_end :: rs-d9eb87030b :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_turn_end_judge :: UNRELATED :: Judges for sessionless personas and other steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.judge_turn_end :: rs-d9eb87030b :: unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge :: RELATED :: The class that holds that judge.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.judge_turn_end :: rs-d9eb87030b :: unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.__init__ :: UNRELATED :: Constructs the judge.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.judge_turn_end :: rs-d9eb87030b :: unified-headless-wrapper-builder:uhw_kernel.turn_end.decide_turn_end :: RELATED :: The decision the judge calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.judge_turn_end :: rs-d9eb87030b :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.send_poke :: RELATED :: Delivers a poke for a persona through the host.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.judge_turn_end :: rs-d9eb87030b :: unified-headless-wrapper-builder:uhw_kernel.session.Session.watch_turn :: UNRELATED :: Judges for sessionless personas and other steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.judge_turn_end :: rs-d9eb87030b :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.play :: UNRELATED :: Judges for sessionless personas and other steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.judge_turn_end :: rs-d9eb87030b :: unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSocket.deliver_caught_up :: UNRELATED :: Judges for sessionless personas and other steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.judge_turn_end :: rs-d9eb87030b :: unified-headless-wrapper-builder:uhw_kernel.reply_post.read_answer :: UNRELATED :: Judges for sessionless personas and other steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.judge_turn_end :: rs-d9eb87030b :: unified-headless-wrapper-builder:uhw_kernel.log.mapper.map_record :: UNRELATED :: Judges for sessionless personas and other steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.judge_turn_end :: rs-d9eb87030b :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.write_block :: UNRELATED :: Judges for sessionless personas and other steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.judge_turn_end :: rs-d9eb87030b :: unified-headless-wrapper-builder:uhw_kernel.notifications.build_voice_posted :: UNRELATED :: Judges for sessionless personas and other steps.
RULING unified-headless-wrapper-builder:uhw_kernel.session.Session.judge_turn_end :: DISTINCT It asks the injected judge for one verdict while idle and reports a failure without ending the session. :: reuse-receipt: a6d1ab8230d10c27 :: search: rs-d9eb87030b
REUSE-OUTCOME a6d1ab8230d10c27 :: rs-d9eb87030b :: WROTE_NEW the session's turn-end verdict :: 9da055ed-3038-441d-875a-019d134a56eb#diff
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

## `session.Session.record_turn_cut`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.record_turn_cut :: rs-371d65fd89 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.record :: UNRELATED :: Log writing, stops and rendering.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.record_turn_cut :: rs-371d65fd89 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.begin_respin :: RELATED :: Calls it for an operator respin.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.record_turn_cut :: rs-371d65fd89 :: unified-headless-wrapper-builder:uhw_kernel.session_log.SessionLog.append :: UNRELATED :: Log writing, stops and rendering.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.record_turn_cut :: rs-371d65fd89 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.interrupt :: UNRELATED :: Log writing, stops and rendering.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.record_turn_cut :: rs-371d65fd89 :: unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.write :: UNRELATED :: Log writing, stops and rendering.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.record_turn_cut :: rs-371d65fd89 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.read_stopped_text :: RELATED :: Builds a text from the same in-flight messages.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.record_turn_cut :: rs-371d65fd89 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.respawn :: UNRELATED :: Log writing, stops and rendering.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.record_turn_cut :: rs-371d65fd89 :: unified-headless-wrapper-builder:uhw_kernel.session_log.SessionLog.build_line :: UNRELATED :: Log writing, stops and rendering.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.record_turn_cut :: rs-371d65fd89 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.stop :: UNRELATED :: Log writing, stops and rendering.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.record_turn_cut :: rs-371d65fd89 :: unified-headless-wrapper-builder:uhw_kernel.session_log.SessionLog.write_line :: UNRELATED :: Log writing, stops and rendering.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.record_turn_cut :: rs-371d65fd89 :: unified-headless-wrapper-builder:uhw_kernel.session.SessionCollaborators :: UNRELATED :: Log writing, stops and rendering.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.record_turn_cut :: rs-371d65fd89 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: Log writing, stops and rendering.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.record_turn_cut :: rs-371d65fd89 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.write_next_turn :: UNRELATED :: Log writing, stops and rendering.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.record_turn_cut :: rs-371d65fd89 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.requeue_crash_block :: UNRELATED :: Log writing, stops and rendering.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.record_turn_cut :: rs-371d65fd89 :: unified-headless-wrapper-builder:uhw_kernel.inbox.render_envelope :: UNRELATED :: Log writing, stops and rendering.
RULING unified-headless-wrapper-builder:uhw_kernel.session.Session.record_turn_cut :: DISTINCT It writes turn.cut with the sender and text of every message in flight, which no other symbol does. :: reuse-receipt: 329e89814766a715 :: search: rs-371d65fd89
REUSE-OUTCOME 329e89814766a715 :: rs-371d65fd89 :: WROTE_NEW the record of a cut turn :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `session.Session.refuse_before_spawn`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.refuse_before_spawn :: rs-75aa8d1ec0 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.settle_vetting :: RELATED :: Calls it for a new persona.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.refuse_before_spawn :: rs-75aa8d1ec0 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_launch :: RELATED :: Ends a held launch of an existing persona by another path.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.refuse_before_spawn :: rs-75aa8d1ec0 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.decide_failed_launch :: RELATED :: Decides on a launch that did start and failed.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.refuse_before_spawn :: rs-75aa8d1ec0 :: unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_vetting_refused_advice :: RELATED :: Word the advice it sends.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.refuse_before_spawn :: rs-75aa8d1ec0 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.fail_provision :: RELATED :: End a failed provision on the host.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.refuse_before_spawn :: rs-75aa8d1ec0 :: unified-headless-wrapper-builder:uhw_kernel.manager_advice.advise_manager :: UNRELATED :: Admission refusals and payload builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.refuse_before_spawn :: rs-75aa8d1ec0 :: unified-headless-wrapper-builder:uhw_kernel.launch.LaunchRefused :: UNRELATED :: Admission refusals and payload builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.refuse_before_spawn :: rs-75aa8d1ec0 :: unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_refused_launch_cause :: UNRELATED :: Admission refusals and payload builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.refuse_before_spawn :: rs-75aa8d1ec0 :: unified-headless-wrapper-builder:uhw_kernel.lifecycle.build_failed_spawn_fields :: UNRELATED :: Admission refusals and payload builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.refuse_before_spawn :: rs-75aa8d1ec0 :: unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_refused_launch_advice :: RELATED :: Word the advice it sends.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.refuse_before_spawn :: rs-75aa8d1ec0 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: Admission refusals and payload builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.refuse_before_spawn :: rs-75aa8d1ec0 :: unified-headless-wrapper-builder:uhw_kernel.admission.defer_wake :: UNRELATED :: Admission refusals and payload builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.refuse_before_spawn :: rs-75aa8d1ec0 :: unified-headless-wrapper-builder:uhw_kernel.lupin_compat.build_ack_entry :: UNRELATED :: Admission refusals and payload builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.refuse_before_spawn :: rs-75aa8d1ec0 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.begin_respin :: UNRELATED :: Admission refusals and payload builders.
RULING unified-headless-wrapper-builder:uhw_kernel.session.Session.refuse_before_spawn :: DISTINCT It records a launch refused before spawn and closes a new persona or idles an existing one with the matching advice. :: reuse-receipt: 5091e4f5aeeb2029 :: search: rs-75aa8d1ec0
REUSE-OUTCOME 5091e4f5aeeb2029 :: rs-75aa8d1ec0 :: WROTE_NEW the refusal before a process starts :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `session.Session.release_hold`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.release_hold :: rs-693c4bf28a :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_quota_pass :: UNRELATED :: Admission, quota tests and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.release_hold :: rs-693c4bf28a :: unified-headless-wrapper-builder:uhw_kernel.inbox.Inbox.requeue :: RELATED :: The queue operation reached through it.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.release_hold :: rs-693c4bf28a :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.return_held_persona :: RELATED :: Calls it.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.release_hold :: rs-693c4bf28a :: unified-headless-wrapper-builder:uhw_kernel.session.Session.handle_result :: UNRELATED :: Admission, quota tests and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.release_hold :: rs-693c4bf28a :: unified-headless-wrapper-builder:uhw_kernel.control_api.require_release_caller :: UNRELATED :: Admission, quota tests and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.release_hold :: rs-693c4bf28a :: unified-headless-wrapper-builder:uhw_kernel.session.Session.write_queued :: UNRELATED :: Writes the queue and lifts no hold.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.release_hold :: rs-693c4bf28a :: unified-headless-wrapper-builder:uhw_kernel.session.Session.allow_launch :: RELATED :: Clears one startup hold word and boots the engine.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.release_hold :: rs-693c4bf28a :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.deliver :: UNRELATED :: Admission, quota tests and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.release_hold :: rs-693c4bf28a :: unified-headless-wrapper-builder:uhw_kernel.session.Session.reset_launch_state :: UNRELATED :: Admission, quota tests and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.release_hold :: rs-693c4bf28a :: unified-headless-wrapper-builder:uhw_kernel.quota_turn.is_quota_hold_due :: UNRELATED :: Admission, quota tests and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.release_hold :: rs-693c4bf28a :: unified-headless-wrapper-builder:uhw_kernel.session.Session.__init__ :: UNRELATED :: Admission, quota tests and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.release_hold :: rs-693c4bf28a :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: Admission, quota tests and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.release_hold :: rs-693c4bf28a :: unified-headless-wrapper-builder:uhw_kernel.config.engine_account_settings.build_lapse_record :: UNRELATED :: Admission, quota tests and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.release_hold :: rs-693c4bf28a :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.check_vetting :: UNRELATED :: Admission, quota tests and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.release_hold :: rs-693c4bf28a :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_one_trial :: UNRELATED :: Admission, quota tests and wiring.
RULING unified-headless-wrapper-builder:uhw_kernel.session.Session.release_hold :: DISTINCT It clears the held state and queues the restored line at the head of the inbox, then marks the session idle. :: reuse-receipt: 044b7ef6b37006a5 :: search: rs-693c4bf28a
REUSE-OUTCOME 044b7ef6b37006a5 :: rs-693c4bf28a :: WROTE_NEW the release of a session's hold :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `session.Session.report_resume_mismatch`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.report_resume_mismatch :: rs-3afde6ced9 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.handle_opening_frame :: RELATED :: Call it from the two ways a resume can fail.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.report_resume_mismatch :: rs-3afde6ced9 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.post_alert_of :: RELATED :: Builds the poster that it is given as post_alert.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.report_resume_mismatch :: rs-3afde6ced9 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.record :: UNRELATED :: Logging and launch work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.report_resume_mismatch :: rs-3afde6ced9 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.decide_failed_launch :: RELATED :: Call it from the two ways a resume can fail.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.report_resume_mismatch :: rs-3afde6ced9 :: unified-headless-wrapper-builder:uhw_kernel.session_log.SessionLog.append :: UNRELATED :: Logging and launch work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.report_resume_mismatch :: rs-3afde6ced9 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: Logging and launch work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.report_resume_mismatch :: rs-3afde6ced9 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_session :: UNRELATED :: Logging and launch work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.report_resume_mismatch :: rs-3afde6ced9 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.launch :: UNRELATED :: Logging and launch work.
RULING unified-headless-wrapper-builder:uhw_kernel.session.Session.report_resume_mismatch :: DISTINCT It records a resume mismatch, alerts and sets the close flag by the persona's choice. :: reuse-receipt: 8baf1031e41f650a :: search: rs-3afde6ced9
REUSE-OUTCOME 8baf1031e41f650a :: rs-3afde6ced9 :: WROTE_NEW the report of an unhonoured conversation :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `session.Session.requeue_crash_block`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.requeue_crash_block :: rs-f3e068d062 :: unified-headless-wrapper-builder:uhw_kernel.inbox.Inbox :: UNRELATED :: Block builders and other symbols.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.requeue_crash_block :: rs-f3e068d062 :: unified-headless-wrapper-builder:uhw_kernel.session.Session :: UNRELATED :: Block builders and other symbols.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.requeue_crash_block :: rs-f3e068d062 :: unified-headless-wrapper-builder:uhw_kernel.inbox.Inbox.requeue :: RELATED :: The queue operation it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.requeue_crash_block :: rs-f3e068d062 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.requeue_crash_block :: RELATED :: The host's step that builds the block and calls this.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.requeue_crash_block :: rs-f3e068d062 :: unified-headless-wrapper-builder:uhw_kernel.lifecycle.build_crash_block :: UNRELATED :: Block builders and other symbols.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.requeue_crash_block :: rs-f3e068d062 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.write_next_turn :: UNRELATED :: Block builders and other symbols.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.requeue_crash_block :: rs-f3e068d062 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.deliver :: UNRELATED :: Block builders and other symbols.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.requeue_crash_block :: rs-f3e068d062 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: Block builders and other symbols.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.requeue_crash_block :: rs-f3e068d062 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.__init__ :: UNRELATED :: Block builders and other symbols.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.requeue_crash_block :: rs-f3e068d062 :: unified-headless-wrapper-builder:uhw_kernel.engines.jetski_family.parse_frame :: UNRELATED :: Block builders and other symbols.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.requeue_crash_block :: rs-f3e068d062 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.decide_start_reason :: UNRELATED :: Block builders and other symbols.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.requeue_crash_block :: rs-f3e068d062 :: unified-headless-wrapper-builder:uhw_kernel.quota_turn.build_own_turn_block :: UNRELATED :: Block builders and other symbols.
RULING unified-headless-wrapper-builder:uhw_kernel.session.Session.requeue_crash_block :: DISTINCT It makes the block a kernel message, remembers its id and carried text and requeues it. :: reuse-receipt: bb09a58a9cc70aa7 :: search: rs-f3e068d062
REUSE-OUTCOME bb09a58a9cc70aa7 :: rs-f3e068d062 :: WROTE_NEW the session's requeue of a restored block :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `session.Session.settle_held`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.settle_held :: rs-035a7126a4 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.finish_held_turn :: RELATED :: Calls it.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.settle_held :: rs-035a7126a4 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.set_state :: UNRELATED :: Holds, stops and host probes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.settle_held :: rs-035a7126a4 :: unified-headless-wrapper-builder:uhw_kernel.session.Session :: UNRELATED :: Holds, stops and host probes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.settle_held :: rs-035a7126a4 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_launch :: RELATED :: Ends a launch that never had a process, leaving the session idle.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.settle_held :: rs-035a7126a4 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_for_quota :: UNRELATED :: Holds, stops and host probes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.settle_held :: rs-035a7126a4 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.hold :: UNRELATED :: Holds, stops and host probes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.settle_held :: rs-035a7126a4 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_for_login :: UNRELATED :: Holds, stops and host probes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.settle_held :: rs-035a7126a4 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.stop_session :: UNRELATED :: Holds, stops and host probes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.settle_held :: rs-035a7126a4 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.settle_vetting :: UNRELATED :: Holds, stops and host probes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.settle_held :: rs-035a7126a4 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.stop_for_kernel :: UNRELATED :: Holds, stops and host probes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.settle_held :: rs-035a7126a4 :: unified-headless-wrapper-builder:uhw_kernel.__main__.detect_privileged_account :: UNRELATED :: Holds, stops and host probes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.settle_held :: rs-035a7126a4 :: unified-headless-wrapper-builder:uhw_kernel.__main__.bind_slice :: UNRELATED :: Holds, stops and host probes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.settle_held :: rs-035a7126a4 :: unified-headless-wrapper-builder:uhw_kernel.log.mapper.map_record :: UNRELATED :: Holds, stops and host probes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.settle_held :: rs-035a7126a4 :: unified-headless-wrapper-builder:uhw_kernel.__main__.read_host_oomd :: UNRELATED :: Holds, stops and host probes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.settle_held :: rs-035a7126a4 :: unified-headless-wrapper-builder:uhw_kernel.engine_account_host.run_process :: UNRELATED :: Holds, stops and host probes.
RULING unified-headless-wrapper-builder:uhw_kernel.session.Session.settle_held :: DISTINCT It clears the process and open calls, writes the row and sets the held state of the cause. :: reuse-receipt: 2b441c831fe28e20 :: search: rs-035a7126a4
REUSE-OUTCOME 2b441c831fe28e20 :: rs-035a7126a4 :: WROTE_NEW the settling of a held persona :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `session.Session.settle_vetting`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.settle_vetting :: rs-d85f09fe25 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.refuse_before_spawn :: RELATED :: One of the paths it chooses.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.settle_vetting :: rs-d85f09fe25 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_for_vetting :: RELATED :: One of the two paths it chooses.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.settle_vetting :: rs-d85f09fe25 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.hold :: UNRELATED :: Host trials and failed provisions.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.settle_vetting :: rs-d85f09fe25 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.fail_provision :: UNRELATED :: Host trials and failed provisions.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.settle_vetting :: rs-d85f09fe25 :: unified-headless-wrapper-builder:uhw_kernel.vetting.find_spawn_reason :: RELATED :: Supplies the spawn reason.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.settle_vetting :: rs-d85f09fe25 :: unified-headless-wrapper-builder:uhw_kernel.launch.LaunchRefused :: RELATED :: The refusal type it raises into the other path.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.settle_vetting :: rs-d85f09fe25 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.end_failed_provision :: UNRELATED :: Host trials and failed provisions.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.settle_vetting :: rs-d85f09fe25 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_launch :: UNRELATED :: Host trials and failed provisions.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.settle_vetting :: rs-d85f09fe25 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.close_unfinished :: UNRELATED :: Closes a trial's row.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.settle_vetting :: rs-d85f09fe25 :: unified-headless-wrapper-builder:uhw_kernel.vetting.decide_at_launch :: UNRELATED :: Decides from a stored entry.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.settle_vetting :: rs-d85f09fe25 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: Host trials and failed provisions.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.settle_vetting :: rs-d85f09fe25 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.check_vetting :: UNRELATED :: Host trials and failed provisions.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.settle_vetting :: rs-d85f09fe25 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_one_trial :: UNRELATED :: Host trials and failed provisions.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.settle_vetting :: rs-d85f09fe25 :: unified-headless-wrapper-builder:uhw_kernel.rendered_places.write_whole_file :: UNRELATED :: Host trials and failed provisions.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.settle_vetting :: rs-d85f09fe25 :: unified-headless-wrapper-builder:uhw_kernel.log.mapper.map_record :: UNRELATED :: Host trials and failed provisions.
RULING unified-headless-wrapper-builder:uhw_kernel.session.Session.settle_vetting :: DISTINCT It words the vetting answer and sends a new persona to the refusal path and an existing one to the hold. :: reuse-receipt: efa571a12a5294d4 :: search: rs-d85f09fe25
REUSE-OUTCOME efa571a12a5294d4 :: rs-d85f09fe25 :: WROTE_NEW the settlement of a vetting answer :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `session.Session.try_vetting_again`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.try_vetting_again :: rs-ea3d877757 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_one_trial :: UNRELATED :: Host trials and log mapping.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.try_vetting_again :: rs-ea3d877757 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.check_vetting :: UNRELATED :: Host trials and log mapping.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.try_vetting_again :: rs-ea3d877757 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_forced_vetting :: UNRELATED :: Host trials and log mapping.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.try_vetting_again :: rs-ea3d877757 :: unified-headless-wrapper-builder:uhw_kernel.vetting.is_judged :: UNRELATED :: Tests an entry for a verdict.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.try_vetting_again :: rs-ea3d877757 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.play :: UNRELATED :: Plays a trial turn.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.try_vetting_again :: rs-ea3d877757 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.run :: UNRELATED :: Host trials and log mapping.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.try_vetting_again :: rs-ea3d877757 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.ask_vetting :: RELATED :: The question it asks and the first settlement of an answer.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.try_vetting_again :: rs-ea3d877757 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_answer :: UNRELATED :: Host trials and log mapping.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.try_vetting_again :: rs-ea3d877757 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.is_vetting :: UNRELATED :: Host trials and log mapping.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.try_vetting_again :: rs-ea3d877757 :: unified-headless-wrapper-builder:uhw_kernel.vetting.TrialOutcome :: UNRELATED :: The outcome type of a trial.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.try_vetting_again :: rs-ea3d877757 :: unified-headless-wrapper-builder:uhw_kernel.log.mapper.map_record :: UNRELATED :: Host trials and log mapping.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.try_vetting_again :: rs-ea3d877757 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.tell_unfinished :: UNRELATED :: Host trials and log mapping.
RULING unified-headless-wrapper-builder:uhw_kernel.session.Session.try_vetting_again :: DISTINCT It asks vetting again for a held persona and lifts the words on a launch answer or turns unfinished into failed. :: reuse-receipt: 884fdb1376d4ed70 :: search: rs-ea3d877757
REUSE-OUTCOME 884fdb1376d4ed70 :: rs-ea3d877757 :: WROTE_NEW the retry of vetting at a message :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `session.Session.wait_after_error`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.wait_after_error :: rs-ed64589da5 :: unified-headless-wrapper-builder:uhw_kernel.quota_turn.decide_after_error_result :: RELATED :: The decision it polls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.wait_after_error :: rs-ed64589da5 :: unified-headless-wrapper-builder:uhw_kernel.turn_end.declare_hold :: UNRELATED :: Validates a persona's own hold.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.wait_after_error :: rs-ed64589da5 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.handle_result :: RELATED :: Starts it.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.wait_after_error :: rs-ed64589da5 :: unified-headless-wrapper-builder:uhw_kernel.engine_account.classify_error :: UNRELATED :: Error classification and other steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.wait_after_error :: rs-ed64589da5 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.is_waiting_after_error :: RELATED :: Reports whether this wait runs.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.wait_after_error :: rs-ed64589da5 :: unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.is_recheck_due :: RELATED :: Another elapsed-time test, for the judge.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.wait_after_error :: rs-ed64589da5 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.write_queued :: RELATED :: One of the things it does after the wait.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.wait_after_error :: rs-ed64589da5 :: unified-headless-wrapper-builder:uhw_kernel.engine_account.parse_reset_seconds :: UNRELATED :: Error classification and other steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.wait_after_error :: rs-ed64589da5 :: unified-headless-wrapper-builder:uhw_kernel.turn_end.is_hold_live :: UNRELATED :: Tests a hold's expiry.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.wait_after_error :: rs-ed64589da5 :: unified-headless-wrapper-builder:uhw_kernel.quota_turn.QuotaActs :: UNRELATED :: Error classification and other steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.wait_after_error :: rs-ed64589da5 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: Error classification and other steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.wait_after_error :: rs-ed64589da5 :: unified-headless-wrapper-builder:uhw_kernel.pyramid.parse_pyramid :: UNRELATED :: Error classification and other steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.wait_after_error :: rs-ed64589da5 :: unified-headless-wrapper-builder:uhw_kernel.cli.send_message :: UNRELATED :: Error classification and other steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.wait_after_error :: rs-ed64589da5 :: unified-headless-wrapper-builder:uhw_kernel.notifications.build_voice_result :: UNRELATED :: Error classification and other steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.wait_after_error :: rs-ed64589da5 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.write_next_turn :: UNRELATED :: Error classification and other steps.
RULING unified-headless-wrapper-builder:uhw_kernel.session.Session.wait_after_error :: DISTINCT It waits out the error delay and then judges the turn end or writes what is queued. :: reuse-receipt: 89ff66fc1287a570 :: search: rs-ed64589da5
REUSE-OUTCOME 89ff66fc1287a570 :: rs-ed64589da5 :: WROTE_NEW the wait after an error result :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `session.Session.write_queued`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.write_queued :: rs-c8316df375 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.start_for_queue :: RELATED :: The two paths it chooses between.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.write_queued :: rs-c8316df375 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.write_next_turn :: RELATED :: The two paths it chooses between.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.write_queued :: rs-c8316df375 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.write_queued_of :: RELATED :: Takes the wake lock around this call.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.write_queued :: rs-c8316df375 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.respawn :: UNRELATED :: Launch, delivery and host probes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.write_queued :: rs-c8316df375 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.launch :: UNRELATED :: Launch, delivery and host probes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.write_queued :: rs-c8316df375 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.handle_result :: UNRELATED :: Launch, delivery and host probes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.write_queued :: rs-c8316df375 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.deliver :: UNRELATED :: Launch, delivery and host probes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.write_queued :: rs-c8316df375 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.start :: UNRELATED :: Launch, delivery and host probes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.write_queued :: rs-c8316df375 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.allow_launch :: UNRELATED :: Launch, delivery and host probes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.write_queued :: rs-c8316df375 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.deliver :: UNRELATED :: Launch, delivery and host probes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.write_queued :: rs-c8316df375 :: unified-headless-wrapper-builder:uhw_kernel.__main__.detect_privileged_account :: UNRELATED :: Launch, delivery and host probes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.write_queued :: rs-c8316df375 :: unified-headless-wrapper-builder:uhw_kernel.__main__.bind_slice :: UNRELATED :: Launch, delivery and host probes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.write_queued :: rs-c8316df375 :: unified-headless-wrapper-builder:uhw_kernel.log.mapper.map_record :: UNRELATED :: Launch, delivery and host probes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.write_queued :: rs-c8316df375 :: unified-headless-wrapper-builder:uhw_kernel.__main__.read_host_oomd :: UNRELATED :: Launch, delivery and host probes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.write_queued :: rs-c8316df375 :: unified-headless-wrapper-builder:uhw_kernel.engine_account_host.run_process :: UNRELATED :: Launch, delivery and host probes.
RULING unified-headless-wrapper-builder:uhw_kernel.session.Session.write_queued :: DISTINCT It writes what is queued when no launch is held, starting the engine when none runs. :: reuse-receipt: 37da39ed25f546b2 :: search: rs-c8316df375
REUSE-OUTCOME 37da39ed25f546b2 :: rs-c8316df375 :: WROTE_NEW the session's write of its queue :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `session.find_exit_signal`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.find_exit_signal :: rs-cf62f4290d :: unified-headless-wrapper-builder:uhw_kernel.session.Session.record_exit :: RELATED :: Record and handle the exit.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.find_exit_signal :: rs-cf62f4290d :: unified-headless-wrapper-builder:uhw_kernel.session.Session.handle_exit :: RELATED :: Record and handle the exit.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.find_exit_signal :: rs-cf62f4290d :: unified-headless-wrapper-builder:uhw_kernel.session.Session.watch_process :: UNRELATED :: Parsers and host probes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.find_exit_signal :: rs-cf62f4290d :: unified-headless-wrapper-builder:uhw_kernel.__main__.detect_privileged_account :: UNRELATED :: Parsers and host probes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.find_exit_signal :: rs-cf62f4290d :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_message_from_frame :: UNRELATED :: Parsers and host probes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.find_exit_signal :: rs-cf62f4290d :: unified-headless-wrapper-builder:uhw_kernel.engine_account.parse_model_list :: UNRELATED :: Parsers and host probes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.find_exit_signal :: rs-cf62f4290d :: unified-headless-wrapper-builder:uhw_kernel.__main__.bind_slice :: UNRELATED :: Parsers and host probes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.find_exit_signal :: rs-cf62f4290d :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_broadcast_from_frame :: UNRELATED :: Parsers and host probes.
RULING unified-headless-wrapper-builder:uhw_kernel.session.find_exit_signal :: DISTINCT It reads the ending signal from an exit status, including the boxed 128 plus form. :: reuse-receipt: 79844225e9bcbe58 :: search: rs-cf62f4290d
REUSE-OUTCOME 79844225e9bcbe58 :: rs-cf62f4290d :: WROTE_NEW the signal behind an engine's exit :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `session.get_sender_of`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.get_sender_of :: rs-67e349e56a :: unified-headless-wrapper-builder:uhw_kernel.socket_catch_up.build_direct_message :: UNRELATED :: Builders of messages and queries.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.get_sender_of :: rs-67e349e56a :: unified-headless-wrapper-builder:uhw_kernel.events.InboundMessage :: RELATED :: The message type whose fields it reads.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.get_sender_of :: rs-67e349e56a :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_message_from_frame :: UNRELATED :: Builders of messages and queries.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.get_sender_of :: rs-67e349e56a :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_broadcast_from_frame :: UNRELATED :: Builders of messages and queries.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.get_sender_of :: rs-67e349e56a :: unified-headless-wrapper-builder:uhw_kernel.notifications.build_reply_poster :: UNRELATED :: Builders of messages and queries.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.get_sender_of :: rs-67e349e56a :: unified-headless-wrapper-builder:uhw_kernel.reply_post.build_reply_query :: UNRELATED :: Builders of messages and queries.
RULING unified-headless-wrapper-builder:uhw_kernel.session.get_sender_of :: DISTINCT It picks the sender of a message from four fields in a fixed order. :: reuse-receipt: c0d22850140afb41 :: search: rs-67e349e56a
REUSE-OUTCOME c0d22850140afb41 :: rs-67e349e56a :: WROTE_NEW the name of a message's sender :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `session.Session.get_clock_words`

Repeated by the author (Tiberius) after the tidy of the repeated functions, worktree on `361b134`. Rulings rest on the source.

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.get_clock_words :: rs-230eacf850 :: unified-headless-wrapper-builder:uhw_kernel.inbox.format_clock :: RELATED :: it calls this, which takes the seconds and the zone
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.get_clock_words :: rs-230eacf850 :: unified-headless-wrapper-builder:uhw_kernel.quota_keeper.QuotaKeeper.get_clock_words :: RELATED :: the same call over the keeper's own clock and zone
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.get_clock_words :: rs-230eacf850 :: unified-headless-wrapper-builder:uhw_kernel.kernel_clock.format_time :: RELATED :: formats a whole timestamp, not the HH:MM:SS of a head
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.get_clock_words :: rs-230eacf850 :: unified-headless-wrapper-builder:uhw_kernel.quota_keeper.QuotaKeeper.get_moment :: UNRELATED :: does not word a session's clock for a block head
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.get_clock_words :: rs-230eacf850 :: unified-headless-wrapper-builder:uhw_kernel.watch.render :: UNRELATED :: does not word a session's clock for a block head
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.get_clock_words :: rs-230eacf850 :: unified-headless-wrapper-builder:uhw_kernel.jobs.Daily.describe_cadence :: UNRELATED :: does not word a session's clock for a block head
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.get_clock_words :: rs-230eacf850 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_application_time :: UNRELATED :: does not word a session's clock for a block head
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.get_clock_words :: rs-230eacf850 :: unified-headless-wrapper-builder:uhw_kernel.kernel_clock.format_precise_time :: UNRELATED :: does not word a session's clock for a block head
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.get_clock_words :: rs-230eacf850 :: unified-headless-wrapper-builder:uhw_kernel.lifecycle.build_first_turn_block :: UNRELATED :: does not word a session's clock for a block head
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.get_clock_words :: rs-230eacf850 :: unified-headless-wrapper-builder:uhw_kernel.kernel_clock.get_now :: RELATED :: gives the datetime that format_clock words
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.get_clock_words :: rs-230eacf850 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not word a session's clock for a block head
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.get_clock_words :: rs-230eacf850 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_session :: UNRELATED :: does not word a session's clock for a block head
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.get_clock_words :: rs-230eacf850 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.provision :: UNRELATED :: does not word a session's clock for a block head
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.get_clock_words :: rs-230eacf850 :: unified-headless-wrapper-builder:uhw_kernel.session.SessionCollaborators :: UNRELATED :: does not word a session's clock for a block head
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session.Session.get_clock_words :: rs-230eacf850 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.handle_exit :: UNRELATED :: does not word a session's clock for a block head
RULING unified-headless-wrapper-builder:uhw_kernel.session.Session.get_clock_words :: DISTINCT it words the session's own present time, from its collaborators' clock and zone, as a manager's block head :: reuse-receipt: 43c038c8cc0e3d94 :: search: rs-230eacf850
REUSE-OUTCOME 43c038c8cc0e3d94 :: rs-230eacf850 :: WROTE_NEW calls format_clock with the session's clock and zone :: 52f760d1-d23f-488c-adfb-fad4efe30895#diff
```
