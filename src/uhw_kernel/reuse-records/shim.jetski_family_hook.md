# Reuse records of the older functions of `shim.jetski_family_hook`

Reviewer: Tiffany. Head read: `15ae6d7`. Rulings rest on the source; no capability page was read.

## `shim.jetski_family_hook.answer_self_test`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.answer_self_test :: rs-63ef3f52a3 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.main :: RELATED :: Prints it.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.answer_self_test :: rs-63ef3f52a3 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.find_shim_refusal :: UNRELATED :: Launch checks, requests and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.answer_self_test :: rs-63ef3f52a3 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.run :: UNRELATED :: Launch checks, requests and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.answer_self_test :: rs-63ef3f52a3 :: unified-headless-wrapper-builder:uhw_kernel.cli.call_kernel :: UNRELATED :: Launch checks, requests and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.answer_self_test :: rs-63ef3f52a3 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.is_self_test_answer :: RELATED :: Judges whether a run printed it.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.answer_self_test :: rs-63ef3f52a3 :: unified-headless-wrapper-builder:uhw_kernel.restart_guard.list_holds :: UNRELATED :: Launch checks, requests and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.answer_self_test :: rs-63ef3f52a3 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.refuse_broken_shim :: UNRELATED :: Launch checks, requests and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.answer_self_test :: rs-63ef3f52a3 :: unified-headless-wrapper-builder:uhw_kernel.lupin_listener.BaseWebSocketListener._connect_and_listen :: UNRELATED :: Launch checks, requests and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.answer_self_test :: rs-63ef3f52a3 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: Launch checks, requests and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.answer_self_test :: rs-63ef3f52a3 :: unified-headless-wrapper-builder:uhw_kernel.control_api.create_application :: UNRELATED :: Launch checks, requests and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.answer_self_test :: rs-63ef3f52a3 :: unified-headless-wrapper-builder:uhw_kernel.builtin_tools.compare_vetting_reply :: UNRELATED :: Launch checks, requests and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.answer_self_test :: rs-63ef3f52a3 :: unified-headless-wrapper-builder:uhw_kernel.lupin_client.read_approver_accounts :: UNRELATED :: Launch checks, requests and wiring.
RULING unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.answer_self_test :: DISTINCT It returns the JSON text of the self-test answer. :: reuse-receipt: 9a3e32795f37fb07 :: search: rs-63ef3f52a3
REUSE-OUTCOME 9a3e32795f37fb07 :: rs-63ef3f52a3 :: WROTE_NEW the shim's self-test output :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `shim.jetski_family_hook.await_answer`

The lookup answered `BUDGET_SPENT` and left 50 of 128 entries unchecked.

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.await_answer :: rs-9575ebfc19 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_policy_verdict :: UNRELATED :: Clocks, senders and unrelated polls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.await_answer :: rs-9575ebfc19 :: unified-headless-wrapper-builder:uhw_kernel.persona_host._Clock.monotonic :: UNRELATED :: Clocks, senders and unrelated polls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.await_answer :: rs-9575ebfc19 :: unified-headless-wrapper-builder:uhw_kernel.persona_host._Clock :: UNRELATED :: Clocks, senders and unrelated polls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.await_answer :: rs-9575ebfc19 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.send_over_socket :: UNRELATED :: Clocks, senders and unrelated polls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.await_answer :: rs-9575ebfc19 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.run :: RELATED :: Calls it.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.await_answer :: rs-9575ebfc19 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_unreachable_line :: UNRELATED :: Clocks, senders and unrelated polls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.await_answer :: rs-9575ebfc19 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.classify_attempt :: RELATED :: Sorts each attempt it makes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.await_answer :: rs-9575ebfc19 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_policy :: UNRELATED :: Clocks, senders and unrelated polls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.await_answer :: rs-9575ebfc19 :: unified-headless-wrapper-builder:uhw_kernel.cli.wait_for_job :: UNRELATED :: Clocks, senders and unrelated polls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.await_answer :: rs-9575ebfc19 :: unified-headless-wrapper-builder:uhw_kernel.lupin_client.read_approver_accounts :: UNRELATED :: Clocks, senders and unrelated polls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.await_answer :: rs-9575ebfc19 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: Clocks, senders and unrelated polls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.await_answer :: rs-9575ebfc19 :: unified-headless-wrapper-builder:uhw_kernel.owed_set.read_owed_set :: UNRELATED :: Clocks, senders and unrelated polls.
RULING unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.await_answer :: DISTINCT It retries the gate inside the window and falls back to the policy decision, with its clock and sleep injected. :: reuse-receipt: 5026707b4c03110a :: search: rs-9575ebfc19
REUSE-OUTCOME 5026707b4c03110a :: rs-9575ebfc19 :: WROTE_NEW the shim's wait for a verdict :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `shim.jetski_family_hook.build_client_header`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_client_header :: rs-ab1d3fdddf :: unified-headless-wrapper-builder:uhw_kernel.launch.build_spawn_environment :: UNRELATED :: Environment builders and parsers that write no such header.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_client_header :: rs-ab1d3fdddf :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.parse_whole_number :: UNRELATED :: Environment builders and parsers that write no such header.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_client_header :: rs-ab1d3fdddf :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager.__init__ :: UNRELATED :: Environment builders and parsers that write no such header.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_client_header :: rs-ab1d3fdddf :: unified-headless-wrapper-builder:uhw_kernel.__main__.run_start_checks :: UNRELATED :: Environment builders and parsers that write no such header.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_client_header :: rs-ab1d3fdddf :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.quick_smoke_test :: UNRELATED :: Environment builders and parsers that write no such header.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_client_header :: rs-ab1d3fdddf :: unified-headless-wrapper-builder:uhw_kernel.lifecycle.DescriptorStore.__init__ :: UNRELATED :: Environment builders and parsers that write no such header.
RULING unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_client_header :: DISTINCT It spells the Lupin-Client header of the shim from the build and contract variables. :: reuse-receipt: 4e51ec84927afc00 :: search: rs-ab1d3fdddf
REUSE-OUTCOME 4e51ec84927afc00 :: rs-ab1d3fdddf :: WROTE_NEW the shim's client header :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `shim.jetski_family_hook.build_policy_verdict`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_policy_verdict :: rs-f5d560be10 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_verdict :: RELATED :: Formats the verdict.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_policy_verdict :: rs-f5d560be10 :: unified-headless-wrapper-builder:uhw_kernel.gate.Decision :: UNRELATED :: Gate types, records and decisions of the kernel side.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_policy_verdict :: rs-f5d560be10 :: unified-headless-wrapper-builder:uhw_kernel.kernel_errors.KernelError :: UNRELATED :: Gate types, records and decisions of the kernel side.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_policy_verdict :: rs-f5d560be10 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_unreachable_line :: UNRELATED :: Gate types, records and decisions of the kernel side.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_policy_verdict :: rs-f5d560be10 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_unreachable_decision :: UNRELATED :: Gate types, records and decisions of the kernel side.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_policy_verdict :: rs-f5d560be10 :: unified-headless-wrapper-builder:uhw_kernel.vetting.TrialOutcome :: UNRELATED :: Gate types, records and decisions of the kernel side.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_policy_verdict :: rs-f5d560be10 :: unified-headless-wrapper-builder:uhw_kernel.gate.build_reply :: UNRELATED :: Gate types, records and decisions of the kernel side.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_policy_verdict :: rs-f5d560be10 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_gate_answer :: UNRELATED :: Gate types, records and decisions of the kernel side.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_policy_verdict :: rs-f5d560be10 :: unified-headless-wrapper-builder:uhw_kernel.turn_end.decide_turn_end :: UNRELATED :: Gate types, records and decisions of the kernel side.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_policy_verdict :: rs-f5d560be10 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: Gate types, records and decisions of the kernel side.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_policy_verdict :: rs-f5d560be10 :: unified-headless-wrapper-builder:uhw_kernel.caller_word.find_refused_pair :: UNRELATED :: Gate types, records and decisions of the kernel side.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_policy_verdict :: rs-f5d560be10 :: unified-headless-wrapper-builder:uhw_kernel.__main__.build_gate_allows_record :: UNRELATED :: Gate types, records and decisions of the kernel side.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_policy_verdict :: rs-f5d560be10 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.kill_engine :: UNRELATED :: Gate types, records and decisions of the kernel side.
RULING unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_policy_verdict :: DISTINCT It turns the fallback word into a verdict, allowing only on allow and otherwise denying with the unreachable reason. :: reuse-receipt: a3f3acbb1d9ba34d :: search: rs-f5d560be10
REUSE-OUTCOME a3f3acbb1d9ba34d :: rs-f5d560be10 :: WROTE_NEW the verdict when the kernel gave none :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `shim.jetski_family_hook.build_request`

