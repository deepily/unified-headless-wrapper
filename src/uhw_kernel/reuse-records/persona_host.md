# Reuse records of the older functions of `persona_host`

Reviewer: Rachel. Head read: `15ae6d7`. Rulings rest on the source; no capability page was read.

## `persona_host.PersonaHost.advise_undelivered`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.advise_undelivered :: rs-77d48bc63b :: unified-headless-wrapper-builder:uhw_kernel.manager_advice.advise_manager :: RELATED :: it calls these
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.advise_undelivered :: rs-77d48bc63b :: unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_undelivered_advice :: RELATED :: it calls these
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.advise_undelivered :: rs-77d48bc63b :: unified-headless-wrapper-builder:uhw_kernel.api.deliver_after_reply :: RELATED :: its caller
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.advise_undelivered :: rs-77d48bc63b :: unified-headless-wrapper-builder:uhw_kernel.session.Session.advise :: RELATED :: send other advices through the same channel from a session
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.advise_undelivered :: rs-77d48bc63b :: unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_launch :: RELATED :: send other advices through the same channel from a session
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.advise_undelivered :: rs-77d48bc63b :: unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.tell_stalled :: UNRELATED :: does not advise an undelivered message
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.advise_undelivered :: rs-77d48bc63b :: unified-headless-wrapper-builder:uhw_kernel.admission.defer_wake :: UNRELATED :: does not advise an undelivered message
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.advise_undelivered :: rs-77d48bc63b :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.write_block :: UNRELATED :: does not advise an undelivered message
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.advise_undelivered :: rs-77d48bc63b :: unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_manager_block :: UNRELATED :: does not advise an undelivered message
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.advise_undelivered :: rs-77d48bc63b :: unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_undelivered_fields :: UNRELATED :: does not advise an undelivered message
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.advise_undelivered :: rs-77d48bc63b :: unified-headless-wrapper-builder:uhw_kernel.session.SessionCollaborators :: UNRELATED :: does not advise an undelivered message
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.advise_undelivered :: rs-77d48bc63b :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.record_undelivered :: UNRELATED :: does not advise an undelivered message
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.advise_undelivered :: rs-77d48bc63b :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.deliver :: UNRELATED :: does not advise an undelivered message
RULING unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.advise_undelivered :: DISTINCT it binds the host's writers and clock to advise_manager for an undelivered message :: reuse-receipt: daf26a9a78f59012 :: search: rs-77d48bc63b
REUSE-OUTCOME daf26a9a78f59012 :: rs-77d48bc63b :: WROTE_NEW builds the advice and sends it through advise_manager :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `persona_host.PersonaHost.apply_memento_verify`

The lookup answered `BUDGET_SPENT` and left 28 of 128 entries unchecked.

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.apply_memento_verify :: rs-d621c732c0 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_on_loop :: UNRELATED :: does not apply the memento verify
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.apply_memento_verify :: rs-d621c732c0 :: unified-headless-wrapper-builder:uhw_kernel.lifecycle.plan_memento_verify :: RELATED :: plans what this applies
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.apply_memento_verify :: rs-d621c732c0 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_kernel_job_actions :: RELATED :: hands the host's run to the job table
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.apply_memento_verify :: rs-d621c732c0 :: unified-headless-wrapper-builder:uhw_kernel.lifecycle.MementoVerifyPlan :: UNRELATED :: does not apply the memento verify
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.apply_memento_verify :: rs-d621c732c0 :: unified-headless-wrapper-builder:uhw_kernel.job_table.run_on_loop :: UNRELATED :: does not apply the memento verify
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.apply_memento_verify :: rs-d621c732c0 :: unified-headless-wrapper-builder:uhw_kernel.lifecycle.find_due_mementos :: UNRELATED :: does not apply the memento verify
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.apply_memento_verify :: rs-d621c732c0 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost :: UNRELATED :: does not apply the memento verify
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.apply_memento_verify :: rs-d621c732c0 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not apply the memento verify
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.apply_memento_verify :: rs-d621c732c0 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.sample_memory :: UNRELATED :: does not apply the memento verify
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.apply_memento_verify :: rs-d621c732c0 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.serve_kernel :: UNRELATED :: does not apply the memento verify
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.apply_memento_verify :: rs-d621c732c0 :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_sweep :: UNRELATED :: does not apply the memento verify
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.apply_memento_verify :: rs-d621c732c0 :: unified-headless-wrapper-builder:uhw_kernel.job_table.build_log_sweep_actions :: UNRELATED :: does not apply the memento verify
RULING unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.apply_memento_verify :: DISTINCT it applies one memento verify plan, rows then blocks then cards, which no other function does :: reuse-receipt: 2f30a584f403da65 :: search: rs-d621c732c0
REUSE-OUTCOME 2f30a584f403da65 :: rs-d621c732c0 :: WROTE_NEW writes the changes and sends the due and overdue notices :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `persona_host.PersonaHost.begin_adopted_kill_watch`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.begin_adopted_kill_watch :: rs-1745cf13dc :: unified-headless-wrapper-builder:uhw_kernel.memory_kill_watch.get_seeded_kill_count :: RELATED :: it calls these
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.begin_adopted_kill_watch :: rs-1745cf13dc :: unified-headless-wrapper-builder:uhw_kernel.memory_kill_watch.watch_kill_count :: UNRELATED :: does not begin an adopted engine's kill watch
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.begin_adopted_kill_watch :: rs-1745cf13dc :: unified-headless-wrapper-builder:uhw_kernel.memory_kill_watch.KillCount :: UNRELATED :: does not begin an adopted engine's kill watch
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.begin_adopted_kill_watch :: rs-1745cf13dc :: unified-headless-wrapper-builder:uhw_kernel.memory_kill_watch.read_counter :: UNRELATED :: does not begin an adopted engine's kill watch
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.begin_adopted_kill_watch :: rs-1745cf13dc :: unified-headless-wrapper-builder:uhw_kernel.persona_host.LaunchKills :: UNRELATED :: does not begin an adopted engine's kill watch
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.begin_adopted_kill_watch :: rs-1745cf13dc :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.begin_kill_watch :: RELATED :: the watch it begins
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.begin_adopted_kill_watch :: rs-1745cf13dc :: unified-headless-wrapper-builder:uhw_kernel.memory_kill_watch.KillCount.find_new_kills :: UNRELATED :: does not begin an adopted engine's kill watch
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.begin_adopted_kill_watch :: rs-1745cf13dc :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.record_process :: RELATED :: does the setup for a newly launched process
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.begin_adopted_kill_watch :: rs-1745cf13dc :: unified-headless-wrapper-builder:uhw_kernel.memory_kill_watch.read_oom_kill_count :: RELATED :: it calls these
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.begin_adopted_kill_watch :: rs-1745cf13dc :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_launch_kills :: UNRELATED :: does not begin an adopted engine's kill watch
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.begin_adopted_kill_watch :: rs-1745cf13dc :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not begin an adopted engine's kill watch
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.begin_adopted_kill_watch :: rs-1745cf13dc :: unified-headless-wrapper-builder:uhw_kernel.admission.admit :: UNRELATED :: does not begin an adopted engine's kill watch
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.begin_adopted_kill_watch :: rs-1745cf13dc :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_capacity :: UNRELATED :: does not begin an adopted engine's kill watch
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.begin_adopted_kill_watch :: rs-1745cf13dc :: unified-headless-wrapper-builder:uhw_kernel.registry.Registry.admit_spawn :: UNRELATED :: does not begin an adopted engine's kill watch
RULING unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.begin_adopted_kill_watch :: DISTINCT it starts an adopted engine's kill watch from the file's count, which begin_kill_watch alone does not seed :: reuse-receipt: de8254140b85b65d :: search: rs-1745cf13dc
REUSE-OUTCOME de8254140b85b65d :: rs-1745cf13dc :: WROTE_NEW reads the count, seeds it and begins the watch :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `persona_host.PersonaHost.build_box`

