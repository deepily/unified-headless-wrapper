---
capability: uhw-kernel-gate-rules-commands
pin_algorithm: py3.10.xb57c13
pins:
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_own_task@1ecdbad442
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_engine_login@7b72035b77
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_sign_in_path@98c19a3c57
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_program_words@27da1a6ece
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_container_roles@091ad5f974
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_command_verb@2f605b77b6
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_stopped_roles@06a059ae1b
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_kernel_stop@4e4fa7dea9
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_database_command@4fa00fd2f0
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_git_arguments@b41c20ce7b
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_history_act@59c65d446b
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_work_folder@c6ce196c2f
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_history_key@aeecc3324b
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_kill_key@57be76ea0f
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_container_names@054ea2d159
---
# The gate's command readers

These functions of `uhw_kernel.gate_rules` read a call or a command for the match functions of [[uhw-kernel-gate-rules-matchers]].

- `is_own_task` says whether a `task_kill` shape names the persona's own task.
- `is_engine_login` looks for an engine binary followed by a sign-in word.
- `is_sign_in_path` looks for the token folder or an engine settings file.
- `list_program_words` returns the program each part of a command line runs.
- `find_container_roles` returns the roles of the Lupin containers the words name.
- `find_command_verb` returns the first listed verb after a program.
- `list_stopped_roles` returns the roles of the containers a `docker` command names with a stopping verb.
- `is_kernel_stop` reads a command for a stop of the kernel.
- `is_database_command` reads a command for a database act.
- `find_git_arguments` returns the words after `git` and its `-C` and `-c` options.
- `find_history_act` returns the act and target of a git history rewrite, or None.
- `find_work_folder` returns the call's folder, else the persona's workspace.
- `find_history_key` returns the `history` rule's approval key, or None.
- `find_kill_key` returns the `kill` rule's approval key, or None.
- `find_container_names` returns the non-option words after `rm`.
