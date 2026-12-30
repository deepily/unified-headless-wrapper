---
capability: uhw-kernel-gate-rules-matchers
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_command_parts@6a8d0630cb
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_unknown_tool@303390d2e8
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_contract@babc84bcb5
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_no_subagents@83d75dc979
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_engine_login@108041ebf3
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_credential_read@2fb01ac472
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_credential_print@8125287c43
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_direct_call@ed5f025c3c
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_liveness@b6fe342d6f
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_database@ceb5e73c35
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_history@6952dbf84e
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_kill@decb993dcc
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_process_stop_scoped@07c22220fc
---
# The gate's match functions

Each `match_` function here is the `match` of one rule in [[uhw-kernel-gate-rules]], and returns a reason or None. The command rules read the judged parts of [[uhw-kernel-command-parts]], so text that is only quoted is not judged as a command of its own.

- `list_command_parts` returns the text of every act of a call's command lines, in order.
- `match_unknown_tool` serves `unknown_builtin_tool`.
- `match_contract` serves `contract`.
- `match_no_subagents` serves `no_subagents`.
- `match_engine_login` serves `engine_login`.
- `match_credential_read` serves `credential_read`. Under `acts` it judges a `read` shape only, and no command line.
- `match_credential_print` serves `credential_print`. It reads the acts of each shape.
- `match_direct_call` serves `direct_call`. It reads the acts of each shape.
- `match_liveness` serves `liveness`.
- `match_database` serves `database`.
- `match_history` serves `history`.
- `match_kill` serves `kill`. It takes the deciding reader, the one `find_kill_key` is bound to. Under `acts` it does not match a boxed persona's process stop.
- `is_process_stop_scoped` says whether the box is the scope of a process stop. That is so only under `acts` for a boxed persona (TG-Decision-12). The process half of the `kill` rule then does not match.
