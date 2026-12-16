---
capability: uhw-kernel-session-stop
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.watch_process@460808e538
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.record_exit@bbf3e93e93
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.handle_exit@dea876bf34
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.record_turn_cut@5cfcb144a2
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.interrupt@77159e8820
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.finish_interrupt@7c07cc7654
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.respawn@6cc587205c
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.end_process_group_now@9bcd74ed0c
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.end_process_group@e4c1dc93ed
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.stop@d047e52311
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
- `Session.stop` drains a busy turn, closes stdin, signals the process and closes the session. Its `session.stopped` record says `stopped_in_turn`.
