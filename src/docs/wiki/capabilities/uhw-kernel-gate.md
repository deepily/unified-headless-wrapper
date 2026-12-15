---
capability: uhw-kernel-gate
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.gate.Rule@bc618ce355
  - unified-headless-wrapper-builder:uhw_kernel.gate.Decision@4e05294976
  - unified-headless-wrapper-builder:uhw_kernel.gate.order_rules@983c4ae333
  - unified-headless-wrapper-builder:uhw_kernel.gate.find_match@08a2f4e00b
  - unified-headless-wrapper-builder:uhw_kernel.gate.build_refusal_text@1f8788fb07
  - unified-headless-wrapper-builder:uhw_kernel.gate.decide@4ed4fbd825
  - unified-headless-wrapper-builder:uhw_kernel.gate.generate_random_hex@525366af61
  - unified-headless-wrapper-builder:uhw_kernel.gate.mint_call_id@2d1fc9e1a2
  - unified-headless-wrapper-builder:uhw_kernel.gate.digest_arguments@f314af28ec
  - unified-headless-wrapper-builder:uhw_kernel.gate.build_reply@33dfc5ea7e
  - unified-headless-wrapper-builder:uhw_kernel.gate.build_unreachable_record@4880f1bc2b
  - unified-headless-wrapper-builder:uhw_kernel.gate.is_subagent_call@3b273858e5
  - unified-headless-wrapper-builder:uhw_kernel.gate.build_record@b3cf8e1b4d
---
# The gate's decision over one call

`uhw_kernel.gate` picks the rule that decides a tool call and builds what is replied and recorded. It reads no clock, file or store. The rules are in [[uhw-kernel-gate-rules]].

- `Rule` holds a rule's `name`, `mode`, `match` function and optional `consult` function.
- `Decision` holds `allowed`, `rule`, `mode`, `reason`, `ticket` and the record `kind`.
- `order_rules` returns the rules in the order they are read.
- `find_match` returns the deciding rule and its reason, or ( None, None ).
- `build_refusal_text` builds the text an engine is given.
- `decide` returns the `Decision` for one call and never waits on a person.
- `generate_random_hex` returns random lowercase hex digits.
- `mint_call_id` returns `g-` and twelve hex digits.
- `digest_arguments` returns the canonical digest of a call's arguments.
- `build_reply` builds the body `POST /gate` answers.
- `build_unreachable_record` builds the fields of `gate.unreachable` from a line the shim kept, or None.
- `is_subagent_call` says whether a call is a subagent's.
- `build_record` returns the record's kind, fields and whether it is synced before the reply.
