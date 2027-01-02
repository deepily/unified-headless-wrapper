# Reuse records of the older functions of `gate_reader`

Reviewer: Rachel. Head read: `15ae6d7`. Rulings rest on the source; no capability page was read.

## `gate_reader.GuardPool.__init__`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.GuardPool.__init__ :: rs-492d4f2ba6 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.GuardPool :: RELATED :: the class it belongs to and its owner
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.GuardPool.__init__ :: rs-492d4f2ba6 :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.__init__ :: RELATED :: the class it belongs to and its owner
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.GuardPool.__init__ :: rs-492d4f2ba6 :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading :: UNRELATED :: does not set up a guard pool
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.GuardPool.__init__ :: rs-492d4f2ba6 :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.report_stuck :: UNRELATED :: does not set up a guard pool
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.GuardPool.__init__ :: rs-492d4f2ba6 :: unified-headless-wrapper-builder:uhw_kernel.session.SessionCollaborators :: UNRELATED :: does not set up a guard pool
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.GuardPool.__init__ :: rs-492d4f2ba6 :: unified-headless-wrapper-builder:uhw_kernel.registry.Registry.admit_spawn :: UNRELATED :: does not set up a guard pool
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.GuardPool.__init__ :: rs-492d4f2ba6 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.__init__ :: UNRELATED :: does not set up a guard pool
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.GuardPool.__init__ :: rs-492d4f2ba6 :: unified-headless-wrapper-builder:uhw_kernel.api.SpawnBody :: UNRELATED :: does not set up a guard pool
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.GuardPool.__init__ :: rs-492d4f2ba6 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not set up a guard pool
RULING unified-headless-wrapper-builder:uhw_kernel.gate_reader.GuardPool.__init__ :: DISTINCT it sets up one guard pool's workers, name, report and semaphore :: reuse-receipt: a52cf504e794c2dd :: search: rs-492d4f2ba6
REUSE-OUTCOME a52cf504e794c2dd :: rs-492d4f2ba6 :: WROTE_NEW initialises the pool's four fields :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `gate_reader.GuardPool.run_call`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.GuardPool.run_call :: rs-6ddcbc96c7 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.GuardPool :: RELATED :: the class it belongs to
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.GuardPool.run_call :: rs-6ddcbc96c7 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.call_guarded_rules :: RELATED :: callers that run rules and the reader through it
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.GuardPool.run_call :: rs-6ddcbc96c7 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_guarded :: RELATED :: callers that run rules and the reader through it
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.GuardPool.run_call :: rs-6ddcbc96c7 :: unified-headless-wrapper-builder:uhw_kernel.lupin_sender.send_request_in_thread :: RELATED :: sends a blocking request in a thread, with no pool or deadline bookkeeping
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.GuardPool.run_call :: rs-6ddcbc96c7 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.call_rules :: RELATED :: callers that run rules and the reader through it
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.GuardPool.run_call :: rs-6ddcbc96c7 :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading :: UNRELATED :: does not run a call under a pool's deadline
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.GuardPool.run_call :: rs-6ddcbc96c7 :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.report_stuck :: UNRELATED :: does not run a call under a pool's deadline
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.GuardPool.run_call :: rs-6ddcbc96c7 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.GuardPool.__init__ :: UNRELATED :: does not run a call under a pool's deadline
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.GuardPool.run_call :: rs-6ddcbc96c7 :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.__init__ :: UNRELATED :: does not run a call under a pool's deadline
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.GuardPool.run_call :: rs-6ddcbc96c7 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.run :: UNRELATED :: does not run a call under a pool's deadline
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.GuardPool.run_call :: rs-6ddcbc96c7 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.main :: UNRELATED :: does not run a call under a pool's deadline
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.GuardPool.run_call :: rs-6ddcbc96c7 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not run a call under a pool's deadline
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.GuardPool.run_call :: rs-6ddcbc96c7 :: unified-headless-wrapper-builder:uhw_kernel.api.collect_contract_items :: UNRELATED :: does not run a call under a pool's deadline
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.GuardPool.run_call :: rs-6ddcbc96c7 :: unified-headless-wrapper-builder:uhw_kernel.card_poster.CardPoster.wait_for_posts :: UNRELATED :: does not run a call under a pool's deadline
RULING unified-headless-wrapper-builder:uhw_kernel.gate_reader.GuardPool.run_call :: DISTINCT it runs a call on the pool's own daemon thread with a deadline and abandoned-worker count, which no other function does :: reuse-receipt: 3bd7b6bd3cb525ec :: search: rs-6ddcbc96c7
REUSE-OUTCOME 3bd7b6bd3cb525ec :: rs-6ddcbc96c7 :: WROTE_NEW returns the function's value or raises LateCall :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `gate_reader.build_failed_match`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.build_failed_match :: rs-3f7667d0d1 :: unified-headless-wrapper-builder:uhw_kernel.gate.find_match :: UNRELATED :: does not build the failed-rules match
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.build_failed_match :: rs-3f7667d0d1 :: unified-headless-wrapper-builder:uhw_kernel.gate.Decision :: UNRELATED :: does not build the failed-rules match
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.build_failed_match :: rs-3f7667d0d1 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.RuleMatch :: RELATED :: the type it builds
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.build_failed_match :: rs-3f7667d0d1 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.call_rules :: RELATED :: callers' side, which use it when the rules fail
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.build_failed_match :: rs-3f7667d0d1 :: unified-headless-wrapper-builder:uhw_kernel.gate.Rule :: UNRELATED :: does not build the failed-rules match
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.build_failed_match :: rs-3f7667d0d1 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.copy_matches :: RELATED :: converts the trust gate's own matches
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.build_failed_match :: rs-3f7667d0d1 :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading :: UNRELATED :: does not build the failed-rules match
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.build_failed_match :: rs-3f7667d0d1 :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.judge_call :: RELATED :: callers' side, which use it when the rules fail
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.build_failed_match :: rs-3f7667d0d1 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_guarded :: UNRELATED :: does not build the failed-rules match
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.build_failed_match :: rs-3f7667d0d1 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_call_table :: UNRELATED :: does not build the failed-rules match
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.build_failed_match :: rs-3f7667d0d1 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.quick_smoke_test :: UNRELATED :: does not build the failed-rules match
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.build_failed_match :: rs-3f7667d0d1 :: unified-headless-wrapper-builder:uhw_kernel.manifest.find_fallback_pool_fault :: UNRELATED :: does not build the failed-rules match
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.build_failed_match :: rs-3f7667d0d1 :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_broadcast_acknowledger :: UNRELATED :: does not build the failed-rules match
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.build_failed_match :: rs-3f7667d0d1 :: unified-headless-wrapper-builder:uhw_kernel.log.segment_reader.read_records_newest_first :: UNRELATED :: does not build the failed-rules match
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.build_failed_match :: rs-3f7667d0d1 :: unified-headless-wrapper-builder:uhw_kernel.manifest.validate_manifest :: UNRELATED :: does not build the failed-rules match
RULING unified-headless-wrapper-builder:uhw_kernel.gate_reader.build_failed_match :: DISTINCT it builds the one stand-in match for failed rules under the kernel's own rule name, which no other function does :: reuse-receipt: be8e7f406a30aeaf :: search: rs-3f7667d0d1
REUSE-OUTCOME be8e7f406a30aeaf :: rs-3f7667d0d1 :: WROTE_NEW returns an enforce RuleMatch with the failure's reason :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `gate_reader.build_opaque_act`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.build_opaque_act :: rs-8bb3854ccd :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.Act :: RELATED :: the type it builds
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.build_opaque_act :: rs-8bb3854ccd :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_guarded :: RELATED :: use it when a read fails
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.build_opaque_act :: rs-8bb3854ccd :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.judge_call :: RELATED :: use it when a read fails
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.build_opaque_act :: rs-8bb3854ccd :: unified-headless-wrapper-builder:uhw_kernel.launch.LaunchRefused.__init__ :: UNRELATED :: does not build an opaque act
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.build_opaque_act :: rs-8bb3854ccd :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.prepare_service :: UNRELATED :: does not build an opaque act
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.build_opaque_act :: rs-8bb3854ccd :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.read_evidence :: UNRELATED :: does not build an opaque act
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.build_opaque_act :: rs-8bb3854ccd :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.run :: UNRELATED :: does not build an opaque act
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.build_opaque_act :: rs-8bb3854ccd :: unified-headless-wrapper-builder:uhw_kernel.vetting_trial.build_run_directory :: UNRELATED :: does not build an opaque act
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.build_opaque_act :: rs-8bb3854ccd :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.__init__ :: UNRELATED :: does not build an opaque act
RULING unified-headless-wrapper-builder:uhw_kernel.gate_reader.build_opaque_act :: DISTINCT it builds the one act that stands for a line the reader could not read, which no other function does :: reuse-receipt: 9869ccdc7028c335 :: search: rs-8bb3854ccd
REUSE-OUTCOME 9869ccdc7028c335 :: rs-8bb3854ccd :: WROTE_NEW returns an Act with no words and a non-empty reason :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `gate_reader.build_persona_bounds`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.build_persona_bounds :: rs-7f3a3676bb :: unified-headless-wrapper-builder:uhw_kernel.rendered_places.list_rendered_places :: RELATED :: Supplies the places it puts in the bounds.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.build_persona_bounds :: rs-7f3a3676bb :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.PersonaBounds :: RELATED :: the type it builds
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.build_persona_bounds :: rs-7f3a3676bb :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.build_bounds :: RELATED :: its caller
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.build_persona_bounds :: rs-7f3a3676bb :: unified-headless-wrapper-builder:uhw_kernel.file_reading.read_text_file :: RELATED :: readers it uses or that resolve the key file
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.build_persona_bounds :: rs-7f3a3676bb :: unified-headless-wrapper-builder:uhw_kernel.lupin_connection.read_key_file_path :: RELATED :: readers it uses or that resolve the key file
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.build_persona_bounds :: rs-7f3a3676bb :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.find_main_checkout_of :: UNRELATED :: does not build a persona's bounds
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.build_persona_bounds :: rs-7f3a3676bb :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.list_contract_differences :: UNRELATED :: does not build a persona's bounds
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.build_persona_bounds :: rs-7f3a3676bb :: unified-headless-wrapper-builder:uhw_kernel.__main__.load_trust_gate :: UNRELATED :: does not build a persona's bounds
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.build_persona_bounds :: rs-7f3a3676bb :: unified-headless-wrapper-builder:uhw_kernel.worktree.create_worktree :: UNRELATED :: does not build a persona's bounds
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.build_persona_bounds :: rs-7f3a3676bb :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.record_process :: UNRELATED :: does not build a persona's bounds
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.build_persona_bounds :: rs-7f3a3676bb :: unified-headless-wrapper-builder:uhw_kernel.api.KernelServices :: UNRELATED :: does not build a persona's bounds
RULING unified-headless-wrapper-builder:uhw_kernel.gate_reader.build_persona_bounds :: DISTINCT it assembles what the trust gate is told of a persona with lazy process and branch lookups, which no other function does :: reuse-receipt: e3f60f7d9318ed3d :: search: rs-7f3a3676bb
REUSE-OUTCOME e3f60f7d9318ed3d :: rs-7f3a3676bb :: WROTE_NEW returns a PersonaBounds that reads no file until asked :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `gate_reader.call_rules`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.call_rules :: rs-0e6f95225a :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.call_guarded_rules :: RELATED :: holds the guard this function calls
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.call_rules :: rs-0e6f95225a :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.GuardPool.run_call :: RELATED :: the pool under that guard
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.call_rules :: rs-0e6f95225a :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.GuardPool :: RELATED :: the pool under that guard
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.call_rules :: rs-0e6f95225a :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading :: UNRELATED :: does not call match_acts under the guard
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.call_rules :: rs-0e6f95225a :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_on_loop :: UNRELATED :: does not call match_acts under the guard
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.call_rules :: rs-0e6f95225a :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.build_failed_match :: RELATED :: the fallback when rules fail
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.call_rules :: rs-0e6f95225a :: unified-headless-wrapper-builder:uhw_kernel.job_table.run_on_loop :: UNRELATED :: does not call match_acts under the guard
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.call_rules :: rs-0e6f95225a :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.judge_call :: UNRELATED :: does not call match_acts under the guard
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.call_rules :: rs-0e6f95225a :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.__init__ :: UNRELATED :: does not call match_acts under the guard
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.call_rules :: rs-0e6f95225a :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.await_answer :: UNRELATED :: does not call match_acts under the guard
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.call_rules :: rs-0e6f95225a :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.judge_file_call :: UNRELATED :: does not call match_acts under the guard
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.call_rules :: rs-0e6f95225a :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_guarded :: UNRELATED :: does not call match_acts under the guard
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.call_rules :: rs-0e6f95225a :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_gate_wiring :: UNRELATED :: does not call match_acts under the guard
RULING unified-headless-wrapper-builder:uhw_kernel.gate_reader.call_rules :: DISTINCT it binds the trust gate's match_acts to one call's acts and bounds on the guarded path, which call_guarded_rules takes as a function :: reuse-receipt: 68d33255865ce35d :: search: rs-0e6f95225a
REUSE-OUTCOME 68d33255865ce35d :: rs-0e6f95225a :: WROTE_NEW awaits call_guarded_rules with the bound call :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `gate_reader.choose_readers`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.choose_readers :: rs-3a159e17f3 :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.__init__ :: RELATED :: its callers
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.choose_readers :: rs-3a159e17f3 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_gate_wiring :: RELATED :: its callers
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.choose_readers :: rs-3a159e17f3 :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading :: UNRELATED :: does not choose the gate's readers
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.choose_readers :: rs-3a159e17f3 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.get_setting_in_force :: UNRELATED :: does not choose the gate's readers
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.choose_readers :: rs-3a159e17f3 :: unified-headless-wrapper-builder:uhw_kernel.gate.find_match :: UNRELATED :: does not choose the gate's readers
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.choose_readers :: rs-3a159e17f3 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.check_word :: RELATED :: checks a setting's word without mapping it to a pair
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.choose_readers :: rs-3a159e17f3 :: unified-headless-wrapper-builder:uhw_kernel.manifest.read_persona_setting :: UNRELATED :: does not choose the gate's readers
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.choose_readers :: rs-3a159e17f3 :: unified-headless-wrapper-builder:uhw_kernel.__main__.resolve_documents_at_start :: UNRELATED :: does not choose the gate's readers
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.choose_readers :: rs-3a159e17f3 :: unified-headless-wrapper-builder:uhw_kernel.persona_name.get_display_name :: UNRELATED :: does not choose the gate's readers
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.choose_readers :: rs-3a159e17f3 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.watch_turn :: UNRELATED :: does not choose the gate's readers
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.choose_readers :: rs-3a159e17f3 :: unified-headless-wrapper-builder:uhw_kernel.card_post.read_owner_address :: UNRELATED :: does not choose the gate's readers
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.choose_readers :: rs-3a159e17f3 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.load_memory :: UNRELATED :: does not choose the gate's readers
RULING unified-headless-wrapper-builder:uhw_kernel.gate_reader.choose_readers :: DISTINCT it maps the reader setting to the deciding reader and witness and refuses another value :: reuse-receipt: 0cd536a2151e5a2e :: search: rs-3a159e17f3
REUSE-OUTCOME 0cd536a2151e5a2e :: rs-3a159e17f3 :: WROTE_NEW returns the pair from READER_MODES :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `gate_reader.copy_matches`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.copy_matches :: rs-0956244631 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.is_ask_without_key :: RELATED :: parts it uses
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.copy_matches :: rs-0956244631 :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading :: UNRELATED :: does not check and copy rule matches
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.copy_matches :: rs-0956244631 :: unified-headless-wrapper-builder:uhw_kernel.vetting_trial.find_gate_asks :: UNRELATED :: does not check and copy rule matches
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.copy_matches :: rs-0956244631 :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.judge_call :: UNRELATED :: does not check and copy rule matches
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.copy_matches :: rs-0956244631 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.RuleMatch :: RELATED :: parts it uses
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.copy_matches :: rs-0956244631 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.call_rules :: RELATED :: its caller
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.copy_matches :: rs-0956244631 :: unified-headless-wrapper-builder:uhw_kernel.gate.find_match :: UNRELATED :: does not check and copy rule matches
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.copy_matches :: rs-0956244631 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not check and copy rule matches
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.copy_matches :: rs-0956244631 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.load_context_windows :: UNRELATED :: does not check and copy rule matches
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.copy_matches :: rs-0956244631 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.resolve_requests :: UNRELATED :: does not check and copy rule matches
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.copy_matches :: rs-0956244631 :: unified-headless-wrapper-builder:uhw_kernel.lupin_sender.send_request :: UNRELATED :: does not check and copy rule matches
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.copy_matches :: rs-0956244631 :: unified-headless-wrapper-builder:uhw_kernel.reported_model.compare_with_request :: UNRELATED :: does not check and copy rule matches
RULING unified-headless-wrapper-builder:uhw_kernel.gate_reader.copy_matches :: DISTINCT it applies the keyless-ask and mode checks to the trust gate's matches on top of the record copy, which copy_records does not :: reuse-receipt: bd0f24695efe2bdd :: search: rs-0956244631
REUSE-OUTCOME bd0f24695efe2bdd :: rs-0956244631 :: WROTE_NEW returns the copied matches, the keyless fault match, or None :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `gate_reader.copy_record`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.copy_record :: rs-dac87fed00 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.copy_records :: RELATED :: applies it to a list
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.copy_record :: rs-dac87fed00 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.list_record_differences :: RELATED :: compares a document's fields with the records, not an instance
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.copy_record :: rs-dac87fed00 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager.exists :: UNRELATED :: does not copy a record
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.copy_record :: rs-dac87fed00 :: unified-headless-wrapper-builder:uhw_kernel.config.utility_stand_in.get_project_root :: UNRELATED :: does not copy a record
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.copy_record :: rs-dac87fed00 :: unified-headless-wrapper-builder:uhw_kernel.control_api.build_error_response :: UNRELATED :: does not copy a record
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.copy_record :: rs-dac87fed00 :: unified-headless-wrapper-builder:uhw_kernel.engine_account.name_clock :: UNRELATED :: does not copy a record
RULING unified-headless-wrapper-builder:uhw_kernel.gate_reader.copy_record :: DISTINCT it copies one foreign dataclass into a kernel record only when field names and types agree, which no other function does :: reuse-receipt: 47f22a692d7b8409 :: search: rs-dac87fed00
REUSE-OUTCOME 47f22a692d7b8409 :: rs-dac87fed00 :: WROTE_NEW returns the kernel record or None :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `gate_reader.copy_records`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.copy_records :: rs-d76251c341 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.copy_record :: RELATED :: it calls this for each item
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.copy_records :: rs-d76251c341 :: unified-headless-wrapper-builder:uhw_kernel.config.utility_stand_in.get_project_root :: UNRELATED :: does not copy a list of records
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.copy_records :: rs-d76251c341 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.singleton :: UNRELATED :: does not copy a list of records
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.copy_records :: rs-d76251c341 :: unified-headless-wrapper-builder:uhw_kernel.session.SessionCollaborators :: UNRELATED :: does not copy a list of records
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.copy_records :: rs-d76251c341 :: unified-headless-wrapper-builder:uhw_kernel.__main__.run_service :: UNRELATED :: does not copy a list of records
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.copy_records :: rs-d76251c341 :: unified-headless-wrapper-builder:uhw_kernel.api.KernelServices :: UNRELATED :: does not copy a list of records
RULING unified-headless-wrapper-builder:uhw_kernel.gate_reader.copy_records :: DISTINCT it is copy_record over a list, all or nothing, and the matches and acts copies both call it :: reuse-receipt: 320ceef773919bad :: search: rs-d76251c341
REUSE-OUTCOME 320ceef773919bad :: rs-d76251c341 :: WROTE_NEW returns the copies or None :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `gate_reader.find_witness_difference`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.find_witness_difference :: rs-daf26ae17a :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.run_witness :: RELATED :: the witness run that calls it and makes the verdicts
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.find_witness_difference :: rs-daf26ae17a :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading :: UNRELATED :: does not compare two verdicts
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.find_witness_difference :: rs-daf26ae17a :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.find_witness_verdict :: RELATED :: the witness run that calls it and makes the verdicts
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.find_witness_difference :: rs-daf26ae17a :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.__init__ :: UNRELATED :: does not compare two verdicts
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.find_witness_difference :: rs-daf26ae17a :: unified-headless-wrapper-builder:uhw_kernel.gate.Decision :: UNRELATED :: does not compare two verdicts
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.find_witness_difference :: rs-daf26ae17a :: unified-headless-wrapper-builder:uhw_kernel.gate.Rule :: UNRELATED :: does not compare two verdicts
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.find_witness_difference :: rs-daf26ae17a :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.list_contract_differences :: UNRELATED :: does not compare two verdicts
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.find_witness_difference :: rs-daf26ae17a :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.list_record_differences :: RELATED :: list differences between a document and the code, not between two verdicts
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.find_witness_difference :: rs-daf26ae17a :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.list_setting_differences :: RELATED :: list differences between a document and the code, not between two verdicts
RULING unified-headless-wrapper-builder:uhw_kernel.gate_reader.find_witness_difference :: DISTINCT it compares the two readers' rule and mode pairs, which no other function does :: reuse-receipt: db8bc1e57650a9b0 :: search: rs-daf26ae17a
REUSE-OUTCOME db8bc1e57650a9b0 :: rs-daf26ae17a :: WROTE_NEW returns both as tuples when they differ, else None :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `gate_reader.is_ask_without_key`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.is_ask_without_key :: rs-3442395d15 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.RuleMatch :: RELATED :: the kernel's type, whose fields this cannot assume on the foreign item
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.is_ask_without_key :: rs-3442395d15 :: unified-headless-wrapper-builder:uhw_kernel.gate.Rule :: UNRELATED :: does not test an ask for its key
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.is_ask_without_key :: rs-3442395d15 :: unified-headless-wrapper-builder:uhw_kernel.gate.find_match :: UNRELATED :: does not test an ask for its key
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.is_ask_without_key :: rs-3442395d15 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_match_rule :: UNRELATED :: does not test an ask for its key
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.is_ask_without_key :: rs-3442395d15 :: unified-headless-wrapper-builder:uhw_kernel.vetting_trial.find_gate_asks :: UNRELATED :: does not test an ask for its key
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.is_ask_without_key :: rs-3442395d15 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.copy_matches :: RELATED :: its caller
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.is_ask_without_key :: rs-3442395d15 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_history_key :: UNRELATED :: does not test an ask for its key
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.is_ask_without_key :: rs-3442395d15 :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading :: UNRELATED :: does not test an ask for its key
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.is_ask_without_key :: rs-3442395d15 :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.judge_call :: UNRELATED :: does not test an ask for its key
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.is_ask_without_key :: rs-3442395d15 :: unified-headless-wrapper-builder:uhw_kernel.gate.Decision :: UNRELATED :: does not test an ask for its key
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.is_ask_without_key :: rs-3442395d15 :: unified-headless-wrapper-builder:uhw_kernel.control_api.create_application :: UNRELATED :: does not test an ask for its key
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.is_ask_without_key :: rs-3442395d15 :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_message_from_frame :: UNRELATED :: does not test an ask for its key
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.is_ask_without_key :: rs-3442395d15 :: unified-headless-wrapper-builder:uhw_kernel.engine_account.parse_model_list :: UNRELATED :: does not test an ask for its key
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.is_ask_without_key :: rs-3442395d15 :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_broadcast_from_frame :: UNRELATED :: does not test an ask for its key
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.is_ask_without_key :: rs-3442395d15 :: unified-headless-wrapper-builder:uhw_kernel.socket_admission.takes_live_answer :: UNRELATED :: does not test an ask for its key
RULING unified-headless-wrapper-builder:uhw_kernel.gate_reader.is_ask_without_key :: DISTINCT it inspects another package's match for an ask without a usable key, which no other function does :: reuse-receipt: ef624a447a674c2d :: search: rs-3442395d15
REUSE-OUTCOME ef624a447a674c2d :: rs-3442395d15 :: WROTE_NEW returns True for an ask whose key is not a non-empty tuple :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `gate_reader.join_matches`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.join_matches :: rs-6d81860107 :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.judge_call :: RELATED :: its callers
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.join_matches :: rs-6d81860107 :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.judge_file_call :: RELATED :: its callers
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.join_matches :: rs-6d81860107 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_call_table :: UNRELATED :: does not join matches across lines
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.join_matches :: rs-6d81860107 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_splainer.find_unexplained_settings :: UNRELATED :: does not join matches across lines
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.join_matches :: rs-6d81860107 :: unified-headless-wrapper-builder:uhw_kernel.credential_invariants.check_sign_in :: UNRELATED :: does not join matches across lines
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.join_matches :: rs-6d81860107 :: unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.__init__ :: UNRELATED :: does not join matches across lines
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.join_matches :: rs-6d81860107 :: unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.list_due_jobs :: UNRELATED :: does not join matches across lines
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.join_matches :: rs-6d81860107 :: unified-headless-wrapper-builder:uhw_kernel.vetting_trial.build_tool_notes :: UNRELATED :: does not join matches across lines
RULING unified-headless-wrapper-builder:uhw_kernel.gate_reader.join_matches :: DISTINCT it merges the matches of several lines keeping each rule's first, which no other function does :: reuse-receipt: f306146330274511 :: search: rs-6d81860107
REUSE-OUTCOME f306146330274511 :: rs-6d81860107 :: WROTE_NEW returns one list ordered by line then match :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `gate_reader.list_contract_differences`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.list_contract_differences :: rs-edee382334 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.list_setting_differences :: RELATED :: it calls both
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.list_contract_differences :: rs-edee382334 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.list_record_differences :: RELATED :: it calls both
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.list_contract_differences :: rs-edee382334 :: unified-headless-wrapper-builder:uhw_kernel.manifest.check_text_field :: UNRELATED :: does not compare the reader contract
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.list_contract_differences :: rs-edee382334 :: unified-headless-wrapper-builder:uhw_kernel.settings_digest.find_changed_names :: UNRELATED :: does not compare the reader contract
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.list_contract_differences :: rs-edee382334 :: unified-headless-wrapper-builder:uhw_kernel.api.find_removed_contract_items :: RELATED :: compares two API specifications, another pair
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.list_contract_differences :: rs-edee382334 :: unified-headless-wrapper-builder:uhw_kernel.__main__.load_trust_gate :: UNRELATED :: does not compare the reader contract
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.list_contract_differences :: rs-edee382334 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager.__init__ :: UNRELATED :: does not compare the reader contract
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.list_contract_differences :: rs-edee382334 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.quick_smoke_test :: UNRELATED :: does not compare the reader contract
RULING unified-headless-wrapper-builder:uhw_kernel.gate_reader.list_contract_differences :: DISTINCT it compares the whole contract file with the kernel and calls the record and setting comparisons :: reuse-receipt: 820abfa74008d97a :: search: rs-edee382334
REUSE-OUTCOME 820abfa74008d97a :: rs-edee382334 :: WROTE_NEW returns every difference as words :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `gate_reader.list_record_differences`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.list_record_differences :: rs-1f6c940aa4 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.list_contract_differences :: RELATED :: its caller
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.list_record_differences :: rs-1f6c940aa4 :: unified-headless-wrapper-builder:uhw_kernel.api.find_removed_contract_items :: RELATED :: compare other parts of other documents
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.list_record_differences :: rs-1f6c940aa4 :: unified-headless-wrapper-builder:uhw_kernel.settings_digest.find_changed_names :: UNRELATED :: does not compare records with the contract
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.list_record_differences :: rs-1f6c940aa4 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_type_word :: RELATED :: words a type for the comparison
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.list_record_differences :: rs-1f6c940aa4 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager.init :: UNRELATED :: does not compare records with the contract
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.list_record_differences :: rs-1f6c940aa4 :: unified-headless-wrapper-builder:uhw_kernel.control_api.create_application :: UNRELATED :: does not compare records with the contract
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.list_record_differences :: rs-1f6c940aa4 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.list_setting_differences :: RELATED :: compare other parts of other documents
RULING unified-headless-wrapper-builder:uhw_kernel.gate_reader.list_record_differences :: DISTINCT it compares the record dataclasses with the contract's field lists and types, which no other function does :: reuse-receipt: 09c2905d95540d5b :: search: rs-1f6c940aa4
REUSE-OUTCOME 09c2905d95540d5b :: rs-1f6c940aa4 :: WROTE_NEW returns the differing field and type names :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `gate_reader.list_setting_differences`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.list_setting_differences :: rs-ad6d330b8b :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.list_contract_differences :: RELATED :: its caller
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.list_setting_differences :: rs-ad6d330b8b :: unified-headless-wrapper-builder:uhw_kernel.settings_digest.find_changed_names :: RELATED :: compares two settings readings, not the contract
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.list_setting_differences :: rs-ad6d330b8b :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_reread.AdmissionConfigurationReader._read_pairs :: UNRELATED :: does not compare settings with the contract
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.list_setting_differences :: rs-ad6d330b8b :: unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.parse_word :: UNRELATED :: does not compare settings with the contract
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.list_setting_differences :: rs-ad6d330b8b :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.check_word :: UNRELATED :: does not compare settings with the contract
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.list_setting_differences :: rs-ad6d330b8b :: unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.parse_switch :: UNRELATED :: does not compare settings with the contract
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.list_setting_differences :: rs-ad6d330b8b :: unified-headless-wrapper-builder:uhw_kernel.settings_digest.build_canonical_text :: UNRELATED :: does not compare settings with the contract
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.list_setting_differences :: rs-ad6d330b8b :: unified-headless-wrapper-builder:uhw_kernel.manifest.check_text_field :: UNRELATED :: does not compare settings with the contract
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.list_setting_differences :: rs-ad6d330b8b :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager.__init__ :: UNRELATED :: does not compare settings with the contract
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.list_setting_differences :: rs-ad6d330b8b :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager.init :: UNRELATED :: does not compare settings with the contract
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.list_setting_differences :: rs-ad6d330b8b :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager._load_splainer_definitions :: UNRELATED :: does not compare settings with the contract
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.list_setting_differences :: rs-ad6d330b8b :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_reread.load_admission_settings :: UNRELATED :: does not compare settings with the contract
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.list_setting_differences :: rs-ad6d330b8b :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_reread.AdmissionConfigurationReader.get_current :: UNRELATED :: does not compare settings with the contract
RULING unified-headless-wrapper-builder:uhw_kernel.gate_reader.list_setting_differences :: DISTINCT it compares the kernel's three reader settings and their modes with the contract file, which no other function does :: reuse-receipt: f3e51db1beb09056 :: search: rs-ad6d330b8b
REUSE-OUTCOME f3e51db1beb09056 :: rs-ad6d330b8b :: WROTE_NEW returns the differing values, defaults and modes :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `gate_reader.list_text_programs`

