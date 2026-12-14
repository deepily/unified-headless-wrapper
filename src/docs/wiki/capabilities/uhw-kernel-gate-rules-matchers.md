---
capability: uhw-kernel-gate-rules-matchers
pin_algorithm: py3.10.xb57c13
pins:
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_command_parts@4901f7ffa2
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_unknown_tool@f4833b8a0c
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_contract@72606a7d82
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_no_subagents@8fddc9d11d
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_engine_login@5b133ed13f
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_credential_read@df8bba3dce
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_credential_print@609ba78a03
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_direct_call@41acbbf936
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_liveness@79a4811e8c
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_database@644dd282da
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_history@31ce969735
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_kill@72e4b7bfe9
---
# The gate's match functions

Each `match_` function here is the `match` of one rule in [[uhw-kernel-gate-rules]], and returns a reason or None. The command rules read the judged parts of [[uhw-kernel-command-parts]], so text that is only quoted is not judged as a command of its own.

- `list_command_parts` returns every judged part of a call's command lines.
- `match_unknown_tool` serves `unknown_builtin_tool`.
- `match_contract` serves `contract`.
- `match_no_subagents` serves `no_subagents`.
- `match_engine_login` serves `engine_login`.
- `match_credential_read` serves `credential_read`.
- `match_credential_print` serves `credential_print`.
- `match_direct_call` serves `direct_call`.
- `match_liveness` serves `liveness`.
- `match_database` serves `database`.
- `match_history` serves `history`.
- `match_kill` serves `kill`.