The lookup answered `BUDGET_SPENT` and left 28 of 128 entries unchecked.

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_request :: rs-88a716adc3 :: unified-headless-wrapper-builder:uhw_kernel.api.GateBody :: RELATED :: The kernel's type for the body it sends.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_request :: rs-88a716adc3 :: unified-headless-wrapper-builder:uhw_kernel.launch.build_spawn_environment :: UNRELATED :: Launch and start work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_request :: rs-88a716adc3 :: unified-headless-wrapper-builder:uhw_kernel.__main__.run_start_checks :: UNRELATED :: Launch and start work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_request :: rs-88a716adc3 :: unified-headless-wrapper-builder:uhw_kernel.__main__.main :: UNRELATED :: Launch and start work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_request :: rs-88a716adc3 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.run :: RELATED :: Calls it.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_request :: rs-88a716adc3 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.find_state_folder :: UNRELATED :: Launch and start work.
RULING unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_request :: DISTINCT It builds the headers and body of the gate request from the payload, environment and kept lines. :: reuse-receipt: 56c5d758c5a16489 :: search: rs-88a716adc3
REUSE-OUTCOME 56c5d758c5a16489 :: rs-88a716adc3 :: WROTE_NEW the shim's gate request :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `shim.jetski_family_hook.build_state_folder`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_state_folder :: rs-e4919d0088 :: unified-headless-wrapper-builder:uhw_kernel.manifest.get_persona_directory :: RELATED :: Builds the same personas folder from the kernel's home, which the shim cannot import.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_state_folder :: rs-e4919d0088 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.find_state_folder :: RELATED :: Calls it with the persona of the environment.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_state_folder :: rs-e4919d0088 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_persona_directory :: UNRELATED :: Other directory and service work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_state_folder :: rs-e4919d0088 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: Other directory and service work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_state_folder :: rs-e4919d0088 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.prepare_service :: UNRELATED :: Other directory and service work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_state_folder :: rs-e4919d0088 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.read_evidence :: UNRELATED :: Other directory and service work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_state_folder :: rs-e4919d0088 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.run :: UNRELATED :: Other directory and service work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_state_folder :: rs-e4919d0088 :: unified-headless-wrapper-builder:uhw_kernel.vetting_trial.build_run_directory :: UNRELATED :: Other directory and service work.
RULING unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_state_folder :: DISTINCT It builds the persona's state folder under the user's home for the shim, which may import only the standard library. :: reuse-receipt: 8ef849b16f737bc9 :: search: rs-e4919d0088
REUSE-OUTCOME 8ef849b16f737bc9 :: rs-e4919d0088 :: WROTE_NEW the state folder path shared by shim and kernel :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `shim.jetski_family_hook.build_unreachable_line`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_unreachable_line :: rs-64e3c1efea :: unified-headless-wrapper-builder:uhw_kernel.gate.build_unreachable_record :: RELATED :: Read such a line on the kernel side into records.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_unreachable_line :: rs-64e3c1efea :: unified-headless-wrapper-builder:uhw_kernel.kept_lines.build_record :: RELATED :: Read such a line on the kernel side into records.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_unreachable_line :: rs-64e3c1efea :: unified-headless-wrapper-builder:uhw_kernel.gate.Decision :: UNRELATED :: Decisions and polls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_unreachable_line :: rs-64e3c1efea :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.await_answer :: UNRELATED :: Decisions and polls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_unreachable_line :: rs-64e3c1efea :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: Decisions and polls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_unreachable_line :: rs-64e3c1efea :: unified-headless-wrapper-builder:uhw_kernel.turn_end.decide_turn_end :: UNRELATED :: Decisions and polls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_unreachable_line :: rs-64e3c1efea :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.run :: UNRELATED :: Decisions and polls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_unreachable_line :: rs-64e3c1efea :: unified-headless-wrapper-builder:uhw_kernel.caller_word.find_refused_pair :: UNRELATED :: Decisions and polls.
RULING unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_unreachable_line :: DISTINCT It makes the three-field line the shim keeps for an unreachable gate. :: reuse-receipt: 0bf7c9a799d0612c :: search: rs-64e3c1efea
REUSE-OUTCOME 0bf7c9a799d0612c :: rs-64e3c1efea :: WROTE_NEW the kept line :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `shim.jetski_family_hook.build_verdict`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_verdict :: rs-a1b7516322 :: unified-headless-wrapper-builder:uhw_kernel.gate.Decision :: UNRELATED :: Rules, refusals and settlements.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_verdict :: rs-a1b7516322 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_policy_verdict :: RELATED :: Calls it for the fallback.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_verdict :: rs-a1b7516322 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.run :: UNRELATED :: Rules, refusals and settlements.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_verdict :: rs-a1b7516322 :: unified-headless-wrapper-builder:uhw_kernel.engine_account.build_refusal_sentence :: UNRELATED :: Rules, refusals and settlements.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_verdict :: rs-a1b7516322 :: unified-headless-wrapper-builder:uhw_kernel.vetting.TrialOutcome :: UNRELATED :: Rules, refusals and settlements.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_verdict :: rs-a1b7516322 :: unified-headless-wrapper-builder:uhw_kernel.gate.find_match :: UNRELATED :: Rules, refusals and settlements.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_verdict :: rs-a1b7516322 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_credential_print :: UNRELATED :: Rules, refusals and settlements.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_verdict :: rs-a1b7516322 :: unified-headless-wrapper-builder:uhw_kernel.launch.LaunchRefused.__init__ :: UNRELATED :: Rules, refusals and settlements.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_verdict :: rs-a1b7516322 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_reread.build_refusal_detail :: UNRELATED :: Rules, refusals and settlements.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_verdict :: rs-a1b7516322 :: unified-headless-wrapper-builder:uhw_kernel.gate.build_reply :: RELATED :: Builds the kernel's gate reply, which the shim turns into this object.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_verdict :: rs-a1b7516322 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.kill_engine :: UNRELATED :: Rules, refusals and settlements.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_verdict :: rs-a1b7516322 :: unified-headless-wrapper-builder:uhw_kernel.turn_end.decide_turn_end :: UNRELATED :: Rules, refusals and settlements.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_verdict :: rs-a1b7516322 :: unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.judge_turn_end :: UNRELATED :: Rules, refusals and settlements.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_verdict :: rs-a1b7516322 :: unified-headless-wrapper-builder:uhw_kernel.gate_settlement.build_settle_gate :: UNRELATED :: Rules, refusals and settlements.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_verdict :: rs-a1b7516322 :: unified-headless-wrapper-builder:uhw_kernel.launch_mode.build_permission_sentence :: UNRELATED :: Rules, refusals and settlements.
RULING unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_verdict :: DISTINCT It renders the one allow or deny object the shim prints. :: reuse-receipt: 5d5fab739aee1a79 :: search: rs-a1b7516322
REUSE-OUTCOME 5d5fab739aee1a79 :: rs-a1b7516322 :: WROTE_NEW the verdict text :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `shim.jetski_family_hook.claim_kept_lines`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.claim_kept_lines :: rs-4c7e0f466f :: unified-headless-wrapper-builder:uhw_kernel.kept_lines.collect_kept_lines :: RELATED :: The kernel's collection at a start, which claims nothing.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.claim_kept_lines :: rs-4c7e0f466f :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_kept_lines :: RELATED :: The read it returns.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.claim_kept_lines :: rs-4c7e0f466f :: unified-headless-wrapper-builder:uhw_kernel.rendered_places.write_whole_file :: UNRELATED :: Writers and requests.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.claim_kept_lines :: rs-4c7e0f466f :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.run :: UNRELATED :: Writers and requests.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.claim_kept_lines :: rs-4c7e0f466f :: unified-headless-wrapper-builder:uhw_kernel.cli.call_kernel :: UNRELATED :: Writers and requests.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.claim_kept_lines :: rs-4c7e0f466f :: unified-headless-wrapper-builder:uhw_kernel.caller_word.find_refused_pair :: UNRELATED :: Writers and requests.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.claim_kept_lines :: rs-4c7e0f466f :: unified-headless-wrapper-builder:uhw_kernel.lupin_client.read_approver_accounts :: UNRELATED :: Writers and requests.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.claim_kept_lines :: rs-4c7e0f466f :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: Writers and requests.
RULING unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.claim_kept_lines :: DISTINCT It settles a stale claim, renames the kept file to this shim's claim and reads it. :: reuse-receipt: b426b5f0a33a3bf8 :: search: rs-4c7e0f466f
REUSE-OUTCOME b426b5f0a33a3bf8 :: rs-4c7e0f466f :: WROTE_NEW the claim of the kept lines :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `shim.jetski_family_hook.classify_attempt`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.classify_attempt :: rs-66a27d4589 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.send_over_socket :: UNRELATED :: Other status tests and requests.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.classify_attempt :: rs-66a27d4589 :: unified-headless-wrapper-builder:uhw_kernel.socket_catch_up.is_acknowledged :: UNRELATED :: Other status tests and requests.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.classify_attempt :: rs-66a27d4589 :: unified-headless-wrapper-builder:uhw_kernel.outbound_rules.get_level_of_voice_posted :: UNRELATED :: Other status tests and requests.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.classify_attempt :: rs-66a27d4589 :: unified-headless-wrapper-builder:uhw_kernel.launch_outcome.is_retried :: UNRELATED :: Other status tests and requests.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.classify_attempt :: rs-66a27d4589 :: unified-headless-wrapper-builder:uhw_kernel.lupin_sender.send_request :: UNRELATED :: Other status tests and requests.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.classify_attempt :: rs-66a27d4589 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.run :: UNRELATED :: Other status tests and requests.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.classify_attempt :: rs-66a27d4589 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.await_answer :: RELATED :: Uses it in its retry loop.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.classify_attempt :: rs-66a27d4589 :: unified-headless-wrapper-builder:uhw_kernel.outbound_rules.decide_rerun :: UNRELATED :: Other status tests and requests.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.classify_attempt :: rs-66a27d4589 :: unified-headless-wrapper-builder:uhw_kernel.lupin_client.read_approver_accounts :: UNRELATED :: Other status tests and requests.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.classify_attempt :: rs-66a27d4589 :: unified-headless-wrapper-builder:uhw_kernel.owed_set.read_owed_set :: UNRELATED :: Other status tests and requests.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.classify_attempt :: rs-66a27d4589 :: unified-headless-wrapper-builder:uhw_kernel.cli.call_kernel :: UNRELATED :: Other status tests and requests.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.classify_attempt :: rs-66a27d4589 :: unified-headless-wrapper-builder:uhw_kernel.__main__.run_start_checks :: UNRELATED :: Other status tests and requests.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.classify_attempt :: rs-66a27d4589 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: Other status tests and requests.
RULING unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.classify_attempt :: DISTINCT It sorts one gate attempt into answered, retry or unreachable. :: reuse-receipt: aa282be98eb0a43e :: search: rs-66a27d4589
REUSE-OUTCOME aa282be98eb0a43e :: rs-66a27d4589 :: WROTE_NEW the class of a gate attempt :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `shim.jetski_family_hook.find_claimed_files`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.find_claimed_files :: rs-af8782d3c4 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.claim_kept_lines :: RELATED :: Creates such files.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.find_claimed_files :: rs-af8782d3c4 :: unified-headless-wrapper-builder:uhw_kernel.kept_lines.delete_files :: UNRELATED :: Other listings and folder paths.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.find_claimed_files :: rs-af8782d3c4 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_kept_lines :: UNRELATED :: Other listings and folder paths.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.find_claimed_files :: rs-af8782d3c4 :: unified-headless-wrapper-builder:uhw_kernel.kept_lines.collect_kept_lines :: RELATED :: Collect the lines of them.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.find_claimed_files :: rs-af8782d3c4 :: unified-headless-wrapper-builder:uhw_kernel.kept_lines.collect_records_at_start :: RELATED :: Collect the lines of them.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.find_claimed_files :: rs-af8782d3c4 :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.list_folder_files :: UNRELATED :: Other listings and folder paths.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.find_claimed_files :: rs-af8782d3c4 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.settle_kept_lines :: UNRELATED :: Other listings and folder paths.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.find_claimed_files :: rs-af8782d3c4 :: unified-headless-wrapper-builder:uhw_kernel.kept_lines.build_records :: UNRELATED :: Other listings and folder paths.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.find_claimed_files :: rs-af8782d3c4 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.find_state_folder :: UNRELATED :: Other listings and folder paths.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.find_claimed_files :: rs-af8782d3c4 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_persona_directory :: UNRELATED :: Other listings and folder paths.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.find_claimed_files :: rs-af8782d3c4 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: Other listings and folder paths.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.find_claimed_files :: rs-af8782d3c4 :: unified-headless-wrapper-builder:uhw_kernel.caller_word.find_refused_pair :: UNRELATED :: Other listings and folder paths.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.find_claimed_files :: rs-af8782d3c4 :: unified-headless-wrapper-builder:uhw_kernel.cli.call_kernel :: UNRELATED :: Other listings and folder paths.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.find_claimed_files :: rs-af8782d3c4 :: unified-headless-wrapper-builder:uhw_kernel.control_api.create_application :: UNRELATED :: Other listings and folder paths.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.find_claimed_files :: rs-af8782d3c4 :: unified-headless-wrapper-builder:uhw_kernel.lupin_client.read_approver_accounts :: UNRELATED :: Other listings and folder paths.
RULING unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.find_claimed_files :: DISTINCT It lists the claimed files of a state folder by the kept file's prefix. :: reuse-receipt: 23136cb70f653739 :: search: rs-af8782d3c4
REUSE-OUTCOME 23136cb70f653739 :: rs-af8782d3c4 :: WROTE_NEW the claimed files at a start :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `shim.jetski_family_hook.find_state_folder`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.find_state_folder :: rs-2017c025b3 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_state_folder :: RELATED :: The path builder it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.find_state_folder :: rs-2017c025b3 :: unified-headless-wrapper-builder:uhw_kernel.manifest.get_persona_directory :: RELATED :: The kernel's own persona directory from its home.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.find_state_folder :: rs-2017c025b3 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_persona_directory :: RELATED :: The kernel's own persona directory from its home.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.find_state_folder :: rs-2017c025b3 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.prepare_service :: UNRELATED :: Environment and start work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.find_state_folder :: rs-2017c025b3 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.read_evidence :: UNRELATED :: Environment and start work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.find_state_folder :: rs-2017c025b3 :: unified-headless-wrapper-builder:uhw_kernel.launch.build_spawn_environment :: UNRELATED :: Environment and start work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.find_state_folder :: rs-2017c025b3 :: unified-headless-wrapper-builder:uhw_kernel.__main__.run_start_checks :: UNRELATED :: Environment and start work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.find_state_folder :: rs-2017c025b3 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_request :: UNRELATED :: Environment and start work.
RULING unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.find_state_folder :: DISTINCT It calls build_state_folder with the persona named in the environment, binding one lookup. :: reuse-receipt: 80f922b926a69860 :: search: rs-2017c025b3
REUSE-OUTCOME 80f922b926a69860 :: rs-2017c025b3 :: WROTE_NEW the shim's own state folder :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `shim.jetski_family_hook.get_shim_deadline`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.get_shim_deadline :: rs-810bbf8355 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.await_answer :: UNRELATED :: Waits, zones and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.get_shim_deadline :: rs-810bbf8355 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_policy :: UNRELATED :: Waits, zones and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.get_shim_deadline :: rs-810bbf8355 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.render_hook_limit :: RELATED :: The limit it starts from.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.get_shim_deadline :: rs-810bbf8355 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.run :: UNRELATED :: Waits, zones and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.get_shim_deadline :: rs-810bbf8355 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: Waits, zones and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.get_shim_deadline :: rs-810bbf8355 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.main :: UNRELATED :: Waits, zones and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.get_shim_deadline :: rs-810bbf8355 :: unified-headless-wrapper-builder:uhw_kernel.card_poster.CardPoster.wait_for_posts :: UNRELATED :: Waits, zones and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.get_shim_deadline :: rs-810bbf8355 :: unified-headless-wrapper-builder:uhw_kernel.kernel_clock.get_zone :: UNRELATED :: Waits, zones and wiring.
RULING unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.get_shim_deadline :: DISTINCT It takes the margin off the hook's limit to give the shim's own deadline. :: reuse-receipt: b018ed90ea0aa6ba :: search: rs-810bbf8355
REUSE-OUTCOME b018ed90ea0aa6ba :: rs-810bbf8355 :: WROTE_NEW the shim's deadline :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `shim.jetski_family_hook.is_self_test_answer`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.is_self_test_answer :: rs-60834c6b26 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.find_shim_refusal :: RELATED :: Calls it.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.is_self_test_answer :: rs-60834c6b26 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.refuse_broken_shim :: UNRELATED :: Process runners and readers.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.is_self_test_answer :: rs-60834c6b26 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.answer_self_test :: RELATED :: Produces the answer.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.is_self_test_answer :: rs-60834c6b26 :: unified-headless-wrapper-builder:uhw_kernel.engine_account_host.run_process :: UNRELATED :: Process runners and readers.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.is_self_test_answer :: rs-60834c6b26 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.main :: UNRELATED :: Process runners and readers.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.is_self_test_answer :: rs-60834c6b26 :: unified-headless-wrapper-builder:uhw_kernel.engine_account_host.MeterRead :: UNRELATED :: Process runners and readers.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.is_self_test_answer :: rs-60834c6b26 :: unified-headless-wrapper-builder:uhw_kernel.lupin_sender.read_json_reply :: UNRELATED :: Process runners and readers.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.is_self_test_answer :: rs-60834c6b26 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.launch :: UNRELATED :: Process runners and readers.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.is_self_test_answer :: rs-60834c6b26 :: unified-headless-wrapper-builder:uhw_kernel.lupin_listener.BaseWebSocketListener._connect_and_listen :: UNRELATED :: Process runners and readers.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.is_self_test_answer :: rs-60834c6b26 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.run :: UNRELATED :: Process runners and readers.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.is_self_test_answer :: rs-60834c6b26 :: unified-headless-wrapper-builder:uhw_kernel.admission.defer_wake :: UNRELATED :: Process runners and readers.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.is_self_test_answer :: rs-60834c6b26 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: Process runners and readers.
RULING unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.is_self_test_answer :: DISTINCT It judges an exit status and output against the expected self-test answer. :: reuse-receipt: 8d3ffe1728414b88 :: search: rs-60834c6b26
REUSE-OUTCOME 8d3ffe1728414b88 :: rs-60834c6b26 :: WROTE_NEW the test of a self-test run :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `shim.jetski_family_hook.keep_line`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.keep_line :: rs-e572740efc :: unified-headless-wrapper-builder:uhw_kernel.rendered_places.write_whole_file :: UNRELATED :: Whole-file writes, logs and record builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.keep_line :: rs-e572740efc :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_unreachable_line :: RELATED :: Builds the line.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.keep_line :: rs-e572740efc :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.write_persona_record :: UNRELATED :: Whole-file writes, logs and record builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.keep_line :: rs-e572740efc :: unified-headless-wrapper-builder:uhw_kernel.session_log.SessionLog.write_line :: UNRELATED :: Whole-file writes, logs and record builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.keep_line :: rs-e572740efc :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.find_state_folder :: UNRELATED :: Whole-file writes, logs and record builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.keep_line :: rs-e572740efc :: unified-headless-wrapper-builder:uhw_kernel.kept_lines.build_record :: UNRELATED :: Whole-file writes, logs and record builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.keep_line :: rs-e572740efc :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: Whole-file writes, logs and record builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.keep_line :: rs-e572740efc :: unified-headless-wrapper-builder:uhw_kernel.caller_word.find_refused_pair :: UNRELATED :: Whole-file writes, logs and record builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.keep_line :: rs-e572740efc :: unified-headless-wrapper-builder:uhw_kernel.cli.call_kernel :: UNRELATED :: Whole-file writes, logs and record builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.keep_line :: rs-e572740efc :: unified-headless-wrapper-builder:uhw_kernel.lupin_client.read_approver_accounts :: UNRELATED :: Whole-file writes, logs and record builders.
RULING unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.keep_line :: DISTINCT It appends one unreachable line as JSON to the persona's kept file with the standard library only. :: reuse-receipt: b982667bbb13f1b3 :: search: rs-e572740efc
REUSE-OUTCOME b982667bbb13f1b3 :: rs-e572740efc :: WROTE_NEW the append of a kept line :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `shim.jetski_family_hook.main`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.main :: rs-aff6ca96b6 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.answer_self_test :: RELATED :: Steps it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.main :: rs-aff6ca96b6 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.run :: RELATED :: Steps it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.main :: rs-aff6ca96b6 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.probe_kernel :: UNRELATED :: Kernel probes, command line and launch symbols.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.main :: rs-aff6ca96b6 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.find_shim_refusal :: UNRELATED :: Kernel probes, command line and launch symbols.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.main :: rs-aff6ca96b6 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_verdict :: UNRELATED :: Kernel probes, command line and launch symbols.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.main :: rs-aff6ca96b6 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_policy_verdict :: RELATED :: Steps it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.main :: rs-aff6ca96b6 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.send_over_socket :: RELATED :: Steps it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.main :: rs-aff6ca96b6 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_credential_print :: UNRELATED :: Kernel probes, command line and launch symbols.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.main :: rs-aff6ca96b6 :: unified-headless-wrapper-builder:uhw_kernel.cli.print_refusal :: UNRELATED :: Kernel probes, command line and launch symbols.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.main :: rs-aff6ca96b6 :: unified-headless-wrapper-builder:uhw_kernel.engine_account_host.run_process :: UNRELATED :: Kernel probes, command line and launch symbols.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.main :: rs-aff6ca96b6 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager.__init__ :: UNRELATED :: Kernel probes, command line and launch symbols.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.main :: rs-aff6ca96b6 :: unified-headless-wrapper-builder:uhw_kernel.__main__.build_settings_reader :: UNRELATED :: Kernel probes, command line and launch symbols.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.main :: rs-aff6ca96b6 :: unified-headless-wrapper-builder:uhw_kernel.builtin_tools.build_gate_shapes :: UNRELATED :: Kernel probes, command line and launch symbols.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.main :: rs-aff6ca96b6 :: unified-headless-wrapper-builder:uhw_kernel.launch.build_spawn_environment :: UNRELATED :: Kernel probes, command line and launch symbols.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.main :: rs-aff6ca96b6 :: unified-headless-wrapper-builder:uhw_kernel.builtin_tools.map_tool_call :: UNRELATED :: Kernel probes, command line and launch symbols.
RULING unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.main :: DISTINCT It is the shim's entry point, printing one verdict and returning zero whatever happens. :: reuse-receipt: 554567676103aa05 :: search: rs-aff6ca96b6
REUSE-OUTCOME 554567676103aa05 :: rs-aff6ca96b6 :: WROTE_NEW the shim's main :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `shim.jetski_family_hook.must_record_at_start`

