---
capability: uhw-kernel-session-launch-refusal
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.check_hook@8694f4b579
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.refuse_before_spawn@4c179d9e81
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.report_resume_mismatch@5e78776546
---
# A session's refused launch and resume mismatch

These methods of `uhw_kernel.session.Session` handle a launch that does not start, and a stored conversation the engine does not honour. Launch itself is on [[uhw-kernel-session-process]].

- `Session.check_hook` runs the hook's check for one launch. A bare launch calls `check_shim()`. A boxed launch calls it through the box and raises `LaunchRefused` (`hook_check_failed`) when it refuses.
- `Session.refuse_before_spawn` records a launch refused before any process started. It writes `session.launch_refused`, keeps the refusal's sentence as the session's `refusal_sentence` for a vetting trial's card and row, and tells the manager once. It returns the refused outcome.
- When the launch reason is `start`, a new persona's spawn is then marked failed with the reason word, and its session is closed. Unreadable settings are worded `configuration`, with the sentence as detail. A version that did not pass vetting is worded `engine_vetting_failed`, and the manager is told that the engine did not pass vetting.
- Any other session, and a new one refused at `message` or `respawn`, is left idle with no process. `session.resume_deferred` carries the reason word and the persona may try again.
- `Session.report_resume_mismatch` writes one durable `session.resume_mismatch` and posts one alert. It sets `mismatch_close` unless the manifest says `continue`.
- It serves both ways an engine can fail to honour the stored conversation. One is a different conversation id at `init`. The other is a refused launch that says it does not have the conversation.
