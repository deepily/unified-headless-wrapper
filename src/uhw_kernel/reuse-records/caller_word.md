# Reuse records of the older functions of `caller_word`

Reviewer: Rachel. Head read: `15ae6d7`. Rulings rest on the source; no capability page was read.

## `caller_word.build_start_lines`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.caller_word.build_start_lines :: rs-f1f60c1a7d :: unified-headless-wrapper-builder:uhw_kernel.host_scope.find_host_can_scope :: RELATED :: finds the fact it takes
SEARCHED unified-headless-wrapper-builder:uhw_kernel.caller_word.build_start_lines :: rs-f1f60c1a7d :: unified-headless-wrapper-builder:uhw_kernel.caller_word.build_start_record :: RELATED :: builds the audit record of the same fact, not the printed lines
SEARCHED unified-headless-wrapper-builder:uhw_kernel.caller_word.build_start_lines :: rs-f1f60c1a7d :: unified-headless-wrapper-builder:uhw_kernel.cli.show_status :: RELATED :: prints these lines
SEARCHED unified-headless-wrapper-builder:uhw_kernel.caller_word.build_start_lines :: rs-f1f60c1a7d :: unified-headless-wrapper-builder:uhw_kernel.pyramid.find_first_sentence :: UNRELATED :: does not build the start lines
SEARCHED unified-headless-wrapper-builder:uhw_kernel.caller_word.build_start_lines :: rs-f1f60c1a7d :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_rules :: UNRELATED :: does not build the start lines
SEARCHED unified-headless-wrapper-builder:uhw_kernel.caller_word.build_start_lines :: rs-f1f60c1a7d :: unified-headless-wrapper-builder:uhw_kernel.restart_guard.judge_restart :: UNRELATED :: does not build the start lines
SEARCHED unified-headless-wrapper-builder:uhw_kernel.caller_word.build_start_lines :: rs-f1f60c1a7d :: unified-headless-wrapper-builder:uhw_kernel.gate.build_refusal_text :: UNRELATED :: does not build the start lines
SEARCHED unified-headless-wrapper-builder:uhw_kernel.caller_word.build_start_lines :: rs-f1f60c1a7d :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not build the start lines
SEARCHED unified-headless-wrapper-builder:uhw_kernel.caller_word.build_start_lines :: rs-f1f60c1a7d :: unified-headless-wrapper-builder:uhw_kernel.launch_outcome.read_engine_sentence :: UNRELATED :: does not build the start lines
RULING unified-headless-wrapper-builder:uhw_kernel.caller_word.build_start_lines :: DISTINCT it returns the sentence printed on a host that cannot make scopes :: reuse-receipt: a0347dc6d7db61f5 :: search: rs-f1f60c1a7d
REUSE-OUTCOME a0347dc6d7db61f5 :: rs-f1f60c1a7d :: WROTE_NEW gives a list of that sentence or an empty list :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `caller_word.build_start_record`

