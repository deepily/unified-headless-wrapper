# Reuse records of the older functions of `card_poster`

Reviewer: Rachel. Head read: `15ae6d7`. Rulings rest on the source; no capability page was read.

## `card_poster.CardPoster.forget_task`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.card_poster.CardPoster.forget_task :: rs-fab2d8c862 :: unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSockets.end :: UNRELATED :: does not forget a card poster's task
SEARCHED unified-headless-wrapper-builder:uhw_kernel.card_poster.CardPoster.forget_task :: rs-fab2d8c862 :: unified-headless-wrapper-builder:uhw_kernel.card_poster.CardPoster :: RELATED :: the class it belongs to
SEARCHED unified-headless-wrapper-builder:uhw_kernel.card_poster.CardPoster.forget_task :: rs-fab2d8c862 :: unified-headless-wrapper-builder:uhw_kernel.card_poster.CardPoster.schedule_post :: RELATED :: creates the task and registers this as its done callback
SEARCHED unified-headless-wrapper-builder:uhw_kernel.card_poster.CardPoster.forget_task :: rs-fab2d8c862 :: unified-headless-wrapper-builder:uhw_kernel.lupin_compat.build_ack_entry :: UNRELATED :: does not forget a card poster's task
SEARCHED unified-headless-wrapper-builder:uhw_kernel.card_poster.CardPoster.forget_task :: rs-fab2d8c862 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not forget a card poster's task
SEARCHED unified-headless-wrapper-builder:uhw_kernel.card_poster.CardPoster.forget_task :: rs-fab2d8c862 :: unified-headless-wrapper-builder:uhw_kernel.reply_post.read_answer :: UNRELATED :: does not forget a card poster's task
SEARCHED unified-headless-wrapper-builder:uhw_kernel.card_poster.CardPoster.forget_task :: rs-fab2d8c862 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.write_block :: UNRELATED :: does not forget a card poster's task
SEARCHED unified-headless-wrapper-builder:uhw_kernel.card_poster.CardPoster.forget_task :: rs-fab2d8c862 :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_broadcast_acknowledger :: UNRELATED :: does not forget a card poster's task
RULING unified-headless-wrapper-builder:uhw_kernel.card_poster.CardPoster.forget_task :: DISTINCT it drops one ended posting task from the poster's two collections, which nothing else does :: reuse-receipt: 924975cf222de575 :: search: rs-fab2d8c862
REUSE-OUTCOME 924975cf222de575 :: rs-fab2d8c862 :: WROTE_NEW discards the task and pops its context :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```
