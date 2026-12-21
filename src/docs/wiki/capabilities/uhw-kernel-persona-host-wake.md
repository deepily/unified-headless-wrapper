---
capability: uhw-kernel-persona-host-wake
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.wake_session@01e63c49d6
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.deliver@97aa1ac50a
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.queue_restarted_block@27c0713922
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.requeue_crash_block@17d3686600
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_wake_lock@8922ee1ddf
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.resume_catch_up@c77d6c44c7
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.free_scope_before_launch_of@f2eab6bc49
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.count_sockets@c8932441ae
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.has_room_to_wake@6f434a3278
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_sockets@c443cac692
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_inbox@d30b21cc00
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.deliver_pulled@86a116171b
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.deliver_frame@7bb1aa19a7
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.start_socket@4896ab4073
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.start_open_sockets@c2706c5783
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.end_socket@7c14f25ae2
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.close_sockets@70bbdae8fe
---
# Persona host: waking, delivery, sockets and stops

These `PersonaHost` methods wake, feed and end a persona's session. The socket itself is on [[uhw-kernel-persona-socket]].

- `wake_session` resumes a session from its rendered manifest and stored conversation. `deliver` delivers a message, waking the session first if needed. It lifts an operator's hold first, when `is_hold_lifted_by` accepts the message.
- `queue_restarted_block` and `requeue_crash_block` put the `restarted` block and the crash block at the head of a woken session's inbox after a kernel restart. The crash block keeps the text it repeats.
- `get_wake_lock` returns the lock that serializes a persona's wake, stop and replace. `has_room_to_wake` says whether the host has room to wake a persona; its memory count includes the vetting trials' rows.
- `free_scope_before_launch_of` frees a persona's scope name just before its engine is launched.
- `get_sockets` returns the host's `PersonaSockets`, created with a `SignInGate` on first use. `count_sockets` counts them for `/status`.
- `start_socket` starts one persona's socket, and none for a vetting trial's row. `start_open_sockets` starts sockets for all non-closed rows and returns their ids.
- `end_socket` closes a persona's socket as a dismissal. `close_sockets` closes every socket at the kernel's stop. `resume_catch_up` runs a catch-up that was waiting.
- `get_inbox` returns the persona's `Inbox` as its session holds it, or None. `deliver_pulled` and `deliver_frame` deliver a caught-up message and a frame.
