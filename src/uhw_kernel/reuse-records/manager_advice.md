# Reuse records of the older functions of `manager_advice`

Reviewer: Rachel. Head read: `15ae6d7`. Rulings rest on the source; no capability page was read.

## `manager_advice.build_crash_advice`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_crash_advice :: rs-6d4742cefa :: unified-headless-wrapper-builder:uhw_kernel.lifecycle.build_crash_block :: RELATED :: words the block for the persona, not the manager
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_crash_advice :: rs-6d4742cefa :: unified-headless-wrapper-builder:uhw_kernel.manager_advice.advise_manager :: UNRELATED :: does not word a crash advice
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_crash_advice :: rs-6d4742cefa :: unified-headless-wrapper-builder:uhw_kernel.manager_advice.choose_crash_word :: UNRELATED :: does not word a crash advice
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_crash_advice :: rs-6d4742cefa :: unified-headless-wrapper-builder:uhw_kernel.quota_turn.build_own_turn_block :: UNRELATED :: does not word a crash advice
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_crash_advice :: rs-6d4742cefa :: unified-headless-wrapper-builder:uhw_kernel.session.Session :: UNRELATED :: does not word a crash advice
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_crash_advice :: rs-6d4742cefa :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.record_crash :: UNRELATED :: does not word a crash advice
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_crash_advice :: rs-6d4742cefa :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.post_alert_of :: UNRELATED :: does not word a crash advice
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_crash_advice :: rs-6d4742cefa :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_reread.AdmissionConfigurationReader.announce :: UNRELATED :: does not word a crash advice
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_crash_advice :: rs-6d4742cefa :: unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_manager_block :: UNRELATED :: does not word a crash advice
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_crash_advice :: rs-6d4742cefa :: unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_crash_loop_advice :: RELATED :: the like alert for a crash loop
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_crash_advice :: rs-6d4742cefa :: unified-headless-wrapper-builder:uhw_kernel.session.Session.handle_exit :: UNRELATED :: does not word a crash advice
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_crash_advice :: rs-6d4742cefa :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not word a crash advice
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_crash_advice :: rs-6d4742cefa :: unified-headless-wrapper-builder:uhw_kernel.admission.defer_wake :: UNRELATED :: does not word a crash advice
RULING unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_crash_advice :: DISTINCT it words the manager's alert for one crash, which no other function does :: reuse-receipt: b9b30eb81fd3cd56 :: search: rs-6d4742cefa
REUSE-OUTCOME b9b30eb81fd3cd56 :: rs-6d4742cefa :: WROTE_NEW returns an Advice with word crashed :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `manager_advice.build_crash_loop_advice`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_crash_loop_advice :: rs-c331c6840f :: unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_count :: RELATED :: it calls this for the counts
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_crash_loop_advice :: rs-c331c6840f :: unified-headless-wrapper-builder:uhw_kernel.lifecycle.CrashGuard :: RELATED :: detect the loop
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_crash_loop_advice :: rs-c331c6840f :: unified-headless-wrapper-builder:uhw_kernel.lifecycle.CrashGuard.__init__ :: UNRELATED :: does not word a crash loop advice
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_crash_loop_advice :: rs-c331c6840f :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.record_crash :: RELATED :: detect the loop
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_crash_loop_advice :: rs-c331c6840f :: unified-headless-wrapper-builder:uhw_kernel.lifecycle.CrashGuard.record :: UNRELATED :: does not word a crash loop advice
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_crash_loop_advice :: rs-c331c6840f :: unified-headless-wrapper-builder:uhw_kernel.__main__.RuntimeSettings.build_crash_guard :: UNRELATED :: does not word a crash loop advice
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_crash_loop_advice :: rs-c331c6840f :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.count_personas :: UNRELATED :: does not word a crash loop advice
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_crash_loop_advice :: rs-c331c6840f :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.decide_start_reason :: UNRELATED :: does not word a crash loop advice
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_crash_loop_advice :: rs-c331c6840f :: unified-headless-wrapper-builder:uhw_kernel.log.mapper.map_record :: UNRELATED :: does not word a crash loop advice
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_crash_loop_advice :: rs-c331c6840f :: unified-headless-wrapper-builder:uhw_kernel.pyramid.parse_pyramid :: UNRELATED :: does not word a crash loop advice
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_crash_loop_advice :: rs-c331c6840f :: unified-headless-wrapper-builder:uhw_kernel.session.Session.adopt :: UNRELATED :: does not word a crash loop advice
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_crash_loop_advice :: rs-c331c6840f :: unified-headless-wrapper-builder:uhw_kernel.__main__.map_runtime_settings :: UNRELATED :: does not word a crash loop advice
RULING unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_crash_loop_advice :: DISTINCT it words the manager's alert for a crash loop with its count and window :: reuse-receipt: e46c261fa4f51d16 :: search: rs-c331c6840f
REUSE-OUTCOME e46c261fa4f51d16 :: rs-c331c6840f :: WROTE_NEW returns an Advice with word looping :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `manager_advice.build_held_advice`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_held_advice :: rs-a8c2bbe3bd :: unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_held_call_advice :: RELATED :: its callers
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_held_advice :: rs-a8c2bbe3bd :: unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_quiet_turn_advice :: RELATED :: its callers
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_held_advice :: rs-a8c2bbe3bd :: unified-headless-wrapper-builder:uhw_kernel.session.Session.watch_turn :: UNRELATED :: does not build the held advice
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_held_advice :: rs-a8c2bbe3bd :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not build the held advice
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_held_advice :: rs-a8c2bbe3bd :: unified-headless-wrapper-builder:uhw_kernel.session.Session.interrupt :: UNRELATED :: does not build the held advice
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_held_advice :: rs-a8c2bbe3bd :: unified-headless-wrapper-builder:uhw_kernel.inbox.render_envelope :: UNRELATED :: does not build the held advice
RULING unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_held_advice :: DISTINCT it is the shared alert body of a held call and a quiet turn, which both builders call :: reuse-receipt: eebc19e12e749981 :: search: rs-a8c2bbe3bd
REUSE-OUTCOME eebc19e12e749981 :: rs-a8c2bbe3bd :: WROTE_NEW returns the Advice with the interrupt clause :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `manager_advice.build_memory_advice`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_memory_advice :: rs-98d81a4148 :: unified-headless-wrapper-builder:uhw_kernel.manager_advice.check_respin_action :: RELATED :: it calls this
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_memory_advice :: rs-98d81a4148 :: unified-headless-wrapper-builder:uhw_kernel.capacity.MemoryLines.find_crossings :: UNRELATED :: does not word a memory advice
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_memory_advice :: rs-98d81a4148 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.evaluate_memory_lines :: UNRELATED :: does not word a memory advice
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_memory_advice :: rs-98d81a4148 :: unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_pressure_advice :: RELATED :: words a token pressure alert, another measure
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_memory_advice :: rs-98d81a4148 :: unified-headless-wrapper-builder:uhw_kernel.capacity.get_memory_status :: UNRELATED :: does not word a memory advice
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_memory_advice :: rs-98d81a4148 :: unified-headless-wrapper-builder:uhw_kernel.admission.defer_wake :: UNRELATED :: does not word a memory advice
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_memory_advice :: rs-98d81a4148 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.admit_turn :: UNRELATED :: does not word a memory advice
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_memory_advice :: rs-98d81a4148 :: unified-headless-wrapper-builder:uhw_kernel.control_api.decide_send_disposition :: UNRELATED :: does not word a memory advice
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_memory_advice :: rs-98d81a4148 :: unified-headless-wrapper-builder:uhw_kernel.lupin_compat.build_ack_entry :: UNRELATED :: does not word a memory advice
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_memory_advice :: rs-98d81a4148 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.begin_respin :: UNRELATED :: does not word a memory advice
RULING unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_memory_advice :: DISTINCT it words the manager's memory alert at the re-spin line, which no other function does :: reuse-receipt: f8e096a3d9b79b26 :: search: rs-98d81a4148
REUSE-OUTCOME f8e096a3d9b79b26 :: rs-98d81a4148 :: WROTE_NEW returns an Advice naming ratio and cap :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `manager_advice.build_overdue_memento_advice`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_overdue_memento_advice :: rs-292543995e :: unified-headless-wrapper-builder:uhw_kernel.manager_advice.advise_manager :: UNRELATED :: does not word an overdue memento advice
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_overdue_memento_advice :: rs-292543995e :: unified-headless-wrapper-builder:uhw_kernel.lifecycle.plan_memento_verify :: RELATED :: decide who is overdue
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_overdue_memento_advice :: rs-292543995e :: unified-headless-wrapper-builder:uhw_kernel.turn_end.evaluate_owed :: UNRELATED :: does not word an overdue memento advice
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_overdue_memento_advice :: rs-292543995e :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.apply_memento_verify :: RELATED :: decide who is overdue
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_overdue_memento_advice :: rs-292543995e :: unified-headless-wrapper-builder:uhw_kernel.turn_end.render_poke_block :: UNRELATED :: does not word an overdue memento advice
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_overdue_memento_advice :: rs-292543995e :: unified-headless-wrapper-builder:uhw_kernel.lifecycle.MementoVerifyPlan :: UNRELATED :: does not word an overdue memento advice
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_overdue_memento_advice :: rs-292543995e :: unified-headless-wrapper-builder:uhw_kernel.turn_end.OwedItem :: UNRELATED :: does not word an overdue memento advice
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_overdue_memento_advice :: rs-292543995e :: unified-headless-wrapper-builder:uhw_kernel.lifecycle.build_memento_due_block :: RELATED :: words the request to the persona, not the alert
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_overdue_memento_advice :: rs-292543995e :: unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_launch :: UNRELATED :: does not word an overdue memento advice
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_overdue_memento_advice :: rs-292543995e :: unified-headless-wrapper-builder:uhw_kernel.lifecycle.find_due_mementos :: UNRELATED :: does not word an overdue memento advice
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_overdue_memento_advice :: rs-292543995e :: unified-headless-wrapper-builder:uhw_kernel.api.find_removed_contract_items :: UNRELATED :: does not word an overdue memento advice
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_overdue_memento_advice :: rs-292543995e :: unified-headless-wrapper-builder:uhw_kernel.log.mapper.map_record :: UNRELATED :: does not word an overdue memento advice
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_overdue_memento_advice :: rs-292543995e :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_launch_with_files :: UNRELATED :: does not word an overdue memento advice
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_overdue_memento_advice :: rs-292543995e :: unified-headless-wrapper-builder:uhw_kernel.pyramid.parse_pyramid :: UNRELATED :: does not word an overdue memento advice
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_overdue_memento_advice :: rs-292543995e :: unified-headless-wrapper-builder:uhw_kernel.gate.generate_random_hex :: UNRELATED :: does not word an overdue memento advice
RULING unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_overdue_memento_advice :: DISTINCT it words the manager's alert for an overdue memento, which no other function does :: reuse-receipt: 021b6444c9bb3e94 :: search: rs-292543995e
REUSE-OUTCOME 021b6444c9bb3e94 :: rs-292543995e :: WROTE_NEW returns an Advice with word overdue :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `manager_advice.build_undelivered_advice`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_undelivered_advice :: rs-aabc27f2af :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.post_alert_of :: UNRELATED :: does not word an undelivered advice
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_undelivered_advice :: rs-aabc27f2af :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_undelivered_card :: RELATED :: the operator's sentence for a typed message
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_undelivered_advice :: rs-aabc27f2af :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.advise_undelivered :: RELATED :: its callers' side
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_undelivered_advice :: rs-aabc27f2af :: unified-headless-wrapper-builder:uhw_kernel.api.deliver_after_reply :: RELATED :: its callers' side
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_undelivered_advice :: rs-aabc27f2af :: unified-headless-wrapper-builder:uhw_kernel.manager_advice.advise_manager :: UNRELATED :: does not word an undelivered advice
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_undelivered_advice :: rs-aabc27f2af :: unified-headless-wrapper-builder:uhw_kernel.deferred_wake.build_deferral_advice :: UNRELATED :: does not word an undelivered advice
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_undelivered_advice :: rs-aabc27f2af :: unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.tell_stalled :: UNRELATED :: does not word an undelivered advice
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_undelivered_advice :: rs-aabc27f2af :: unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_undelivered_fields :: RELATED :: builds the log record for a failed notice
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_undelivered_advice :: rs-aabc27f2af :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.record_undelivered :: UNRELATED :: does not word an undelivered advice
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_undelivered_advice :: rs-aabc27f2af :: unified-headless-wrapper-builder:uhw_kernel.card_poster.CardPoster.write_undelivered :: UNRELATED :: does not word an undelivered advice
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_undelivered_advice :: rs-aabc27f2af :: unified-headless-wrapper-builder:uhw_kernel.admission.defer_wake :: UNRELATED :: does not word an undelivered advice
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_undelivered_advice :: rs-aabc27f2af :: unified-headless-wrapper-builder:uhw_kernel.card_poster.CardPoster.deliver :: UNRELATED :: does not word an undelivered advice
RULING unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_undelivered_advice :: DISTINCT it words the manager's deferral for an undelivered message, where the card builder words the operator's :: reuse-receipt: a1c36b30dcc37f68 :: search: rs-aabc27f2af
REUSE-OUTCOME a1c36b30dcc37f68 :: rs-aabc27f2af :: WROTE_NEW returns an Advice with the error's class :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `manager_advice.build_vetting_refused_advice`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_vetting_refused_advice :: rs-fc0b64e04d :: unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_refused_launch_advice :: RELATED :: wraps a text as the engine's own refusal
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_vetting_refused_advice :: rs-fc0b64e04d :: unified-headless-wrapper-builder:uhw_kernel.session.Session.refuse_before_spawn :: UNRELATED :: does not word a vetting refusal advice
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_vetting_refused_advice :: rs-fc0b64e04d :: unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_vetting_refused_card_body :: RELATED :: words the card for the operator
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_vetting_refused_advice :: rs-fc0b64e04d :: unified-headless-wrapper-builder:uhw_kernel.launch.LaunchRefused.__init__ :: UNRELATED :: does not word a vetting refusal advice
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_vetting_refused_advice :: rs-fc0b64e04d :: unified-headless-wrapper-builder:uhw_kernel.vetting.decide_at_launch :: UNRELATED :: does not word a vetting refusal advice
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_vetting_refused_advice :: rs-fc0b64e04d :: unified-headless-wrapper-builder:uhw_kernel.gate.build_refusal_text :: UNRELATED :: does not word a vetting refusal advice
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_vetting_refused_advice :: rs-fc0b64e04d :: unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_refused_launch_cause :: UNRELATED :: does not word a vetting refusal advice
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_vetting_refused_advice :: rs-fc0b64e04d :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.post_alert_of :: UNRELATED :: does not word a vetting refusal advice
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_vetting_refused_advice :: rs-fc0b64e04d :: unified-headless-wrapper-builder:uhw_kernel.quota_turn.build_own_turn_block :: UNRELATED :: does not word a vetting refusal advice
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_vetting_refused_advice :: rs-fc0b64e04d :: unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_vetting_unfinished_advice :: RELATED :: the like advice for a trial that could not finish
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_vetting_refused_advice :: rs-fc0b64e04d :: unified-headless-wrapper-builder:uhw_kernel.session.Session.decide_failed_launch :: UNRELATED :: does not word a vetting refusal advice
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_vetting_refused_advice :: rs-fc0b64e04d :: unified-headless-wrapper-builder:uhw_kernel.quota_turn.build_quota_restored_block :: UNRELATED :: does not word a vetting refusal advice
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_vetting_refused_advice :: rs-fc0b64e04d :: unified-headless-wrapper-builder:uhw_kernel.control_api.require_gate_caller :: UNRELATED :: does not word a vetting refusal advice
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_vetting_refused_advice :: rs-fc0b64e04d :: unified-headless-wrapper-builder:uhw_kernel.launch_outcome.read_engine_sentence :: UNRELATED :: does not word a vetting refusal advice
RULING unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_vetting_refused_advice :: DISTINCT it words the ruled sentence for a persona refused by vetting, which the refused-launch builder cannot give :: reuse-receipt: 5c86a7310c893750 :: search: rs-fc0b64e04d
REUSE-OUTCOME 5c86a7310c893750 :: rs-fc0b64e04d :: WROTE_NEW returns an Advice with word refused :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `manager_advice.build_vetting_refused_card_body`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_vetting_refused_card_body :: rs-41d1b62d75 :: unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_refused_launch_advice :: UNRELATED :: does not word a vetting refusal card
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_vetting_refused_card_body :: rs-41d1b62d75 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.refuse_before_spawn :: UNRELATED :: does not word a vetting refusal card
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_vetting_refused_card_body :: rs-41d1b62d75 :: unified-headless-wrapper-builder:uhw_kernel.launch_outcome.read_engine_sentence :: UNRELATED :: does not word a vetting refusal card
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_vetting_refused_card_body :: rs-41d1b62d75 :: unified-headless-wrapper-builder:uhw_kernel.launch.LaunchRefused.__init__ :: UNRELATED :: does not word a vetting refusal card
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_vetting_refused_card_body :: rs-41d1b62d75 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_reread.build_refusal_message :: UNRELATED :: does not word a vetting refusal card
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_vetting_refused_card_body :: rs-41d1b62d75 :: unified-headless-wrapper-builder:uhw_kernel.vetting.TrialOutcome :: UNRELATED :: does not word a vetting refusal card
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_vetting_refused_card_body :: rs-41d1b62d75 :: unified-headless-wrapper-builder:uhw_kernel.vetting.VettingAnswer :: UNRELATED :: does not word a vetting refusal card
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_vetting_refused_card_body :: rs-41d1b62d75 :: unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_refused_launch_cause :: UNRELATED :: does not word a vetting refusal card
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_vetting_refused_card_body :: rs-41d1b62d75 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.ServiceRefused :: UNRELATED :: does not word a vetting refusal card
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_vetting_refused_card_body :: rs-41d1b62d75 :: unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_human_card :: RELATED :: makes a card from a body like this
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_vetting_refused_card_body :: rs-41d1b62d75 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.write_next_turn :: UNRELATED :: does not word a vetting refusal card
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_vetting_refused_card_body :: rs-41d1b62d75 :: unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSocket.deliver_caught_up :: UNRELATED :: does not word a vetting refusal card
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_vetting_refused_card_body :: rs-41d1b62d75 :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_receipt_sender :: UNRELATED :: does not word a vetting refusal card
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_vetting_refused_card_body :: rs-41d1b62d75 :: unified-headless-wrapper-builder:uhw_kernel.inbox.Inbox.acknowledge :: UNRELATED :: does not word a vetting refusal card
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_vetting_refused_card_body :: rs-41d1b62d75 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.acknowledge_broadcasts :: UNRELATED :: does not word a vetting refusal card
RULING unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_vetting_refused_card_body :: DISTINCT it words the operator's card body for a refused engine version, which no other function does :: reuse-receipt: 268c3055fdd93988 :: search: rs-41d1b62d75
REUSE-OUTCOME 268c3055fdd93988 :: rs-41d1b62d75 :: WROTE_NEW returns the version, cause and retry sentence :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `manager_advice.build_vetting_unfinished_advice`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_vetting_unfinished_advice :: rs-1c028bcda2 :: unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_vetting_unfinished_card_body :: RELATED :: words the operator's card for the same event
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_vetting_unfinished_advice :: rs-1c028bcda2 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.refuse_before_spawn :: UNRELATED :: does not word a vetting unfinished advice
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_vetting_unfinished_advice :: rs-1c028bcda2 :: unified-headless-wrapper-builder:uhw_kernel.deferred_wake.build_manager_sentence :: UNRELATED :: does not word a vetting unfinished advice
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_vetting_unfinished_advice :: rs-1c028bcda2 :: unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_manager_block :: UNRELATED :: does not word a vetting unfinished advice
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_vetting_unfinished_advice :: rs-1c028bcda2 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.post_alert_of :: UNRELATED :: does not word a vetting unfinished advice
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_vetting_unfinished_advice :: rs-1c028bcda2 :: unified-headless-wrapper-builder:uhw_kernel.manager_advice.advise_manager :: UNRELATED :: does not word a vetting unfinished advice
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_vetting_unfinished_advice :: rs-1c028bcda2 :: unified-headless-wrapper-builder:uhw_kernel.vetting.VettingAnswer :: UNRELATED :: does not word a vetting unfinished advice
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_vetting_unfinished_advice :: rs-1c028bcda2 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.read_engine_version :: UNRELATED :: does not word a vetting unfinished advice
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_vetting_unfinished_advice :: rs-1c028bcda2 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager.exists :: UNRELATED :: does not word a vetting unfinished advice
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_vetting_unfinished_advice :: rs-1c028bcda2 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.check_vetting :: UNRELATED :: does not word a vetting unfinished advice
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_vetting_unfinished_advice :: rs-1c028bcda2 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_one_trial :: UNRELATED :: does not word a vetting unfinished advice
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_vetting_unfinished_advice :: rs-1c028bcda2 :: unified-headless-wrapper-builder:uhw_kernel.control_api.find_state_refusal :: UNRELATED :: does not word a vetting unfinished advice
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_vetting_unfinished_advice :: rs-1c028bcda2 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.tell_unfinished :: RELATED :: posts such notices
RULING unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_vetting_unfinished_advice :: DISTINCT it words the manager's alert for a vetting that could not finish :: reuse-receipt: f32962cc89123179 :: search: rs-1c028bcda2
REUSE-OUTCOME f32962cc89123179 :: rs-1c028bcda2 :: WROTE_NEW returns an Advice naming engine and version :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `manager_advice.build_vetting_unfinished_card_body`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_vetting_unfinished_card_body :: rs-3cac8a4309 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.tell_unfinished :: RELATED :: posts it
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_vetting_unfinished_card_body :: rs-3cac8a4309 :: unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_vetting_unfinished_advice :: RELATED :: words the manager's advice for the same event
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_vetting_unfinished_card_body :: rs-3cac8a4309 :: unified-headless-wrapper-builder:uhw_kernel.vetting_trial.build_unfinished :: UNRELATED :: does not word a vetting unfinished card
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_vetting_unfinished_card_body :: rs-3cac8a4309 :: unified-headless-wrapper-builder:uhw_kernel.vetting.TrialOutcome :: UNRELATED :: does not word a vetting unfinished card
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_vetting_unfinished_card_body :: rs-3cac8a4309 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_one_trial :: UNRELATED :: does not word a vetting unfinished card
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_vetting_unfinished_card_body :: rs-3cac8a4309 :: unified-headless-wrapper-builder:uhw_kernel.launch.LaunchRefused.__init__ :: UNRELATED :: does not word a vetting unfinished card
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_vetting_unfinished_card_body :: rs-3cac8a4309 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.check_vetting :: UNRELATED :: does not word a vetting unfinished card
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_vetting_unfinished_card_body :: rs-3cac8a4309 :: unified-headless-wrapper-builder:uhw_kernel.vetting.VettingAnswer :: UNRELATED :: does not word a vetting unfinished card
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_vetting_unfinished_card_body :: rs-3cac8a4309 :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_message_from_frame :: UNRELATED :: does not word a vetting unfinished card
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_vetting_unfinished_card_body :: rs-3cac8a4309 :: unified-headless-wrapper-builder:uhw_kernel.socket_frames.read_frame_kind :: UNRELATED :: does not word a vetting unfinished card
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_vetting_unfinished_card_body :: rs-3cac8a4309 :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_broadcast_from_frame :: UNRELATED :: does not word a vetting unfinished card
RULING unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_vetting_unfinished_card_body :: DISTINCT it words the operator's card body for an unfinished vetting with its cause word, which no other function does :: reuse-receipt: d1eb942761841366 :: search: rs-3cac8a4309
REUSE-OUTCOME d1eb942761841366 :: rs-3cac8a4309 :: WROTE_NEW returns the version, cause, detail and retry sentence :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `manager_advice.check_respin_action`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.check_respin_action :: rs-3c6e8a34ce :: unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_memory_advice :: RELATED :: its callers
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.check_respin_action :: rs-3c6e8a34ce :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.check_word :: RELATED :: check a configuration word, lowercasing and raising ConfigurationError
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.check_respin_action :: rs-3c6e8a34ce :: unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_pressure_advice :: RELATED :: its callers
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.check_respin_action :: rs-3c6e8a34ce :: unified-headless-wrapper-builder:uhw_kernel.api.fail_invalid :: UNRELATED :: does not check a respin action
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.check_respin_action :: rs-3c6e8a34ce :: unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.parse_word :: RELATED :: check a configuration word, lowercasing and raising ConfigurationError
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.check_respin_action :: rs-3c6e8a34ce :: unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_quiet_turn_advice :: UNRELATED :: does not check a respin action
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.check_respin_action :: rs-3c6e8a34ce :: unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_held_call_advice :: UNRELATED :: does not check a respin action
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.check_respin_action :: rs-3c6e8a34ce :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not check a respin action
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.check_respin_action :: rs-3c6e8a34ce :: unified-headless-wrapper-builder:uhw_kernel.session.Session.assess_pressure :: UNRELATED :: does not check a respin action
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.check_respin_action :: rs-3c6e8a34ce :: unified-headless-wrapper-builder:uhw_kernel.session.Session.finalize_reply :: UNRELATED :: does not check a respin action
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.check_respin_action :: rs-3c6e8a34ce :: unified-headless-wrapper-builder:uhw_kernel.control_api.create_application :: UNRELATED :: does not check a respin action
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.check_respin_action :: rs-3c6e8a34ce :: unified-headless-wrapper-builder:uhw_kernel.pyramid.cut_abstract_head :: UNRELATED :: does not check a respin action
RULING unified-headless-wrapper-builder:uhw_kernel.manager_advice.check_respin_action :: DISTINCT it refuses an action that is neither respin nor advise with ValueError, naming the setting :: reuse-receipt: 564cd27fccfdc76f :: search: rs-3c6e8a34ce
REUSE-OUTCOME 564cd27fccfdc76f :: rs-3c6e8a34ce :: WROTE_NEW raises for any other action :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `manager_advice.choose_crash_word`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.choose_crash_word :: rs-d28ebea410 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.LaunchKills.is_kill_told :: UNRELATED :: does not choose the crash word
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.choose_crash_word :: rs-d28ebea410 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.is_kill_told :: RELATED :: give the kill-told fact
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.choose_crash_word :: rs-d28ebea410 :: unified-headless-wrapper-builder:uhw_kernel.memory_kill_watch.KillCount :: RELATED :: give the kill-told fact
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.choose_crash_word :: rs-d28ebea410 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.record_crash :: UNRELATED :: does not choose the crash word
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.choose_crash_word :: rs-d28ebea410 :: unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_crash_advice :: RELATED :: words the crashed line it may pick
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.choose_crash_word :: rs-d28ebea410 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not choose the crash word
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.choose_crash_word :: rs-d28ebea410 :: unified-headless-wrapper-builder:uhw_kernel.launch_outcome.is_quiet_turn :: UNRELATED :: does not choose the crash word
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.choose_crash_word :: rs-d28ebea410 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.begin_respin :: UNRELATED :: does not choose the crash word
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.choose_crash_word :: rs-d28ebea410 :: unified-headless-wrapper-builder:uhw_kernel.gate.decide :: UNRELATED :: does not choose the crash word
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.choose_crash_word :: rs-d28ebea410 :: unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.force :: UNRELATED :: does not choose the crash word
RULING unified-headless-wrapper-builder:uhw_kernel.manager_advice.choose_crash_word :: DISTINCT it picks the one crash line from the guard and the told kill, which no other function decides :: reuse-receipt: 013c15d559f2c92a :: search: rs-d28ebea410
REUSE-OUTCOME 013c15d559f2c92a :: rs-d28ebea410 :: WROTE_NEW returns looping, crashed or None :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `manager_advice.format_cap_gibibytes`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.format_cap_gibibytes :: rs-2e169651ef :: unified-headless-wrapper-builder:uhw_kernel.capacity.format_gibibytes :: RELATED :: the same conversion to gibibytes with one decimal always
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.format_cap_gibibytes :: rs-2e169651ef :: unified-headless-wrapper-builder:uhw_kernel.capacity.check_capacity :: UNRELATED :: does not format gibibytes
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.format_cap_gibibytes :: rs-2e169651ef :: unified-headless-wrapper-builder:uhw_kernel.kept_lines.build_record :: UNRELATED :: does not format gibibytes
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.format_cap_gibibytes :: rs-2e169651ef :: unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_memory_advice :: UNRELATED :: does not format gibibytes
SEARCHED unified-headless-wrapper-builder:uhw_kernel.manager_advice.format_cap_gibibytes :: rs-2e169651ef :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_launch_with_files :: UNRELATED :: does not format gibibytes
RULING unified-headless-wrapper-builder:uhw_kernel.manager_advice.format_cap_gibibytes :: EXTEND unified-headless-wrapper-builder:uhw_kernel.capacity.format_gibibytes :: reuse-receipt: df7f19719715e94a
REUSE-OUTCOME df7f19719715e94a :: rs-2e169651ef :: EXTENDED unified-headless-wrapper-builder:uhw_kernel.capacity.format_gibibytes :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```
