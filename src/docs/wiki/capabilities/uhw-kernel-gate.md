---
capability: uhw-kernel-gate
pin_algorithm: py3.10.xb57c13
pins:
  - unified-headless-wrapper-builder:uhw_kernel.gate.Rule@bfa53614f0
  - unified-headless-wrapper-builder:uhw_kernel.gate.Decision@16bfeda700
  - unified-headless-wrapper-builder:uhw_kernel.gate.order_rules@3cfa493c70
  - unified-headless-wrapper-builder:uhw_kernel.gate.find_match@24e506c7a4
  - unified-headless-wrapper-builder:uhw_kernel.gate.build_refusal_text@dc4db23205
  - unified-headless-wrapper-builder:uhw_kernel.gate.decide@90397c9a0d
  - unified-headless-wrapper-builder:uhw_kernel.gate.generate_random_hex@2a4524741f
  - unified-headless-wrapper-builder:uhw_kernel.gate.mint_call_id@d25149c50d
  - unified-headless-wrapper-builder:uhw_kernel.gate.digest_arguments@1d86de6bab
  - unified-headless-wrapper-builder:uhw_kernel.gate.build_reply@5740c08de2
  - unified-headless-wrapper-builder:uhw_kernel.gate.build_unreachable_record@acf365d6df
  - unified-headless-wrapper-builder:uhw_kernel.gate.is_subagent_call@1581a53dfd
  - unified-headless-wrapper-builder:uhw_kernel.gate.build_record@b393c56dfe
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
