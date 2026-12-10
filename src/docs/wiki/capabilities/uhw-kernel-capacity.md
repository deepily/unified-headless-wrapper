---
capability: uhw-kernel-capacity
pin_algorithm: py3.10.xb57c13
pins:
  - unified-headless-wrapper-builder:uhw_kernel.capacity.format_gibibytes@bcb270c036
  - unified-headless-wrapper-builder:uhw_kernel.capacity.HostConfig@bed67eee6b
  - unified-headless-wrapper-builder:uhw_kernel.capacity.get_running_rows@48f8d452bb
  - unified-headless-wrapper-builder:uhw_kernel.capacity.sum_committed_bytes@6ca13dbe61
  - unified-headless-wrapper-builder:uhw_kernel.capacity.has_room_to_wake@30528070ea
  - unified-headless-wrapper-builder:uhw_kernel.capacity.count_fitting@3c7d072635
  - unified-headless-wrapper-builder:uhw_kernel.capacity.check_capacity@ae4a5e6790
  - unified-headless-wrapper-builder:uhw_kernel.capacity.MemoryLines@df2fa4a7c9
  - unified-headless-wrapper-builder:uhw_kernel.capacity.get_memory_status@f0fed79ec7
  - unified-headless-wrapper-builder:uhw_kernel.capacity.HostPressure@7d53d1eaaa
  - unified-headless-wrapper-builder:uhw_kernel.capacity.CgroupReader@5168b3f00a
  - unified-headless-wrapper-builder:uhw_kernel.capacity.build_scope_command@f1c1a58f45
  - unified-headless-wrapper-builder:uhw_kernel.capacity.build_slice_command@371ee60424
  - unified-headless-wrapper-builder:uhw_kernel.capacity.build_oomd_reading@6ed19774c4
  - unified-headless-wrapper-builder:uhw_kernel.capacity.decide_uncapped_disposition@7cb97d5557
  - unified-headless-wrapper-builder:uhw_kernel.capacity.build_oom_killed_record@7e19dec720
  - unified-headless-wrapper-builder:uhw_kernel.capacity.report_oom_kill@776903fd13
---
# Kernel host capacity and memory pressure

The kernel keeps the personas inside the host's memory budget. It refuses a launch or wake that does not fit, watches each persona's memory, and reports a kill by the out-of-memory killer. The admission check, the persona host and the sampler call it.

## Budget and admission
- `HostConfig` holds the host's capacity settings. Every field except `total_bytes` is a required kernel setting with no default. Its `budget_bytes` method returns the total less the larger of the reserve floor and the reserve ratio share, never below zero.
- `get_running_rows` returns the rows whose state is neither closed nor hibernated; a provisioning row counts. `sum_committed_bytes` adds the reserve bytes of those rows.
- `count_fitting` says how many more of an engine fit the budget. `check_capacity` is the fourth admission check: it returns None when a batch fits, otherwise a refusal string that goes verbatim to the caller. A wake uses the same check with a request of 1.
- `has_room_to_wake` is true for a persona that already has a process or is not hibernated, and otherwise asks how many engines fit. `format_gibibytes` writes a byte count as gibibytes with one decimal.
## Watching memory
- `CgroupReader` reads one persona's scope folder. Its `sample` returns current, anonymous, peak and out-of-memory kill count, or None when the scope has vanished. It reads files through `file_reading.read_text_file`. It tracks the peak itself when the kernel has no `memory.peak`.
- `MemoryLines` fires a notice line and a re-spin line once per upward crossing and re-arms when usage falls below the notice ratio. Its `evaluate` advises instead of re-spinning when the third re-spin falls inside the window.
- `get_memory_status` gives the roster status: uncapped, unknown, respin, notice or ok.
- `HostPressure` enters pressure when the memory ratio or the pressure stall reaches its threshold. It clears with hysteresis and picks the shorter idle hibernation timeout under pressure.
## Scopes and kills
- `build_scope_command` wraps an engine command in `systemd-run` with a memory cap and no swap. `build_slice_command` bounds the fleet slice at the budget. `build_oomd_reading` turns two `systemctl` answers into the host's `oomd` reading.
- `decide_uncapped_disposition` refuses when no scope can be made on a production host and starts uncapped otherwise. It raises `ConfigurationError` for an unknown host class.
- `build_oom_killed_record` builds the `session.oom_killed` payload. `report_oom_kill` writes the durable record, alerts the manager and posts a card for the human.
