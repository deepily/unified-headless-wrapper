---
capability: uhw-kernel-gate-rules-matchers
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_command_parts@99bd87aeee
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_unknown_tool@303390d2e8
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_contract@babc84bcb5
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_no_subagents@83d75dc979
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_engine_login@108041ebf3
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_credential_read@d203e31f80
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_credential_print@3bdba4804d
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_direct_call@5cecec3c0d
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_liveness@b6fe342d6f
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_database@ceb5e73c35
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_history@6952dbf84e
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_kill@ec713b9873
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
