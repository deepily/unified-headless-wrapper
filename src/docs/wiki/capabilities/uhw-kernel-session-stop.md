---
capability: uhw-kernel-session-stop
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.watch_process@460808e538
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.record_exit@567930bbf2
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.handle_exit@68d96adee2
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.record_turn_cut@5cfcb144a2
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.interrupt@9e21c2c71e
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.finish_interrupt@b660a66a9c
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.respawn@242d3e8851
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.end_process_group_now@9bcd74ed0c
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.end_process_group@e4c1dc93ed
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.stop@b00033f214
---
# A session's exit, interrupt and stop

These methods of `uhw_kernel.session.Session` cut a turn, recover from an exit and stop the engine. Launch is on [[uhw-kernel-session-process]].

- `Session.watch_process` waits for the exit, records it and handles an unexpected one.
- `Session.record_exit` writes the durable `session.exited` record. Its signal is as `find_exit_signal` gives it.
- `Session.handle_exit` handles an unrequested exit. A turn that was open is requeued as a crash block and never re-run. A held persona is settled instead and counts no crash.
- `Session.record_turn_cut` writes `turn.cut` before a busy session is stopped.
- `Session.interrupt` signals the process group of a busy session and watches for the exit. For a quota stop the reopening line speaks for the cut turn.
- `Session.finish_interrupt` waits for the exit and kills at the limit. It then respawns, or settles a held persona with no relaunch.
- `Session.respawn` relaunches the same conversation and writes the queued messages. Under `vet` it holds the host's wake lock around the launch and does not launch a session closed while it waited.
- `Session.end_process_group_now` signals the engine's process group.
- `Session.end_process_group` signals the process group and waits until the process is gone.
- `Session.stop` drains a busy turn, closes stdin, signals the process and closes the session. A drain of 0 still cuts a busy engine. Its `session.stopped` record says `stopped_in_turn`.
