---
capability: uhw-kernel-credential-invariants
pin_algorithm: py3.10.xb57c13
pins:
  - unified-headless-wrapper-builder:uhw_kernel.credential_invariants.KernelRefused@73bd82f717
  - unified-headless-wrapper-builder:uhw_kernel.credential_invariants.list_credential_paths@89d02ea293
  - unified-headless-wrapper-builder:uhw_kernel.credential_invariants.check_credential_invariants@3e7ac84416
  - unified-headless-wrapper-builder:uhw_kernel.credential_invariants.read_service_login@97bd7160d4
  - unified-headless-wrapper-builder:uhw_kernel.credential_invariants.check_sign_in@c340eead6f
---
# Credential checks at kernel start

`uhw_kernel.credential_invariants` runs before the first persona starts and refuses the start if the credentials break a rule. `home` is the kernel account's home folder, or a temporary folder in tests.

- `KernelRefused` is the error that stops the start. Its text is what is reported.
- `list_credential_paths` returns the credential folder, the service-login file and the Lupin key file, in that order.
- `check_credential_invariants` raises `KernelRefused` for an `[owner]` section in `~/.lupin/config`.
- It also raises when a service login is an approver account, or when another account can reach any of the three paths.
- `read_service_login` reads the sign-in section fresh on every call. It returns `((address, password), None)` or `(None, sentence)`.
- An unreadable file counts as empty, and the sentence never holds the password.
- `check_sign_in` raises `KernelRefused` when the section is missing or incomplete. It also raises when the address is the owner's or an approver's.