`fetch_similar` refused to send this definition (`EXCLUDED_SENSITIVE_CONTENT`), so there is no receipt; the search is keyed on the entry.

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_box :: rs-9cdd82c803 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.__init__ :: UNRELATED :: does not build a launch's box function
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_box :: rs-9cdd82c803 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_session :: RELATED :: its caller
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_box :: rs-9cdd82c803 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.serve_kernel :: UNRELATED :: does not build a launch's box function
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_box :: rs-9cdd82c803 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_gate_wiring :: UNRELATED :: does not build a launch's box function
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_box :: rs-9cdd82c803 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not build a launch's box function
RULING unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_box :: DISTINCT it builds the launch's boxing function from the settings and the row, which no candidate does :: reuse-receipt: excluded :: search: rs-9cdd82c803
REUSE-OUTCOME excluded :: rs-9cdd82c803 :: WROTE_NEW returns a function that boxes a line, or None :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `persona_host.PersonaHost.build_frame_saver`

The lookup answered `BUDGET_SPENT` and left 28 of 128 entries unchecked.

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_frame_saver :: rs-51ac236618 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_trial_collaborators :: RELATED :: wires it into a trial's collaborators
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_frame_saver :: rs-51ac236618 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.handle_frame :: RELATED :: persists a frame to the session's own record
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_frame_saver :: rs-51ac236618 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_persona_directory :: UNRELATED :: does not build a trial's frame saver
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_frame_saver :: rs-51ac236618 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.__init__ :: UNRELATED :: does not build a trial's frame saver
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_frame_saver :: rs-51ac236618 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_box :: UNRELATED :: does not build a trial's frame saver
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_frame_saver :: rs-51ac236618 :: unified-headless-wrapper-builder:uhw_kernel.api.KernelServices :: UNRELATED :: does not build a trial's frame saver
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_frame_saver :: rs-51ac236618 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_one_trial :: UNRELATED :: does not build a trial's frame saver
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_frame_saver :: rs-51ac236618 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.prepare_service :: UNRELATED :: does not build a trial's frame saver
RULING unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_frame_saver :: DISTINCT it returns the appender of a trial engine's frames to its run file, which no other function does :: reuse-receipt: 7cfcce6b320d3f25 :: search: rs-51ac236618
REUSE-OUTCOME 7cfcce6b320d3f25 :: rs-51ac236618 :: WROTE_NEW appends each line whole with a newline :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `persona_host.PersonaHost.build_trial_collaborators`

The lookup answered `BUDGET_SPENT` and left 50 of 128 entries unchecked.

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_trial_collaborators :: rs-fb7f10d00a :: unified-headless-wrapper-builder:uhw_kernel.registry.Registry.build_row_writer :: RELATED :: builds the row writer a real session uses
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_trial_collaborators :: rs-fb7f10d00a :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.must_record_at_start :: UNRELATED :: does not build a trial's collaborators
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_trial_collaborators :: rs-fb7f10d00a :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner :: RELATED :: run the trial that uses them
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_trial_collaborators :: rs-fb7f10d00a :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.run :: RELATED :: run the trial that uses them
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_trial_collaborators :: rs-fb7f10d00a :: unified-headless-wrapper-builder:uhw_kernel.session.Session.check_hook :: UNRELATED :: does not build a trial's collaborators
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_trial_collaborators :: rs-fb7f10d00a :: unified-headless-wrapper-builder:uhw_kernel.session.SessionCollaborators :: RELATED :: the type it builds
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_trial_collaborators :: rs-fb7f10d00a :: unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSocket.__init__ :: UNRELATED :: does not build a trial's collaborators
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_trial_collaborators :: rs-fb7f10d00a :: unified-headless-wrapper-builder:uhw_kernel.session.Session.launch :: UNRELATED :: does not build a trial's collaborators
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_trial_collaborators :: rs-fb7f10d00a :: unified-headless-wrapper-builder:uhw_kernel.session.Session.write_next_turn :: UNRELATED :: does not build a trial's collaborators
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_trial_collaborators :: rs-fb7f10d00a :: unified-headless-wrapper-builder:uhw_kernel.session.Session.handle_exit :: UNRELATED :: does not build a trial's collaborators
RULING unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_trial_collaborators :: DISTINCT it assembles a trial session's collaborators with stand-ins where a trial must not act, which no other function does :: reuse-receipt: 6475ddfe9fff3f20 :: search: rs-fb7f10d00a
REUSE-OUTCOME 6475ddfe9fff3f20 :: rs-fb7f10d00a :: WROTE_NEW returns SessionCollaborators with silent writers and real launch parts :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `persona_host.PersonaHost.cancel_trials`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.cancel_trials :: rs-114d0125cf :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost :: UNRELATED :: does not cancel the trials
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.cancel_trials :: rs-114d0125cf :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.discard :: RELATED :: close one trial each
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.cancel_trials :: rs-114d0125cf :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.stop_every_session :: RELATED :: stops persona sessions, not trials
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.cancel_trials :: rs-114d0125cf :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.close_unfinished :: RELATED :: close one trial each
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.cancel_trials :: rs-114d0125cf :: unified-headless-wrapper-builder:uhw_kernel.rendered_places.write_whole_file :: UNRELATED :: does not cancel the trials
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.cancel_trials :: rs-114d0125cf :: unified-headless-wrapper-builder:uhw_kernel.registry.Registry.flush :: UNRELATED :: does not cancel the trials
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.cancel_trials :: rs-114d0125cf :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_one_trial :: UNRELATED :: does not cancel the trials
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.cancel_trials :: rs-114d0125cf :: unified-headless-wrapper-builder:uhw_kernel.pyramid.write_document :: UNRELATED :: does not cancel the trials
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.cancel_trials :: rs-114d0125cf :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.run :: UNRELATED :: does not cancel the trials
RULING unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.cancel_trials :: DISTINCT it cancels every trial and probe and waits for their rows to close, which no other function does :: reuse-receipt: e94abd6308db66bb :: search: rs-114d0125cf
REUSE-OUTCOME e94abd6308db66bb :: rs-114d0125cf :: WROTE_NEW cancels the tasks and discards waiting probes :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `persona_host.PersonaHost.check_vetting`

