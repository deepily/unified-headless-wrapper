---
capability: uhw-kernel-persona-host-launch
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost@cc583e67ca
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.__init__@f46066d9a6
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_zone@4b18dfbd99
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_persona_directory@9a95144960
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.write_persona_record@e1c9a3fdff
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_capacity@58bb4ede4b
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_quota@5a1709eaf2
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_settings@86371c96c7
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.resolve_requests@7950f12419
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.fail_provision@bff2d3ce66
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.provision@25c2b63137
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_session@fad2668bd9
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.correct_sender@8066bd501d
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_post_reply@20a5625b14
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_receipt_sender@428a34fee8
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.refuse_broken_shim@fc101be7b4
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_launch_with_files@929b3c2a10
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_manifest_words@da0ab0ca77
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.post_alert_of@f222ee29b3
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.write_block@17dcf99676
---
# Persona host: provisioning and launch

`PersonaHost` provisions a persona and builds its session. The adopted-engine helpers are on [[uhw-kernel-persona-host-helpers]].

- `__init__` takes the runtime state, callbacks and optional overrides, among them the turn-end settings, the owed-rows reader and the ticket store. `get_zone` returns the application's zone, cached on first lookup.
- `get_persona_directory` returns `<kernel directory>/personas/<persona_id>`. `write_persona_record` appends a record to a persona's log, or to the kernel log when there is none.
- `build_capacity` builds the admission capacity context for a batch's engine. `build_quota` builds the quota context on the monitored engine account.
- `read_settings` returns lupin's current settings as the kernel holds them. `resolve_requests` returns the row fields for each child of a spawn body, from the operator's manifest or the role's file, overrides applied. A project other than `default` is refused.
- `provision` creates a persona's worktree, manifest and session. `fail_provision` marks a row closed with a failed spawn status and reason.
- `build_session` builds and registers an unstarted `Session`, with its box, quota keeper, turn-end judge and broadcast acknowledger. A row held on its allowance or sign-in comes back held. `correct_sender` corrects a row's `sender_id` when it differs from `build_sender_id`.
- `build_post_reply` and `build_receipt_sender` build the session's reply poster and receipt sender. Each returns None when no timeout is set. The poster carries the broadcast result priority.
- `refuse_broken_shim` refuses a launch whose shim is absent, unreadable or fails its self-test, boxed as well when the launch is boxed.
- `build_launch_with_files` builds a launch and writes its files before the engine starts.
- `get_manifest_words` extracts the four session setting words from a manifest's `watch` and `pressure` blocks.
- `post_alert_of` returns a callable that posts an alert card for a persona row. `write_block` queues a kernel block for delivery in a background task.
