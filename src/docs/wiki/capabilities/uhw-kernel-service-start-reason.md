---
capability: uhw-kernel-service-start-reason
pin_algorithm: py3.10.xb57c13
pins:
  - unified-headless-wrapper-builder:uhw_kernel.kernel_service.find_previous_run_records@a2c999a91d
  - unified-headless-wrapper-builder:uhw_kernel.kernel_service.read_previous_run@4de79a5fb5
  - unified-headless-wrapper-builder:uhw_kernel.kernel_service.read_previous_start@d5925e1d14
  - unified-headless-wrapper-builder:uhw_kernel.kernel_service.read_boot_id@9d29f98d95
  - unified-headless-wrapper-builder:uhw_kernel.kernel_service.read_stop_result@6498a02405
  - unified-headless-wrapper-builder:uhw_kernel.kernel_service.decide_start_reason@4a48c1aff6
  - unified-headless-wrapper-builder:uhw_kernel.kernel_service.count_personas@a6bd878af9
  - unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_stop_card@59aff68eee
  - unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_start_card@70dec8d375
---
# Kernel service: why the kernel started

These functions of `uhw_kernel.kernel_service` read the previous run and word the two cards the human sees. The start itself is in [[uhw-kernel-service-start]].

- `find_previous_run_records` returns the newest `kernel.started` and the `kernel.stopping` written after it, or None on a first start. A `kernel.stopping` before that start belongs to an older run.
- `read_previous_run` returns that run's `stopped_at`, as local time to the microsecond, and its `reason`, for `previous_run`.
- `read_previous_start` returns the run's stopping reason (`stop` or `restart`, else None) and the `boot_id` its start carried.
- `read_boot_id` returns the host's boot identifier, or None when the file cannot be read.
- `read_stop_result` reads and removes the `stop-result` word the unit wrote after its last stop.
- `decide_start_reason` returns None on a first start, else `restart`, `stop`, `crash`, `watchdog` or `boot`. A changed boot id wins over every other fact.

## The cards
- `build_stop_card` words the card of a plain stop: personas drained, cut and, when any, killed. It is low priority and silenced.
- `build_start_card` words the card of a start that is not the first: the time, the reason, and the counts reattached, resuming and crash-looping. It is low priority and silenced.
- `count_personas` writes "1 persona" or "n personas".
