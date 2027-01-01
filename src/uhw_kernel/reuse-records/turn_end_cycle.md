# Reuse records of the older functions of `turn_end_cycle`

Reviewer: Tiffany. Head read: `15ae6d7`. Rulings rest on the source; no capability page was read.

## `turn_end_cycle.TurnEndJudge.__init__`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.__init__ :: rs-2f2a01e493 :: unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge :: RELATED :: The class it constructs.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.__init__ :: rs-2f2a01e493 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.get_setting_in_force :: UNRELATED :: Readers, writers and other constructors.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.__init__ :: rs-2f2a01e493 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_owed_rows_from_lupin :: UNRELATED :: Readers, writers and other constructors.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.__init__ :: rs-2f2a01e493 :: unified-headless-wrapper-builder:uhw_kernel.persona_host._Clock :: UNRELATED :: Readers, writers and other constructors.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.__init__ :: rs-2f2a01e493 :: unified-headless-wrapper-builder:uhw_kernel.registry.Registry.build_row_writer :: UNRELATED :: Readers, writers and other constructors.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.__init__ :: rs-2f2a01e493 :: unified-headless-wrapper-builder:uhw_kernel.persona_name.get_name_of :: UNRELATED :: Readers, writers and other constructors.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.__init__ :: rs-2f2a01e493 :: unified-headless-wrapper-builder:uhw_kernel.manifest.read_persona_setting :: UNRELATED :: Readers, writers and other constructors.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.__init__ :: rs-2f2a01e493 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_turn_end_judge :: RELATED :: Builds the judge with these arguments.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.__init__ :: rs-2f2a01e493 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_setting_in_force :: UNRELATED :: Readers, writers and other constructors.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.__init__ :: rs-2f2a01e493 :: unified-headless-wrapper-builder:uhw_kernel.persona_host._Clock.__init__ :: UNRELATED :: Readers, writers and other constructors.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.__init__ :: rs-2f2a01e493 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.serve_kernel :: UNRELATED :: Readers, writers and other constructors.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.__init__ :: rs-2f2a01e493 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.__init__ :: UNRELATED :: Readers, writers and other constructors.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.__init__ :: rs-2f2a01e493 :: unified-headless-wrapper-builder:uhw_kernel.session.SessionCollaborators :: UNRELATED :: Readers, writers and other constructors.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.__init__ :: rs-2f2a01e493 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: Readers, writers and other constructors.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.__init__ :: rs-2f2a01e493 :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_message_from_frame :: UNRELATED :: Readers, writers and other constructors.
RULING unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.__init__ :: DISTINCT It is the constructor of TurnEndJudge, keeping its callables and starting an empty episode. :: reuse-receipt: 6207ae75716df9c7 :: search: rs-2f2a01e493
REUSE-OUTCOME 6207ae75716df9c7 :: rs-2f2a01e493 :: WROTE_NEW the judge's state :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `turn_end_cycle.TurnEndJudge.assess_progress`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.assess_progress :: rs-208467c7f1 :: unified-headless-wrapper-builder:uhw_kernel.turn_end.is_stalled :: RELATED :: Steps it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.assess_progress :: rs-208467c7f1 :: unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge :: UNRELATED :: Types and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.assess_progress :: rs-208467c7f1 :: unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.build_signature :: RELATED :: Steps it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.assess_progress :: rs-208467c7f1 :: unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.tell_stalled :: RELATED :: Steps it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.assess_progress :: rs-208467c7f1 :: unified-headless-wrapper-builder:uhw_kernel.turn_end.OwedVerdict :: UNRELATED :: Types and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.assess_progress :: rs-208467c7f1 :: unified-headless-wrapper-builder:uhw_kernel.turn_end.TurnEndState :: UNRELATED :: Types and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.assess_progress :: rs-208467c7f1 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: Types and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.assess_progress :: rs-208467c7f1 :: unified-headless-wrapper-builder:uhw_kernel.reported_model.read_report :: UNRELATED :: Types and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.assess_progress :: rs-208467c7f1 :: unified-headless-wrapper-builder:uhw_kernel.manifest.fill_text :: UNRELATED :: Types and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.assess_progress :: rs-208467c7f1 :: unified-headless-wrapper-builder:uhw_kernel.session_log.cap_data :: UNRELATED :: Types and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.assess_progress :: rs-208467c7f1 :: unified-headless-wrapper-builder:uhw_kernel.api.start_after_reply :: UNRELATED :: Types and unrelated steps.
RULING unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.assess_progress :: DISTINCT It compares the owed set with the last poked one and marks or clears stalled. :: reuse-receipt: 99eea53de7bd49b8 :: search: rs-208467c7f1
REUSE-OUTCOME 99eea53de7bd49b8 :: rs-208467c7f1 :: WROTE_NEW the assessment of progress after a poke :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `turn_end_cycle.TurnEndJudge.is_recheck_due`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.is_recheck_due :: rs-11e5f00cd9 :: unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge :: UNRELATED :: Judge types, ages and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.is_recheck_due :: rs-11e5f00cd9 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.watch_turn :: RELATED :: Asks it to decide when to judge again.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.is_recheck_due :: rs-11e5f00cd9 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_turn_end_judge :: UNRELATED :: Judge types, ages and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.is_recheck_due :: rs-11e5f00cd9 :: unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.is_due :: RELATED :: Asks whether a scheduled job is due.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.is_recheck_due :: rs-11e5f00cd9 :: unified-headless-wrapper-builder:uhw_kernel.turn_end.TurnEndState :: UNRELATED :: Judge types, ages and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.is_recheck_due :: rs-11e5f00cd9 :: unified-headless-wrapper-builder:uhw_kernel.turn_end.evaluate_owed :: UNRELATED :: Judge types, ages and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.is_recheck_due :: rs-11e5f00cd9 :: unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.__init__ :: UNRELATED :: Judge types, ages and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.is_recheck_due :: rs-11e5f00cd9 :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.get_age_minutes :: UNRELATED :: Judge types, ages and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.is_recheck_due :: rs-11e5f00cd9 :: unified-headless-wrapper-builder:uhw_kernel.turn_end.Hold :: UNRELATED :: Judge types, ages and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.is_recheck_due :: rs-11e5f00cd9 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_turn_end_pass :: UNRELATED :: Judge types, ages and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.is_recheck_due :: rs-11e5f00cd9 :: unified-headless-wrapper-builder:uhw_kernel.turn_end.decide_turn_end :: UNRELATED :: Judge types, ages and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.is_recheck_due :: rs-11e5f00cd9 :: unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.judge_turn_end :: UNRELATED :: Judge types, ages and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.is_recheck_due :: rs-11e5f00cd9 :: unified-headless-wrapper-builder:uhw_kernel.gate_settlement.build_settle_gate :: UNRELATED :: Judge types, ages and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.is_recheck_due :: rs-11e5f00cd9 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: Judge types, ages and wiring.
RULING unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.is_recheck_due :: DISTINCT It says whether the recheck time has passed since the judge last decided, starting the clock at the first look. :: reuse-receipt: 07336a6b86e9b2a1 :: search: rs-11e5f00cd9
REUSE-OUTCOME 07336a6b86e9b2a1 :: rs-11e5f00cd9 :: WROTE_NEW the recheck test of one judge :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `turn_end_cycle.TurnEndJudge.judge_turn_end`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.judge_turn_end :: rs-2b9f4f2b49 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.is_still_idle :: UNRELATED :: Delivery, sockets and accounts.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.judge_turn_end :: rs-2b9f4f2b49 :: unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge :: UNRELATED :: Delivery, sockets and accounts.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.judge_turn_end :: rs-2b9f4f2b49 :: unified-headless-wrapper-builder:uhw_kernel.turn_end.decide_idle_card :: RELATED :: Steps it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.judge_turn_end :: rs-2b9f4f2b49 :: unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.settle :: RELATED :: Steps it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.judge_turn_end :: rs-2b9f4f2b49 :: unified-headless-wrapper-builder:uhw_kernel.turn_end.IdleCardDecision :: UNRELATED :: Delivery, sockets and accounts.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.judge_turn_end :: rs-2b9f4f2b49 :: unified-headless-wrapper-builder:uhw_kernel.turn_end.decide_turn_end :: RELATED :: Steps it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.judge_turn_end :: rs-2b9f4f2b49 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.record :: UNRELATED :: Delivery, sockets and accounts.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.judge_turn_end :: rs-2b9f4f2b49 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.judge_turn_end :: RELATED :: The session step that asks for it.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.judge_turn_end :: rs-2b9f4f2b49 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.is_wakeable_for_poke :: UNRELATED :: Delivery, sockets and accounts.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.judge_turn_end :: rs-2b9f4f2b49 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.send_poke :: UNRELATED :: Delivery, sockets and accounts.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.judge_turn_end :: rs-2b9f4f2b49 :: unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSocket.deliver_caught_up :: UNRELATED :: Delivery, sockets and accounts.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.judge_turn_end :: rs-2b9f4f2b49 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.claim_socket :: UNRELATED :: Delivery, sockets and accounts.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.judge_turn_end :: rs-2b9f4f2b49 :: unified-headless-wrapper-builder:uhw_kernel.engine_account.EngineAccount.get_remaining_fraction :: UNRELATED :: Delivery, sockets and accounts.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.judge_turn_end :: rs-2b9f4f2b49 :: unified-headless-wrapper-builder:uhw_kernel.engine_account.build_refusal_sentence :: UNRELATED :: Delivery, sockets and accounts.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.judge_turn_end :: rs-2b9f4f2b49 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.__init__ :: UNRELATED :: Delivery, sockets and accounts.
RULING unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.judge_turn_end :: DISTINCT It is the one verdict of a persona, reading the owed set and acting on the outcome. :: reuse-receipt: a2fdf7d3a1baed36 :: search: rs-2b9f4f2b49
REUSE-OUTCOME a2fdf7d3a1baed36 :: rs-2b9f4f2b49 :: WROTE_NEW the judge's verdict :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `turn_end_cycle.TurnEndJudge.reset_episode`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.reset_episode :: rs-7ff7502b3b :: unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge :: UNRELATED :: Other steps with other state.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.reset_episode :: rs-7ff7502b3b :: unified-headless-wrapper-builder:uhw_kernel.session.Session.reset_launch_state :: RELATED :: The same kind of reset for another object's launch fields.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.reset_episode :: rs-7ff7502b3b :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.begin_respin :: UNRELATED :: Other steps with other state.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.reset_episode :: rs-7ff7502b3b :: unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.__init__ :: RELATED :: Calls it.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.reset_episode :: rs-7ff7502b3b :: unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.assess_progress :: UNRELATED :: Other steps with other state.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.reset_episode :: rs-7ff7502b3b :: unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSocket.__init__ :: UNRELATED :: Other steps with other state.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.reset_episode :: rs-7ff7502b3b :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.await_answer :: UNRELATED :: Other steps with other state.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.reset_episode :: rs-7ff7502b3b :: unified-headless-wrapper-builder:uhw_kernel.socket_admission.get_reconnect_bounds :: UNRELATED :: Other steps with other state.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.reset_episode :: rs-7ff7502b3b :: unified-headless-wrapper-builder:uhw_kernel.lupin_listener.BaseWebSocketListener.run :: UNRELATED :: Other steps with other state.
RULING unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.reset_episode :: DISTINCT It clears the judge's five episode fields. :: reuse-receipt: 1d9d8ec390a49472 :: search: rs-7ff7502b3b
REUSE-OUTCOME 1d9d8ec390a49472 :: rs-7ff7502b3b :: WROTE_NEW the reset of an episode :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `turn_end_cycle.TurnEndJudge.send`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.send :: rs-a5d429dd31 :: unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge :: UNRELATED :: Judging, delivery and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.send :: rs-a5d429dd31 :: unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.judge_turn_end :: RELATED :: Calls it.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.send :: rs-a5d429dd31 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.send_poke :: RELATED :: Delivers or drops the poke.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.send :: rs-a5d429dd31 :: unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSocket :: UNRELATED :: Judging, delivery and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.send :: rs-a5d429dd31 :: unified-headless-wrapper-builder:uhw_kernel.turn_end.render_poke_block :: RELATED :: Renders the block.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.send :: rs-a5d429dd31 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.judge_turn_end :: UNRELATED :: Judging, delivery and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.send :: rs-a5d429dd31 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.deliver :: UNRELATED :: Judging, delivery and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.send :: rs-a5d429dd31 :: unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.write :: UNRELATED :: Judging, delivery and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.send :: rs-a5d429dd31 :: unified-headless-wrapper-builder:uhw_kernel.turn_end.decide_turn_end :: UNRELATED :: Judging, delivery and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.send :: rs-a5d429dd31 :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.record_undelivered :: UNRELATED :: Judging, delivery and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.send :: rs-a5d429dd31 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.run :: UNRELATED :: Judging, delivery and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.send :: rs-a5d429dd31 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: Judging, delivery and wiring.
RULING unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.send :: DISTINCT It renders the poke, counts it, sends it and undoes the count when it was dropped. :: reuse-receipt: c2443146af562f00 :: search: rs-a5d429dd31
REUSE-OUTCOME c2443146af562f00 :: rs-a5d429dd31 :: WROTE_NEW the sending of one poke :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `turn_end_cycle.TurnEndJudge.settle`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.settle :: rs-788da320b3 :: unified-headless-wrapper-builder:uhw_kernel.turn_end.decide_idle_card :: RELATED :: The decision it applies.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.settle :: rs-788da320b3 :: unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.judge_turn_end :: UNRELATED :: Card delivery and other records.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.settle :: rs-788da320b3 :: unified-headless-wrapper-builder:uhw_kernel.turn_end.IdleCardDecision :: UNRELATED :: Card delivery and other records.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.settle :: rs-788da320b3 :: unified-headless-wrapper-builder:uhw_kernel.card_poster.CardPoster.post_card :: RELATED :: Steps it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.settle :: rs-788da320b3 :: unified-headless-wrapper-builder:uhw_kernel.card_poster.CardPoster.schedule_post :: UNRELATED :: Card delivery and other records.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.settle :: rs-788da320b3 :: unified-headless-wrapper-builder:uhw_kernel.card_poster.CardPoster :: UNRELATED :: Card delivery and other records.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.settle :: rs-788da320b3 :: unified-headless-wrapper-builder:uhw_kernel.card_poster.CardPoster.deliver :: UNRELATED :: Card delivery and other records.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.settle :: rs-788da320b3 :: unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.write :: RELATED :: Steps it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.settle :: rs-788da320b3 :: unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge :: UNRELATED :: Card delivery and other records.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.settle :: rs-788da320b3 :: unified-headless-wrapper-builder:uhw_kernel.quota_keeper.QuotaKeeper.try_card :: RELATED :: Posts a quota card and catches the failure in the same way.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.settle :: rs-788da320b3 :: unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSocket.deliver_caught_up :: UNRELATED :: Card delivery and other records.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.settle :: rs-788da320b3 :: unified-headless-wrapper-builder:uhw_kernel.reply_post.read_answer :: UNRELATED :: Card delivery and other records.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.settle :: rs-788da320b3 :: unified-headless-wrapper-builder:uhw_kernel.notifications.build_voice_posted :: UNRELATED :: Card delivery and other records.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.settle :: rs-788da320b3 :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_receipt_sender :: UNRELATED :: Card delivery and other records.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.settle :: rs-788da320b3 :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_undelivered_record :: UNRELATED :: Card delivery and other records.
RULING unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.settle :: DISTINCT It applies the idle card decision, posts the card once and records it. :: reuse-receipt: d4f0898ee43e20f4 :: search: rs-788da320b3
REUSE-OUTCOME d4f0898ee43e20f4 :: rs-788da320b3 :: WROTE_NEW the post of a due idle card :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `turn_end_cycle.TurnEndJudge.tell_stalled`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.tell_stalled :: rs-537da38ed4 :: unified-headless-wrapper-builder:uhw_kernel.manager_advice.advise_manager :: RELATED :: Tells a manager and the human of an event about a worker, with its own advice types.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.tell_stalled :: rs-537da38ed4 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.write_block :: UNRELATED :: Card delivery and undelivered records.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.tell_stalled :: rs-537da38ed4 :: unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.assess_progress :: RELATED :: Calls it.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.tell_stalled :: rs-537da38ed4 :: unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge :: UNRELATED :: Card delivery and undelivered records.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.tell_stalled :: rs-537da38ed4 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.advise :: UNRELATED :: Card delivery and undelivered records.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.tell_stalled :: rs-537da38ed4 :: unified-headless-wrapper-builder:uhw_kernel.card_poster.CardPoster.post_card :: UNRELATED :: Card delivery and undelivered records.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.tell_stalled :: rs-537da38ed4 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.post_alert_of :: UNRELATED :: Card delivery and undelivered records.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.tell_stalled :: rs-537da38ed4 :: unified-headless-wrapper-builder:uhw_kernel.quota_keeper.QuotaKeeper.try_card :: UNRELATED :: Card delivery and undelivered records.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.tell_stalled :: rs-537da38ed4 :: unified-headless-wrapper-builder:uhw_kernel.card_poster.CardPoster.write_undelivered :: UNRELATED :: Card delivery and undelivered records.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.tell_stalled :: rs-537da38ed4 :: unified-headless-wrapper-builder:uhw_kernel.turn_end.render_idle_card :: RELATED :: Builds the idle card with the same priority and type.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.tell_stalled :: rs-537da38ed4 :: unified-headless-wrapper-builder:uhw_kernel.session.SessionCollaborators :: UNRELATED :: Card delivery and undelivered records.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.tell_stalled :: rs-537da38ed4 :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.record_undelivered :: UNRELATED :: Card delivery and undelivered records.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.tell_stalled :: rs-537da38ed4 :: unified-headless-wrapper-builder:uhw_kernel.api.deliver_after_reply :: UNRELATED :: Card delivery and undelivered records.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.tell_stalled :: rs-537da38ed4 :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_undelivered_record :: UNRELATED :: Card delivery and undelivered records.
RULING unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.tell_stalled :: DISTINCT It tells the manager by a block, or the human by a card, that a persona is stalled. :: reuse-receipt: f743d0e3c875229a :: search: rs-537da38ed4
REUSE-OUTCOME f743d0e3c875229a :: rs-537da38ed4 :: WROTE_NEW the report of a stalled persona :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `turn_end_cycle.build_signature`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.build_signature :: rs-7f43f63f3e :: unified-headless-wrapper-builder:uhw_kernel.owed_set.read_owed_rows :: UNRELATED :: Readers of the owed set and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.build_signature :: rs-7f43f63f3e :: unified-headless-wrapper-builder:uhw_kernel.owed_set.read_owed_set_or_none :: UNRELATED :: Readers of the owed set and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.build_signature :: rs-7f43f63f3e :: unified-headless-wrapper-builder:uhw_kernel.turn_end.evaluate_owed :: UNRELATED :: Readers of the owed set and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.build_signature :: rs-7f43f63f3e :: unified-headless-wrapper-builder:uhw_kernel.turn_end.TurnEndState :: UNRELATED :: Readers of the owed set and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.build_signature :: rs-7f43f63f3e :: unified-headless-wrapper-builder:uhw_kernel.owed_set.read_owed_set :: UNRELATED :: Readers of the owed set and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.build_signature :: rs-7f43f63f3e :: unified-headless-wrapper-builder:uhw_kernel.turn_end.OwedItem :: UNRELATED :: Readers of the owed set and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.build_signature :: rs-7f43f63f3e :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_owed_rows_from_lupin :: UNRELATED :: Readers of the owed set and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.build_signature :: rs-7f43f63f3e :: unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.assess_progress :: RELATED :: Use it.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.build_signature :: rs-7f43f63f3e :: unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.send :: RELATED :: Use it.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.build_signature :: rs-7f43f63f3e :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.list_contract_differences :: UNRELATED :: Readers of the owed set and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.build_signature :: rs-7f43f63f3e :: unified-headless-wrapper-builder:uhw_kernel.__main__.check_documents_folders :: UNRELATED :: Readers of the owed set and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.build_signature :: rs-7f43f63f3e :: unified-headless-wrapper-builder:uhw_kernel.kept_lines.build_record :: UNRELATED :: Readers of the owed set and unrelated steps.
RULING unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.build_signature :: DISTINCT It makes the sorted id and status pairs that a change of the task store is told by. :: reuse-receipt: 4e898db580abaae6 :: search: rs-7f43f63f3e
REUSE-OUTCOME 4e898db580abaae6 :: rs-7f43f63f3e :: WROTE_NEW the signature of the owed rows :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `turn_end_cycle.build_turn_end_settings`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.build_turn_end_settings :: rs-dbf5b187a7 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.get_required_value :: UNRELATED :: Other settings types and parsers.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.build_turn_end_settings :: rs-dbf5b187a7 :: unified-headless-wrapper-builder:uhw_kernel.settings_digest.select_kernel_settings :: UNRELATED :: Other settings types and parsers.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.build_turn_end_settings :: rs-dbf5b187a7 :: unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.get_present_value :: UNRELATED :: Other settings types and parsers.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.build_turn_end_settings :: rs-dbf5b187a7 :: unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndSettings :: RELATED :: The type it builds.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.build_turn_end_settings :: rs-dbf5b187a7 :: unified-headless-wrapper-builder:uhw_kernel.session.SessionSettings :: UNRELATED :: Other settings types and parsers.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.build_turn_end_settings :: rs-dbf5b187a7 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.MissingConfigKeyError :: UNRELATED :: Other settings types and parsers.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.build_turn_end_settings :: rs-dbf5b187a7 :: unified-headless-wrapper-builder:uhw_kernel.config.engine_account_settings.parse_whole_number_at_least :: UNRELATED :: Other settings types and parsers.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.build_turn_end_settings :: rs-dbf5b187a7 :: unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.read_kernel_settings :: RELATED :: Reads the values it takes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.build_turn_end_settings :: rs-dbf5b187a7 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager.__init__ :: UNRELATED :: Other settings types and parsers.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.build_turn_end_settings :: rs-dbf5b187a7 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.quick_smoke_test :: UNRELATED :: Other settings types and parsers.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.build_turn_end_settings :: rs-dbf5b187a7 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager._override_configuration :: UNRELATED :: Other settings types and parsers.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.build_turn_end_settings :: rs-dbf5b187a7 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: Other settings types and parsers.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.build_turn_end_settings :: rs-dbf5b187a7 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager._load_key_value_pairs_from_file :: UNRELATED :: Other settings types and parsers.
RULING unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.build_turn_end_settings :: DISTINCT It builds TurnEndSettings from the named kernel values in order. :: reuse-receipt: 395ee95f0a39d8a2 :: search: rs-dbf5b187a7
REUSE-OUTCOME 395ee95f0a39d8a2 :: rs-dbf5b187a7 :: WROTE_NEW the turn-end settings :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `turn_end_cycle.select_goal_line`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.select_goal_line :: rs-16351dc9c5 :: unified-headless-wrapper-builder:uhw_kernel.control_api.validate_patch :: UNRELATED :: Validation, digests and reply work that pick no goal line.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.select_goal_line :: rs-16351dc9c5 :: unified-headless-wrapper-builder:uhw_kernel.settings_digest.build_settings_text :: UNRELATED :: Validation, digests and reply work that pick no goal line.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.select_goal_line :: rs-16351dc9c5 :: unified-headless-wrapper-builder:uhw_kernel.__main__.DocumentsSettings :: UNRELATED :: Validation, digests and reply work that pick no goal line.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.select_goal_line :: rs-16351dc9c5 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.finalize_reply :: UNRELATED :: Validation, digests and reply work that pick no goal line.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.select_goal_line :: rs-16351dc9c5 :: unified-headless-wrapper-builder:uhw_kernel.settings_digest.compute_settings_digest :: UNRELATED :: Validation, digests and reply work that pick no goal line.
RULING unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.select_goal_line :: DISTINCT It picks the goal line for a role and gives its short hash as the version. :: reuse-receipt: a1add3b25b3bb83c :: search: rs-16351dc9c5
REUSE-OUTCOME a1add3b25b3bb83c :: rs-16351dc9c5 :: WROTE_NEW the goal line of a poke :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `turn_end_cycle.write`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.write :: rs-0c91936f24 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.write_row :: UNRELATED :: Particular writers and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.write :: rs-0c91936f24 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.record :: UNRELATED :: Particular writers and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.write :: rs-0c91936f24 :: unified-headless-wrapper-builder:uhw_kernel.session_log.SessionLog.append :: UNRELATED :: Particular writers and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.write :: rs-0c91936f24 :: unified-headless-wrapper-builder:uhw_kernel.api.write_call_record :: UNRELATED :: Particular writers and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.write :: rs-0c91936f24 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.write_persona_record :: UNRELATED :: Particular writers and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.write :: rs-0c91936f24 :: unified-headless-wrapper-builder:uhw_kernel.session_log.SessionLog :: UNRELATED :: Particular writers and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.write :: rs-0c91936f24 :: unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.judge_turn_end :: RELATED :: Calls it.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.write :: rs-0c91936f24 :: unified-headless-wrapper-builder:uhw_kernel.quota_keeper.QuotaKeeper.try_card :: UNRELATED :: Particular writers and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.write :: rs-0c91936f24 :: unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.__init__ :: UNRELATED :: Particular writers and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.write :: rs-0c91936f24 :: unified-headless-wrapper-builder:uhw_kernel.registry.Registry.build_row_writer :: UNRELATED :: Particular writers and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.write :: rs-0c91936f24 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.__init__ :: UNRELATED :: Particular writers and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.write :: rs-0c91936f24 :: unified-headless-wrapper-builder:uhw_kernel.lupin_listener.BaseWebSocketListener :: UNRELATED :: Particular writers and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.write :: rs-0c91936f24 :: unified-headless-wrapper-builder:uhw_kernel.session.SessionCollaborators :: UNRELATED :: Particular writers and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.write :: rs-0c91936f24 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: Particular writers and unrelated steps.
RULING unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.write :: DISTINCT It calls a record writer and awaits the result only when it can be awaited. :: reuse-receipt: 134d94f6fe108844 :: search: rs-0c91936f24
REUSE-OUTCOME 134d94f6fe108844 :: rs-0c91936f24 :: WROTE_NEW a write through a plain or async writer :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```
