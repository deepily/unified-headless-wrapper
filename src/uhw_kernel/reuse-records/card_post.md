# Reuse records of the older functions of `card_post`

Reviewer: Rachel. Head read: `15ae6d7`. Rulings rest on the source; no capability page was read.

## `card_post.silence_card`

The lookup answered `BUDGET_SPENT` and left 28 of 128 entries unchecked.

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.card_post.silence_card :: rs-cebb326002 :: unified-headless-wrapper-builder:uhw_kernel.card_post.build_card_query :: RELATED :: builds the query from such a card
SEARCHED unified-headless-wrapper-builder:uhw_kernel.card_post.silence_card :: rs-cebb326002 :: unified-headless-wrapper-builder:uhw_kernel.session_log.cap_data :: UNRELATED :: does not silence a card
SEARCHED unified-headless-wrapper-builder:uhw_kernel.card_post.silence_card :: rs-cebb326002 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.serve_kernel :: UNRELATED :: does not silence a card
SEARCHED unified-headless-wrapper-builder:uhw_kernel.card_post.silence_card :: rs-cebb326002 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.apply_start_plan :: UNRELATED :: does not silence a card
SEARCHED unified-headless-wrapper-builder:uhw_kernel.card_post.silence_card :: rs-cebb326002 :: unified-headless-wrapper-builder:uhw_kernel.notifications.build_reply_poster :: UNRELATED :: does not silence a card
RULING unified-headless-wrapper-builder:uhw_kernel.card_post.silence_card :: DISTINCT it sets the no-ring field on a copy of a card, and no other function does :: reuse-receipt: 9449e914700fefeb :: search: rs-cebb326002
REUSE-OUTCOME 9449e914700fefeb :: rs-cebb326002 :: WROTE_NEW returns the card's fields with suppress_ding true :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```
