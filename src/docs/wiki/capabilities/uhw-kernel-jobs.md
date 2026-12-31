---
capability: uhw-kernel-jobs
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler@f6eac62e56
  - unified-headless-wrapper-builder:uhw_kernel.jobs.Job@db0d2fb9fa
  - unified-headless-wrapper-builder:uhw_kernel.jobs.Daily@e52ec0956a
  - unified-headless-wrapper-builder:uhw_kernel.jobs.Every@5c72e80cb1
  - unified-headless-wrapper-builder:uhw_kernel.jobs.run_action@b5554b7e33
  - unified-headless-wrapper-builder:uhw_kernel.jobs.build_default_jobs@6f3fcc12f3
  - unified-headless-wrapper-builder:uhw_kernel.jobs.read_last_run@b33e1748af
  - unified-headless-wrapper-builder:uhw_kernel.jobs.write_last_run@bb6f329591
---
# Kernel jobs: the scheduler

`uhw_kernel.jobs` schedules the kernel's periodic jobs from one table, using the standard library and the kernel's own modules. The loop that ticks it is in [[uhw-kernel-job-table]].

- `Job` is one row: a name, a cadence, an action and an `enabled` flag. An action takes `now`, returns a detail dictionary and may raise. Its `ok` key defaults to true.
- `Daily` runs once a day at a wall-clock time in the application's zone, which stays fixed across summer time changes. `Every` runs a fixed number of seconds after the last run.
- `Scheduler` holds the table, the persisted `last_run`, and the jobs now running. A job never overlaps itself.
- `Scheduler.tick` runs each due job once, so a missed job runs once however many cadences passed. A job that raises fails and waits for its next cadence.
- It writes `job.started`, `job.finished` and, for a due job found running, `job.skipped`. `describe_jobs` lists every job with its last and next run. A job switched off has no next run, since it never runs.
- `run_action` runs one action and returns its detail and `ok`. An action that raises gives `ok` false and the error text.

## The five jobs and the file
- `build_default_jobs` builds `memento.verify` daily at 03:30, `archive.sweep` daily at 04:00, `log.sweep` and `tree.sweep` hourly, and `usage.rollup` daily at 00:10.
- `read_last_run` reads `jobs.json` with `file_reading.read_json_object`, and returns an empty table when it is missing. It raises `ValueError` for a corrupt file.
- `write_last_run` writes the table whole, through `write_whole_file` of [[uhw-kernel-rendered-places]].
