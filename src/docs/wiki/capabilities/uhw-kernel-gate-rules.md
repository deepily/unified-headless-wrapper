---
capability: uhw-kernel-gate-rules
pin_algorithm: py3.10.xb57c13
pins:
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.GateCall@bac2ab3a3e
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.Ticket@9a2e77e34a
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_gate_call@1616c5ec67
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_unknown_tool_reason@5739b645d5
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_ticket_text@b762c0fda0
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_shapes@769e0a5534
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_judged_shapes@9169a54335
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_command_texts@d870df06f5
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_question@0b3c177901
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_consult@a0826259b0
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_rules@52d843dbc9
---
# The gate's rules: the call, the tickets and the rule list

`uhw_kernel.gate_rules` holds the rules [[uhw-kernel-gate]] reads. The match functions and their readers are on [[uhw-kernel-gate-rules-matchers]] and [[uhw-kernel-gate-rules-commands]].

- `GateCall` is one tool call as the rules read it.
- `Ticket` is one approval ticket as read from the store.
- `build_gate_call` builds a `GateCall` from one built-in call.
- `build_unknown_tool_reason` words the reason for an unknown built-in tool.
- `build_ticket_text` words a ticket's state for the persona.
- `find_shapes` returns the call's shapes of the given names.
- `list_judged_shapes` returns the shapes with `shell_input` read as `shell`.
- `find_command_texts` returns the command lines of those shapes.
- `build_question` words the question a ticket asks the approver.
- `build_consult` returns an ask rule's `consult` function over a ticket store.
- `build_rules` returns the kernel's list of `Rule` objects.