Repeated by the author (Tiberius) after the tidy of the repeated functions, worktree on `361b134`. Rulings rest on the source.

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.list_text_programs :: rs-a3e07c6a36 :: unified-headless-wrapper-builder:uhw_kernel.command_parts.list_program_words :: RELATED :: it calls this and drops the arguments
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.list_text_programs :: rs-a3e07c6a36 :: unified-headless-wrapper-builder:uhw_kernel.command_parts.list_programs :: RELATED :: splits a whole line into judged parts first; this takes one text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.list_text_programs :: rs-a3e07c6a36 :: unified-headless-wrapper-builder:uhw_kernel.command_parts.list_judged_parts :: UNRELATED :: does not list a text's programs
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.list_text_programs :: rs-a3e07c6a36 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_strings :: RELATED :: a caller
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.list_text_programs :: rs-a3e07c6a36 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_command_parts :: UNRELATED :: does not list a text's programs
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.list_text_programs :: rs-a3e07c6a36 :: unified-headless-wrapper-builder:uhw_kernel.command_parts.split_outside_quotes :: UNRELATED :: does not list a text's programs
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.list_text_programs :: rs-a3e07c6a36 :: unified-headless-wrapper-builder:uhw_kernel.command_parts.split_words :: UNRELATED :: does not list a text's programs
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.list_text_programs :: rs-a3e07c6a36 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_acts :: UNRELATED :: does not list a text's programs
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.list_text_programs :: rs-a3e07c6a36 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_command_texts :: UNRELATED :: does not list a text's programs
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.list_text_programs :: rs-a3e07c6a36 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_judged_shapes :: UNRELATED :: does not list a text's programs
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.list_text_programs :: rs-a3e07c6a36 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_kill_key :: RELATED :: a caller
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.list_text_programs :: rs-a3e07c6a36 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_database_command :: RELATED :: a caller
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.list_text_programs :: rs-a3e07c6a36 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_liveness :: RELATED :: a caller
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.list_text_programs :: rs-a3e07c6a36 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.Act :: UNRELATED :: does not list a text's programs
RULING unified-headless-wrapper-builder:uhw_kernel.gate_reader.list_text_programs :: DISTINCT it lists the program names of one judged text from list_program_words, the one source, without splitting a line into parts :: reuse-receipt: 82dadc881dd9ae3e :: search: rs-a3e07c6a36
REUSE-OUTCOME 82dadc881dd9ae3e :: rs-a3e07c6a36 :: WROTE_NEW returns the names only, and its docstring states the prefix-word reading :: 52f760d1-d23f-488c-adfb-fad4efe30895#diff
```

## `gate_reader.read_acts`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_acts :: rs-5d9385895a :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_guarded :: RELATED :: call or load the reader in force
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_acts :: rs-5d9385895a :: unified-headless-wrapper-builder:uhw_kernel.command_parts.split_outside_quotes :: UNRELATED :: does not offer the contract's read function
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_acts :: rs-5d9385895a :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.__init__ :: UNRELATED :: does not offer the contract's read function
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_acts :: rs-5d9385895a :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_strings :: RELATED :: the reader that does the work
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_acts :: rs-5d9385895a :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_gate_call :: UNRELATED :: does not offer the contract's read function
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_acts :: rs-5d9385895a :: unified-headless-wrapper-builder:uhw_kernel.__main__.load_trust_gate :: RELATED :: call or load the reader in force
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_acts :: rs-5d9385895a :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading :: UNRELATED :: does not offer the contract's read function
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_acts :: rs-5d9385895a :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_shape_acts :: UNRELATED :: does not offer the contract's read function
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_acts :: rs-5d9385895a :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.judge_call :: UNRELATED :: does not offer the contract's read function
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_acts :: rs-5d9385895a :: unified-headless-wrapper-builder:uhw_kernel.command_parts.list_judged_parts :: UNRELATED :: does not offer the contract's read function
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_acts :: rs-5d9385895a :: unified-headless-wrapper-builder:uhw_kernel.api.collect_contract_items :: UNRELATED :: does not offer the contract's read function
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_acts :: rs-5d9385895a :: unified-headless-wrapper-builder:uhw_kernel.engines.jetski_family.build_interrupt_frame :: UNRELATED :: does not offer the contract's read function
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_acts :: rs-5d9385895a :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_services :: UNRELATED :: does not offer the contract's read function
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_acts :: rs-5d9385895a :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.__init__ :: UNRELATED :: does not offer the contract's read function
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_acts :: rs-5d9385895a :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_wake_lock :: UNRELATED :: does not offer the contract's read function
RULING unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_acts :: DISTINCT it is the contract's read_acts entry, kept under the contract's name and signature, though its body only calls read_strings :: reuse-receipt: 3d40210d79f84d21 :: search: rs-5d9385895a
REUSE-OUTCOME 3d40210d79f84d21 :: rs-5d9385895a :: WROTE_NEW offers the string reader as the contract's function :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `gate_reader.read_guarded`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_guarded :: rs-a61547a7a4 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.build_opaque_act :: RELATED :: parts it uses
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_guarded :: rs-a61547a7a4 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_acts :: UNRELATED :: does not guard the reader
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_guarded :: rs-a61547a7a4 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.GuardPool.run_call :: RELATED :: parts it uses
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_guarded :: rs-a61547a7a4 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.build_failed_match :: UNRELATED :: does not guard the reader
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_guarded :: rs-a61547a7a4 :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.judge_call :: UNRELATED :: does not guard the reader
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_guarded :: rs-a61547a7a4 :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading :: UNRELATED :: does not guard the reader
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_guarded :: rs-a61547a7a4 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.GuardPool :: UNRELATED :: does not guard the reader
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_guarded :: rs-a61547a7a4 :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.__init__ :: UNRELATED :: does not guard the reader
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_guarded :: rs-a61547a7a4 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.call_guarded_rules :: RELATED :: the like guard for the rules, with another fallback
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_guarded :: rs-a61547a7a4 :: unified-headless-wrapper-builder:uhw_kernel.manifest.validate_manifest :: UNRELATED :: does not guard the reader
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_guarded :: rs-a61547a7a4 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.call_rules :: RELATED :: the like guard for the rules, with another fallback
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_guarded :: rs-a61547a7a4 :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.judge_file_call :: UNRELATED :: does not guard the reader
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_guarded :: rs-a61547a7a4 :: unified-headless-wrapper-builder:uhw_kernel.manifest.find_fallback_pool_fault :: UNRELATED :: does not guard the reader
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_guarded :: rs-a61547a7a4 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.main :: UNRELATED :: does not guard the reader
RULING unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_guarded :: DISTINCT it guards the deciding reader and turns each failure into one opaque act, which no other function does :: reuse-receipt: cf0bf5009d1ed1aa :: search: rs-a61547a7a4
REUSE-OUTCOME cf0bf5009d1ed1aa :: rs-a61547a7a4 :: WROTE_NEW returns the acts or the opaque act naming the failure :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `gate_reader.read_strings`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_strings :: rs-ac0fc58461 :: unified-headless-wrapper-builder:uhw_kernel.command_parts.list_judged_parts :: RELATED :: parts it uses
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_strings :: rs-ac0fc58461 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_acts :: RELATED :: offers this under the contract's name
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_strings :: rs-ac0fc58461 :: unified-headless-wrapper-builder:uhw_kernel.command_parts.split_outside_quotes :: UNRELATED :: does not read a line into acts with the string reader
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_strings :: rs-ac0fc58461 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_guarded :: RELATED :: runs it under the guard
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_strings :: rs-ac0fc58461 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_command_parts :: UNRELATED :: does not read a line into acts with the string reader
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_strings :: rs-ac0fc58461 :: unified-headless-wrapper-builder:uhw_kernel.credential_rules.split_command :: UNRELATED :: does not read a line into acts with the string reader
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_strings :: rs-ac0fc58461 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_command_texts :: UNRELATED :: does not read a line into acts with the string reader
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_strings :: rs-ac0fc58461 :: unified-headless-wrapper-builder:uhw_kernel.command_parts.list_program_words :: UNRELATED :: does not read a line into acts with the string reader
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_strings :: rs-ac0fc58461 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_shape_acts :: UNRELATED :: does not read a line into acts with the string reader
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_strings :: rs-ac0fc58461 :: unified-headless-wrapper-builder:uhw_kernel.command_parts.split_words :: RELATED :: parts it uses
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_strings :: rs-ac0fc58461 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.Act :: UNRELATED :: does not read a line into acts with the string reader
RULING unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_strings :: DISTINCT it builds one act for each judged part with the kernel's own string reading, which no other function does :: reuse-receipt: 9319ea8cbcb96304 :: search: rs-ac0fc58461
REUSE-OUTCOME 9319ea8cbcb96304 :: rs-ac0fc58461 :: WROTE_NEW composes list_judged_parts, split_words and list_text_programs into acts :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `gate_reader.read_text_file`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_text_file :: rs-2c44baa38b :: unified-headless-wrapper-builder:uhw_kernel.file_reading.read_text_file :: RELATED :: the same read with the other error contract and the default encoding
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_text_file :: rs-2c44baa38b :: unified-headless-wrapper-builder:uhw_kernel.rendered_places.read_plain_text :: RELATED :: reads a regular file inside an open directory without following links
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_text_file :: rs-2c44baa38b :: unified-headless-wrapper-builder:uhw_kernel.capacity.CgroupReader.__init__ :: UNRELATED :: does not read a file and raise on failure
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_text_file :: rs-2c44baa38b :: unified-headless-wrapper-builder:uhw_kernel.capacity.CgroupReader :: UNRELATED :: does not read a file and raise on failure
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_text_file :: rs-2c44baa38b :: unified-headless-wrapper-builder:uhw_kernel.file_reading.read_json_object :: UNRELATED :: does not read a file and raise on failure
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_text_file :: rs-2c44baa38b :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_kept_lines :: UNRELATED :: does not read a file and raise on failure
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_text_file :: rs-2c44baa38b :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.read_boot_id :: UNRELATED :: does not read a file and raise on failure
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_text_file :: rs-2c44baa38b :: unified-headless-wrapper-builder:uhw_kernel.vetting.read_vetted_engines :: UNRELATED :: does not read a file and raise on failure
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_text_file :: rs-2c44baa38b :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager._load_key_value_pairs_from_file :: UNRELATED :: does not read a file and raise on failure
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_text_file :: rs-2c44baa38b :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.build_persona_bounds :: RELATED :: takes it as its reader
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_text_file :: rs-2c44baa38b :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager.__init__ :: UNRELATED :: does not read a file and raise on failure
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_text_file :: rs-2c44baa38b :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.quick_smoke_test :: UNRELATED :: does not read a file and raise on failure
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_text_file :: rs-2c44baa38b :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_broadcast_acknowledger :: UNRELATED :: does not read a file and raise on failure
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_text_file :: rs-2c44baa38b :: unified-headless-wrapper-builder:uhw_kernel.log.segment_reader.read_records_newest_first :: UNRELATED :: does not read a file and raise on failure
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_text_file :: rs-2c44baa38b :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager.print_configuration_to_stdout :: UNRELATED :: does not read a file and raise on failure
RULING unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_text_file :: DISTINCT it lets a read error raise so that the persona bounds can name the reason, where file_reading's reader of the same name returns None :: reuse-receipt: 651a12224391a890 :: search: rs-2c44baa38b
REUSE-OUTCOME 651a12224391a890 :: rs-2c44baa38b :: WROTE_NEW returns the utf-8 text or raises OSError :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `gate_reader.read_type_word`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_type_word :: rs-42cb232cb7 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_text_file :: UNRELATED :: does not word a type annotation
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_type_word :: rs-42cb232cb7 :: unified-headless-wrapper-builder:uhw_kernel.file_reading.read_json_object :: UNRELATED :: does not word a type annotation
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_type_word :: rs-42cb232cb7 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager._load_key_value_pairs_from_file :: UNRELATED :: does not word a type annotation
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_type_word :: rs-42cb232cb7 :: unified-headless-wrapper-builder:uhw_kernel.file_reading.read_text_file :: UNRELATED :: does not word a type annotation
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_type_word :: rs-42cb232cb7 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not word a type annotation
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_type_word :: rs-42cb232cb7 :: unified-headless-wrapper-builder:uhw_kernel.control_api.find_version_refusal :: UNRELATED :: does not word a type annotation
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_type_word :: rs-42cb232cb7 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.list_record_differences :: RELATED :: its caller
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_type_word :: rs-42cb232cb7 :: unified-headless-wrapper-builder:uhw_kernel.engines.jetski_family.parse_frame :: UNRELATED :: does not word a type annotation
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_type_word :: rs-42cb232cb7 :: unified-headless-wrapper-builder:uhw_kernel.registry.classify_refusal :: UNRELATED :: does not word a type annotation
RULING unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_type_word :: DISTINCT it words a field annotation in the contract file's vocabulary, which no other function does :: reuse-receipt: 93b61e7cefb0ceab :: search: rs-42cb232cb7
REUSE-OUTCOME 93b61e7cefb0ceab :: rs-42cb232cb7 :: WROTE_NEW returns the word from TYPE_WORDS or None :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```
