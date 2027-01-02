# Reuse records of the older functions of `trial_runner`

Reviewer: Tiffany. Head read: `15ae6d7`. Rulings rest on the source; no capability page was read.

## `trial_runner.PendingProbe.__init__`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.PendingProbe.__init__ :: rs-a0f089af25 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.PendingProbe :: RELATED :: The class it constructs.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.PendingProbe.__init__ :: rs-a0f089af25 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner :: UNRELATED :: Other classes and their construction.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.PendingProbe.__init__ :: rs-a0f089af25 :: unified-headless-wrapper-builder:uhw_kernel.manifest.Manifest :: UNRELATED :: Other classes and their construction.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.PendingProbe.__init__ :: rs-a0f089af25 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_session :: UNRELATED :: Other classes and their construction.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.PendingProbe.__init__ :: rs-a0f089af25 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.run :: UNRELATED :: Other classes and their construction.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.PendingProbe.__init__ :: rs-a0f089af25 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.__init__ :: UNRELATED :: Other classes and their construction.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.PendingProbe.__init__ :: rs-a0f089af25 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: Other classes and their construction.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.PendingProbe.__init__ :: rs-a0f089af25 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.serve_kernel :: UNRELATED :: Other classes and their construction.
RULING unified-headless-wrapper-builder:uhw_kernel.trial_runner.PendingProbe.__init__ :: DISTINCT It is the constructor of PendingProbe, storing its three values. :: reuse-receipt: 58ddf956fa1727ee :: search: rs-a0f089af25
REUSE-OUTCOME 58ddf956fa1727ee :: rs-a0f089af25 :: WROTE_NEW the pending probe's fields :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `trial_runner.TrialRunner.__init__`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.__init__ :: rs-fb3e7711ca :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner :: RELATED :: The class it constructs.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.__init__ :: rs-fb3e7711ca :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.await_answer :: UNRELATED :: Other constructors and waits.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.__init__ :: rs-fb3e7711ca :: unified-headless-wrapper-builder:uhw_kernel.persona_host.AdoptedProcess.__init__ :: UNRELATED :: Other constructors and waits.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.__init__ :: rs-fb3e7711ca :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.check_vetting :: UNRELATED :: Other constructors and waits.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.__init__ :: rs-fb3e7711ca :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_turn_end_pass :: UNRELATED :: Other constructors and waits.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.__init__ :: rs-fb3e7711ca :: unified-headless-wrapper-builder:uhw_kernel.restart_guard.wait_until_clear :: UNRELATED :: Other constructors and waits.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.__init__ :: rs-fb3e7711ca :: unified-headless-wrapper-builder:uhw_kernel.session.Session.__init__ :: UNRELATED :: Other constructors and waits.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.__init__ :: rs-fb3e7711ca :: unified-headless-wrapper-builder:uhw_kernel.session.SessionCollaborators :: UNRELATED :: Other constructors and waits.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.__init__ :: rs-fb3e7711ca :: unified-headless-wrapper-builder:uhw_kernel.launch.build_spawn_environment :: UNRELATED :: Other constructors and waits.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.__init__ :: rs-fb3e7711ca :: unified-headless-wrapper-builder:uhw_kernel.__main__.run_start_checks :: UNRELATED :: Other constructors and waits.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.__init__ :: rs-fb3e7711ca :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_request :: UNRELATED :: Other constructors and waits.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.__init__ :: rs-fb3e7711ca :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.main :: UNRELATED :: Other constructors and waits.
RULING unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.__init__ :: DISTINCT It is the constructor of TrialRunner, keeping the host, the poll time and the waiting probes. :: reuse-receipt: 0469dabb7a659212 :: search: rs-fb3e7711ca
REUSE-OUTCOME 0469dabb7a659212 :: rs-fb3e7711ca :: WROTE_NEW the trial runner's state :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `trial_runner.TrialRunner.close_finished`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.close_finished :: rs-101e4e2911 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.stop_session :: RELATED :: The stop it uses.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.close_finished :: rs-101e4e2911 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.stop :: UNRELATED :: Row fields and other passes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.close_finished :: rs-101e4e2911 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.discard :: RELATED :: Calls it for a probe that will not run.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.close_finished :: rs-101e4e2911 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_probe :: UNRELATED :: Row fields and other passes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.close_finished :: rs-101e4e2911 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.begin_dismissal :: RELATED :: Dismisses a persona's session and row.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.close_finished :: rs-101e4e2911 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner :: UNRELATED :: Row fields and other passes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.close_finished :: rs-101e4e2911 :: unified-headless-wrapper-builder:uhw_kernel.lifecycle.build_dismissed_fields :: UNRELATED :: Row fields and other passes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.close_finished :: rs-101e4e2911 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.stop_for_kernel :: UNRELATED :: Row fields and other passes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.close_finished :: rs-101e4e2911 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.run :: UNRELATED :: Row fields and other passes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.close_finished :: rs-101e4e2911 :: unified-headless-wrapper-builder:uhw_kernel.lifecycle.settle_row_in_passage :: UNRELATED :: Row fields and other passes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.close_finished :: rs-101e4e2911 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: Row fields and other passes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.close_finished :: rs-101e4e2911 :: unified-headless-wrapper-builder:uhw_kernel.launch_outcome.get_reason :: UNRELATED :: Row fields and other passes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.close_finished :: rs-101e4e2911 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.__init__ :: UNRELATED :: Row fields and other passes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.close_finished :: rs-101e4e2911 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.prepare_service :: UNRELATED :: Row fields and other passes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.close_finished :: rs-101e4e2911 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.serve_kernel :: UNRELATED :: Row fields and other passes.
RULING unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.close_finished :: DISTINCT It stops the trial's session and closes its row as ended when stopping did not. :: reuse-receipt: 0accc9c4987c2916 :: search: rs-101e4e2911
REUSE-OUTCOME 0accc9c4987c2916 :: rs-101e4e2911 :: WROTE_NEW the close of a finished trial :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `trial_runner.TrialRunner.close_unfinished`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.close_unfinished :: rs-558a6a2071 :: unified-headless-wrapper-builder:uhw_kernel.lifecycle.build_failed_spawn_fields :: UNRELATED :: Other closes and builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.close_unfinished :: rs-558a6a2071 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.end_failed_provision :: RELATED :: The failed provision it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.close_unfinished :: rs-558a6a2071 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.run :: UNRELATED :: Other closes and builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.close_unfinished :: rs-558a6a2071 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.fail_provision :: UNRELATED :: Other closes and builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.close_unfinished :: rs-558a6a2071 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.stop :: RELATED :: Stop a session, which the failed provision does before failing the row.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.close_unfinished :: rs-558a6a2071 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.stop_session :: RELATED :: Stop a session, which the failed provision does before failing the row.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.close_unfinished :: rs-558a6a2071 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner :: UNRELATED :: Other closes and builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.close_unfinished :: rs-558a6a2071 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.decide_failed_launch :: UNRELATED :: Ends a launch that failed inside a session.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.close_unfinished :: rs-558a6a2071 :: unified-headless-wrapper-builder:uhw_kernel.vetting.find_spawn_reason :: RELATED :: Supplies the reason word.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.close_unfinished :: rs-558a6a2071 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.discard :: UNRELATED :: Other closes and builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.close_unfinished :: rs-558a6a2071 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: Other closes and builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.close_unfinished :: rs-558a6a2071 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_answer :: UNRELATED :: Other closes and builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.close_unfinished :: rs-558a6a2071 :: unified-headless-wrapper-builder:uhw_kernel.api.KernelServices :: UNRELATED :: Other closes and builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.close_unfinished :: rs-558a6a2071 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.apply_start_plan :: UNRELATED :: Other closes and builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.close_unfinished :: rs-558a6a2071 :: unified-headless-wrapper-builder:uhw_kernel.lifecycle.settle_row_in_passage :: UNRELATED :: Other closes and builders.
RULING unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.close_unfinished :: DISTINCT It fails the trial's row as a failed spawn with the cause's reason and keeps the detail. :: reuse-receipt: 18f22c991d73e4cf :: search: rs-558a6a2071
REUSE-OUTCOME 18f22c991d73e4cf :: rs-558a6a2071 :: WROTE_NEW the close of a trial with no verdict :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `trial_runner.TrialRunner.discard`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.discard :: rs-4c4006cfd7 :: unified-headless-wrapper-builder:uhw_kernel.lifecycle.build_dismissed_fields :: UNRELATED :: Other closes, stops and passes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.discard :: rs-4c4006cfd7 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.stop :: RELATED :: Stops the session, which the close reached from here also does through the host.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.discard :: rs-4c4006cfd7 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.close_unfinished :: UNRELATED :: Other closes, stops and passes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.discard :: rs-4c4006cfd7 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.stop_session :: UNRELATED :: Other closes, stops and passes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.discard :: rs-4c4006cfd7 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.close_finished :: RELATED :: The close it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.discard :: rs-4c4006cfd7 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.cancel_trials :: UNRELATED :: Other closes, stops and passes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.discard :: rs-4c4006cfd7 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.end_failed_provision :: UNRELATED :: Other closes, stops and passes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.discard :: rs-4c4006cfd7 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner :: UNRELATED :: Other closes, stops and passes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.discard :: rs-4c4006cfd7 :: unified-headless-wrapper-builder:uhw_kernel.lifecycle.settle_row_in_passage :: UNRELATED :: Other closes, stops and passes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.discard :: rs-4c4006cfd7 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.stop_for_kernel :: UNRELATED :: Other closes, stops and passes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.discard :: rs-4c4006cfd7 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: Other closes, stops and passes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.discard :: rs-4c4006cfd7 :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.record_undelivered :: UNRELATED :: Other closes, stops and passes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.discard :: rs-4c4006cfd7 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_launch_with_files :: UNRELATED :: Other closes, stops and passes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.discard :: rs-4c4006cfd7 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.fail_provision :: UNRELATED :: Other closes, stops and passes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.discard :: rs-4c4006cfd7 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.release_waiting_respin :: UNRELATED :: Other closes, stops and passes.
RULING unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.discard :: DISTINCT It closes the row of a pending probe when there is one. :: reuse-receipt: df85f90106761711 :: search: rs-4c4006cfd7
REUSE-OUTCOME df85f90106761711 :: rs-4c4006cfd7 :: WROTE_NEW the discard of a probe that will not run :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `trial_runner.TrialRunner.play`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.play :: rs-f13a3b41b1 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner :: UNRELATED :: Launch failure words and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.play :: rs-f13a3b41b1 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.run :: RELATED :: Calls it.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.play :: rs-f13a3b41b1 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.wait_for_result :: RELATED :: Steps it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.play :: rs-f13a3b41b1 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.decide_failed_launch :: UNRELATED :: Launch failure words and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.play :: rs-f13a3b41b1 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.await_launch_outcome :: RELATED :: Waits for a session's launch.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.play :: rs-f13a3b41b1 :: unified-headless-wrapper-builder:uhw_kernel.engine_account.build_refusal_sentence :: UNRELATED :: Launch failure words and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.play :: rs-f13a3b41b1 :: unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_refused_launch_cause :: UNRELATED :: Launch failure words and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.play :: rs-f13a3b41b1 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.read_evidence :: RELATED :: Steps it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.play :: rs-f13a3b41b1 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_one_trial :: RELATED :: Runs the whole trial from the host.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.play :: rs-f13a3b41b1 :: unified-headless-wrapper-builder:uhw_kernel.persona_name.NameRefused.__init__ :: UNRELATED :: Launch failure words and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.play :: rs-f13a3b41b1 :: unified-headless-wrapper-builder:uhw_kernel.registry.Registry.flush :: UNRELATED :: Launch failure words and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.play :: rs-f13a3b41b1 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.__init__ :: UNRELATED :: Launch failure words and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.play :: rs-f13a3b41b1 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_entry_points :: UNRELATED :: Launch failure words and unrelated steps.
RULING unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.play :: DISTINCT It launches the trial's session, sends its one message, waits and reads the evidence. :: reuse-receipt: ddc58c0006a5b988 :: search: rs-f13a3b41b1
REUSE-OUTCOME ddc58c0006a5b988 :: rs-f13a3b41b1 :: WROTE_NEW the play of one vetting turn :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `trial_runner.TrialRunner.probe`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.probe :: rs-4a1dc6e9e7 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner :: RELATED :: Holds the method.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.probe :: rs-4a1dc6e9e7 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.write_queued :: UNRELATED :: Session launches and waits.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.probe :: rs-4a1dc6e9e7 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.launch :: UNRELATED :: Session launches and waits.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.probe :: rs-4a1dc6e9e7 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.await_launch_outcome :: UNRELATED :: Session launches and waits.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.probe :: rs-4a1dc6e9e7 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_probe :: RELATED :: Run it under the engine's lock and store the answer.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.probe :: rs-4a1dc6e9e7 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.start_for_queue :: UNRELATED :: Session launches and waits.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.probe :: rs-4a1dc6e9e7 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.play :: RELATED :: The trial turn before it, which also builds and starts the row's session.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.probe :: rs-4a1dc6e9e7 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.wait_for_result :: UNRELATED :: Waits for a result frame with no time limit, and this loop has one.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.probe :: rs-4a1dc6e9e7 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.probe_and_store :: RELATED :: Run it under the engine's lock and store the answer.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.probe :: rs-4a1dc6e9e7 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_one_trial :: UNRELATED :: Session launches and waits.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.probe :: rs-4a1dc6e9e7 :: unified-headless-wrapper-builder:uhw_kernel.interrupt_exit.classify_protocol_interrupt :: RELATED :: Classes what the probe saw.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.probe :: rs-4a1dc6e9e7 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: Session launches and waits.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.probe :: rs-4a1dc6e9e7 :: unified-headless-wrapper-builder:uhw_kernel.vetting.find_previous_interrupt :: UNRELATED :: Session launches and waits.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.probe :: rs-4a1dc6e9e7 :: unified-headless-wrapper-builder:uhw_kernel.interrupt_exit.build_capability_notice :: UNRELATED :: Session launches and waits.
RULING unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.probe :: DISTINCT It launches the trial row once more, writes one control request and classes the answer within a time limit. :: reuse-receipt: c7b869152926519c :: search: rs-4a1dc6e9e7
REUSE-OUTCOME c7b869152926519c :: rs-4a1dc6e9e7 :: WROTE_NEW the probe of the interrupt :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `trial_runner.TrialRunner.read_evidence`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.read_evidence :: rs-ae668cd837 :: unified-headless-wrapper-builder:uhw_kernel.vetting.decide_verdict :: RELATED :: Checks and readers it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.read_evidence :: rs-ae668cd837 :: unified-headless-wrapper-builder:uhw_kernel.vetting_trial.find_witness_lines :: RELATED :: Checks and readers it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.read_evidence :: rs-ae668cd837 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner :: RELATED :: Holds the method.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.read_evidence :: rs-ae668cd837 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.play :: RELATED :: Calls it after the turn.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.read_evidence :: rs-ae668cd837 :: unified-headless-wrapper-builder:uhw_kernel.vetting_trial.read_hook_state :: RELATED :: Checks and readers it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.read_evidence :: rs-ae668cd837 :: unified-headless-wrapper-builder:uhw_kernel.vetting_trial.find_gate_asks :: RELATED :: Checks and readers it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.read_evidence :: rs-ae668cd837 :: unified-headless-wrapper-builder:uhw_kernel.vetting.is_judged :: UNRELATED :: Other classifiers of folders and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.read_evidence :: rs-ae668cd837 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.run :: UNRELATED :: Other classifiers of folders and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.read_evidence :: rs-ae668cd837 :: unified-headless-wrapper-builder:uhw_kernel.vetting.TrialOutcome :: UNRELATED :: Other classifiers of folders and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.read_evidence :: rs-ae668cd837 :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.__init__ :: UNRELATED :: Other classifiers of folders and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.read_evidence :: rs-ae668cd837 :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_persona_folder :: UNRELATED :: Other classifiers of folders and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.read_evidence :: rs-ae668cd837 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.__init__ :: UNRELATED :: Other classifiers of folders and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.read_evidence :: rs-ae668cd837 :: unified-headless-wrapper-builder:uhw_kernel.job_table.build_log_sweep_actions :: UNRELATED :: Other classifiers of folders and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.read_evidence :: rs-ae668cd837 :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_sweep :: UNRELATED :: Other classifiers of folders and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.read_evidence :: rs-ae668cd837 :: unified-headless-wrapper-builder:uhw_kernel.archive_sweep.classify_archive :: UNRELATED :: Other classifiers of folders and unrelated steps.
RULING unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.read_evidence :: DISTINCT It gathers the run's frames, records and kept lines, writes the run directory's files and makes the verdict's checks. :: reuse-receipt: ef68a3a6e0c92082 :: search: rs-ae668cd837
REUSE-OUTCOME ef68a3a6e0c92082 :: rs-ae668cd837 :: WROTE_NEW the reading of a trial's evidence :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `trial_runner.TrialRunner.read_model`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.read_model :: rs-81e1f1e325 :: unified-headless-wrapper-builder:uhw_kernel.kernel_errors.KernelError :: UNRELATED :: Errors, manifest readers and launch steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.read_model :: rs-81e1f1e325 :: unified-headless-wrapper-builder:uhw_kernel.manifest.load_manifest :: RELATED :: The loader it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.read_model :: rs-81e1f1e325 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.start_forced_vetting :: RELATED :: Calls it before a forced run.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.read_model :: rs-81e1f1e325 :: unified-headless-wrapper-builder:uhw_kernel.api.fail_invalid :: UNRELATED :: Errors, manifest readers and launch steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.read_model :: rs-81e1f1e325 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner :: UNRELATED :: Errors, manifest readers and launch steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.read_model :: rs-81e1f1e325 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_manifest :: UNRELATED :: Errors, manifest readers and launch steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.read_model :: rs-81e1f1e325 :: unified-headless-wrapper-builder:uhw_kernel.manifest.find_manifest_value :: UNRELATED :: Errors, manifest readers and launch steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.read_model :: rs-81e1f1e325 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.run :: UNRELATED :: Errors, manifest readers and launch steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.read_model :: rs-81e1f1e325 :: unified-headless-wrapper-builder:uhw_kernel.file_reading.read_json_object :: UNRELATED :: Errors, manifest readers and launch steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.read_model :: rs-81e1f1e325 :: unified-headless-wrapper-builder:uhw_kernel.launch.build_launch :: UNRELATED :: Errors, manifest readers and launch steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.read_model :: rs-81e1f1e325 :: unified-headless-wrapper-builder:uhw_kernel.manifest.validate_manifest :: UNRELATED :: Errors, manifest readers and launch steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.read_model :: rs-81e1f1e325 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.resolve_requests :: UNRELATED :: Errors, manifest readers and launch steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.read_model :: rs-81e1f1e325 :: unified-headless-wrapper-builder:uhw_kernel.lupin_connection.load_lupin_connection :: UNRELATED :: Errors, manifest readers and launch steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.read_model :: rs-81e1f1e325 :: unified-headless-wrapper-builder:uhw_kernel.launch_mode.get_engine_mode_word :: UNRELATED :: Errors, manifest readers and launch steps.
RULING unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.read_model :: DISTINCT It gives the launch's model or else the model of the forced role's manifest, refusing when that file is absent. :: reuse-receipt: df89e27c81ab710c :: search: rs-81e1f1e325
REUSE-OUTCOME df89e27c81ab710c :: rs-81e1f1e325 :: WROTE_NEW the model a trial asks for :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `trial_runner.TrialRunner.run`

