# Reuse records of the older functions of `persona_host`

Reviewers: Rachel (list lines up to 313), Tiffany (from line 314). Head read: `15ae6d7`. Rulings rest on the source; no capability page was read.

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

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.apply_memento_verify :: rs-2745b3f763 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_on_loop :: UNRELATED :: does not apply the memento verify
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.apply_memento_verify :: rs-2745b3f763 :: unified-headless-wrapper-builder:uhw_kernel.lifecycle.plan_memento_verify :: RELATED :: plans what this applies
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.apply_memento_verify :: rs-2745b3f763 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_kernel_job_actions :: RELATED :: hands the host's run to the job table
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.apply_memento_verify :: rs-2745b3f763 :: unified-headless-wrapper-builder:uhw_kernel.lifecycle.MementoVerifyPlan :: UNRELATED :: does not apply the memento verify
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.apply_memento_verify :: rs-2745b3f763 :: unified-headless-wrapper-builder:uhw_kernel.job_table.run_on_loop :: UNRELATED :: does not apply the memento verify
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.apply_memento_verify :: rs-2745b3f763 :: unified-headless-wrapper-builder:uhw_kernel.lifecycle.find_due_mementos :: UNRELATED :: does not apply the memento verify
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.apply_memento_verify :: rs-2745b3f763 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost :: UNRELATED :: does not apply the memento verify
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.apply_memento_verify :: rs-2745b3f763 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not apply the memento verify
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.apply_memento_verify :: rs-2745b3f763 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.sample_memory :: UNRELATED :: does not apply the memento verify
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.apply_memento_verify :: rs-2745b3f763 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.serve_kernel :: UNRELATED :: does not apply the memento verify
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.apply_memento_verify :: rs-2745b3f763 :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_sweep :: UNRELATED :: does not apply the memento verify
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.apply_memento_verify :: rs-2745b3f763 :: unified-headless-wrapper-builder:uhw_kernel.job_table.build_log_sweep_actions :: UNRELATED :: does not apply the memento verify
RULING unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.apply_memento_verify :: DISTINCT it applies one memento verify plan, rows then blocks then cards, which no other function does :: reuse-receipt: 54f3542e44d5e449 :: search: rs-2745b3f763
REUSE-OUTCOME 54f3542e44d5e449 :: rs-2745b3f763 :: WROTE_NEW writes the changes and sends the due and overdue notices :: 9da055ed-3038-441d-875a-019d134a56eb#diff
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
REUSE-OUTCOME excluded :: rs-9cdd82c803 :: WROTE_NEW unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_box returns a function that boxes a line, or None :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `persona_host.PersonaHost.build_frame_saver`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_frame_saver :: rs-bf463e8b43 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_trial_collaborators :: RELATED :: wires it into a trial's collaborators
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_frame_saver :: rs-bf463e8b43 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.handle_frame :: RELATED :: persists a frame to the session's own record
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_frame_saver :: rs-bf463e8b43 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_persona_directory :: UNRELATED :: does not build a trial's frame saver
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_frame_saver :: rs-bf463e8b43 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.keep_line :: RELATED :: Appends a kept gate line to a persona's file, not a trial's frames.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_frame_saver :: rs-bf463e8b43 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.__init__ :: UNRELATED :: does not build a trial's frame saver
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_frame_saver :: rs-bf463e8b43 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_box :: UNRELATED :: does not build a trial's frame saver
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_frame_saver :: rs-bf463e8b43 :: unified-headless-wrapper-builder:uhw_kernel.api.KernelServices :: UNRELATED :: does not build a trial's frame saver
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_frame_saver :: rs-bf463e8b43 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_one_trial :: UNRELATED :: does not build a trial's frame saver
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_frame_saver :: rs-bf463e8b43 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.prepare_service :: UNRELATED :: does not build a trial's frame saver
RULING unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_frame_saver :: DISTINCT it returns the appender of a trial engine's frames to its run file, which no other function does :: reuse-receipt: e24ac9011472fb26 :: search: rs-bf463e8b43
REUSE-OUTCOME e24ac9011472fb26 :: rs-bf463e8b43 :: WROTE_NEW appends each line whole with a newline :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `persona_host.PersonaHost.build_trial_collaborators`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_trial_collaborators :: rs-847c69f779 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_frame_saver :: RELATED :: One of the collaborators it wires.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_trial_collaborators :: rs-847c69f779 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.must_record_at_start :: UNRELATED :: does not build a trial's collaborators
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_trial_collaborators :: rs-847c69f779 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner :: RELATED :: run the trial that uses them
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_trial_collaborators :: rs-847c69f779 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.run :: RELATED :: run the trial that uses them
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_trial_collaborators :: rs-847c69f779 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.check_hook :: UNRELATED :: does not build a trial's collaborators
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_trial_collaborators :: rs-847c69f779 :: unified-headless-wrapper-builder:uhw_kernel.session.SessionCollaborators :: RELATED :: the type it builds
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_trial_collaborators :: rs-847c69f779 :: unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSocket.__init__ :: UNRELATED :: does not build a trial's collaborators
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_trial_collaborators :: rs-847c69f779 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.launch :: UNRELATED :: does not build a trial's collaborators
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_trial_collaborators :: rs-847c69f779 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.write_next_turn :: UNRELATED :: does not build a trial's collaborators
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_trial_collaborators :: rs-847c69f779 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.handle_exit :: UNRELATED :: does not build a trial's collaborators
RULING unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_trial_collaborators :: DISTINCT it assembles a trial session's collaborators with stand-ins where a trial must not act, which no other function does :: reuse-receipt: 919cf12e703d33c4 :: search: rs-847c69f779
REUSE-OUTCOME 919cf12e703d33c4 :: rs-847c69f779 :: WROTE_NEW returns SessionCollaborators with silent writers and real launch parts :: 9da055ed-3038-441d-875a-019d134a56eb#diff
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

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.check_vetting :: rs-86de0bde77 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_one_trial :: RELATED :: it calls these
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.check_vetting :: rs-86de0bde77 :: unified-headless-wrapper-builder:uhw_kernel.vetting.decide_at_launch :: RELATED :: The stored verdict rules reached through read_answer.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.check_vetting :: rs-86de0bde77 :: unified-headless-wrapper-builder:uhw_kernel.vetting.is_judged :: RELATED :: The stored verdict rules reached through read_answer.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.check_vetting :: rs-86de0bde77 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_answer :: RELATED :: it calls these
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.check_vetting :: rs-86de0bde77 :: unified-headless-wrapper-builder:uhw_kernel.vetting_trial.build_unfinished :: RELATED :: Outcome and answer types of a trial.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.check_vetting :: rs-86de0bde77 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.ask_vetting :: RELATED :: asks for this judgement from a session
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.check_vetting :: rs-86de0bde77 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.close_unfinished :: UNRELATED :: does not check vetting for a launch
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.check_vetting :: rs-86de0bde77 :: unified-headless-wrapper-builder:uhw_kernel.vetting.read_vetted_engines :: RELATED :: Reads the record reached through read_answer.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.check_vetting :: rs-86de0bde77 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.run :: RELATED :: The trial that run_one_trial reaches.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.check_vetting :: rs-86de0bde77 :: unified-headless-wrapper-builder:uhw_kernel.vetting.TrialOutcome :: RELATED :: Outcome and answer types of a trial.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.check_vetting :: rs-86de0bde77 :: unified-headless-wrapper-builder:uhw_kernel.restart_guard.judge_restart :: UNRELATED :: does not check vetting for a launch
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.check_vetting :: rs-86de0bde77 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.run :: UNRELATED :: does not check vetting for a launch
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.check_vetting :: rs-86de0bde77 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.tell_unfinished :: UNRELATED :: does not check vetting for a launch
RULING unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.check_vetting :: DISTINCT it judges one launch under an engine lock and runs at most one trial for waiters, which no other function does :: reuse-receipt: 884a8fdd9b7f6d5c :: search: rs-86de0bde77
REUSE-OUTCOME 884a8fdd9b7f6d5c :: rs-86de0bde77 :: WROTE_NEW returns the stored answer or runs one trial :: 9da055ed-3038-441d-875a-019d134a56eb#diff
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

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.end_failed_provision :: rs-d88474e2da :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.fail_provision :: RELATED :: it calls these
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.end_failed_provision :: rs-d88474e2da :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.stop_session :: RELATED :: it calls these
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.end_failed_provision :: rs-d88474e2da :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.close_unfinished :: RELATED :: Calls it for a trial with no verdict.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.end_failed_provision :: rs-d88474e2da :: unified-headless-wrapper-builder:uhw_kernel.session.Session.stop :: RELATED :: Stop a session or a trial's row without failing a spawn.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.end_failed_provision :: rs-d88474e2da :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.end_socket :: RELATED :: it calls these
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.end_failed_provision :: rs-d88474e2da :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.begin_dismissal :: UNRELATED :: does not end a failed provision
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.end_failed_provision :: rs-d88474e2da :: unified-headless-wrapper-builder:uhw_kernel.lifecycle.build_failed_spawn_fields :: RELATED :: builds the row fields under the last step
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.end_failed_provision :: rs-d88474e2da :: unified-headless-wrapper-builder:uhw_kernel.session.Session.decide_failed_launch :: UNRELATED :: does not end a failed provision
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.end_failed_provision :: rs-d88474e2da :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.discard :: RELATED :: Stop a session or a trial's row without failing a spawn.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.end_failed_provision :: rs-d88474e2da :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.provision :: RELATED :: its caller
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.end_failed_provision :: rs-d88474e2da :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not end a failed provision
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.end_failed_provision :: rs-d88474e2da :: unified-headless-wrapper-builder:uhw_kernel.admission.admit :: UNRELATED :: does not end a failed provision
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.end_failed_provision :: rs-d88474e2da :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager.print_configuration :: UNRELATED :: does not end a failed provision
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.end_failed_provision :: rs-d88474e2da :: unified-headless-wrapper-builder:uhw_kernel.worktree.find_record_level :: UNRELATED :: does not end a failed provision
RULING unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.end_failed_provision :: DISTINCT it is the one failure step of a spawn and a trial, in order stop, socket, row :: reuse-receipt: 2345e227db5d5a6d :: search: rs-d88474e2da
REUSE-OUTCOME 2345e227db5d5a6d :: rs-d88474e2da :: WROTE_NEW awaits the three steps in order :: 9da055ed-3038-441d-875a-019d134a56eb#diff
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

