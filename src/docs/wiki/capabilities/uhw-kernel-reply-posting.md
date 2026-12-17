---
capability: uhw-kernel-reply-posting
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.notifications.build_spoken_message@52d05ea402
  - unified-headless-wrapper-builder:uhw_kernel.notifications.build_posted_abstract@a3d32a0ad5
  - unified-headless-wrapper-builder:uhw_kernel.notifications.count_payload_bytes@855d3d0585
  - unified-headless-wrapper-builder:uhw_kernel.notifications.build_voice_result@05543faf68
  - unified-headless-wrapper-builder:uhw_kernel.notifications.build_voice_posted@331d653db8
  - unified-headless-wrapper-builder:uhw_kernel.notifications.build_reply_poster@e431493922
  - unified-headless-wrapper-builder:uhw_kernel.notifications.is_broadcast_only@8123b1003d
---
# Posting a reply

`uhw_kernel.notifications` builds what is posted from a finalized reply. The reply's parts are on [[uhw-kernel-reply-pyramid]].

- `build_spoken_message` joins the spoken lines into the post's message.
- `build_posted_abstract` returns the abstract with its link line, or an empty text when the reply has none.
- `count_payload_bytes` returns the UTF-8 length of the message and abstract together.
- `build_voice_result` builds the seventeen-field `voice.result` record from a finalized pyramid. The new fields are `spoken_sha256`, the SHA-256 of the spoken text, and `broadcast_only`.
- `is_broadcast_only` is true when a turn's envelope holds at least one message and every one is a `broadcast`.
- `build_voice_posted` builds the eight-field `voice.posted` record from the sender's reply. It adds Lupin's `connection_count`.
- `build_reply_poster` returns a coroutine function that posts one reply to Lupin. A broadcast-only reply goes at `broadcast_priority` with the ding suppressed.
