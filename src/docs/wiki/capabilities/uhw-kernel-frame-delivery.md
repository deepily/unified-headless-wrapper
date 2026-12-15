---
capability: uhw-kernel-frame-delivery
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.frame_delivery.read_frame_text@ea97255671
  - unified-headless-wrapper-builder:uhw_kernel.frame_delivery.read_answer_data@9ba1e8ecfa
  - unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_message_from_frame@ef919c71d1
  - unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_undelivered_record@3f256ea53d
  - unified-headless-wrapper-builder:uhw_kernel.frame_delivery.tells_operator@5bcebd142a
  - unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_undelivered_card@56ca6cea94
  - unified-headless-wrapper-builder:uhw_kernel.frame_delivery.record_undelivered@16b3cd8601
  - unified-headless-wrapper-builder:uhw_kernel.frame_delivery.deliver_frame@d8a213ed66
  - unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_receipt_sender@b7674a54d8
  - unified-headless-wrapper-builder:uhw_kernel.events.EngineEvent@03a325ddb3
  - unified-headless-wrapper-builder:uhw_kernel.events.InboundMessage@e33c47e1d8
  - unified-headless-wrapper-builder:uhw_kernel.events.ResponsePyramid@57a5e08cdc
  - unified-headless-wrapper-builder:uhw_kernel.events.SessionState@d5ccc14f3f
---
# Inbound frame delivery and shared data types

`uhw_kernel.frame_delivery` turns a socket frame into an inbox message and acknowledges answers to Lupin. `uhw_kernel.events` holds the data types every module shares.

- `deliver_frame` filters, routes and delivers one parsed frame, and never raises. It returns `None` for a rejected frame and the kind word for `action` and `dm_grade` frames, which start no turn.
- It hands a `message` or `answer` frame to the host and returns its kind. A fault before the frame is a message prints the error's class name only.
- `build_message_from_frame` returns the keyword arguments of an `InboundMessage`, or `None`. A frame with direction `ai_to_ai` becomes a `dm`.
- Any other message frame becomes a `voice` message on `web`, urgent for priority `urgent` or a `!` prefix. An answer naming another asker is dropped.
- `read_answer_data` reads the answer fields from under `data` or from the top level. `read_frame_text` returns a string as it is and anything else as empty text.
- `record_undelivered` takes a message off the queue and writes one `inbox.undelivered` record. It is not tried again. A typed message also posts one alert card.
- `build_undelivered_record` builds that payload from the message's fields and the error's class name, never its text.
- `tells_operator` is true only for a typed (`voice`) message, since the catch-up fetches answers and direct messages again.
- `build_undelivered_card` returns the alert level and the words "Your message did not reach <name>". It raises `ValueError` for a blank name.
- `build_receipt_sender` returns `send_receipt( messages )`. It sends one acknowledgement to Lupin for each `answer`, and logs a failure by class name without retrying.
- `EngineEvent` is one normalized event of an engine's output, such as `text`, `tool_start`, `usage` or `result`.
- `InboundMessage` is the inbox envelope for a message to a persona. `ResponsePyramid` is a reply split into spoken lines, an abstract and a document.
- `SessionState` is the closed set of session states: `idle`, `busy`, `awaiting_human`, `interrupting`, `respawning` and `closed`.
