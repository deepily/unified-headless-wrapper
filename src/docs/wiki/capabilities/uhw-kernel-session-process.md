---
capability: uhw-kernel-session-process
pin_algorithm: py3.10.xb57c13
pins:
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.start@3a3f8f3b71
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.launch@8b6fb667ab
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.await_launch_outcome@d94e542465
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.decide_failed_launch@a39329dc68
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.allow_launch@e53c034f34
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.start_for_queue@6156ac053b
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.adopt@fc065e75de
---
# A session's engine process: launch and adoption

These methods of `uhw_kernel.session.Session` start the engine or reattach to it. The types are on [[uhw-kernel-session]]; exit, interrupt and stop are on [[uhw-kernel-session-stop]].

- `Session.start` starts the turn watch and launches the engine.
- `Session.launch` spawns the engine and returns the launch outcome. A broken shim refuses the launch before any process starts.
- `Session.await_launch_outcome` returns started, refused or silent.
- `Session.decide_failed_launch` records a failed launch, ends the process and does not count it as a crash. An existing session holds further launches; a new one is closed.
- `Session.allow_launch` lifts one cause of a held launch and starts the engine when none is left and a message waits.
- `Session.start_for_queue` launches for queued messages and writes them as one turn.
- `Session.adopt` reattaches to an engine that outlived a kernel restart.
