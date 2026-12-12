---
capability: uhw-kernel-persona-socket
pin_algorithm: py3.10.xb57c13
pins:
  - unified-headless-wrapper-builder:uhw_kernel.persona_socket.SocketCollaborators@880c40a936
  - unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSocket@478f2013de
  - unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSocket.__init__@16e91643b3
  - unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSocket.send_sign_in@4bf162a649
  - unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSocket.write_socket_record@5d74c1f854
  - unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSocket.handle_event@b2b3ce1f06
  - unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSocket.resume_catch_up@6956e88683
  - unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSocket.end_catch_up@0dc1ebbba6
  - unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSocket.run_catch_up@f3c8632d78
  - unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSocket.deliver_caught_up@c43331e0e4
  - unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSocket.ask@b3f361694c
  - unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSocket.pull_answers@677ebfa5d5
  - unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSocket.pull_direct_messages@86abd6c93a
  - unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSockets@0e783cc181
  - unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSockets.__init__@b8bf26d1f6
  - unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSockets.is_held@ef832a7ab0
  - unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSockets.start@c73d23ff1c
  - unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSockets.count_sockets@52bbe9e7aa
  - unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSockets.resume_catch_up@c721e898ef
  - unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSockets.end@9ff7dd380f
  - unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSockets.close@1b88d2a714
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