The lookup answered `BUDGET_SPENT` and left 50 of 128 entries unchecked.

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.must_record_at_start :: rs-70b4271c5e :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_unreachable_decision :: RELATED :: The reading it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.must_record_at_start :: rs-70b4271c5e :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_policy :: UNRELATED :: Gate answers, settings and decisions.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.must_record_at_start :: rs-70b4271c5e :: unified-headless-wrapper-builder:uhw_kernel.__main__.build_gate_allows_record :: RELATED :: Builds the record when this is true.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.must_record_at_start :: rs-70b4271c5e :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_gate_answer :: UNRELATED :: Gate answers, settings and decisions.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.must_record_at_start :: rs-70b4271c5e :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_reread.AdmissionConfiguration :: UNRELATED :: Gate answers, settings and decisions.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.must_record_at_start :: rs-70b4271c5e :: unified-headless-wrapper-builder:uhw_kernel.session.Session.get_setting_in_force :: UNRELATED :: Gate answers, settings and decisions.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.must_record_at_start :: rs-70b4271c5e :: unified-headless-wrapper-builder:uhw_kernel.gate.Decision :: UNRELATED :: Gate answers, settings and decisions.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.must_record_at_start :: rs-70b4271c5e :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_policy_verdict :: UNRELATED :: Gate answers, settings and decisions.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.must_record_at_start :: rs-70b4271c5e :: unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.read_kernel_settings :: UNRELATED :: Gate answers, settings and decisions.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.must_record_at_start :: rs-70b4271c5e :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.await_answer :: UNRELATED :: Gate answers, settings and decisions.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.must_record_at_start :: rs-70b4271c5e :: unified-headless-wrapper-builder:uhw_kernel.turn_end.decide_turn_end :: UNRELATED :: Gate answers, settings and decisions.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.must_record_at_start :: rs-70b4271c5e :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: Gate answers, settings and decisions.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.must_record_at_start :: rs-70b4271c5e :: unified-headless-wrapper-builder:uhw_kernel.gate.build_unreachable_record :: UNRELATED :: Gate answers, settings and decisions.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.must_record_at_start :: rs-70b4271c5e :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.run :: UNRELATED :: Gate answers, settings and decisions.
RULING unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.must_record_at_start :: DISTINCT It asks whether the configured word reads as allow, which decides the start record. :: reuse-receipt: a6a0bf48e1eb7c7f :: search: rs-70b4271c5e
REUSE-OUTCOME a6a0bf48e1eb7c7f :: rs-70b4271c5e :: WROTE_NEW the test that an allowing gate is recorded :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `shim.jetski_family_hook.read_application_time`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_application_time :: rs-b68421102e :: unified-headless-wrapper-builder:uhw_kernel.kernel_clock.format_time :: RELATED :: The kernel clock's formatting, which the shim cannot import.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_application_time :: rs-b68421102e :: unified-headless-wrapper-builder:uhw_kernel.kernel_clock.get_now :: RELATED :: The kernel clock's formatting, which the shim cannot import.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_application_time :: rs-b68421102e :: unified-headless-wrapper-builder:uhw_kernel.kernel_clock.format_precise_time :: UNRELATED :: Other formats, zones and builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_application_time :: rs-b68421102e :: unified-headless-wrapper-builder:uhw_kernel.inbox.format_cursor :: UNRELATED :: Other formats, zones and builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_application_time :: rs-b68421102e :: unified-headless-wrapper-builder:uhw_kernel.quota_keeper.QuotaKeeper.get_moment :: UNRELATED :: Other formats, zones and builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_application_time :: rs-b68421102e :: unified-headless-wrapper-builder:uhw_kernel.inbox.format_clock :: UNRELATED :: Other formats, zones and builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_application_time :: rs-b68421102e :: unified-headless-wrapper-builder:uhw_kernel.session.Session.get_now :: UNRELATED :: Other formats, zones and builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_application_time :: rs-b68421102e :: unified-headless-wrapper-builder:uhw_kernel.kernel_clock.get_zone :: UNRELATED :: Other formats, zones and builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_application_time :: rs-b68421102e :: unified-headless-wrapper-builder:uhw_kernel.kernel_clock.read_moment :: UNRELATED :: Other formats, zones and builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_application_time :: rs-b68421102e :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_zone :: UNRELATED :: Other formats, zones and builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_application_time :: rs-b68421102e :: unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.describe_jobs :: UNRELATED :: Other formats, zones and builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_application_time :: rs-b68421102e :: unified-headless-wrapper-builder:uhw_kernel.session.SessionCollaborators :: UNRELATED :: Other formats, zones and builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_application_time :: rs-b68421102e :: unified-headless-wrapper-builder:uhw_kernel.control_api.create_application :: UNRELATED :: Other formats, zones and builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_application_time :: rs-b68421102e :: unified-headless-wrapper-builder:uhw_kernel.launch.build_spawn_environment :: UNRELATED :: Other formats, zones and builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_application_time :: rs-b68421102e :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_request :: UNRELATED :: Other formats, zones and builders.
RULING unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_application_time :: DISTINCT It writes the application zone time using the standard library only, as the shim may not import the kernel's clock. :: reuse-receipt: 27d29a653baf9d57 :: search: rs-b68421102e
REUSE-OUTCOME 27d29a653baf9d57 :: rs-b68421102e :: WROTE_NEW the time on a kept line :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `shim.jetski_family_hook.read_gate_answer`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_gate_answer :: rs-a657a14c95 :: unified-headless-wrapper-builder:uhw_kernel.gate.Decision :: UNRELATED :: Gate types, other readers and loaders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_gate_answer :: rs-a657a14c95 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.send_over_socket :: UNRELATED :: Gate types, other readers and loaders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_gate_answer :: rs-a657a14c95 :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading :: UNRELATED :: Gate types, other readers and loaders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_gate_answer :: rs-a657a14c95 :: unified-headless-wrapper-builder:uhw_kernel.lupin_sender.read_json_reply :: UNRELATED :: Gate types, other readers and loaders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_gate_answer :: rs-a657a14c95 :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.read_answer_data :: UNRELATED :: Gate types, other readers and loaders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_gate_answer :: rs-a657a14c95 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.run :: RELATED :: Calls it.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_gate_answer :: rs-a657a14c95 :: unified-headless-wrapper-builder:uhw_kernel.vetting_trial.find_gate_asks :: UNRELATED :: Gate types, other readers and loaders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_gate_answer :: rs-a657a14c95 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: Gate types, other readers and loaders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_gate_answer :: rs-a657a14c95 :: unified-headless-wrapper-builder:uhw_kernel.manifest.validate_manifest :: UNRELATED :: Gate types, other readers and loaders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_gate_answer :: rs-a657a14c95 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager._override_configuration :: UNRELATED :: Gate types, other readers and loaders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_gate_answer :: rs-a657a14c95 :: unified-headless-wrapper-builder:uhw_kernel.lupin_connection.load_lupin_connection :: UNRELATED :: Gate types, other readers and loaders.
RULING unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_gate_answer :: DISTINCT It takes allow and reason from a gate reply and refuses anything without a boolean allow. :: reuse-receipt: 08d5c3f22a089082 :: search: rs-a657a14c95
REUSE-OUTCOME 08d5c3f22a089082 :: rs-a657a14c95 :: WROTE_NEW the reading of the gate's answer :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `shim.jetski_family_hook.read_kept_lines`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_kept_lines :: rs-cf45e83d49 :: unified-headless-wrapper-builder:uhw_kernel.file_reading.read_text_file :: RELATED :: Reads a whole text file without parsing lines.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_kept_lines :: rs-cf45e83d49 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.claim_kept_lines :: RELATED :: Use it for claimed and collected lines.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_kept_lines :: rs-cf45e83d49 :: unified-headless-wrapper-builder:uhw_kernel.rendered_places.read_plain_text :: UNRELATED :: Folder paths, loaders and other steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_kept_lines :: rs-cf45e83d49 :: unified-headless-wrapper-builder:uhw_kernel.kept_lines.collect_kept_lines :: RELATED :: Use it for claimed and collected lines.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_kept_lines :: rs-cf45e83d49 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_persona_directory :: UNRELATED :: Folder paths, loaders and other steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_kept_lines :: rs-cf45e83d49 :: unified-headless-wrapper-builder:uhw_kernel.manifest.get_persona_directory :: UNRELATED :: Folder paths, loaders and other steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_kept_lines :: rs-cf45e83d49 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager._override_configuration :: UNRELATED :: Folder paths, loaders and other steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_kept_lines :: rs-cf45e83d49 :: unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.requires_every_safeguard :: UNRELATED :: Folder paths, loaders and other steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_kept_lines :: rs-cf45e83d49 :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_receipt_sender :: UNRELATED :: Folder paths, loaders and other steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_kept_lines :: rs-cf45e83d49 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.refuse_broken_shim :: UNRELATED :: Folder paths, loaders and other steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_kept_lines :: rs-cf45e83d49 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.find_shim_refusal :: UNRELATED :: Folder paths, loaders and other steps.
RULING unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_kept_lines :: DISTINCT It reads the JSON object lines of one kept file and skips what will not parse, with the standard library only. :: reuse-receipt: 4ad437e1f1898199 :: search: rs-cf45e83d49
REUSE-OUTCOME 4ad437e1f1898199 :: rs-cf45e83d49 :: WROTE_NEW the reading of a kept file :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `shim.jetski_family_hook.read_policy`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_policy :: rs-728edacd1c :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.run :: RELATED :: Calls it.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_policy :: rs-728edacd1c :: unified-headless-wrapper-builder:uhw_kernel.launch.build_spawn_environment :: RELATED :: Builds the environment it reads.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_policy :: rs-728edacd1c :: unified-headless-wrapper-builder:uhw_kernel.session.Session.launch :: UNRELATED :: Launch and start steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_policy :: rs-728edacd1c :: unified-headless-wrapper-builder:uhw_kernel.session.SessionCollaborators :: UNRELATED :: Launch and start steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_policy :: rs-728edacd1c :: unified-headless-wrapper-builder:uhw_kernel.__main__.run_start_checks :: UNRELATED :: Launch and start steps.
RULING unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_policy :: DISTINCT It reads the retry window and decision from the spawn's environment and fails closed to no wait and deny. :: reuse-receipt: 08167e9a7cae75db :: search: rs-728edacd1c
REUSE-OUTCOME 08167e9a7cae75db :: rs-728edacd1c :: WROTE_NEW the shim's policy from the environment :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `shim.jetski_family_hook.read_unreachable_decision`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_unreachable_decision :: rs-9607fa402c :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.must_record_at_start :: RELATED :: Asks whether its answer is allow.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_unreachable_decision :: rs-9607fa402c :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.check_word :: UNRELATED :: Other word parsing and setting reads.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_unreachable_decision :: rs-9607fa402c :: unified-headless-wrapper-builder:uhw_kernel.session.Session.get_setting_in_force :: UNRELATED :: Other word parsing and setting reads.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_unreachable_decision :: rs-9607fa402c :: unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.parse_word :: UNRELATED :: Other word parsing and setting reads.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_unreachable_decision :: rs-9607fa402c :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_reread.AdmissionConfigurationReader._read_pairs :: UNRELATED :: Other word parsing and setting reads.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_unreachable_decision :: rs-9607fa402c :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_policy_verdict :: UNRELATED :: Other word parsing and setting reads.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_unreachable_decision :: rs-9607fa402c :: unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.read_kernel_settings :: UNRELATED :: Other word parsing and setting reads.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_unreachable_decision :: rs-9607fa402c :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_setting_in_force :: UNRELATED :: Other word parsing and setting reads.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_unreachable_decision :: rs-9607fa402c :: unified-headless-wrapper-builder:uhw_kernel.manifest.read_persona_setting :: UNRELATED :: Other word parsing and setting reads.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_unreachable_decision :: rs-9607fa402c :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_settings :: UNRELATED :: Other word parsing and setting reads.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_unreachable_decision :: rs-9607fa402c :: unified-headless-wrapper-builder:uhw_kernel.caller_word.find_refused_pair :: UNRELATED :: Other word parsing and setting reads.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_unreachable_decision :: rs-9607fa402c :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: Other word parsing and setting reads.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_unreachable_decision :: rs-9607fa402c :: unified-headless-wrapper-builder:uhw_kernel.__main__.build_gate_allows_record :: UNRELATED :: Other word parsing and setting reads.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_unreachable_decision :: rs-9607fa402c :: unified-headless-wrapper-builder:uhw_kernel.__main__.main :: UNRELATED :: Other word parsing and setting reads.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_unreachable_decision :: rs-9607fa402c :: unified-headless-wrapper-builder:uhw_kernel.engine_account.get_pool_name :: UNRELATED :: Other word parsing and setting reads.
RULING unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_unreachable_decision :: DISTINCT It gives allow only for the exact word and deny otherwise. :: reuse-receipt: 0dca7fe62a373c94 :: search: rs-9607fa402c
REUSE-OUTCOME 0dca7fe62a373c94 :: rs-9607fa402c :: WROTE_NEW the fallback decision from the setting :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `shim.jetski_family_hook.render_hook_limit`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.render_hook_limit :: rs-8ac65b212d :: unified-headless-wrapper-builder:uhw_kernel.launch.build_hooks_document :: RELATED :: Writes the hooks document that carries it.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.render_hook_limit :: rs-8ac65b212d :: unified-headless-wrapper-builder:uhw_kernel.config.engine_account_settings.parse_whole_number_at_least :: UNRELATED :: Settings parsing and service work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.render_hook_limit :: rs-8ac65b212d :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.get_shim_deadline :: RELATED :: Takes its margin off this value.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.render_hook_limit :: rs-8ac65b212d :: unified-headless-wrapper-builder:uhw_kernel.interrupt_exit.validate_limit :: UNRELATED :: Settings parsing and service work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.render_hook_limit :: rs-8ac65b212d :: unified-headless-wrapper-builder:uhw_kernel.lupin_connection.read_start_request_timeout :: UNRELATED :: Settings parsing and service work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.render_hook_limit :: rs-8ac65b212d :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_policy :: UNRELATED :: Settings parsing and service work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.render_hook_limit :: rs-8ac65b212d :: unified-headless-wrapper-builder:uhw_kernel.launch.read_launch_opening_seconds :: UNRELATED :: Settings parsing and service work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.render_hook_limit :: rs-8ac65b212d :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.await_answer :: UNRELATED :: Settings parsing and service work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.render_hook_limit :: rs-8ac65b212d :: unified-headless-wrapper-builder:uhw_kernel.control_api.create_application :: UNRELATED :: Settings parsing and service work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.render_hook_limit :: rs-8ac65b212d :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager.init :: UNRELATED :: Settings parsing and service work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.render_hook_limit :: rs-8ac65b212d :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_entry_points :: UNRELATED :: Settings parsing and service work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.render_hook_limit :: rs-8ac65b212d :: unified-headless-wrapper-builder:uhw_kernel.__main__.resolve_documents_at_start :: UNRELATED :: Settings parsing and service work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.render_hook_limit :: rs-8ac65b212d :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager._calculate_inheritance :: UNRELATED :: Settings parsing and service work.
RULING unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.render_hook_limit :: DISTINCT It adds the margin to the retry window to give the hook's timeout. :: reuse-receipt: 46db340cc3242e83 :: search: rs-8ac65b212d
REUSE-OUTCOME 46db340cc3242e83 :: rs-8ac65b212d :: WROTE_NEW the hook limit :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `shim.jetski_family_hook.run`

