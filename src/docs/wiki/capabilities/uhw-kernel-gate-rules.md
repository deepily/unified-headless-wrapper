---
capability: uhw-kernel-gate-rules
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.GateCall@ee7f13ee51
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.Ticket@f5724680e8
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_gate_call@f2812295e6
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_unknown_tool_reason@347b3879be
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_ticket_text@3d0c0d6845
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_shapes@9ce37f479a
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_judged_shapes@e21f8c8480
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_command_texts@e4adccda54
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_question@5a61e675a8
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_consult@9edfb3a913
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_rules@93def4903a
---
# The gate's rules: the call, the tickets and the rule list

`uhw_kernel.gate_rules` holds the rules [[uhw-kernel-gate]] reads. The match functions and their readers are on [[uhw-kernel-gate-rules-matchers]] and [[uhw-kernel-gate-rules-commands]].

- `GateCall` is one tool call as the rules read it. Its `acts` holds one list of acts for each command line, in order. None means the lines were never read.
- `Ticket` is one approval ticket as read from the store.
- `build_gate_call` builds a `GateCall` from one built-in call. Unless `with_acts` is false, it reads each command line with `read_acts`. Without it, `acts` is None for a reader the caller runs.
- `build_unknown_tool_reason` words the reason for an unknown built-in tool.
- `build_ticket_text` words a ticket's state for the persona.
- `find_shapes` returns the call's shapes of the given names.
- `list_judged_shapes` returns the shapes with `shell_input` read as `shell`.
- `find_command_texts` returns the command lines of those shapes.
- `build_question` words the question a ticket asks the approver.
- `build_consult` returns an ask rule's `consult` function over a ticket store.
- `build_rules` returns the kernel's list of `Rule` objects. Under `strings` it returns the eleven rules. Under `acts` it leaves out the line rules the trust gate stands in for. The `kill` rule's match and its approval key are bound to the same deciding reader. See [[uhw-kernel-gate-rules-acts]].
