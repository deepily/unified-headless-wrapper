# Reuse records of the older functions of `trial_runner`

Reviewer: Rachel. Head read: `15ae6d7`. Rulings rest on the source; no capability page was read.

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

The lookup answered `BUDGET_SPENT` and left 28 of 128 entries unchecked.

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.__init__ :: rs-b8f55bcf9b :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner :: RELATED :: The class it constructs.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.__init__ :: rs-b8f55bcf9b :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.await_answer :: UNRELATED :: Other constructors and waits.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.__init__ :: rs-b8f55bcf9b :: unified-headless-wrapper-builder:uhw_kernel.persona_host.AdoptedProcess.__init__ :: UNRELATED :: Other constructors and waits.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.__init__ :: rs-b8f55bcf9b :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.check_vetting :: UNRELATED :: Other constructors and waits.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.__init__ :: rs-b8f55bcf9b :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_turn_end_pass :: UNRELATED :: Other constructors and waits.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.__init__ :: rs-b8f55bcf9b :: unified-headless-wrapper-builder:uhw_kernel.restart_guard.wait_until_clear :: UNRELATED :: Other constructors and waits.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.__init__ :: rs-b8f55bcf9b :: unified-headless-wrapper-builder:uhw_kernel.session.Session.__init__ :: UNRELATED :: Other constructors and waits.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.__init__ :: rs-b8f55bcf9b :: unified-headless-wrapper-builder:uhw_kernel.session.SessionCollaborators :: UNRELATED :: Other constructors and waits.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.__init__ :: rs-b8f55bcf9b :: unified-headless-wrapper-builder:uhw_kernel.launch.build_spawn_environment :: UNRELATED :: Other constructors and waits.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.__init__ :: rs-b8f55bcf9b :: unified-headless-wrapper-builder:uhw_kernel.__main__.run_start_checks :: UNRELATED :: Other constructors and waits.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.__init__ :: rs-b8f55bcf9b :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_request :: UNRELATED :: Other constructors and waits.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.__init__ :: rs-b8f55bcf9b :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.main :: UNRELATED :: Other constructors and waits.
RULING unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.__init__ :: DISTINCT It is the constructor of TrialRunner, keeping the host, the poll time and the waiting probes. :: reuse-receipt: 6bfcc834d08fa1f2 :: search: rs-b8f55bcf9b
REUSE-OUTCOME 6bfcc834d08fa1f2 :: rs-b8f55bcf9b :: WROTE_NEW the trial runner's state :: 9da055ed-3038-441d-875a-019d134a56eb#diff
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

The lookup answered `BUDGET_SPENT` and left 50 of 128 entries unchecked.

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.close_unfinished :: rs-be06f0fbff :: unified-headless-wrapper-builder:uhw_kernel.lifecycle.build_failed_spawn_fields :: UNRELATED :: Other closes and builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.close_unfinished :: rs-be06f0fbff :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.end_failed_provision :: RELATED :: The failed provision it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.close_unfinished :: rs-be06f0fbff :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.run :: UNRELATED :: Other closes and builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.close_unfinished :: rs-be06f0fbff :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.fail_provision :: UNRELATED :: Other closes and builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.close_unfinished :: rs-be06f0fbff :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner :: UNRELATED :: Other closes and builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.close_unfinished :: rs-be06f0fbff :: unified-headless-wrapper-builder:uhw_kernel.vetting.find_spawn_reason :: RELATED :: Supplies the reason word.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.close_unfinished :: rs-be06f0fbff :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.discard :: UNRELATED :: Other closes and builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.close_unfinished :: rs-be06f0fbff :: unified-headless-wrapper-builder:uhw_kernel.lifecycle.settle_row_in_passage :: UNRELATED :: Other closes and builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.close_unfinished :: rs-be06f0fbff :: unified-headless-wrapper-builder:uhw_kernel.vetting_trial.build_unfinished :: UNRELATED :: Other closes and builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.close_unfinished :: rs-be06f0fbff :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.begin_dismissal :: UNRELATED :: Other closes and builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.close_unfinished :: rs-be06f0fbff :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: Other closes and builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.close_unfinished :: rs-be06f0fbff :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_answer :: UNRELATED :: Other closes and builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.close_unfinished :: rs-be06f0fbff :: unified-headless-wrapper-builder:uhw_kernel.api.KernelServices :: UNRELATED :: Other closes and builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.close_unfinished :: rs-be06f0fbff :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.apply_start_plan :: UNRELATED :: Other closes and builders.
RULING unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.close_unfinished :: DISTINCT It fails the trial's row as a failed spawn with the cause's reason and keeps the detail. :: reuse-receipt: 5b2a958efb97c04d :: search: rs-be06f0fbff
REUSE-OUTCOME 5b2a958efb97c04d :: rs-be06f0fbff :: WROTE_NEW the close of a trial with no verdict :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `trial_runner.TrialRunner.discard`