The lookup answered `BUDGET_SPENT` and left 28 of 128 entries unchecked.

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.run :: rs-7b25f468fa :: unified-headless-wrapper-builder:uhw_kernel.launch.LaunchRefused.__init__ :: UNRELATED :: Refusal, parsing and construction symbols.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.run :: rs-7b25f468fa :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_policy_verdict :: RELATED :: Steps it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.run :: rs-7b25f468fa :: unified-headless-wrapper-builder:uhw_kernel.persona_host._Clock.monotonic :: UNRELATED :: Refusal, parsing and construction symbols.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.run :: rs-7b25f468fa :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.read_frame_text :: UNRELATED :: Refusal, parsing and construction symbols.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.run :: rs-7b25f468fa :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_verdict :: RELATED :: Steps it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.run :: rs-7b25f468fa :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.DeadlineReached :: UNRELATED :: Refusal, parsing and construction symbols.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.run :: rs-7b25f468fa :: unified-headless-wrapper-builder:uhw_kernel.engine_account.parse_reset_seconds :: UNRELATED :: Refusal, parsing and construction symbols.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.run :: rs-7b25f468fa :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.await_answer :: RELATED :: Steps it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.run :: rs-7b25f468fa :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.claim_kept_lines :: RELATED :: Steps it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.run :: rs-7b25f468fa :: unified-headless-wrapper-builder:uhw_kernel.cli.print_refusal :: UNRELATED :: Refusal, parsing and construction symbols.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.run :: rs-7b25f468fa :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.quick_smoke_test :: UNRELATED :: Refusal, parsing and construction symbols.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.run :: rs-7b25f468fa :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.main :: RELATED :: The entry point that calls it.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.run :: rs-7b25f468fa :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager.__init__ :: UNRELATED :: Refusal, parsing and construction symbols.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.run :: rs-7b25f468fa :: unified-headless-wrapper-builder:uhw_kernel.lifecycle.DescriptorStore.__init__ :: UNRELATED :: Refusal, parsing and construction symbols.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.run :: rs-7b25f468fa :: unified-headless-wrapper-builder:uhw_kernel.launch.build_spawn_environment :: UNRELATED :: Refusal, parsing and construction symbols.
RULING unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.run :: DISTINCT It is the shim's whole body, joining policy, deadline, claim, request, wait, verdict and kept line. :: reuse-receipt: 693c09bc2fcedee7 :: search: rs-7b25f468fa
REUSE-OUTCOME 693c09bc2fcedee7 :: rs-7b25f468fa :: WROTE_NEW the shim's run :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `shim.jetski_family_hook.send_over_socket`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.send_over_socket :: rs-2a69a37e07 :: unified-headless-wrapper-builder:uhw_kernel.watch.UnixConnection :: RELATED :: A connection class over a Unix socket for the watch command, which the shim cannot import.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.send_over_socket :: rs-2a69a37e07 :: unified-headless-wrapper-builder:uhw_kernel.cli.call_kernel :: RELATED :: The command line's request with a retry.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.send_over_socket :: rs-2a69a37e07 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.probe_kernel :: UNRELATED :: Readers, listeners and socket clients.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.send_over_socket :: rs-2a69a37e07 :: unified-headless-wrapper-builder:uhw_kernel.lupin_sender.read_json_reply :: UNRELATED :: Readers, listeners and socket clients.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.send_over_socket :: rs-2a69a37e07 :: unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSocket.send_sign_in :: UNRELATED :: Readers, listeners and socket clients.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.send_over_socket :: rs-2a69a37e07 :: unified-headless-wrapper-builder:uhw_kernel.watch.UnixConnection.connect :: RELATED :: A connection class over a Unix socket for the watch command, which the shim cannot import.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.send_over_socket :: rs-2a69a37e07 :: unified-headless-wrapper-builder:uhw_kernel.watch.UnixConnection.__init__ :: UNRELATED :: Readers, listeners and socket clients.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.send_over_socket :: rs-2a69a37e07 :: unified-headless-wrapper-builder:uhw_kernel.lupin_listener.BaseWebSocketListener :: UNRELATED :: Readers, listeners and socket clients.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.send_over_socket :: rs-2a69a37e07 :: unified-headless-wrapper-builder:uhw_kernel.lupin_listener.BaseWebSocketListener.stop :: UNRELATED :: Readers, listeners and socket clients.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.send_over_socket :: rs-2a69a37e07 :: unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSocket.__init__ :: UNRELATED :: Readers, listeners and socket clients.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.send_over_socket :: rs-2a69a37e07 :: unified-headless-wrapper-builder:uhw_kernel.lupin_listener.BaseWebSocketListener.run :: UNRELATED :: Readers, listeners and socket clients.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.send_over_socket :: rs-2a69a37e07 :: unified-headless-wrapper-builder:uhw_kernel.lupin_listener.BaseWebSocketListener.__init__ :: UNRELATED :: Readers, listeners and socket clients.
RULING unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.send_over_socket :: DISTINCT It sends one request over the Unix socket with the standard library and answers a status or an outcome word and never raises, and the shim may import nothing of the kernel. :: reuse-receipt: 4566317a13cfb2a1 :: search: rs-2a69a37e07
REUSE-OUTCOME 4566317a13cfb2a1 :: rs-2a69a37e07 :: WROTE_NEW the shim's one request :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `shim.jetski_family_hook.settle_kept_lines`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.settle_kept_lines :: rs-38638d242c :: unified-headless-wrapper-builder:uhw_kernel.kept_lines.delete_files :: RELATED :: Deletes the kernel side's collected files after they are written.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.settle_kept_lines :: rs-38638d242c :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_gate_answer :: UNRELATED :: Gate answers, capacity and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.settle_kept_lines :: rs-38638d242c :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: Gate answers, capacity and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.settle_kept_lines :: rs-38638d242c :: unified-headless-wrapper-builder:uhw_kernel.capacity.check_capacity :: UNRELATED :: Gate answers, capacity and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.settle_kept_lines :: rs-38638d242c :: unified-headless-wrapper-builder:uhw_kernel.card_poster.CardPoster.begin_serving :: UNRELATED :: Gate answers, capacity and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.settle_kept_lines :: rs-38638d242c :: unified-headless-wrapper-builder:uhw_kernel.events.InboundMessage :: UNRELATED :: Gate answers, capacity and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.settle_kept_lines :: rs-38638d242c :: unified-headless-wrapper-builder:uhw_kernel.inbox.Inbox.rebuild_ledger :: UNRELATED :: Gate answers, capacity and wiring.
RULING unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.settle_kept_lines :: DISTINCT It puts the claimed lines back unless the gate answered and removes the claimed file. :: reuse-receipt: 3a75745c89b4173e :: search: rs-38638d242c
REUSE-OUTCOME 3a75745c89b4173e :: rs-38638d242c :: WROTE_NEW the settling of claimed lines :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```
