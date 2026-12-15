---
capability: uhw-kernel-shim-kernel-side
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_unreachable_decision@97478d64e6
  - unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.must_record_at_start@6786fd0ad2
  - unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.render_hook_limit@1d1ad7a2ba
  - unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_unreachable_line@5c0f959e51
  - unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_kept_lines@1e5f7e275b
  - unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.keep_line@2318f2f3c4
  - unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.claim_kept_lines@d09c3fd72b
  - unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.settle_kept_lines@64ecd5f62f
  - unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.find_claimed_files@095c39766f
  - unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_state_folder@d6e56aebf8
  - unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.find_state_folder@8a31b7c7bb
  - unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_application_time@077bde6d7b
  - unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.answer_self_test@d2537cf129
  - unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.is_self_test_answer@25275b9aae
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
