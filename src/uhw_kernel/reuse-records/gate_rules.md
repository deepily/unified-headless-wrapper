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

## `gate_rules.build_rules`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_rules :: rs-445cf4c8f3 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_gate_wiring :: RELATED :: its caller
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_rules :: rs-445cf4c8f3 :: unified-headless-wrapper-builder:uhw_kernel.gate.order_rules :: RELATED :: orders the table it returns
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_rules :: rs-445cf4c8f3 :: unified-headless-wrapper-builder:uhw_kernel.gate.Rule :: UNRELATED :: does not build the rule table
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_rules :: rs-445cf4c8f3 :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading :: UNRELATED :: does not build the rule table
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_rules :: rs-445cf4c8f3 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_line_rules :: RELATED :: parts it uses or that extend the table per call
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_rules :: rs-445cf4c8f3 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_consult :: RELATED :: parts it uses or that extend the table per call
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_rules :: rs-445cf4c8f3 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_contract :: UNRELATED :: does not build the rule table
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_rules :: rs-445cf4c8f3 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_credential_read :: UNRELATED :: does not build the rule table
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_rules :: rs-445cf4c8f3 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.Ticket :: UNRELATED :: does not build the rule table
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_rules :: rs-445cf4c8f3 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_call_table :: RELATED :: parts it uses or that extend the table per call
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_rules :: rs-445cf4c8f3 :: unified-headless-wrapper-builder:uhw_kernel.credential_invariants.check_credential_invariants :: UNRELATED :: does not build the rule table
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_rules :: rs-445cf4c8f3 :: unified-headless-wrapper-builder:uhw_kernel.credential_invariants.list_credential_paths :: UNRELATED :: does not build the rule table
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_rules :: rs-445cf4c8f3 :: unified-headless-wrapper-builder:uhw_kernel.lupin_listener.BaseWebSocketListener._login :: UNRELATED :: does not build the rule table
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_rules :: rs-445cf4c8f3 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_credential_print :: UNRELATED :: does not build the rule table
RULING unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_rules :: DISTINCT it writes out the start's rule table for this kernel in order, which no other function does :: reuse-receipt: 93e10e13f3b11e11 :: search: rs-445cf4c8f3
REUSE-OUTCOME 93e10e13f3b11e11 :: rs-445cf4c8f3 :: WROTE_NEW returns the rules for the deciding reader :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `gate_rules.build_ticket_text`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_ticket_text :: rs-07c14073d5 :: unified-headless-wrapper-builder:uhw_kernel.gate.decide :: RELATED :: passes the text on
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_ticket_text :: rs-07c14073d5 :: unified-headless-wrapper-builder:uhw_kernel.gate.Rule :: UNRELATED :: does not word a ticket's state
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_ticket_text :: rs-07c14073d5 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_own_task :: UNRELATED :: does not word a ticket's state
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_ticket_text :: rs-07c14073d5 :: unified-headless-wrapper-builder:uhw_kernel.gate.build_refusal_text :: RELATED :: words a refusal by rule mode, not a ticket's state
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_ticket_text :: rs-07c14073d5 :: unified-headless-wrapper-builder:uhw_kernel.lupin_client.build_status_sentence :: UNRELATED :: does not word a ticket's state
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_ticket_text :: rs-07c14073d5 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not word a ticket's state
RULING unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_ticket_text :: DISTINCT it words each ticket state for the persona, which no other function does :: reuse-receipt: f633046363e95f6c :: search: rs-07c14073d5
REUSE-OUTCOME f633046363e95f6c :: rs-07c14073d5 :: WROTE_NEW returns the opened, pending, used or refused text :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `gate_rules.build_unknown_tool_reason`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_unknown_tool_reason :: rs-2033a044f7 :: unified-headless-wrapper-builder:uhw_kernel.builtin_tools.find_instead_entry :: RELATED :: give or build the instead entry it reads
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_unknown_tool_reason :: rs-2033a044f7 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_unknown_tool :: RELATED :: its caller
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_unknown_tool_reason :: rs-2033a044f7 :: unified-headless-wrapper-builder:uhw_kernel.builtin_tools.Tool :: UNRELATED :: does not word an unknown tool's refusal
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_unknown_tool_reason :: rs-2033a044f7 :: unified-headless-wrapper-builder:uhw_kernel.builtin_tools.build_instead :: RELATED :: give or build the instead entry it reads
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_unknown_tool_reason :: rs-2033a044f7 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not word an unknown tool's refusal
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_unknown_tool_reason :: rs-2033a044f7 :: unified-headless-wrapper-builder:uhw_kernel.control_api.find_version_refusal :: UNRELATED :: does not word an unknown tool's refusal
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_unknown_tool_reason :: rs-2033a044f7 :: unified-headless-wrapper-builder:uhw_kernel.control_api.decide_interrupt :: UNRELATED :: does not word an unknown tool's refusal
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_unknown_tool_reason :: rs-2033a044f7 :: unified-headless-wrapper-builder:uhw_kernel.engine_account.get_pool_name :: UNRELATED :: does not word an unknown tool's refusal
RULING unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_unknown_tool_reason :: DISTINCT it words the unknown-tool refusal with what to use instead, which no other function does :: reuse-receipt: 4326c0bf9948a517 :: search: rs-2033a044f7
REUSE-OUTCOME 4326c0bf9948a517 :: rs-2033a044f7 :: WROTE_NEW returns the sentence naming the tool and the alternative :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `gate_rules.find_command_texts`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_command_texts :: rs-51627328f3 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.GateCall :: UNRELATED :: does not list a call's command lines
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_command_texts :: rs-51627328f3 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_shape_acts :: RELATED :: use these lines
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_command_texts :: rs-51627328f3 :: unified-headless-wrapper-builder:uhw_kernel.command_parts.list_handed_texts :: UNRELATED :: does not list a call's command lines
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_command_texts :: rs-51627328f3 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_command_parts :: RELATED :: returns the parts of acts already read, not the raw lines
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_command_texts :: rs-51627328f3 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_gate_call :: RELATED :: use these lines
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_command_texts :: rs-51627328f3 :: unified-headless-wrapper-builder:uhw_kernel.command_parts.find_shell_text :: UNRELATED :: does not list a call's command lines
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_command_texts :: rs-51627328f3 :: unified-headless-wrapper-builder:uhw_kernel.builtin_tools.build_gate_shapes :: UNRELATED :: does not list a call's command lines
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_command_texts :: rs-51627328f3 :: unified-headless-wrapper-builder:uhw_kernel.command_parts.list_judged_parts :: UNRELATED :: does not list a call's command lines
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_command_texts :: rs-51627328f3 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_judged_shapes :: RELATED :: it calls this for the shapes
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_command_texts :: rs-51627328f3 :: unified-headless-wrapper-builder:uhw_kernel.command_parts.list_program_words :: UNRELATED :: does not list a call's command lines
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_command_texts :: rs-51627328f3 :: unified-headless-wrapper-builder:uhw_kernel.session.SessionCollaborators :: UNRELATED :: does not list a call's command lines
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_command_texts :: rs-51627328f3 :: unified-headless-wrapper-builder:uhw_kernel.cli.main :: UNRELATED :: does not list a call's command lines
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_command_texts :: rs-51627328f3 :: unified-headless-wrapper-builder:uhw_kernel.scope_ending.end_scopes_at_start :: UNRELATED :: does not list a call's command lines
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_command_texts :: rs-51627328f3 :: unified-headless-wrapper-builder:uhw_kernel.engines.jetski_family.build_launch_line :: UNRELATED :: does not list a call's command lines
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_command_texts :: rs-51627328f3 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_kill_key :: UNRELATED :: does not list a call's command lines
RULING unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_command_texts :: DISTINCT it collects the non-empty command lines of a call's judged shell shapes, which no other function does :: reuse-receipt: e8634ed474c0fe43 :: search: rs-51627328f3
REUSE-OUTCOME e8634ed474c0fe43 :: rs-51627328f3 :: WROTE_NEW returns the command strings in order :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `gate_rules.find_command_verb`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_command_verb :: rs-f0046b1cc5 :: unified-headless-wrapper-builder:uhw_kernel.command_parts.list_program_words :: RELATED :: names the program words of a part, without verbs
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_command_verb :: rs-f0046b1cc5 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_command_parts :: UNRELATED :: does not find a program's verb
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_command_verb :: rs-f0046b1cc5 :: unified-headless-wrapper-builder:uhw_kernel.command_parts.split_outside_quotes :: UNRELATED :: does not find a program's verb
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_command_verb :: rs-f0046b1cc5 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_git_arguments :: RELATED :: finds git's subcommand and arguments by git's own option rules
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_command_verb :: rs-f0046b1cc5 :: unified-headless-wrapper-builder:uhw_kernel.command_parts.list_judged_parts :: UNRELATED :: does not find a program's verb
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_command_verb :: rs-f0046b1cc5 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_strings :: UNRELATED :: does not find a program's verb
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_command_verb :: rs-f0046b1cc5 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_command_texts :: UNRELATED :: does not find a program's verb
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_command_verb :: rs-f0046b1cc5 :: unified-headless-wrapper-builder:uhw_kernel.cli.read_options :: UNRELATED :: does not find a program's verb
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_command_verb :: rs-f0046b1cc5 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_acts :: UNRELATED :: does not find a program's verb
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_command_verb :: rs-f0046b1cc5 :: unified-headless-wrapper-builder:uhw_kernel.session.SessionCollaborators :: UNRELATED :: does not find a program's verb
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_command_verb :: rs-f0046b1cc5 :: unified-headless-wrapper-builder:uhw_kernel.cli.main :: UNRELATED :: does not find a program's verb
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_command_verb :: rs-f0046b1cc5 :: unified-headless-wrapper-builder:uhw_kernel.scope_ending.end_scopes_at_start :: UNRELATED :: does not find a program's verb
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_command_verb :: rs-f0046b1cc5 :: unified-headless-wrapper-builder:uhw_kernel.engines.jetski_family.build_launch_line :: UNRELATED :: does not find a program's verb
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_command_verb :: rs-f0046b1cc5 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_kill_key :: UNRELATED :: does not find a program's verb
RULING unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_command_verb :: DISTINCT it finds the first listed verb after a named program among the words, which no other function does :: reuse-receipt: 870e66fa6abec2d0 :: search: rs-f0046b1cc5
REUSE-OUTCOME 870e66fa6abec2d0 :: rs-f0046b1cc5 :: WROTE_NEW returns that verb or None :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `gate_rules.find_container_names`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_container_names :: rs-7d846e6cf2 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_command_parts :: UNRELATED :: does not list a removal's container names
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_container_names :: rs-7d846e6cf2 :: unified-headless-wrapper-builder:uhw_kernel.cli.read_options :: UNRELATED :: does not list a removal's container names
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_container_names :: rs-7d846e6cf2 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_command_verb :: RELATED :: finds a verb after a program, not the words after it
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_container_names :: rs-7d846e6cf2 :: unified-headless-wrapper-builder:uhw_kernel.command_parts.list_program_words :: UNRELATED :: does not list a removal's container names
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_container_names :: rs-7d846e6cf2 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_command_texts :: UNRELATED :: does not list a removal's container names
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_container_names :: rs-7d846e6cf2 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_acts :: UNRELATED :: does not list a removal's container names
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_container_names :: rs-7d846e6cf2 :: unified-headless-wrapper-builder:uhw_kernel.command_parts.list_judged_parts :: UNRELATED :: does not list a removal's container names
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_container_names :: rs-7d846e6cf2 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_strings :: UNRELATED :: does not list a removal's container names
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_container_names :: rs-7d846e6cf2 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_container_roles :: RELATED :: names roles among all words, not the names after rm
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_container_names :: rs-7d846e6cf2 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_kill_key :: UNRELATED :: does not list a removal's container names
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_container_names :: rs-7d846e6cf2 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_database_command :: UNRELATED :: does not list a removal's container names
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_container_names :: rs-7d846e6cf2 :: unified-headless-wrapper-builder:uhw_kernel.restart_guard.build_container_reading_command :: UNRELATED :: does not list a removal's container names
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_container_names :: rs-7d846e6cf2 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_entered_roles :: UNRELATED :: does not list a removal's container names
RULING unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_container_names :: DISTINCT it returns the non-option words after rm, which no other function does :: reuse-receipt: effc6933029388dc :: search: rs-7d846e6cf2
REUSE-OUTCOME effc6933029388dc :: rs-7d846e6cf2 :: WROTE_NEW returns the container names a removal names, or empty :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `gate_rules.find_container_roles`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_container_roles :: rs-f2946d356c :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_command_parts :: UNRELATED :: does not find container roles
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_container_roles :: rs-f2946d356c :: unified-headless-wrapper-builder:uhw_kernel.command_parts.list_program_words :: UNRELATED :: does not find container roles
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_container_roles :: rs-f2946d356c :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_entered_roles :: RELATED :: callers that ask which of these are entered or stopped
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_container_roles :: rs-f2946d356c :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_stopped_roles :: RELATED :: callers that ask which of these are entered or stopped
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_container_roles :: rs-f2946d356c :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_container_names :: RELATED :: returns the words after rm, not roles
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_container_roles :: rs-f2946d356c :: unified-headless-wrapper-builder:uhw_kernel.command_parts.split_outside_quotes :: UNRELATED :: does not find container roles
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_container_roles :: rs-f2946d356c :: unified-headless-wrapper-builder:uhw_kernel.command_parts.list_judged_parts :: UNRELATED :: does not find container roles
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_container_roles :: rs-f2946d356c :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_command_texts :: UNRELATED :: does not find container roles
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_container_roles :: rs-f2946d356c :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_kill_key :: UNRELATED :: does not find container roles
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_container_roles :: rs-f2946d356c :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_database_command :: UNRELATED :: does not find container roles
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_container_roles :: rs-f2946d356c :: unified-headless-wrapper-builder:uhw_kernel.restart_guard.build_container_reading_command :: UNRELATED :: does not find container roles
RULING unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_container_roles :: DISTINCT it names the Lupin container roles whose names appear among the words, which no other function does :: reuse-receipt: 0a242405f51df13e :: search: rs-f2946d356c
REUSE-OUTCOME 0a242405f51df13e :: rs-f2946d356c :: WROTE_NEW returns roles in the table's order :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `gate_rules.find_folder_of`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_folder_of :: rs-1d4ec44f1e :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_work_folder :: RELATED :: calls this function with the row's workspace
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_folder_of :: rs-1d4ec44f1e :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.GateCall :: RELATED :: the call it reads
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_folder_of :: rs-1d4ec44f1e :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.__init__ :: UNRELATED :: does not find a call's folder
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_folder_of :: rs-1d4ec44f1e :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.read_evidence :: UNRELATED :: does not find a call's folder
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_folder_of :: rs-1d4ec44f1e :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.run :: UNRELATED :: does not find a call's folder
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_folder_of :: rs-1d4ec44f1e :: unified-headless-wrapper-builder:uhw_kernel.vetting_trial.build_run_directory :: UNRELATED :: does not find a call's folder
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_folder_of :: rs-1d4ec44f1e :: unified-headless-wrapper-builder:uhw_kernel.launch.build_launch :: UNRELATED :: does not find a call's folder
RULING unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_folder_of :: DISTINCT it takes the folder from the call's shell shapes, else the workspace given, which find_work_folder and the gate reading share :: reuse-receipt: 42a3100ca947a0e0 :: search: rs-1d4ec44f1e
REUSE-OUTCOME 42a3100ca947a0e0 :: rs-1d4ec44f1e :: WROTE_NEW returns the first shape's cwd or the workspace :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `gate_rules.find_git_arguments`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_git_arguments :: rs-aadf0a5367 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_command_parts :: UNRELATED :: does not find git's arguments
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_git_arguments :: rs-aadf0a5367 :: unified-headless-wrapper-builder:uhw_kernel.cli.read_options :: UNRELATED :: does not find git's arguments
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_git_arguments :: rs-aadf0a5367 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_command_texts :: UNRELATED :: does not find git's arguments
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_git_arguments :: rs-aadf0a5367 :: unified-headless-wrapper-builder:uhw_kernel.command_parts.list_judged_parts :: UNRELATED :: does not find git's arguments
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_git_arguments :: rs-aadf0a5367 :: unified-headless-wrapper-builder:uhw_kernel.command_parts.list_program_words :: UNRELATED :: does not find git's arguments
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_git_arguments :: rs-aadf0a5367 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_acts :: UNRELATED :: does not find git's arguments
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_git_arguments :: rs-aadf0a5367 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_strings :: UNRELATED :: does not find git's arguments
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_git_arguments :: rs-aadf0a5367 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_command_verb :: RELATED :: finds a listed verb after a program without git's option rules
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_git_arguments :: rs-aadf0a5367 :: unified-headless-wrapper-builder:uhw_kernel.credential_rules.split_command :: UNRELATED :: does not find git's arguments
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_git_arguments :: rs-aadf0a5367 :: unified-headless-wrapper-builder:uhw_kernel.command_parts.split_words :: UNRELATED :: does not find git's arguments
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_git_arguments :: rs-aadf0a5367 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager._override_configuration :: UNRELATED :: does not find git's arguments
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_git_arguments :: rs-aadf0a5367 :: unified-headless-wrapper-builder:uhw_kernel.builtin_tools.build_gate_shapes :: UNRELATED :: does not find git's arguments
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_git_arguments :: rs-aadf0a5367 :: unified-headless-wrapper-builder:uhw_kernel.builtin_tools.map_tool_call :: UNRELATED :: does not find git's arguments
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_git_arguments :: rs-aadf0a5367 :: unified-headless-wrapper-builder:uhw_kernel.cli.main :: UNRELATED :: does not find git's arguments
RULING unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_git_arguments :: DISTINCT it finds git's subcommand and arguments past git's own options, which no other function does :: reuse-receipt: 9f30253f1a707f2e :: search: rs-aadf0a5367
REUSE-OUTCOME 9f30253f1a707f2e :: rs-aadf0a5367 :: WROTE_NEW returns the words after git or None :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `gate_rules.find_history_act`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_history_act :: rs-cd1416236c :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_history_key :: RELATED :: callers that key and word the act
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_history_act :: rs-cd1416236c :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_git_arguments :: RELATED :: it calls this first
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_history_act :: rs-cd1416236c :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_command_texts :: UNRELATED :: does not classify a history rewrite
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_history_act :: rs-cd1416236c :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_command_verb :: UNRELATED :: does not classify a history rewrite
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_history_act :: rs-cd1416236c :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_command_parts :: UNRELATED :: does not classify a history rewrite
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_history_act :: rs-cd1416236c :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_history :: RELATED :: callers that key and word the act
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_history_act :: rs-cd1416236c :: unified-headless-wrapper-builder:uhw_kernel.cli.read_options :: UNRELATED :: does not classify a history rewrite
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_history_act :: rs-cd1416236c :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_shape_acts :: UNRELATED :: does not classify a history rewrite
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_history_act :: rs-cd1416236c :: unified-headless-wrapper-builder:uhw_kernel.command_parts.list_program_words :: UNRELATED :: does not classify a history rewrite
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_history_act :: rs-cd1416236c :: unified-headless-wrapper-builder:uhw_kernel.command_parts.split_outside_quotes :: UNRELATED :: does not classify a history rewrite
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_history_act :: rs-cd1416236c :: unified-headless-wrapper-builder:uhw_kernel.session.SessionCollaborators :: UNRELATED :: does not classify a history rewrite
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_history_act :: rs-cd1416236c :: unified-headless-wrapper-builder:uhw_kernel.cli.main :: UNRELATED :: does not classify a history rewrite
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_history_act :: rs-cd1416236c :: unified-headless-wrapper-builder:uhw_kernel.scope_ending.end_scopes_at_start :: UNRELATED :: does not classify a history rewrite
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_history_act :: rs-cd1416236c :: unified-headless-wrapper-builder:uhw_kernel.engines.jetski_family.build_launch_line :: UNRELATED :: does not classify a history rewrite
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_history_act :: rs-cd1416236c :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_kill_key :: UNRELATED :: does not classify a history rewrite
RULING unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_history_act :: DISTINCT it classifies a git command as one of the history-rewriting acts with its target, which no other function does :: reuse-receipt: 6e05c1629e9c81cd :: search: rs-cd1416236c
REUSE-OUTCOME 6e05c1629e9c81cd :: rs-cd1416236c :: WROTE_NEW returns the act and target or None :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `gate_rules.find_history_key`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_history_key :: rs-8ca0767b3f :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_history_act :: RELATED :: parts it calls
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_history_key :: rs-8ca0767b3f :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_command_parts :: RELATED :: parts it calls
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_history_key :: rs-8ca0767b3f :: unified-headless-wrapper-builder:uhw_kernel.command_parts.list_judged_parts :: UNRELATED :: does not key a history rewrite
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_history_key :: rs-8ca0767b3f :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.GateCall :: UNRELATED :: does not key a history rewrite
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_history_key :: rs-8ca0767b3f :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_command_texts :: RELATED :: read the same call into lines, parts and shapes
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_history_key :: rs-8ca0767b3f :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_shape_acts :: RELATED :: read the same call into lines, parts and shapes
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_history_key :: rs-8ca0767b3f :: unified-headless-wrapper-builder:uhw_kernel.command_parts.list_handed_texts :: UNRELATED :: does not key a history rewrite
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_history_key :: rs-8ca0767b3f :: unified-headless-wrapper-builder:uhw_kernel.command_parts.split_outside_quotes :: UNRELATED :: does not key a history rewrite
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_history_key :: rs-8ca0767b3f :: unified-headless-wrapper-builder:uhw_kernel.command_parts.find_shell_text :: UNRELATED :: does not key a history rewrite
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_history_key :: rs-8ca0767b3f :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_judged_shapes :: RELATED :: read the same call into lines, parts and shapes
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_history_key :: rs-8ca0767b3f :: unified-headless-wrapper-builder:uhw_kernel.reported_model.compare_with_request :: UNRELATED :: does not key a history rewrite
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_history_key :: rs-8ca0767b3f :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.load_context_windows :: UNRELATED :: does not key a history rewrite
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_history_key :: rs-8ca0767b3f :: unified-headless-wrapper-builder:uhw_kernel.config.engine_account_settings.AccountSettings :: UNRELATED :: does not key a history rewrite
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_history_key :: rs-8ca0767b3f :: unified-headless-wrapper-builder:uhw_kernel.config.engine_account_settings.load_prices :: UNRELATED :: does not key a history rewrite
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_history_key :: rs-8ca0767b3f :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_ticket_text :: UNRELATED :: does not key a history rewrite
RULING unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_history_key :: DISTINCT it builds the approval key of a call's first history rewrite, which no other function does :: reuse-receipt: 2570de1bf2524948 :: search: rs-8ca0767b3f
REUSE-OUTCOME 2570de1bf2524948 :: rs-8ca0767b3f :: WROTE_NEW returns the rule, folder, act and target or None :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `gate_rules.find_kill_key`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_kill_key :: rs-c14b3014b6 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_stopped_roles :: RELATED :: parts it calls
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_kill_key :: rs-c14b3014b6 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_own_task :: RELATED :: parts it calls
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_kill_key :: rs-c14b3014b6 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_container_names :: RELATED :: parts it calls
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_kill_key :: rs-c14b3014b6 :: unified-headless-wrapper-builder:uhw_kernel.builtin_tools.build_gate_shapes :: UNRELATED :: does not key a kill
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_kill_key :: rs-c14b3014b6 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_process_stop_scoped :: RELATED :: parts it calls
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_kill_key :: rs-c14b3014b6 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_part_programs :: RELATED :: parts it calls
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_kill_key :: rs-c14b3014b6 :: unified-headless-wrapper-builder:uhw_kernel.gate.Rule :: UNRELATED :: does not key a kill
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_kill_key :: rs-c14b3014b6 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_rules :: RELATED :: binds it into the kill rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_kill_key :: rs-c14b3014b6 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_container_roles :: RELATED :: parts it calls
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_kill_key :: rs-c14b3014b6 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.GateCall :: UNRELATED :: does not key a kill
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_kill_key :: rs-c14b3014b6 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_entered_roles :: UNRELATED :: does not key a kill
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_kill_key :: rs-c14b3014b6 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not key a kill
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_kill_key :: rs-c14b3014b6 :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_message_from_frame :: UNRELATED :: does not key a kill
RULING unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_kill_key :: DISTINCT it finds the first stop in a call across tasks, processes, units and containers and keys it, which no other function does :: reuse-receipt: 6ea091dede300694 :: search: rs-c14b3014b6
REUSE-OUTCOME 6ea091dede300694 :: rs-c14b3014b6 :: WROTE_NEW returns the kill key or None :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `gate_rules.find_shapes`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_shapes :: rs-0c2b4758b7 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.GateCall :: RELATED :: the type and the builder of the shapes
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_shapes :: rs-0c2b4758b7 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_shape_acts :: RELATED :: walks the shapes with their acts
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_shapes :: rs-0c2b4758b7 :: unified-headless-wrapper-builder:uhw_kernel.builtin_tools.build_gate_shapes :: RELATED :: the type and the builder of the shapes
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_shapes :: rs-0c2b4758b7 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_gate_call :: UNRELATED :: does not filter shapes by name
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_shapes :: rs-0c2b4758b7 :: unified-headless-wrapper-builder:uhw_kernel.registry.Registry.load :: UNRELATED :: does not filter shapes by name
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_shapes :: rs-0c2b4758b7 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not filter shapes by name
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_shapes :: rs-0c2b4758b7 :: unified-headless-wrapper-builder:uhw_kernel.admission.admit :: UNRELATED :: does not filter shapes by name
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_shapes :: rs-0c2b4758b7 :: unified-headless-wrapper-builder:uhw_kernel.capacity.check_capacity :: UNRELATED :: does not filter shapes by name
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_shapes :: rs-0c2b4758b7 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.decide_failed_launch :: UNRELATED :: does not filter shapes by name
RULING unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_shapes :: DISTINCT it filters a call's shapes by name, which no other function does :: reuse-receipt: aa636d5024ec77ec :: search: rs-0c2b4758b7
REUSE-OUTCOME aa636d5024ec77ec :: rs-0c2b4758b7 :: WROTE_NEW returns the matching shapes in order :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `gate_rules.find_work_folder`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_work_folder :: rs-509b593e50 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_folder_of :: RELATED :: it calls this and does the work there
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_work_folder :: rs-509b593e50 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_persona_directory :: RELATED :: locate a persona's settings folder, another folder
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_work_folder :: rs-509b593e50 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.PersonaBounds :: UNRELATED :: does not find a rule's command folder
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_work_folder :: rs-509b593e50 :: unified-headless-wrapper-builder:uhw_kernel.manifest.get_persona_directory :: RELATED :: locate a persona's settings folder, another folder
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_work_folder :: rs-509b593e50 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.find_main_checkout_of :: UNRELATED :: does not find a rule's command folder
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_work_folder :: rs-509b593e50 :: unified-headless-wrapper-builder:uhw_kernel.builtin_tools.build_gate_shapes :: UNRELATED :: does not find a rule's command folder
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_work_folder :: rs-509b593e50 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.run :: UNRELATED :: does not find a rule's command folder
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_work_folder :: rs-509b593e50 :: unified-headless-wrapper-builder:uhw_kernel.vetting_trial.build_run_directory :: UNRELATED :: does not find a rule's command folder
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_work_folder :: rs-509b593e50 :: unified-headless-wrapper-builder:uhw_kernel.launch.build_launch :: UNRELATED :: does not find a rule's command folder
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_work_folder :: rs-509b593e50 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_session :: UNRELATED :: does not find a rule's command folder
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_work_folder :: rs-509b593e50 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.play :: UNRELATED :: does not find a rule's command folder
RULING unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_work_folder :: DISTINCT it supplies the row's workspace to find_folder_of for the rules that hold a row :: reuse-receipt: 6eb825e12b59161d :: search: rs-509b593e50
REUSE-OUTCOME 6eb825e12b59161d :: rs-509b593e50 :: WROTE_NEW returns the call's folder or the workspace :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `gate_rules.is_database_command`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_database_command :: rs-1be71ef58c :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_database :: RELATED :: the rule that uses it
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_database_command :: rs-1be71ef58c :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_command_verb :: RELATED :: parts it calls
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_database_command :: rs-1be71ef58c :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_command_parts :: UNRELATED :: does not test a command for database reach
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_database_command :: rs-1be71ef58c :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_container_roles :: RELATED :: parts it calls
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_database_command :: rs-1be71ef58c :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_entered_roles :: RELATED :: parts it calls
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_database_command :: rs-1be71ef58c :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_command_texts :: UNRELATED :: does not test a command for database reach
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_database_command :: rs-1be71ef58c :: unified-headless-wrapper-builder:uhw_kernel.command_parts.list_handed_texts :: UNRELATED :: does not test a command for database reach
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_database_command :: rs-1be71ef58c :: unified-headless-wrapper-builder:uhw_kernel.command_parts.list_judged_parts :: UNRELATED :: does not test a command for database reach
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_database_command :: rs-1be71ef58c :: unified-headless-wrapper-builder:uhw_kernel.command_parts.list_program_words :: UNRELATED :: does not test a command for database reach
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_database_command :: rs-1be71ef58c :: unified-headless-wrapper-builder:uhw_kernel.command_parts.list_programs :: UNRELATED :: does not test a command for database reach
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_database_command :: rs-1be71ef58c :: unified-headless-wrapper-builder:uhw_kernel.restart_guard.parse_container_reading :: UNRELATED :: does not test a command for database reach
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_database_command :: rs-1be71ef58c :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not test a command for database reach
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_database_command :: rs-1be71ef58c :: unified-headless-wrapper-builder:uhw_kernel.control_api.create_application :: UNRELATED :: does not test a command for database reach
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_database_command :: rs-1be71ef58c :: unified-headless-wrapper-builder:uhw_kernel.registry.Registry.__init__ :: UNRELATED :: does not test a command for database reach
RULING unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_database_command :: DISTINCT it decides whether one command reaches the database, which no other function does :: reuse-receipt: 4894426577d391b0 :: search: rs-1be71ef58c
REUSE-OUTCOME 4894426577d391b0 :: rs-1be71ef58c :: WROTE_NEW checks clients, alembic downgrade, database containers and destructive SQL :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `gate_rules.is_engine_login`

