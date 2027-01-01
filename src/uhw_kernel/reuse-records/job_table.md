# Reuse records of the older functions of `job_table`

Reviewer: Rachel. Head read: `15ae6d7`. Rulings rest on the source; no capability page was read.

## `job_table.JobTable.__init__`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.__init__ :: rs-0c69d1f05e :: unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable :: RELATED :: the class and its builder
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.__init__ :: rs-0c69d1f05e :: unified-headless-wrapper-builder:uhw_kernel.session.Session.get_now :: UNRELATED :: does not set up a job table
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.__init__ :: rs-0c69d1f05e :: unified-headless-wrapper-builder:uhw_kernel.kernel_clock.get_now :: RELATED :: the application clock it uses by default
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.__init__ :: rs-0c69d1f05e :: unified-headless-wrapper-builder:uhw_kernel.job_table.build_job_table :: RELATED :: the class and its builder
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.__init__ :: rs-0c69d1f05e :: unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler :: UNRELATED :: does not set up a job table
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.__init__ :: rs-0c69d1f05e :: unified-headless-wrapper-builder:uhw_kernel.kernel_clock.get_zone :: UNRELATED :: does not set up a job table
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.__init__ :: rs-0c69d1f05e :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_zone :: UNRELATED :: does not set up a job table
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.__init__ :: rs-0c69d1f05e :: unified-headless-wrapper-builder:uhw_kernel.persona_host._Clock.time :: UNRELATED :: does not set up a job table
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.__init__ :: rs-0c69d1f05e :: unified-headless-wrapper-builder:uhw_kernel.quota_keeper.QuotaKeeper.get_moment :: UNRELATED :: does not set up a job table
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.__init__ :: rs-0c69d1f05e :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_application_time :: UNRELATED :: does not set up a job table
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.__init__ :: rs-0c69d1f05e :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not set up a job table
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.__init__ :: rs-0c69d1f05e :: unified-headless-wrapper-builder:uhw_kernel.control_api.create_application :: UNRELATED :: does not set up a job table
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.__init__ :: rs-0c69d1f05e :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.__init__ :: UNRELATED :: does not set up a job table
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.__init__ :: rs-0c69d1f05e :: unified-headless-wrapper-builder:uhw_kernel.session.SessionCollaborators :: UNRELATED :: does not set up a job table
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.__init__ :: rs-0c69d1f05e :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.main :: UNRELATED :: does not set up a job table
RULING unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.__init__ :: DISTINCT it sets up the job table's scheduler, zone, previews, thread runner and clock :: reuse-receipt: 829084d04216ecdf :: search: rs-0c69d1f05e
REUSE-OUTCOME 829084d04216ecdf :: rs-0c69d1f05e :: WROTE_NEW holds the collaborators and an empty forced set :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `job_table.JobTable.describe_jobs`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.describe_jobs :: rs-2d9454df50 :: unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.describe_jobs :: RELATED :: it calls this and does the work there
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.describe_jobs :: rs-2d9454df50 :: unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler :: UNRELATED :: does not describe the table's jobs
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.describe_jobs :: rs-2d9454df50 :: unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.describe_status_jobs :: RELATED :: narrows this list for status
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.describe_jobs :: rs-2d9454df50 :: unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable :: UNRELATED :: does not describe the table's jobs
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.describe_jobs :: rs-2d9454df50 :: unified-headless-wrapper-builder:uhw_kernel.cli.list_jobs :: UNRELATED :: does not describe the table's jobs
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.describe_jobs :: rs-2d9454df50 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_services :: UNRELATED :: does not describe the table's jobs
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.describe_jobs :: rs-2d9454df50 :: unified-headless-wrapper-builder:uhw_kernel.api.find_job_table :: UNRELATED :: does not describe the table's jobs
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.describe_jobs :: rs-2d9454df50 :: unified-headless-wrapper-builder:uhw_kernel.job_table.build_job_table :: UNRELATED :: does not describe the table's jobs
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.describe_jobs :: rs-2d9454df50 :: unified-headless-wrapper-builder:uhw_kernel.jobs.Job :: UNRELATED :: does not describe the table's jobs
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.describe_jobs :: rs-2d9454df50 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not describe the table's jobs
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.describe_jobs :: rs-2d9454df50 :: unified-headless-wrapper-builder:uhw_kernel.control_api.create_application :: UNRELATED :: does not describe the table's jobs
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.describe_jobs :: rs-2d9454df50 :: unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.__init__ :: UNRELATED :: does not describe the table's jobs
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.describe_jobs :: rs-2d9454df50 :: unified-headless-wrapper-builder:uhw_kernel.cli.call_kernel :: UNRELATED :: does not describe the table's jobs
RULING unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.describe_jobs :: DISTINCT it supplies the application's zone to the scheduler's describe_jobs for the table's routes :: reuse-receipt: 892af6363e33ec6b :: search: rs-2d9454df50
REUSE-OUTCOME 892af6363e33ec6b :: rs-2d9454df50 :: WROTE_NEW returns what Scheduler.describe_jobs gives for self.zone :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `job_table.JobTable.describe_status_jobs`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.describe_status_jobs :: rs-de580ba9f8 :: unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.describe_jobs :: RELATED :: builds the full rows underneath
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.describe_status_jobs :: rs-de580ba9f8 :: unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler :: UNRELATED :: does not narrow jobs for status
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.describe_status_jobs :: rs-de580ba9f8 :: unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.describe_jobs :: RELATED :: it calls this for the full rows
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.describe_status_jobs :: rs-de580ba9f8 :: unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable :: UNRELATED :: does not narrow jobs for status
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.describe_status_jobs :: rs-de580ba9f8 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_services :: UNRELATED :: does not narrow jobs for status
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.describe_status_jobs :: rs-de580ba9f8 :: unified-headless-wrapper-builder:uhw_kernel.jobs.Job :: UNRELATED :: does not narrow jobs for status
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.describe_status_jobs :: rs-de580ba9f8 :: unified-headless-wrapper-builder:uhw_kernel.cli.list_jobs :: UNRELATED :: does not narrow jobs for status
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.describe_status_jobs :: rs-de580ba9f8 :: unified-headless-wrapper-builder:uhw_kernel.job_table.build_job_table :: UNRELATED :: does not narrow jobs for status
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.describe_status_jobs :: rs-de580ba9f8 :: unified-headless-wrapper-builder:uhw_kernel.api.find_job_table :: UNRELATED :: does not narrow jobs for status
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.describe_status_jobs :: rs-de580ba9f8 :: unified-headless-wrapper-builder:uhw_kernel.jobs.read_last_run :: UNRELATED :: does not narrow jobs for status
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.describe_status_jobs :: rs-de580ba9f8 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not narrow jobs for status
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.describe_status_jobs :: rs-de580ba9f8 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.release_waiting_respin :: UNRELATED :: does not narrow jobs for status
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.describe_status_jobs :: rs-de580ba9f8 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.write_block :: UNRELATED :: does not narrow jobs for status
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.describe_status_jobs :: rs-de580ba9f8 :: unified-headless-wrapper-builder:uhw_kernel.api.KernelServices :: UNRELATED :: does not narrow jobs for status
RULING unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.describe_status_jobs :: DISTINCT it narrows the job descriptions to the status route's five fields with the skip note, which no other function does :: reuse-receipt: 4f1edb87b1d15dd2 :: search: rs-de580ba9f8
REUSE-OUTCOME 4f1edb87b1d15dd2 :: rs-de580ba9f8 :: WROTE_NEW returns name, last and next run, status and skipped detail :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `job_table.JobTable.preview_run`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.preview_run :: rs-841c7035d3 :: unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable :: UNRELATED :: does not preview a job
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.preview_run :: rs-841c7035d3 :: unified-headless-wrapper-builder:uhw_kernel.job_table.build_log_sweep_actions :: RELATED :: builds the preview handler it runs
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.preview_run :: rs-841c7035d3 :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_sweep :: RELATED :: the classifier under that preview
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.preview_run :: rs-841c7035d3 :: unified-headless-wrapper-builder:uhw_kernel.cli.sweep_logs :: UNRELATED :: does not preview a job
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.preview_run :: rs-841c7035d3 :: unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.__init__ :: UNRELATED :: does not preview a job
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.preview_run :: rs-841c7035d3 :: unified-headless-wrapper-builder:uhw_kernel.job_table.build_job_table :: UNRELATED :: does not preview a job
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.preview_run :: rs-841c7035d3 :: unified-headless-wrapper-builder:uhw_kernel.api.JobRunBody :: UNRELATED :: does not preview a job
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.preview_run :: rs-841c7035d3 :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.SweptFile :: UNRELATED :: does not preview a job
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.preview_run :: rs-841c7035d3 :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.apply_sweep :: UNRELATED :: does not preview a job
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.preview_run :: rs-841c7035d3 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not preview a job
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.preview_run :: rs-841c7035d3 :: unified-headless-wrapper-builder:uhw_kernel.control_api.find_version_refusal :: UNRELATED :: does not preview a job
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.preview_run :: rs-841c7035d3 :: unified-headless-wrapper-builder:uhw_kernel.manifest.build_role_tools :: UNRELATED :: does not preview a job
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.preview_run :: rs-841c7035d3 :: unified-headless-wrapper-builder:uhw_kernel.interrupt_exit.classify_protocol_interrupt :: UNRELATED :: does not preview a job
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.preview_run :: rs-841c7035d3 :: unified-headless-wrapper-builder:uhw_kernel.builtin_tools.find_unknown :: UNRELATED :: does not preview a job
RULING unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.preview_run :: DISTINCT it runs a job's preview in a worker thread after refusing an unknown or preview-less name, which no other function does :: reuse-receipt: 7b59a18311984f5f :: search: rs-841c7035d3
REUSE-OUTCOME 7b59a18311984f5f :: rs-841c7035d3 :: WROTE_NEW returns what apply would delete :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `job_table.JobTable.run_job`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.run_job :: rs-2bc7bd43be :: unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.finish_run :: RELATED :: it calls both
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.run_job :: rs-2bc7bd43be :: unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.force :: RELATED :: begins, runs and finishes a job synchronously, without a worker thread or cancel record
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.run_job :: rs-2bc7bd43be :: unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler :: UNRELATED :: does not run a begun job on a thread
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.run_job :: rs-2bc7bd43be :: unified-headless-wrapper-builder:uhw_kernel.jobs.run_action :: RELATED :: it calls both
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.run_job :: rs-2bc7bd43be :: unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable :: UNRELATED :: does not run a begun job on a thread
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.run_job :: rs-2bc7bd43be :: unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.tick :: UNRELATED :: does not run a begun job on a thread
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.run_job :: rs-2bc7bd43be :: unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.tick :: RELATED :: starts due jobs and does not run one by name
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.run_job :: rs-2bc7bd43be :: unified-headless-wrapper-builder:uhw_kernel.jobs.Job :: UNRELATED :: does not run a begun job on a thread
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.run_job :: rs-2bc7bd43be :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.GuardPool.run_call :: UNRELATED :: does not run a begun job on a thread
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.run_job :: rs-2bc7bd43be :: unified-headless-wrapper-builder:uhw_kernel.cli.run_job :: UNRELATED :: does not run a begun job on a thread
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.run_job :: rs-2bc7bd43be :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_probe :: UNRELATED :: does not run a begun job on a thread
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.run_job :: rs-2bc7bd43be :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not run a begun job on a thread
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.run_job :: rs-2bc7bd43be :: unified-headless-wrapper-builder:uhw_kernel.session_log.SessionLog.close :: UNRELATED :: does not run a begun job on a thread
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.run_job :: rs-2bc7bd43be :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.check_vetting :: UNRELATED :: does not run a begun job on a thread
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.run_job :: rs-2bc7bd43be :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_one_trial :: UNRELATED :: does not run a begun job on a thread
RULING unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.run_job :: DISTINCT it runs a begun job's action in a worker thread and records the end even on cancel, where Scheduler.force runs it on the calling thread :: reuse-receipt: 6e5af1d72bd42bfb :: search: rs-2bc7bd43be
REUSE-OUTCOME 6e5af1d72bd42bfb :: rs-2bc7bd43be :: WROTE_NEW awaits run_action and calls finish_run :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `job_table.JobTable.run_ticks`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.run_ticks :: rs-eebb327c5a :: unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.tick :: RELATED :: it calls this each round
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.run_ticks :: rs-eebb327c5a :: unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable :: UNRELATED :: does not loop the job table's ticks
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.run_ticks :: rs-eebb327c5a :: unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.tick :: RELATED :: runs the due jobs once
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.run_ticks :: rs-eebb327c5a :: unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler :: UNRELATED :: does not loop the job table's ticks
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.run_ticks :: rs-eebb327c5a :: unified-headless-wrapper-builder:uhw_kernel.jobs.Every :: UNRELATED :: does not loop the job table's ticks
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.run_ticks :: rs-eebb327c5a :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.forward_stop :: UNRELATED :: does not loop the job table's ticks
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.run_ticks :: rs-eebb327c5a :: unified-headless-wrapper-builder:uhw_kernel.kernel_clock.get_now :: UNRELATED :: does not loop the job table's ticks
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.run_ticks :: rs-eebb327c5a :: unified-headless-wrapper-builder:uhw_kernel.session.Session.get_now :: UNRELATED :: does not loop the job table's ticks
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.run_ticks :: rs-eebb327c5a :: unified-headless-wrapper-builder:uhw_kernel.jobs.Every.find_next_after :: UNRELATED :: does not loop the job table's ticks
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.run_ticks :: rs-eebb327c5a :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.serve_kernel :: UNRELATED :: does not loop the job table's ticks
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.run_ticks :: rs-eebb327c5a :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not loop the job table's ticks
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.run_ticks :: rs-eebb327c5a :: unified-headless-wrapper-builder:uhw_kernel.card_poster.CardPoster.wait_for_posts :: UNRELATED :: does not loop the job table's ticks
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.run_ticks :: rs-eebb327c5a :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager.print_configuration_to_stdout :: UNRELATED :: does not loop the job table's ticks
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.run_ticks :: rs-eebb327c5a :: unified-headless-wrapper-builder:uhw_kernel.settings_digest.find_changed_names :: UNRELATED :: does not loop the job table's ticks
RULING unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.run_ticks :: DISTINCT it is the table's timed loop, which no other function does :: reuse-receipt: 49cb9caeef31918f :: search: rs-eebb327c5a
REUSE-OUTCOME 49cb9caeef31918f :: rs-eebb327c5a :: WROTE_NEW ticks at once and every thirty seconds until stop :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `job_table.JobTable.start_forced_run`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.start_forced_run :: rs-8afaab0ef5 :: unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.begin_run :: RELATED :: it calls these
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.start_forced_run :: rs-8afaab0ef5 :: unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable :: UNRELATED :: does not start a forced run as a task
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.start_forced_run :: rs-8afaab0ef5 :: unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.force :: RELATED :: the synchronous forced run, which cannot answer before the end
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.start_forced_run :: rs-8afaab0ef5 :: unified-headless-wrapper-builder:uhw_kernel.cli.force_job :: RELATED :: the command line side of the same request
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.start_forced_run :: rs-8afaab0ef5 :: unified-headless-wrapper-builder:uhw_kernel.cli.run_job :: UNRELATED :: does not start a forced run as a task
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.start_forced_run :: rs-8afaab0ef5 :: unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler :: UNRELATED :: does not start a forced run as a task
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.start_forced_run :: rs-8afaab0ef5 :: unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.is_running :: RELATED :: it calls these
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.start_forced_run :: rs-8afaab0ef5 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_on_loop :: UNRELATED :: does not start a forced run as a task
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.start_forced_run :: rs-8afaab0ef5 :: unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.tick :: UNRELATED :: does not start a forced run as a task
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.start_forced_run :: rs-8afaab0ef5 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not start a forced run as a task
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.start_forced_run :: rs-8afaab0ef5 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager.__init__ :: UNRELATED :: does not start a forced run as a task
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.start_forced_run :: rs-8afaab0ef5 :: unified-headless-wrapper-builder:uhw_kernel.card_poster.CardPoster.begin_serving :: UNRELATED :: does not start a forced run as a task
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.start_forced_run :: rs-8afaab0ef5 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.serve_kernel :: UNRELATED :: does not start a forced run as a task
RULING unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.start_forced_run :: DISTINCT it claims a forced run on the loop and starts its task, which Scheduler.force does synchronously instead :: reuse-receipt: 8c412590f02e566f :: search: rs-8afaab0ef5
REUSE-OUTCOME 8c412590f02e566f :: rs-8afaab0ef5 :: WROTE_NEW refuses unknown or running jobs, begins the run and holds the task :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `job_table.JobTable.tick`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.tick :: rs-b20d669e92 :: unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler :: UNRELATED :: does not tick the table on threads
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.tick :: rs-b20d669e92 :: unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable :: UNRELATED :: does not tick the table on threads
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.tick :: rs-b20d669e92 :: unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.tick :: RELATED :: the synchronous tick over the same scheduler, which would block the loop
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.tick :: rs-b20d669e92 :: unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.list_due_jobs :: RELATED :: tell which jobs are due
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.tick :: rs-b20d669e92 :: unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.force :: UNRELATED :: does not tick the table on threads
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.tick :: rs-b20d669e92 :: unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.run_ticks :: RELATED :: its caller
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.tick :: rs-b20d669e92 :: unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.is_running :: UNRELATED :: does not tick the table on threads
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.tick :: rs-b20d669e92 :: unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.is_due :: RELATED :: tell which jobs are due
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.tick :: rs-b20d669e92 :: unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.__init__ :: UNRELATED :: does not tick the table on threads
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.tick :: rs-b20d669e92 :: unified-headless-wrapper-builder:uhw_kernel.jobs.Job :: UNRELATED :: does not tick the table on threads
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.tick :: rs-b20d669e92 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager._override_configuration :: UNRELATED :: does not tick the table on threads
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.tick :: rs-b20d669e92 :: unified-headless-wrapper-builder:uhw_kernel.card_poster.CardPoster.wait_for_posts :: UNRELATED :: does not tick the table on threads
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.tick :: rs-b20d669e92 :: unified-headless-wrapper-builder:uhw_kernel.api.start_after_reply :: UNRELATED :: does not tick the table on threads
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.tick :: rs-b20d669e92 :: unified-headless-wrapper-builder:uhw_kernel.card_poster.CardPoster.post_card :: UNRELATED :: does not tick the table on threads
RULING unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.tick :: DISTINCT it runs the due jobs on worker threads one after another, where Scheduler.tick runs them on the calling thread :: reuse-receipt: 859bdac013c41fde :: search: rs-b20d669e92
REUSE-OUTCOME 859bdac013c41fde :: rs-b20d669e92 :: WROTE_NEW skips a running job with a record and returns each job's ok :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `job_table.JobTable.wait_for_forced_runs`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.wait_for_forced_runs :: rs-12d91f5640 :: unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable :: UNRELATED :: does not wait for the table's forced runs
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.wait_for_forced_runs :: rs-12d91f5640 :: unified-headless-wrapper-builder:uhw_kernel.cli.wait_for_job :: RELATED :: polls one job from the command line over the socket
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.wait_for_forced_runs :: rs-12d91f5640 :: unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.is_running :: UNRELATED :: does not wait for the table's forced runs
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.wait_for_forced_runs :: rs-12d91f5640 :: unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.finish_run :: UNRELATED :: does not wait for the table's forced runs
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.wait_for_forced_runs :: rs-12d91f5640 :: unified-headless-wrapper-builder:uhw_kernel.api.find_job_table :: UNRELATED :: does not wait for the table's forced runs
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.wait_for_forced_runs :: rs-12d91f5640 :: unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.describe_jobs :: UNRELATED :: does not wait for the table's forced runs
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.wait_for_forced_runs :: rs-12d91f5640 :: unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.run_ticks :: UNRELATED :: does not wait for the table's forced runs
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.wait_for_forced_runs :: rs-12d91f5640 :: unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler :: UNRELATED :: does not wait for the table's forced runs
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.wait_for_forced_runs :: rs-12d91f5640 :: unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.run_job :: RELATED :: the run each of these tasks makes
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.wait_for_forced_runs :: rs-12d91f5640 :: unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.tick :: UNRELATED :: does not wait for the table's forced runs
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.wait_for_forced_runs :: rs-12d91f5640 :: unified-headless-wrapper-builder:uhw_kernel.card_poster.CardPoster.abandon_pending :: UNRELATED :: does not wait for the table's forced runs
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.wait_for_forced_runs :: rs-12d91f5640 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.singleton :: UNRELATED :: does not wait for the table's forced runs
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.wait_for_forced_runs :: rs-12d91f5640 :: unified-headless-wrapper-builder:uhw_kernel.kept_lines.build_record :: UNRELATED :: does not wait for the table's forced runs
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.wait_for_forced_runs :: rs-12d91f5640 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_entry_points :: UNRELATED :: does not wait for the table's forced runs
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.wait_for_forced_runs :: rs-12d91f5640 :: unified-headless-wrapper-builder:uhw_kernel.log.mapper.map_record :: UNRELATED :: does not wait for the table's forced runs
RULING unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.wait_for_forced_runs :: DISTINCT it awaits the forced runs the table holds at the kernel's stop, which no other function does :: reuse-receipt: 3c1aa837f7a0fba3 :: search: rs-12d91f5640
REUSE-OUTCOME 3c1aa837f7a0fba3 :: rs-12d91f5640 :: WROTE_NEW gathers the forced tasks :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `job_table.build_job_table`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.build_job_table :: rs-904e407271 :: unified-headless-wrapper-builder:uhw_kernel.jobs.read_last_run :: RELATED :: parts it calls
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.build_job_table :: rs-904e407271 :: unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler :: UNRELATED :: does not build the job table
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.build_job_table :: rs-904e407271 :: unified-headless-wrapper-builder:uhw_kernel.job_table.build_log_sweep_actions :: RELATED :: parts it calls
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.build_job_table :: rs-904e407271 :: unified-headless-wrapper-builder:uhw_kernel.job_table.do_nothing_yet :: UNRELATED :: does not build the job table
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.build_job_table :: rs-904e407271 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_kernel_job_actions :: RELATED :: build actions handed to it
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.build_job_table :: rs-904e407271 :: unified-headless-wrapper-builder:uhw_kernel.jobs.write_last_run :: RELATED :: parts it calls
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.build_job_table :: rs-904e407271 :: unified-headless-wrapper-builder:uhw_kernel.jobs.build_default_jobs :: RELATED :: parts it calls
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.build_job_table :: rs-904e407271 :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_sweep :: UNRELATED :: does not build the job table
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.build_job_table :: rs-904e407271 :: unified-headless-wrapper-builder:uhw_kernel.archive_sweep.build_archive_sweep_action :: RELATED :: build actions handed to it
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.build_job_table :: rs-904e407271 :: unified-headless-wrapper-builder:uhw_kernel.file_reading.read_json_object :: UNRELATED :: does not build the job table
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.build_job_table :: rs-904e407271 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.__init__ :: UNRELATED :: does not build the job table
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.build_job_table :: rs-904e407271 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_entry_points :: UNRELATED :: does not build the job table
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.build_job_table :: rs-904e407271 :: unified-headless-wrapper-builder:uhw_kernel.session_log.SessionLog.__init__ :: UNRELATED :: does not build the job table
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.build_job_table :: rs-904e407271 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.prepare_service :: UNRELATED :: does not build the job table
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.build_job_table :: rs-904e407271 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.read_evidence :: UNRELATED :: does not build the job table
RULING unified-headless-wrapper-builder:uhw_kernel.job_table.build_job_table :: DISTINCT it assembles the kernel's job table from the actions, switches and last-run file, which no other function does :: reuse-receipt: 4276a0d819ee2556 :: search: rs-904e407271
REUSE-OUTCOME 4276a0d819ee2556 :: rs-904e407271 :: WROTE_NEW returns a JobTable over a Scheduler :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `job_table.build_log_sweep_actions`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.build_log_sweep_actions :: rs-345b733968 :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_sweep :: RELATED :: the sweep functions it wraps
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.build_log_sweep_actions :: rs-345b733968 :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.apply_sweep :: RELATED :: the sweep functions it wraps
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.build_log_sweep_actions :: rs-345b733968 :: unified-headless-wrapper-builder:uhw_kernel.job_table.build_job_table :: RELATED :: its caller
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.build_log_sweep_actions :: rs-345b733968 :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_persona_folder :: UNRELATED :: does not build the log sweep's actions
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.build_log_sweep_actions :: rs-345b733968 :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_segments :: UNRELATED :: does not build the log sweep's actions
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.build_log_sweep_actions :: rs-345b733968 :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.SweptFile :: UNRELATED :: does not build the log sweep's actions
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.build_log_sweep_actions :: rs-345b733968 :: unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.preview_run :: UNRELATED :: does not build the log sweep's actions
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.build_log_sweep_actions :: rs-345b733968 :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_whole_folder :: UNRELATED :: does not build the log sweep's actions
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.build_log_sweep_actions :: rs-345b733968 :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.SweepRow.build_record_data :: UNRELATED :: does not build the log sweep's actions
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.build_log_sweep_actions :: rs-345b733968 :: unified-headless-wrapper-builder:uhw_kernel.job_table.run_on_loop :: RELATED :: it uses this to read the registry
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.build_log_sweep_actions :: rs-345b733968 :: unified-headless-wrapper-builder:uhw_kernel.archive_sweep.classify_archive :: UNRELATED :: does not build the log sweep's actions
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.build_log_sweep_actions :: rs-345b733968 :: unified-headless-wrapper-builder:uhw_kernel.archive_sweep.sweep_archive :: UNRELATED :: does not build the log sweep's actions
RULING unified-headless-wrapper-builder:uhw_kernel.job_table.build_log_sweep_actions :: DISTINCT it binds the log sweep's classifier and deleter to the loop and registry as the job's apply and preview :: reuse-receipt: 3ae2fe3f580fb525 :: search: rs-345b733968
REUSE-OUTCOME 3ae2fe3f580fb525 :: rs-345b733968 :: WROTE_NEW returns the two actions :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `job_table.do_nothing_yet`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.do_nothing_yet :: rs-2edf63f191 :: unified-headless-wrapper-builder:uhw_kernel.job_table.build_job_table :: UNRELATED :: does not stand in for an unbuilt job
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.do_nothing_yet :: rs-2edf63f191 :: unified-headless-wrapper-builder:uhw_kernel.jobs.Job :: UNRELATED :: does not stand in for an unbuilt job
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.do_nothing_yet :: rs-2edf63f191 :: unified-headless-wrapper-builder:uhw_kernel.jobs.run_action :: UNRELATED :: does not stand in for an unbuilt job
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.do_nothing_yet :: rs-2edf63f191 :: unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler :: UNRELATED :: does not stand in for an unbuilt job
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.do_nothing_yet :: rs-2edf63f191 :: unified-headless-wrapper-builder:uhw_kernel.jobs.build_default_jobs :: UNRELATED :: does not stand in for an unbuilt job
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.do_nothing_yet :: rs-2edf63f191 :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_sweep :: UNRELATED :: does not stand in for an unbuilt job
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.do_nothing_yet :: rs-2edf63f191 :: unified-headless-wrapper-builder:uhw_kernel.job_table.report_unwired :: RELATED :: the like placeholder that reports a failure for an action not handed in
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.do_nothing_yet :: rs-2edf63f191 :: unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.finish_run :: UNRELATED :: does not stand in for an unbuilt job
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.do_nothing_yet :: rs-2edf63f191 :: unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.tick :: UNRELATED :: does not stand in for an unbuilt job
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.do_nothing_yet :: rs-2edf63f191 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_for_vetting :: UNRELATED :: does not stand in for an unbuilt job
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.do_nothing_yet :: rs-2edf63f191 :: unified-headless-wrapper-builder:uhw_kernel.launch_outcome.get_reason :: UNRELATED :: does not stand in for an unbuilt job
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.do_nothing_yet :: rs-2edf63f191 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not stand in for an unbuilt job
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.do_nothing_yet :: rs-2edf63f191 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.serve_kernel :: UNRELATED :: does not stand in for an unbuilt job
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.do_nothing_yet :: rs-2edf63f191 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.__init__ :: UNRELATED :: does not stand in for an unbuilt job
RULING unified-headless-wrapper-builder:uhw_kernel.job_table.do_nothing_yet :: DISTINCT it is the action of a job this phase does not build, reporting ok and skipped :: reuse-receipt: 4361c406022764fc :: search: rs-2edf63f191
REUSE-OUTCOME 4361c406022764fc :: rs-2edf63f191 :: WROTE_NEW returns the skipped words :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `job_table.report_unwired`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.report_unwired :: rs-e15660a3fa :: unified-headless-wrapper-builder:uhw_kernel.job_table.build_job_table :: RELATED :: its caller
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.report_unwired :: rs-e15660a3fa :: unified-headless-wrapper-builder:uhw_kernel.jobs.run_action :: RELATED :: runs an action and records what it returns
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.report_unwired :: rs-e15660a3fa :: unified-headless-wrapper-builder:uhw_kernel.archive_sweep.sweep_archive :: UNRELATED :: does not report an unwired action
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.report_unwired :: rs-e15660a3fa :: unified-headless-wrapper-builder:uhw_kernel.archive_sweep.build_archive_sweep_action :: UNRELATED :: does not report an unwired action
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.report_unwired :: rs-e15660a3fa :: unified-headless-wrapper-builder:uhw_kernel.kernel_errors.KernelError :: UNRELATED :: does not report an unwired action
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.report_unwired :: rs-e15660a3fa :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_kernel_job_actions :: UNRELATED :: does not report an unwired action
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.report_unwired :: rs-e15660a3fa :: unified-headless-wrapper-builder:uhw_kernel.jobs.Job :: UNRELATED :: does not report an unwired action
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.report_unwired :: rs-e15660a3fa :: unified-headless-wrapper-builder:uhw_kernel.jobs.build_default_jobs :: UNRELATED :: does not report an unwired action
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.report_unwired :: rs-e15660a3fa :: unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler.force :: UNRELATED :: does not report an unwired action
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.report_unwired :: rs-e15660a3fa :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.apply_memento_verify :: UNRELATED :: does not report an unwired action
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.report_unwired :: rs-e15660a3fa :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_start_card :: UNRELATED :: does not report an unwired action
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.report_unwired :: rs-e15660a3fa :: unified-headless-wrapper-builder:uhw_kernel.lifecycle.find_names_to_release :: UNRELATED :: does not report an unwired action
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.report_unwired :: rs-e15660a3fa :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.prepare_service :: UNRELATED :: does not report an unwired action
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.report_unwired :: rs-e15660a3fa :: unified-headless-wrapper-builder:uhw_kernel.manifest.fill_text :: UNRELATED :: does not report an unwired action
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.report_unwired :: rs-e15660a3fa :: unified-headless-wrapper-builder:uhw_kernel.reported_model.compare_with_request :: UNRELATED :: does not report an unwired action
RULING unified-headless-wrapper-builder:uhw_kernel.job_table.report_unwired :: DISTINCT it is the placeholder that fails when an action built elsewhere was not handed to the table :: reuse-receipt: 6975a121b1aa30a1 :: search: rs-e15660a3fa
REUSE-OUTCOME 6975a121b1aa30a1 :: rs-e15660a3fa :: WROTE_NEW returns ok false with the words :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `job_table.run_on_loop`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.run_on_loop :: rs-dc72263c14 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_on_loop :: RELATED :: the host's wrapper, which calls this when it is off the loop
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.run_on_loop :: rs-dc72263c14 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not call a function on the loop from a thread
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.run_on_loop :: rs-dc72263c14 :: unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.__init__ :: UNRELATED :: does not call a function on the loop from a thread
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.run_on_loop :: rs-dc72263c14 :: unified-headless-wrapper-builder:uhw_kernel.api.KernelServices :: UNRELATED :: does not call a function on the loop from a thread
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.run_on_loop :: rs-dc72263c14 :: unified-headless-wrapper-builder:uhw_kernel.builtin_tools.map_tool_call :: UNRELATED :: does not call a function on the loop from a thread
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.run_on_loop :: rs-dc72263c14 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_gate_call :: UNRELATED :: does not call a function on the loop from a thread
RULING unified-headless-wrapper-builder:uhw_kernel.job_table.run_on_loop :: DISTINCT it is the thread-to-loop call that waits for the result, which the host's method of the same name calls :: reuse-receipt: cdac2ab8c7d1a7d9 :: search: rs-dc72263c14
REUSE-OUTCOME cdac2ab8c7d1a7d9 :: rs-dc72263c14 :: WROTE_NEW runs the function on the loop and returns its result :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```
