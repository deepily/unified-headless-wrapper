# Reuse records of the older functions of `frame_delivery`

Reviewer: Rachel. Head read: `15ae6d7`. Rulings rest on the source; no capability page was read.

## `frame_delivery.build_broadcast_acknowledger`

The lookup answered `BUDGET_SPENT` and left 28 of 128 entries unchecked.

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_broadcast_acknowledger :: rs-c4310649a2 :: unified-headless-wrapper-builder:uhw_kernel.lupin_compat.write_broadcast_ack :: RELATED :: it calls both
SEARCHED unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_broadcast_acknowledger :: rs-c4310649a2 :: unified-headless-wrapper-builder:uhw_kernel.kernel_clock.format_time :: UNRELATED :: does not build a broadcast acknowledger
SEARCHED unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_broadcast_acknowledger :: rs-c4310649a2 :: unified-headless-wrapper-builder:uhw_kernel.lupin_compat.build_ack_entry :: RELATED :: it calls both
SEARCHED unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_broadcast_acknowledger :: rs-c4310649a2 :: unified-headless-wrapper-builder:uhw_kernel.kernel_clock.format_precise_time :: UNRELATED :: does not build a broadcast acknowledger
SEARCHED unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_broadcast_acknowledger :: rs-c4310649a2 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.write_persona_record :: UNRELATED :: does not build a broadcast acknowledger
SEARCHED unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_broadcast_acknowledger :: rs-c4310649a2 :: unified-headless-wrapper-builder:uhw_kernel.inbox.Inbox.acknowledge :: UNRELATED :: does not build a broadcast acknowledger
SEARCHED unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_broadcast_acknowledger :: rs-c4310649a2 :: unified-headless-wrapper-builder:uhw_kernel.kernel_clock.get_zone :: UNRELATED :: does not build a broadcast acknowledger
SEARCHED unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_broadcast_acknowledger :: rs-c4310649a2 :: unified-headless-wrapper-builder:uhw_kernel.inbox.format_clock :: UNRELATED :: does not build a broadcast acknowledger
SEARCHED unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_broadcast_acknowledger :: rs-c4310649a2 :: unified-headless-wrapper-builder:uhw_kernel.persona_host._Clock :: UNRELATED :: does not build a broadcast acknowledger
SEARCHED unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_broadcast_acknowledger :: rs-c4310649a2 :: unified-headless-wrapper-builder:uhw_kernel.persona_host._Clock.time :: UNRELATED :: does not build a broadcast acknowledger
SEARCHED unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_broadcast_acknowledger :: rs-c4310649a2 :: unified-headless-wrapper-builder:uhw_kernel.socket_catch_up.build_acknowledgement_request :: UNRELATED :: does not build a broadcast acknowledger
SEARCHED unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_broadcast_acknowledger :: rs-c4310649a2 :: unified-headless-wrapper-builder:uhw_kernel.session.SessionCollaborators :: UNRELATED :: does not build a broadcast acknowledger
SEARCHED unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_broadcast_acknowledger :: rs-c4310649a2 :: unified-headless-wrapper-builder:uhw_kernel.socket_catch_up.build_answer_message :: UNRELATED :: does not build a broadcast acknowledger
SEARCHED unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_broadcast_acknowledger :: rs-c4310649a2 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not build a broadcast acknowledger
SEARCHED unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_broadcast_acknowledger :: rs-c4310649a2 :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_receipt_sender :: RELATED :: builds another sender, of receipts over HTTP
RULING unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_broadcast_acknowledger :: DISTINCT it binds one persona's acknowledgement writer over build_ack_entry and write_broadcast_ack, which no other function does :: reuse-receipt: 229514b1e57889e1 :: search: rs-c4310649a2
REUSE-OUTCOME 229514b1e57889e1 :: rs-c4310649a2 :: WROTE_NEW returns the coroutine that appends the completed entry :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `frame_delivery.build_broadcast_from_frame`

