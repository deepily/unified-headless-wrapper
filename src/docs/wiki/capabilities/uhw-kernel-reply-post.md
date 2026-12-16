---
capability: uhw-kernel-reply-post
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.reply_post.build_reply_query@b79f52bfca
  - unified-headless-wrapper-builder:uhw_kernel.reply_post.build_reply_request@6d296830b7
  - unified-headless-wrapper-builder:uhw_kernel.reply_post.read_answer@4a828902ab
---
# The reply request to Lupin

`uhw_kernel.reply_post` builds the request that posts a persona's reply and reads Lupin's answer. It sends nothing itself. See [[uhw-kernel-reply-posting]].

- `build_reply_query` returns the seven query fields. With a broadcast priority, it sets that priority and adds `suppress_ding`. It raises ValueError for a blank message or owner address, a bad persona id, or a sender that does not end in that id.
- `build_reply_request` returns the address, with the fields in the query string, and the key header. The request has no body.
- `read_answer` returns `notification_id`, `delivered` and `delivery_path` from a 2xx JSON object. A missing or wrongly typed field is None.
