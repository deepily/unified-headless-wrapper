---
capability: uhw-kernel-socket-admission
pin_algorithm: py3.10.xb57c13
pins:
  - unified-headless-wrapper-builder:uhw_kernel.socket_admission.build_account_address@e414690ab1
  - unified-headless-wrapper-builder:uhw_kernel.socket_admission.list_account_addresses@1f53d9bb16
  - unified-headless-wrapper-builder:uhw_kernel.socket_admission.takes_live_answer@c8655f0648
  - unified-headless-wrapper-builder:uhw_kernel.socket_admission.asks_for_owed_answers@c96bde1c10
  - unified-headless-wrapper-builder:uhw_kernel.socket_admission.holds_socket@90b638ad96
  - unified-headless-wrapper-builder:uhw_kernel.socket_admission.get_reconnect_bounds@7b0339eac3
---
# A persona's socket: addresses, answers and reconnect waits

`uhw_kernel.socket_admission` says how a persona addresses Lupin accounts and holds its socket. It opens nothing.

- `build_account_address` builds the account address for an engine word in a project.
- `list_account_addresses` lists the accounts a host needs for its projects.
- `takes_live_answer` says whether a live answer event belongs to the persona.
- `asks_for_owed_answers` is True only when the persona has a voice name.
- `holds_socket` is True for every registry state except `closed`.
- `get_reconnect_bounds` returns the shortest and longest reconnect wait for an attempt.
