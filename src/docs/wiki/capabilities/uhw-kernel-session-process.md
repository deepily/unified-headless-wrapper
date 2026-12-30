---
capability: uhw-kernel-session-process
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.start@8ca66828fb
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.launch@2f7c9c5596
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.await_launch_outcome@d7047217a6
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.decide_failed_launch@1e4b6be526
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.allow_launch@d059711cb8
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.start_for_queue@fca8bf002d
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.adopt@6d1311beac
---
# A session's engine process: launch and adoption

These methods of `uhw_kernel.session.Session` start the engine or reattach to it. The types are on [[uhw-kernel-session]]; exit, interrupt and stop are on [[uhw-kernel-session-stop]].

- `Session.start` starts the turn watch and launches the engine.
- `Session.launch` spawns the engine and returns the launch outcome. Under the `vet` policy it first asks the vetting check about the engine's version. A refusal or an unfinished trial ends the launch with no process. A broken shim, an unbuildable box or unreadable settings refuse it before any process starts. See [[uhw-kernel-session-launch-refusal]].
- `Session.await_launch_outcome` returns started, refused or silent.
- `Session.decide_failed_launch` records a failed launch, ends the process and does not count it as a crash. For a refused launch it keeps the permission sentence, when there is one, else the engine's sentence, as `refusal_sentence`. An existing session holds further launches, tried again at its next message when the hold is for vetting; a new one is closed. A lost stored conversation is a resume mismatch instead, and one launch with no conversation may follow. It returns the launch outcome.
- `Session.allow_launch` lifts one cause of a held launch and starts the engine when none is left and a message waits.
- `Session.start_for_queue` launches for queued messages and writes them as one turn. A woken session is watched as a started one is.
- `Session.adopt` reattaches to an engine that outlived a kernel restart. It takes the row's `boxed`, as its launch wrote it.
