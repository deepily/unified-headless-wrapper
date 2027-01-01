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

## `trial_runner.TrialRunner.read_evidence`

The lookup answered `BUDGET_SPENT` and left 50 of 128 entries unchecked.

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.read_evidence :: rs-367924f795 :: unified-headless-wrapper-builder:uhw_kernel.vetting.decide_verdict :: RELATED :: Checks and readers it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.read_evidence :: rs-367924f795 :: unified-headless-wrapper-builder:uhw_kernel.vetting_trial.find_witness_lines :: RELATED :: Checks and readers it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.read_evidence :: rs-367924f795 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.play :: RELATED :: Calls it after the turn.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.read_evidence :: rs-367924f795 :: unified-headless-wrapper-builder:uhw_kernel.vetting_trial.read_hook_state :: RELATED :: Checks and readers it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.read_evidence :: rs-367924f795 :: unified-headless-wrapper-builder:uhw_kernel.vetting_trial.find_gate_asks :: RELATED :: Checks and readers it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.read_evidence :: rs-367924f795 :: unified-headless-wrapper-builder:uhw_kernel.vetting.is_judged :: UNRELATED :: Other classifiers of folders and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.read_evidence :: rs-367924f795 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.run :: UNRELATED :: Other classifiers of folders and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.read_evidence :: rs-367924f795 :: unified-headless-wrapper-builder:uhw_kernel.vetting.TrialOutcome :: UNRELATED :: Other classifiers of folders and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.read_evidence :: rs-367924f795 :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.__init__ :: UNRELATED :: Other classifiers of folders and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.read_evidence :: rs-367924f795 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.find_previous_run_records :: UNRELATED :: Other classifiers of folders and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.read_evidence :: rs-367924f795 :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_persona_folder :: UNRELATED :: Other classifiers of folders and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.read_evidence :: rs-367924f795 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.__init__ :: UNRELATED :: Other classifiers of folders and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.read_evidence :: rs-367924f795 :: unified-headless-wrapper-builder:uhw_kernel.job_table.build_log_sweep_actions :: UNRELATED :: Other classifiers of folders and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.read_evidence :: rs-367924f795 :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_sweep :: UNRELATED :: Other classifiers of folders and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.read_evidence :: rs-367924f795 :: unified-headless-wrapper-builder:uhw_kernel.archive_sweep.classify_archive :: UNRELATED :: Other classifiers of folders and unrelated steps.
RULING unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.read_evidence :: DISTINCT It gathers the run's frames, records and kept lines, writes the run directory's files and makes the verdict's checks. :: reuse-receipt: 1972669fe63978d0 :: search: rs-367924f795
REUSE-OUTCOME 1972669fe63978d0 :: rs-367924f795 :: WROTE_NEW the reading of a trial's evidence :: 9da055ed-3038-441d-875a-019d134a56eb#diff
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

The lookup answered `BUDGET_SPENT` and left 28 of 128 entries unchecked.

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.run :: rs-c9721c5ff9 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner :: UNRELATED :: Other callers, loaders and fields.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.run :: rs-c9721c5ff9 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.play :: RELATED :: Steps it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.run :: rs-c9721c5ff9 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_one_trial :: RELATED :: Runs it under a time limit.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.run :: rs-c9721c5ff9 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.close_unfinished :: RELATED :: Steps it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.run :: rs-c9721c5ff9 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_forced_vetting :: UNRELATED :: Other callers, loaders and fields.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.run :: rs-c9721c5ff9 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.check_vetting :: UNRELATED :: Other callers, loaders and fields.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.run :: rs-c9721c5ff9 :: unified-headless-wrapper-builder:uhw_kernel.lifecycle.build_failed_spawn_fields :: UNRELATED :: Other callers, loaders and fields.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.run :: rs-c9721c5ff9 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.start_forced_vetting :: UNRELATED :: Other callers, loaders and fields.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.run :: rs-c9721c5ff9 :: unified-headless-wrapper-builder:uhw_kernel.cli.vet_engine :: UNRELATED :: Other callers, loaders and fields.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.run :: rs-c9721c5ff9 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.tell_unfinished :: UNRELATED :: Other callers, loaders and fields.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.run :: rs-c9721c5ff9 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.quick_smoke_test :: UNRELATED :: Other callers, loaders and fields.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.run :: rs-c9721c5ff9 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager.__init__ :: UNRELATED :: Other callers, loaders and fields.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.run :: rs-c9721c5ff9 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.load_memory :: UNRELATED :: Other callers, loaders and fields.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.run :: rs-c9721c5ff9 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager.exists :: UNRELATED :: Other callers, loaders and fields.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.run :: rs-c9721c5ff9 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.load_context_windows :: UNRELATED :: Other callers, loaders and fields.
RULING unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.run :: DISTINCT It is one whole trial from the run directory and row to the outcome and the kept probe. :: reuse-receipt: 5c97524b0bf85f2f :: search: rs-c9721c5ff9
REUSE-OUTCOME 5c97524b0bf85f2f :: rs-c9721c5ff9 :: WROTE_NEW the run of a vetting trial :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `trial_runner.TrialRunner.take_probe`

