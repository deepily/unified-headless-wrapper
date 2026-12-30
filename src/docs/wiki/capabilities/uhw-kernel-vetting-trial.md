---
capability: uhw-kernel-vetting-trial
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.vetting_trial.build_run_directory@83f588ee60
  - unified-headless-wrapper-builder:uhw_kernel.vetting_trial.find_shell_call@2f249c370b
  - unified-headless-wrapper-builder:uhw_kernel.vetting_trial.find_gate_asks@e5c0024afe
  - unified-headless-wrapper-builder:uhw_kernel.vetting_trial.find_witness_lines@b4c72ce331
  - unified-headless-wrapper-builder:uhw_kernel.vetting_trial.read_hook_state@1db493dbc6
  - unified-headless-wrapper-builder:uhw_kernel.vetting_trial.compare_tools@8503f7bd0e
  - unified-headless-wrapper-builder:uhw_kernel.vetting_trial.build_model_note@7c111051fe
  - unified-headless-wrapper-builder:uhw_kernel.vetting_trial.build_tool_notes@97f124191b
  - unified-headless-wrapper-builder:uhw_kernel.vetting_trial.render_trial_manifest@b7f0086cf5
  - unified-headless-wrapper-builder:uhw_kernel.vetting_trial.build_unfinished@f620fc8355
---
# The evidence and wording of a vetting trial

`uhw_kernel.vetting_trial` holds the parts of a vetting trial that read evidence and word notes. The verdict rules are on [[uhw-kernel-vetting]] and the run itself is on [[uhw-kernel-trial-runner]].

- `build_run_directory` makes the folder of one trial, `vetting/<engine>-<version>`, then `.run-2` and so on for later trials, with a `workspace` folder inside. It runs `git init` in that workspace, since the box refuses a main checkout with no `.git` folder. It raises `OSError` when a folder cannot be made or `git` cannot run. It raises `RuntimeError` when `git init` fails. The run directory is then removed, not left half made.
- `find_shell_call` finds the call id of the first shell tool start in the trial's frames. `find_gate_asks` picks the log records that are the gate's answer to that one call. `find_witness_lines` picks the reader's lines that sit beside them.
- `read_hook_state` says what the tool gate was asked: `asked`, `twice`, `unreachable` or `silent`.
- `compare_tools` compares the tools the trial's reply names with those granted.
- `build_model_note` and `build_tool_notes` word the low-priority card sentences for a passed version whose model or tools differed.
- `render_trial_manifest` builds the trial's manifest in code and parses it as a spawn's is.
- `build_unfinished` gives the outcome of a trial that ended with no verdict. It holds the cause, the run directory and the sentence that ended the trial, if any.
