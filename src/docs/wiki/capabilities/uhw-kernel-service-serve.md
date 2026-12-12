---
capability: uhw-kernel-service-serve
pin_algorithm: py3.10.xb57c13
pins:
  - unified-headless-wrapper-builder:uhw_kernel.kernel_service.serve_kernel@0d511db462
  - unified-headless-wrapper-builder:uhw_kernel.kept_lines.read_kept_lines_at_start@2ced2b9c04
  - unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_entry_points@21070c7b86
  - unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_services@79084561ff
  - unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_kernel_job_actions@9f24f0e772
  - unified-headless-wrapper-builder:uhw_kernel.kernel_service.ping_watchdog@896607da1e
  - unified-headless-wrapper-builder:uhw_kernel.kernel_service.stop_every_session@066f2e213c
---
# Kernel service: serving

`serve_kernel` runs after the start is prepared; see [[uhw-kernel-service-start]]. It serves the control API on the socket, mode 0600, until a stop signal or a server failure.

- `read_kept_lines_at_start` runs before the API serves. For each row not closed it reads the kept unreachable file and every claimed file beside it. Each line becomes one `gate.unreachable` with `persona_id` in the kernel's log, and the file is deleted.
- `serve_kernel` sets the state to `ready` before it sends `READY=1`. It runs the watchdog, meter and job tasks, and handles SIGTERM and SIGUSR1.
- Cards queued before the sender timeout is known post once it is set, and later cards post at once. With no timeout none post.
- `build_entry_points` returns the `(prepare, serve)` pair for `main`. Each post is bounded by `kernel lupin post timeout seconds`.
- `build_services` builds the `KernelServices` behind the control API. Engine operations go to the persona host; the job table backs `GET /jobs` and `/status`.
- `build_kernel_job_actions` builds the actions of `memento.verify` and `archive.sweep`, which the job table cannot build itself.
- `ping_watchdog` sends `WATCHDOG=1` at half the unit's interval until stop is set, and sends nothing when none is set.
- `stop_every_session` stops all live sessions together within `kernel stop drain seconds`, and returns each outcome: drained, cut or killed.