The lookup answered `BUDGET_SPENT` and left 28 of 128 entries unchecked.

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.check_vetting :: rs-20535f380e :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_one_trial :: RELATED :: it calls these
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.check_vetting :: rs-20535f380e :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_answer :: RELATED :: it calls these
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.check_vetting :: rs-20535f380e :: unified-headless-wrapper-builder:uhw_kernel.session.Session.ask_vetting :: RELATED :: asks for this judgement from a session
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.check_vetting :: rs-20535f380e :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.close_unfinished :: UNRELATED :: does not check vetting for a launch
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.check_vetting :: rs-20535f380e :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_forced_vetting :: RELATED :: forces a trial regardless of the stored verdict
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.check_vetting :: rs-20535f380e :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner :: UNRELATED :: does not check vetting for a launch
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.check_vetting :: rs-20535f380e :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.tell_unfinished :: UNRELATED :: does not check vetting for a launch
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.check_vetting :: rs-20535f380e :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.probe_and_store :: UNRELATED :: does not check vetting for a launch
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.check_vetting :: rs-20535f380e :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.start_forced_vetting :: UNRELATED :: does not check vetting for a launch
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.check_vetting :: rs-20535f380e :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.is_vetting :: UNRELATED :: does not check vetting for a launch
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.check_vetting :: rs-20535f380e :: unified-headless-wrapper-builder:uhw_kernel.restart_guard.judge_restart :: UNRELATED :: does not check vetting for a launch
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.check_vetting :: rs-20535f380e :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.run :: UNRELATED :: does not check vetting for a launch
RULING unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.check_vetting :: DISTINCT it judges one launch under an engine lock and runs at most one trial for waiters, which no other function does :: reuse-receipt: 893032b242e94dd4 :: search: rs-20535f380e
REUSE-OUTCOME 893032b242e94dd4 :: rs-20535f380e :: WROTE_NEW returns the stored answer or runs one trial :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `persona_host.PersonaHost.clear_crash_loop`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.clear_crash_loop :: rs-581126fcb4 :: unified-headless-wrapper-builder:uhw_kernel.registry.Registry.update_row :: RELATED :: it calls these
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.clear_crash_loop :: rs-581126fcb4 :: unified-headless-wrapper-builder:uhw_kernel.lifecycle.CrashGuard.clear :: RELATED :: it calls these
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.clear_crash_loop :: rs-581126fcb4 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.begin_dismissal :: RELATED :: its callers' side
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.clear_crash_loop :: rs-581126fcb4 :: unified-headless-wrapper-builder:uhw_kernel.session.Session :: UNRELATED :: does not clear a crash loop
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.clear_crash_loop :: rs-581126fcb4 :: unified-headless-wrapper-builder:uhw_kernel.registry.Registry.build_row_writer :: UNRELATED :: does not clear a crash loop
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.clear_crash_loop :: rs-581126fcb4 :: unified-headless-wrapper-builder:uhw_kernel.cli.stop_persona :: UNRELATED :: does not clear a crash loop
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.clear_crash_loop :: rs-581126fcb4 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.begin_respin :: RELATED :: its callers' side
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.clear_crash_loop :: rs-581126fcb4 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not clear a crash loop
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.clear_crash_loop :: rs-581126fcb4 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.record_crash :: RELATED :: records a crash, the reverse
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.clear_crash_loop :: rs-581126fcb4 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.deliver :: UNRELATED :: does not clear a crash loop
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.clear_crash_loop :: rs-581126fcb4 :: unified-headless-wrapper-builder:uhw_kernel.lifecycle.CrashGuard.record :: UNRELATED :: does not clear a crash loop
RULING unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.clear_crash_loop :: DISTINCT it clears both the guard's crashes and the row's loop flags, which the guard's clear alone does not :: reuse-receipt: e391c06fb105a521 :: search: rs-581126fcb4
REUSE-OUTCOME e391c06fb105a521 :: rs-581126fcb4 :: WROTE_NEW clears the guard and updates the row :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `persona_host.PersonaHost.count_sockets`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.count_sockets :: rs-f5eeb075d6 :: unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSockets :: UNRELATED :: does not count sockets through the host
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.count_sockets :: rs-f5eeb075d6 :: unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSockets.count_sockets :: RELATED :: does the counting when sockets exist
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.count_sockets :: rs-f5eeb075d6 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_sockets :: RELATED :: creates the manager
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.count_sockets :: rs-f5eeb075d6 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost :: UNRELATED :: does not count sockets through the host
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.count_sockets :: rs-f5eeb075d6 :: unified-headless-wrapper-builder:uhw_kernel.cli.call_kernel :: UNRELATED :: does not count sockets through the host
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.count_sockets :: rs-f5eeb075d6 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.send_over_socket :: UNRELATED :: does not count sockets through the host
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.count_sockets :: rs-f5eeb075d6 :: unified-headless-wrapper-builder:uhw_kernel.lupin_listener.BaseWebSocketListener.run :: UNRELATED :: does not count sockets through the host
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.count_sockets :: rs-f5eeb075d6 :: unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSocket._connect_and_listen :: UNRELATED :: does not count sockets through the host
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.count_sockets :: rs-f5eeb075d6 :: unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSocket._on_connected :: UNRELATED :: does not count sockets through the host
RULING unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.count_sockets :: DISTINCT it gives the status route zero counts while there are no sockets and otherwise passes through :: reuse-receipt: 566bd7fe17c840f5 :: search: rs-f5eeb075d6
REUSE-OUTCOME 566bd7fe17c840f5 :: rs-f5eeb075d6 :: WROTE_NEW returns the manager's counts or zeroes :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `persona_host.PersonaHost.describe_engines`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.describe_engines :: rs-0aac1a76c5 :: unified-headless-wrapper-builder:uhw_kernel.vetting.read_vetted_engines :: RELATED :: reads the file underneath
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.describe_engines :: rs-0aac1a76c5 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_vetted_data :: RELATED :: it calls these
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.describe_engines :: rs-0aac1a76c5 :: unified-headless-wrapper-builder:uhw_kernel.vetting.is_judged :: RELATED :: it calls these
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.describe_engines :: rs-0aac1a76c5 :: unified-headless-wrapper-builder:uhw_kernel.cli.list_engines :: RELATED :: print this list at the command line
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.describe_engines :: rs-0aac1a76c5 :: unified-headless-wrapper-builder:uhw_kernel.cli.format_engine :: RELATED :: print this list at the command line
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.describe_engines :: rs-0aac1a76c5 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not describe the engines
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.describe_engines :: rs-0aac1a76c5 :: unified-headless-wrapper-builder:uhw_kernel.cli.force_job :: UNRELATED :: does not describe the engines
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.describe_engines :: rs-0aac1a76c5 :: unified-headless-wrapper-builder:uhw_kernel.session_log.SessionLog.close :: UNRELATED :: does not describe the engines
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.describe_engines :: rs-0aac1a76c5 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.check_vetting :: UNRELATED :: does not describe the engines
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.describe_engines :: rs-0aac1a76c5 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_one_trial :: UNRELATED :: does not describe the engines
RULING unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.describe_engines :: DISTINCT it lists the vetted entries with verdict and running flags for the engines route, which no other function does :: reuse-receipt: 137838b0fe56e6cc :: search: rs-0aac1a76c5
REUSE-OUTCOME 137838b0fe56e6cc :: rs-0aac1a76c5 :: WROTE_NEW returns one dictionary per engine version :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `persona_host.PersonaHost.end_failed_provision`

