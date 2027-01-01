# Reuse records of the older functions of `turn_end`

Reviewer: Tiffany. Head read: `15ae6d7`. Rulings rest on the source; no capability page was read.

## `turn_end.build_stored_hold`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end.build_stored_hold :: rs-ab78c59ed4 :: unified-headless-wrapper-builder:uhw_kernel.turn_end.Hold :: RELATED :: The type it reads.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end.build_stored_hold :: rs-ab78c59ed4 :: unified-headless-wrapper-builder:uhw_kernel.api.HoldBody :: UNRELATED :: Bodies, frames and session holds.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end.build_stored_hold :: rs-ab78c59ed4 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.hold :: UNRELATED :: Bodies, frames and session holds.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end.build_stored_hold :: rs-ab78c59ed4 :: unified-headless-wrapper-builder:uhw_kernel.turn_end.declare_hold :: RELATED :: Makes the Hold that is stored.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end.build_stored_hold :: rs-ab78c59ed4 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: Bodies, frames and session holds.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end.build_stored_hold :: rs-ab78c59ed4 :: unified-headless-wrapper-builder:uhw_kernel.events.EngineEvent :: UNRELATED :: Bodies, frames and session holds.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end.build_stored_hold :: rs-ab78c59ed4 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.decide_failed_launch :: UNRELATED :: Bodies, frames and session holds.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end.build_stored_hold :: rs-ab78c59ed4 :: unified-headless-wrapper-builder:uhw_kernel.deferred_wake.build_deferral_advice :: UNRELATED :: Bodies, frames and session holds.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end.build_stored_hold :: rs-ab78c59ed4 :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.read_answer_data :: UNRELATED :: Bodies, frames and session holds.
RULING unified-headless-wrapper-builder:uhw_kernel.turn_end.build_stored_hold :: DISTINCT It turns a Hold into the row's stored object with sorted covers and the issuer. :: reuse-receipt: b9e6ed24af0288d7 :: search: rs-ab78c59ed4
REUSE-OUTCOME b9e6ed24af0288d7 :: rs-ab78c59ed4 :: WROTE_NEW the stored form of a hold :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `turn_end.decide_idle_card`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end.decide_idle_card :: rs-13bf454b5d :: unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.settle :: RELATED :: Calls it and sends the card.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end.decide_idle_card :: rs-13bf454b5d :: unified-headless-wrapper-builder:uhw_kernel.turn_end.IdleCardDecision :: RELATED :: The value it returns.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end.decide_idle_card :: rs-13bf454b5d :: unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.judge_turn_end :: UNRELATED :: Card delivery and other builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end.decide_idle_card :: rs-13bf454b5d :: unified-headless-wrapper-builder:uhw_kernel.card_poster.CardPoster.schedule_post :: UNRELATED :: Card delivery and other builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end.decide_idle_card :: rs-13bf454b5d :: unified-headless-wrapper-builder:uhw_kernel.turn_end.decide_turn_end :: UNRELATED :: Card delivery and other builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end.decide_idle_card :: rs-13bf454b5d :: unified-headless-wrapper-builder:uhw_kernel.card_poster.CardPoster.post_card :: UNRELATED :: Card delivery and other builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end.decide_idle_card :: rs-13bf454b5d :: unified-headless-wrapper-builder:uhw_kernel.session.Session.watch_turn :: UNRELATED :: Card delivery and other builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end.decide_idle_card :: rs-13bf454b5d :: unified-headless-wrapper-builder:uhw_kernel.turn_end.mark_idle_card_due :: UNRELATED :: Card delivery and other builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end.decide_idle_card :: rs-13bf454b5d :: unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.__init__ :: UNRELATED :: Card delivery and other builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end.decide_idle_card :: rs-13bf454b5d :: unified-headless-wrapper-builder:uhw_kernel.card_poster.CardPoster :: UNRELATED :: Card delivery and other builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end.decide_idle_card :: rs-13bf454b5d :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_message_from_frame :: UNRELATED :: Card delivery and other builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end.decide_idle_card :: rs-13bf454b5d :: unified-headless-wrapper-builder:uhw_kernel.socket_frames.read_frame_kind :: UNRELATED :: Card delivery and other builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end.decide_idle_card :: rs-13bf454b5d :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_broadcast_from_frame :: UNRELATED :: Card delivery and other builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end.decide_idle_card :: rs-13bf454b5d :: unified-headless-wrapper-builder:uhw_kernel.inbox.Inbox.discard :: UNRELATED :: Card delivery and other builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end.decide_idle_card :: rs-13bf454b5d :: unified-headless-wrapper-builder:uhw_kernel.inbox.Inbox.receive :: UNRELATED :: Card delivery and other builders.
RULING unified-headless-wrapper-builder:uhw_kernel.turn_end.decide_idle_card :: DISTINCT It decides from a verdict whether the idle card is posted now and what stays owed. :: reuse-receipt: 6139eaba4d611a12 :: search: rs-13bf454b5d
REUSE-OUTCOME 6139eaba4d611a12 :: rs-13bf454b5d :: WROTE_NEW the idle card decision :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `turn_end.is_person_message`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end.is_person_message :: rs-57a1d93c7a :: unified-headless-wrapper-builder:uhw_kernel.persona_host.is_hold_lifted_by :: RELATED :: Call it.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end.is_person_message :: rs-57a1d93c7a :: unified-headless-wrapper-builder:uhw_kernel.events.InboundMessage :: UNRELATED :: Message types and builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end.is_person_message :: rs-57a1d93c7a :: unified-headless-wrapper-builder:uhw_kernel.turn_end.mark_idle_card_due :: RELATED :: Call it.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end.is_person_message :: rs-57a1d93c7a :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_message_from_frame :: UNRELATED :: Message types and builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end.is_person_message :: rs-57a1d93c7a :: unified-headless-wrapper-builder:uhw_kernel.reply_post.build_reply_query :: UNRELATED :: Message types and builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end.is_person_message :: rs-57a1d93c7a :: unified-headless-wrapper-builder:uhw_kernel.session.Session.write_next_turn :: UNRELATED :: Message types and builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end.is_person_message :: rs-57a1d93c7a :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_broadcast_from_frame :: UNRELATED :: Message types and builders.
RULING unified-headless-wrapper-builder:uhw_kernel.turn_end.is_person_message :: DISTINCT It is the one test of a person's message from its kind, channel and direction. :: reuse-receipt: 237054689f37bdb7 :: search: rs-57a1d93c7a
REUSE-OUTCOME 237054689f37bdb7 :: rs-57a1d93c7a :: WROTE_NEW the test of a person's message :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `turn_end.mark_idle_card_due`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end.mark_idle_card_due :: rs-e7b22486bb :: unified-headless-wrapper-builder:uhw_kernel.turn_end.is_person_message :: RELATED :: The test it applies to each message.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end.mark_idle_card_due :: rs-e7b22486bb :: unified-headless-wrapper-builder:uhw_kernel.turn_end.IdleCardDecision :: UNRELATED :: Judges, sessions and message builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end.mark_idle_card_due :: rs-e7b22486bb :: unified-headless-wrapper-builder:uhw_kernel.session.Session.watch_turn :: UNRELATED :: Judges, sessions and message builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end.mark_idle_card_due :: rs-e7b22486bb :: unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.judge_turn_end :: UNRELATED :: Judges, sessions and message builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end.mark_idle_card_due :: rs-e7b22486bb :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_turn_end_judge :: UNRELATED :: Judges, sessions and message builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end.mark_idle_card_due :: rs-e7b22486bb :: unified-headless-wrapper-builder:uhw_kernel.session.Session.write_next_turn :: UNRELATED :: Judges, sessions and message builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end.mark_idle_card_due :: rs-e7b22486bb :: unified-headless-wrapper-builder:uhw_kernel.turn_end.decide_idle_card :: RELATED :: Decides later whether the due card is posted.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end.mark_idle_card_due :: rs-e7b22486bb :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_message_from_frame :: UNRELATED :: Judges, sessions and message builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end.mark_idle_card_due :: rs-e7b22486bb :: unified-headless-wrapper-builder:uhw_kernel.socket_frames.read_frame_kind :: UNRELATED :: Judges, sessions and message builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end.mark_idle_card_due :: rs-e7b22486bb :: unified-headless-wrapper-builder:uhw_kernel.inbox.Inbox.receive :: UNRELATED :: Judges, sessions and message builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end.mark_idle_card_due :: rs-e7b22486bb :: unified-headless-wrapper-builder:uhw_kernel.events.InboundMessage :: UNRELATED :: Judges, sessions and message builders.
RULING unified-headless-wrapper-builder:uhw_kernel.turn_end.mark_idle_card_due :: DISTINCT It keeps the card due once set or when any written message is a person's. :: reuse-receipt: c8e7580948f28f76 :: search: rs-e7b22486bb
REUSE-OUTCOME c8e7580948f28f76 :: rs-e7b22486bb :: WROTE_NEW the due flag after a written turn :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `turn_end.read_hold`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end.read_hold :: rs-039d78fd76 :: unified-headless-wrapper-builder:uhw_kernel.turn_end.Hold :: RELATED :: The type it builds.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end.read_hold :: rs-039d78fd76 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.interrupt :: UNRELATED :: Session, wiring and tool types.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end.read_hold :: rs-039d78fd76 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: Session, wiring and tool types.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end.read_hold :: rs-039d78fd76 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.write_next_turn :: UNRELATED :: Session, wiring and tool types.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end.read_hold :: rs-039d78fd76 :: unified-headless-wrapper-builder:uhw_kernel.control_api.decide_interrupt :: RELATED :: Decides an interrupt that places such a hold.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end.read_hold :: rs-039d78fd76 :: unified-headless-wrapper-builder:uhw_kernel.builtin_tools.Tool :: UNRELATED :: Session, wiring and tool types.
RULING unified-headless-wrapper-builder:uhw_kernel.turn_end.read_hold :: DISTINCT It reads the row's stored hold object back into a Hold. :: reuse-receipt: 9c256a0f8ba725de :: search: rs-039d78fd76
REUSE-OUTCOME 9c256a0f8ba725de :: rs-039d78fd76 :: WROTE_NEW the reading of a stored hold :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `turn_end.render_idle_card`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end.render_idle_card :: rs-17770a7b9e :: unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.judge_turn_end :: UNRELATED :: Decisions, types and other builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end.render_idle_card :: rs-17770a7b9e :: unified-headless-wrapper-builder:uhw_kernel.turn_end.decide_idle_card :: RELATED :: Decides whether this card is posted.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end.render_idle_card :: rs-17770a7b9e :: unified-headless-wrapper-builder:uhw_kernel.turn_end.Hold :: UNRELATED :: Decisions, types and other builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end.render_idle_card :: rs-17770a7b9e :: unified-headless-wrapper-builder:uhw_kernel.turn_end.Decision :: UNRELATED :: Decisions, types and other builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end.render_idle_card :: rs-17770a7b9e :: unified-headless-wrapper-builder:uhw_kernel.turn_end.OwedVerdict :: UNRELATED :: Decisions, types and other builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end.render_idle_card :: rs-17770a7b9e :: unified-headless-wrapper-builder:uhw_kernel.turn_end.decide_turn_end :: UNRELATED :: Decisions, types and other builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end.render_idle_card :: rs-17770a7b9e :: unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.settle :: RELATED :: Calls it and posts the card.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end.render_idle_card :: rs-17770a7b9e :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_message_from_frame :: UNRELATED :: Decisions, types and other builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end.render_idle_card :: rs-17770a7b9e :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_broadcast_from_frame :: UNRELATED :: Decisions, types and other builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end.render_idle_card :: rs-17770a7b9e :: unified-headless-wrapper-builder:uhw_kernel.notifications.build_reply_poster :: UNRELATED :: Decisions, types and other builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end.render_idle_card :: rs-17770a7b9e :: unified-headless-wrapper-builder:uhw_kernel.card_post.build_card_query :: UNRELATED :: Decisions, types and other builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end.render_idle_card :: rs-17770a7b9e :: unified-headless-wrapper-builder:uhw_kernel.events.InboundMessage :: UNRELATED :: Decisions, types and other builders.
RULING unified-headless-wrapper-builder:uhw_kernel.turn_end.render_idle_card :: EXTEND unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_human_card :: reuse-receipt: 44f852739e9f0740
REUSE-OUTCOME 44f852739e9f0740 :: rs-17770a7b9e :: EXTENDED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_human_card :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```