The lookup answered `BUDGET_SPENT` and left 50 of 128 entries unchecked.

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.discard :: rs-519a79a968 :: unified-headless-wrapper-builder:uhw_kernel.lifecycle.build_dismissed_fields :: UNRELATED :: Other closes, stops and passes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.discard :: rs-519a79a968 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.close_unfinished :: UNRELATED :: Other closes, stops and passes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.discard :: rs-519a79a968 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.stop_session :: UNRELATED :: Other closes, stops and passes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.discard :: rs-519a79a968 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.close_finished :: RELATED :: The close it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.discard :: rs-519a79a968 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.cancel_trials :: UNRELATED :: Other closes, stops and passes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.discard :: rs-519a79a968 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.end_failed_provision :: UNRELATED :: Other closes, stops and passes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.discard :: rs-519a79a968 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner :: UNRELATED :: Other closes, stops and passes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.discard :: rs-519a79a968 :: unified-headless-wrapper-builder:uhw_kernel.lifecycle.settle_row_in_passage :: UNRELATED :: Other closes, stops and passes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.discard :: rs-519a79a968 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.stop_for_kernel :: UNRELATED :: Other closes, stops and passes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.discard :: rs-519a79a968 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.begin_dismissal :: UNRELATED :: Other closes, stops and passes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.discard :: rs-519a79a968 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: Other closes, stops and passes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.discard :: rs-519a79a968 :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.record_undelivered :: UNRELATED :: Other closes, stops and passes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.discard :: rs-519a79a968 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_launch_with_files :: UNRELATED :: Other closes, stops and passes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.discard :: rs-519a79a968 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.fail_provision :: UNRELATED :: Other closes, stops and passes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.discard :: rs-519a79a968 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.release_waiting_respin :: UNRELATED :: Other closes, stops and passes.
RULING unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.discard :: DISTINCT It closes the row of a pending probe when there is one. :: reuse-receipt: f259039acc2a0585 :: search: rs-519a79a968
REUSE-OUTCOME f259039acc2a0585 :: rs-519a79a968 :: WROTE_NEW the discard of a probe that will not run :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `trial_runner.TrialRunner.play`

