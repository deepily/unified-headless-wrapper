---
capability: uhw-kernel-interrupt-exit
pin_algorithm: py3.10.xb57c13
pins:
  - unified-headless-wrapper-builder:uhw_kernel.interrupt_exit.validate_limit@3ec18bcd6d
  - unified-headless-wrapper-builder:uhw_kernel.interrupt_exit.decide_interrupting_step@59a5e02049
  - unified-headless-wrapper-builder:uhw_kernel.interrupt_exit.build_interrupt_exit_record@07ccbe3dae
  - unified-headless-wrapper-builder:uhw_kernel.interrupt_exit.counts_as_crash@df2e915691
  - unified-headless-wrapper-builder:uhw_kernel.interrupt_exit.classify_protocol_interrupt@3843e0fb54
  - unified-headless-wrapper-builder:uhw_kernel.interrupt_exit.vetting_passes@97faec4d50
  - unified-headless-wrapper-builder:uhw_kernel.interrupt_exit.build_capability_notice@8fb5aa154c
  - unified-headless-wrapper-builder:uhw_kernel.interrupt_exit.get_interrupt_mode_after_probe@1f5f0021ce
---
# Interrupt exit and the protocol-interrupt probe

`uhw_kernel.interrupt_exit` bounds how long an interrupted engine may take to exit, and probes whether the engine's protocol interrupt works. It has no dependencies.

- `validate_limit` returns `kernel interrupt exit seconds` as an integer from 5 to 180, else raises `ValueError` naming the key.
- `decide_interrupting_step` decides each tick while a persona is `interrupting`: respawn once the engine has exited, kill then respawn at the limit, otherwise wait.
- `build_interrupt_exit_record` builds the data of `session.interrupt_exit`: the seconds from signal to exit, whether it was forced, and the open call id. It raises `ValueError` when the exit precedes the signal.
- `counts_as_crash` is always false: an interrupt exit never adds to the crash-loop count.

## The probe
- `classify_protocol_interrupt` reads the engine's answer to one interrupt message sent with no turn in flight, as `refused`, `ignored`, `accepted` or `unreadable`.
- `vetting_passes` is always true: the probe informs and never refuses a version.
- `build_capability_notice` returns a one-line operator notice when the answer changes, else None. A first reading of the expected refusal gives None.
- `get_interrupt_mode_after_probe` returns the adapter's mode unchanged: the probe cannot change the route.
