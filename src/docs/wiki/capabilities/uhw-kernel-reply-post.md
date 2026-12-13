---
capability: uhw-kernel-reply-post
pin_algorithm: py3.10.xb57c13
pins:
  - unified-headless-wrapper-builder:uhw_kernel.reply_post.build_reply_query@310c6b5426
  - unified-headless-wrapper-builder:uhw_kernel.reply_post.build_reply_request@bf2ce96801
  - unified-headless-wrapper-builder:uhw_kernel.reply_post.read_answer@541cb4f5c3
---
# The reply request to Lupin

`uhw_kernel.reply_post` builds the request that posts a persona's reply and reads Lupin's answer. It sends nothing itself. See [[uhw-kernel-reply-posting]].

- `build_reply_query` returns the seven query fields. It raises ValueError for a blank message or owner address, a bad persona id, or a sender that does not end in that id.
- `build_reply_request` returns the address, with the fields in the query string, and the key header. The request has no body.
- `read_answer` returns `notification_id`, `delivered` and `delivery_path` from a 2xx JSON object. A missing or wrongly typed field is None.
