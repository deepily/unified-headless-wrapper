---
capability: uhw-kernel-owed-set
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.owed_set.build_owed_address@e4762a95af
  - unified-headless-wrapper-builder:uhw_kernel.owed_set.read_owed_rows@a314695d23
  - unified-headless-wrapper-builder:uhw_kernel.owed_set.read_owed_set@a2cb897a55
  - unified-headless-wrapper-builder:uhw_kernel.owed_set.read_owed_set_or_none@d06ff2c8a2
---
# Reading a persona's owed set

`uhw_kernel.owed_set` reads a persona's owed task rows from Lupin's task store with one GET and no retry. It imports only the standard library and two kernel modules. The turn-end policy reads the answer; see [[uhw-kernel-turn-end]].

- `build_owed_address` builds the address of the GET. It asks for the persona's owed rows, at most 500, in the short form of a row. It raises `ValueError` for a blank key, since Lupin would answer a blank owner with every persona's rows.
- `read_owed_rows` reads the rows from the body of a 200 answer. It returns the rows, each with its id, status and title, and whether Lupin holds more than it sent.
- It raises `LupinRefused` when the body is not JSON, holds no list of tasks or has a row with no id.
- `read_owed_set` fetches one persona's owed rows and returns what `read_owed_rows` returns. An empty list is a persona that owes nothing.
- It raises `LupinUnreachable` when the connection fails or times out, and `LupinRefused` when the status is not 200.
- `read_owed_set_or_none` returns the rows, or None when Lupin could not be reached or refused, or the key is blank. The verdict is then `unknown`: no poke, no idle card, a retry at the next tick.