The lookup answered `BUDGET_SPENT` and left 28 of 128 entries unchecked.

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.play :: rs-bc5a212b9a :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner :: UNRELATED :: Launch failure words and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.play :: rs-bc5a212b9a :: unified-headless-wrapper-builder:uhw_kernel.session.Session.decide_failed_launch :: UNRELATED :: Launch failure words and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.play :: rs-bc5a212b9a :: unified-headless-wrapper-builder:uhw_kernel.session.Session.await_launch_outcome :: RELATED :: Waits for a session's launch.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.play :: rs-bc5a212b9a :: unified-headless-wrapper-builder:uhw_kernel.engine_account.build_refusal_sentence :: UNRELATED :: Launch failure words and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.play :: rs-bc5a212b9a :: unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_refused_launch_cause :: UNRELATED :: Launch failure words and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.play :: rs-bc5a212b9a :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_one_trial :: RELATED :: Runs the whole trial from the host.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.play :: rs-bc5a212b9a :: unified-headless-wrapper-builder:uhw_kernel.persona_name.NameRefused.__init__ :: UNRELATED :: Launch failure words and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.play :: rs-bc5a212b9a :: unified-headless-wrapper-builder:uhw_kernel.launch_outcome.read_engine_sentence :: UNRELATED :: Launch failure words and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.play :: rs-bc5a212b9a :: unified-headless-wrapper-builder:uhw_kernel.manifest.ManifestError :: UNRELATED :: Launch failure words and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.play :: rs-bc5a212b9a :: unified-headless-wrapper-builder:uhw_kernel.session.Session.deliver :: UNRELATED :: Launch failure words and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.play :: rs-bc5a212b9a :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.run :: RELATED :: Calls it.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.play :: rs-bc5a212b9a :: unified-headless-wrapper-builder:uhw_kernel.registry.Registry.flush :: UNRELATED :: Launch failure words and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.play :: rs-bc5a212b9a :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.__init__ :: UNRELATED :: Launch failure words and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.play :: rs-bc5a212b9a :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_entry_points :: UNRELATED :: Launch failure words and unrelated steps.
RULING unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.play :: DISTINCT It launches the trial's session, sends its one message, waits and reads the evidence. :: reuse-receipt: 3a51a812188bf300 :: search: rs-bc5a212b9a
REUSE-OUTCOME 3a51a812188bf300 :: rs-bc5a212b9a :: WROTE_NEW the play of one vetting turn :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `trial_runner.TrialRunner.probe`

The lookup answered `BUDGET_SPENT` and left 28 of 128 entries unchecked.

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.probe :: rs-e31241bbf5 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.write_queued :: UNRELATED :: Session launches and waits.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.probe :: rs-e31241bbf5 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.launch :: UNRELATED :: Session launches and waits.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.probe :: rs-e31241bbf5 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.await_launch_outcome :: UNRELATED :: Session launches and waits.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.probe :: rs-e31241bbf5 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_probe :: RELATED :: Run it under the engine's lock and store the answer.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.probe :: rs-e31241bbf5 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.start_for_queue :: UNRELATED :: Session launches and waits.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.probe :: rs-e31241bbf5 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.probe_and_store :: RELATED :: Run it under the engine's lock and store the answer.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.probe :: rs-e31241bbf5 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_one_trial :: UNRELATED :: Session launches and waits.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.probe :: rs-e31241bbf5 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.finish_interrupt :: UNRELATED :: Session launches and waits.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.probe :: rs-e31241bbf5 :: unified-headless-wrapper-builder:uhw_kernel.cli.call_kernel :: UNRELATED :: Session launches and waits.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.probe :: rs-e31241bbf5 :: unified-headless-wrapper-builder:uhw_kernel.interrupt_exit.classify_protocol_interrupt :: RELATED :: Classes what the probe saw.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.probe :: rs-e31241bbf5 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: Session launches and waits.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.probe :: rs-e31241bbf5 :: unified-headless-wrapper-builder:uhw_kernel.vetting.find_previous_interrupt :: UNRELATED :: Session launches and waits.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.probe :: rs-e31241bbf5 :: unified-headless-wrapper-builder:uhw_kernel.interrupt_exit.build_capability_notice :: UNRELATED :: Session launches and waits.
RULING unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.probe :: DISTINCT It launches the trial row once more, writes one control request and classes the answer within a time limit. :: reuse-receipt: ae1ebe86a6d88436 :: search: rs-e31241bbf5
REUSE-OUTCOME ae1ebe86a6d88436 :: rs-e31241bbf5 :: WROTE_NEW the probe of the interrupt :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```