## `persona_host.PersonaHost.has_room_to_wake`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.has_room_to_wake :: rs-88ae0463b3 :: unified-headless-wrapper-builder:uhw_kernel.capacity.has_room_to_wake :: RELATED :: The rule itself, which this method calls with the row's process, state and a count.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.has_room_to_wake :: rs-88ae0463b3 :: unified-headless-wrapper-builder:uhw_kernel.capacity.check_capacity :: RELATED :: Gather or judge host memory for a batch rather than one row's wake.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.has_room_to_wake :: rs-88ae0463b3 :: unified-headless-wrapper-builder:uhw_kernel.control_api.decide_send_disposition :: UNRELATED :: Another step of sending, admission or turns.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.has_room_to_wake :: rs-88ae0463b3 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost :: UNRELATED :: Another step of sending, admission or turns.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.has_room_to_wake :: rs-88ae0463b3 :: unified-headless-wrapper-builder:uhw_kernel.capacity.HostConfig.budget_bytes :: UNRELATED :: Another step of sending, admission or turns.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.has_room_to_wake :: rs-88ae0463b3 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_capacity :: RELATED :: Gather or judge host memory for a batch rather than one row's wake.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.has_room_to_wake :: rs-88ae0463b3 :: unified-headless-wrapper-builder:uhw_kernel.engine_account.gate_turn :: UNRELATED :: Another step of sending, admission or turns.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.has_room_to_wake :: rs-88ae0463b3 :: unified-headless-wrapper-builder:uhw_kernel.turn_end.decide_turn_end :: UNRELATED :: Another step of sending, admission or turns.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.has_room_to_wake :: rs-88ae0463b3 :: unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.judge_turn_end :: UNRELATED :: Another step of sending, admission or turns.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.has_room_to_wake :: rs-88ae0463b3 :: unified-headless-wrapper-builder:uhw_kernel.gate_settlement.build_settle_gate :: UNRELATED :: Another step of sending, admission or turns.
RULING unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.has_room_to_wake :: DISTINCT It is the host's question about one registry row: it counts the fitting wakes from the rows, the host configuration and the memory reading and hands that to capacity.has_room_to_wake. :: reuse-receipt: dc4aa5f28778d085 :: search: rs-88ae0463b3
REUSE-OUTCOME dc4aa5f28778d085 :: rs-88ae0463b3 :: WROTE_NEW a host method that gathers the inputs and calls capacity.has_room_to_wake :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `persona_host.PersonaHost.is_vetting`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.is_vetting :: rs-a2e1b26676 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.get_setting_in_force :: UNRELATED :: Reads or loads other settings.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.is_vetting :: rs-a2e1b26676 :: unified-headless-wrapper-builder:uhw_kernel.session.SessionSettings :: UNRELATED :: Reads or loads other settings.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.is_vetting :: rs-a2e1b26676 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_settings :: UNRELATED :: Reads or loads other settings.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.is_vetting :: rs-a2e1b26676 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_setting_in_force :: UNRELATED :: Reads or loads other settings.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.is_vetting :: rs-a2e1b26676 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.is_vetting :: RELATED :: Judges one launch by the same policy value and also needs a check_vetting collaborator, which the host does not have.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.is_vetting :: rs-a2e1b26676 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.describe_engines :: UNRELATED :: Reads or loads other settings.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.is_vetting :: rs-a2e1b26676 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.ask_vetting :: UNRELATED :: Reads or loads other settings.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.is_vetting :: rs-a2e1b26676 :: unified-headless-wrapper-builder:uhw_kernel.session.Session :: UNRELATED :: Reads or loads other settings.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.is_vetting :: rs-a2e1b26676 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager.in_config :: UNRELATED :: Reads or loads other settings.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.is_vetting :: rs-a2e1b26676 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.check_vetting :: RELATED :: Judges an engine version once the policy says to vet.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.is_vetting :: rs-a2e1b26676 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_session :: UNRELATED :: Reads or loads other settings.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.is_vetting :: rs-a2e1b26676 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_reread.load_admission_settings :: UNRELATED :: Reads or loads other settings.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.is_vetting :: rs-a2e1b26676 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager.__init__ :: UNRELATED :: Reads or loads other settings.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.is_vetting :: rs-a2e1b26676 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_reread.AdmissionConfigurationReader.get_current :: UNRELATED :: Reads or loads other settings.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.is_vetting :: rs-a2e1b26676 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.load_memory :: UNRELATED :: Reads or loads other settings.
RULING unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.is_vetting :: DISTINCT It reads the policy in force at the host, from the session settings or else the runtime, and asks nothing about one launch. :: reuse-receipt: b69282c2e8868322 :: search: rs-a2e1b26676
REUSE-OUTCOME b69282c2e8868322 :: rs-a2e1b26676 :: WROTE_NEW a host predicate on the engine update policy :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `persona_host.PersonaHost.is_wakeable_for_poke`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.is_wakeable_for_poke :: rs-81bc652828 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost :: UNRELATED :: Looks up, builds or delivers; none decides whether a persona may be poked.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.is_wakeable_for_poke :: rs-81bc652828 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.send_poke :: RELATED :: Delivers the poke and has its own test of the lock and the live session.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.is_wakeable_for_poke :: rs-81bc652828 :: unified-headless-wrapper-builder:uhw_kernel.registry.Registry.get_row :: UNRELATED :: Looks up, builds or delivers; none decides whether a persona may be poked.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.is_wakeable_for_poke :: rs-81bc652828 :: unified-headless-wrapper-builder:uhw_kernel.session.Session :: UNRELATED :: Looks up, builds or delivers; none decides whether a persona may be poked.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.is_wakeable_for_poke :: rs-81bc652828 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.deliver :: UNRELATED :: Looks up, builds or delivers; none decides whether a persona may be poked.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.is_wakeable_for_poke :: rs-81bc652828 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_inbox :: UNRELATED :: Looks up, builds or delivers; none decides whether a persona may be poked.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.is_wakeable_for_poke :: rs-81bc652828 :: unified-headless-wrapper-builder:uhw_kernel.api.find_row :: UNRELATED :: Looks up, builds or delivers; none decides whether a persona may be poked.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.is_wakeable_for_poke :: rs-81bc652828 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.judge_sessionless_personas :: RELATED :: The pass that calls this predicate.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.is_wakeable_for_poke :: rs-81bc652828 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_crash_guard :: UNRELATED :: Looks up, builds or delivers; none decides whether a persona may be poked.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.is_wakeable_for_poke :: rs-81bc652828 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.is_still_idle :: RELATED :: Asks whether a live session is idle, while this predicate is for a persona with none.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.is_wakeable_for_poke :: rs-81bc652828 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_launch_with_files :: UNRELATED :: Looks up, builds or delivers; none decides whether a persona may be poked.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.is_wakeable_for_poke :: rs-81bc652828 :: unified-headless-wrapper-builder:uhw_kernel.kept_lines.build_record :: UNRELATED :: Looks up, builds or delivers; none decides whether a persona may be poked.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.is_wakeable_for_poke :: rs-81bc652828 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: Looks up, builds or delivers; none decides whether a persona may be poked.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.is_wakeable_for_poke :: rs-81bc652828 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_session :: UNRELATED :: Looks up, builds or delivers; none decides whether a persona may be poked.
RULING unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.is_wakeable_for_poke :: DISTINCT No other symbol states the three conditions of an idle row, no session and no fired crash guard. :: reuse-receipt: 33e5d37f182e9007 :: search: rs-81bc652828
REUSE-OUTCOME 33e5d37f182e9007 :: rs-81bc652828 :: WROTE_NEW the predicate the host's pass and its turn-end judge both ask :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `persona_host.PersonaHost.judge_sessionless_personas`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.judge_sessionless_personas :: rs-082f529ab3 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.is_wakeable_for_poke :: RELATED :: Callables this pass hands to each judge.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.judge_sessionless_personas :: rs-082f529ab3 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.deliver :: RELATED :: Carries the poke once it is sent.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.judge_sessionless_personas :: rs-082f529ab3 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_turn_end_pass :: RELATED :: The loop that calls this pass.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.judge_sessionless_personas :: rs-082f529ab3 :: unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.judge_turn_end :: RELATED :: The verdict this pass calls once for each row.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.judge_sessionless_personas :: rs-082f529ab3 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.write_block :: RELATED :: Sends a block to a persona and judges none.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.judge_sessionless_personas :: rs-082f529ab3 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.send_poke :: RELATED :: Callables this pass hands to each judge.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.judge_sessionless_personas :: rs-082f529ab3 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost :: UNRELATED :: Delivery, vetting or host bookkeeping.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.judge_sessionless_personas :: rs-082f529ab3 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.deliver :: UNRELATED :: Delivery, vetting or host bookkeeping.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.judge_sessionless_personas :: rs-082f529ab3 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.wake_session :: RELATED :: Wakes a persona, which a delivered poke reaches.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.judge_sessionless_personas :: rs-082f529ab3 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.judge_turn_end :: RELATED :: The same turn-end step for a persona that has a live session.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.judge_sessionless_personas :: rs-082f529ab3 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.check_vetting :: UNRELATED :: Delivery, vetting or host bookkeeping.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.judge_sessionless_personas :: rs-082f529ab3 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_one_trial :: UNRELATED :: Delivery, vetting or host bookkeeping.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.judge_sessionless_personas :: rs-082f529ab3 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.tell_unfinished :: UNRELATED :: Delivery, vetting or host bookkeeping.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.judge_sessionless_personas :: rs-082f529ab3 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.run :: UNRELATED :: Delivery, vetting or host bookkeeping.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.judge_sessionless_personas :: rs-082f529ab3 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.settle_vetting :: UNRELATED :: Delivery, vetting or host bookkeeping.
RULING unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.judge_sessionless_personas :: DISTINCT It is the host's pass over the registry rows that have no session, handing each one's judge the record, poke and still-idle callables, which nothing else does. :: reuse-receipt: 96dc9916a2f6f3a2 :: search: rs-082f529ab3
REUSE-OUTCOME 96dc9916a2f6f3a2 :: rs-082f529ab3 :: WROTE_NEW the sessionless half of the turn-end pass :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `persona_host.PersonaHost.lift_vetting_holds`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.lift_vetting_holds :: rs-c870731734 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.allow_launch :: RELATED :: Lifts one word of one session, which this pass calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.lift_vetting_holds :: rs-c870731734 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.start_lift :: RELATED :: Starts this pass in the background.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.lift_vetting_holds :: rs-c870731734 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.try_vetting_again :: RELATED :: Retries vetting for one session at a message, while this lifts every session of a passed engine.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.lift_vetting_holds :: rs-c870731734 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_wake_lock :: UNRELATED :: The lock it takes, a trial, or wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.lift_vetting_holds :: rs-c870731734 :: unified-headless-wrapper-builder:uhw_kernel.vetting.is_judged :: UNRELATED :: Tests an entry for a verdict.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.lift_vetting_holds :: rs-c870731734 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.return_held_persona :: RELATED :: Lifts an allowance or authentication hold for one persona, not the vetting words.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.lift_vetting_holds :: rs-c870731734 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.check_vetting :: UNRELATED :: The lock it takes, a trial, or wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.lift_vetting_holds :: rs-c870731734 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_one_trial :: UNRELATED :: The lock it takes, a trial, or wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.lift_vetting_holds :: rs-c870731734 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.tell_unfinished :: UNRELATED :: The lock it takes, a trial, or wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.lift_vetting_holds :: rs-c870731734 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.run :: UNRELATED :: The lock it takes, a trial, or wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.lift_vetting_holds :: rs-c870731734 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: The lock it takes, a trial, or wiring.
RULING unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.lift_vetting_holds :: DISTINCT It walks the live sessions of one engine and lifts each vetting word under the persona's wake lock, which no other symbol does. :: reuse-receipt: 83a66e209a45e1d2 :: search: rs-c870731734
REUSE-OUTCOME 83a66e209a45e1d2 :: rs-c870731734 :: WROTE_NEW the pass that releases vetting holds for a passed engine :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `persona_host.PersonaHost.probe_and_store`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.probe_and_store :: rs-c6592301f9 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_probe :: RELATED :: The caller that takes the lock and then runs this.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.probe_and_store :: rs-c6592301f9 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_one_trial :: UNRELATED :: Other probes, version reads or launch steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.probe_and_store :: rs-c6592301f9 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.probe_kernel :: UNRELATED :: Other probes, version reads or launch steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.probe_and_store :: rs-c6592301f9 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_launch_engine_version :: UNRELATED :: Other probes, version reads or launch steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.probe_and_store :: rs-c6592301f9 :: unified-headless-wrapper-builder:uhw_kernel.vetting.change_entry :: RELATED :: The writer it uses for the entry.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.probe_and_store :: rs-c6592301f9 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_forced_vetting :: UNRELATED :: Other probes, version reads or launch steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.probe_and_store :: rs-c6592301f9 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.read_engine_version :: UNRELATED :: Other probes, version reads or launch steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.probe_and_store :: rs-c6592301f9 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_vetted_version :: UNRELATED :: Other probes, version reads or launch steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.probe_and_store :: rs-c6592301f9 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.find_shim_refusal :: UNRELATED :: Other probes, version reads or launch steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.probe_and_store :: rs-c6592301f9 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_launch_kills :: UNRELATED :: Other probes, version reads or launch steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.probe_and_store :: rs-c6592301f9 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.decide_start_reason :: UNRELATED :: Other probes, version reads or launch steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.probe_and_store :: rs-c6592301f9 :: unified-headless-wrapper-builder:uhw_kernel.interrupt_exit.build_capability_notice :: RELATED :: Builds the words of the card it posts.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.probe_and_store :: rs-c6592301f9 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.read_previous_run :: UNRELATED :: Other probes, version reads or launch steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.probe_and_store :: rs-c6592301f9 :: unified-headless-wrapper-builder:uhw_kernel.rendered_places.write_whole_file :: UNRELATED :: Other probes, version reads or launch steps.
RULING unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.probe_and_store :: DISTINCT It stores the probe's answer on the version entry and then writes the record and any card, which no other symbol does in one place. :: reuse-receipt: e57f5f8bf14db95c :: search: rs-c6592301f9
REUSE-OUTCOME e57f5f8bf14db95c :: rs-c6592301f9 :: WROTE_NEW the probe, store and tell step run under the engine lock :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `persona_host.PersonaHost.queue_restarted_block`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.queue_restarted_block :: rs-41e17e5f1a :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.deliver :: UNRELATED :: Delivery, quota or start cards.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.queue_restarted_block :: rs-41e17e5f1a :: unified-headless-wrapper-builder:uhw_kernel.inbox.Inbox :: UNRELATED :: Delivery, quota or start cards.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.queue_restarted_block :: rs-41e17e5f1a :: unified-headless-wrapper-builder:uhw_kernel.lifecycle.build_kernel_block :: RELATED :: The block builder it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.queue_restarted_block :: rs-41e17e5f1a :: unified-headless-wrapper-builder:uhw_kernel.quota_turn.build_own_turn_block :: UNRELATED :: Delivery, quota or start cards.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.queue_restarted_block :: rs-41e17e5f1a :: unified-headless-wrapper-builder:uhw_kernel.session.Session :: UNRELATED :: Delivery, quota or start cards.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.queue_restarted_block :: rs-41e17e5f1a :: unified-headless-wrapper-builder:uhw_kernel.session.Session.build_kernel_message :: RELATED :: Wraps the block as a message.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.queue_restarted_block :: rs-41e17e5f1a :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.return_held_persona :: UNRELATED :: Delivery, quota or start cards.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.queue_restarted_block :: rs-41e17e5f1a :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_application_time :: UNRELATED :: Formats a time for the shim.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.queue_restarted_block :: rs-41e17e5f1a :: unified-headless-wrapper-builder:uhw_kernel.quota_keeper.QuotaKeeper.get_clock_words :: UNRELATED :: Delivery, quota or start cards.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.queue_restarted_block :: rs-41e17e5f1a :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost :: UNRELATED :: Delivery, quota or start cards.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.queue_restarted_block :: rs-41e17e5f1a :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: Delivery, quota or start cards.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.queue_restarted_block :: rs-41e17e5f1a :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.requeue_crash_block :: RELATED :: The same shape for the crash block, with another resume reason, builder and queueing call.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.queue_restarted_block :: rs-41e17e5f1a :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_memento_verify :: UNRELATED :: Delivery, quota or start cards.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.queue_restarted_block :: rs-41e17e5f1a :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_start_card :: UNRELATED :: Delivery, quota or start cards.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.queue_restarted_block :: rs-41e17e5f1a :: unified-headless-wrapper-builder:uhw_kernel.builtin_tools.compare_vetting_reply :: UNRELATED :: Delivery, quota or start cards.
RULING unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.queue_restarted_block :: DISTINCT It queues the restarted sentence for a row resumed after a kernel restart, and no other symbol builds that block. :: reuse-receipt: 1fe476c6203c2902 :: search: rs-41e17e5f1a
REUSE-OUTCOME 1fe476c6203c2902 :: rs-41e17e5f1a :: WROTE_NEW the restarted block placed first in a woken inbox :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `persona_host.PersonaHost.read_answer`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_answer :: rs-a820ac56b2 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_vetted_data :: RELATED :: Reads the file it answers from.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_answer :: rs-a820ac56b2 :: unified-headless-wrapper-builder:uhw_kernel.vetting.read_vetted_engines :: UNRELATED :: Other reads of the vetted record or of engines.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_answer :: rs-a820ac56b2 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.ask_vetting :: RELATED :: The session's side, which asks the host for a verdict.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_answer :: rs-a820ac56b2 :: unified-headless-wrapper-builder:uhw_kernel.file_reading.read_text_file :: UNRELATED :: Other reads of the vetted record or of engines.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_answer :: rs-a820ac56b2 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.describe_engines :: UNRELATED :: Other reads of the vetted record or of engines.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_answer :: rs-a820ac56b2 :: unified-headless-wrapper-builder:uhw_kernel.vetting.is_judged :: UNRELATED :: Other reads of the vetted record or of engines.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_answer :: rs-a820ac56b2 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.check_vetting :: RELATED :: Calls this before and under the engine lock and runs the trial this one never runs.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_answer :: rs-a820ac56b2 :: unified-headless-wrapper-builder:uhw_kernel.vetting.decide_at_launch :: RELATED :: The decision it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_answer :: rs-a820ac56b2 :: unified-headless-wrapper-builder:uhw_kernel.vetting.find_version_by_program_key :: UNRELATED :: Other reads of the vetted record or of engines.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_answer :: rs-a820ac56b2 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_vetted_path :: UNRELATED :: Other reads of the vetted record or of engines.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_answer :: rs-a820ac56b2 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.launch :: UNRELATED :: Other reads of the vetted record or of engines.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_answer :: rs-a820ac56b2 :: unified-headless-wrapper-builder:uhw_kernel.interrupt_exit.classify_protocol_interrupt :: UNRELATED :: Other reads of the vetted record or of engines.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_answer :: rs-a820ac56b2 :: unified-headless-wrapper-builder:uhw_kernel.session.SessionCollaborators :: UNRELATED :: Other reads of the vetted record or of engines.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_answer :: rs-a820ac56b2 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.run :: UNRELATED :: Other reads of the vetted record or of engines.
RULING unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_answer :: DISTINCT It turns the stored entry of one version into a launch answer and an unreadable file into unfinished, without running anything. :: reuse-receipt: 27af03e577bc4696 :: search: rs-a820ac56b2
REUSE-OUTCOME 27af03e577bc4696 :: rs-a820ac56b2 :: WROTE_NEW the read-only answer from the vetted record :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `persona_host.PersonaHost.read_launch_engine_version`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_launch_engine_version :: rs-08cdd3a748 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.read_engine_version :: RELATED :: The two readers it chooses between.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_launch_engine_version :: rs-08cdd3a748 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_vetted_version :: RELATED :: The two readers it chooses between.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_launch_engine_version :: rs-08cdd3a748 :: unified-headless-wrapper-builder:uhw_kernel.registry.Registry.update_row :: RELATED :: The row write it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_launch_engine_version :: rs-08cdd3a748 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.probe_and_store :: UNRELATED :: Vetting, wiring or start work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_launch_engine_version :: rs-08cdd3a748 :: unified-headless-wrapper-builder:uhw_kernel.vetting.find_version_by_program_key :: UNRELATED :: Vetting, wiring or start work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_launch_engine_version :: rs-08cdd3a748 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.ask_vetting :: UNRELATED :: Vetting, wiring or start work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_launch_engine_version :: rs-08cdd3a748 :: unified-headless-wrapper-builder:uhw_kernel.registry.Registry.build_row_writer :: UNRELATED :: Vetting, wiring or start work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_launch_engine_version :: rs-08cdd3a748 :: unified-headless-wrapper-builder:uhw_kernel.registry.PersonaRow :: UNRELATED :: Vetting, wiring or start work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_launch_engine_version :: rs-08cdd3a748 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: Vetting, wiring or start work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_launch_engine_version :: rs-08cdd3a748 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.prepare_service :: UNRELATED :: Vetting, wiring or start work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_launch_engine_version :: rs-08cdd3a748 :: unified-headless-wrapper-builder:uhw_kernel.control_api.create_application :: UNRELATED :: Vetting, wiring or start work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_launch_engine_version :: rs-08cdd3a748 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.correct_sender :: UNRELATED :: Vetting, wiring or start work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_launch_engine_version :: rs-08cdd3a748 :: unified-headless-wrapper-builder:uhw_kernel.reply_post.build_reply_query :: UNRELATED :: Vetting, wiring or start work.
RULING unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_launch_engine_version :: DISTINCT It picks the vetted or plain version read for one launch and writes a changed version on the registry row. :: reuse-receipt: 9c19be7a8f251b49 :: search: rs-08cdd3a748
REUSE-OUTCOME 9c19be7a8f251b49 :: rs-08cdd3a748 :: WROTE_NEW the per-launch version read that keeps the row current :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `persona_host.PersonaHost.read_owed_rows_from_lupin`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_owed_rows_from_lupin :: rs-22bb34b72f :: unified-headless-wrapper-builder:uhw_kernel.owed_set.read_owed_set :: UNRELATED :: Other requests, loop hand-offs or probes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_owed_rows_from_lupin :: rs-22bb34b72f :: unified-headless-wrapper-builder:uhw_kernel.owed_set.read_owed_set_or_none :: RELATED :: The blocking read it runs on a thread.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_owed_rows_from_lupin :: rs-22bb34b72f :: unified-headless-wrapper-builder:uhw_kernel.lupin_sender.send_request :: UNRELATED :: Other requests, loop hand-offs or probes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_owed_rows_from_lupin :: rs-22bb34b72f :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.find_owed_reader :: RELATED :: Chooses this method or another reader.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_owed_rows_from_lupin :: rs-22bb34b72f :: unified-headless-wrapper-builder:uhw_kernel.lupin_sender.send_request_in_thread :: RELATED :: The same thread hand-off for a single request rather than the owed set.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_owed_rows_from_lupin :: rs-22bb34b72f :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_on_loop :: UNRELATED :: Other requests, loop hand-offs or probes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_owed_rows_from_lupin :: rs-22bb34b72f :: unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSocket.ask :: UNRELATED :: Other requests, loop hand-offs or probes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_owed_rows_from_lupin :: rs-22bb34b72f :: unified-headless-wrapper-builder:uhw_kernel.owed_set.build_owed_address :: UNRELATED :: Other requests, loop hand-offs or probes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_owed_rows_from_lupin :: rs-22bb34b72f :: unified-headless-wrapper-builder:uhw_kernel.job_table.run_on_loop :: UNRELATED :: Other requests, loop hand-offs or probes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_owed_rows_from_lupin :: rs-22bb34b72f :: unified-headless-wrapper-builder:uhw_kernel.cli.call_kernel :: UNRELATED :: Other requests, loop hand-offs or probes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_owed_rows_from_lupin :: rs-22bb34b72f :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.send_over_socket :: UNRELATED :: Other requests, loop hand-offs or probes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_owed_rows_from_lupin :: rs-22bb34b72f :: unified-headless-wrapper-builder:uhw_kernel.__main__.run_start_checks :: UNRELATED :: Other requests, loop hand-offs or probes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_owed_rows_from_lupin :: rs-22bb34b72f :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.probe_kernel :: UNRELATED :: Other requests, loop hand-offs or probes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_owed_rows_from_lupin :: rs-22bb34b72f :: unified-headless-wrapper-builder:uhw_kernel.reply_post.read_answer :: UNRELATED :: Other requests, loop hand-offs or probes.
RULING unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_owed_rows_from_lupin :: DISTINCT It is the awaitable form of the owed-set read for the host, binding the connection address, key and timeout, and holds no logic of its own. :: reuse-receipt: 258d7bfb0324c23e :: search: rs-22bb34b72f
REUSE-OUTCOME 258d7bfb0324c23e :: rs-22bb34b72f :: WROTE_NEW the off-loop call of read_owed_set_or_none :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `persona_host.PersonaHost.read_quota_policy`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_quota_policy :: rs-1e33ecd605 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_settings :: UNRELATED :: Loading settings or using the policy.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_quota_policy :: rs-1e33ecd605 :: unified-headless-wrapper-builder:uhw_kernel.config.quota_settings.QuotaSettings :: RELATED :: The settings it reads.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_quota_policy :: rs-1e33ecd605 :: unified-headless-wrapper-builder:uhw_kernel.quota_keeper.QuotaKeeper :: UNRELATED :: Loading settings or using the policy.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_quota_policy :: rs-1e33ecd605 :: unified-headless-wrapper-builder:uhw_kernel.session.SessionSettings :: UNRELATED :: Loading settings or using the policy.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_quota_policy :: rs-1e33ecd605 :: unified-headless-wrapper-builder:uhw_kernel.engine_account.QuotaPolicy :: RELATED :: The value it builds.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_quota_policy :: rs-1e33ecd605 :: unified-headless-wrapper-builder:uhw_kernel.manifest.read_persona_setting :: UNRELATED :: Loading settings or using the policy.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_quota_policy :: rs-1e33ecd605 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_setting_in_force :: UNRELATED :: Loading settings or using the policy.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_quota_policy :: rs-1e33ecd605 :: unified-headless-wrapper-builder:uhw_kernel.config.engine_account_settings.AccountTimings :: UNRELATED :: Loading settings or using the policy.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_quota_policy :: rs-1e33ecd605 :: unified-headless-wrapper-builder:uhw_kernel.admission.QuotaContext :: UNRELATED :: Loading settings or using the policy.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_quota_policy :: rs-1e33ecd605 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_quota_keeper :: UNRELATED :: Loading settings or using the policy.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_quota_policy :: rs-1e33ecd605 :: unified-headless-wrapper-builder:uhw_kernel.config.engine_account_settings.load_pool_names :: UNRELATED :: Loading settings or using the policy.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_quota_policy :: rs-1e33ecd605 :: unified-headless-wrapper-builder:uhw_kernel.deferred_wake.build_manager_sentence :: UNRELATED :: Loading settings or using the policy.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_quota_policy :: rs-1e33ecd605 :: unified-headless-wrapper-builder:uhw_kernel.control_api.decide_send_disposition :: UNRELATED :: Loading settings or using the policy.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_quota_policy :: rs-1e33ecd605 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_reread.load_admission_settings :: UNRELATED :: Loading settings or using the policy.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_quota_policy :: rs-1e33ecd605 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager.__init__ :: UNRELATED :: Loading settings or using the policy.
RULING unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_quota_policy :: DISTINCT It maps the quota settings and the meter age onto a QuotaPolicy, and no other symbol builds that value from them. :: reuse-receipt: b13d1b3c29ff379d :: search: rs-1e33ecd605
REUSE-OUTCOME b13d1b3c29ff379d :: rs-1e33ecd605 :: WROTE_NEW the policy built from the settings that last passed :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `persona_host.PersonaHost.read_rider`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_rider :: rs-36213bb99e :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_manifest :: UNRELATED :: Manifest and registry reads that know nothing of the rider.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_rider :: rs-36213bb99e :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_setting_in_force :: RELATED :: The setting read it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_rider :: rs-36213bb99e :: unified-headless-wrapper-builder:uhw_kernel.manifest.read_persona_setting :: UNRELATED :: Manifest and registry reads that know nothing of the rider.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_rider :: rs-36213bb99e :: unified-headless-wrapper-builder:uhw_kernel.registry.Registry.get_row :: UNRELATED :: Manifest and registry reads that know nothing of the rider.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_rider :: rs-36213bb99e :: unified-headless-wrapper-builder:uhw_kernel.inbox.Inbox :: UNRELATED :: Manifest and registry reads that know nothing of the rider.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_rider :: rs-36213bb99e :: unified-headless-wrapper-builder:uhw_kernel.api.find_row :: UNRELATED :: Manifest and registry reads that know nothing of the rider.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_rider :: rs-36213bb99e :: unified-headless-wrapper-builder:uhw_kernel.registry.PersonaRow :: UNRELATED :: Manifest and registry reads that know nothing of the rider.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_rider :: rs-36213bb99e :: unified-headless-wrapper-builder:uhw_kernel.manifest.find_manifest_value :: UNRELATED :: Manifest and registry reads that know nothing of the rider.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_rider :: rs-36213bb99e :: unified-headless-wrapper-builder:uhw_kernel.manifest.Manifest :: UNRELATED :: Manifest and registry reads that know nothing of the rider.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_rider :: rs-36213bb99e :: unified-headless-wrapper-builder:uhw_kernel.session.SessionCollaborators :: UNRELATED :: Manifest and registry reads that know nothing of the rider.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_rider :: rs-36213bb99e :: unified-headless-wrapper-builder:uhw_kernel.manifest.validate_manifest :: UNRELATED :: Manifest and registry reads that know nothing of the rider.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_rider :: rs-36213bb99e :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.resolve_requests :: UNRELATED :: Manifest and registry reads that know nothing of the rider.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_rider :: rs-36213bb99e :: unified-headless-wrapper-builder:uhw_kernel.manifest.fill_template :: UNRELATED :: Manifest and registry reads that know nothing of the rider.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_rider :: rs-36213bb99e :: unified-headless-wrapper-builder:uhw_kernel.manifest.parse_manifest :: UNRELATED :: Manifest and registry reads that know nothing of the rider.
RULING unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_rider :: DISTINCT It applies the meaning of inbox.rider, where false turns the manifest's rider off and true keeps it. :: reuse-receipt: 2458485b659a4b19 :: search: rs-36213bb99e
REUSE-OUTCOME 2458485b659a4b19 :: rs-36213bb99e :: WROTE_NEW the rider in force for one persona :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `persona_host.PersonaHost.read_setting_in_force`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_setting_in_force :: rs-70aae70d10 :: unified-headless-wrapper-builder:uhw_kernel.manifest.read_persona_setting :: RELATED :: The rule it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_setting_in_force :: rs-70aae70d10 :: unified-headless-wrapper-builder:uhw_kernel.api.find_row :: UNRELATED :: Manifest, row or configuration reads.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_setting_in_force :: rs-70aae70d10 :: unified-headless-wrapper-builder:uhw_kernel.registry.Registry.get_row :: UNRELATED :: Manifest, row or configuration reads.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_setting_in_force :: rs-70aae70d10 :: unified-headless-wrapper-builder:uhw_kernel.manifest.find_manifest_value :: UNRELATED :: Manifest, row or configuration reads.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_setting_in_force :: rs-70aae70d10 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_reread.AdmissionConfigurationReader._read_pairs :: UNRELATED :: Manifest, row or configuration reads.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_setting_in_force :: rs-70aae70d10 :: unified-headless-wrapper-builder:uhw_kernel.registry.PersonaRow :: UNRELATED :: Manifest, row or configuration reads.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_setting_in_force :: rs-70aae70d10 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_manifest :: UNRELATED :: Manifest, row or configuration reads.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_setting_in_force :: rs-70aae70d10 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_settings :: UNRELATED :: Manifest, row or configuration reads.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_setting_in_force :: rs-70aae70d10 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.get_setting_in_force :: RELATED :: The session's wrapper, which reaches this through an injected callable.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_setting_in_force :: rs-70aae70d10 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager.__init__ :: UNRELATED :: Manifest, row or configuration reads.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_setting_in_force :: rs-70aae70d10 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_reread.AdmissionConfigurationReader.get_current :: UNRELATED :: Manifest, row or configuration reads.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_setting_in_force :: rs-70aae70d10 :: unified-headless-wrapper-builder:uhw_kernel.lupin_root.read_launch_words :: UNRELATED :: Manifest, row or configuration reads.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_setting_in_force :: rs-70aae70d10 :: unified-headless-wrapper-builder:uhw_kernel.__main__.run_start_checks :: UNRELATED :: Manifest, row or configuration reads.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_setting_in_force :: rs-70aae70d10 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager.init :: UNRELATED :: Manifest, row or configuration reads.
RULING unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_setting_in_force :: DISTINCT It binds the registry row and the manifest's fields to read_persona_setting for a caller that has only a persona id. :: reuse-receipt: 22f93c5eca46b98c :: search: rs-70aae70d10
REUSE-OUTCOME 22f93c5eca46b98c :: rs-70aae70d10 :: WROTE_NEW the host's read of one setting in force :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `persona_host.PersonaHost.read_vetted_data`