`fetch_similar` refused to send this definition (`EXCLUDED_SENSITIVE_CONTENT`), so there is no receipt; the search is keyed on the entry.

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_engine_login :: rs-d365dfbab6 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not detect an engine login command
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_engine_login :: rs-d365dfbab6 :: unified-headless-wrapper-builder:uhw_kernel.scope_ending.end_scopes_at_start :: UNRELATED :: does not detect an engine login command
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_engine_login :: rs-d365dfbab6 :: unified-headless-wrapper-builder:uhw_kernel.cli.main :: UNRELATED :: does not detect an engine login command
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_engine_login :: rs-d365dfbab6 :: unified-headless-wrapper-builder:uhw_kernel.scope_ending.free_scope_name :: UNRELATED :: does not detect an engine login command
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_engine_login :: rs-d365dfbab6 :: unified-headless-wrapper-builder:uhw_kernel.session.SessionCollaborators :: UNRELATED :: does not detect an engine login command
RULING unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_engine_login :: DISTINCT it finds the engine's binary run with a login word, which no candidate does :: reuse-receipt: excluded :: search: rs-d365dfbab6
REUSE-OUTCOME excluded :: rs-d365dfbab6 :: WROTE_NEW unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_engine_login returns True for login, logout or auth after a binary name :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `gate_rules.is_kernel_stop`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_kernel_stop :: rs-7a86003d1a :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_kill_key :: RELATED :: find or word any stop, not the kernel's own
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_kernel_stop :: rs-7a86003d1a :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_command_verb :: RELATED :: it calls this
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_kernel_stop :: rs-7a86003d1a :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_liveness :: RELATED :: the rule that uses it
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_kernel_stop :: rs-7a86003d1a :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_command_parts :: UNRELATED :: does not test a command for stopping the kernel
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_kernel_stop :: rs-7a86003d1a :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_command_texts :: UNRELATED :: does not test a command for stopping the kernel
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_kernel_stop :: rs-7a86003d1a :: unified-headless-wrapper-builder:uhw_kernel.command_parts.list_program_words :: UNRELATED :: does not test a command for stopping the kernel
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_kernel_stop :: rs-7a86003d1a :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_part_programs :: UNRELATED :: does not test a command for stopping the kernel
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_kernel_stop :: rs-7a86003d1a :: unified-headless-wrapper-builder:uhw_kernel.command_parts.list_judged_parts :: UNRELATED :: does not test a command for stopping the kernel
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_kernel_stop :: rs-7a86003d1a :: unified-headless-wrapper-builder:uhw_kernel.command_parts.list_programs :: UNRELATED :: does not test a command for stopping the kernel
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_kernel_stop :: rs-7a86003d1a :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_kill :: RELATED :: find or word any stop, not the kernel's own
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_kernel_stop :: rs-7a86003d1a :: unified-headless-wrapper-builder:uhw_kernel.capacity.build_slice_command :: UNRELATED :: does not test a command for stopping the kernel
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_kernel_stop :: rs-7a86003d1a :: unified-headless-wrapper-builder:uhw_kernel.__main__.main :: UNRELATED :: does not test a command for stopping the kernel
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_kernel_stop :: rs-7a86003d1a :: unified-headless-wrapper-builder:uhw_kernel.capacity.build_oomd_reading :: UNRELATED :: does not test a command for stopping the kernel
RULING unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_kernel_stop :: DISTINCT it decides whether a command kills the kernel or stops its unit, which no other function does :: reuse-receipt: 9d6f96e3ce38b174 :: search: rs-7a86003d1a
REUSE-OUTCOME 9d6f96e3ce38b174 :: rs-7a86003d1a :: WROTE_NEW needs a kernel name with a kill program or a systemctl service verb :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `gate_rules.is_own_task`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_own_task :: rs-8625b5d514 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_shapes :: UNRELATED :: does not say whether a task is the persona's own
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_own_task :: rs-8625b5d514 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_kill_key :: RELATED :: the caller that asks
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_own_task :: rs-8625b5d514 :: unified-headless-wrapper-builder:uhw_kernel.builtin_tools.build_gate_shapes :: UNRELATED :: does not say whether a task is the persona's own
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_own_task :: rs-8625b5d514 :: unified-headless-wrapper-builder:uhw_kernel.session.SessionCollaborators :: UNRELATED :: does not say whether a task is the persona's own
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_own_task :: rs-8625b5d514 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.handle_opening_frame :: UNRELATED :: does not say whether a task is the persona's own
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_own_task :: rs-8625b5d514 :: unified-headless-wrapper-builder:uhw_kernel.gate.build_record :: UNRELATED :: does not say whether a task is the persona's own
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_own_task :: rs-8625b5d514 :: unified-headless-wrapper-builder:uhw_kernel.engines.jetski_family.is_conversation_not_found :: UNRELATED :: does not say whether a task is the persona's own
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_own_task :: rs-8625b5d514 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.decide_failed_launch :: UNRELATED :: does not say whether a task is the persona's own
RULING unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_own_task :: DISTINCT it states the ruled answer that every task reached is the persona's own, which no other function states :: reuse-receipt: effc679efb1b0874 :: search: rs-8625b5d514
REUSE-OUTCOME effc679efb1b0874 :: rs-8625b5d514 :: WROTE_NEW returns True for any task_kill shape :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `gate_rules.is_process_stop_scoped`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_process_stop_scoped :: rs-844caa586d :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.PersonaBounds :: UNRELATED :: does not scope a process stop
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_process_stop_scoped :: rs-844caa586d :: unified-headless-wrapper-builder:uhw_kernel.launch.Launch.boxed :: RELATED :: says whether a launch is boxed, the fact this reads from the row
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_process_stop_scoped :: rs-844caa586d :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.find_witness_difference :: UNRELATED :: does not scope a process stop
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_process_stop_scoped :: rs-844caa586d :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.__init__ :: UNRELATED :: does not scope a process stop
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_process_stop_scoped :: rs-844caa586d :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_guarded :: UNRELATED :: does not scope a process stop
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_process_stop_scoped :: rs-844caa586d :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.judge_call :: UNRELATED :: does not scope a process stop
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_process_stop_scoped :: rs-844caa586d :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.report_stuck :: UNRELATED :: does not scope a process stop
RULING unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_process_stop_scoped :: DISTINCT it decides that a boxed session under acts needs no process-stop match, which no other function decides :: reuse-receipt: 1ff19d2dbdb0dfcc :: search: rs-844caa586d
REUSE-OUTCOME 1ff19d2dbdb0dfcc :: rs-844caa586d :: WROTE_NEW returns True only for acts and a boxed row :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `gate_rules.is_sign_in_path`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_sign_in_path :: rs-dca8e8a478 :: unified-headless-wrapper-builder:uhw_kernel.credential_invariants.list_credential_paths :: RELATED :: lists credential paths for another check
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_sign_in_path :: rs-dca8e8a478 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_engine_login :: RELATED :: the rule that uses it
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_sign_in_path :: rs-dca8e8a478 :: unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.parse_path :: UNRELATED :: does not test a sign-in path
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_sign_in_path :: rs-dca8e8a478 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_credential_read :: UNRELATED :: does not test a sign-in path
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_sign_in_path :: rs-dca8e8a478 :: unified-headless-wrapper-builder:uhw_kernel.lupin_connection.load_lupin_connection :: UNRELATED :: does not test a sign-in path
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_sign_in_path :: rs-dca8e8a478 :: unified-headless-wrapper-builder:uhw_kernel.credential_rules.find_pattern_of_path :: RELATED :: matches a path against key file patterns, not the sign-in folder
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_sign_in_path :: rs-dca8e8a478 :: unified-headless-wrapper-builder:uhw_kernel.credential_invariants.check_credential_invariants :: UNRELATED :: does not test a sign-in path
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_sign_in_path :: rs-dca8e8a478 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_rules :: UNRELATED :: does not test a sign-in path
RULING unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_sign_in_path :: DISTINCT it tests a path against the token folder and the engine's settings files, which no other function does :: reuse-receipt: 3472785594ce2a23 :: search: rs-dca8e8a478
REUSE-OUTCOME 3472785594ce2a23 :: rs-dca8e8a478 :: WROTE_NEW expands, normalises and compares the path :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `gate_rules.list_command_parts`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_command_parts :: rs-939a26f241 :: unified-headless-wrapper-builder:uhw_kernel.command_parts.list_judged_parts :: UNRELATED :: does not list a call's judged parts from its acts
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_command_parts :: rs-939a26f241 :: unified-headless-wrapper-builder:uhw_kernel.command_parts.split_outside_quotes :: UNRELATED :: does not list a call's judged parts from its acts
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_command_parts :: rs-939a26f241 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_acts :: UNRELATED :: does not list a call's judged parts from its acts
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_command_parts :: rs-939a26f241 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_shape_acts :: RELATED :: pairs shapes with their acts
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_command_parts :: rs-939a26f241 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.GateCall :: UNRELATED :: does not list a call's judged parts from its acts
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_command_parts :: rs-939a26f241 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_command_texts :: RELATED :: gives the raw command lines before they are read
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_command_parts :: rs-939a26f241 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_strings :: UNRELATED :: does not list a call's judged parts from its acts
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_command_parts :: rs-939a26f241 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.Act :: UNRELATED :: does not list a call's judged parts from its acts
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_command_parts :: rs-939a26f241 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_gate_call :: UNRELATED :: does not list a call's judged parts from its acts
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_command_parts :: rs-939a26f241 :: unified-headless-wrapper-builder:uhw_kernel.credential_rules.split_command :: UNRELATED :: does not list a call's judged parts from its acts
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_command_parts :: rs-939a26f241 :: unified-headless-wrapper-builder:uhw_kernel.builtin_tools.find_names_in_reply :: UNRELATED :: does not list a call's judged parts from its acts
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_command_parts :: rs-939a26f241 :: unified-headless-wrapper-builder:uhw_kernel.control_api.create_application :: UNRELATED :: does not list a call's judged parts from its acts
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_command_parts :: rs-939a26f241 :: unified-headless-wrapper-builder:uhw_kernel.control_api.decide_send_disposition :: UNRELATED :: does not list a call's judged parts from its acts
RULING unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_command_parts :: DISTINCT it flattens the acts already on a call into their texts, which no other function does :: reuse-receipt: 67d30a36331040e4 :: search: rs-939a26f241
REUSE-OUTCOME 67d30a36331040e4 :: rs-939a26f241 :: WROTE_NEW returns each act's text in order :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `gate_rules.list_entered_roles`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_entered_roles :: rs-5fc1102df2 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_command_verb :: RELATED :: it calls both
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_entered_roles :: rs-5fc1102df2 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_command_parts :: UNRELATED :: does not list entered containers
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_entered_roles :: rs-5fc1102df2 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_stopped_roles :: RELATED :: the like list for stopping verbs
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_entered_roles :: rs-5fc1102df2 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_container_names :: UNRELATED :: does not list entered containers
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_entered_roles :: rs-5fc1102df2 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_container_roles :: RELATED :: it calls both
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_entered_roles :: rs-5fc1102df2 :: unified-headless-wrapper-builder:uhw_kernel.command_parts.list_judged_parts :: UNRELATED :: does not list entered containers
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_entered_roles :: rs-5fc1102df2 :: unified-headless-wrapper-builder:uhw_kernel.command_parts.split_outside_quotes :: UNRELATED :: does not list entered containers
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_entered_roles :: rs-5fc1102df2 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_acts :: UNRELATED :: does not list entered containers
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_entered_roles :: rs-5fc1102df2 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_strings :: UNRELATED :: does not list entered containers
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_entered_roles :: rs-5fc1102df2 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_kill_key :: UNRELATED :: does not list entered containers
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_entered_roles :: rs-5fc1102df2 :: unified-headless-wrapper-builder:uhw_kernel.restart_guard.is_deploy_under_way :: UNRELATED :: does not list entered containers
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_entered_roles :: rs-5fc1102df2 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_database_command :: UNRELATED :: does not list entered containers
RULING unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_entered_roles :: DISTINCT it returns container roles only under a verb that enters a container, which the role lister alone does not check :: reuse-receipt: 35e5c0f2ca662706 :: search: rs-5fc1102df2
REUSE-OUTCOME 35e5c0f2ca662706 :: rs-5fc1102df2 :: WROTE_NEW checks the docker verb and then calls find_container_roles :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `gate_rules.list_judged_shapes`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_judged_shapes :: rs-f696210fe0 :: unified-headless-wrapper-builder:uhw_kernel.builtin_tools.build_gate_shapes :: RELATED :: builds the shapes it rewrites
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_judged_shapes :: rs-f696210fe0 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.GateCall :: UNRELATED :: does not read typed input as a command
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_judged_shapes :: rs-f696210fe0 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_shape_acts :: UNRELATED :: does not read typed input as a command
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_judged_shapes :: rs-f696210fe0 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_gate_call :: UNRELATED :: does not read typed input as a command
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_judged_shapes :: rs-f696210fe0 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_shapes :: RELATED :: filters shapes by name without rewriting
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_judged_shapes :: rs-f696210fe0 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_command_parts :: UNRELATED :: does not read typed input as a command
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_judged_shapes :: rs-f696210fe0 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_command_texts :: RELATED :: its caller
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_judged_shapes :: rs-f696210fe0 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_strings :: UNRELATED :: does not read typed input as a command
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_judged_shapes :: rs-f696210fe0 :: unified-headless-wrapper-builder:uhw_kernel.command_parts.list_judged_parts :: UNRELATED :: does not read typed input as a command
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_judged_shapes :: rs-f696210fe0 :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading :: UNRELATED :: does not read typed input as a command
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_judged_shapes :: rs-f696210fe0 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_ticket_text :: UNRELATED :: does not read typed input as a command
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_judged_shapes :: rs-f696210fe0 :: unified-headless-wrapper-builder:uhw_kernel.gate.decide :: UNRELATED :: does not read typed input as a command
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_judged_shapes :: rs-f696210fe0 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_own_task :: UNRELATED :: does not read typed input as a command
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_judged_shapes :: rs-f696210fe0 :: unified-headless-wrapper-builder:uhw_kernel.lupin_client.build_status_sentence :: UNRELATED :: does not read typed input as a command
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_judged_shapes :: rs-f696210fe0 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not read typed input as a command
RULING unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_judged_shapes :: DISTINCT it rewrites typed shell input as a shell shape, which no other function does :: reuse-receipt: d20182ee5fd331d8 :: search: rs-f696210fe0
REUSE-OUTCOME d20182ee5fd331d8 :: rs-f696210fe0 :: WROTE_NEW returns the call's shapes with shell_input read as shell :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `gate_rules.list_line_rules`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_line_rules :: rs-f89ad0de35 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_rules :: RELATED :: its caller
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_line_rules :: rs-f89ad0de35 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_gate_wiring :: UNRELATED :: does not list the kernel's line rules
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_line_rules :: rs-f89ad0de35 :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.__init__ :: UNRELATED :: does not list the kernel's line rules
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_line_rules :: rs-f89ad0de35 :: unified-headless-wrapper-builder:uhw_kernel.gate.find_match :: UNRELATED :: does not list the kernel's line rules
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_line_rules :: rs-f89ad0de35 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_acts :: UNRELATED :: does not list the kernel's line rules
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_line_rules :: rs-f89ad0de35 :: unified-headless-wrapper-builder:uhw_kernel.gate.decide :: UNRELATED :: does not list the kernel's line rules
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_line_rules :: rs-f89ad0de35 :: unified-headless-wrapper-builder:uhw_kernel.gate.Rule :: UNRELATED :: does not list the kernel's line rules
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_line_rules :: rs-f89ad0de35 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_guarded :: UNRELATED :: does not list the kernel's line rules
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_line_rules :: rs-f89ad0de35 :: unified-headless-wrapper-builder:uhw_kernel.__main__.load_trust_gate :: RELATED :: loads the trust gate this flag stands for
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_line_rules :: rs-f89ad0de35 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_shape_acts :: UNRELATED :: does not list the kernel's line rules
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_line_rules :: rs-f89ad0de35 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.find_witness_difference :: UNRELATED :: does not list the kernel's line rules
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_line_rules :: rs-f89ad0de35 :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.judge_call :: UNRELATED :: does not list the kernel's line rules
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_line_rules :: rs-f89ad0de35 :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.report_stuck :: UNRELATED :: does not list the kernel's line rules
RULING unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_line_rules :: DISTINCT it states which line rules the kernel keeps and whether the trust gate is asked, which no other function does :: reuse-receipt: e24c734bfd011b4a :: search: rs-f89ad0de35
REUSE-OUTCOME e24c734bfd011b4a :: rs-f89ad0de35 :: WROTE_NEW returns the rule names and a flag for the deciding reader :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `gate_rules.list_part_programs`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_part_programs :: rs-5a0643d099 :: unified-headless-wrapper-builder:uhw_kernel.command_parts.list_program_words :: RELATED :: the one source of program names under both
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_part_programs :: rs-5a0643d099 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.list_text_programs :: SAME_JOB :: the function that does all of its work
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_part_programs :: rs-5a0643d099 :: unified-headless-wrapper-builder:uhw_kernel.command_parts.list_programs :: RELATED :: the same listing over a whole line
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_part_programs :: rs-5a0643d099 :: unified-headless-wrapper-builder:uhw_kernel.command_parts.split_words :: UNRELATED :: does not list a part's programs
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_part_programs :: rs-5a0643d099 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_command_verb :: UNRELATED :: does not list a part's programs
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_part_programs :: rs-5a0643d099 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_command_parts :: UNRELATED :: does not list a part's programs
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_part_programs :: rs-5a0643d099 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_strings :: UNRELATED :: does not list a part's programs
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_part_programs :: rs-5a0643d099 :: unified-headless-wrapper-builder:uhw_kernel.command_parts.split_outside_quotes :: UNRELATED :: does not list a part's programs
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_part_programs :: rs-5a0643d099 :: unified-headless-wrapper-builder:uhw_kernel.credential_rules.split_command :: UNRELATED :: does not list a part's programs
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_part_programs :: rs-5a0643d099 :: unified-headless-wrapper-builder:uhw_kernel.command_parts.list_judged_parts :: UNRELATED :: does not list a part's programs
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_part_programs :: rs-5a0643d099 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_session :: UNRELATED :: does not list a part's programs
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_part_programs :: rs-5a0643d099 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.prepare_service :: UNRELATED :: does not list a part's programs
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_part_programs :: rs-5a0643d099 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.read_evidence :: UNRELATED :: does not list a part's programs
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_part_programs :: rs-5a0643d099 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.run :: UNRELATED :: does not list a part's programs
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_part_programs :: rs-5a0643d099 :: unified-headless-wrapper-builder:uhw_kernel.vetting_trial.build_run_directory :: UNRELATED :: does not list a part's programs
RULING unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_part_programs :: DUPLICATE :: reuse-receipt: 0da8302681f7c39c
REUSE-OUTCOME 0da8302681f7c39c :: rs-5a0643d099 :: REUSED unified-headless-wrapper-builder:uhw_kernel.gate_reader.list_text_programs :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `gate_rules.list_shape_acts`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_shape_acts :: rs-ee9cdbe124 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.GateCall :: UNRELATED :: does not pair shapes with acts
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_shape_acts :: rs-ee9cdbe124 :: unified-headless-wrapper-builder:uhw_kernel.builtin_tools.build_gate_shapes :: UNRELATED :: does not pair shapes with acts
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_shape_acts :: rs-ee9cdbe124 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_shapes :: RELATED :: filter shapes or list command lines without pairing
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_shape_acts :: rs-ee9cdbe124 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_command_texts :: RELATED :: filter shapes or list command lines without pairing
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_shape_acts :: rs-ee9cdbe124 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_gate_call :: UNRELATED :: does not pair shapes with acts
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_shape_acts :: rs-ee9cdbe124 :: unified-headless-wrapper-builder:uhw_kernel.command_parts.find_shell_text :: UNRELATED :: does not pair shapes with acts
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_shape_acts :: rs-ee9cdbe124 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_judged_shapes :: RELATED :: it calls this for the shapes
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_shape_acts :: rs-ee9cdbe124 :: unified-headless-wrapper-builder:uhw_kernel.command_parts.split_outside_quotes :: UNRELATED :: does not pair shapes with acts
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_shape_acts :: rs-ee9cdbe124 :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.judge_call :: UNRELATED :: does not pair shapes with acts
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_shape_acts :: rs-ee9cdbe124 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_acts :: UNRELATED :: does not pair shapes with acts
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_shape_acts :: rs-ee9cdbe124 :: unified-headless-wrapper-builder:uhw_kernel.api.collect_contract_items :: UNRELATED :: does not pair shapes with acts
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_shape_acts :: rs-ee9cdbe124 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager.__init__ :: UNRELATED :: does not pair shapes with acts
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_shape_acts :: rs-ee9cdbe124 :: unified-headless-wrapper-builder:uhw_kernel.engine_account_host.run_process :: UNRELATED :: does not pair shapes with acts
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_shape_acts :: rs-ee9cdbe124 :: unified-headless-wrapper-builder:uhw_kernel.kept_lines.build_record :: UNRELATED :: does not pair shapes with acts
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_shape_acts :: rs-ee9cdbe124 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_services :: UNRELATED :: does not pair shapes with acts
RULING unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_shape_acts :: DISTINCT it pairs each judged shape with its own command line's acts, which no other function does :: reuse-receipt: fac827ea7178ace1 :: search: rs-ee9cdbe124
REUSE-OUTCOME fac827ea7178ace1 :: rs-ee9cdbe124 :: WROTE_NEW returns shape and acts pairs in order :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `gate_rules.list_stopped_roles`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_stopped_roles :: rs-7b81a16014 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_command_verb :: RELATED :: it calls both
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_stopped_roles :: rs-7b81a16014 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_container_roles :: RELATED :: it calls both
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_stopped_roles :: rs-7b81a16014 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_kill_key :: UNRELATED :: does not list stopped containers
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_stopped_roles :: rs-7b81a16014 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_container_names :: UNRELATED :: does not list stopped containers
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_stopped_roles :: rs-7b81a16014 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_entered_roles :: RELATED :: the like list for entering verbs
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_stopped_roles :: rs-7b81a16014 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_command_parts :: UNRELATED :: does not list stopped containers
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_stopped_roles :: rs-7b81a16014 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_liveness :: UNRELATED :: does not list stopped containers
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_stopped_roles :: rs-7b81a16014 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_shape_acts :: UNRELATED :: does not list stopped containers
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_stopped_roles :: rs-7b81a16014 :: unified-headless-wrapper-builder:uhw_kernel.command_parts.list_judged_parts :: UNRELATED :: does not list stopped containers
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_stopped_roles :: rs-7b81a16014 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_command_texts :: UNRELATED :: does not list stopped containers
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_stopped_roles :: rs-7b81a16014 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.find_previous_run_records :: UNRELATED :: does not list stopped containers
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_stopped_roles :: rs-7b81a16014 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.decide_start_reason :: UNRELATED :: does not list stopped containers
RULING unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_stopped_roles :: DISTINCT it returns container roles only under a stopping verb, which the role lister alone does not check :: reuse-receipt: 7c0684e5283b3399 :: search: rs-7b81a16014
REUSE-OUTCOME 7c0684e5283b3399 :: rs-7b81a16014 :: WROTE_NEW checks the docker verb and then calls find_container_roles :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `gate_rules.match_contract`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_contract :: rs-8c28a73879 :: unified-headless-wrapper-builder:uhw_kernel.control_api.find_version_refusal :: RELATED :: refuses a request's version at the control API, with another sentence and range
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_contract :: rs-8c28a73879 :: unified-headless-wrapper-builder:uhw_kernel.gate.decide :: UNRELATED :: does not match a row's contract number
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_contract :: rs-8c28a73879 :: unified-headless-wrapper-builder:uhw_kernel.control_api.parse_client :: RELATED :: reads the number from a request
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_contract :: rs-8c28a73879 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not match a row's contract number
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_contract :: rs-8c28a73879 :: unified-headless-wrapper-builder:uhw_kernel.caller_word.find_refused_pair :: UNRELATED :: does not match a row's contract number
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_contract :: rs-8c28a73879 :: unified-headless-wrapper-builder:uhw_kernel.control_api.require_gate_caller :: UNRELATED :: does not match a row's contract number
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_contract :: rs-8c28a73879 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager.get_required :: UNRELATED :: does not match a row's contract number
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_contract :: rs-8c28a73879 :: unified-headless-wrapper-builder:uhw_kernel.control_api.create_application :: UNRELATED :: does not match a row's contract number
RULING unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_contract :: DISTINCT it is the gate rule for a row's too-old contract number, with the contract's own sentence :: reuse-receipt: 6fe256786391663f :: search: rs-8c28a73879
REUSE-OUTCOME 6fe256786391663f :: rs-8c28a73879 :: WROTE_NEW returns the sentence when client_api is missing or low :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `gate_rules.match_credential_print`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_credential_print :: rs-eb761f22e4 :: unified-headless-wrapper-builder:uhw_kernel.credential_rules.is_environment_print :: RELATED :: it calls this for each shape
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_credential_print :: rs-eb761f22e4 :: unified-headless-wrapper-builder:uhw_kernel.gate.Rule :: UNRELATED :: does not apply the environment print rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_credential_print :: rs-eb761f22e4 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_command_texts :: UNRELATED :: does not apply the environment print rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_credential_print :: rs-eb761f22e4 :: unified-headless-wrapper-builder:uhw_kernel.gate.find_match :: UNRELATED :: does not apply the environment print rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_credential_print :: rs-eb761f22e4 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_command_parts :: UNRELATED :: does not apply the environment print rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_credential_print :: rs-eb761f22e4 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager.print_configuration :: UNRELATED :: does not apply the environment print rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_credential_print :: rs-eb761f22e4 :: unified-headless-wrapper-builder:uhw_kernel.command_parts.find_shell_text :: UNRELATED :: does not apply the environment print rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_credential_print :: rs-eb761f22e4 :: unified-headless-wrapper-builder:uhw_kernel.gate.Decision :: UNRELATED :: does not apply the environment print rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_credential_print :: rs-eb761f22e4 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_rules :: RELATED :: puts it into the table
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_credential_print :: rs-eb761f22e4 :: unified-headless-wrapper-builder:uhw_kernel.__main__.run_start_checks :: UNRELATED :: does not apply the environment print rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_credential_print :: rs-eb761f22e4 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager.__init__ :: UNRELATED :: does not apply the environment print rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_credential_print :: rs-eb761f22e4 :: unified-headless-wrapper-builder:uhw_kernel.launch.build_spawn_environment :: UNRELATED :: does not apply the environment print rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_credential_print :: rs-eb761f22e4 :: unified-headless-wrapper-builder:uhw_kernel.lifecycle.DescriptorStore.__init__ :: UNRELATED :: does not apply the environment print rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_credential_print :: rs-eb761f22e4 :: unified-headless-wrapper-builder:uhw_kernel.config.utility_stand_in.get_project_root :: UNRELATED :: does not apply the environment print rule
RULING unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_credential_print :: DISTINCT it is the print rule over a call's shapes and acts, around is_environment_print :: reuse-receipt: 27ade8b32439c41b :: search: rs-eb761f22e4
REUSE-OUTCOME 27ade8b32439c41b :: rs-eb761f22e4 :: WROTE_NEW returns the print reason when any shape prints the environment :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `gate_rules.match_credential_read`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_credential_read :: rs-39eb529893 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_shapes :: UNRELATED :: does not apply the key file read rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_credential_read :: rs-39eb529893 :: unified-headless-wrapper-builder:uhw_kernel.builtin_tools.build_gate_shapes :: UNRELATED :: does not apply the key file read rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_credential_read :: rs-39eb529893 :: unified-headless-wrapper-builder:uhw_kernel.gate.Rule :: UNRELATED :: does not apply the key file read rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_credential_read :: rs-39eb529893 :: unified-headless-wrapper-builder:uhw_kernel.gate.find_match :: UNRELATED :: does not apply the key file read rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_credential_read :: rs-39eb529893 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_shape_acts :: RELATED :: gives the shapes and acts it walks
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_credential_read :: rs-39eb529893 :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.__init__ :: UNRELATED :: does not apply the key file read rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_credential_read :: rs-39eb529893 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.GateCall :: UNRELATED :: does not apply the key file read rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_credential_read :: rs-39eb529893 :: unified-headless-wrapper-builder:uhw_kernel.credential_rules.list_key_file_patterns :: RELATED :: lists the patterns its helper matches
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_credential_read :: rs-39eb529893 :: unified-headless-wrapper-builder:uhw_kernel.gate.Decision :: UNRELATED :: does not apply the key file read rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_credential_read :: rs-39eb529893 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_rules :: RELATED :: puts it into the table
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_credential_read :: rs-39eb529893 :: unified-headless-wrapper-builder:uhw_kernel.credential_invariants.check_credential_invariants :: UNRELATED :: does not apply the key file read rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_credential_read :: rs-39eb529893 :: unified-headless-wrapper-builder:uhw_kernel.credential_invariants.list_credential_paths :: UNRELATED :: does not apply the key file read rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_credential_read :: rs-39eb529893 :: unified-headless-wrapper-builder:uhw_kernel.lupin_listener.BaseWebSocketListener._login :: UNRELATED :: does not apply the key file read rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_credential_read :: rs-39eb529893 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager.print_configuration :: UNRELATED :: does not apply the key file read rule
RULING unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_credential_read :: DISTINCT it is the read rule over a call's shapes, around find_key_file_read, with the file-only mode under acts :: reuse-receipt: c2fed1a0f54ecb34 :: search: rs-39eb529893
REUSE-OUTCOME c2fed1a0f54ecb34 :: rs-39eb529893 :: WROTE_NEW returns the reason with the matched pattern :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `gate_rules.match_database`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_database :: rs-825af4b06d :: unified-headless-wrapper-builder:uhw_kernel.gate.Rule :: UNRELATED :: does not apply the database rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_database :: rs-825af4b06d :: unified-headless-wrapper-builder:uhw_kernel.gate.find_match :: UNRELATED :: does not apply the database rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_database :: rs-825af4b06d :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_database_command :: RELATED :: it calls this for each part
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_database :: rs-825af4b06d :: unified-headless-wrapper-builder:uhw_kernel.gate.Decision :: UNRELATED :: does not apply the database rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_database :: rs-825af4b06d :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_command_texts :: UNRELATED :: does not apply the database rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_database :: rs-825af4b06d :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_command_parts :: RELATED :: gives the parts
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_database :: rs-825af4b06d :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_gate_wiring :: UNRELATED :: does not apply the database rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_database :: rs-825af4b06d :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_shape_acts :: UNRELATED :: does not apply the database rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_database :: rs-825af4b06d :: unified-headless-wrapper-builder:uhw_kernel.gate.decide :: UNRELATED :: does not apply the database rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_database :: rs-825af4b06d :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_command_verb :: UNRELATED :: does not apply the database rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_database :: rs-825af4b06d :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_container_roles :: UNRELATED :: does not apply the database rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_database :: rs-825af4b06d :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_kill_key :: UNRELATED :: does not apply the database rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_database :: rs-825af4b06d :: unified-headless-wrapper-builder:uhw_kernel.restart_guard.build_container_reading_command :: UNRELATED :: does not apply the database rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_database :: rs-825af4b06d :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_entered_roles :: UNRELATED :: does not apply the database rule
RULING unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_database :: DISTINCT it is the database rule over a call's judged parts, around is_database_command :: reuse-receipt: 39c7cf6f5a1df680 :: search: rs-825af4b06d
REUSE-OUTCOME 39c7cf6f5a1df680 :: rs-825af4b06d :: WROTE_NEW returns the database reason when any part reaches the database :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `gate_rules.match_direct_call`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_direct_call :: rs-239d63d99b :: unified-headless-wrapper-builder:uhw_kernel.credential_rules.find_direct_call :: RELATED :: it calls this for each shape
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_direct_call :: rs-239d63d99b :: unified-headless-wrapper-builder:uhw_kernel.credential_rules.find_word_of_text :: RELATED :: classifies one text under that
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_direct_call :: rs-239d63d99b :: unified-headless-wrapper-builder:uhw_kernel.gate.find_match :: UNRELATED :: does not apply the direct call rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_direct_call :: rs-239d63d99b :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_command_texts :: UNRELATED :: does not apply the direct call rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_direct_call :: rs-239d63d99b :: unified-headless-wrapper-builder:uhw_kernel.gate.Decision :: UNRELATED :: does not apply the direct call rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_direct_call :: rs-239d63d99b :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.GateCall :: UNRELATED :: does not apply the direct call rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_direct_call :: rs-239d63d99b :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_command_parts :: UNRELATED :: does not apply the direct call rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_direct_call :: rs-239d63d99b :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_gate_wiring :: UNRELATED :: does not apply the direct call rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_direct_call :: rs-239d63d99b :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not apply the direct call rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_direct_call :: rs-239d63d99b :: unified-headless-wrapper-builder:uhw_kernel.session.SessionCollaborators :: UNRELATED :: does not apply the direct call rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_direct_call :: rs-239d63d99b :: unified-headless-wrapper-builder:uhw_kernel.__main__.run_service :: UNRELATED :: does not apply the direct call rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_direct_call :: rs-239d63d99b :: unified-headless-wrapper-builder:uhw_kernel.archive_sweep.is_archive_name :: UNRELATED :: does not apply the direct call rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_direct_call :: rs-239d63d99b :: unified-headless-wrapper-builder:uhw_kernel.capacity.check_capacity :: UNRELATED :: does not apply the direct call rule
RULING unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_direct_call :: DISTINCT it is the direct-call rule over a call's shapes, around find_direct_call :: reuse-receipt: c25582f83cd17b48 :: search: rs-239d63d99b
REUSE-OUTCOME c25582f83cd17b48 :: rs-239d63d99b :: WROTE_NEW returns the reason with the word found :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `gate_rules.match_engine_login`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_engine_login :: rs-15b9375ef8 :: unified-headless-wrapper-builder:uhw_kernel.gate.Rule :: UNRELATED :: does not apply the engine login rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_engine_login :: rs-15b9375ef8 :: unified-headless-wrapper-builder:uhw_kernel.gate.find_match :: UNRELATED :: does not apply the engine login rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_engine_login :: rs-15b9375ef8 :: unified-headless-wrapper-builder:uhw_kernel.gate.Decision :: UNRELATED :: does not apply the engine login rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_engine_login :: rs-15b9375ef8 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_command_texts :: RELATED :: give the lines and parts
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_engine_login :: rs-15b9375ef8 :: unified-headless-wrapper-builder:uhw_kernel.gate.decide :: UNRELATED :: does not apply the engine login rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_engine_login :: rs-15b9375ef8 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_sign_in_path :: RELATED :: tests each written path
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_engine_login :: rs-15b9375ef8 :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading :: UNRELATED :: does not apply the engine login rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_engine_login :: rs-15b9375ef8 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_rules :: UNRELATED :: does not apply the engine login rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_engine_login :: rs-15b9375ef8 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_command_parts :: RELATED :: give the lines and parts
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_engine_login :: rs-15b9375ef8 :: unified-headless-wrapper-builder:uhw_kernel.builtin_tools.build_gate_shapes :: UNRELATED :: does not apply the engine login rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_engine_login :: rs-15b9375ef8 :: unified-headless-wrapper-builder:uhw_kernel.cli.main :: UNRELATED :: does not apply the engine login rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_engine_login :: rs-15b9375ef8 :: unified-headless-wrapper-builder:uhw_kernel.lupin_listener.BaseWebSocketListener._connect_and_listen :: UNRELATED :: does not apply the engine login rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_engine_login :: rs-15b9375ef8 :: unified-headless-wrapper-builder:uhw_kernel.scope_ending.build_end_commands :: UNRELATED :: does not apply the engine login rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_engine_login :: rs-15b9375ef8 :: unified-headless-wrapper-builder:uhw_kernel.scope_ending.end_scopes_at_start :: UNRELATED :: does not apply the engine login rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_engine_login :: rs-15b9375ef8 :: unified-headless-wrapper-builder:uhw_kernel.scope_ending.free_scope_name :: UNRELATED :: does not apply the engine login rule
RULING unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_engine_login :: DISTINCT it is the sign-in rule over command lines, parts and written paths, which no other function does :: reuse-receipt: 5a7aa9930933f18e :: search: rs-15b9375ef8
REUSE-OUTCOME 5a7aa9930933f18e :: rs-15b9375ef8 :: WROTE_NEW returns the login reason for a logout, a login command or an edit of the sign-in files :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `gate_rules.match_history`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_history :: rs-834818b0c0 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_history_act :: UNRELATED :: does not word a history match
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_history :: rs-834818b0c0 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_history_key :: RELATED :: it calls this for the key
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_history :: rs-834818b0c0 :: unified-headless-wrapper-builder:uhw_kernel.gate.find_match :: UNRELATED :: does not word a history match
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_history :: rs-834818b0c0 :: unified-headless-wrapper-builder:uhw_kernel.gate.Rule :: RELATED :: holds it in the table
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_history :: rs-834818b0c0 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_command_texts :: UNRELATED :: does not word a history match
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_history :: rs-834818b0c0 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_command_parts :: UNRELATED :: does not word a history match
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_history :: rs-834818b0c0 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_command_verb :: UNRELATED :: does not word a history match
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_history :: rs-834818b0c0 :: unified-headless-wrapper-builder:uhw_kernel.gate.Decision :: UNRELATED :: does not word a history match
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_history :: rs-834818b0c0 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_shape_acts :: UNRELATED :: does not word a history match
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_history :: rs-834818b0c0 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_git_arguments :: UNRELATED :: does not word a history match
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_history :: rs-834818b0c0 :: unified-headless-wrapper-builder:uhw_kernel.session.SessionCollaborators :: UNRELATED :: does not word a history match
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_history :: rs-834818b0c0 :: unified-headless-wrapper-builder:uhw_kernel.restart_guard.judge_restart :: UNRELATED :: does not word a history match
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_history :: rs-834818b0c0 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.__init__ :: UNRELATED :: does not word a history match
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_history :: rs-834818b0c0 :: unified-headless-wrapper-builder:uhw_kernel.worktree.create_worktree :: UNRELATED :: does not word a history match
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_history :: rs-834818b0c0 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_session :: UNRELATED :: does not word a history match
RULING unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_history :: DISTINCT it words the history rule's match from find_history_key :: reuse-receipt: 5ab8deff0bbca9b1 :: search: rs-834818b0c0
REUSE-OUTCOME 5ab8deff0bbca9b1 :: rs-834818b0c0 :: WROTE_NEW returns the act and target as a sentence or None :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `gate_rules.match_kill`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_kill :: rs-a56afc5215 :: unified-headless-wrapper-builder:uhw_kernel.gate.Rule :: UNRELATED :: does not word a kill match
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_kill :: rs-a56afc5215 :: unified-headless-wrapper-builder:uhw_kernel.gate.find_match :: UNRELATED :: does not word a kill match
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_kill :: rs-a56afc5215 :: unified-headless-wrapper-builder:uhw_kernel.gate.Decision :: UNRELATED :: does not word a kill match
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_kill :: rs-a56afc5215 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_kill_key :: RELATED :: it calls this for the key
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_kill :: rs-a56afc5215 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_kernel_stop :: UNRELATED :: does not word a kill match
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_kill :: rs-a56afc5215 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_gate_answer :: UNRELATED :: does not word a kill match
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_kill :: rs-a56afc5215 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_rules :: UNRELATED :: does not word a kill match
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_kill :: rs-a56afc5215 :: unified-headless-wrapper-builder:uhw_kernel.gate.decide :: UNRELATED :: does not word a kill match
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_kill :: rs-a56afc5215 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_liveness :: RELATED :: the like match functions of other rules
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_kill :: rs-a56afc5215 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_history :: RELATED :: the like match functions of other rules
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_kill :: rs-a56afc5215 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.find_witness_difference :: UNRELATED :: does not word a kill match
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_kill :: rs-a56afc5215 :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.__init__ :: UNRELATED :: does not word a kill match
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_kill :: rs-a56afc5215 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_guarded :: UNRELATED :: does not word a kill match
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_kill :: rs-a56afc5215 :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.judge_call :: UNRELATED :: does not word a kill match
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_kill :: rs-a56afc5215 :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.report_stuck :: UNRELATED :: does not word a kill match
RULING unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_kill :: DISTINCT it words the kill rule's match from find_kill_key :: reuse-receipt: ebaf1249cae8f7ae :: search: rs-a56afc5215
REUSE-OUTCOME ebaf1249cae8f7ae :: rs-a56afc5215 :: WROTE_NEW returns the kind and target as a sentence or None :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `gate_rules.match_liveness`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_liveness :: rs-edb5b6f847 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_stopped_roles :: RELATED :: it calls both
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_liveness :: rs-edb5b6f847 :: unified-headless-wrapper-builder:uhw_kernel.gate.find_match :: UNRELATED :: does not apply the liveness rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_liveness :: rs-edb5b6f847 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_kill_key :: RELATED :: find and word any stop for the ask rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_liveness :: rs-edb5b6f847 :: unified-headless-wrapper-builder:uhw_kernel.gate.Rule :: UNRELATED :: does not apply the liveness rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_liveness :: rs-edb5b6f847 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_container_roles :: UNRELATED :: does not apply the liveness rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_liveness :: rs-edb5b6f847 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_kernel_stop :: RELATED :: it calls both
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_liveness :: rs-edb5b6f847 :: unified-headless-wrapper-builder:uhw_kernel.gate.Decision :: UNRELATED :: does not apply the liveness rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_liveness :: rs-edb5b6f847 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_kill :: RELATED :: find and word any stop for the ask rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_liveness :: rs-edb5b6f847 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_entered_roles :: UNRELATED :: does not apply the liveness rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_liveness :: rs-edb5b6f847 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_command_verb :: UNRELATED :: does not apply the liveness rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_liveness :: rs-edb5b6f847 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_database_command :: UNRELATED :: does not apply the liveness rule
RULING unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_liveness :: DISTINCT it is the liveness rule over a call's parts, joining the kernel-stop test and the stopped containers :: reuse-receipt: 912d11a19b15d8cb :: search: rs-edb5b6f847
REUSE-OUTCOME 912d11a19b15d8cb :: rs-edb5b6f847 :: WROTE_NEW returns the reason when a part stops the kernel or a live container :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `gate_rules.match_no_subagents`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_no_subagents :: rs-b3824a9c43 :: unified-headless-wrapper-builder:uhw_kernel.gate.find_match :: UNRELATED :: does not apply the no-subagents rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_no_subagents :: rs-b3824a9c43 :: unified-headless-wrapper-builder:uhw_kernel.gate.Rule :: RELATED :: the rule type and table that hold it
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_no_subagents :: rs-b3824a9c43 :: unified-headless-wrapper-builder:uhw_kernel.gate.Decision :: UNRELATED :: does not apply the no-subagents rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_no_subagents :: rs-b3824a9c43 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.GateCall :: UNRELATED :: does not apply the no-subagents rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_no_subagents :: rs-b3824a9c43 :: unified-headless-wrapper-builder:uhw_kernel.gate.is_subagent_call :: RELATED :: tells whether a call comes from a subagent, not whether it starts one
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_no_subagents :: rs-b3824a9c43 :: unified-headless-wrapper-builder:uhw_kernel.gate.decide :: UNRELATED :: does not apply the no-subagents rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_no_subagents :: rs-b3824a9c43 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.RuleMatch :: UNRELATED :: does not apply the no-subagents rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_no_subagents :: rs-b3824a9c43 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_rules :: RELATED :: the rule type and table that hold it
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_no_subagents :: rs-b3824a9c43 :: unified-headless-wrapper-builder:uhw_kernel.gate.build_record :: UNRELATED :: does not apply the no-subagents rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_no_subagents :: rs-b3824a9c43 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_gate_call :: UNRELATED :: does not apply the no-subagents rule
RULING unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_no_subagents :: DISTINCT it is the rule that lets only a non-AGY chief of staff start a subagent, which no other function states :: reuse-receipt: 9ac9ff73810fd4c6 :: search: rs-b3824a9c43
REUSE-OUTCOME 9ac9ff73810fd4c6 :: rs-b3824a9c43 :: WROTE_NEW returns the reason for a subagent shape from another role or engine :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `gate_rules.match_unknown_tool`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_unknown_tool :: rs-d267702887 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_unknown_tool_reason :: RELATED :: it calls these
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_unknown_tool :: rs-d267702887 :: unified-headless-wrapper-builder:uhw_kernel.builtin_tools.build_gate_shapes :: RELATED :: builds shapes for the known tools
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_unknown_tool :: rs-d267702887 :: unified-headless-wrapper-builder:uhw_kernel.builtin_tools.find_instead_entry :: RELATED :: it calls these
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_unknown_tool :: rs-d267702887 :: unified-headless-wrapper-builder:uhw_kernel.builtin_tools.find_unknown :: RELATED :: it calls these
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_unknown_tool :: rs-d267702887 :: unified-headless-wrapper-builder:uhw_kernel.gate.find_match :: UNRELATED :: does not apply the unknown tool rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_unknown_tool :: rs-d267702887 :: unified-headless-wrapper-builder:uhw_kernel.gate.Rule :: UNRELATED :: does not apply the unknown tool rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_unknown_tool :: rs-d267702887 :: unified-headless-wrapper-builder:uhw_kernel.gate.Decision :: UNRELATED :: does not apply the unknown tool rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_unknown_tool :: rs-d267702887 :: unified-headless-wrapper-builder:uhw_kernel.builtin_tools.build_instead :: UNRELATED :: does not apply the unknown tool rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_unknown_tool :: rs-d267702887 :: unified-headless-wrapper-builder:uhw_kernel.builtin_tools.Tool :: UNRELATED :: does not apply the unknown tool rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_unknown_tool :: rs-d267702887 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_gate_wiring :: UNRELATED :: does not apply the unknown tool rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_unknown_tool :: rs-d267702887 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not apply the unknown tool rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_unknown_tool :: rs-d267702887 :: unified-headless-wrapper-builder:uhw_kernel.control_api.find_version_refusal :: UNRELATED :: does not apply the unknown tool rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_unknown_tool :: rs-d267702887 :: unified-headless-wrapper-builder:uhw_kernel.interrupt_exit.classify_protocol_interrupt :: UNRELATED :: does not apply the unknown tool rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_unknown_tool :: rs-d267702887 :: unified-headless-wrapper-builder:uhw_kernel.kept_lines.build_record :: UNRELATED :: does not apply the unknown tool rule
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_unknown_tool :: rs-d267702887 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_launch_with_files :: UNRELATED :: does not apply the unknown tool rule
RULING unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_unknown_tool :: DISTINCT it is the unknown-tool rule, joining find_unknown, the instead entry and the reason :: reuse-receipt: 52566c1755998add :: search: rs-d267702887
REUSE-OUTCOME 52566c1755998add :: rs-d267702887 :: WROTE_NEW returns the reason for an unknown tool or action, else None :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```
