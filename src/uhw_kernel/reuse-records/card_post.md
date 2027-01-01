# Reuse records of the older functions of `card_post`

Reviewer: Rachel. Head read: `15ae6d7`. Rulings rest on the source; no capability page was read.

## `card_post.silence_card`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.card_post.silence_card :: rs-a56cbbbff5 :: unified-headless-wrapper-builder:uhw_kernel.card_post.build_card_query :: RELATED :: builds the query from such a card
SEARCHED unified-headless-wrapper-builder:uhw_kernel.card_post.silence_card :: rs-a56cbbbff5 :: unified-headless-wrapper-builder:uhw_kernel.session_log.cap_data :: UNRELATED :: does not silence a card
SEARCHED unified-headless-wrapper-builder:uhw_kernel.card_post.silence_card :: rs-a56cbbbff5 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.serve_kernel :: UNRELATED :: does not silence a card
SEARCHED unified-headless-wrapper-builder:uhw_kernel.card_post.silence_card :: rs-a56cbbbff5 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.apply_start_plan :: UNRELATED :: does not silence a card
SEARCHED unified-headless-wrapper-builder:uhw_kernel.card_post.silence_card :: rs-a56cbbbff5 :: unified-headless-wrapper-builder:uhw_kernel.notifications.build_reply_poster :: UNRELATED :: does not silence a card
RULING unified-headless-wrapper-builder:uhw_kernel.card_post.silence_card :: DISTINCT it sets the no-ring field on a copy of a card, and no other function does :: reuse-receipt: 36c178a09e67529d :: search: rs-a56cbbbff5
REUSE-OUTCOME 36c178a09e67529d :: rs-a56cbbbff5 :: WROTE_NEW returns the card's fields with suppress_ding true :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```
