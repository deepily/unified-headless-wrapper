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