Looked up by Tiberius, worktree on `313f07d` (`7c3122a` plus the flush change). Rulings rest on the source.

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.run :: rs-cc884391ce :: unified-headless-wrapper-builder:uhw_kernel.vetting_trial.build_unfinished :: RELATED :: a part it uses
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.run :: rs-cc884391ce :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_one_trial :: RELATED :: a caller, which times and saves the trial
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.run :: rs-cc884391ce :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner :: RELATED :: the class this method belongs to
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.run :: rs-cc884391ce :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.play :: RELATED :: a part it uses
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.run :: rs-cc884391ce :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.close_unfinished :: RELATED :: a part it uses
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.run :: rs-cc884391ce :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_forced_vetting :: RELATED :: a caller under the engine's lock
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.run :: rs-cc884391ce :: unified-headless-wrapper-builder:uhw_kernel.lifecycle.build_failed_spawn_fields :: UNRELATED :: does not run a trial
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.run :: rs-cc884391ce :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.check_vetting :: UNRELATED :: does not run a trial
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.run :: rs-cc884391ce :: unified-headless-wrapper-builder:uhw_kernel.vetting.TrialOutcome :: UNRELATED :: does not run a trial
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.run :: rs-cc884391ce :: unified-headless-wrapper-builder:uhw_kernel.vetting_trial.build_run_directory :: RELATED :: a part it uses
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.run :: rs-cc884391ce :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.quick_smoke_test :: UNRELATED :: does not run a trial
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.run :: rs-cc884391ce :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager.__init__ :: UNRELATED :: does not run a trial
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.run :: rs-cc884391ce :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.load_memory :: UNRELATED :: does not run a trial
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.run :: rs-cc884391ce :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager.exists :: UNRELATED :: does not run a trial
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.run :: rs-cc884391ce :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.load_context_windows :: UNRELATED :: does not run a trial
RULING unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.run :: DISTINCT it is one whole trial, from the run directory and row to the outcome and the kept probe :: reuse-receipt: cb09c9c3c6549c76 :: search: rs-cc884391ce
REUSE-OUTCOME cb09c9c3c6549c76 :: rs-cc884391ce :: WROTE_NEW takes its workspace from the run directory's worktree :: 35318477-f93d-41a9-9b91-3202078f141b#diff
```

## `trial_runner.TrialRunner.take_probe`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.take_probe :: rs-509ec41b2d :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner :: RELATED :: The class that holds the probes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.take_probe :: rs-509ec41b2d :: unified-headless-wrapper-builder:uhw_kernel.session.SessionCollaborators :: UNRELATED :: Unrelated take, announce and capacity steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.take_probe :: rs-509ec41b2d :: unified-headless-wrapper-builder:uhw_kernel.card_poster.CardPoster.begin_serving :: UNRELATED :: Unrelated take, announce and capacity steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.take_probe :: rs-509ec41b2d :: unified-headless-wrapper-builder:uhw_kernel.__main__.run_service :: UNRELATED :: Unrelated take, announce and capacity steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.take_probe :: rs-509ec41b2d :: unified-headless-wrapper-builder:uhw_kernel.capacity.check_capacity :: UNRELATED :: Unrelated take, announce and capacity steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.take_probe :: rs-509ec41b2d :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_reread.AdmissionConfigurationReader.announce :: UNRELATED :: Unrelated take, announce and capacity steps.
RULING unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.take_probe :: DISTINCT It takes the engine's waiting probe out of the runner. :: reuse-receipt: ce116fc46dad2611 :: search: rs-509ec41b2d
REUSE-OUTCOME ce116fc46dad2611 :: rs-509ec41b2d :: WROTE_NEW the taking of a pending probe :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `trial_runner.TrialRunner.wait_for_result`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.wait_for_result :: rs-e7d2a2bcc0 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.play :: RELATED :: Calls it.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.wait_for_result :: rs-e7d2a2bcc0 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner :: UNRELATED :: Other waits and polls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.wait_for_result :: rs-e7d2a2bcc0 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.watch_process :: RELATED :: Waits for the process itself to end, not for a result frame.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.wait_for_result :: rs-e7d2a2bcc0 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.forward_stop :: UNRELATED :: Other waits and polls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.wait_for_result :: rs-e7d2a2bcc0 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.GuardPool.run_call :: UNRELATED :: Other waits and polls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.wait_for_result :: rs-e7d2a2bcc0 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.run :: UNRELATED :: Other waits and polls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.wait_for_result :: rs-e7d2a2bcc0 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_one_trial :: UNRELATED :: Other waits and polls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.wait_for_result :: rs-e7d2a2bcc0 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.handle_result :: UNRELATED :: Records a finished turn and waits for nothing.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.wait_for_result :: rs-e7d2a2bcc0 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.write_next_turn :: UNRELATED :: Other waits and polls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.wait_for_result :: rs-e7d2a2bcc0 :: unified-headless-wrapper-builder:uhw_kernel.launch_outcome.is_unmeasured :: UNRELATED :: Other waits and polls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.wait_for_result :: rs-e7d2a2bcc0 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_launch_with_files :: UNRELATED :: Other waits and polls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.wait_for_result :: rs-e7d2a2bcc0 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.check_vetting :: UNRELATED :: Other waits and polls.
RULING unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.wait_for_result :: DISTINCT It polls the session until a result frame, an exit or a wait for a person. :: reuse-receipt: 78f7fda6a42ca1ac :: search: rs-e7d2a2bcc0
REUSE-OUTCOME 78f7fda6a42ca1ac :: rs-e7d2a2bcc0 :: WROTE_NEW the wait for a trial's result :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```
