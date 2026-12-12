---
capability: uhw-kernel-reply-posting
pin_algorithm: py3.10.xb57c13
pins:
  - unified-headless-wrapper-builder:uhw_kernel.notifications.build_spoken_message@582b9a2bbf
  - unified-headless-wrapper-builder:uhw_kernel.notifications.build_posted_abstract@47cf53c368
  - unified-headless-wrapper-builder:uhw_kernel.notifications.count_payload_bytes@97b6233369
  - unified-headless-wrapper-builder:uhw_kernel.notifications.build_voice_result@b964f8fac3
  - unified-headless-wrapper-builder:uhw_kernel.notifications.build_voice_posted@2164a28394
  - unified-headless-wrapper-builder:uhw_kernel.notifications.build_reply_poster@e55436868e
---
# Posting a reply

`uhw_kernel.notifications` builds what is posted from a finalized reply. The reply's parts are on [[uhw-kernel-reply-pyramid]].

- `build_spoken_message` joins the spoken lines into the post's message.
- `build_posted_abstract` returns the abstract with its link line, or an empty text when the reply has none.
- `count_payload_bytes` returns the UTF-8 length of the message and abstract together.
- `build_voice_result` builds the fifteen-field `voice.result` record from a finalized pyramid.
- `build_voice_posted` builds the seven-field `voice.posted` record from the sender's reply.
- `build_reply_poster` returns a coroutine function that posts one reply to Lupin.
