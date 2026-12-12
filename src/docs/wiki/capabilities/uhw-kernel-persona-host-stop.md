---
capability: uhw-kernel-persona-host-stop
pin_algorithm: py3.10.xb57c13
pins:
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.stop_session@05dc4457c1
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.stop_for_kernel@d9187d52c1
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.begin_dismissal@0dd31d2ee1
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_launch_engine_version@723efb7036
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.release_waiting_respin@fade1db3de
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.begin_respin@2f6efbacd7
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.adopt@b2c5a2944a
---
# Persona host: stops, dismissal, re-spin and adoption

These `PersonaHost` methods end or replace a persona's session. Waking and delivery are on [[uhw-kernel-persona-host-wake]].

- `stop_session` stops a persona's engine session and releases its descriptors.
- `stop_for_kernel` stops the session for a kernel stop and keeps the registry row.
- `begin_dismissal` stops the session, closes the row and ends the socket.
- `begin_respin` stops the session, clears the conversation and starts a fresh one. `release_waiting_respin` starts a re-spin that waited for the turn to end.
- `read_launch_engine_version` reads the engine version for a launch and keeps the row current.
- `adopt` adopts a running engine into a new session using systemd descriptors.
