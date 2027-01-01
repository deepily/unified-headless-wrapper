# Reuse records of the older functions of `gate_rules`

Reviewer: Rachel. Head read: `15ae6d7`. Rulings rest on the source; no capability page was read.

## `gate_rules.build_call_table`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_call_table :: rs-2e24f6bb07 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_match_rule :: RELATED :: parts it calls
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_call_table :: rs-2e24f6bb07 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.build_failed_match :: RELATED :: parts it calls
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_call_table :: rs-2e24f6bb07 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not build a call's rule table
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_call_table :: rs-2e24f6bb07 :: unified-headless-wrapper-builder:uhw_kernel.control_api.require_gate_caller :: UNRELATED :: does not build a call's rule table
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_call_table :: rs-2e24f6bb07 :: unified-headless-wrapper-builder:uhw_kernel.caller_word.find_refused_pair :: UNRELATED :: does not build a call's rule table
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_call_table :: rs-2e24f6bb07 :: unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.requires_every_safeguard :: UNRELATED :: does not build a call's rule table
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_call_table :: rs-2e24f6bb07 :: unified-headless-wrapper-builder:uhw_kernel.capacity.decide_uncapped_disposition :: UNRELATED :: does not build a call's rule table
RULING unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_call_table :: DISTINCT it appends one rule for each match to the start's rules and fails closed on unread lines, which no other function does :: reuse-receipt: 12aa5576e5201012 :: search: rs-2e24f6bb07
REUSE-OUTCOME 12aa5576e5201012 :: rs-2e24f6bb07 :: WROTE_NEW returns the call's own table :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `gate_rules.build_consult`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_consult :: rs-68b15c405c :: unified-headless-wrapper-builder:uhw_kernel.gate.Rule :: UNRELATED :: does not consult the ticket store
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_consult :: rs-68b15c405c :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.Ticket :: RELATED :: the ticket and the text it uses
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_consult :: rs-68b15c405c :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_ticket_text :: RELATED :: the ticket and the text it uses
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_consult :: rs-68b15c405c :: unified-headless-wrapper-builder:uhw_kernel.gate.decide :: RELATED :: calls the consult function it builds
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_consult :: rs-68b15c405c :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_rules :: RELATED :: its callers
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_consult :: rs-68b15c405c :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_match_rule :: RELATED :: its callers
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_consult :: rs-68b15c405c :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not consult the ticket store
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_consult :: rs-68b15c405c :: unified-headless-wrapper-builder:uhw_kernel.lupin_client.read_approver_accounts :: UNRELATED :: does not consult the ticket store
RULING unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_consult :: DISTINCT it builds the consult function that finds, opens and spends a ticket, which no other function does :: reuse-receipt: 25934a4b534f07ba :: search: rs-68b15c405c
REUSE-OUTCOME 25934a4b534f07ba :: rs-68b15c405c :: WROTE_NEW returns consult with the four ticket states :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `gate_rules.build_gate_call`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_gate_call :: rs-cd20a063ee :: unified-headless-wrapper-builder:uhw_kernel.builtin_tools.build_gate_shapes :: RELATED :: parts it calls
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_gate_call :: rs-cd20a063ee :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.GateCall :: RELATED :: the type it builds
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_gate_call :: rs-cd20a063ee :: unified-headless-wrapper-builder:uhw_kernel.engines.jetski_family.map_tool_call :: UNRELATED :: does not build a gate call
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_gate_call :: rs-cd20a063ee :: unified-headless-wrapper-builder:uhw_kernel.builtin_tools.get_neutral_name :: UNRELATED :: does not build a gate call
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_gate_call :: rs-cd20a063ee :: unified-headless-wrapper-builder:uhw_kernel.builtin_tools.map_tool_call :: RELATED :: parts it calls
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_gate_call :: rs-cd20a063ee :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_acts :: RELATED :: parts it calls
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_gate_call :: rs-cd20a063ee :: unified-headless-wrapper-builder:uhw_kernel.builtin_tools.is_known_to_gate :: UNRELATED :: does not build a gate call
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_gate_call :: rs-cd20a063ee :: unified-headless-wrapper-builder:uhw_kernel.api.refuse_unknown_engine :: UNRELATED :: does not build a gate call
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_gate_call :: rs-cd20a063ee :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading :: UNRELATED :: does not build a gate call
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_gate_call :: rs-cd20a063ee :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_command_texts :: RELATED :: parts it calls
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_gate_call :: rs-cd20a063ee :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager.__init__ :: UNRELATED :: does not build a gate call
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_gate_call :: rs-cd20a063ee :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not build a gate call
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_gate_call :: rs-cd20a063ee :: unified-headless-wrapper-builder:uhw_kernel.cli.main :: UNRELATED :: does not build a gate call
RULING unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_gate_call :: DISTINCT it assembles the GateCall from the shapes, the mapped call and optionally its acts, which no other function does :: reuse-receipt: 60ec71e27704d6ef :: search: rs-cd20a063ee
REUSE-OUTCOME 60ec71e27704d6ef :: rs-cd20a063ee :: WROTE_NEW returns one GateCall the rules read :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `gate_rules.build_match_rule`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_match_rule :: rs-fbaca9da90 :: unified-headless-wrapper-builder:uhw_kernel.gate.Rule :: RELATED :: the types it maps between
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_match_rule :: rs-fbaca9da90 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_call_table :: RELATED :: its caller
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_match_rule :: rs-fbaca9da90 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.RuleMatch :: RELATED :: the types it maps between
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_match_rule :: rs-fbaca9da90 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_consult :: RELATED :: it calls this for an ask
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_match_rule :: rs-fbaca9da90 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_rules :: UNRELATED :: does not build a rule from a match
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_match_rule :: rs-fbaca9da90 :: unified-headless-wrapper-builder:uhw_kernel.outbound_rules.resolve_documents :: UNRELATED :: does not build a rule from a match
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_match_rule :: rs-fbaca9da90 :: unified-headless-wrapper-builder:uhw_kernel.engine_account.classify_error :: UNRELATED :: does not build a rule from a match
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_match_rule :: rs-fbaca9da90 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_ticket_text :: UNRELATED :: does not build a rule from a match
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_match_rule :: rs-fbaca9da90 :: unified-headless-wrapper-builder:uhw_kernel.lupin_client.build_status_sentence :: UNRELATED :: does not build a rule from a match
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_match_rule :: rs-fbaca9da90 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.read_available :: UNRELATED :: does not build a rule from a match
RULING unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_match_rule :: DISTINCT it turns one trust gate match into a Rule with its own text and consult, which no other function does :: reuse-receipt: 3fa4594844719434 :: search: rs-fbaca9da90
REUSE-OUTCOME 3fa4594844719434 :: rs-fbaca9da90 :: WROTE_NEW returns the Rule bound to the match :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `gate_rules.build_question`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_question :: rs-c1d6c49bb5 :: unified-headless-wrapper-builder:uhw_kernel.gate.Rule :: UNRELATED :: does not word a ticket's question
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_question :: rs-c1d6c49bb5 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_history_key :: UNRELATED :: does not word a ticket's question
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_question :: rs-c1d6c49bb5 :: unified-headless-wrapper-builder:uhw_kernel.persona_name.get_display_name :: UNRELATED :: does not word a ticket's question
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_question :: rs-c1d6c49bb5 :: unified-headless-wrapper-builder:uhw_kernel.lupin_client.read_approver_accounts :: UNRELATED :: does not word a ticket's question
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_question :: rs-c1d6c49bb5 :: unified-headless-wrapper-builder:uhw_kernel.credential_invariants.check_credential_invariants :: UNRELATED :: does not word a ticket's question
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_question :: rs-c1d6c49bb5 :: unified-headless-wrapper-builder:uhw_kernel.credential_invariants.check_sign_in :: UNRELATED :: does not word a ticket's question
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_question :: rs-c1d6c49bb5 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_consult :: RELATED :: its caller
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_question :: rs-c1d6c49bb5 :: unified-headless-wrapper-builder:uhw_kernel.session.SessionCollaborators :: UNRELATED :: does not word a ticket's question
RULING unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_question :: DISTINCT it words the approver's question for an ask ticket, which no other function does :: reuse-receipt: 170819c355a40f5b :: search: rs-c1d6c49bb5
REUSE-OUTCOME 170819c355a40f5b :: rs-c1d6c49bb5 :: WROTE_NEW returns the role, persona, rule and act ending in Allow :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```