The lookup answered `BUDGET_SPENT` and left 28 of 128 entries unchecked.

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_broadcast_from_frame :: rs-0b5b309862 :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_message_from_frame :: RELATED :: the general builder for the other frame kinds
SEARCHED unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_broadcast_from_frame :: rs-0b5b309862 :: unified-headless-wrapper-builder:uhw_kernel.events.InboundMessage :: RELATED :: the type the arguments build
SEARCHED unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_broadcast_from_frame :: rs-0b5b309862 :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.deliver_frame :: RELATED :: routes the frame to a persona
SEARCHED unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_broadcast_from_frame :: rs-0b5b309862 :: unified-headless-wrapper-builder:uhw_kernel.socket_admission.takes_live_answer :: UNRELATED :: does not build a broadcast from a frame
SEARCHED unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_broadcast_from_frame :: rs-0b5b309862 :: unified-headless-wrapper-builder:uhw_kernel.socket_frames.read_frame_kind :: UNRELATED :: does not build a broadcast from a frame
SEARCHED unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_broadcast_from_frame :: rs-0b5b309862 :: unified-headless-wrapper-builder:uhw_kernel.pyramid.finalize_pyramid :: UNRELATED :: does not build a broadcast from a frame
SEARCHED unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_broadcast_from_frame :: rs-0b5b309862 :: unified-headless-wrapper-builder:uhw_kernel.inbox.Inbox.discard :: UNRELATED :: does not build a broadcast from a frame
RULING unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_broadcast_from_frame :: DISTINCT it reads a broadcast frame's own fields and recipient rule, which the general frame builder's other branches do not :: reuse-receipt: f42f338a5939935d :: search: rs-0b5b309862
REUSE-OUTCOME f42f338a5939935d :: rs-0b5b309862 :: WROTE_NEW returns the broadcast message's arguments or None :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `frame_delivery.build_undelivered_card`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_undelivered_card :: rs-901c0e4017 :: unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_undelivered_advice :: RELATED :: the like wording for a manager, with an error class and another sentence
SEARCHED unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_undelivered_card :: rs-901c0e4017 :: unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_human_card :: RELATED :: builds a card from such a level and body
SEARCHED unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_undelivered_card :: rs-901c0e4017 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.post_alert_of :: UNRELATED :: does not word this card
SEARCHED unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_undelivered_card :: rs-901c0e4017 :: unified-headless-wrapper-builder:uhw_kernel.api.deliver_after_reply :: UNRELATED :: does not word this card
SEARCHED unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_undelivered_card :: rs-901c0e4017 :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.record_undelivered :: RELATED :: its caller
SEARCHED unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_undelivered_card :: rs-901c0e4017 :: unified-headless-wrapper-builder:uhw_kernel.manifest.check_text_field :: UNRELATED :: does not word this card
SEARCHED unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_undelivered_card :: rs-901c0e4017 :: unified-headless-wrapper-builder:uhw_kernel.manager_advice.advise_manager :: UNRELATED :: does not word this card
SEARCHED unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_undelivered_card :: rs-901c0e4017 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.advise_undelivered :: UNRELATED :: does not word this card
SEARCHED unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_undelivered_card :: rs-901c0e4017 :: unified-headless-wrapper-builder:uhw_kernel.persona_name.get_display_name :: UNRELATED :: does not word this card
SEARCHED unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_undelivered_card :: rs-901c0e4017 :: unified-headless-wrapper-builder:uhw_kernel.card_poster.CardPoster.abandon_pending :: UNRELATED :: does not word this card
SEARCHED unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_undelivered_card :: rs-901c0e4017 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.deliver :: UNRELATED :: does not word this card
SEARCHED unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_undelivered_card :: rs-901c0e4017 :: unified-headless-wrapper-builder:uhw_kernel.session.SessionCollaborators :: UNRELATED :: does not word this card
SEARCHED unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_undelivered_card :: rs-901c0e4017 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not word this card
SEARCHED unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_undelivered_card :: rs-901c0e4017 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.write_block :: UNRELATED :: does not word this card
RULING unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_undelivered_card :: DISTINCT it words the operator's card for a typed message that was not delivered, where build_undelivered_advice words the manager's deferral :: reuse-receipt: 19ad8bca8ebb5299 :: search: rs-901c0e4017
REUSE-OUTCOME 19ad8bca8ebb5299 :: rs-901c0e4017 :: WROTE_NEW returns the alert level and one sentence naming the persona :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `frame_delivery.build_undelivered_record`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_undelivered_record :: rs-9232cbf354 :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.record_undelivered :: RELATED :: its caller
SEARCHED unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_undelivered_record :: rs-9232cbf354 :: unified-headless-wrapper-builder:uhw_kernel.card_poster.CardPoster.write_undelivered :: RELATED :: writes another record, advice.undelivered, for a card
SEARCHED unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_undelivered_record :: rs-9232cbf354 :: unified-headless-wrapper-builder:uhw_kernel.events.InboundMessage :: UNRELATED :: does not build the inbox undelivered record
SEARCHED unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_undelivered_record :: rs-9232cbf354 :: unified-headless-wrapper-builder:uhw_kernel.card_poster.CardPoster.abandon_pending :: UNRELATED :: does not build the inbox undelivered record
SEARCHED unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_undelivered_record :: rs-9232cbf354 :: unified-headless-wrapper-builder:uhw_kernel.quota_keeper.QuotaKeeper.try_card :: UNRELATED :: does not build the inbox undelivered record
SEARCHED unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_undelivered_record :: rs-9232cbf354 :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.deliver_frame :: UNRELATED :: does not build the inbox undelivered record
SEARCHED unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_undelivered_record :: rs-9232cbf354 :: unified-headless-wrapper-builder:uhw_kernel.inbox.Inbox.discard :: UNRELATED :: does not build the inbox undelivered record
SEARCHED unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_undelivered_record :: rs-9232cbf354 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.serve_kernel :: UNRELATED :: does not build the inbox undelivered record
SEARCHED unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_undelivered_record :: rs-9232cbf354 :: unified-headless-wrapper-builder:uhw_kernel.manager_advice.advise_manager :: UNRELATED :: does not build the inbox undelivered record
RULING unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_undelivered_record :: DISTINCT it builds the inbox.undelivered payload with the error's class only, which no other builder does :: reuse-receipt: d4dfa253af55dd3d :: search: rs-9232cbf354
REUSE-OUTCOME d4dfa253af55dd3d :: rs-9232cbf354 :: WROTE_NEW returns the message's five fields and the error class name :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `frame_delivery.record_undelivered`

