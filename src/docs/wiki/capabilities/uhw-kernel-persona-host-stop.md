---
capability: uhw-kernel-persona-host-stop
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.stop_session@27958d6f61
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.stop_for_kernel@f1897fe20b
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.begin_dismissal@3a9578a3c2
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_launch_engine_version@03c2c30de0
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.release_waiting_respin@53edbf8108
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.begin_respin@508c837bbf
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.adopt@ad0925a5c6
---
# Persona host: stops, dismissal, re-spin and adoption

These `PersonaHost` methods end or replace a persona's session. Waking and delivery are on [[uhw-kernel-persona-host-wake]].

- `stop_session` stops a persona's engine session and releases its descriptors.
- `stop_for_kernel` stops the session for a kernel stop and keeps the registry row.
- `begin_dismissal` stops the session, closes the row and ends the socket.
- `begin_respin` stops the session, clears the conversation and starts a fresh one. A persona held on its allowance or sign-in is not re-spun. A refused or silent launch keeps its queue. `release_waiting_respin` starts a re-spin that waited for the turn to end.
- `read_launch_engine_version` reads the engine version for a launch and keeps the row current. Under the `vet` update policy it reads the version from the vetted-versions file when a judged entry matches the program file.
- `adopt` adopts a running engine into a new session using systemd descriptors. The session takes the row's `boxed`.
