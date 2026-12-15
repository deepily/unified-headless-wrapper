---
capability: uhw-kernel-persona-socket
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.persona_socket.SocketCollaborators@ca753649c1
  - unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSocket@e44fee5858
  - unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSocket.__init__@fb7633624a
  - unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSocket.send_sign_in@f7a26e0ef6
  - unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSocket.write_socket_record@c53d1f2cae
  - unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSocket.handle_event@8854a63184
  - unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSocket.resume_catch_up@ebfe03eb06
  - unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSocket.end_catch_up@1c608dd124
  - unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSocket.run_catch_up@1d06ba35d9
  - unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSocket.deliver_caught_up@a156398166
  - unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSocket.ask@e931ebc304
  - unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSocket.pull_answers@85f2443890
  - unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSocket.pull_direct_messages@440b8914a0
  - unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSockets@5e093484a5
  - unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSockets.__init__@655f893c99
  - unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSockets.is_held@e5eb989098
  - unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSockets.start@acd7aabe93
  - unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSockets.count_sockets@892a07b7f5
  - unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSockets.resume_catch_up@8f06ca06ca
  - unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSockets.end@947e03603e
  - unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSockets.close@149d574e8f
---
# Persona socket

`uhw_kernel.persona_socket` holds one WebSocket connection for each persona. The persona host keeps them in a `PersonaSockets`. The base listener is on [[uhw-kernel-lupin-listener]].

- `SocketCollaborators` holds what the host passes once to each socket: the Lupin address and key, the timeout and the callables. The key goes only in headers.
- `PersonaSocket` manages one persona's connection, event delivery and catch-up. `send_sign_in` sends the sign-in as a JSON POST.
- `write_socket_record` writes a lifecycle record to the persona's log. An error is logged and never raised.
- `handle_event` counts a frame under its kind and passes it to the collaborator that delivers it.
- `run_catch_up` pulls missed answers and direct messages and delivers each one not yet seen. `deliver_caught_up` returns how many were new.
- `resume_catch_up` starts a catch-up skipped for want of a session. `end_catch_up` cancels one still going.
- `ask` sends a GET with jittered backoff. `pull_answers` and `pull_direct_messages` use it.
- `PersonaSockets` holds one socket for each persona. `is_held` says whether a persona has one. `start` runs a socket as a task, and returns False when one is held.
- `count_sockets` returns the sockets held, those connected and the frame counts, for `/status`.
- `resume_catch_up` passes through to the held socket. `end` closes one socket and awaits its task. `close` ends every socket at the kernel's stop.