The lookup answered `BUDGET_SPENT` and left 28 of 128 entries unchecked.

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.take_probe :: rs-b7c700b8a2 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner :: RELATED :: The class that holds the probes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.take_probe :: rs-b7c700b8a2 :: unified-headless-wrapper-builder:uhw_kernel.session.SessionCollaborators :: UNRELATED :: Unrelated take, announce and capacity steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.take_probe :: rs-b7c700b8a2 :: unified-headless-wrapper-builder:uhw_kernel.card_poster.CardPoster.begin_serving :: UNRELATED :: Unrelated take, announce and capacity steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.take_probe :: rs-b7c700b8a2 :: unified-headless-wrapper-builder:uhw_kernel.__main__.run_service :: UNRELATED :: Unrelated take, announce and capacity steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.take_probe :: rs-b7c700b8a2 :: unified-headless-wrapper-builder:uhw_kernel.capacity.check_capacity :: UNRELATED :: Unrelated take, announce and capacity steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.take_probe :: rs-b7c700b8a2 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_reread.AdmissionConfigurationReader.announce :: UNRELATED :: Unrelated take, announce and capacity steps.
RULING unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.take_probe :: DISTINCT It takes the engine's waiting probe out of the runner. :: reuse-receipt: 1ea5065a54fdf40b :: search: rs-b7c700b8a2
REUSE-OUTCOME 1ea5065a54fdf40b :: rs-b7c700b8a2 :: WROTE_NEW the taking of a pending probe :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `trial_runner.TrialRunner.wait_for_result`

The lookup answered `BUDGET_SPENT` and left 50 of 128 entries unchecked.

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.wait_for_result :: rs-1bb02c9d8a :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.play :: RELATED :: Calls it.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.wait_for_result :: rs-1bb02c9d8a :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner :: UNRELATED :: Other waits and polls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.wait_for_result :: rs-1bb02c9d8a :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.forward_stop :: UNRELATED :: Other waits and polls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.wait_for_result :: rs-1bb02c9d8a :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.GuardPool.run_call :: UNRELATED :: Other waits and polls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.wait_for_result :: rs-1bb02c9d8a :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.run :: UNRELATED :: Other waits and polls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.wait_for_result :: rs-1bb02c9d8a :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_one_trial :: UNRELATED :: Other waits and polls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.wait_for_result :: rs-1bb02c9d8a :: unified-headless-wrapper-builder:uhw_kernel.session.Session.write_next_turn :: UNRELATED :: Other waits and polls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.wait_for_result :: rs-1bb02c9d8a :: unified-headless-wrapper-builder:uhw_kernel.launch_outcome.is_unmeasured :: UNRELATED :: Other waits and polls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.wait_for_result :: rs-1bb02c9d8a :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_launch_with_files :: UNRELATED :: Other waits and polls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.wait_for_result :: rs-1bb02c9d8a :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.check_vetting :: UNRELATED :: Other waits and polls.
RULING unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.wait_for_result :: DISTINCT It polls the session until a result frame, an exit or a wait for a person. :: reuse-receipt: 82a0e523ad5876f3 :: search: rs-1bb02c9d8a
REUSE-OUTCOME 82a0e523ad5876f3 :: rs-1bb02c9d8a :: WROTE_NEW the wait for a trial's result :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```
