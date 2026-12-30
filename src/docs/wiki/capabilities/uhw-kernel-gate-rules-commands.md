---
capability: uhw-kernel-gate-rules-commands
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_own_task@686a4b3b00
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_engine_login@f8bd046fde
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_sign_in_path@a0f4c20dc0
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_part_programs@9b8ed50987
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_container_roles@4c302bfbbb
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_command_verb@0c33cbfbf1
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_stopped_roles@fddcb19648
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_entered_roles@927cdd685e
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_kernel_stop@87ed9bb472
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_database_command@35e9f44fd1
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_git_arguments@2445bcefef
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_history_act@3a88cc8e81
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_work_folder@e575dc1643
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_history_key@e562d58b2e
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_kill_key@3a1e1e83a2
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_container_names@f0cda915f0
---
# The gate's command readers

These functions of `uhw_kernel.gate_rules` read a call or a command for the match functions of [[uhw-kernel-gate-rules-matchers]].

- `is_own_task` says whether a `task_kill` shape names the persona's own task.
- `is_engine_login` looks for an engine binary followed by a sign-in word.
- `is_sign_in_path` looks for the token folder or an engine settings file.
- `list_part_programs` returns the programs one part may run, from `gate_reader.list_text_programs`.
- `find_container_roles` returns the roles of the Lupin containers the words name.
- `find_command_verb` returns the first listed verb after a program.
- `list_stopped_roles` returns the roles of the containers a `docker` command names with a stopping verb.
- `is_kernel_stop` reads a command for a stop of the kernel.
- `list_entered_roles` returns the roles of the containers a `docker exec` command runs a program in, empty for any other verb.
- `is_database_command` reads a command for a database act. Four things match. They are `psql` and `alembic downgrade`. They are also any program run with `docker exec` in a container whose role ends in `database`. The last is destructive SQL (`DROP`, `DELETE FROM`) beside `psql`, a database container's name or the word `postgres`.
- `find_git_arguments` returns the words after `git` and its `-C` and `-c` options.
- `find_history_act` returns the act and target of a git history rewrite, or None.
- `find_work_folder` returns the call's folder, else the persona's workspace, through `find_folder_of`.
- `find_history_key` returns the `history` rule's approval key, or None. `find_kill_key` returns the `kill` rule's approval key, or None. It takes the deciding reader, `strings` unless told otherwise. Under `acts`, a boxed persona's `kill`, `pkill` or `killall` gives no key. The part's other checks still run.
- `find_container_names` returns the non-option words after `rm`.
