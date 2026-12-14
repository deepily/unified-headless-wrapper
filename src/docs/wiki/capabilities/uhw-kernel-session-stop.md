---
capability: uhw-kernel-session-stop
pin_algorithm: py3.10.xb57c13
pins:
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.watch_process@32c43cd84c
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.record_exit@87e8ae01dd
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.handle_exit@1de738ab0d
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.record_turn_cut@2c21018d44
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.interrupt@d491b98e60
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.finish_interrupt@be59b9ca4e
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.respawn@4ec165ca71
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.end_process_group_now@d289a5c38f
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.end_process_group@7e11bb2726
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.stop@cd71168a78
---
# A session's exit, interrupt and stop

These methods of `uhw_kernel.session.Session` cut a turn, recover from an exit and stop the engine. Launch is on [[uhw-kernel-session-process]].

- `Session.watch_process` waits for the exit, records it and handles an unexpected one.
- `Session.record_exit` writes the durable `session.exited` record.
- `Session.handle_exit` handles an unrequested exit. A turn that was open is requeued as a crash block and never re-run.
- `Session.record_turn_cut` writes `turn.cut` before a busy session is stopped.
- `Session.interrupt` signals the process group of a busy session and watches for the exit.
- `Session.finish_interrupt` waits for the exit, kills at the limit and respawns.
- `Session.respawn` relaunches the same conversation and writes the queued messages.
- `Session.end_process_group_now` signals the engine's process group.
- `Session.end_process_group` signals the process group and waits until the process is gone.
- `Session.stop` drains a busy turn, closes stdin, signals the process and closes the session.
