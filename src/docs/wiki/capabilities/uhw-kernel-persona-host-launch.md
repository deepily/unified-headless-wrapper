---
capability: uhw-kernel-persona-host-launch
pin_algorithm: py3.10.xb57c13
pins:
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost@5fc7ff7eac
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.__init__@6980d9930a
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_zone@9aaaafbcbc
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_persona_directory@44b4cf5108
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.write_persona_record@fe9f169857
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_capacity@9b7fbd3365
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_quota@6592ef3b99
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_settings@cead659ebe
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.resolve_requests@339173bf9a
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.fail_provision@496ad63d8b
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.provision@f24bec5450
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_session@c6fa66081a
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.correct_sender@d590556ed6
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_post_reply@884f6d43ae
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_receipt_sender@7aeed0cf25
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.refuse_broken_shim@6445dd83a3
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_launch_with_files@c127fe22df
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_manifest_words@9471596533
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.post_alert_of@71abd68860
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.write_block@d22dff50b8
---
# Persona host: provisioning and launch

`PersonaHost` provisions a persona and builds its session. The adopted-engine helpers are on [[uhw-kernel-persona-host-helpers]].

- `__init__` takes the runtime state, callbacks and optional overrides. `get_zone` returns the application's zone, cached on first lookup.
- `get_persona_directory` returns `<kernel directory>/personas/<persona_id>`. `write_persona_record` appends a record to a persona's log, or to the kernel log when there is none.
- `build_capacity` builds the admission capacity context for a batch's engine. `build_quota` builds the quota context on the monitored engine account.
- `read_settings` returns lupin's current settings as the kernel holds them. `resolve_requests` returns the row fields for each child of a spawn body, from the operator's manifest or the role's file, overrides applied and validated.
- `provision` creates a persona's worktree, manifest and session. `fail_provision` marks a row closed with a failed spawn status and reason.
- `build_session` builds and registers an unstarted `Session`. `correct_sender` corrects a row's `sender_id` when it differs from `build_sender_id`.
- `build_post_reply` and `build_receipt_sender` build the session's reply poster and receipt sender. Each returns None when no timeout is set.
- `refuse_broken_shim` refuses a launch whose shim is absent, unreadable or fails its self-test.
- `build_launch_with_files` builds a launch and writes its files before the engine starts.
- `get_manifest_words` extracts the four session setting words from a manifest's rules.
- `post_alert_of` returns a callable that posts an alert card for a persona row. `write_block` queues a kernel block for delivery in a background task.
