---
capability: uhw-kernel-session
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.session.SessionIdentity@cd1908b097
  - unified-headless-wrapper-builder:uhw_kernel.session.SessionIdentity.name@a2af3f22de
  - unified-headless-wrapper-builder:uhw_kernel.session.PressureSettings@df49b63ecc
  - unified-headless-wrapper-builder:uhw_kernel.session.VoiceOutSettings@7d14c66b4f
  - unified-headless-wrapper-builder:uhw_kernel.session.SessionSettings@da0db075a2
  - unified-headless-wrapper-builder:uhw_kernel.session.SessionCollaborators@e167b84a24
  - unified-headless-wrapper-builder:uhw_kernel.session.get_sender_of@4d1c33a38d
  - unified-headless-wrapper-builder:uhw_kernel.session.compute_occupancy@3aba576a0d
  - unified-headless-wrapper-builder:uhw_kernel.session.select_pressure_lines@01b9c87b1a
  - unified-headless-wrapper-builder:uhw_kernel.session.find_exit_signal@d211d6ab63
---
# A session's identity, settings and collaborators

`uhw_kernel.session` manages one persona's engine process, frame pump, message queue and state table. It imports nothing from Lupin and reads no settings file. State and records are on [[uhw-kernel-session-state]]; launch and adoption on [[uhw-kernel-session-process]]; exit, interrupt and stop on [[uhw-kernel-session-stop]]; messages and replies are on [[uhw-kernel-session-turns]].

- `SessionIdentity` says which persona the session serves.
- `SessionIdentity.name` returns the display name for a line written now.
- `PressureSettings` holds the context-pressure settings.
- `VoiceOutSettings` holds the three `finalize_pyramid` arguments resolved at kernel start.
- `SessionSettings` holds the values read from kernel settings and the manifest, among them the engine update policy, `trust` or `vet`. A `voice_out` of None means voice output is off. A `turn_end` of None means the turn-end policy is off.
- `SessionCollaborators` holds the injected dependencies and callbacks, among them the vetting check, the host's wake lock and the saver of each frame.
- Some reach the engine's quota and turn end: `quota_keeper`, `turn_end_judge`, `has_open_ticket`, `send_poke` and `write_queued`.
- `read_persona_setting` gives a setting as it stands now, and `acknowledge_broadcast` writes a broadcast's acknowledgement.
- `get_sender_of` names who sent a message.
- `find_exit_signal` returns the signal that ended an engine from its exit status. A negative status gives its positive number. A boxed launch's 128 plus a signal number gives that number. Anything else gives None.
- `compute_occupancy` returns one model call's prompt tokens, input plus cache read.
- `select_pressure_lines` returns the notice and respin ratios for a window ceiling.
