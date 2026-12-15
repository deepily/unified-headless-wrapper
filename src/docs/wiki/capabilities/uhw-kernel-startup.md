---
capability: uhw-kernel-startup
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.__main__.StartEnded@6b96e51a55
  - unified-headless-wrapper-builder:uhw_kernel.__main__.StartRefused@373fb97015
  - unified-headless-wrapper-builder:uhw_kernel.__main__.StartFailed@253c256f1c
  - unified-headless-wrapper-builder:uhw_kernel.__main__.StartState@a4c7660c41
  - unified-headless-wrapper-builder:uhw_kernel.__main__.read_launch_overrides@bba10d77fe
  - unified-headless-wrapper-builder:uhw_kernel.__main__.read_total_memory_bytes@4ffe752222
  - unified-headless-wrapper-builder:uhw_kernel.__main__.detect_privileged_account@9728ae0b51
  - unified-headless-wrapper-builder:uhw_kernel.__main__.build_settings_reader@fa9b8a6996
  - unified-headless-wrapper-builder:uhw_kernel.__main__.run_start_checks@ae08b8d821
  - unified-headless-wrapper-builder:uhw_kernel.__main__.bind_slice@6febcaa6cd
  - unified-headless-wrapper-builder:uhw_kernel.__main__.read_host_oomd@2715c438d5
  - unified-headless-wrapper-builder:uhw_kernel.__main__.prepare_engine_account@caa48ccf64
  - unified-headless-wrapper-builder:uhw_kernel.__main__.build_gate_allows_record@c9d167494c
  - unified-headless-wrapper-builder:uhw_kernel.kept_lines.collect_records_at_start@19e071e314
  - unified-headless-wrapper-builder:uhw_kernel.kept_lines.delete_files@6d8878634b
  - unified-headless-wrapper-builder:uhw_kernel.__main__.write_started@4e7bee2277
  - unified-headless-wrapper-builder:uhw_kernel.__main__.main@6f175f5694
  - unified-headless-wrapper-builder:uhw_kernel.__main__.run_service@3e974e8423
---
# Kernel start and startup checks

`uhw_kernel.__main__` starts the kernel under its service unit. Settings are in [[uhw-kernel-startup-settings]].

- `main` is the kernel's start: it runs the refusals, prepares the host, writes `kernel.started` and serves. `run_service` starts it in the current user's home and returns an exit code.
- `StartEnded` signals that startup ends with an `exit_code`. `StartRefused` is code 78, never retried by the unit. `StartFailed` is code 1, used when Lupin gives no usable answer; the unit retries five times, five seconds apart.
- `run_start_checks` runs every refusal in order, the stop drain and grace budget among them, and changes nothing on disk. `StartState` holds what is known once they pass; its key is never printed.
- `read_launch_overrides` returns the launch variable's words beyond its first three. `build_settings_reader` builds the copied ConfigurationManager from them.
- `read_total_memory_bytes` returns host `MemTotal` or raises `StartRefused`. `detect_privileged_account` reports passwordless sudo or docker group membership.
- `read_host_oomd` records systemd-oomd's state. `bind_slice` binds `lupin-personas.slice` to a byte budget.
- `prepare_engine_account` tightens token file permissions, applies the overage setting and runs the first meter poll; a lapsed sign-in does not block the start.
- `build_gate_allows_record` builds the `kernel.gate_unreachable_allows` record, written at every start whose `kernel gate unreachable decision` says allow; `main` adds it to the preceding records. On a host that cannot make scopes `main` also prints the one sentence on standard error and adds `kernel.callers_asserted`.
- `collect_records_at_start` reads the kept unreachable file and every claimed file of each open row, once the registry is prepared, and deletes nothing. Each line becomes one `gate.unreachable` with `persona_id` among the preceding records. `main` calls `delete_files` only after `write_started` has returned, so a failure loses no line.
- `write_started` writes the preceding records and the durable `kernel.started` event.