The lookup answered `BUDGET_SPENT` and left 28 of 128 entries unchecked.

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.end_failed_provision :: rs-a7ab7bf1ae :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.fail_provision :: RELATED :: it calls these
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.end_failed_provision :: rs-a7ab7bf1ae :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.stop_session :: RELATED :: it calls these
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.end_failed_provision :: rs-a7ab7bf1ae :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.end_socket :: RELATED :: it calls these
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.end_failed_provision :: rs-a7ab7bf1ae :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.begin_dismissal :: UNRELATED :: does not end a failed provision
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.end_failed_provision :: rs-a7ab7bf1ae :: unified-headless-wrapper-builder:uhw_kernel.lifecycle.build_failed_spawn_fields :: RELATED :: builds the row fields under the last step
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.end_failed_provision :: rs-a7ab7bf1ae :: unified-headless-wrapper-builder:uhw_kernel.session.Session.decide_failed_launch :: UNRELATED :: does not end a failed provision
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.end_failed_provision :: rs-a7ab7bf1ae :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.provision :: RELATED :: its caller
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.end_failed_provision :: rs-a7ab7bf1ae :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.stop_for_kernel :: UNRELATED :: does not end a failed provision
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.end_failed_provision :: rs-a7ab7bf1ae :: unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSockets.end :: UNRELATED :: does not end a failed provision
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.end_failed_provision :: rs-a7ab7bf1ae :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.close_sockets :: UNRELATED :: does not end a failed provision
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.end_failed_provision :: rs-a7ab7bf1ae :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not end a failed provision
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.end_failed_provision :: rs-a7ab7bf1ae :: unified-headless-wrapper-builder:uhw_kernel.admission.admit :: UNRELATED :: does not end a failed provision
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.end_failed_provision :: rs-a7ab7bf1ae :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager.print_configuration :: UNRELATED :: does not end a failed provision
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.end_failed_provision :: rs-a7ab7bf1ae :: unified-headless-wrapper-builder:uhw_kernel.worktree.find_record_level :: UNRELATED :: does not end a failed provision
RULING unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.end_failed_provision :: DISTINCT it is the one failure step of a spawn and a trial, in order stop, socket, row :: reuse-receipt: 5b4c9209f156580f :: search: rs-a7ab7bf1ae
REUSE-OUTCOME 5b4c9209f156580f :: rs-a7ab7bf1ae :: WROTE_NEW awaits the three steps in order :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `persona_host.PersonaHost.find_main_checkout_of`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.find_main_checkout_of :: rs-609839a4a4 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost :: UNRELATED :: does not find a row's main checkout
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.find_main_checkout_of :: rs-609839a4a4 :: unified-headless-wrapper-builder:uhw_kernel.api.describe_row_of :: UNRELATED :: does not find a row's main checkout
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.find_main_checkout_of :: rs-609839a4a4 :: unified-headless-wrapper-builder:uhw_kernel.session.Session :: UNRELATED :: does not find a row's main checkout
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.find_main_checkout_of :: rs-609839a4a4 :: unified-headless-wrapper-builder:uhw_kernel.api.find_row :: UNRELATED :: does not find a row's main checkout
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.find_main_checkout_of :: rs-609839a4a4 :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.__init__ :: RELATED :: holds this as its finder
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.find_main_checkout_of :: rs-609839a4a4 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.__init__ :: UNRELATED :: does not find a row's main checkout
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.find_main_checkout_of :: rs-609839a4a4 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_session :: UNRELATED :: does not find a row's main checkout
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.find_main_checkout_of :: rs-609839a4a4 :: unified-headless-wrapper-builder:uhw_kernel.vetting_trial.build_run_directory :: UNRELATED :: does not find a row's main checkout
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.find_main_checkout_of :: rs-609839a4a4 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_box :: RELATED :: takes that checkout to build a box
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.find_main_checkout_of :: rs-609839a4a4 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.serve_kernel :: UNRELATED :: does not find a row's main checkout
RULING unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.find_main_checkout_of :: DISTINCT it returns the checkout a session was built with, else the project's, which no other function does :: reuse-receipt: 47f24c437244238b :: search: rs-609839a4a4
REUSE-OUTCOME 47f24c437244238b :: rs-609839a4a4 :: WROTE_NEW returns the remembered checkout or finds it :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `persona_host.PersonaHost.find_owed_reader`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.find_owed_reader :: rs-fe4b4cfc00 :: unified-headless-wrapper-builder:uhw_kernel.owed_set.read_owed_set_or_none :: RELATED :: read the set themselves
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.find_owed_reader :: rs-fe4b4cfc00 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost :: UNRELATED :: does not choose the owed reader
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.find_owed_reader :: rs-fe4b4cfc00 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_owed_rows_from_lupin :: RELATED :: the reader it may return
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.find_owed_reader :: rs-fe4b4cfc00 :: unified-headless-wrapper-builder:uhw_kernel.owed_set.read_owed_set :: RELATED :: read the set themselves
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.find_owed_reader :: rs-fe4b4cfc00 :: unified-headless-wrapper-builder:uhw_kernel.outbound_rules.resolve_documents :: UNRELATED :: does not choose the owed reader
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.find_owed_reader :: rs-fe4b4cfc00 :: unified-headless-wrapper-builder:uhw_kernel.__main__.resolve_documents_at_start :: UNRELATED :: does not choose the owed reader
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.find_owed_reader :: rs-fe4b4cfc00 :: unified-headless-wrapper-builder:uhw_kernel.manifest.check_billing :: UNRELATED :: does not choose the owed reader
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.find_owed_reader :: rs-fe4b4cfc00 :: unified-headless-wrapper-builder:uhw_kernel.control_api.create_application :: UNRELATED :: does not choose the owed reader
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.find_owed_reader :: rs-fe4b4cfc00 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_entry_points :: UNRELATED :: does not choose the owed reader
RULING unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.find_owed_reader :: DISTINCT it chooses the given owed reader, else the host's Lupin reader when a time limit exists :: reuse-receipt: cdc5565c8c37cd2f :: search: rs-fe4b4cfc00
REUSE-OUTCOME cdc5565c8c37cd2f :: rs-fe4b4cfc00 :: WROTE_NEW returns the reader or None :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `persona_host.PersonaHost.forward_stop`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.forward_stop :: rs-4cc0168e68 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.stop_for_kernel :: UNRELATED :: does not forward the stop to the pass
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.forward_stop :: rs-4cc0168e68 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.stop_session :: UNRELATED :: does not forward the stop to the pass
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.forward_stop :: rs-4cc0168e68 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_turn_end_pass :: RELATED :: the pass that waits on the wake
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.forward_stop :: rs-4cc0168e68 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.AdoptedProcess.wait :: UNRELATED :: does not forward the stop to the pass
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.forward_stop :: rs-4cc0168e68 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost :: UNRELATED :: does not forward the stop to the pass
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.forward_stop :: rs-4cc0168e68 :: unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSockets.close :: UNRELATED :: does not forward the stop to the pass
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.forward_stop :: rs-4cc0168e68 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.stop :: UNRELATED :: does not forward the stop to the pass
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.forward_stop :: rs-4cc0168e68 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.stop_every_session :: UNRELATED :: does not forward the stop to the pass
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.forward_stop :: rs-4cc0168e68 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.begin_dismissal :: UNRELATED :: does not forward the stop to the pass
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.forward_stop :: rs-4cc0168e68 :: unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.run_ticks :: UNRELATED :: does not forward the stop to the pass
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.forward_stop :: rs-4cc0168e68 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.serve_kernel :: UNRELATED :: does not forward the stop to the pass
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.forward_stop :: rs-4cc0168e68 :: unified-headless-wrapper-builder:uhw_kernel.session.SessionCollaborators :: UNRELATED :: does not forward the stop to the pass
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.forward_stop :: rs-4cc0168e68 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not forward the stop to the pass
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.forward_stop :: rs-4cc0168e68 :: unified-headless-wrapper-builder:uhw_kernel.api.start_after_reply :: UNRELATED :: does not forward the stop to the pass
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.forward_stop :: rs-4cc0168e68 :: unified-headless-wrapper-builder:uhw_kernel.builtin_tools.list_expected_tools :: UNRELATED :: does not forward the stop to the pass
RULING unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.forward_stop :: DISTINCT it sets the pass's wake event when the kernel's stop is set, which no other function does :: reuse-receipt: a887773f81a6f159 :: search: rs-4cc0168e68
REUSE-OUTCOME a887773f81a6f159 :: rs-4cc0168e68 :: WROTE_NEW waits for stop and sets pass_wake :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `persona_host.PersonaHost.free_scope_before_launch_of`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.free_scope_before_launch_of :: rs-19e4e0c714 :: unified-headless-wrapper-builder:uhw_kernel.scope_ending.free_scope_before_launch :: RELATED :: it calls this for the work
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.free_scope_before_launch_of :: rs-19e4e0c714 :: unified-headless-wrapper-builder:uhw_kernel.scope_ending.free_scope_name :: UNRELATED :: does not free a persona's scope before launch
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.free_scope_before_launch_of :: rs-19e4e0c714 :: unified-headless-wrapper-builder:uhw_kernel.scope_ending.build_end_commands :: UNRELATED :: does not free a persona's scope before launch
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.free_scope_before_launch_of :: rs-19e4e0c714 :: unified-headless-wrapper-builder:uhw_kernel.host_scope.find_host_can_scope :: UNRELATED :: does not free a persona's scope before launch
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.free_scope_before_launch_of :: rs-19e4e0c714 :: unified-headless-wrapper-builder:uhw_kernel.scope_ending.end_scopes_at_start :: UNRELATED :: does not free a persona's scope before launch
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.free_scope_before_launch_of :: rs-19e4e0c714 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.end_scopes_not_taken_back :: RELATED :: ends scopes at start, not before one launch
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.free_scope_before_launch_of :: rs-19e4e0c714 :: unified-headless-wrapper-builder:uhw_kernel.scope_ending.build_scope_ended_record :: UNRELATED :: does not free a persona's scope before launch
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.free_scope_before_launch_of :: rs-19e4e0c714 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_on_loop :: UNRELATED :: does not free a persona's scope before launch
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.free_scope_before_launch_of :: rs-19e4e0c714 :: unified-headless-wrapper-builder:uhw_kernel.session.Session :: UNRELATED :: does not free a persona's scope before launch
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.free_scope_before_launch_of :: rs-19e4e0c714 :: unified-headless-wrapper-builder:uhw_kernel.scope_ending.build_scope_name :: UNRELATED :: does not free a persona's scope before launch
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.free_scope_before_launch_of :: rs-19e4e0c714 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.launch :: UNRELATED :: does not free a persona's scope before launch
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.free_scope_before_launch_of :: rs-19e4e0c714 :: unified-headless-wrapper-builder:uhw_kernel.session.SessionCollaborators :: UNRELATED :: does not free a persona's scope before launch
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.free_scope_before_launch_of :: rs-19e4e0c714 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_launch_with_files :: UNRELATED :: does not free a persona's scope before launch
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.free_scope_before_launch_of :: rs-19e4e0c714 :: unified-headless-wrapper-builder:uhw_kernel.cli.main :: UNRELATED :: does not free a persona's scope before launch
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.free_scope_before_launch_of :: rs-19e4e0c714 :: unified-headless-wrapper-builder:uhw_kernel.launch.build_launch :: UNRELATED :: does not free a persona's scope before launch
RULING unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.free_scope_before_launch_of :: DISTINCT it frees a persona's scope off the loop before a launch and records it, on a host that makes scopes :: reuse-receipt: ec51e69619209fcf :: search: rs-19e4e0c714
REUSE-OUTCOME ec51e69619209fcf :: rs-19e4e0c714 :: WROTE_NEW runs free_scope_before_launch in a thread and writes the record :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `persona_host.PersonaHost.get_crash_guard`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_crash_guard :: rs-540b4fad19 :: unified-headless-wrapper-builder:uhw_kernel.lifecycle.CrashGuard :: RELATED :: the type
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_crash_guard :: rs-540b4fad19 :: unified-headless-wrapper-builder:uhw_kernel.__main__.RuntimeSettings.build_crash_guard :: RELATED :: builds the guard it keeps
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_crash_guard :: rs-540b4fad19 :: unified-headless-wrapper-builder:uhw_kernel.lifecycle.CrashGuard.__init__ :: UNRELATED :: does not keep the host's crash guard
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_crash_guard :: rs-540b4fad19 :: unified-headless-wrapper-builder:uhw_kernel.session.Session :: UNRELATED :: does not keep the host's crash guard
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_crash_guard :: rs-540b4fad19 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost :: UNRELATED :: does not keep the host's crash guard
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_crash_guard :: rs-540b4fad19 :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.record_undelivered :: UNRELATED :: does not keep the host's crash guard
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_crash_guard :: rs-540b4fad19 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not keep the host's crash guard
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_crash_guard :: rs-540b4fad19 :: unified-headless-wrapper-builder:uhw_kernel.__main__.map_runtime_settings :: UNRELATED :: does not keep the host's crash guard
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_crash_guard :: rs-540b4fad19 :: unified-headless-wrapper-builder:uhw_kernel.__main__.run_start_checks :: UNRELATED :: does not keep the host's crash guard
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_crash_guard :: rs-540b4fad19 :: unified-headless-wrapper-builder:uhw_kernel.engine_account_host.apply_overage_setting :: UNRELATED :: does not keep the host's crash guard
RULING unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_crash_guard :: DISTINCT it keeps the one guard, built on first use from the runtime settings :: reuse-receipt: 5c7d6e2560aab79f :: search: rs-540b4fad19
REUSE-OUTCOME 5c7d6e2560aab79f :: rs-540b4fad19 :: WROTE_NEW returns the same CrashGuard each time :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `persona_host.PersonaHost.get_manifest`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_manifest :: rs-b4d024fcf5 :: unified-headless-wrapper-builder:uhw_kernel.manifest.load_manifest :: RELATED :: it calls this to load
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_manifest :: rs-b4d024fcf5 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.wake_session :: UNRELATED :: does not keep a persona's manifest
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_manifest :: rs-b4d024fcf5 :: unified-headless-wrapper-builder:uhw_kernel.file_reading.read_json_object :: UNRELATED :: does not keep a persona's manifest
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_manifest :: rs-b4d024fcf5 :: unified-headless-wrapper-builder:uhw_kernel.rendered_places.read_plain_text :: UNRELATED :: does not keep a persona's manifest
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_manifest :: rs-b4d024fcf5 :: unified-headless-wrapper-builder:uhw_kernel.file_reading.read_text_file :: UNRELATED :: does not keep a persona's manifest
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_manifest :: rs-b4d024fcf5 :: unified-headless-wrapper-builder:uhw_kernel.manifest.Manifest :: UNRELATED :: does not keep a persona's manifest
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_manifest :: rs-b4d024fcf5 :: unified-headless-wrapper-builder:uhw_kernel.manifest.fill_template :: UNRELATED :: does not keep a persona's manifest
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_manifest :: rs-b4d024fcf5 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.provision :: UNRELATED :: does not keep a persona's manifest
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_manifest :: rs-b4d024fcf5 :: unified-headless-wrapper-builder:uhw_kernel.manifest.get_persona_directory :: RELATED :: gives the directory it loads from
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_manifest :: rs-b4d024fcf5 :: unified-headless-wrapper-builder:uhw_kernel.manifest.parse_manifest :: UNRELATED :: does not keep a persona's manifest
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_manifest :: rs-b4d024fcf5 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_session :: UNRELATED :: does not keep a persona's manifest
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_manifest :: rs-b4d024fcf5 :: unified-headless-wrapper-builder:uhw_kernel.session.SessionCollaborators :: UNRELATED :: does not keep a persona's manifest
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_manifest :: rs-b4d024fcf5 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_box :: UNRELATED :: does not keep a persona's manifest
RULING unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_manifest :: DISTINCT it loads and caches a persona's rendered manifest, None when unreadable, which no other function does :: reuse-receipt: 71eae10b8dadc2dd :: search: rs-b4d024fcf5
REUSE-OUTCOME 71eae10b8dadc2dd :: rs-b4d024fcf5 :: WROTE_NEW returns the cached manifest :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `persona_host.PersonaHost.get_memento_verify_cadence`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_memento_verify_cadence :: rs-4fa8cb5b7f :: unified-headless-wrapper-builder:uhw_kernel.jobs.Daily :: RELATED :: the type
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_memento_verify_cadence :: rs-4fa8cb5b7f :: unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.describe_jobs :: UNRELATED :: does not give the memento verify cadence
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_memento_verify_cadence :: rs-4fa8cb5b7f :: unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.describe_jobs :: UNRELATED :: does not give the memento verify cadence
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_memento_verify_cadence :: rs-4fa8cb5b7f :: unified-headless-wrapper-builder:uhw_kernel.jobs.build_default_jobs :: RELATED :: builds the same cadence for the job table's memento job
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_memento_verify_cadence :: rs-4fa8cb5b7f :: unified-headless-wrapper-builder:uhw_kernel.jobs.Daily.describe_cadence :: UNRELATED :: does not give the memento verify cadence
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_memento_verify_cadence :: rs-4fa8cb5b7f :: unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler :: UNRELATED :: does not give the memento verify cadence
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_memento_verify_cadence :: rs-4fa8cb5b7f :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost :: UNRELATED :: does not give the memento verify cadence
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_memento_verify_cadence :: rs-4fa8cb5b7f :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager.get :: UNRELATED :: does not give the memento verify cadence
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_memento_verify_cadence :: rs-4fa8cb5b7f :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not give the memento verify cadence
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_memento_verify_cadence :: rs-4fa8cb5b7f :: unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.__init__ :: UNRELATED :: does not give the memento verify cadence
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_memento_verify_cadence :: rs-4fa8cb5b7f :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_memento_verify :: UNRELATED :: does not give the memento verify cadence
RULING unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_memento_verify_cadence :: DISTINCT it builds the daily 03:30 cadence in the application's zone, which build_default_jobs writes inside its job list :: reuse-receipt: 84955055532a608c :: search: rs-4fa8cb5b7f
REUSE-OUTCOME 84955055532a608c :: rs-4fa8cb5b7f :: WROTE_NEW returns a Daily cadence :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `persona_host.PersonaHost.get_pass_wait`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_pass_wait :: rs-e9a183385c :: unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndSettings :: UNRELATED :: does not compute the pass's wait
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_pass_wait :: rs-e9a183385c :: unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge :: UNRELATED :: does not compute the pass's wait
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_pass_wait :: rs-e9a183385c :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_turn_end_pass :: RELATED :: its caller
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_pass_wait :: rs-e9a183385c :: unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.build_turn_end_settings :: UNRELATED :: does not compute the pass's wait
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_pass_wait :: rs-e9a183385c :: unified-headless-wrapper-builder:uhw_kernel.turn_end.Hold :: UNRELATED :: does not compute the pass's wait
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_pass_wait :: rs-e9a183385c :: unified-headless-wrapper-builder:uhw_kernel.quota_keeper.QuotaKeeper.get_next_reset :: RELATED :: gives the reset time it uses
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_pass_wait :: rs-e9a183385c :: unified-headless-wrapper-builder:uhw_kernel.turn_end.TurnEndState :: UNRELATED :: does not compute the pass's wait
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_pass_wait :: rs-e9a183385c :: unified-headless-wrapper-builder:uhw_kernel.turn_end.is_hold_live :: UNRELATED :: does not compute the pass's wait
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_pass_wait :: rs-e9a183385c :: unified-headless-wrapper-builder:uhw_kernel.engine_account_host.MeterRead :: UNRELATED :: does not compute the pass's wait
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_pass_wait :: rs-e9a183385c :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_turn_end_judge :: UNRELATED :: does not compute the pass's wait
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_pass_wait :: rs-e9a183385c :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not compute the pass's wait
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_pass_wait :: rs-e9a183385c :: unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSocket._on_connected :: UNRELATED :: does not compute the pass's wait
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_pass_wait :: rs-e9a183385c :: unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSocket._connect_and_listen :: UNRELATED :: does not compute the pass's wait
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_pass_wait :: rs-e9a183385c :: unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSockets.count_sockets :: UNRELATED :: does not compute the pass's wait
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_pass_wait :: rs-e9a183385c :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager.init :: UNRELATED :: does not compute the pass's wait
RULING unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_pass_wait :: DISTINCT it computes the pass's wait from the recheck or meter interval and the next reset, which no other function does :: reuse-receipt: 5a7e3dc2bfe6dd90 :: search: rs-e9a183385c
REUSE-OUTCOME 5a7e3dc2bfe6dd90 :: rs-e9a183385c :: WROTE_NEW returns the seconds to wait :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `persona_host.PersonaHost.get_quota_keeper`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_quota_keeper :: rs-dd70e2b581 :: unified-headless-wrapper-builder:uhw_kernel.engine_account.EngineAccount :: UNRELATED :: does not build the host's quota keeper
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_quota_keeper :: rs-dd70e2b581 :: unified-headless-wrapper-builder:uhw_kernel.quota_keeper.QuotaKeeper.__init__ :: RELATED :: the class it constructs
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_quota_keeper :: rs-dd70e2b581 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost :: UNRELATED :: does not build the host's quota keeper
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_quota_keeper :: rs-dd70e2b581 :: unified-headless-wrapper-builder:uhw_kernel.quota_keeper.QuotaKeeper :: RELATED :: the class it constructs
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_quota_keeper :: rs-dd70e2b581 :: unified-headless-wrapper-builder:uhw_kernel.engine_account_host.AccountMonitor :: UNRELATED :: does not build the host's quota keeper
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_quota_keeper :: rs-dd70e2b581 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_quota :: RELATED :: reads limits for admission from it
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_quota_keeper :: rs-dd70e2b581 :: unified-headless-wrapper-builder:uhw_kernel.quota_keeper.QuotaKeeper.restore_blocks :: UNRELATED :: does not build the host's quota keeper
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_quota_keeper :: rs-dd70e2b581 :: unified-headless-wrapper-builder:uhw_kernel.engine_account_host.AccountMonitor.__init__ :: UNRELATED :: does not build the host's quota keeper
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_quota_keeper :: rs-dd70e2b581 :: unified-headless-wrapper-builder:uhw_kernel.quota_turn.list_waiting :: UNRELATED :: does not build the host's quota keeper
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_quota_keeper :: rs-dd70e2b581 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.__init__ :: UNRELATED :: does not build the host's quota keeper
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_quota_keeper :: rs-dd70e2b581 :: unified-headless-wrapper-builder:uhw_kernel.quota_turn.build_pool_blocked_card :: UNRELATED :: does not build the host's quota keeper
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_quota_keeper :: rs-dd70e2b581 :: unified-headless-wrapper-builder:uhw_kernel.quota_turn.group_waiting_reports :: UNRELATED :: does not build the host's quota keeper
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_quota_keeper :: rs-dd70e2b581 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_quota_pass :: UNRELATED :: does not build the host's quota keeper
RULING unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_quota_keeper :: DISTINCT it wires the one quota keeper to the host's writers on first use, which no other function does :: reuse-receipt: d0a20ef89edd1b04 :: search: rs-dd70e2b581
REUSE-OUTCOME d0a20ef89edd1b04 :: rs-dd70e2b581 :: WROTE_NEW returns the keeper or None without a monitor :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `persona_host.PersonaHost.get_turn_end_judge`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_turn_end_judge :: rs-067d3f9760 :: unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge :: RELATED :: the class it constructs
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_turn_end_judge :: rs-067d3f9760 :: unified-headless-wrapper-builder:uhw_kernel.owed_set.read_owed_set_or_none :: UNRELATED :: does not build a persona's turn-end judge
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_turn_end_judge :: rs-067d3f9760 :: unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.__init__ :: RELATED :: the class it constructs
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_turn_end_judge :: rs-067d3f9760 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_settings :: UNRELATED :: does not build a persona's turn-end judge
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_turn_end_judge :: rs-067d3f9760 :: unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndSettings :: UNRELATED :: does not build a persona's turn-end judge
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_turn_end_judge :: rs-067d3f9760 :: unified-headless-wrapper-builder:uhw_kernel.manifest.read_persona_setting :: UNRELATED :: does not build a persona's turn-end judge
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_turn_end_judge :: rs-067d3f9760 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.get_setting_in_force :: UNRELATED :: does not build a persona's turn-end judge
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_turn_end_judge :: rs-067d3f9760 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.judge_turn_end :: UNRELATED :: does not build a persona's turn-end judge
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_turn_end_judge :: rs-067d3f9760 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.find_owed_reader :: RELATED :: gives the owed reader
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_turn_end_judge :: rs-067d3f9760 :: unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.select_goal_line :: UNRELATED :: does not build a persona's turn-end judge
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_turn_end_judge :: rs-067d3f9760 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not build a persona's turn-end judge
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_turn_end_judge :: rs-067d3f9760 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.__init__ :: UNRELATED :: does not build a persona's turn-end judge
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_turn_end_judge :: rs-067d3f9760 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.check_vetting :: UNRELATED :: does not build a persona's turn-end judge
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_turn_end_judge :: rs-067d3f9760 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_one_trial :: UNRELATED :: does not build a persona's turn-end judge
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_turn_end_judge :: rs-067d3f9760 :: unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSocket._on_connected :: UNRELATED :: does not build a persona's turn-end judge
RULING unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_turn_end_judge :: DISTINCT it wires one turn-end judge per persona to the host's readers and writers, which no other function does :: reuse-receipt: 817807c5af7f718b :: search: rs-067d3f9760
REUSE-OUTCOME 817807c5af7f718b :: rs-067d3f9760 :: WROTE_NEW returns the cached judge or None :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `persona_host.PersonaHost.get_vetted_path`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_vetted_path :: rs-246e792165 :: unified-headless-wrapper-builder:uhw_kernel.vetting.find_vetted_engines_path :: RELATED :: it calls this and does the work there
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_vetted_path :: rs-246e792165 :: unified-headless-wrapper-builder:uhw_kernel.manifest.get_persona_directory :: UNRELATED :: does not give the host's vetted path
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_vetted_path :: rs-246e792165 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.get_kernel_directory :: UNRELATED :: does not give the host's vetted path
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_vetted_path :: rs-246e792165 :: unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.parse_path :: UNRELATED :: does not give the host's vetted path
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_vetted_path :: rs-246e792165 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost :: UNRELATED :: does not give the host's vetted path
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_vetted_path :: rs-246e792165 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_vetted_data :: RELATED :: reads the file at this path
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_vetted_path :: rs-246e792165 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.find_state_folder :: UNRELATED :: does not give the host's vetted path
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_vetted_path :: rs-246e792165 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_persona_directory :: UNRELATED :: does not give the host's vetted path
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_vetted_path :: rs-246e792165 :: unified-headless-wrapper-builder:uhw_kernel.lupin_connection.read_key_file_path :: UNRELATED :: does not give the host's vetted path
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_vetted_path :: rs-246e792165 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.__init__ :: UNRELATED :: does not give the host's vetted path
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_vetted_path :: rs-246e792165 :: unified-headless-wrapper-builder:uhw_kernel.vetting_trial.build_run_directory :: UNRELATED :: does not give the host's vetted path
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_vetted_path :: rs-246e792165 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.prepare_service :: UNRELATED :: does not give the host's vetted path
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_vetted_path :: rs-246e792165 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.read_evidence :: UNRELATED :: does not give the host's vetted path
RULING unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_vetted_path :: DISTINCT it is the host's binding of its home to find_vetted_engines_path :: reuse-receipt: fcc91fb6bbe56796 :: search: rs-246e792165
REUSE-OUTCOME fcc91fb6bbe56796 :: rs-246e792165 :: WROTE_NEW returns what that function gives for self.home :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```
