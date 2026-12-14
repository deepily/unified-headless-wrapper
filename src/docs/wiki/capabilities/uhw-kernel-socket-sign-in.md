---
capability: uhw-kernel-socket-sign-in
pin_algorithm: py3.10.xb57c13
pins:
  - unified-headless-wrapper-builder:uhw_kernel.socket_sign_in.read_sign_in@f4ce26722e
  - unified-headless-wrapper-builder:uhw_kernel.socket_sign_in.find_sign_in_fault@f9c032d282
  - unified-headless-wrapper-builder:uhw_kernel.socket_sign_in.classify_sign_in_answer@18f5cc69d0
  - unified-headless-wrapper-builder:uhw_kernel.socket_sign_in.SignInGate@2e705cd31f
  - unified-headless-wrapper-builder:uhw_kernel.socket_sign_in.SignInGate.__init__@5b7b3d2a7a
  - unified-headless-wrapper-builder:uhw_kernel.socket_sign_in.SignInGate.may_try@9dd9ab6aeb
  - unified-headless-wrapper-builder:uhw_kernel.socket_sign_in.SignInGate.note_answer@6c89fcb52b
  - unified-headless-wrapper-builder:uhw_kernel.socket_sign_in.SignInGate.reset@3fa1493a4d
  - unified-headless-wrapper-builder:uhw_kernel.socket_sign_in.build_refusal_card@e778192be8
  - unified-headless-wrapper-builder:uhw_kernel.socket_sign_in.build_auth_message@776e0ef275
---
# Signing in to Lupin for a persona's socket

`uhw_kernel.socket_sign_in` decides how the kernel signs in with its service account to hold a persona's socket. It does no file or network I/O.

- `read_sign_in` reads the email and password of a config section, or why the start is refused.
- `find_sign_in_fault` refuses an address that is the owner's or an approver's.
- `classify_sign_in_answer` sorts an answer as accepted, refused or away. A refusal is not retried.
- `SignInGate` is the one gate every persona's socket shares.
- `SignInGate.__init__` starts with no refusal.
- `SignInGate.may_try` is True until a refusal is noted.
- `SignInGate.note_answer` is True once for a run of refusals, so one card is posted.
- `SignInGate.reset` opens the gate again.
- `build_refusal_card` builds the card's sentence, with no address or password.
- `build_auth_message` builds the socket's first message.
