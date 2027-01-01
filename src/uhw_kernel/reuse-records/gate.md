# Reuse records of the older functions of `gate`

Reviewer: Rachel. Head read: `15ae6d7`. Rulings rest on the source; no capability page was read.

## `gate.build_record`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.build_record :: rs-e24987fed3 :: unified-headless-wrapper-builder:uhw_kernel.gate.is_subagent_call :: RELATED :: parts it uses
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.build_record :: rs-e24987fed3 :: unified-headless-wrapper-builder:uhw_kernel.session_log.is_durable_kind :: RELATED :: parts it uses
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.build_record :: rs-e24987fed3 :: unified-headless-wrapper-builder:uhw_kernel.caller_word.mark_record :: RELATED :: parts it uses
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.build_record :: rs-e24987fed3 :: unified-headless-wrapper-builder:uhw_kernel.gate.digest_arguments :: RELATED :: parts it uses
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.build_record :: rs-e24987fed3 :: unified-headless-wrapper-builder:uhw_kernel.gate.Decision :: RELATED :: the decision it records
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.build_record :: rs-e24987fed3 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.GateCall :: RELATED :: The normalised call that is judged before this record is built.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.build_record :: rs-e24987fed3 :: unified-headless-wrapper-builder:uhw_kernel.api.write_call_record :: RELATED :: writes what this builds
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.build_record :: rs-e24987fed3 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.record :: UNRELATED :: does not build a gate record
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.build_record :: rs-e24987fed3 :: unified-headless-wrapper-builder:uhw_kernel.gate.decide :: RELATED :: the decision it records
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.build_record :: rs-e24987fed3 :: unified-headless-wrapper-builder:uhw_kernel.control_api.build_actor :: UNRELATED :: does not build a gate record
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.build_record :: rs-e24987fed3 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not build a gate record
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.build_record :: rs-e24987fed3 :: unified-headless-wrapper-builder:uhw_kernel.api.read_tool_payload :: UNRELATED :: does not build a gate record
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.build_record :: rs-e24987fed3 :: unified-headless-wrapper-builder:uhw_kernel.engines.jetski_family.build_launch_line :: UNRELATED :: does not build a gate record
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.build_record :: rs-e24987fed3 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.stop_for_kernel :: UNRELATED :: does not build a gate record
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.build_record :: rs-e24987fed3 :: unified-headless-wrapper-builder:uhw_kernel.builtin_tools.build_gate_shapes :: UNRELATED :: does not build a gate record
RULING unified-headless-wrapper-builder:uhw_kernel.gate.build_record :: DISTINCT it assembles the one gate record of a call from the decision and the call's identifiers, which no other function does :: reuse-receipt: 044bc2e9967099f8 :: search: rs-e24987fed3
REUSE-OUTCOME 044bc2e9967099f8 :: rs-e24987fed3 :: WROTE_NEW returns the kind, fields and durable flag :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `gate.build_refusal_text`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.build_refusal_text :: rs-730f2a541e :: unified-headless-wrapper-builder:uhw_kernel.gate.Decision :: RELATED :: the decision and rule it reads
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.build_refusal_text :: rs-730f2a541e :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.RuleMatch :: UNRELATED :: does not word a gate refusal
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.build_refusal_text :: rs-730f2a541e :: unified-headless-wrapper-builder:uhw_kernel.gate.Rule :: RELATED :: the decision and rule it reads
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.build_refusal_text :: rs-730f2a541e :: unified-headless-wrapper-builder:uhw_kernel.kernel_errors.KernelError :: UNRELATED :: does not word a gate refusal
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.build_refusal_text :: rs-730f2a541e :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.ConfigurationError.__init__ :: UNRELATED :: does not word a gate refusal
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.build_refusal_text :: rs-730f2a541e :: unified-headless-wrapper-builder:uhw_kernel.registry.AdmissionRefusal.__init__ :: UNRELATED :: does not word a gate refusal
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.build_refusal_text :: rs-730f2a541e :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not word a gate refusal
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.build_refusal_text :: rs-730f2a541e :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.list_contract_differences :: UNRELATED :: does not word a gate refusal
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.build_refusal_text :: rs-730f2a541e :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_rules :: UNRELATED :: does not word a gate refusal
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.build_refusal_text :: rs-730f2a541e :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_contract :: UNRELATED :: does not word a gate refusal
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.build_refusal_text :: rs-730f2a541e :: unified-headless-wrapper-builder:uhw_kernel.api.find_removed_contract_items :: UNRELATED :: does not word a gate refusal
RULING unified-headless-wrapper-builder:uhw_kernel.gate.build_refusal_text :: DISTINCT it applies the rule-name prefix to a refusal's text, which no other function does :: reuse-receipt: e78246816ce27333 :: search: rs-730f2a541e
REUSE-OUTCOME e78246816ce27333 :: rs-730f2a541e :: WROTE_NEW returns the reason alone for ask and unprefixed rules :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `gate.build_reply`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.build_reply :: rs-40bba47c5d :: unified-headless-wrapper-builder:uhw_kernel.gate.Decision :: RELATED :: give the decision it words
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.build_reply :: rs-40bba47c5d :: unified-headless-wrapper-builder:uhw_kernel.gate.decide :: RELATED :: give the decision it words
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.build_reply :: rs-40bba47c5d :: unified-headless-wrapper-builder:uhw_kernel.gate.find_match :: UNRELATED :: does not build the gate's reply body
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.build_reply :: rs-40bba47c5d :: unified-headless-wrapper-builder:uhw_kernel.gate.Rule :: UNRELATED :: does not build the gate's reply body
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.build_reply :: rs-40bba47c5d :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_gate_answer :: RELATED :: Reads on the shim side the body this builds.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.build_reply :: rs-40bba47c5d :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not build the gate's reply body
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.build_reply :: rs-40bba47c5d :: unified-headless-wrapper-builder:uhw_kernel.turn_end.decide_turn_end :: UNRELATED :: does not build the gate's reply body
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.build_reply :: rs-40bba47c5d :: unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.judge_turn_end :: UNRELATED :: does not build the gate's reply body
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.build_reply :: rs-40bba47c5d :: unified-headless-wrapper-builder:uhw_kernel.gate_settlement.build_settle_gate :: UNRELATED :: does not build the gate's reply body
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.build_reply :: rs-40bba47c5d :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.run :: UNRELATED :: does not build the gate's reply body
RULING unified-headless-wrapper-builder:uhw_kernel.gate.build_reply :: DISTINCT it builds the gate route's answer body from a decision, which no other function does :: reuse-receipt: 6d67b40185120bac :: search: rs-40bba47c5d
REUSE-OUTCOME 6d67b40185120bac :: rs-40bba47c5d :: WROTE_NEW returns allow, reason, rule, mode and the ticket if any :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `gate.build_unreachable_record`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.build_unreachable_record :: rs-8d49cac602 :: unified-headless-wrapper-builder:uhw_kernel.kept_lines.build_record :: RELATED :: builds the record of a kept line at start without refusing any field, repeating only the blank-time rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.build_unreachable_record :: rs-8d49cac602 :: unified-headless-wrapper-builder:uhw_kernel.kept_lines.build_records :: RELATED :: applies that builder to many lines
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.build_unreachable_record :: rs-8d49cac602 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_unreachable_line :: RELATED :: Builds the line on the shim side that this validates.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.build_unreachable_record :: rs-8d49cac602 :: unified-headless-wrapper-builder:uhw_kernel.turn_end.decide_turn_end :: UNRELATED :: does not build an unreachable record
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.build_unreachable_record :: rs-8d49cac602 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not build an unreachable record
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.build_unreachable_record :: rs-8d49cac602 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.run :: UNRELATED :: does not build an unreachable record
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.build_unreachable_record :: rs-8d49cac602 :: unified-headless-wrapper-builder:uhw_kernel.caller_word.find_refused_pair :: UNRELATED :: does not build an unreachable record
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.build_unreachable_record :: rs-8d49cac602 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_policy_verdict :: UNRELATED :: does not build an unreachable record
RULING unified-headless-wrapper-builder:uhw_kernel.gate.build_unreachable_record :: DISTINCT it validates a line the gate request carries and returns None for an unreadable one, which the start-up builder deliberately does not :: reuse-receipt: 3a009bb1894390b6 :: search: rs-8d49cac602
REUSE-OUTCOME 3a009bb1894390b6 :: rs-8d49cac602 :: WROTE_NEW returns decision, waited_ms and decided_at, or None :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `gate.decide`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.decide :: rs-b1e4b0589e :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_consult :: RELATED :: Builds the ticket check this calls through the rule's consult.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.decide :: rs-b1e4b0589e :: unified-headless-wrapper-builder:uhw_kernel.gate.Rule :: RELATED :: the types it reads and returns
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.decide :: rs-b1e4b0589e :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_ticket_text :: RELATED :: Words the ticket answer.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.decide :: rs-b1e4b0589e :: unified-headless-wrapper-builder:uhw_kernel.gate.find_match :: RELATED :: it calls these
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.decide :: rs-b1e4b0589e :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.Ticket :: RELATED :: the ticket the consult function reads
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.decide :: rs-b1e4b0589e :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.is_ask_without_key :: UNRELATED :: does not decide a gate call
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.decide :: rs-b1e4b0589e :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_gate_wiring :: RELATED :: Builds the rules this judges with.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.decide :: rs-b1e4b0589e :: unified-headless-wrapper-builder:uhw_kernel.gate.Decision :: RELATED :: the types it reads and returns
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.decide :: rs-b1e4b0589e :: unified-headless-wrapper-builder:uhw_kernel.gate.build_refusal_text :: RELATED :: it calls these
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.decide :: rs-b1e4b0589e :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_match_rule :: UNRELATED :: Builds one rule from a finding and judges no call.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.decide :: rs-b1e4b0589e :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.list_contract_differences :: UNRELATED :: does not decide a gate call
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.decide :: rs-b1e4b0589e :: unified-headless-wrapper-builder:uhw_kernel.__main__.load_trust_gate :: UNRELATED :: does not decide a gate call
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.decide :: rs-b1e4b0589e :: unified-headless-wrapper-builder:uhw_kernel.__main__.resolve_documents_at_start :: UNRELATED :: does not decide a gate call
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.decide :: rs-b1e4b0589e :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.build_persona_bounds :: UNRELATED :: does not decide a gate call
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.decide :: rs-b1e4b0589e :: unified-headless-wrapper-builder:uhw_kernel.persona_name.get_display_name :: UNRELATED :: does not decide a gate call
RULING unified-headless-wrapper-builder:uhw_kernel.gate.decide :: DISTINCT it turns the matched rule and its mode into the call's decision and ticket text, which no other function does :: reuse-receipt: 52b14a91393a4e53 :: search: rs-b1e4b0589e
REUSE-OUTCOME 52b14a91393a4e53 :: rs-b1e4b0589e :: WROTE_NEW returns the Decision for allow, observe, enforce and the ask states :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `gate.digest_arguments`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.digest_arguments :: rs-18ada3d919 :: unified-headless-wrapper-builder:uhw_kernel.settings_digest.build_canonical_text :: RELATED :: the canonical text and digest of other values
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.digest_arguments :: rs-18ada3d919 :: unified-headless-wrapper-builder:uhw_kernel.settings_digest.compute_canonical_digest :: SAME_JOB :: the function that does all of its work
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.digest_arguments :: rs-18ada3d919 :: unified-headless-wrapper-builder:uhw_kernel.settings_digest.build_settings_text :: RELATED :: the canonical text and digest of other values
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.digest_arguments :: rs-18ada3d919 :: unified-headless-wrapper-builder:uhw_kernel.settings_digest.compute_settings_digest :: RELATED :: the canonical text and digest of other values
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.digest_arguments :: rs-18ada3d919 :: unified-headless-wrapper-builder:uhw_kernel.gate.build_record :: RELATED :: its caller
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.digest_arguments :: rs-18ada3d919 :: unified-headless-wrapper-builder:uhw_kernel.builtin_tools.build_gate_shapes :: UNRELATED :: does not digest arguments
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.digest_arguments :: rs-18ada3d919 :: unified-headless-wrapper-builder:uhw_kernel.builtin_tools.find_unknown :: UNRELATED :: does not digest arguments
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.digest_arguments :: rs-18ada3d919 :: unified-headless-wrapper-builder:uhw_kernel.builtin_tools.map_tool_call :: UNRELATED :: does not digest arguments
RULING unified-headless-wrapper-builder:uhw_kernel.gate.digest_arguments :: DUPLICATE :: reuse-receipt: fd004beaf1c39cd0
REUSE-OUTCOME fd004beaf1c39cd0 :: rs-18ada3d919 :: REUSED unified-headless-wrapper-builder:uhw_kernel.settings_digest.compute_canonical_digest :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `gate.find_match`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.find_match :: rs-83c1302cc5 :: unified-headless-wrapper-builder:uhw_kernel.gate.Rule :: UNRELATED :: does not find the deciding rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.find_match :: rs-83c1302cc5 :: unified-headless-wrapper-builder:uhw_kernel.gate.decide :: RELATED :: its caller
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.find_match :: rs-83c1302cc5 :: unified-headless-wrapper-builder:uhw_kernel.gate.order_rules :: RELATED :: it calls this for the order
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.find_match :: rs-83c1302cc5 :: unified-headless-wrapper-builder:uhw_kernel.gate.Decision :: UNRELATED :: does not find the deciding rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.find_match :: rs-83c1302cc5 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_gate_wiring :: UNRELATED :: does not find the deciding rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.find_match :: rs-83c1302cc5 :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading :: UNRELATED :: does not find the deciding rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.find_match :: rs-83c1302cc5 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_rules :: UNRELATED :: does not find the deciding rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.find_match :: rs-83c1302cc5 :: unified-headless-wrapper-builder:uhw_kernel.engine_account_host.apply_overage_setting :: UNRELATED :: does not find the deciding rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.find_match :: rs-83c1302cc5 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_ticket_text :: UNRELATED :: does not find the deciding rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.find_match :: rs-83c1302cc5 :: unified-headless-wrapper-builder:uhw_kernel.lupin_client.build_status_sentence :: UNRELATED :: does not find the deciding rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.find_match :: rs-83c1302cc5 :: unified-headless-wrapper-builder:uhw_kernel.__main__.DocumentsSettings.are_written :: UNRELATED :: does not find the deciding rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.find_match :: rs-83c1302cc5 :: unified-headless-wrapper-builder:uhw_kernel.__main__.run_service :: UNRELATED :: does not find the deciding rule
RULING unified-headless-wrapper-builder:uhw_kernel.gate.find_match :: DISTINCT it returns the first rule in order that matches a call with its reason, which no other function does :: reuse-receipt: 05325923e2466a6f :: search: rs-83c1302cc5
REUSE-OUTCOME 05325923e2466a6f :: rs-83c1302cc5 :: WROTE_NEW returns the rule and reason or two Nones :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `gate.generate_random_hex`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.generate_random_hex :: rs-5fa9ead401 :: unified-headless-wrapper-builder:uhw_kernel.gate.mint_call_id :: RELATED :: its caller
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.generate_random_hex :: rs-5fa9ead401 :: unified-headless-wrapper-builder:uhw_kernel.registry.Registry.mint_persona_id :: RELATED :: mints a persona id with its own eight-digit token and a collision check
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.generate_random_hex :: rs-5fa9ead401 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not give random hex of a count
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.generate_random_hex :: rs-5fa9ead401 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager._get_typed_value :: UNRELATED :: does not give random hex of a count
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.generate_random_hex :: rs-5fa9ead401 :: unified-headless-wrapper-builder:uhw_kernel.reply_post.build_reply_query :: UNRELATED :: does not give random hex of a count
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.generate_random_hex :: rs-5fa9ead401 :: unified-headless-wrapper-builder:uhw_kernel.notifications.build_voice_result :: UNRELATED :: does not give random hex of a count
RULING unified-headless-wrapper-builder:uhw_kernel.gate.generate_random_hex :: DISTINCT it gives a hex string of an exact count, odd counts included, which token_hex alone does not :: reuse-receipt: 8750e28bf92f3250 :: search: rs-5fa9ead401
REUSE-OUTCOME 8750e28bf92f3250 :: rs-5fa9ead401 :: WROTE_NEW returns count digits from secrets :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `gate.is_subagent_call`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.is_subagent_call :: rs-f301cb18dc :: unified-headless-wrapper-builder:uhw_kernel.gate.build_record :: RELATED :: its caller
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.is_subagent_call :: rs-f301cb18dc :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.GateCall :: UNRELATED :: does not tell a subagent's call
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.is_subagent_call :: rs-f301cb18dc :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not tell a subagent's call
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.is_subagent_call :: rs-f301cb18dc :: unified-headless-wrapper-builder:uhw_kernel.socket_frames.read_frame_kind :: UNRELATED :: does not tell a subagent's call
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.is_subagent_call :: rs-f301cb18dc :: unified-headless-wrapper-builder:uhw_kernel.engines.jetski_family.parse_frame :: UNRELATED :: does not tell a subagent's call
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.is_subagent_call :: rs-f301cb18dc :: unified-headless-wrapper-builder:uhw_kernel.api.read_tool_payload :: RELATED :: reads the ids it takes
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.is_subagent_call :: rs-f301cb18dc :: unified-headless-wrapper-builder:uhw_kernel.session.Session.__init__ :: UNRELATED :: does not tell a subagent's call
RULING unified-headless-wrapper-builder:uhw_kernel.gate.is_subagent_call :: DISTINCT it decides from the three conversation ids whether a call is a subagent's, which no other function does :: reuse-receipt: 57c6543a9ecc9aa9 :: search: rs-f301cb18dc
REUSE-OUTCOME 57c6543a9ecc9aa9 :: rs-f301cb18dc :: WROTE_NEW returns True for a parent id or a differing root :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `gate.mint_call_id`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.mint_call_id :: rs-df6777124c :: unified-headless-wrapper-builder:uhw_kernel.gate.generate_random_hex :: RELATED :: its default source
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.mint_call_id :: rs-df6777124c :: unified-headless-wrapper-builder:uhw_kernel.registry.Registry.mint_persona_id :: RELATED :: mints persona ids of another shape with a collision check
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.mint_call_id :: rs-df6777124c :: unified-headless-wrapper-builder:uhw_kernel.reply_post.build_reply_query :: UNRELATED :: does not mint a call id
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.mint_call_id :: rs-df6777124c :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager._get_typed_value :: UNRELATED :: does not mint a call id
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.mint_call_id :: rs-df6777124c :: unified-headless-wrapper-builder:uhw_kernel.settings_digest.compute_canonical_digest :: UNRELATED :: does not mint a call id
RULING unified-headless-wrapper-builder:uhw_kernel.gate.mint_call_id :: DISTINCT it mints a g-prefixed twelve-digit call id and checks what its random source gave :: reuse-receipt: ce8d50c2d1244f2a :: search: rs-df6777124c
REUSE-OUTCOME ce8d50c2d1244f2a :: rs-df6777124c :: WROTE_NEW returns the prefixed id or raises ValueError :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `gate.order_rules`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.order_rules :: rs-06e1a25008 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_rules :: RELATED :: builds the rules it orders
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.order_rules :: rs-06e1a25008 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_gate_wiring :: UNRELATED :: does not order the gate's rules
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.order_rules :: rs-06e1a25008 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not order the gate's rules
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.order_rules :: rs-06e1a25008 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.list_contract_differences :: UNRELATED :: does not order the gate's rules
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.order_rules :: rs-06e1a25008 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_contract :: RELATED :: one of the first rules' match functions
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate.order_rules :: rs-06e1a25008 :: unified-headless-wrapper-builder:uhw_kernel.api.find_removed_contract_items :: UNRELATED :: does not order the gate's rules
RULING unified-headless-wrapper-builder:uhw_kernel.gate.order_rules :: DISTINCT it orders the rules by mode with the two first rules ahead and rejects a bad mode, which no other function does :: reuse-receipt: a3ebbf6dbc1431fa :: search: rs-06e1a25008
REUSE-OUTCOME a3ebbf6dbc1431fa :: rs-06e1a25008 :: WROTE_NEW returns the live rules in reading order :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```
