---
capability: uhw-kernel-shim-kernel-side
pin_algorithm: py3.10.xb57c13
pins:
  - unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_unreachable_decision@8c7f702209
  - unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.must_record_at_start@772a4f48a3
  - unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.render_hook_limit@8088c0b905
  - unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_unreachable_line@269d6a4fca
  - unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_kept_lines@53e9e861b1
  - unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.keep_line@7520e2f9bd
  - unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.claim_kept_lines@140d228ba2
  - unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.settle_kept_lines@690214b2c9
  - unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.find_claimed_files@b5878e2973
  - unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_state_folder@33c0bbb7f5
  - unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.find_state_folder@9c733b79d6
  - unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_application_time@76d1bfc47f
  - unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.answer_self_test@928aa1dc6e
  - unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.is_self_test_answer@9aec7119ec
---
# The shim's kept lines and the kernel's side of the shim

These functions of `uhw_kernel.shim.jetski_family_hook` keep a line when the gate is unreachable, and serve the kernel's launch and start. See [[uhw-kernel-shim]] and [[uhw-kernel-kept-lines]].

- `read_unreachable_decision` gives `allow` only when the setting says exactly that.
- `must_record_at_start` says whether the kernel records an allowing gate.
- `render_hook_limit` gives the `timeout` of `hooks.json`.
- `build_unreachable_line` builds the kept line.
- `read_kept_lines` reads one file's lines, skipping an unreadable one.
- `keep_line` appends a line to the persona's file.
- `claim_kept_lines` renames the kept file before reading it, so two shims never carry the same lines.
- `settle_kept_lines` deletes claimed lines the gate took, else puts them back.
- `find_claimed_files` lists claimed files for the kernel's start.
- `build_state_folder` builds the path of a persona's state folder.
- `find_state_folder` finds the persona's own folder from the environment.
- `read_application_time` writes a kept line's time, or None.
- `answer_self_test` gives what `--self-test` prints.
- `is_self_test_answer` says whether the shim file runs.