The lookup answered `BUDGET_SPENT` and left 50 of 128 entries unchecked.

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.frame_delivery.record_undelivered :: rs-62f70a2063 :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_undelivered_record :: RELATED :: it calls these
SEARCHED unified-headless-wrapper-builder:uhw_kernel.frame_delivery.record_undelivered :: rs-62f70a2063 :: unified-headless-wrapper-builder:uhw_kernel.card_poster.CardPoster.write_undelivered :: RELATED :: writes the card's failure record
SEARCHED unified-headless-wrapper-builder:uhw_kernel.frame_delivery.record_undelivered :: rs-62f70a2063 :: unified-headless-wrapper-builder:uhw_kernel.quota_keeper.QuotaKeeper.try_card :: UNRELATED :: does not record an undelivered frame
SEARCHED unified-headless-wrapper-builder:uhw_kernel.frame_delivery.record_undelivered :: rs-62f70a2063 :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_undelivered_card :: RELATED :: it calls these
SEARCHED unified-headless-wrapper-builder:uhw_kernel.frame_delivery.record_undelivered :: rs-62f70a2063 :: unified-headless-wrapper-builder:uhw_kernel.card_poster.CardPoster.post_card :: UNRELATED :: does not record an undelivered frame
SEARCHED unified-headless-wrapper-builder:uhw_kernel.frame_delivery.record_undelivered :: rs-62f70a2063 :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.tells_operator :: RELATED :: it calls these
SEARCHED unified-headless-wrapper-builder:uhw_kernel.frame_delivery.record_undelivered :: rs-62f70a2063 :: unified-headless-wrapper-builder:uhw_kernel.card_poster.CardPoster :: UNRELATED :: does not record an undelivered frame
SEARCHED unified-headless-wrapper-builder:uhw_kernel.frame_delivery.record_undelivered :: rs-62f70a2063 :: unified-headless-wrapper-builder:uhw_kernel.inbox.Inbox.discard :: UNRELATED :: does not record an undelivered frame
SEARCHED unified-headless-wrapper-builder:uhw_kernel.frame_delivery.record_undelivered :: rs-62f70a2063 :: unified-headless-wrapper-builder:uhw_kernel.card_poster.CardPoster.deliver :: UNRELATED :: does not record an undelivered frame
SEARCHED unified-headless-wrapper-builder:uhw_kernel.frame_delivery.record_undelivered :: rs-62f70a2063 :: unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.write :: UNRELATED :: does not record an undelivered frame
SEARCHED unified-headless-wrapper-builder:uhw_kernel.frame_delivery.record_undelivered :: rs-62f70a2063 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not record an undelivered frame
SEARCHED unified-headless-wrapper-builder:uhw_kernel.frame_delivery.record_undelivered :: rs-62f70a2063 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.write_block :: UNRELATED :: does not record an undelivered frame
SEARCHED unified-headless-wrapper-builder:uhw_kernel.frame_delivery.record_undelivered :: rs-62f70a2063 :: unified-headless-wrapper-builder:uhw_kernel.api.deliver_after_reply :: RELATED :: handles a failed delivery of the other path, an API message, with other records
SEARCHED unified-headless-wrapper-builder:uhw_kernel.frame_delivery.record_undelivered :: rs-62f70a2063 :: unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.settle :: UNRELATED :: does not record an undelivered frame
SEARCHED unified-headless-wrapper-builder:uhw_kernel.frame_delivery.record_undelivered :: rs-62f70a2063 :: unified-headless-wrapper-builder:uhw_kernel.api.KernelServices :: UNRELATED :: does not record an undelivered frame
RULING unified-headless-wrapper-builder:uhw_kernel.frame_delivery.record_undelivered :: DISTINCT it handles a failed frame delivery end to end, discard, record and card, which no other function does :: reuse-receipt: 0521cf6ad9eb8efb :: search: rs-62f70a2063
REUSE-OUTCOME 0521cf6ad9eb8efb :: rs-62f70a2063 :: WROTE_NEW removes the queued message, writes inbox.undelivered and posts the card for a typed one :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `frame_delivery.tells_operator`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.frame_delivery.tells_operator :: rs-fcdbd9c1a2 :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.record_undelivered :: RELATED :: its caller
SEARCHED unified-headless-wrapper-builder:uhw_kernel.frame_delivery.tells_operator :: rs-fcdbd9c1a2 :: unified-headless-wrapper-builder:uhw_kernel.turn_end.is_person_message :: RELATED :: tests of who sent a message, for other decisions
SEARCHED unified-headless-wrapper-builder:uhw_kernel.frame_delivery.tells_operator :: rs-fcdbd9c1a2 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.is_hold_lifted_by :: RELATED :: tests of who sent a message, for other decisions
SEARCHED unified-headless-wrapper-builder:uhw_kernel.frame_delivery.tells_operator :: rs-fcdbd9c1a2 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.advise_undelivered :: UNRELATED :: does not decide whether a failure is told
SEARCHED unified-headless-wrapper-builder:uhw_kernel.frame_delivery.tells_operator :: rs-fcdbd9c1a2 :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.deliver_frame :: UNRELATED :: does not decide whether a failure is told
SEARCHED unified-headless-wrapper-builder:uhw_kernel.frame_delivery.tells_operator :: rs-fcdbd9c1a2 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.deliver :: UNRELATED :: does not decide whether a failure is told
SEARCHED unified-headless-wrapper-builder:uhw_kernel.frame_delivery.tells_operator :: rs-fcdbd9c1a2 :: unified-headless-wrapper-builder:uhw_kernel.api.deliver_after_reply :: UNRELATED :: does not decide whether a failure is told
SEARCHED unified-headless-wrapper-builder:uhw_kernel.frame_delivery.tells_operator :: rs-fcdbd9c1a2 :: unified-headless-wrapper-builder:uhw_kernel.reply_post.read_answer :: UNRELATED :: does not decide whether a failure is told
SEARCHED unified-headless-wrapper-builder:uhw_kernel.frame_delivery.tells_operator :: rs-fcdbd9c1a2 :: unified-headless-wrapper-builder:uhw_kernel.socket_frames.read_frame_kind :: UNRELATED :: does not decide whether a failure is told
SEARCHED unified-headless-wrapper-builder:uhw_kernel.frame_delivery.tells_operator :: rs-fcdbd9c1a2 :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_undelivered_card :: UNRELATED :: does not decide whether a failure is told
SEARCHED unified-headless-wrapper-builder:uhw_kernel.frame_delivery.tells_operator :: rs-fcdbd9c1a2 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not decide whether a failure is told
SEARCHED unified-headless-wrapper-builder:uhw_kernel.frame_delivery.tells_operator :: rs-fcdbd9c1a2 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.deliver :: UNRELATED :: does not decide whether a failure is told
SEARCHED unified-headless-wrapper-builder:uhw_kernel.frame_delivery.tells_operator :: rs-fcdbd9c1a2 :: unified-headless-wrapper-builder:uhw_kernel.session.SessionCollaborators :: UNRELATED :: does not decide whether a failure is told
SEARCHED unified-headless-wrapper-builder:uhw_kernel.frame_delivery.tells_operator :: rs-fcdbd9c1a2 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.write_block :: UNRELATED :: does not decide whether a failure is told
RULING unified-headless-wrapper-builder:uhw_kernel.frame_delivery.tells_operator :: DISTINCT it decides by message kind whether a failure is told to the operator, which the hold and turn-end tests do not :: reuse-receipt: c9702863aca4c00c :: search: rs-fcdbd9c1a2
REUSE-OUTCOME c9702863aca4c00c :: rs-fcdbd9c1a2 :: WROTE_NEW returns True for the typed kind only :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```
