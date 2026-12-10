---
capability: uhw-kernel-job-table
pin_algorithm: py3.10.xb57c13
pins:
  - unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable@60f4fb6b9d
  - unified-headless-wrapper-builder:uhw_kernel.job_table.build_job_table@649d765160
  - unified-headless-wrapper-builder:uhw_kernel.job_table.build_log_sweep_actions@94695300c5
  - unified-headless-wrapper-builder:uhw_kernel.job_table.run_on_loop@aa8933a562
  - unified-headless-wrapper-builder:uhw_kernel.job_table.do_nothing_yet@2f9ed08683
  - unified-headless-wrapper-builder:uhw_kernel.job_table.report_unwired@a7f2efcfcc
  - unified-headless-wrapper-builder:uhw_kernel.job_table.JobUnknown@b08abf346b
  - unified-headless-wrapper-builder:uhw_kernel.job_table.JobAlreadyRunning@3919679310
  - unified-headless-wrapper-builder:uhw_kernel.job_table.DryRunRefused@7f37a0b31c
---
# Kernel jobs: the table on the loop

`uhw_kernel.job_table` connects the scheduler of [[uhw-kernel-jobs]] to the kernel's event loop. Every action runs in a worker thread, so file work never holds up the control API.

- `JobTable` holds the one `Scheduler`. `run_ticks` ticks it once after `READY=1`, as the catch-up, and then every 30 seconds until stop is set.
- `start_forced_run` claims a forced run on the loop before the route answers 202. It raises `JobUnknown` for a name not in the table, and `JobAlreadyRunning` for a job already running.
- `preview_run` is the dry run: what the job would delete now, with no `job.*` record and no change to `last_run`. It raises `DryRunRefused` for any job but `log.sweep`.
- `wait_for_forced_runs` waits for every forced run to end. `describe_jobs` serves `GET /jobs`; `describe_status_jobs` serves `/status`.
- A run cancelled at the kernel's stop ends as failed, and the cancel goes on.

## Building the table
- `build_job_table` builds the table from the five jobs and `<kernel directory>/jobs.json`. Actions handed in replace the defaults.
- `build_log_sweep_actions` returns the `log.sweep` apply and its preview, both on one classifier. Each `log.swept` record is written on the loop.
- `run_on_loop` calls a function on the kernel loop from a worker thread and waits for its result. It must never run on the loop's own thread.
- `do_nothing_yet` is the action of `tree.sweep` and `usage.rollup`; it says the job is not built yet.
- `report_unwired` stands in for an action not handed over. It fails, so a missing action never passes silently.
