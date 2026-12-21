---
capability: uhw-kernel-service-serve
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.kernel_service.serve_kernel@7c7a3fc7b5
  - unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_entry_points@b3d4a1ef98
  - unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_services@c3daf8ff39
  - unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_kernel_job_actions@b6c111d1bf
  - unified-headless-wrapper-builder:uhw_kernel.kernel_service.ping_watchdog@e37cb2c383
  - unified-headless-wrapper-builder:uhw_kernel.kernel_service.stop_every_session@e24169ced1
  - unified-headless-wrapper-builder:uhw_kernel.kernel_service.count_running_engines@c8bc4b6d46
  - unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_gate_wiring@4609c65fcd
---
# Kernel service: serving

`serve_kernel` runs after the start is prepared; see [[uhw-kernel-service-start]]. It serves the control API on the socket, mode 0600, until a stop signal or a server failure.

- `serve_kernel` sets the state to `ready` before it sends `READY=1`. It runs the watchdog, memory sampler, turn-end pass, job and meter tasks. It handles SIGTERM and SIGUSR1.
- Cards queued before the sender timeout is known post once it is set, and later cards post at once. With no timeout none post.
- `build_entry_points` returns the `(prepare, serve)` pair for `main`. Each post is bounded by `kernel lupin post timeout seconds`.
- `build_services` builds the `KernelServices` behind the control API. Engine operations go to the persona host; the job table backs `GET /jobs` and `/status`. It also takes the gate's rules, the function that settles their effects and the gate's reading. Its status carries the engine account, and the hold settings reach the services. The engine routes' callables (`list_engines`, `force_vetting`, `is_vetting`) are the persona host's.
- `build_kernel_job_actions` builds the actions of `memento.verify` and `archive.sweep`, which the job table cannot build itself.
- `ping_watchdog` sends `WATCHDOG=1` at half the unit's interval until stop is set, and sends nothing when none is set.
- `count_running_engines` counts, for the stop's record, the rows that name a process and how many of those are busy. A running vetting trial is counted, since its engine uses memory like any other; the fleet's caps never count it.
- `stop_every_session` stops all live sessions together within `kernel stop drain seconds`, and returns each outcome: drained, cut or killed.
- `build_gate_wiring` builds the tool gate's rules, the function that makes their effects and the gate's reading. It uses `gate_rules.build_rules` and `gate_settlement.build_settle_gate`. `serve_kernel` passes all three to `build_services`.
- The rules are the deciding reader's table. The reading is None under `strings`, else it holds the witness's table. It raises `ConfigurationError` for an invalid Lupin address or key file.