The lookup answered `BUDGET_SPENT` and left 28 of 128 entries unchecked.

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.caller_word.build_start_record :: rs-e2a61f6631 :: unified-headless-wrapper-builder:uhw_kernel.host_scope.find_host_can_scope :: RELATED :: finds the fact it takes
SEARCHED unified-headless-wrapper-builder:uhw_kernel.caller_word.build_start_record :: rs-e2a61f6631 :: unified-headless-wrapper-builder:uhw_kernel.caller_word.build_start_lines :: RELATED :: prints the same sentence and builds no record
SEARCHED unified-headless-wrapper-builder:uhw_kernel.caller_word.build_start_record :: rs-e2a61f6631 :: unified-headless-wrapper-builder:uhw_kernel.caller_word.mark_record :: RELATED :: marks a call's record with the caller's identity, not a start record
SEARCHED unified-headless-wrapper-builder:uhw_kernel.caller_word.build_start_record :: rs-e2a61f6631 :: unified-headless-wrapper-builder:uhw_kernel.__main__.main :: UNRELATED :: does not build this start record
SEARCHED unified-headless-wrapper-builder:uhw_kernel.caller_word.build_start_record :: rs-e2a61f6631 :: unified-headless-wrapper-builder:uhw_kernel.launch.LaunchRefused.__init__ :: UNRELATED :: does not build this start record
SEARCHED unified-headless-wrapper-builder:uhw_kernel.caller_word.build_start_record :: rs-e2a61f6631 :: unified-headless-wrapper-builder:uhw_kernel.control_api.identify_caller :: UNRELATED :: does not build this start record
SEARCHED unified-headless-wrapper-builder:uhw_kernel.caller_word.build_start_record :: rs-e2a61f6631 :: unified-headless-wrapper-builder:uhw_kernel.lifecycle.build_kernel_block :: UNRELATED :: does not build this start record
SEARCHED unified-headless-wrapper-builder:uhw_kernel.caller_word.build_start_record :: rs-e2a61f6631 :: unified-headless-wrapper-builder:uhw_kernel.launch_outcome.read_engine_sentence :: UNRELATED :: does not build this start record
SEARCHED unified-headless-wrapper-builder:uhw_kernel.caller_word.build_start_record :: rs-e2a61f6631 :: unified-headless-wrapper-builder:uhw_kernel.control_api.require_gate_caller :: UNRELATED :: does not build this start record
SEARCHED unified-headless-wrapper-builder:uhw_kernel.caller_word.build_start_record :: rs-e2a61f6631 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.queue_restarted_block :: UNRELATED :: does not build this start record
RULING unified-headless-wrapper-builder:uhw_kernel.caller_word.build_start_record :: DISTINCT it builds the start record of a host that cannot make scopes, and no other function builds it :: reuse-receipt: 67988c1d812d077e :: search: rs-e2a61f6631
REUSE-OUTCOME 67988c1d812d077e :: rs-e2a61f6631 :: WROTE_NEW returns the record kind with reason, message and level, or None :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `caller_word.find_refused_pair`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.caller_word.find_refused_pair :: rs-a3a5ae709e :: unified-headless-wrapper-builder:uhw_kernel.gate.Decision :: UNRELATED :: does not refuse this pair of settings
SEARCHED unified-headless-wrapper-builder:uhw_kernel.caller_word.find_refused_pair :: rs-a3a5ae709e :: unified-headless-wrapper-builder:uhw_kernel.__main__.build_gate_allows_record :: RELATED :: use the same setting for the start record, not a refusal
SEARCHED unified-headless-wrapper-builder:uhw_kernel.caller_word.find_refused_pair :: rs-a3a5ae709e :: unified-headless-wrapper-builder:uhw_kernel.gate.decide :: UNRELATED :: does not refuse this pair of settings
SEARCHED unified-headless-wrapper-builder:uhw_kernel.caller_word.find_refused_pair :: rs-a3a5ae709e :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.must_record_at_start :: RELATED :: use the same setting for the start record, not a refusal
SEARCHED unified-headless-wrapper-builder:uhw_kernel.caller_word.find_refused_pair :: rs-a3a5ae709e :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_unreachable_decision :: RELATED :: reads the setting behind its second argument
SEARCHED unified-headless-wrapper-builder:uhw_kernel.caller_word.find_refused_pair :: rs-a3a5ae709e :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_reread.AdmissionConfiguration :: UNRELATED :: does not refuse this pair of settings
SEARCHED unified-headless-wrapper-builder:uhw_kernel.caller_word.find_refused_pair :: rs-a3a5ae709e :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_reread.AdmissionConfigurationReader._read_pairs :: UNRELATED :: does not refuse this pair of settings
SEARCHED unified-headless-wrapper-builder:uhw_kernel.caller_word.find_refused_pair :: rs-a3a5ae709e :: unified-headless-wrapper-builder:uhw_kernel.launch.LaunchRefused :: UNRELATED :: does not refuse this pair of settings
SEARCHED unified-headless-wrapper-builder:uhw_kernel.caller_word.find_refused_pair :: rs-a3a5ae709e :: unified-headless-wrapper-builder:uhw_kernel.registry.AdmissionRefusal :: UNRELATED :: does not refuse this pair of settings
SEARCHED unified-headless-wrapper-builder:uhw_kernel.caller_word.find_refused_pair :: rs-a3a5ae709e :: unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.requires_every_safeguard :: RELATED :: gives its first argument
SEARCHED unified-headless-wrapper-builder:uhw_kernel.caller_word.find_refused_pair :: rs-a3a5ae709e :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not refuse this pair of settings
SEARCHED unified-headless-wrapper-builder:uhw_kernel.caller_word.find_refused_pair :: rs-a3a5ae709e :: unified-headless-wrapper-builder:uhw_kernel.__main__.main :: UNRELATED :: does not refuse this pair of settings
SEARCHED unified-headless-wrapper-builder:uhw_kernel.caller_word.find_refused_pair :: rs-a3a5ae709e :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_policy_verdict :: UNRELATED :: does not refuse this pair of settings
SEARCHED unified-headless-wrapper-builder:uhw_kernel.caller_word.find_refused_pair :: rs-a3a5ae709e :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.read_evidence :: UNRELATED :: does not refuse this pair of settings
RULING unified-headless-wrapper-builder:uhw_kernel.caller_word.find_refused_pair :: DISTINCT it refuses the one pair of a host that requires every safeguard and a gate set to allow, and no other function checks the two together :: reuse-receipt: 95ba96b36d0381e9 :: search: rs-a3a5ae709e
REUSE-OUTCOME 95ba96b36d0381e9 :: rs-a3a5ae709e :: WROTE_NEW returns the setting and refusal text for the forbidden pair, else None :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `caller_word.mark_record`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.caller_word.mark_record :: rs-898eae8838 :: unified-headless-wrapper-builder:uhw_kernel.gate.build_record :: RELATED :: builds the gate record this mark can be added to
SEARCHED unified-headless-wrapper-builder:uhw_kernel.caller_word.mark_record :: rs-898eae8838 :: unified-headless-wrapper-builder:uhw_kernel.control_api.build_actor :: RELATED :: builds the actor fields of a record, a different field set that takes no identity check
SEARCHED unified-headless-wrapper-builder:uhw_kernel.caller_word.mark_record :: rs-898eae8838 :: unified-headless-wrapper-builder:uhw_kernel.control_api.identify_caller :: RELATED :: gives the identity it writes
SEARCHED unified-headless-wrapper-builder:uhw_kernel.caller_word.mark_record :: rs-898eae8838 :: unified-headless-wrapper-builder:uhw_kernel.control_api.Caller :: UNRELATED :: does not mark a record with the caller's identity
SEARCHED unified-headless-wrapper-builder:uhw_kernel.caller_word.mark_record :: rs-898eae8838 :: unified-headless-wrapper-builder:uhw_kernel.control_api.require_gate_caller :: UNRELATED :: does not mark a record with the caller's identity
SEARCHED unified-headless-wrapper-builder:uhw_kernel.caller_word.mark_record :: rs-898eae8838 :: unified-headless-wrapper-builder:uhw_kernel.__main__.main :: UNRELATED :: does not mark a record with the caller's identity
RULING unified-headless-wrapper-builder:uhw_kernel.caller_word.mark_record :: DISTINCT it adds the caller's identity to a call record and refuses an unknown identity :: reuse-receipt: 38fe14a205236954 :: search: rs-898eae8838
REUSE-OUTCOME 38fe14a205236954 :: rs-898eae8838 :: WROTE_NEW returns a copy of the fields with the identity field :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```
