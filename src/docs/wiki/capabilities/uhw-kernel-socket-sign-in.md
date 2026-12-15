---
capability: uhw-kernel-socket-sign-in
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.socket_sign_in.read_sign_in@b443777caf
  - unified-headless-wrapper-builder:uhw_kernel.socket_sign_in.find_sign_in_fault@096c7770cf
  - unified-headless-wrapper-builder:uhw_kernel.socket_sign_in.classify_sign_in_answer@3c57ec4c98
  - unified-headless-wrapper-builder:uhw_kernel.socket_sign_in.SignInGate@30aa0e2be5
  - unified-headless-wrapper-builder:uhw_kernel.socket_sign_in.SignInGate.__init__@6c3b8ab1aa
  - unified-headless-wrapper-builder:uhw_kernel.socket_sign_in.SignInGate.may_try@1326cba0b4
  - unified-headless-wrapper-builder:uhw_kernel.socket_sign_in.SignInGate.note_answer@1863cf1d4d
  - unified-headless-wrapper-builder:uhw_kernel.socket_sign_in.SignInGate.reset@b4962a85c3
  - unified-headless-wrapper-builder:uhw_kernel.socket_sign_in.build_refusal_card@10d46eb00c
  - unified-headless-wrapper-builder:uhw_kernel.socket_sign_in.build_auth_message@632669e21a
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
