---
capability: uhw-kernel-session
pin_algorithm: py3.10.xb57c13
pins:
  - unified-headless-wrapper-builder:uhw_kernel.session.SessionIdentity@e05763cdbd
  - unified-headless-wrapper-builder:uhw_kernel.session.SessionIdentity.name@e18145b4ab
  - unified-headless-wrapper-builder:uhw_kernel.session.PressureSettings@c6039510be
  - unified-headless-wrapper-builder:uhw_kernel.session.VoiceOutSettings@8d76e3f71a
  - unified-headless-wrapper-builder:uhw_kernel.session.SessionSettings@573fd3846f
  - unified-headless-wrapper-builder:uhw_kernel.session.SessionCollaborators@c435c2337b
  - unified-headless-wrapper-builder:uhw_kernel.session.get_sender_of@099420ea83
  - unified-headless-wrapper-builder:uhw_kernel.session.compute_occupancy@45cfd0eba0
  - unified-headless-wrapper-builder:uhw_kernel.session.select_pressure_lines@303383ff6f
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
