# Reuse records of the older functions of `jobs`

Reviewer: Rachel. Head read: `15ae6d7`. Rulings rest on the source; no capability page was read.

## `jobs.Daily.describe_cadence`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Daily.describe_cadence :: rs-1971cc9403 :: unified-headless-wrapper-builder:uhw_kernel.jobs.Daily :: RELATED :: the class it belongs to
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Daily.describe_cadence :: rs-1971cc9403 :: unified-headless-wrapper-builder:uhw_kernel.kernel_clock.get_now :: UNRELATED :: does not describe a daily cadence
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Daily.describe_cadence :: rs-1971cc9403 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.get_now :: UNRELATED :: does not describe a daily cadence
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Daily.describe_cadence :: rs-1971cc9403 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_application_time :: UNRELATED :: does not describe a daily cadence
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Daily.describe_cadence :: rs-1971cc9403 :: unified-headless-wrapper-builder:uhw_kernel.inbox.format_clock :: UNRELATED :: does not describe a daily cadence
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Daily.describe_cadence :: rs-1971cc9403 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.get_clock_words :: UNRELATED :: does not describe a daily cadence
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Daily.describe_cadence :: rs-1971cc9403 :: unified-headless-wrapper-builder:uhw_kernel.kernel_clock.format_precise_time :: UNRELATED :: does not describe a daily cadence
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Daily.describe_cadence :: rs-1971cc9403 :: unified-headless-wrapper-builder:uhw_kernel.quota_keeper.QuotaKeeper.get_clock_words :: UNRELATED :: does not describe a daily cadence
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Daily.describe_cadence :: rs-1971cc9403 :: unified-headless-wrapper-builder:uhw_kernel.kernel_clock.format_time :: UNRELATED :: does not describe a daily cadence
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Daily.describe_cadence :: rs-1971cc9403 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_memento_verify_cadence :: RELATED :: reads a cadence from the host for one job
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Daily.describe_cadence :: rs-1971cc9403 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not describe a daily cadence
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Daily.describe_cadence :: rs-1971cc9403 :: unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.describe_jobs :: UNRELATED :: does not describe a daily cadence
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Daily.describe_cadence :: rs-1971cc9403 :: unified-headless-wrapper-builder:uhw_kernel.api.KernelServices :: UNRELATED :: does not describe a daily cadence
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Daily.describe_cadence :: rs-1971cc9403 :: unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.__init__ :: UNRELATED :: does not describe a daily cadence
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Daily.describe_cadence :: rs-1971cc9403 :: unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.describe_jobs :: UNRELATED :: does not describe a daily cadence
RULING unified-headless-wrapper-builder:uhw_kernel.jobs.Daily.describe_cadence :: DISTINCT it words a daily cadence, the Daily half of the cadence interface :: reuse-receipt: 2096ad4870f28103 :: search: rs-1971cc9403
REUSE-OUTCOME 2096ad4870f28103 :: rs-1971cc9403 :: WROTE_NEW returns daily at HH:MM :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `jobs.Every.describe_cadence`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Every.describe_cadence :: rs-da9da32c53 :: unified-headless-wrapper-builder:uhw_kernel.jobs.Every :: RELATED :: the class it belongs to
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Every.describe_cadence :: rs-da9da32c53 :: unified-headless-wrapper-builder:uhw_kernel.jobs.Job :: UNRELATED :: does not describe an interval cadence
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Every.describe_cadence :: rs-da9da32c53 :: unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.describe_jobs :: RELATED :: calls a cadence's description
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Every.describe_cadence :: rs-da9da32c53 :: unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.describe_jobs :: UNRELATED :: does not describe an interval cadence
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Every.describe_cadence :: rs-da9da32c53 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_memento_verify_cadence :: UNRELATED :: does not describe an interval cadence
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Every.describe_cadence :: rs-da9da32c53 :: unified-headless-wrapper-builder:uhw_kernel.cli.format_job :: UNRELATED :: does not describe an interval cadence
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Every.describe_cadence :: rs-da9da32c53 :: unified-headless-wrapper-builder:uhw_kernel.jobs.build_default_jobs :: UNRELATED :: does not describe an interval cadence
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Every.describe_cadence :: rs-da9da32c53 :: unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable :: UNRELATED :: does not describe an interval cadence
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Every.describe_cadence :: rs-da9da32c53 :: unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.run_ticks :: UNRELATED :: does not describe an interval cadence
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Every.describe_cadence :: rs-da9da32c53 :: unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler :: UNRELATED :: does not describe an interval cadence
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Every.describe_cadence :: rs-da9da32c53 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not describe an interval cadence
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Every.describe_cadence :: rs-da9da32c53 :: unified-headless-wrapper-builder:uhw_kernel.kept_lines.build_record :: UNRELATED :: does not describe an interval cadence
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Every.describe_cadence :: rs-da9da32c53 :: unified-headless-wrapper-builder:uhw_kernel.session.SessionCollaborators :: UNRELATED :: does not describe an interval cadence
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Every.describe_cadence :: rs-da9da32c53 :: unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.__init__ :: UNRELATED :: does not describe an interval cadence
RULING unified-headless-wrapper-builder:uhw_kernel.jobs.Every.describe_cadence :: DISTINCT it words an interval cadence, the Every half of the cadence interface :: reuse-receipt: 6806032d252617a7 :: search: rs-da9da32c53
REUSE-OUTCOME 6806032d252617a7 :: rs-da9da32c53 :: WROTE_NEW returns every N s :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `jobs.Scheduler.begin_run`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.begin_run :: rs-ad38c2de69 :: unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.start_forced_run :: RELATED :: its callers
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.begin_run :: rs-ad38c2de69 :: unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.force :: RELATED :: its callers
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.begin_run :: rs-ad38c2de69 :: unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler :: UNRELATED :: does not begin a job's run
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.begin_run :: rs-ad38c2de69 :: unified-headless-wrapper-builder:uhw_kernel.persona_host._Clock.monotonic :: UNRELATED :: does not begin a job's run
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.begin_run :: rs-ad38c2de69 :: unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable :: UNRELATED :: does not begin a job's run
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.begin_run :: rs-ad38c2de69 :: unified-headless-wrapper-builder:uhw_kernel.job_table.JobUnknown :: UNRELATED :: does not begin a job's run
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.begin_run :: rs-ad38c2de69 :: unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.is_running :: RELATED :: only reads the running set
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.begin_run :: rs-ad38c2de69 :: unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.tick :: UNRELATED :: does not begin a job's run
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.begin_run :: rs-ad38c2de69 :: unified-headless-wrapper-builder:uhw_kernel.cli.run_job :: UNRELATED :: does not begin a job's run
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.begin_run :: rs-ad38c2de69 :: unified-headless-wrapper-builder:uhw_kernel.cli.force_job :: UNRELATED :: does not begin a job's run
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.begin_run :: rs-ad38c2de69 :: unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.__init__ :: UNRELATED :: does not begin a job's run
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.begin_run :: rs-ad38c2de69 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.serve_kernel :: UNRELATED :: does not begin a job's run
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.begin_run :: rs-ad38c2de69 :: unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.finish_run :: UNRELATED :: does not begin a job's run
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.begin_run :: rs-ad38c2de69 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.handle_event :: UNRELATED :: does not begin a job's run
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.begin_run :: rs-ad38c2de69 :: unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.__init__ :: UNRELATED :: does not begin a job's run
RULING unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.begin_run :: DISTINCT it claims a job as running, writes job.started and returns the start mark, which the sync and threaded runs share :: reuse-receipt: d97077ad96d120f0 :: search: rs-ad38c2de69
REUSE-OUTCOME d97077ad96d120f0 :: rs-ad38c2de69 :: WROTE_NEW marks running and records the start :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `jobs.Scheduler.describe_jobs`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.describe_jobs :: rs-0667d761fb :: unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.describe_jobs :: RELATED :: passes the zone to this
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.describe_jobs :: rs-0667d761fb :: unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler :: UNRELATED :: does not describe the scheduler's jobs
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.describe_jobs :: rs-0667d761fb :: unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.describe_status_jobs :: RELATED :: narrows its result
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.describe_jobs :: rs-0667d761fb :: unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable :: UNRELATED :: does not describe the scheduler's jobs
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.describe_jobs :: rs-0667d761fb :: unified-headless-wrapper-builder:uhw_kernel.cli.list_jobs :: RELATED :: prints it at the command line
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.describe_jobs :: rs-0667d761fb :: unified-headless-wrapper-builder:uhw_kernel.kernel_clock.format_time :: UNRELATED :: does not describe the scheduler's jobs
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.describe_jobs :: rs-0667d761fb :: unified-headless-wrapper-builder:uhw_kernel.jobs.Every.find_next_after :: UNRELATED :: does not describe the scheduler's jobs
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.describe_jobs :: rs-0667d761fb :: unified-headless-wrapper-builder:uhw_kernel.jobs.Daily.find_next_after :: UNRELATED :: does not describe the scheduler's jobs
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.describe_jobs :: rs-0667d761fb :: unified-headless-wrapper-builder:uhw_kernel.jobs.Job :: UNRELATED :: does not describe the scheduler's jobs
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.describe_jobs :: rs-0667d761fb :: unified-headless-wrapper-builder:uhw_kernel.api.find_job_table :: UNRELATED :: does not describe the scheduler's jobs
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.describe_jobs :: rs-0667d761fb :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not describe the scheduler's jobs
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.describe_jobs :: rs-0667d761fb :: unified-headless-wrapper-builder:uhw_kernel.control_api.create_application :: UNRELATED :: does not describe the scheduler's jobs
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.describe_jobs :: rs-0667d761fb :: unified-headless-wrapper-builder:uhw_kernel.cli.call_kernel :: UNRELATED :: does not describe the scheduler's jobs
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.describe_jobs :: rs-0667d761fb :: unified-headless-wrapper-builder:uhw_kernel.inbox.is_same_day :: UNRELATED :: does not describe the scheduler's jobs
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.describe_jobs :: rs-0667d761fb :: unified-headless-wrapper-builder:uhw_kernel.jobs.write_last_run :: UNRELATED :: does not describe the scheduler's jobs
RULING unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.describe_jobs :: DISTINCT it builds the full description of every job from the scheduler's state, which the table only passes through :: reuse-receipt: ec5d2d86aed4bd05 :: search: rs-0667d761fb
REUSE-OUTCOME ec5d2d86aed4bd05 :: rs-0667d761fb :: WROTE_NEW returns one dictionary per job :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `jobs.Scheduler.finish_run`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.finish_run :: rs-2857405ebf :: unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler :: UNRELATED :: does not finish a job's run
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.finish_run :: rs-2857405ebf :: unified-headless-wrapper-builder:uhw_kernel.jobs.write_last_run :: RELATED :: writes the file it persists through
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.finish_run :: rs-2857405ebf :: unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.run_job :: RELATED :: its callers
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.finish_run :: rs-2857405ebf :: unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.write :: UNRELATED :: does not finish a job's run
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.finish_run :: rs-2857405ebf :: unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.force :: RELATED :: its callers
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.finish_run :: rs-2857405ebf :: unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.__init__ :: UNRELATED :: does not finish a job's run
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.finish_run :: rs-2857405ebf :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not finish a job's run
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.finish_run :: rs-2857405ebf :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.serve_kernel :: UNRELATED :: does not finish a job's run
RULING unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.finish_run :: DISTINCT it ends a run: clears the mark, stores and persists the result and writes job.finished :: reuse-receipt: 69434687e1c14d12 :: search: rs-2857405ebf
REUSE-OUTCOME 69434687e1c14d12 :: rs-2857405ebf :: WROTE_NEW records the end of a begun run :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `jobs.Scheduler.is_due`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.is_due :: rs-5cce02ffc3 :: unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler :: UNRELATED :: does not say whether a job is due
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.is_due :: rs-5cce02ffc3 :: unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.describe_jobs :: UNRELATED :: does not say whether a job is due
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.is_due :: rs-5cce02ffc3 :: unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.list_due_jobs :: RELATED :: callers that select due jobs
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.is_due :: rs-5cce02ffc3 :: unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.describe_jobs :: UNRELATED :: does not say whether a job is due
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.is_due :: rs-5cce02ffc3 :: unified-headless-wrapper-builder:uhw_kernel.jobs.Job :: UNRELATED :: does not say whether a job is due
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.is_due :: rs-5cce02ffc3 :: unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.describe_status_jobs :: UNRELATED :: does not say whether a job is due
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.is_due :: rs-5cce02ffc3 :: unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable :: UNRELATED :: does not say whether a job is due
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.is_due :: rs-5cce02ffc3 :: unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.tick :: RELATED :: callers that select due jobs
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.is_due :: rs-5cce02ffc3 :: unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.tick :: RELATED :: callers that select due jobs
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.is_due :: rs-5cce02ffc3 :: unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.__init__ :: UNRELATED :: does not say whether a job is due
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.is_due :: rs-5cce02ffc3 :: unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.__init__ :: UNRELATED :: does not say whether a job is due
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.is_due :: rs-5cce02ffc3 :: unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.run_job :: UNRELATED :: does not say whether a job is due
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.is_due :: rs-5cce02ffc3 :: unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.start_forced_run :: UNRELATED :: does not say whether a job is due
RULING unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.is_due :: DISTINCT it decides whether one job is due by its cadence and last run, which no other method does :: reuse-receipt: 3e04c677feb5314a :: search: rs-5cce02ffc3
REUSE-OUTCOME 3e04c677feb5314a :: rs-5cce02ffc3 :: WROTE_NEW returns True for an enabled job never run or past its next time :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `jobs.Scheduler.is_running`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.is_running :: rs-2177fadef1 :: unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.describe_jobs :: UNRELATED :: does not say whether a job is running
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.is_running :: rs-2177fadef1 :: unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.describe_jobs :: UNRELATED :: does not say whether a job is running
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.is_running :: rs-2177fadef1 :: unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler :: UNRELATED :: does not say whether a job is running
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.is_running :: rs-2177fadef1 :: unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable :: UNRELATED :: does not say whether a job is running
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.is_running :: rs-2177fadef1 :: unified-headless-wrapper-builder:uhw_kernel.jobs.Job :: UNRELATED :: does not say whether a job is running
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.is_running :: rs-2177fadef1 :: unified-headless-wrapper-builder:uhw_kernel.api.find_job_table :: UNRELATED :: does not say whether a job is running
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.is_running :: rs-2177fadef1 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.find_previous_run_records :: UNRELATED :: does not say whether a job is running
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.is_running :: rs-2177fadef1 :: unified-headless-wrapper-builder:uhw_kernel.cli.wait_for_job :: UNRELATED :: does not say whether a job is running
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.is_running :: rs-2177fadef1 :: unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.describe_status_jobs :: UNRELATED :: does not say whether a job is running
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.is_running :: rs-2177fadef1 :: unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.tick :: RELATED :: callers that ask it
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.is_running :: rs-2177fadef1 :: unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.run_job :: UNRELATED :: does not say whether a job is running
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.is_running :: rs-2177fadef1 :: unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.list_due_jobs :: RELATED :: callers that ask it
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.is_running :: rs-2177fadef1 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.check_vetting :: UNRELATED :: does not say whether a job is running
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.is_running :: rs-2177fadef1 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_one_trial :: UNRELATED :: does not say whether a job is running
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.is_running :: rs-2177fadef1 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.play :: UNRELATED :: does not say whether a job is running
RULING unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.is_running :: DISTINCT it answers whether one job's run is open, which the running set alone holds :: reuse-receipt: f2efc03d8306b037 :: search: rs-2177fadef1
REUSE-OUTCOME f2efc03d8306b037 :: rs-2177fadef1 :: WROTE_NEW returns membership in the running set :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `jobs.run_action`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.run_action :: rs-aa23e7b904 :: unified-headless-wrapper-builder:uhw_kernel.jobs.Job :: UNRELATED :: does not run a job's action
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.run_action :: rs-aa23e7b904 :: unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.force :: RELATED :: its callers
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.run_action :: rs-aa23e7b904 :: unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.tick :: UNRELATED :: does not run a job's action
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.run_action :: rs-aa23e7b904 :: unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.tick :: UNRELATED :: does not run a job's action
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.run_action :: rs-aa23e7b904 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_on_loop :: UNRELATED :: does not run a job's action
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.run_action :: rs-aa23e7b904 :: unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.run_job :: RELATED :: its callers
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.run_action :: rs-aa23e7b904 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.GuardPool.run_call :: RELATED :: runs a function under a deadline, with no result shape
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.run_action :: rs-aa23e7b904 :: unified-headless-wrapper-builder:uhw_kernel.registry.Registry.admit_spawn :: UNRELATED :: does not run a job's action
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.run_action :: rs-aa23e7b904 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not run a job's action
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.run_action :: rs-aa23e7b904 :: unified-headless-wrapper-builder:uhw_kernel.session.SessionCollaborators :: UNRELATED :: does not run a job's action
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.run_action :: rs-aa23e7b904 :: unified-headless-wrapper-builder:uhw_kernel.lupin_listener.BaseWebSocketListener :: UNRELATED :: does not run a job's action
SEARCHED unified-headless-wrapper-builder:uhw_kernel.jobs.run_action :: rs-aa23e7b904 :: unified-headless-wrapper-builder:uhw_kernel.lupin_sender.send_request :: UNRELATED :: does not run a job's action
RULING unified-headless-wrapper-builder:uhw_kernel.jobs.run_action :: DISTINCT it runs one action and turns its result or exception into detail and ok, which both run paths share :: reuse-receipt: d46f8a9db3d7d4df :: search: rs-aa23e7b904
REUSE-OUTCOME d46f8a9db3d7d4df :: rs-aa23e7b904 :: WROTE_NEW returns the dictionary and the ok flag :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```
