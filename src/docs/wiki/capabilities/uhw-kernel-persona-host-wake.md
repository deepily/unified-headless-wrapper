---
capability: uhw-kernel-persona-host-wake
pin_algorithm: py3.10.xb57c13
pins:
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.wake_session@72dc4bfc28
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.deliver@937328f19c
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.queue_restarted_block@2bacefc7fd
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.requeue_crash_block@ee56ffbb11
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_wake_lock@b7cbcbae68
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.resume_catch_up@bf57511926
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.free_scope_before_launch_of@f62ef2d8e5
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.count_sockets@7f5bba1b5f
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.has_room_to_wake@4f3f1c7346
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_sockets@e970e712e9
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_inbox@d3f7971713
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.deliver_pulled@6aef44e142
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.deliver_frame@f1044f8059
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.start_socket@3e798c93bb
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.start_open_sockets@dec266347b
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.end_socket@3c5771f8e8
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.close_sockets@13aeea9c74
---
# Persona host: waking, delivery, sockets and stops

These `PersonaHost` methods wake, feed and end a persona's session. The socket itself is on [[uhw-kernel-persona-socket]].

- `wake_session` resumes a session from its rendered manifest and stored conversation. `deliver` delivers a message, waking the session first if needed.
- `queue_restarted_block` and `requeue_crash_block` put the `restarted` block and the crash block at the head of a woken session's inbox after a kernel restart.
- `get_wake_lock` returns the lock that serializes a persona's wake, stop and replace. `has_room_to_wake` says whether the host has room to wake a persona.
- `free_scope_before_launch_of` frees a persona's scope name just before its engine is launched.
- `get_sockets` returns the host's `PersonaSockets`, created with a `SignInGate` on first use. `count_sockets` counts them for `/status`.
- `start_socket` starts one persona's socket. `start_open_sockets` starts sockets for all non-closed rows and returns their ids.
- `end_socket` closes a persona's socket as a dismissal. `close_sockets` closes every socket at the kernel's stop. `resume_catch_up` runs a catch-up that was waiting.
- `get_inbox` returns the persona's `Inbox` as its session holds it, or None. `deliver_pulled` and `deliver_frame` deliver a caught-up message and a frame.
