---
capability: uhw-kernel-persona-host-launch
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost@f525066805
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.__init__@cb6432cc20
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_zone@4b18dfbd99
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_persona_directory@9a95144960
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.write_persona_record@e1c9a3fdff
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_capacity@58bb4ede4b
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_quota@5a1709eaf2
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_settings@86371c96c7
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.resolve_requests@7950f12419
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.fail_provision@bff2d3ce66
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.provision@1323fd4ebf
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_session@e78e0ffefe
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.correct_sender@8066bd501d
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_post_reply@20a5625b14
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_receipt_sender@428a34fee8
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.refuse_broken_shim@fc101be7b4
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_launch_with_files@a48ca17f33
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.make_hook_file_before_launch@658b648fd6
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_manifest_words@da0ab0ca77
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.post_alert_of@f222ee29b3
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.write_block@128b17a27e
---
# Persona host: provisioning and launch

`PersonaHost` provisions a persona and builds its session. The adopted-engine helpers are on [[uhw-kernel-persona-host-helpers]].

- `__init__` takes the runtime state, callbacks and optional overrides, among them the turn-end settings and the owed-rows reader. It also takes the ticket store and the vetting trial's runner and limits. `get_zone` returns the application's zone, cached on first lookup.
- `get_persona_directory` returns `<kernel directory>/personas/<persona_id>`. `write_persona_record` appends a record to a persona's log, or to the kernel log when there is none. `build_capacity` builds the admission capacity context for a batch's engine. `build_quota` builds the quota context on the monitored engine account.
- `read_settings` returns lupin's current settings as the kernel holds them. `resolve_requests` returns the row fields for each child of a spawn body, from the operator's manifest or the role's file, overrides applied. A project other than `default` is refused.
- `provision` creates a persona's worktree, manifest and session. Under the `vet` update policy its start holds the persona's wake lock, so a dismissal waits for a trial. A failed start ends through `end_failed_provision`, which a vetting trial's failure shares. `fail_provision` marks a row closed with a failed spawn status and reason.
- `build_session` builds and registers an unstarted `Session`, with its box, quota keeper, turn-end judge and broadcast acknowledger. A row held on its allowance or sign-in comes back held. A vetting trial's row is given `build_trial_collaborators`: its box, shim check and log are real, and its blocks, cards and alerts go nowhere. `correct_sender` corrects a row's `sender_id` when it differs from `build_sender_id`.
- `build_post_reply` and `build_receipt_sender` build the session's reply poster and receipt sender. Each returns None when no timeout is set. The poster carries the broadcast result priority.
- `refuse_broken_shim` refuses a launch whose shim is absent, unreadable or fails its self-test, boxed as well when the launch is boxed.
- `build_launch_with_files` builds a launch and writes its files through `render_launch_files`, before the box's line is built. A file the builder adds afterwards is written then. A worktree the kernel cannot render into raises `LaunchRefused`.
- `build_launch_with_files` first calls `make_hook_file_before_launch`, for either engine, boxed or not. That makes the file of [[uhw-kernel-engine-account-host]], records the host's first fault as `engine.hook_file_unusable` at notice level, and refuses no launch.
- `get_manifest_words` extracts the four session setting words from a manifest's `watch` and `pressure` blocks. `post_alert_of` returns a callable that posts an alert card for a persona row. `write_block` queues a kernel block for delivery in a background task; it writes none to a trial row, which is not a persona.
