---
capability: uhw-kernel-session
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.session.SessionIdentity@cd1908b097
  - unified-headless-wrapper-builder:uhw_kernel.session.SessionIdentity.name@a2af3f22de
  - unified-headless-wrapper-builder:uhw_kernel.session.PressureSettings@df49b63ecc
  - unified-headless-wrapper-builder:uhw_kernel.session.VoiceOutSettings@7d14c66b4f
  - unified-headless-wrapper-builder:uhw_kernel.session.SessionSettings@7a446bcfb1
  - unified-headless-wrapper-builder:uhw_kernel.session.SessionCollaborators@f70febf6c8
  - unified-headless-wrapper-builder:uhw_kernel.session.get_sender_of@4d1c33a38d
  - unified-headless-wrapper-builder:uhw_kernel.session.compute_occupancy@3aba576a0d
  - unified-headless-wrapper-builder:uhw_kernel.session.select_pressure_lines@01b9c87b1a
---
# A session's identity, settings and collaborators

`uhw_kernel.session` manages one persona's engine process, frame pump, message queue and state table. It imports nothing from Lupin and reads no settings file. State and records are on [[uhw-kernel-session-state]]; launch and adoption on [[uhw-kernel-session-process]]; exit, interrupt and stop on [[uhw-kernel-session-stop]]; messages and replies are on [[uhw-kernel-session-turns]].

- `SessionIdentity` says which persona the session serves.
- `SessionIdentity.name` returns the display name for a line written now.
- `PressureSettings` holds the context-pressure settings.
- `VoiceOutSettings` holds the three `finalize_pyramid` arguments resolved at kernel start.
- `SessionSettings` holds the values read from kernel settings and the manifest. A `voice_out` of None means voice output is off.
- `SessionCollaborators` holds the injected dependencies and callbacks.
- `get_sender_of` names who sent a message.
- `compute_occupancy` returns one model call's prompt tokens, input plus cache read.
- `select_pressure_lines` returns the notice and respin ratios for a window ceiling.