Repeated by the author (Tiberius) after the tidy of the repeated functions, worktree on `361b134`. Rulings rest on the source.

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_vetted_data :: rs-a1c867251d :: unified-headless-wrapper-builder:uhw_kernel.file_reading.read_json_object :: RELATED :: it calls this; that raises on damage and tells nobody
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_vetted_data :: rs-a1c867251d :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_reread.get_file_identity :: UNRELATED :: does not read the vetted file and tell of damage
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_vetted_data :: rs-a1c867251d :: unified-headless-wrapper-builder:uhw_kernel.file_reading.read_text_file :: UNRELATED :: does not read the vetted file and tell of damage
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_vetted_data :: rs-a1c867251d :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_vetted_path :: RELATED :: a part it uses
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_vetted_data :: rs-a1c867251d :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_answer :: RELATED :: reads a version's answer from this
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_vetted_data :: rs-a1c867251d :: unified-headless-wrapper-builder:uhw_kernel.vetting.find_vetted_engines_path :: UNRELATED :: does not read the vetted file and tell of damage
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_vetted_data :: rs-a1c867251d :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.describe_engines :: UNRELATED :: does not read the vetted file and tell of damage
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_vetted_data :: rs-a1c867251d :: unified-headless-wrapper-builder:uhw_kernel.file_reading.read_plain_text :: UNRELATED :: does not read the vetted file and tell of damage
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_vetted_data :: rs-a1c867251d :: unified-headless-wrapper-builder:uhw_kernel.memento_files.read_memento_file :: UNRELATED :: does not read the vetted file and tell of damage
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_vetted_data :: rs-a1c867251d :: unified-headless-wrapper-builder:uhw_kernel.rendered_places.read_plain_text :: UNRELATED :: does not read the vetted file and tell of damage
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_vetted_data :: rs-a1c867251d :: unified-headless-wrapper-builder:uhw_kernel.gate_settlement.build_settle_gate :: UNRELATED :: does not read the vetted file and tell of damage
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_vetted_data :: rs-a1c867251d :: unified-headless-wrapper-builder:uhw_kernel.vetting.change_entry :: UNRELATED :: does not read the vetted file and tell of damage
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_vetted_data :: rs-a1c867251d :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.__init__ :: UNRELATED :: does not read the vetted file and tell of damage
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_vetted_data :: rs-a1c867251d :: unified-headless-wrapper-builder:uhw_kernel.vetting.read_program_key :: UNRELATED :: does not read the vetted file and tell of damage
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_vetted_data :: rs-a1c867251d :: unified-headless-wrapper-builder:uhw_kernel.reply_post.build_reply_query :: UNRELATED :: does not read the vetted file and tell of damage
RULING unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_vetted_data :: DISTINCT it reads the vetted-versions file for the host and posts one card for each damaged state of it :: reuse-receipt: 6a1e2020c603e01c :: search: rs-a1c867251d
REUSE-OUTCOME 6a1e2020c603e01c :: rs-a1c867251d :: WROTE_NEW reads with read_json_object and keeps its own card :: 52f760d1-d23f-488c-adfb-fad4efe30895#diff
```

## `persona_host.PersonaHost.read_vetted_version`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_vetted_version :: rs-6cbe897286 :: unified-headless-wrapper-builder:uhw_kernel.vetting.find_version_by_program_key :: RELATED :: Helpers for the program key that it uses.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_vetted_version :: rs-6cbe897286 :: unified-headless-wrapper-builder:uhw_kernel.vetting.rewrite_program_key :: RELATED :: Helpers for the program key that it uses.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_vetted_version :: rs-6cbe897286 :: unified-headless-wrapper-builder:uhw_kernel.vetting.read_vetted_engines :: UNRELATED :: Vetting judgement or unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_vetted_version :: rs-6cbe897286 :: unified-headless-wrapper-builder:uhw_kernel.vetting.is_judged :: UNRELATED :: Vetting judgement or unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_vetted_version :: rs-6cbe897286 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.check_vetting :: UNRELATED :: Vetting judgement or unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_vetted_version :: rs-6cbe897286 :: unified-headless-wrapper-builder:uhw_kernel.vetting.change_entry :: UNRELATED :: Vetting judgement or unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_vetted_version :: rs-6cbe897286 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_vetted_data :: RELATED :: Reads the record it searches.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_vetted_version :: rs-6cbe897286 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.ask_vetting :: UNRELATED :: Vetting judgement or unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_vetted_version :: rs-6cbe897286 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_answer :: UNRELATED :: Vetting judgement or unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_vetted_version :: rs-6cbe897286 :: unified-headless-wrapper-builder:uhw_kernel.vetting.build_program_key :: RELATED :: Helpers for the program key that it uses.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_vetted_version :: rs-6cbe897286 :: unified-headless-wrapper-builder:uhw_kernel.engine_account_host.apply_overage_setting :: UNRELATED :: Vetting judgement or unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_vetted_version :: rs-6cbe897286 :: unified-headless-wrapper-builder:uhw_kernel.inbox.Ledger.acknowledge :: UNRELATED :: Vetting judgement or unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_vetted_version :: rs-6cbe897286 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_session :: UNRELATED :: Vetting judgement or unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_vetted_version :: rs-6cbe897286 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.evaluate_memory_lines :: UNRELATED :: Vetting judgement or unrelated steps.
RULING unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_vetted_version :: DISTINCT It answers the engine version from a memo or a judged entry keyed on the program file and runs the binary only when neither holds. :: reuse-receipt: 3fef4eac099f8943 :: search: rs-6cbe897286
REUSE-OUTCOME 3fef4eac099f8943 :: rs-6cbe897286 :: WROTE_NEW the version read that avoids a process under vet :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `persona_host.PersonaHost.record_crash`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.record_crash :: rs-e70dc0c4d9 :: unified-headless-wrapper-builder:uhw_kernel.lifecycle.CrashGuard.record :: RELATED :: The counting rule it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.record_crash :: rs-e70dc0c4d9 :: unified-headless-wrapper-builder:uhw_kernel.lifecycle.CrashGuard :: UNRELATED :: Other advice, schedule or admission steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.record_crash :: rs-e70dc0c4d9 :: unified-headless-wrapper-builder:uhw_kernel.__main__.RuntimeSettings.build_crash_guard :: UNRELATED :: Other advice, schedule or admission steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.record_crash :: rs-e70dc0c4d9 :: unified-headless-wrapper-builder:uhw_kernel.manager_advice.advise_manager :: UNRELATED :: Other advice, schedule or admission steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.record_crash :: rs-e70dc0c4d9 :: unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_crash_loop_advice :: RELATED :: The words of the advice it sends.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.record_crash :: rs-e70dc0c4d9 :: unified-headless-wrapper-builder:uhw_kernel.registry.Registry.update_row :: UNRELATED :: Other advice, schedule or admission steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.record_crash :: rs-e70dc0c4d9 :: unified-headless-wrapper-builder:uhw_kernel.session.Session :: UNRELATED :: Other advice, schedule or admission steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.record_crash :: rs-e70dc0c4d9 :: unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_crash_advice :: UNRELATED :: Other advice, schedule or admission steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.record_crash :: rs-e70dc0c4d9 :: unified-headless-wrapper-builder:uhw_kernel.lifecycle.CrashGuard.__init__ :: UNRELATED :: Other advice, schedule or admission steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.record_crash :: rs-e70dc0c4d9 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_crash_guard :: RELATED :: Supplies the guard.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.record_crash :: rs-e70dc0c4d9 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: Other advice, schedule or admission steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.record_crash :: rs-e70dc0c4d9 :: unified-headless-wrapper-builder:uhw_kernel.jobs.Daily.find_next_after :: UNRELATED :: Other advice, schedule or admission steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.record_crash :: rs-e70dc0c4d9 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.apply_memento_verify :: UNRELATED :: Other advice, schedule or admission steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.record_crash :: rs-e70dc0c4d9 :: unified-headless-wrapper-builder:uhw_kernel.registry.Registry.admit_spawn :: UNRELATED :: Other advice, schedule or admission steps.
RULING unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.record_crash :: DISTINCT It joins the crash guard's answer to the row's counts, the manager's advice and the loop record. :: reuse-receipt: 40b268914570e40a :: search: rs-e70dc0c4d9
REUSE-OUTCOME 40b268914570e40a :: rs-e70dc0c4d9 :: WROTE_NEW the host's handling of one crash in a turn :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `persona_host.PersonaHost.refuse_broken_shim`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.refuse_broken_shim :: rs-47ff1754ed :: unified-headless-wrapper-builder:uhw_kernel.persona_host.find_shim_refusal :: RELATED :: The finder it calls twice.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.refuse_broken_shim :: rs-47ff1754ed :: unified-headless-wrapper-builder:uhw_kernel.session.Session.check_hook :: RELATED :: The session's own check of the hook at launch.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.refuse_broken_shim :: rs-47ff1754ed :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.is_self_test_answer :: UNRELATED :: The shim's own run, or wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.refuse_broken_shim :: rs-47ff1754ed :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.send_over_socket :: UNRELATED :: The shim's own run, or wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.refuse_broken_shim :: rs-47ff1754ed :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.run :: UNRELATED :: The shim's own run, or wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.refuse_broken_shim :: rs-47ff1754ed :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_box :: UNRELATED :: The shim's own run, or wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.refuse_broken_shim :: rs-47ff1754ed :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: The shim's own run, or wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.refuse_broken_shim :: rs-47ff1754ed :: unified-headless-wrapper-builder:uhw_kernel.job_table.run_on_loop :: UNRELATED :: The shim's own run, or wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.refuse_broken_shim :: rs-47ff1754ed :: unified-headless-wrapper-builder:uhw_kernel.__main__.load_trust_gate :: UNRELATED :: The shim's own run, or wiring.
RULING unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.refuse_broken_shim :: DISTINCT It runs the shim finder bare and then inside the box and raises the launch refusal, which no other symbol does. :: reuse-receipt: 7761bee45d40c1fa :: search: rs-47ff1754ed
REUSE-OUTCOME 7761bee45d40c1fa :: rs-47ff1754ed :: WROTE_NEW the refusal of a launch with a broken shim :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `persona_host.PersonaHost.release_waiting_respin`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.release_waiting_respin :: rs-64eba69920 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.begin_respin :: RELATED :: The re-spin it starts.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.release_waiting_respin :: rs-64eba69920 :: unified-headless-wrapper-builder:uhw_kernel.cli.respin_persona :: UNRELATED :: Session, command line or advice steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.release_waiting_respin :: rs-64eba69920 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.start_for_queue :: UNRELATED :: Session, command line or advice steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.release_waiting_respin :: rs-64eba69920 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.write_queued :: UNRELATED :: Session, command line or advice steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.release_waiting_respin :: rs-64eba69920 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.is_still_idle :: UNRELATED :: Session, command line or advice steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.release_waiting_respin :: rs-64eba69920 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.release_hold :: UNRELATED :: Session, command line or advice steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.release_waiting_respin :: rs-64eba69920 :: unified-headless-wrapper-builder:uhw_kernel.api.start_after_reply :: RELATED :: The same tracked-task start, over the API's own task set.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.release_waiting_respin :: rs-64eba69920 :: unified-headless-wrapper-builder:uhw_kernel.control_api.decide_send_disposition :: UNRELATED :: Session, command line or advice steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.release_waiting_respin :: rs-64eba69920 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: Session, command line or advice steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.release_waiting_respin :: rs-64eba69920 :: unified-headless-wrapper-builder:uhw_kernel.manager_advice.advise_manager :: UNRELATED :: Session, command line or advice steps.
RULING unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.release_waiting_respin :: DISTINCT It takes the waiting trigger of one persona and starts begin_respin for it with the queue carried, which no other symbol does. :: reuse-receipt: 1871d75358b7583a :: search: rs-64eba69920
REUSE-OUTCOME 1871d75358b7583a :: rs-64eba69920 :: WROTE_NEW the start of a re-spin that waited for the turn to end :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `persona_host.PersonaHost.requeue_crash_block`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.requeue_crash_block :: rs-3959996a47 :: unified-headless-wrapper-builder:uhw_kernel.lifecycle.build_crash_block :: RELATED :: The block builder it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.requeue_crash_block :: rs-3959996a47 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.requeue_crash_block :: RELATED :: Queues the block this rebuilds.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.requeue_crash_block :: rs-3959996a47 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.deliver :: UNRELATED :: Delivery, quota or rendering.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.requeue_crash_block :: rs-3959996a47 :: unified-headless-wrapper-builder:uhw_kernel.session.Session :: UNRELATED :: Delivery, quota or rendering.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.requeue_crash_block :: rs-3959996a47 :: unified-headless-wrapper-builder:uhw_kernel.inbox.Inbox :: UNRELATED :: Delivery, quota or rendering.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.requeue_crash_block :: rs-3959996a47 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.handle_exit :: RELATED :: Handles a crash while the session still exists.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.requeue_crash_block :: rs-3959996a47 :: unified-headless-wrapper-builder:uhw_kernel.inbox.Inbox.requeue :: RELATED :: The queue operation reached through the session.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.requeue_crash_block :: rs-3959996a47 :: unified-headless-wrapper-builder:uhw_kernel.quota_turn.build_own_turn_block :: UNRELATED :: Delivery, quota or rendering.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.requeue_crash_block :: rs-3959996a47 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.read_stopped_text :: RELATED :: Rebuilds the stopped text of a live turn.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.requeue_crash_block :: rs-3959996a47 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: Delivery, quota or rendering.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.requeue_crash_block :: rs-3959996a47 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.write_next_turn :: UNRELATED :: Delivery, quota or rendering.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.requeue_crash_block :: rs-3959996a47 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.queue_restarted_block :: RELATED :: The same shape for the restarted block, with another condition and builder.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.requeue_crash_block :: rs-3959996a47 :: unified-headless-wrapper-builder:uhw_kernel.builtin_tools.compare_vetting_reply :: UNRELATED :: Delivery, quota or rendering.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.requeue_crash_block :: rs-3959996a47 :: unified-headless-wrapper-builder:uhw_kernel.inbox.render_envelope :: UNRELATED :: Delivery, quota or rendering.
RULING unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.requeue_crash_block :: DISTINCT It rebuilds the crash block from what the row stored and requeues it after a kernel restart, which no other symbol does. :: reuse-receipt: 6ff15c248ab1a4a2 :: search: rs-3959996a47
REUSE-OUTCOME 6ff15c248ab1a4a2 :: rs-3959996a47 :: WROTE_NEW the crash block restored to a woken inbox :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `persona_host.PersonaHost.return_held_persona`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.return_held_persona :: rs-ad8ccd94ca :: unified-headless-wrapper-builder:uhw_kernel.session.Session.release_hold :: RELATED :: Steps it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.return_held_persona :: rs-ad8ccd94ca :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_quota_pass :: RELATED :: The pass that calls it for each row.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.return_held_persona :: rs-ad8ccd94ca :: unified-headless-wrapper-builder:uhw_kernel.quota_keeper.QuotaKeeper.build_restored_block :: RELATED :: Steps it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.return_held_persona :: rs-ad8ccd94ca :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.deliver :: UNRELATED :: Delivery, release authorization or other session events.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.return_held_persona :: rs-ad8ccd94ca :: unified-headless-wrapper-builder:uhw_kernel.control_api.require_release_caller :: UNRELATED :: Delivery, release authorization or other session events.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.return_held_persona :: rs-ad8ccd94ca :: unified-headless-wrapper-builder:uhw_kernel.quota_keeper.QuotaKeeper.is_hold_over :: RELATED :: Steps it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.return_held_persona :: rs-ad8ccd94ca :: unified-headless-wrapper-builder:uhw_kernel.registry.Registry.update_row :: UNRELATED :: Delivery, release authorization or other session events.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.return_held_persona :: rs-ad8ccd94ca :: unified-headless-wrapper-builder:uhw_kernel.quota_turn.is_quota_hold_due :: UNRELATED :: Delivery, release authorization or other session events.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.return_held_persona :: rs-ad8ccd94ca :: unified-headless-wrapper-builder:uhw_kernel.quota_turn.build_quota_restored_block :: UNRELATED :: Delivery, release authorization or other session events.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.return_held_persona :: rs-ad8ccd94ca :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.queue_restarted_block :: RELATED :: Steps it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.return_held_persona :: rs-ad8ccd94ca :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.begin_respin :: UNRELATED :: Delivery, release authorization or other session events.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.return_held_persona :: rs-ad8ccd94ca :: unified-headless-wrapper-builder:uhw_kernel.registry.PersonaRow :: UNRELATED :: Delivery, release authorization or other session events.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.return_held_persona :: rs-ad8ccd94ca :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.stop_for_kernel :: UNRELATED :: Delivery, release authorization or other session events.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.return_held_persona :: rs-ad8ccd94ca :: unified-headless-wrapper-builder:uhw_kernel.session.Session.interrupt :: UNRELATED :: Delivery, release authorization or other session events.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.return_held_persona :: rs-ad8ccd94ca :: unified-headless-wrapper-builder:uhw_kernel.session.Session.handle_opening_frame :: UNRELATED :: Delivery, release authorization or other session events.
RULING unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.return_held_persona :: DISTINCT It joins the hold test, the restored block, the wake, the release and the row reset under one wake lock, and no other symbol returns a held persona. :: reuse-receipt: 9c0f5fdedf2c92a1 :: search: rs-ad8ccd94ca
REUSE-OUTCOME 9c0f5fdedf2c92a1 :: rs-ad8ccd94ca :: WROTE_NEW the return of one held persona :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `persona_host.PersonaHost.run_forced_vetting`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_forced_vetting :: rs-147d027c0d :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.run :: UNRELATED :: Probes, reports or the command line.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_forced_vetting :: rs-147d027c0d :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_one_trial :: RELATED :: The trial it runs.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_forced_vetting :: rs-147d027c0d :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.check_vetting :: RELATED :: The cached path under the same lock, which skips a version already judged.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_forced_vetting :: rs-147d027c0d :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.start_forced_vetting :: RELATED :: Starts this as a task.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_forced_vetting :: rs-147d027c0d :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.probe_and_store :: UNRELATED :: Probes, reports or the command line.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_forced_vetting :: rs-147d027c0d :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.tell_unfinished :: UNRELATED :: Probes, reports or the command line.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_forced_vetting :: rs-147d027c0d :: unified-headless-wrapper-builder:uhw_kernel.cli.vet_engine :: UNRELATED :: Probes, reports or the command line.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_forced_vetting :: rs-147d027c0d :: unified-headless-wrapper-builder:uhw_kernel.engine_account_host.run_process :: UNRELATED :: Probes, reports or the command line.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_forced_vetting :: rs-147d027c0d :: unified-headless-wrapper-builder:uhw_kernel.vetting.TrialOutcome :: UNRELATED :: The outcome type of a trial, which this does not build.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_forced_vetting :: rs-147d027c0d :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_probe :: UNRELATED :: Probes, reports or the command line.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_forced_vetting :: rs-147d027c0d :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: Probes, reports or the command line.
RULING unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_forced_vetting :: DISTINCT It holds the engine's lock, reads the installed version and runs the forced trial, reporting any failure. :: reuse-receipt: edc287a16d0277ea :: search: rs-147d027c0d
REUSE-OUTCOME edc287a16d0277ea :: rs-147d027c0d :: WROTE_NEW the body of a forced vetting task :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `persona_host.PersonaHost.run_memento_verify`

`fetch_similar` refused to send this definition (`EXCLUDED_SENSITIVE_CONTENT`), so there is no receipt; the search is keyed on the entry.

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_memento_verify :: rs-0eb319d3c6 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: Wiring, job tables or start work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_memento_verify :: rs-0eb319d3c6 :: unified-headless-wrapper-builder:uhw_kernel.lifecycle.read_newest_memento_times :: RELATED :: The read it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_memento_verify :: rs-0eb319d3c6 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.queue_restarted_block :: UNRELATED :: Wiring, job tables or start work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_memento_verify :: rs-0eb319d3c6 :: unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.__init__ :: UNRELATED :: Wiring, job tables or start work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_memento_verify :: rs-0eb319d3c6 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.decide_start_reason :: UNRELATED :: Wiring, job tables or start work.
RULING unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_memento_verify :: DISTINCT It reads the newest memento times under the home folder and applies them on the loop, and no candidate does both. :: reuse-receipt: excluded :: search: rs-0eb319d3c6
REUSE-OUTCOME excluded :: rs-0eb319d3c6 :: WROTE_NEW unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_memento_verify the memento.verify job :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `persona_host.PersonaHost.run_on_loop`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_on_loop :: rs-5cab934998 :: unified-headless-wrapper-builder:uhw_kernel.job_table.run_on_loop :: RELATED :: The thread hand-off it falls through to.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_on_loop :: rs-5cab934998 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost :: UNRELATED :: Guard pools, job tables or construction.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_on_loop :: rs-5cab934998 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.get_loop_if_running :: RELATED :: The test of a running loop that it uses.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_on_loop :: rs-5cab934998 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.call_rules :: UNRELATED :: Guard pools, job tables or construction.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_on_loop :: rs-5cab934998 :: unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable :: UNRELATED :: Guard pools, job tables or construction.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_on_loop :: rs-5cab934998 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.call_guarded_rules :: UNRELATED :: Guard pools, job tables or construction.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_on_loop :: rs-5cab934998 :: unified-headless-wrapper-builder:uhw_kernel.api.KernelServices :: UNRELATED :: Guard pools, job tables or construction.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_on_loop :: rs-5cab934998 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.GuardPool.run_call :: UNRELATED :: Guard pools, job tables or construction.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_on_loop :: rs-5cab934998 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: Guard pools, job tables or construction.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_on_loop :: rs-5cab934998 :: unified-headless-wrapper-builder:uhw_kernel.gate.decide :: UNRELATED :: Guard pools, job tables or construction.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_on_loop :: rs-5cab934998 :: unified-headless-wrapper-builder:uhw_kernel.capacity.CgroupReader.__init__ :: UNRELATED :: Guard pools, job tables or construction.
RULING unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_on_loop :: DISTINCT It adds to job_table.run_on_loop the case of a caller already on a loop, or of no known loop, where that function would block on itself. :: reuse-receipt: 72651373adbf4aaa :: search: rs-5cab934998
REUSE-OUTCOME 72651373adbf4aaa :: rs-5cab934998 :: WROTE_NEW the host's safe way onto the kernel loop :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `persona_host.PersonaHost.run_one_trial`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_one_trial :: rs-a0e9f0be4e :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.check_vetting :: RELATED :: Callers that take the lock and call it.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_one_trial :: rs-a0e9f0be4e :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner :: UNRELATED :: Other trial classes, wiring or sessions.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_one_trial :: rs-a0e9f0be4e :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.run :: RELATED :: The trial itself, reached through run_trial.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_one_trial :: rs-a0e9f0be4e :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.start_forced_vetting :: UNRELATED :: Other trial classes, wiring or sessions.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_one_trial :: rs-a0e9f0be4e :: unified-headless-wrapper-builder:uhw_kernel.vetting.TrialOutcome :: RELATED :: The outcome it builds for a trial past its limit.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_one_trial :: rs-a0e9f0be4e :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_forced_vetting :: RELATED :: Callers that take the lock and call it.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_one_trial :: rs-a0e9f0be4e :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.start_probe :: RELATED :: Steps it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_one_trial :: rs-a0e9f0be4e :: unified-headless-wrapper-builder:uhw_kernel.vetting.record_verdict :: RELATED :: Stores the verdict it reaches.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_one_trial :: rs-a0e9f0be4e :: unified-headless-wrapper-builder:uhw_kernel.cli.vet_engine :: UNRELATED :: Other trial classes, wiring or sessions.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_one_trial :: rs-a0e9f0be4e :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.tell_unfinished :: RELATED :: Steps it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_one_trial :: rs-a0e9f0be4e :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_probe :: RELATED :: Steps it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_one_trial :: rs-a0e9f0be4e :: unified-headless-wrapper-builder:uhw_kernel.interrupt_exit.build_capability_notice :: UNRELATED :: Other trial classes, wiring or sessions.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_one_trial :: rs-a0e9f0be4e :: unified-headless-wrapper-builder:uhw_kernel.session.Session.__init__ :: UNRELATED :: Other trial classes, wiring or sessions.
RULING unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_one_trial :: DISTINCT It runs one trial under a time limit, stores the verdict and starts the probe and lift, and no other symbol does that. :: reuse-receipt: d7c047e265efb155 :: search: rs-a0e9f0be4e
REUSE-OUTCOME d7c047e265efb155 :: rs-a0e9f0be4e :: WROTE_NEW the host's single vetting trial :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `persona_host.PersonaHost.run_probe`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_probe :: rs-f155b5e4a1 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.probe_and_store :: RELATED :: The step it wraps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_probe :: rs-f155b5e4a1 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_one_trial :: RELATED :: Calls it for a forced run.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_probe :: rs-f155b5e4a1 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.start_probe :: RELATED :: Starts this as a task.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_probe :: rs-f155b5e4a1 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner :: RELATED :: Holds the probe and the close this calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_probe :: rs-f155b5e4a1 :: unified-headless-wrapper-builder:uhw_kernel.vetting.find_previous_interrupt :: UNRELATED :: Interrupt helpers and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_probe :: rs-f155b5e4a1 :: unified-headless-wrapper-builder:uhw_kernel.interrupt_exit.build_capability_notice :: UNRELATED :: Interrupt helpers and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_probe :: rs-f155b5e4a1 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.run :: UNRELATED :: Interrupt helpers and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_probe :: rs-f155b5e4a1 :: unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSocket.run_catch_up :: UNRELATED :: Interrupt helpers and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_probe :: rs-f155b5e4a1 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.interrupt :: UNRELATED :: Interrupt helpers and unrelated steps.
RULING unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_probe :: DISTINCT It takes the engine's lock unless it is held already, runs probe_and_store and closes the trial's row. :: reuse-receipt: 1b1ef84b5d28a5a9 :: search: rs-f155b5e4a1
REUSE-OUTCOME 1b1ef84b5d28a5a9 :: rs-f155b5e4a1 :: WROTE_NEW the locked probe with row cleanup :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `persona_host.PersonaHost.run_quota_pass`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_quota_pass :: rs-b162d58fe0 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.return_held_persona :: RELATED :: Steps it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_quota_pass :: rs-b162d58fe0 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.release_hold :: UNRELATED :: Notices, builders or admission.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_quota_pass :: rs-b162d58fe0 :: unified-headless-wrapper-builder:uhw_kernel.quota_keeper.QuotaKeeper.is_hold_over :: RELATED :: Steps it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_quota_pass :: rs-b162d58fe0 :: unified-headless-wrapper-builder:uhw_kernel.quota_keeper.QuotaKeeper.build_restored_block :: UNRELATED :: Notices, builders or admission.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_quota_pass :: rs-b162d58fe0 :: unified-headless-wrapper-builder:uhw_kernel.quota_keeper.QuotaKeeper :: UNRELATED :: Notices, builders or admission.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_quota_pass :: rs-b162d58fe0 :: unified-headless-wrapper-builder:uhw_kernel.quota_keeper.QuotaKeeper.reopen_due_pools :: RELATED :: Steps it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_quota_pass :: rs-b162d58fe0 :: unified-headless-wrapper-builder:uhw_kernel.quota_turn.build_quota_restored_block :: UNRELATED :: Notices, builders or admission.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_quota_pass :: rs-b162d58fe0 :: unified-headless-wrapper-builder:uhw_kernel.quota_turn.is_quota_hold_due :: UNRELATED :: Notices, builders or admission.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_quota_pass :: rs-b162d58fe0 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost :: UNRELATED :: Notices, builders or admission.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_quota_pass :: rs-b162d58fe0 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_turn_end_pass :: RELATED :: The loop that runs it.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_quota_pass :: rs-b162d58fe0 :: unified-headless-wrapper-builder:uhw_kernel.admission.defer_wake :: UNRELATED :: Notices, builders or admission.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_quota_pass :: rs-b162d58fe0 :: unified-headless-wrapper-builder:uhw_kernel.control_api.decide_send_disposition :: UNRELATED :: Notices, builders or admission.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_quota_pass :: rs-b162d58fe0 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.begin_respin :: UNRELATED :: Notices, builders or admission.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_quota_pass :: rs-b162d58fe0 :: unified-headless-wrapper-builder:uhw_kernel.deferred_wake.build_manager_sentence :: UNRELATED :: Notices, builders or admission.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_quota_pass :: rs-b162d58fe0 :: unified-headless-wrapper-builder:uhw_kernel.quota_turn.list_waiting :: UNRELATED :: Notices, builders or admission.
RULING unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_quota_pass :: DISTINCT It is the host's quota pass, reopening pools, returning ended holds and retrying deferred turns, which no other symbol does. :: reuse-receipt: 600ef0e753e1e165 :: search: rs-b162d58fe0
REUSE-OUTCOME 600ef0e753e1e165 :: rs-b162d58fe0 :: WROTE_NEW the periodic quota pass :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `persona_host.PersonaHost.run_turn_end_pass`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_turn_end_pass :: rs-84fe2234a7 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.judge_sessionless_personas :: RELATED :: One of the two passes it runs.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_turn_end_pass :: rs-84fe2234a7 :: unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.is_recheck_due :: UNRELATED :: Judging, sampling or settings.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_turn_end_pass :: rs-84fe2234a7 :: unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.judge_turn_end :: UNRELATED :: Judging, sampling or settings.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_turn_end_pass :: rs-84fe2234a7 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost :: UNRELATED :: Judging, sampling or settings.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_turn_end_pass :: rs-84fe2234a7 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.is_wakeable_for_poke :: UNRELATED :: Judging, sampling or settings.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_turn_end_pass :: rs-84fe2234a7 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.LaunchKills.stop :: UNRELATED :: Judging, sampling or settings.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_turn_end_pass :: rs-84fe2234a7 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.forward_stop :: RELATED :: Wakes this loop on shutdown.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_turn_end_pass :: rs-84fe2234a7 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.sample_memory :: UNRELATED :: Judging, sampling or settings.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_turn_end_pass :: rs-84fe2234a7 :: unified-headless-wrapper-builder:uhw_kernel.quota_turn.list_waiting :: UNRELATED :: Judging, sampling or settings.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_turn_end_pass :: rs-84fe2234a7 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: Judging, sampling or settings.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_turn_end_pass :: rs-84fe2234a7 :: unified-headless-wrapper-builder:uhw_kernel.config.engine_account_settings.build_lapse_record :: UNRELATED :: Judging, sampling or settings.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_turn_end_pass :: rs-84fe2234a7 :: unified-headless-wrapper-builder:uhw_kernel.config.engine_account_settings.load_account_timings :: UNRELATED :: Judging, sampling or settings.
RULING unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_turn_end_pass :: DISTINCT It is the interval loop over the quota pass and the sessionless judging with an early wake, and no other symbol runs them. :: reuse-receipt: a4a68b3bf1a5722d :: search: rs-84fe2234a7
REUSE-OUTCOME a4a68b3bf1a5722d :: rs-84fe2234a7 :: WROTE_NEW the host's turn-end loop :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `persona_host.PersonaHost.send_poke`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.send_poke :: rs-4e5d51c417 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.is_wakeable_for_poke :: RELATED :: Asks beforehand whether the persona may be poked at all.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.send_poke :: rs-4e5d51c417 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.is_still_idle :: RELATED :: The idle test it uses.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.send_poke :: rs-4e5d51c417 :: unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.send :: RELATED :: The judge that renders the poke and hands it to this.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.send_poke :: rs-4e5d51c417 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_wake_lock :: UNRELATED :: Other deliveries or records.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.send_poke :: rs-4e5d51c417 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.deliver :: RELATED :: Delivery and verdict steps of a session.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.send_poke :: rs-4e5d51c417 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.write_queued_of :: RELATED :: Waits for the lock to flush a queue, which this method refuses to do.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.send_poke :: rs-4e5d51c417 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.deliver :: RELATED :: The delivery it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.send_poke :: rs-4e5d51c417 :: unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.judge_turn_end :: RELATED :: The judge that renders the poke and hands it to this.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.send_poke :: rs-4e5d51c417 :: unified-headless-wrapper-builder:uhw_kernel.control_api.decide_send_disposition :: UNRELATED :: Other deliveries or records.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.send_poke :: rs-4e5d51c417 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.judge_turn_end :: RELATED :: Delivery and verdict steps of a session.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.send_poke :: rs-4e5d51c417 :: unified-headless-wrapper-builder:uhw_kernel.api.KernelServices :: UNRELATED :: Other deliveries or records.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.send_poke :: rs-4e5d51c417 :: unified-headless-wrapper-builder:uhw_kernel.admission.defer_wake :: UNRELATED :: Other deliveries or records.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.send_poke :: rs-4e5d51c417 :: unified-headless-wrapper-builder:uhw_kernel.session.SessionCollaborators :: UNRELATED :: Other deliveries or records.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.send_poke :: rs-4e5d51c417 :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.record_undelivered :: UNRELATED :: Other deliveries or records.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.send_poke :: rs-4e5d51c417 :: unified-headless-wrapper-builder:uhw_kernel.api.deliver_after_reply :: UNRELATED :: Other deliveries or records.
RULING unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.send_poke :: DISTINCT It drops a poke while the wake lock is held or the session is busy and otherwise delivers it. :: reuse-receipt: dd661cd8a59f1bcc :: search: rs-4e5d51c417
REUSE-OUTCOME dd661cd8a59f1bcc :: rs-4e5d51c417 :: WROTE_NEW delivery of a poke that never waits :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `persona_host.PersonaHost.set_topic`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.set_topic :: rs-3688824858 :: unified-headless-wrapper-builder:uhw_kernel.control_api.validate_patch :: RELATED :: Steps it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.set_topic :: rs-3688824858 :: unified-headless-wrapper-builder:uhw_kernel.registry.Registry.update_row :: RELATED :: Steps it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.set_topic :: rs-3688824858 :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.deliver_frame :: RELATED :: Calls it for a topic frame.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.set_topic :: rs-3688824858 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost :: UNRELATED :: Rows, settlement or wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.set_topic :: rs-3688824858 :: unified-headless-wrapper-builder:uhw_kernel.registry.Registry.build_row_writer :: UNRELATED :: Rows, settlement or wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.set_topic :: rs-3688824858 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.write_persona_record :: RELATED :: Steps it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.set_topic :: rs-3688824858 :: unified-headless-wrapper-builder:uhw_kernel.api.find_row :: UNRELATED :: Rows, settlement or wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.set_topic :: rs-3688824858 :: unified-headless-wrapper-builder:uhw_kernel.registry.Registry.get_row :: UNRELATED :: Rows, settlement or wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.set_topic :: rs-3688824858 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: Rows, settlement or wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.set_topic :: rs-3688824858 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.begin_respin :: UNRELATED :: Rows, settlement or wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.set_topic :: rs-3688824858 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.settle_rows_in_passage :: UNRELATED :: Rows, settlement or wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.set_topic :: rs-3688824858 :: unified-headless-wrapper-builder:uhw_kernel.lifecycle.settle_row_in_passage :: UNRELATED :: Rows, settlement or wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.set_topic :: rs-3688824858 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.provision :: UNRELATED :: Rows, settlement or wiring.
RULING unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.set_topic :: DISTINCT It validates a topic as the persona's own change, writes it on an open row and records the change with lupin as actor. :: reuse-receipt: 21a05ed924d7ee99 :: search: rs-3688824858
REUSE-OUTCOME 21a05ed924d7ee99 :: rs-3688824858 :: WROTE_NEW the topic taken from a frame :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `persona_host.PersonaHost.start_forced_vetting`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.start_forced_vetting :: rs-acaa3e784a :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner :: RELATED :: Holds read_model, which this calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.start_forced_vetting :: rs-acaa3e784a :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.run :: UNRELATED :: Vetting decisions, command line or wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.start_forced_vetting :: rs-acaa3e784a :: unified-headless-wrapper-builder:uhw_kernel.vetting.decide_at_launch :: UNRELATED :: Vetting decisions, command line or wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.start_forced_vetting :: rs-acaa3e784a :: unified-headless-wrapper-builder:uhw_kernel.cli.vet_engine :: UNRELATED :: Vetting decisions, command line or wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.start_forced_vetting :: rs-acaa3e784a :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_forced_vetting :: RELATED :: The body it schedules.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.start_forced_vetting :: rs-acaa3e784a :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.check_vetting :: UNRELATED :: Vetting decisions, command line or wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.start_forced_vetting :: rs-acaa3e784a :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_one_trial :: RELATED :: The trial the scheduled body reaches.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.start_forced_vetting :: rs-acaa3e784a :: unified-headless-wrapper-builder:uhw_kernel.api.fail_invalid :: UNRELATED :: Vetting decisions, command line or wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.start_forced_vetting :: rs-acaa3e784a :: unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.start_forced_run :: RELATED :: Starts a forced run of a job, not a vetting trial.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.start_forced_vetting :: rs-acaa3e784a :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.read_model :: RELATED :: Resolves the model.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.start_forced_vetting :: rs-acaa3e784a :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: Vetting decisions, command line or wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.start_forced_vetting :: rs-acaa3e784a :: unified-headless-wrapper-builder:uhw_kernel.turn_end.does_hold_cover :: UNRELATED :: Vetting decisions, command line or wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.start_forced_vetting :: rs-acaa3e784a :: unified-headless-wrapper-builder:uhw_kernel.launch.build_launch :: UNRELATED :: Vetting decisions, command line or wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.start_forced_vetting :: rs-acaa3e784a :: unified-headless-wrapper-builder:uhw_kernel.manager_advice.advise_manager :: UNRELATED :: Vetting decisions, command line or wiring.
RULING unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.start_forced_vetting :: DISTINCT It claims the model and starts the forced vetting as a tracked task, and no other symbol does. :: reuse-receipt: bad2ecbfda9d8765 :: search: rs-acaa3e784a
REUSE-OUTCOME bad2ecbfda9d8765 :: rs-acaa3e784a :: WROTE_NEW the start of a forced vetting :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `persona_host.PersonaHost.start_lift`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.start_lift :: rs-c6b1c4b445 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.lift_vetting_holds :: RELATED :: The coroutine it schedules.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.start_lift :: rs-c6b1c4b445 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost :: UNRELATED :: Unrelated wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.start_lift :: rs-c6b1c4b445 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.start_forced_vetting :: RELATED :: The same tracked-task start around other coroutines.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.start_lift :: rs-c6b1c4b445 :: unified-headless-wrapper-builder:uhw_kernel.control_api.require_release_caller :: UNRELATED :: Unrelated wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.start_lift :: rs-c6b1c4b445 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: Unrelated wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.start_lift :: rs-c6b1c4b445 :: unified-headless-wrapper-builder:uhw_kernel.lupin_listener.BaseWebSocketListener._connect_and_listen :: UNRELATED :: Unrelated wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.start_lift :: rs-c6b1c4b445 :: unified-headless-wrapper-builder:uhw_kernel.api.start_after_reply :: RELATED :: The same tracked-task start around other coroutines.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.start_lift :: rs-c6b1c4b445 :: unified-headless-wrapper-builder:uhw_kernel.cli.main :: UNRELATED :: Unrelated wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.start_lift :: rs-c6b1c4b445 :: unified-headless-wrapper-builder:uhw_kernel.control_api.create_application :: UNRELATED :: Unrelated wiring.
RULING unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.start_lift :: DISTINCT It schedules lift_vetting_holds as a tracked task so the caller does not wait on other wake locks. :: reuse-receipt: 496c6d016fb533d1 :: search: rs-c6b1c4b445
REUSE-OUTCOME 496c6d016fb533d1 :: rs-c6b1c4b445 :: WROTE_NEW the lift started as its own task :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `persona_host.PersonaHost.start_probe`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.start_probe :: rs-9dc2b9f09c :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_probe :: RELATED :: The coroutine it schedules.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.start_probe :: rs-9dc2b9f09c :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_one_trial :: RELATED :: Calls it after a verdict.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.start_probe :: rs-9dc2b9f09c :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.probe_and_store :: UNRELATED :: Trial records, probes or wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.start_probe :: rs-9dc2b9f09c :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner :: UNRELATED :: Trial records, probes or wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.start_probe :: rs-9dc2b9f09c :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.probe :: UNRELATED :: Trial records, probes or wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.start_probe :: rs-9dc2b9f09c :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_forced_vetting :: RELATED :: The same tracked-task start around forced vetting.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.start_probe :: rs-9dc2b9f09c :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.PendingProbe :: UNRELATED :: Trial records, probes or wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.start_probe :: rs-9dc2b9f09c :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.start_forced_vetting :: RELATED :: The same tracked-task start around forced vetting.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.start_probe :: rs-9dc2b9f09c :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.take_probe :: UNRELATED :: Trial records, probes or wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.start_probe :: rs-9dc2b9f09c :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.run :: UNRELATED :: Trial records, probes or wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.start_probe :: rs-9dc2b9f09c :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: Trial records, probes or wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.start_probe :: rs-9dc2b9f09c :: unified-headless-wrapper-builder:uhw_kernel.interrupt_exit.build_capability_notice :: UNRELATED :: Trial records, probes or wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.start_probe :: rs-9dc2b9f09c :: unified-headless-wrapper-builder:uhw_kernel.session.Session.interrupt :: UNRELATED :: Trial records, probes or wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.start_probe :: rs-9dc2b9f09c :: unified-headless-wrapper-builder:uhw_kernel.session.Session.write_next_turn :: UNRELATED :: Trial records, probes or wiring.
RULING unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.start_probe :: DISTINCT It schedules run_probe as a tracked task so the launch is not held by the probe. :: reuse-receipt: 6f457500826a747e :: search: rs-9dc2b9f09c
REUSE-OUTCOME 6f457500826a747e :: rs-9dc2b9f09c :: WROTE_NEW the probe started as its own task :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `persona_host.PersonaHost.tell_unfinished`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.tell_unfinished :: rs-7b5dbdc8ed :: unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_vetting_unfinished_card_body :: RELATED :: Builds the card's words.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.tell_unfinished :: rs-7b5dbdc8ed :: unified-headless-wrapper-builder:uhw_kernel.vetting_trial.build_unfinished :: UNRELATED :: Outcome values, holds or admission.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.tell_unfinished :: rs-7b5dbdc8ed :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.run :: RELATED :: The trial and its close, which produce an unfinished outcome.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.tell_unfinished :: rs-7b5dbdc8ed :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_one_trial :: RELATED :: Calls it.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.tell_unfinished :: rs-7b5dbdc8ed :: unified-headless-wrapper-builder:uhw_kernel.vetting.TrialOutcome :: UNRELATED :: Outcome values, holds or admission.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.tell_unfinished :: rs-7b5dbdc8ed :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.check_vetting :: UNRELATED :: Outcome values, holds or admission.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.tell_unfinished :: rs-7b5dbdc8ed :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.close_unfinished :: RELATED :: The trial and its close, which produce an unfinished outcome.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.tell_unfinished :: rs-7b5dbdc8ed :: unified-headless-wrapper-builder:uhw_kernel.vetting.VettingAnswer :: UNRELATED :: Outcome values, holds or admission.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.tell_unfinished :: rs-7b5dbdc8ed :: unified-headless-wrapper-builder:uhw_kernel.vetting.find_spawn_reason :: UNRELATED :: Outcome values, holds or admission.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.tell_unfinished :: rs-7b5dbdc8ed :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.post_alert_of :: UNRELATED :: Builds a poster of high alerts.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.tell_unfinished :: rs-7b5dbdc8ed :: unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_for_vetting :: UNRELATED :: Outcome values, holds or admission.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.tell_unfinished :: rs-7b5dbdc8ed :: unified-headless-wrapper-builder:uhw_kernel.admission.admit :: UNRELATED :: Outcome values, holds or admission.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.tell_unfinished :: rs-7b5dbdc8ed :: unified-headless-wrapper-builder:uhw_kernel.capacity.check_capacity :: UNRELATED :: Outcome values, holds or admission.
RULING unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.tell_unfinished :: DISTINCT It writes the unfinished record and for a forced run posts the card, which no other symbol does. :: reuse-receipt: efef79e74534a30b :: search: rs-7b5dbdc8ed
REUSE-OUTCOME efef79e74534a30b :: rs-7b5dbdc8ed :: WROTE_NEW the report of a trial with no verdict :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `persona_host.PersonaHost.tell_verdict`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.tell_verdict :: rs-47df430b14 :: unified-headless-wrapper-builder:uhw_kernel.vetting.record_verdict :: RELATED :: Stores the verdict in the file, while this records and posts it.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.tell_verdict :: rs-47df430b14 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_one_trial :: RELATED :: Calls it.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.tell_verdict :: rs-47df430b14 :: unified-headless-wrapper-builder:uhw_kernel.card_poster.CardPoster.post_card :: UNRELATED :: Other card senders and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.tell_verdict :: rs-47df430b14 :: unified-headless-wrapper-builder:uhw_kernel.quota_keeper.QuotaKeeper.try_card :: UNRELATED :: Other card senders and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.tell_verdict :: rs-47df430b14 :: unified-headless-wrapper-builder:uhw_kernel.vetting_trial.build_tool_notes :: RELATED :: Words the tool notes it posts.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.tell_verdict :: rs-47df430b14 :: unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_vetting_refused_card_body :: RELATED :: Build the cards it posts.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.tell_verdict :: rs-47df430b14 :: unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_human_card :: RELATED :: Build the cards it posts.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.tell_verdict :: rs-47df430b14 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_forced_vetting :: UNRELATED :: Other card senders and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.tell_verdict :: rs-47df430b14 :: unified-headless-wrapper-builder:uhw_kernel.card_post.build_card_request :: UNRELATED :: Other card senders and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.tell_verdict :: rs-47df430b14 :: unified-headless-wrapper-builder:uhw_kernel.manager_advice.advise_manager :: UNRELATED :: Other card senders and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.tell_verdict :: rs-47df430b14 :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_broadcast_acknowledger :: UNRELATED :: Other card senders and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.tell_verdict :: rs-47df430b14 :: unified-headless-wrapper-builder:uhw_kernel.turn_end.does_hold_cover :: UNRELATED :: Other card senders and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.tell_verdict :: rs-47df430b14 :: unified-headless-wrapper-builder:uhw_kernel.engines.jetski_family.parse_frame :: UNRELATED :: Other card senders and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.tell_verdict :: rs-47df430b14 :: unified-headless-wrapper-builder:uhw_kernel.lupin_compat.build_ack_entry :: UNRELATED :: Other card senders and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.tell_verdict :: rs-47df430b14 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.acknowledge_broadcasts :: UNRELATED :: Other card senders and unrelated steps.
RULING unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.tell_verdict :: DISTINCT It writes the two verdict records and posts the refusal card or the notes, which no other symbol does. :: reuse-receipt: f5e8476938c0ad57 :: search: rs-47df430b14
REUSE-OUTCOME f5e8476938c0ad57 :: rs-47df430b14 :: WROTE_NEW the report of a stored verdict :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `persona_host.PersonaHost.write_queued_of`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.write_queued_of :: rs-0260a8b65d :: unified-headless-wrapper-builder:uhw_kernel.session.Session.write_queued :: RELATED :: The write it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.write_queued_of :: rs-0260a8b65d :: unified-headless-wrapper-builder:uhw_kernel.session.Session.respawn :: UNRELATED :: Session launches and catch-up steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.write_queued_of :: rs-0260a8b65d :: unified-headless-wrapper-builder:uhw_kernel.session.Session.start_for_queue :: UNRELATED :: Session launches and catch-up steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.write_queued_of :: rs-0260a8b65d :: unified-headless-wrapper-builder:uhw_kernel.session.Session :: RELATED :: Holds the write it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.write_queued_of :: rs-0260a8b65d :: unified-headless-wrapper-builder:uhw_kernel.session.Session.write_next_turn :: UNRELATED :: Session launches and catch-up steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.write_queued_of :: rs-0260a8b65d :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_wake_lock :: RELATED :: The lock it takes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.write_queued_of :: rs-0260a8b65d :: unified-headless-wrapper-builder:uhw_kernel.session_log.SessionLog.drain :: UNRELATED :: Drains the log's queue to disk.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.write_queued_of :: rs-0260a8b65d :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost :: UNRELATED :: Session launches and catch-up steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.write_queued_of :: rs-0260a8b65d :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_inbox :: UNRELATED :: Reads the inbox.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.write_queued_of :: rs-0260a8b65d :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.deliver :: RELATED :: The delivery that also records the process after launching.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.write_queued_of :: rs-0260a8b65d :: unified-headless-wrapper-builder:uhw_kernel.session.SessionCollaborators :: UNRELATED :: Session launches and catch-up steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.write_queued_of :: rs-0260a8b65d :: unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSocket.run_catch_up :: UNRELATED :: Session launches and catch-up steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.write_queued_of :: rs-0260a8b65d :: unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSocket.deliver_caught_up :: UNRELATED :: Session launches and catch-up steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.write_queued_of :: rs-0260a8b65d :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.begin_respin :: UNRELATED :: Session launches and catch-up steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.write_queued_of :: rs-0260a8b65d :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.write_block :: UNRELATED :: Session launches and catch-up steps.
RULING unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.write_queued_of :: DISTINCT It flushes one persona's queue under its wake lock and records the engine process, which no other symbol does. :: reuse-receipt: 18f30d0ae71ffa34 :: search: rs-0260a8b65d
REUSE-OUTCOME 18f30d0ae71ffa34 :: rs-0260a8b65d :: WROTE_NEW the locked queue write for one persona :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `persona_host.find_shim_refusal`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.find_shim_refusal :: rs-accf545340 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.refuse_broken_shim :: RELATED :: Calls it and raises the refusal.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.find_shim_refusal :: rs-accf545340 :: unified-headless-wrapper-builder:uhw_kernel.engine_account_host.run_process :: UNRELATED :: Other process runners and the shim's own entry points.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.find_shim_refusal :: rs-accf545340 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.check_hook :: RELATED :: The session's check that calls for it.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.find_shim_refusal :: rs-accf545340 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.is_self_test_answer :: RELATED :: The reading of the answer it uses.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.find_shim_refusal :: rs-accf545340 :: unified-headless-wrapper-builder:uhw_kernel.scope_ending.run_scope_command :: UNRELATED :: Other process runners and the shim's own entry points.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.find_shim_refusal :: rs-accf545340 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.AdoptedProcess.wait :: UNRELATED :: Other process runners and the shim's own entry points.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.find_shim_refusal :: rs-accf545340 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.main :: UNRELATED :: Other process runners and the shim's own entry points.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.find_shim_refusal :: rs-accf545340 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.answer_self_test :: UNRELATED :: Other process runners and the shim's own entry points.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.find_shim_refusal :: rs-accf545340 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.await_answer :: UNRELATED :: Other process runners and the shim's own entry points.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.find_shim_refusal :: rs-accf545340 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: Other process runners and the shim's own entry points.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.find_shim_refusal :: rs-accf545340 :: unified-headless-wrapper-builder:uhw_kernel.socket_frames.read_frame_kind :: UNRELATED :: Other process runners and the shim's own entry points.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.find_shim_refusal :: rs-accf545340 :: unified-headless-wrapper-builder:uhw_kernel.builtin_tools.Tool :: UNRELATED :: Other process runners and the shim's own entry points.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.find_shim_refusal :: rs-accf545340 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager.print_configuration :: UNRELATED :: Other process runners and the shim's own entry points.
RULING unified-headless-wrapper-builder:uhw_kernel.persona_host.find_shim_refusal :: DISTINCT It runs the shim's self-test bare or in the box and names the cause of a refusal, which no other symbol does. :: reuse-receipt: 0ab2ae2ebc0560b8 :: search: rs-accf545340
REUSE-OUTCOME 0ab2ae2ebc0560b8 :: rs-accf545340 :: WROTE_NEW the shim self-test with its causes :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `persona_host.get_loop_if_running`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.get_loop_if_running :: rs-b7e1d3d5be :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_on_loop :: RELATED :: Its caller.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.get_loop_if_running :: rs-b7e1d3d5be :: unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable :: UNRELATED :: Job, wiring or launch steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.get_loop_if_running :: rs-b7e1d3d5be :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: Job, wiring or launch steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.get_loop_if_running :: rs-b7e1d3d5be :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_launch_with_files :: UNRELATED :: Job, wiring or launch steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.get_loop_if_running :: rs-b7e1d3d5be :: unified-headless-wrapper-builder:uhw_kernel.kept_lines.build_record :: UNRELATED :: Job, wiring or launch steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.get_loop_if_running :: rs-b7e1d3d5be :: unified-headless-wrapper-builder:uhw_kernel.persona_socket.PersonaSocket.run_catch_up :: UNRELATED :: Job, wiring or launch steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.get_loop_if_running :: rs-b7e1d3d5be :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_session :: UNRELATED :: Job, wiring or launch steps.
RULING unified-headless-wrapper-builder:uhw_kernel.persona_host.get_loop_if_running :: DISTINCT No other symbol answers the running loop of this thread or None. :: reuse-receipt: 1b88550dd0d3fb96 :: search: rs-b7e1d3d5be
REUSE-OUTCOME 1b88550dd0d3fb96 :: rs-b7e1d3d5be :: WROTE_NEW the probe for a running event loop :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `persona_host.is_hold_lifted_by`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.is_hold_lifted_by :: rs-0691e63ba7 :: unified-headless-wrapper-builder:uhw_kernel.turn_end.is_person_message :: RELATED :: The test of a person's message that it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.is_hold_lifted_by :: rs-0691e63ba7 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.deliver :: RELATED :: Calls it on delivery.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.is_hold_lifted_by :: rs-0691e63ba7 :: unified-headless-wrapper-builder:uhw_kernel.socket_frames.name_frame_kind :: UNRELATED :: Frame naming, authorization or message building.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.is_hold_lifted_by :: rs-0691e63ba7 :: unified-headless-wrapper-builder:uhw_kernel.control_api.require_persona_itself :: UNRELATED :: Frame naming, authorization or message building.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.is_hold_lifted_by :: rs-0691e63ba7 :: unified-headless-wrapper-builder:uhw_kernel.control_api.require_release_caller :: UNRELATED :: Frame naming, authorization or message building.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.is_hold_lifted_by :: rs-0691e63ba7 :: unified-headless-wrapper-builder:uhw_kernel.events.InboundMessage :: UNRELATED :: Frame naming, authorization or message building.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.is_hold_lifted_by :: rs-0691e63ba7 :: unified-headless-wrapper-builder:uhw_kernel.socket_frames.read_frame_kind :: UNRELATED :: Frame naming, authorization or message building.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.is_hold_lifted_by :: rs-0691e63ba7 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.write_next_turn :: UNRELATED :: Frame naming, authorization or message building.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.is_hold_lifted_by :: rs-0691e63ba7 :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_message_from_frame :: UNRELATED :: Frame naming, authorization or message building.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.is_hold_lifted_by :: rs-0691e63ba7 :: unified-headless-wrapper-builder:uhw_kernel.reply_post.build_reply_query :: UNRELATED :: Frame naming, authorization or message building.
RULING unified-headless-wrapper-builder:uhw_kernel.persona_host.is_hold_lifted_by :: DISTINCT It combines the operator's hold with is_person_message over the message's kind, channel and direction. :: reuse-receipt: 33fdeb803efb58f3 :: search: rs-0691e63ba7
REUSE-OUTCOME 33fdeb803efb58f3 :: rs-0691e63ba7 :: WROTE_NEW the test that a message lifts an operator hold :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `persona_host.is_process_alive`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.is_process_alive :: rs-dd6925a112 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.AdoptedProcess.is_running :: RELATED :: A method that only passes its process number here.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.is_process_alive :: rs-dd6925a112 :: unified-headless-wrapper-builder:uhw_kernel.lifecycle.is_engine_living :: RELATED :: Judges a living engine from this answer and the pipes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.is_process_alive :: rs-dd6925a112 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.AdoptedProcess :: UNRELATED :: Start and socket work that uses or ignores the answer.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.is_process_alive :: rs-dd6925a112 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.settle_rows_in_passage :: UNRELATED :: Start and socket work that uses or ignores the answer.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.is_process_alive :: rs-dd6925a112 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.probe_kernel :: UNRELATED :: Start and socket work that uses or ignores the answer.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.is_process_alive :: rs-dd6925a112 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.prepare_service :: UNRELATED :: Start and socket work that uses or ignores the answer.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.is_process_alive :: rs-dd6925a112 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.apply_start_plan :: UNRELATED :: Start and socket work that uses or ignores the answer.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.is_process_alive :: rs-dd6925a112 :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_message_from_frame :: UNRELATED :: Start and socket work that uses or ignores the answer.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.is_process_alive :: rs-dd6925a112 :: unified-headless-wrapper-builder:uhw_kernel.engine_account.parse_model_list :: UNRELATED :: Start and socket work that uses or ignores the answer.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.is_process_alive :: rs-dd6925a112 :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_broadcast_from_frame :: UNRELATED :: Start and socket work that uses or ignores the answer.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.is_process_alive :: rs-dd6925a112 :: unified-headless-wrapper-builder:uhw_kernel.socket_admission.takes_live_answer :: UNRELATED :: Start and socket work that uses or ignores the answer.
RULING unified-headless-wrapper-builder:uhw_kernel.persona_host.is_process_alive :: DISTINCT It asks the system whether a process number exists, and no other symbol makes that call. :: reuse-receipt: 43a87407c1298897 :: search: rs-dd6925a112
REUSE-OUTCOME 43a87407c1298897 :: rs-dd6925a112 :: WROTE_NEW the signal-zero existence test :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `persona_host.PersonaHost.render_setup_places`

Looked up by Tiberius, worktree on `313f07d` (`7c3122a` plus the flush change). Rulings rest on the source.

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.render_setup_places :: rs-2947f5a852 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_persona_directory :: RELATED :: a part it uses
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.render_setup_places :: rs-2947f5a852 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.make_hook_file_before_launch :: RELATED :: a part it uses
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.render_setup_places :: rs-2947f5a852 :: unified-headless-wrapper-builder:uhw_kernel.engine_account_host.make_shared_hook_file :: UNRELATED :: does not prepare the setup box's places
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.render_setup_places :: rs-2947f5a852 :: unified-headless-wrapper-builder:uhw_kernel.rendered_places.list_rendered_places :: UNRELATED :: does not prepare the setup box's places
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.render_setup_places :: rs-2947f5a852 :: unified-headless-wrapper-builder:uhw_kernel.rendered_places.render_worktree :: RELATED :: a part it uses
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.render_setup_places :: rs-2947f5a852 :: unified-headless-wrapper-builder:uhw_kernel.manifest.get_persona_directory :: UNRELATED :: does not prepare the setup box's places
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.render_setup_places :: rs-2947f5a852 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_launch_with_files :: RELATED :: renders the real files at launch, where this holds their places before setup
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.render_setup_places :: rs-2947f5a852 :: unified-headless-wrapper-builder:uhw_kernel.rendered_places.refuse_failed_write :: UNRELATED :: does not prepare the setup box's places
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.render_setup_places :: rs-2947f5a852 :: unified-headless-wrapper-builder:uhw_kernel.rendered_places.RenderRefused :: UNRELATED :: does not prepare the setup box's places
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.render_setup_places :: rs-2947f5a852 :: unified-headless-wrapper-builder:uhw_kernel.worktree.create_worktree :: UNRELATED :: does not prepare the setup box's places
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.render_setup_places :: rs-2947f5a852 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.provision :: UNRELATED :: does not prepare the setup box's places
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.render_setup_places :: rs-2947f5a852 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.__init__ :: UNRELATED :: does not prepare the setup box's places
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.render_setup_places :: rs-2947f5a852 :: unified-headless-wrapper-builder:uhw_kernel.launch.build_launch :: UNRELATED :: does not prepare the setup box's places
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.render_setup_places :: rs-2947f5a852 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.play :: UNRELATED :: does not prepare the setup box's places
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.render_setup_places :: rs-2947f5a852 :: unified-headless-wrapper-builder:uhw_kernel.manifest.write_rendered_manifest :: UNRELATED :: does not prepare the setup box's places
RULING unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.render_setup_places :: DISTINCT it makes the persona's folder and the protected places the setup box binds, before the box is built :: reuse-receipt: 869bbf6f712bdc95 :: search: rs-2947f5a852
REUSE-OUTCOME 869bbf6f712bdc95 :: rs-2947f5a852 :: WROTE_NEW the body calls make_hook_file_before_launch, whose docstring and this one name the tmux folder :: bbacdbaa-f78f-48b6-b077-7e22f9530b83#diff
```

