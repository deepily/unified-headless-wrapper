# Reuse records of the older functions of `control_api`

Reviewer: Rachel. Head read: `15ae6d7`. Rulings rest on the source; no capability page was read.

## `control_api.build_actor`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.control_api.build_actor :: rs-29f787bec3 :: unified-headless-wrapper-builder:uhw_kernel.control_api.Caller :: RELATED :: the type it reads
SEARCHED unified-headless-wrapper-builder:uhw_kernel.control_api.build_actor :: rs-29f787bec3 :: unified-headless-wrapper-builder:uhw_kernel.control_api.identify_caller :: RELATED :: produces the caller
SEARCHED unified-headless-wrapper-builder:uhw_kernel.control_api.build_actor :: rs-29f787bec3 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not build the actor of a caller
SEARCHED unified-headless-wrapper-builder:uhw_kernel.control_api.build_actor :: rs-29f787bec3 :: unified-headless-wrapper-builder:uhw_kernel.session.SessionIdentity :: UNRELATED :: does not build the actor of a caller
SEARCHED unified-headless-wrapper-builder:uhw_kernel.control_api.build_actor :: rs-29f787bec3 :: unified-headless-wrapper-builder:uhw_kernel.control_api.create_application :: UNRELATED :: does not build the actor of a caller
SEARCHED unified-headless-wrapper-builder:uhw_kernel.control_api.build_actor :: rs-29f787bec3 :: unified-headless-wrapper-builder:uhw_kernel.session_log.cap_data :: UNRELATED :: does not build the actor of a caller
SEARCHED unified-headless-wrapper-builder:uhw_kernel.control_api.build_actor :: rs-29f787bec3 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_reread.build_refusal_detail :: UNRELATED :: does not build the actor of a caller
SEARCHED unified-headless-wrapper-builder:uhw_kernel.control_api.build_actor :: rs-29f787bec3 :: unified-headless-wrapper-builder:uhw_kernel.control_api.require_gate_caller :: UNRELATED :: does not build the actor of a caller
RULING unified-headless-wrapper-builder:uhw_kernel.control_api.build_actor :: DISTINCT it projects a caller into the three actor fields, and no other function does :: reuse-receipt: 5d7ff9f1758f3d18 :: search: rs-29f787bec3
REUSE-OUTCOME 5d7ff9f1758f3d18 :: rs-29f787bec3 :: WROTE_NEW returns kind, name and identity :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `control_api.read_covers`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.control_api.read_covers :: rs-4d6a120aee :: unified-headless-wrapper-builder:uhw_kernel.turn_end.read_hold :: RELATED :: read and store a hold already made, not a request's covers
SEARCHED unified-headless-wrapper-builder:uhw_kernel.control_api.read_covers :: rs-4d6a120aee :: unified-headless-wrapper-builder:uhw_kernel.cli.call_kernel :: UNRELATED :: does not read a hold request's covers
SEARCHED unified-headless-wrapper-builder:uhw_kernel.control_api.read_covers :: rs-4d6a120aee :: unified-headless-wrapper-builder:uhw_kernel.turn_end.Hold :: UNRELATED :: does not read a hold request's covers
SEARCHED unified-headless-wrapper-builder:uhw_kernel.control_api.read_covers :: rs-4d6a120aee :: unified-headless-wrapper-builder:uhw_kernel.api.fail_invalid :: UNRELATED :: does not read a hold request's covers
SEARCHED unified-headless-wrapper-builder:uhw_kernel.control_api.read_covers :: rs-4d6a120aee :: unified-headless-wrapper-builder:uhw_kernel.turn_end.build_stored_hold :: RELATED :: read and store a hold already made, not a request's covers
SEARCHED unified-headless-wrapper-builder:uhw_kernel.control_api.read_covers :: rs-4d6a120aee :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not read a hold request's covers
SEARCHED unified-headless-wrapper-builder:uhw_kernel.control_api.read_covers :: rs-4d6a120aee :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_message_from_frame :: UNRELATED :: does not read a hold request's covers
SEARCHED unified-headless-wrapper-builder:uhw_kernel.control_api.read_covers :: rs-4d6a120aee :: unified-headless-wrapper-builder:uhw_kernel.engine_account.parse_model_list :: UNRELATED :: does not read a hold request's covers
SEARCHED unified-headless-wrapper-builder:uhw_kernel.control_api.read_covers :: rs-4d6a120aee :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_broadcast_from_frame :: UNRELATED :: does not read a hold request's covers
SEARCHED unified-headless-wrapper-builder:uhw_kernel.control_api.read_covers :: rs-4d6a120aee :: unified-headless-wrapper-builder:uhw_kernel.control_api.find_version_refusal :: UNRELATED :: does not read a hold request's covers
RULING unified-headless-wrapper-builder:uhw_kernel.control_api.read_covers :: DISTINCT it validates a hold request's covers list into pairs, which no other function reads :: reuse-receipt: bacd87d137bea6c6 :: search: rs-4d6a120aee
REUSE-OUTCOME bacd87d137bea6c6 :: rs-4d6a120aee :: WROTE_NEW returns kind and id pairs or raises invalid_value :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `control_api.require_gate_caller`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.control_api.require_gate_caller :: rs-004029ab86 :: unified-headless-wrapper-builder:uhw_kernel.control_api.require_persona_itself :: RELATED :: a like persona-only check for holds with another sentence and no asserted-identity rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.control_api.require_gate_caller :: rs-004029ab86 :: unified-headless-wrapper-builder:uhw_kernel.control_api.require_self_or_operator :: RELATED :: lets the operator through, which the gate must not
SEARCHED unified-headless-wrapper-builder:uhw_kernel.control_api.require_gate_caller :: rs-004029ab86 :: unified-headless-wrapper-builder:uhw_kernel.gate.Rule :: UNRELATED :: does not check a gate caller
SEARCHED unified-headless-wrapper-builder:uhw_kernel.control_api.require_gate_caller :: rs-004029ab86 :: unified-headless-wrapper-builder:uhw_kernel.control_api.identify_caller :: RELATED :: give the caller and the safeguard fact
SEARCHED unified-headless-wrapper-builder:uhw_kernel.control_api.require_gate_caller :: rs-004029ab86 :: unified-headless-wrapper-builder:uhw_kernel.control_api.Caller :: RELATED :: give the caller and the safeguard fact
SEARCHED unified-headless-wrapper-builder:uhw_kernel.control_api.require_gate_caller :: rs-004029ab86 :: unified-headless-wrapper-builder:uhw_kernel.caller_word.mark_record :: UNRELATED :: does not check a gate caller
SEARCHED unified-headless-wrapper-builder:uhw_kernel.control_api.require_gate_caller :: rs-004029ab86 :: unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.requires_every_safeguard :: RELATED :: give the caller and the safeguard fact
SEARCHED unified-headless-wrapper-builder:uhw_kernel.control_api.require_gate_caller :: rs-004029ab86 :: unified-headless-wrapper-builder:uhw_kernel.caller_word.find_refused_pair :: UNRELATED :: does not check a gate caller
SEARCHED unified-headless-wrapper-builder:uhw_kernel.control_api.require_gate_caller :: rs-004029ab86 :: unified-headless-wrapper-builder:uhw_kernel.api.KernelServices :: UNRELATED :: does not check a gate caller
RULING unified-headless-wrapper-builder:uhw_kernel.control_api.require_gate_caller :: DISTINCT it applies the gate route's own caller rule, which its docstring keeps apart from require_self_or_operator on purpose :: reuse-receipt: f013a9ebbb536720 :: search: rs-004029ab86
REUSE-OUTCOME f013a9ebbb536720 :: rs-004029ab86 :: WROTE_NEW refuses a non-persona, another persona and an asserted caller where every safeguard is required :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `control_api.require_no_operator_hold`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.control_api.require_no_operator_hold :: rs-308d829960 :: unified-headless-wrapper-builder:uhw_kernel.turn_end.is_hold_live :: RELATED :: it calls both
SEARCHED unified-headless-wrapper-builder:uhw_kernel.control_api.require_no_operator_hold :: rs-308d829960 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.is_hold_lifted_by :: RELATED :: decides which message lifts a hold
SEARCHED unified-headless-wrapper-builder:uhw_kernel.control_api.require_no_operator_hold :: rs-308d829960 :: unified-headless-wrapper-builder:uhw_kernel.turn_end.read_hold :: RELATED :: it calls both
SEARCHED unified-headless-wrapper-builder:uhw_kernel.control_api.require_no_operator_hold :: rs-308d829960 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_quota_pass :: UNRELATED :: does not refuse a declaration under an operator hold
SEARCHED unified-headless-wrapper-builder:uhw_kernel.control_api.require_no_operator_hold :: rs-308d829960 :: unified-headless-wrapper-builder:uhw_kernel.turn_end.Hold :: UNRELATED :: does not refuse a declaration under an operator hold
SEARCHED unified-headless-wrapper-builder:uhw_kernel.control_api.require_no_operator_hold :: rs-308d829960 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.hold :: UNRELATED :: does not refuse a declaration under an operator hold
SEARCHED unified-headless-wrapper-builder:uhw_kernel.control_api.require_no_operator_hold :: rs-308d829960 :: unified-headless-wrapper-builder:uhw_kernel.quota_keeper.QuotaKeeper.is_hold_over :: UNRELATED :: does not refuse a declaration under an operator hold
SEARCHED unified-headless-wrapper-builder:uhw_kernel.control_api.require_no_operator_hold :: rs-308d829960 :: unified-headless-wrapper-builder:uhw_kernel.control_api.require_release_caller :: RELATED :: checks who may lift a hold, not who may declare over one
SEARCHED unified-headless-wrapper-builder:uhw_kernel.control_api.require_no_operator_hold :: rs-308d829960 :: unified-headless-wrapper-builder:uhw_kernel.control_api.create_application :: UNRELATED :: does not refuse a declaration under an operator hold
SEARCHED unified-headless-wrapper-builder:uhw_kernel.control_api.require_no_operator_hold :: rs-308d829960 :: unified-headless-wrapper-builder:uhw_kernel.turn_end.declare_hold :: UNRELATED :: does not refuse a declaration under an operator hold
SEARCHED unified-headless-wrapper-builder:uhw_kernel.control_api.require_no_operator_hold :: rs-308d829960 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not refuse a declaration under an operator hold
SEARCHED unified-headless-wrapper-builder:uhw_kernel.control_api.require_no_operator_hold :: rs-308d829960 :: unified-headless-wrapper-builder:uhw_kernel.control_api.require_persona_itself :: UNRELATED :: does not refuse a declaration under an operator hold
SEARCHED unified-headless-wrapper-builder:uhw_kernel.control_api.require_no_operator_hold :: rs-308d829960 :: unified-headless-wrapper-builder:uhw_kernel.engine_account_host.AccountMonitor.poll :: UNRELATED :: does not refuse a declaration under an operator hold
RULING unified-headless-wrapper-builder:uhw_kernel.control_api.require_no_operator_hold :: DISTINCT it refuses a persona's declaration while a live operator hold stands, which no other function checks :: reuse-receipt: 3bcf50736a505b73 :: search: rs-308d829960
REUSE-OUTCOME 3bcf50736a505b73 :: rs-308d829960 :: WROTE_NEW returns None unless the row's hold is the operator's and live, else raises operator_only :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `control_api.require_persona_itself`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.control_api.require_persona_itself :: rs-30a52f6f10 :: unified-headless-wrapper-builder:uhw_kernel.control_api.require_gate_caller :: RELATED :: the like rule for the gate, with an asserted-identity condition and other sentences
SEARCHED unified-headless-wrapper-builder:uhw_kernel.control_api.require_persona_itself :: rs-30a52f6f10 :: unified-headless-wrapper-builder:uhw_kernel.control_api.identify_caller :: UNRELATED :: does not admit the persona alone
SEARCHED unified-headless-wrapper-builder:uhw_kernel.control_api.require_persona_itself :: rs-30a52f6f10 :: unified-headless-wrapper-builder:uhw_kernel.control_api.validate_patch :: UNRELATED :: does not admit the persona alone
SEARCHED unified-headless-wrapper-builder:uhw_kernel.control_api.require_persona_itself :: rs-30a52f6f10 :: unified-headless-wrapper-builder:uhw_kernel.control_api.require_self_or_operator :: RELATED :: other admission rules that let the operator in
SEARCHED unified-headless-wrapper-builder:uhw_kernel.control_api.require_persona_itself :: rs-30a52f6f10 :: unified-headless-wrapper-builder:uhw_kernel.control_api.Caller :: UNRELATED :: does not admit the persona alone
SEARCHED unified-headless-wrapper-builder:uhw_kernel.control_api.require_persona_itself :: rs-30a52f6f10 :: unified-headless-wrapper-builder:uhw_kernel.control_api.require_release_caller :: RELATED :: other admission rules that let the operator in
SEARCHED unified-headless-wrapper-builder:uhw_kernel.control_api.require_persona_itself :: rs-30a52f6f10 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost :: UNRELATED :: does not admit the persona alone
SEARCHED unified-headless-wrapper-builder:uhw_kernel.control_api.require_persona_itself :: rs-30a52f6f10 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not admit the persona alone
SEARCHED unified-headless-wrapper-builder:uhw_kernel.control_api.require_persona_itself :: rs-30a52f6f10 :: unified-headless-wrapper-builder:uhw_kernel.control_api.require_no_operator_hold :: UNRELATED :: does not admit the persona alone
SEARCHED unified-headless-wrapper-builder:uhw_kernel.control_api.require_persona_itself :: rs-30a52f6f10 :: unified-headless-wrapper-builder:uhw_kernel.control_api.create_application :: UNRELATED :: does not admit the persona alone
SEARCHED unified-headless-wrapper-builder:uhw_kernel.control_api.require_persona_itself :: rs-30a52f6f10 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.resolve_requests :: UNRELATED :: does not admit the persona alone
SEARCHED unified-headless-wrapper-builder:uhw_kernel.control_api.require_persona_itself :: rs-30a52f6f10 :: unified-headless-wrapper-builder:uhw_kernel.turn_end.Hold :: UNRELATED :: does not admit the persona alone
RULING unified-headless-wrapper-builder:uhw_kernel.control_api.require_persona_itself :: DISTINCT it admits only the named persona, which require_self_or_operator widens to the operator :: reuse-receipt: 032af6aec23e53d6 :: search: rs-30a52f6f10
REUSE-OUTCOME 032af6aec23e53d6 :: rs-30a52f6f10 :: WROTE_NEW raises not_your_persona for the operator and for another persona :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `control_api.require_release_caller`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.control_api.require_release_caller :: rs-7899439bc4 :: unified-headless-wrapper-builder:uhw_kernel.control_api.require_self_or_operator :: RELATED :: other caller rules for other routes
SEARCHED unified-headless-wrapper-builder:uhw_kernel.control_api.require_release_caller :: rs-7899439bc4 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.is_hold_lifted_by :: RELATED :: lifts an operator hold on a person's message
SEARCHED unified-headless-wrapper-builder:uhw_kernel.control_api.require_release_caller :: rs-7899439bc4 :: unified-headless-wrapper-builder:uhw_kernel.control_api.require_persona_itself :: RELATED :: other caller rules for other routes
SEARCHED unified-headless-wrapper-builder:uhw_kernel.control_api.require_release_caller :: rs-7899439bc4 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.deliver :: UNRELATED :: does not decide who may lift a hold
SEARCHED unified-headless-wrapper-builder:uhw_kernel.control_api.require_release_caller :: rs-7899439bc4 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.return_held_persona :: UNRELATED :: does not decide who may lift a hold
SEARCHED unified-headless-wrapper-builder:uhw_kernel.control_api.require_release_caller :: rs-7899439bc4 :: unified-headless-wrapper-builder:uhw_kernel.control_api.identify_caller :: UNRELATED :: does not decide who may lift a hold
SEARCHED unified-headless-wrapper-builder:uhw_kernel.control_api.require_release_caller :: rs-7899439bc4 :: unified-headless-wrapper-builder:uhw_kernel.control_api.require_operator :: UNRELATED :: does not decide who may lift a hold
SEARCHED unified-headless-wrapper-builder:uhw_kernel.control_api.require_release_caller :: rs-7899439bc4 :: unified-headless-wrapper-builder:uhw_kernel.control_api.require_gate_caller :: RELATED :: other caller rules for other routes
SEARCHED unified-headless-wrapper-builder:uhw_kernel.control_api.require_release_caller :: rs-7899439bc4 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not decide who may lift a hold
SEARCHED unified-headless-wrapper-builder:uhw_kernel.control_api.require_release_caller :: rs-7899439bc4 :: unified-headless-wrapper-builder:uhw_kernel.__main__.build_gate_allows_record :: UNRELATED :: does not decide who may lift a hold
SEARCHED unified-headless-wrapper-builder:uhw_kernel.control_api.require_release_caller :: rs-7899439bc4 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.must_record_at_start :: UNRELATED :: does not decide who may lift a hold
RULING unified-headless-wrapper-builder:uhw_kernel.control_api.require_release_caller :: DISTINCT it is the one place that decides who may lift a hold, by the holder and by who set it :: reuse-receipt: dd171cd11c408afb :: search: rs-7899439bc4
REUSE-OUTCOME dd171cd11c408afb :: rs-7899439bc4 :: WROTE_NEW lets the operator lift any hold and the persona only its own :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```
