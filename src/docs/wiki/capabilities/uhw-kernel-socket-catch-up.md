---
capability: uhw-kernel-socket-catch-up
pin_algorithm: py3.10.xb57c13
pins:
  - unified-headless-wrapper-builder:uhw_kernel.socket_catch_up.get_socket_level@f30da28939
  - unified-headless-wrapper-builder:uhw_kernel.socket_catch_up.build_socket_record@a07d77111d
  - unified-headless-wrapper-builder:uhw_kernel.socket_catch_up.build_answers_request@50ee866e81
  - unified-headless-wrapper-builder:uhw_kernel.socket_catch_up.read_list@f51a77a26e
  - unified-headless-wrapper-builder:uhw_kernel.socket_catch_up.read_answers@bd96b8f658
  - unified-headless-wrapper-builder:uhw_kernel.socket_catch_up.takes_answer@0c6569cc8f
  - unified-headless-wrapper-builder:uhw_kernel.socket_catch_up.build_answer_message@d7bbd508c3
  - unified-headless-wrapper-builder:uhw_kernel.socket_catch_up.get_next_cursor@baed0356d2
  - unified-headless-wrapper-builder:uhw_kernel.socket_catch_up.build_acknowledgement_request@73f46d4867
  - unified-headless-wrapper-builder:uhw_kernel.socket_catch_up.is_acknowledged@ef35b9d6fd
  - unified-headless-wrapper-builder:uhw_kernel.socket_catch_up.build_direct_messages_request@1676d7846b
  - unified-headless-wrapper-builder:uhw_kernel.socket_catch_up.read_direct_messages@77900f00b4
  - unified-headless-wrapper-builder:uhw_kernel.socket_catch_up.build_direct_message@c148658812
  - unified-headless-wrapper-builder:uhw_kernel.socket_catch_up.get_retry_wait@7f3ee1451f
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
