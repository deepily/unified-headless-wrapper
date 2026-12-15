---
capability: uhw-kernel-socket-catch-up
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.socket_catch_up.get_socket_level@1aa7b20251
  - unified-headless-wrapper-builder:uhw_kernel.socket_catch_up.build_socket_record@676b8c7c02
  - unified-headless-wrapper-builder:uhw_kernel.socket_catch_up.build_answers_request@44a95dc45a
  - unified-headless-wrapper-builder:uhw_kernel.socket_catch_up.read_list@88e4b8c936
  - unified-headless-wrapper-builder:uhw_kernel.socket_catch_up.read_answers@a09e1c44c1
  - unified-headless-wrapper-builder:uhw_kernel.socket_catch_up.takes_answer@52e67ceab8
  - unified-headless-wrapper-builder:uhw_kernel.socket_catch_up.build_answer_message@f4d94db747
  - unified-headless-wrapper-builder:uhw_kernel.socket_catch_up.get_next_cursor@7d8e364696
  - unified-headless-wrapper-builder:uhw_kernel.socket_catch_up.build_acknowledgement_request@2000a4f618
  - unified-headless-wrapper-builder:uhw_kernel.socket_catch_up.is_acknowledged@9c4e90a9fe
  - unified-headless-wrapper-builder:uhw_kernel.socket_catch_up.build_direct_messages_request@770dff7450
  - unified-headless-wrapper-builder:uhw_kernel.socket_catch_up.read_direct_messages@715a123c07
  - unified-headless-wrapper-builder:uhw_kernel.socket_catch_up.build_direct_message@2e45e877b7
  - unified-headless-wrapper-builder:uhw_kernel.socket_catch_up.get_retry_wait@6344500cc4
---
# Socket records and catching up over HTTP

`uhw_kernel.socket_catch_up` builds the records of a socket's life and the requests that pull what a persona missed. It opens no connection: `lupin_sender` sends what it builds. The order of a catch-up is `Inbox.catch_up`'s.

- `get_socket_level` gives the level of a socket record.
- `build_socket_record` builds a validated payload with no content, address or credential.
- `build_answers_request` builds the request for owed answers.
- `read_list` returns a named list from a 2xx reply, or None.
- `read_answers` reads the owed answers, or None for a failed request.
- `takes_answer` says whether an answer is this persona's and complete.
- `build_answer_message` builds the inbound message for an answer.
- `get_next_cursor` returns the next page's `since`, or None.
- `build_acknowledgement_request` builds the one kernel request that carries a body.
- `is_acknowledged` is True for a 2xx status. A failed acknowledgement is not retried.
- `build_direct_messages_request` builds the request for direct messages newer than a cursor.
- `read_direct_messages` reads this persona's messages, oldest first, and whether the list was cut.
- `build_direct_message` builds the inbound message for a direct message.
- `get_retry_wait` returns 1, 2, 4, 8, then 10 seconds.