## `persona_host.PersonaHost.build_session`

Looked up by Tiberius, worktree on `313f07d` (`7c3122a` plus the flush change). Rulings rest on the source.

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_session :: rs-5449163230 :: unified-headless-wrapper-builder:uhw_kernel.inbox.Inbox.rebuild_ledger :: RELATED :: a part it uses
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_session :: rs-5449163230 :: unified-headless-wrapper-builder:uhw_kernel.inbox.Ledger.load :: UNRELATED :: does not build a session
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_session :: rs-5449163230 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.keep_queue :: UNRELATED :: does not build a session
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_session :: rs-5449163230 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.release_descriptors :: UNRELATED :: does not build a session
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_session :: rs-5449163230 :: unified-headless-wrapper-builder:uhw_kernel.lifecycle.CrashGuard.record :: UNRELATED :: does not build a session
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_session :: rs-5449163230 :: unified-headless-wrapper-builder:uhw_kernel.inbox.Ledger :: UNRELATED :: does not build a session
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_session :: rs-5449163230 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.record_crash :: UNRELATED :: does not build a session
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_session :: rs-5449163230 :: unified-headless-wrapper-builder:uhw_kernel.session_log.SessionLog.open_segment :: RELATED :: used through the log it starts
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_session :: rs-5449163230 :: unified-headless-wrapper-builder:uhw_kernel.session.SessionCollaborators :: RELATED :: it builds these
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_session :: rs-5449163230 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.provision :: RELATED :: a caller
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_session :: rs-5449163230 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.launch :: RELATED :: starts what this builds
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_session :: rs-5449163230 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.begin_respin :: RELATED :: a caller
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_session :: rs-5449163230 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not build a session
RULING unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_session :: DISTINCT it builds and registers the unstarted session of one persona with its log, inbox and collaborators, which no other function does :: reuse-receipt: a3fd760a56836b88 :: search: rs-5449163230
REUSE-OUTCOME a3fd760a56836b88 :: rs-5449163230 :: WROTE_NEW a trial's main checkout is the run's own repository :: 35318477-f93d-41a9-9b91-3202078f141b#diff
```

## `persona_host.PersonaHost.make_hook_file_before_launch`

Looked up by Tiberius, worktree on `313f07d` (`7c3122a` plus the flush change). Rulings rest on the source.

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.make_hook_file_before_launch :: rs-28489dac07 :: unified-headless-wrapper-builder:uhw_kernel.engine_account_host.make_shared_hook_file :: RELATED :: it calls this
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.make_hook_file_before_launch :: rs-28489dac07 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.render_setup_places :: RELATED :: a caller
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.make_hook_file_before_launch :: rs-28489dac07 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_launch_with_files :: RELATED :: a caller
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.make_hook_file_before_launch :: rs-28489dac07 :: unified-headless-wrapper-builder:uhw_kernel.rendered_places.write_whole_file :: UNRELATED :: does not record the hook file's fault
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.make_hook_file_before_launch :: rs-28489dac07 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not record the hook file's fault
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.make_hook_file_before_launch :: rs-28489dac07 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_reread.AdmissionConfigurationReader :: UNRELATED :: does not record the hook file's fault
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.make_hook_file_before_launch :: rs-28489dac07 :: unified-headless-wrapper-builder:uhw_kernel.session.SessionCollaborators :: UNRELATED :: does not record the hook file's fault
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.make_hook_file_before_launch :: rs-28489dac07 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_reread.load_admission_settings :: UNRELATED :: does not record the hook file's fault
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.make_hook_file_before_launch :: rs-28489dac07 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager.__init__ :: UNRELATED :: does not record the hook file's fault
RULING unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.make_hook_file_before_launch :: DISTINCT it makes the shared places through make_shared_hook_file and records a hook fault once for the host :: reuse-receipt: c7a73107e71da487 :: search: rs-28489dac07
REUSE-OUTCOME c7a73107e71da487 :: rs-28489dac07 :: WROTE_NEW its docstring names the tmux folder :: bbacdbaa-f78f-48b6-b077-7e22f9530b83#diff
```
