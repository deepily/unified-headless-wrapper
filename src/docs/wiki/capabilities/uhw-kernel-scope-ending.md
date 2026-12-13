---
capability: uhw-kernel-scope-ending
pin_algorithm: py3.10.xb57c13
pins:
  - unified-headless-wrapper-builder:uhw_kernel.scope_ending.run_scope_command@311d8cefda
  - unified-headless-wrapper-builder:uhw_kernel.scope_ending.build_scope_name@018b139041
  - unified-headless-wrapper-builder:uhw_kernel.scope_ending.build_end_commands@6e27179131
  - unified-headless-wrapper-builder:uhw_kernel.scope_ending.free_scope_name@2a2069c3db
  - unified-headless-wrapper-builder:uhw_kernel.scope_ending.find_rows_not_taken_back@939aa8e629
  - unified-headless-wrapper-builder:uhw_kernel.scope_ending.build_scope_ended_record@106d1d58d8
  - unified-headless-wrapper-builder:uhw_kernel.scope_ending.end_scopes_at_start@1e8d9e9902
  - unified-headless-wrapper-builder:uhw_kernel.scope_ending.free_scope_before_launch@8e6887d416
---
# Ending the memory scopes of rows

`uhw_kernel.scope_ending` ends the memory scope named for a persona, so that an engine whose process is not on its row can still be ended. See [[uhw-kernel-capacity]].

- `run_scope_command` runs one service-manager command and returns its exit status, or None when it did not finish in time or could not be run.
- `build_scope_name` returns `lupin-persona-<persona id>.scope`.
- `build_end_commands` returns a `systemctl --user kill --signal=KILL` command and a `systemctl --user stop` command for that name.
- `free_scope_name` runs both commands and returns True only when the kill command exited 0.
- `find_rows_not_taken_back` returns the rows a start settled or marked to be resumed, in registry order.
- `build_scope_ended_record` builds the `session.scope_ended` payload. `found_at` is `start` or `launch`.
- `end_scopes_at_start` ends those rows' scopes on a host that makes scopes and returns one payload for each scope found. It stops at the first command that returns no status.
- `free_scope_before_launch` frees the name before a launch under a scope. It returns a payload when a scope was found, else None.
