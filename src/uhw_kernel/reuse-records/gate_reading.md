# Reuse records of the older functions of `gate_reading`

Reviewer: Rachel. Head read: `15ae6d7`. Rulings rest on the source; no capability page was read.

## `gate_reading.GateReading.__init__`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.__init__ :: rs-2ce1a015b7 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_gate_wiring :: RELATED :: its caller and class
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.__init__ :: rs-2ce1a015b7 :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading :: RELATED :: its caller and class
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.__init__ :: rs-2ce1a015b7 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.find_main_checkout_of :: UNRELATED :: does not set up a gate reading
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.__init__ :: rs-2ce1a015b7 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.write_persona_record :: UNRELATED :: does not set up a gate reading
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.__init__ :: rs-2ce1a015b7 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.choose_readers :: RELATED :: it calls this for the readers
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.__init__ :: rs-2ce1a015b7 :: unified-headless-wrapper-builder:uhw_kernel.lupin_connection.read_key_file_path :: UNRELATED :: does not set up a gate reading
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.__init__ :: rs-2ce1a015b7 :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.is_too_long :: UNRELATED :: does not set up a gate reading
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.__init__ :: rs-2ce1a015b7 :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.run_witness :: UNRELATED :: does not set up a gate reading
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.__init__ :: rs-2ce1a015b7 :: unified-headless-wrapper-builder:uhw_kernel.__main__.load_trust_gate :: UNRELATED :: does not set up a gate reading
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.__init__ :: rs-2ce1a015b7 :: unified-headless-wrapper-builder:uhw_kernel.vetting_trial.find_witness_lines :: UNRELATED :: does not set up a gate reading
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.__init__ :: rs-2ce1a015b7 :: unified-headless-wrapper-builder:uhw_kernel.lupin_root.read_lupin_root :: UNRELATED :: does not set up a gate reading
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.__init__ :: rs-2ce1a015b7 :: unified-headless-wrapper-builder:uhw_kernel.session.SessionCollaborators :: UNRELATED :: does not set up a gate reading
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.__init__ :: rs-2ce1a015b7 :: unified-headless-wrapper-builder:uhw_kernel.launch.build_spawn_environment :: UNRELATED :: does not set up a gate reading
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.__init__ :: rs-2ce1a015b7 :: unified-headless-wrapper-builder:uhw_kernel.__main__.run_start_checks :: UNRELATED :: does not set up a gate reading
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.__init__ :: rs-2ce1a015b7 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_request :: UNRELATED :: does not set up a gate reading
RULING unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.__init__ :: DISTINCT it sets up the gate reading's collaborators and two guard pools :: reuse-receipt: 43f6a5e3e7c49e43 :: search: rs-2ce1a015b7
REUSE-OUTCOME 43f6a5e3e7c49e43 :: rs-2ce1a015b7 :: WROTE_NEW holds the setting, readers, pools and writers :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `gate_reading.GateReading.build_bounds`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.build_bounds :: rs-56a3d9ca30 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.build_persona_bounds :: RELATED :: it calls this and does the work there
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.build_bounds :: rs-56a3d9ca30 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.PersonaBounds :: RELATED :: the type returned and the class
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.build_bounds :: rs-56a3d9ca30 :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading :: RELATED :: the type returned and the class
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.build_bounds :: rs-56a3d9ca30 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_gate_wiring :: UNRELATED :: does not build a row's bounds on the coordinator
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.build_bounds :: rs-56a3d9ca30 :: unified-headless-wrapper-builder:uhw_kernel.api.find_row :: UNRELATED :: does not build a row's bounds on the coordinator
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.build_bounds :: rs-56a3d9ca30 :: unified-headless-wrapper-builder:uhw_kernel.api.describe_row :: UNRELATED :: does not build a row's bounds on the coordinator
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.build_bounds :: rs-56a3d9ca30 :: unified-headless-wrapper-builder:uhw_kernel.launch.build_spawn_environment :: UNRELATED :: does not build a row's bounds on the coordinator
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.build_bounds :: rs-56a3d9ca30 :: unified-headless-wrapper-builder:uhw_kernel.__main__.run_start_checks :: UNRELATED :: does not build a row's bounds on the coordinator
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.build_bounds :: rs-56a3d9ca30 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_request :: UNRELATED :: does not build a row's bounds on the coordinator
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.build_bounds :: rs-56a3d9ca30 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.main :: UNRELATED :: does not build a row's bounds on the coordinator
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.build_bounds :: rs-56a3d9ca30 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager.__init__ :: UNRELATED :: does not build a row's bounds on the coordinator
RULING unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.build_bounds :: DISTINCT it binds the coordinator's home, key file and checkout finder to build_persona_bounds for one row :: reuse-receipt: 8b50a24b386f8302 :: search: rs-56a3d9ca30
REUSE-OUTCOME 8b50a24b386f8302 :: rs-56a3d9ca30 :: WROTE_NEW returns what build_persona_bounds gives :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `gate_reading.GateReading.find_witness_verdict`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.find_witness_verdict :: rs-4e888d321d :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.build_opaque_act :: UNRELATED :: does not find the witness's verdict
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.find_witness_verdict :: rs-4e888d321d :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_guarded :: RELATED :: helpers it shares or parallels
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.find_witness_verdict :: rs-4e888d321d :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading :: UNRELATED :: does not find the witness's verdict
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.find_witness_verdict :: rs-4e888d321d :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.judge_call :: RELATED :: the deciding path over the same lines, async and under a budget
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.find_witness_verdict :: rs-4e888d321d :: unified-headless-wrapper-builder:uhw_kernel.gate.Decision :: UNRELATED :: does not find the witness's verdict
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.find_witness_verdict :: rs-4e888d321d :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.is_too_long :: RELATED :: helpers it shares or parallels
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.find_witness_verdict :: rs-4e888d321d :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_acts :: UNRELATED :: does not find the witness's verdict
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.find_witness_verdict :: rs-4e888d321d :: unified-headless-wrapper-builder:uhw_kernel.gate.decide :: UNRELATED :: does not find the witness's verdict
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.find_witness_verdict :: rs-4e888d321d :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.run_witness :: RELATED :: its caller
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.find_witness_verdict :: rs-4e888d321d :: unified-headless-wrapper-builder:uhw_kernel.gate.find_match :: RELATED :: helpers it shares or parallels
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.find_witness_verdict :: rs-4e888d321d :: unified-headless-wrapper-builder:uhw_kernel.__main__.load_trust_gate :: UNRELATED :: does not find the witness's verdict
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.find_witness_verdict :: rs-4e888d321d :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not find the witness's verdict
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.find_witness_verdict :: rs-4e888d321d :: unified-headless-wrapper-builder:uhw_kernel.api.KernelServices :: UNRELATED :: does not find the witness's verdict
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.find_witness_verdict :: rs-4e888d321d :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_reread.load_admission_settings :: UNRELATED :: does not find the witness's verdict
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.find_witness_verdict :: rs-4e888d321d :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager.__init__ :: UNRELATED :: does not find the witness's verdict
RULING unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.find_witness_verdict :: DISTINCT it computes the witness's verdict on its own thread by whichever reader does not decide, which judge_call does not :: reuse-receipt: da8536e711875705 :: search: rs-4e888d321d
REUSE-OUTCOME da8536e711875705 :: rs-4e888d321d :: WROTE_NEW returns the witness's rule and mode :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `gate_reading.GateReading.is_too_long`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.is_too_long :: rs-845c2e796a :: unified-headless-wrapper-builder:uhw_kernel.notifications.count_payload_bytes :: RELATED :: counts bytes of a notification, for another limit and text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.is_too_long :: rs-845c2e796a :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.__init__ :: UNRELATED :: does not test a command line's length
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.is_too_long :: rs-845c2e796a :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.judge_call :: RELATED :: its caller
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.is_too_long :: rs-845c2e796a :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading :: UNRELATED :: does not test a command line's length
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.is_too_long :: rs-845c2e796a :: unified-headless-wrapper-builder:uhw_kernel.session_log.SessionLog.build_line :: UNRELATED :: does not test a command line's length
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.is_too_long :: rs-845c2e796a :: unified-headless-wrapper-builder:uhw_kernel.session_log.find_largest_string :: UNRELATED :: does not test a command line's length
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.is_too_long :: rs-845c2e796a :: unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.parse_sentence :: UNRELATED :: does not test a command line's length
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.is_too_long :: rs-845c2e796a :: unified-headless-wrapper-builder:uhw_kernel.session_log.cap_data :: UNRELATED :: does not test a command line's length
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.is_too_long :: rs-845c2e796a :: unified-headless-wrapper-builder:uhw_kernel.log.mapper._format_one_line :: UNRELATED :: does not test a command line's length
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.is_too_long :: rs-845c2e796a :: unified-headless-wrapper-builder:uhw_kernel.restart_guard.judge_restart :: UNRELATED :: does not test a command line's length
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.is_too_long :: rs-845c2e796a :: unified-headless-wrapper-builder:uhw_kernel.session.SessionCollaborators :: UNRELATED :: does not test a command line's length
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.is_too_long :: rs-845c2e796a :: unified-headless-wrapper-builder:uhw_kernel.cli.main :: UNRELATED :: does not test a command line's length
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.is_too_long :: rs-845c2e796a :: unified-headless-wrapper-builder:uhw_kernel.scope_ending.end_scopes_at_start :: UNRELATED :: does not test a command line's length
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.is_too_long :: rs-845c2e796a :: unified-headless-wrapper-builder:uhw_kernel.engines.jetski_family.build_launch_line :: UNRELATED :: does not test a command line's length
RULING unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.is_too_long :: DISTINCT it compares a line's UTF-8 length with the coordinator's cap, which no other function does :: reuse-receipt: d9796b4152ecb62c :: search: rs-845c2e796a
REUSE-OUTCOME d9796b4152ecb62c :: rs-845c2e796a :: WROTE_NEW returns True above cap_bytes :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `gate_reading.GateReading.judge_call`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.judge_call :: rs-5c6e2b8c83 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_guarded :: RELATED :: parts it calls
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.judge_call :: rs-5c6e2b8c83 :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.is_too_long :: RELATED :: parts it calls
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.judge_call :: rs-5c6e2b8c83 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.build_opaque_act :: RELATED :: parts it calls
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.judge_call :: rs-5c6e2b8c83 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.join_matches :: RELATED :: parts it calls
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.judge_call :: rs-5c6e2b8c83 :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading :: RELATED :: its class
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.judge_call :: rs-5c6e2b8c83 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_command_texts :: UNRELATED :: does not judge a call's command lines
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.judge_call :: rs-5c6e2b8c83 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.call_rules :: RELATED :: parts it calls
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.judge_call :: rs-5c6e2b8c83 :: unified-headless-wrapper-builder:uhw_kernel.gate.decide :: UNRELATED :: does not judge a call's command lines
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.judge_call :: rs-5c6e2b8c83 :: unified-headless-wrapper-builder:uhw_kernel.gate.Rule :: UNRELATED :: does not judge a call's command lines
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.judge_call :: rs-5c6e2b8c83 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.call_guarded_rules :: UNRELATED :: does not judge a call's command lines
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.judge_call :: rs-5c6e2b8c83 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not judge a call's command lines
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.judge_call :: rs-5c6e2b8c83 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.run :: UNRELATED :: does not judge a call's command lines
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.judge_call :: rs-5c6e2b8c83 :: unified-headless-wrapper-builder:uhw_kernel.manifest.find_fallback_pool_fault :: UNRELATED :: does not judge a call's command lines
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.judge_call :: rs-5c6e2b8c83 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.main :: UNRELATED :: does not judge a call's command lines
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.judge_call :: rs-5c6e2b8c83 :: unified-headless-wrapper-builder:uhw_kernel.card_poster.CardPoster.wait_for_posts :: UNRELATED :: does not judge a call's command lines
RULING unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.judge_call :: DISTINCT it reads and matches every line of a call under one shared budget, which no other function does :: reuse-receipt: 1abc35fb723cee08 :: search: rs-5c6e2b8c83
REUSE-OUTCOME 1abc35fb723cee08 :: rs-5c6e2b8c83 :: WROTE_NEW returns the call with acts and the joined matches :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `gate_reading.GateReading.report_stuck`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.report_stuck :: rs-d5c264995c :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading :: UNRELATED :: does not report a stuck reader
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.report_stuck :: rs-d5c264995c :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.GuardPool.__init__ :: RELATED :: the pool that calls it
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.report_stuck :: rs-d5c264995c :: unified-headless-wrapper-builder:uhw_kernel.card_poster.CardPoster.post_card :: RELATED :: it posts through this
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.report_stuck :: rs-d5c264995c :: unified-headless-wrapper-builder:uhw_kernel.manager_advice.advise_manager :: RELATED :: other alerts with other records
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.report_stuck :: rs-d5c264995c :: unified-headless-wrapper-builder:uhw_kernel.quota_keeper.QuotaKeeper.try_card :: RELATED :: other alerts with other records
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.report_stuck :: rs-d5c264995c :: unified-headless-wrapper-builder:uhw_kernel.card_poster.CardPoster :: UNRELATED :: does not report a stuck reader
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.report_stuck :: rs-d5c264995c :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.GuardPool.run_call :: RELATED :: the pool that calls it
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.report_stuck :: rs-d5c264995c :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.post_alert_of :: UNRELATED :: does not report a stuck reader
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.report_stuck :: rs-d5c264995c :: unified-headless-wrapper-builder:uhw_kernel.session.Session.watch_turn :: RELATED :: Calls nothing of this and watches one session's turn for silence.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.report_stuck :: rs-d5c264995c :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.__init__ :: UNRELATED :: does not report a stuck reader
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.report_stuck :: rs-d5c264995c :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_one_trial :: UNRELATED :: does not report a stuck reader
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.report_stuck :: rs-d5c264995c :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.tell_unfinished :: UNRELATED :: does not report a stuck reader
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.report_stuck :: rs-d5c264995c :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not report a stuck reader
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.report_stuck :: rs-d5c264995c :: unified-headless-wrapper-builder:uhw_kernel.control_api.require_no_operator_hold :: UNRELATED :: does not report a stuck reader
RULING unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.report_stuck :: DISTINCT it records and posts the stuck-pool alarm once per run, which no other function does :: reuse-receipt: 231e7c280daadfd5 :: search: rs-d5c264995c
REUSE-OUTCOME 231e7c280daadfd5 :: rs-d5c264995c :: WROTE_NEW writes gate.reader_stuck and one card on the first call only :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `gate_reading.GateReading.run_witness`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.run_witness :: rs-b7d739320b :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading :: UNRELATED :: does not run the witness and record it
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.run_witness :: rs-b7d739320b :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.find_witness_difference :: RELATED :: parts it calls
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.run_witness :: rs-b7d739320b :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.__init__ :: UNRELATED :: does not run the witness and record it
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.run_witness :: rs-b7d739320b :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.find_witness_verdict :: RELATED :: parts it calls
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.run_witness :: rs-b7d739320b :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_gate_wiring :: UNRELATED :: does not run the witness and record it
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.run_witness :: rs-b7d739320b :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.WitnessFailed :: UNRELATED :: does not run the witness and record it
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.run_witness :: rs-b7d739320b :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.start_witness :: RELATED :: its caller
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.run_witness :: rs-b7d739320b :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.call_guarded_rules :: RELATED :: the like guard for the deciding path
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.run_witness :: rs-b7d739320b :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.call_rules :: UNRELATED :: does not run the witness and record it
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.run_witness :: rs-b7d739320b :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_guarded :: RELATED :: the like guard for the deciding path
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.run_witness :: rs-b7d739320b :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.list_contract_differences :: UNRELATED :: does not run the witness and record it
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.run_witness :: rs-b7d739320b :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.list_record_differences :: UNRELATED :: does not run the witness and record it
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.run_witness :: rs-b7d739320b :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.list_setting_differences :: UNRELATED :: does not run the witness and record it
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.run_witness :: rs-b7d739320b :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager.__init__ :: UNRELATED :: does not run the witness and record it
RULING unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.run_witness :: DISTINCT it runs the witness under its budget and records a difference or failure, which no other function does :: reuse-receipt: d482af37e969e6e5 :: search: rs-b7d739320b
REUSE-OUTCOME d482af37e969e6e5 :: rs-b7d739320b :: WROTE_NEW writes gate.reader_disagreement with the verdicts or the failure :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `gate_reading.GateReading.start_witness`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.start_witness :: rs-bda2cfc037 :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading :: UNRELATED :: does not start the witness
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.start_witness :: rs-bda2cfc037 :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.__init__ :: UNRELATED :: does not start the witness
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.start_witness :: rs-bda2cfc037 :: unified-headless-wrapper-builder:uhw_kernel.api.start_after_reply :: RELATED :: the same create, hold and discard pattern for the routes' background tasks, on services
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.start_witness :: rs-bda2cfc037 :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.run_witness :: RELATED :: the coroutine it starts
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.start_witness :: rs-bda2cfc037 :: unified-headless-wrapper-builder:uhw_kernel.vetting.decide_verdict :: UNRELATED :: does not start the witness
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.start_witness :: rs-bda2cfc037 :: unified-headless-wrapper-builder:uhw_kernel.manifest.validate_manifest :: UNRELATED :: does not start the witness
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.start_witness :: rs-bda2cfc037 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.read_evidence :: UNRELATED :: does not start the witness
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.start_witness :: rs-bda2cfc037 :: unified-headless-wrapper-builder:uhw_kernel.vetting_trial.compare_tools :: UNRELATED :: does not start the witness
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.start_witness :: rs-bda2cfc037 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not start the witness
RULING unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.start_witness :: DISTINCT it holds the witness task in the coordinator's own set until it ends, as start_after_reply does for replies in another set :: reuse-receipt: f744de59917ad7ed :: search: rs-bda2cfc037
REUSE-OUTCOME f744de59917ad7ed :: rs-bda2cfc037 :: WROTE_NEW creates the task, keeps it and discards it when done :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```
