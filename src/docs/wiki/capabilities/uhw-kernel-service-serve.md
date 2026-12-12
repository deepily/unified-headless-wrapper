---
capability: uhw-kernel-service-serve
pin_algorithm: py3.10.xb57c13
pins:
  - unified-headless-wrapper-builder:uhw_kernel.kernel_service.serve_kernel@c3feb0a138
  - unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_entry_points@21070c7b86
  - unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_services@7a833f0db0
  - unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_kernel_job_actions@9f24f0e772
  - unified-headless-wrapper-builder:uhw_kernel.kernel_service.ping_watchdog@896607da1e
  - unified-headless-wrapper-builder:uhw_kernel.kernel_service.stop_every_session@066f2e213c
  - unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_gate_wiring@fa00d3cdef
---
# Kernel service: serving

`serve_kernel` runs after the start is prepared; see [[uhw-kernel-service-start]]. It serves the control API on the socket, mode 0600, until a stop signal or a server failure.

- `serve_kernel` sets the state to `ready` before it sends `READY=1`. It runs the watchdog, meter and job tasks, and handles SIGTERM and SIGUSR1.
- Cards queued before the sender timeout is known post once it is set, and later cards post at once. With no timeout none post.
- `build_entry_points` returns the `(prepare, serve)` pair for `main`. Each post is bounded by `kernel lupin post timeout seconds`.
- `build_services` builds the `KernelServices` behind the control API. Engine operations go to the persona host; the job table backs `GET /jobs` and `/status`. It also takes the gate's rules and the function that settles their effects.
- `build_kernel_job_actions` builds the actions of `memento.verify` and `archive.sweep`, which the job table cannot build itself.
- `ping_watchdog` sends `WATCHDOG=1` at half the unit's interval until stop is set, and sends nothing when none is set.
- `stop_every_session` stops all live sessions together within `kernel stop drain seconds`, and returns each outcome: drained, cut or killed.
- `build_gate_wiring` builds the tool gate's rules and the function that makes their effects, from `gate_rules.build_rules` and `gate_settlement.build_settle_gate`. `serve_kernel` passes both to `build_services`. It raises `ConfigurationError` for an invalid Lupin address or key file.
