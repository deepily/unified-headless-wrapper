---
capability: uhw-kernel-jobs
pin_algorithm: py3.10.xb57c13
pins:
  - unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler@42f11ecbfa
  - unified-headless-wrapper-builder:uhw_kernel.jobs.Job@b966f3f292
  - unified-headless-wrapper-builder:uhw_kernel.jobs.Daily@9ca2c01bf5
  - unified-headless-wrapper-builder:uhw_kernel.jobs.Every@60b70e37a9
  - unified-headless-wrapper-builder:uhw_kernel.jobs.run_action@9554bc09c5
  - unified-headless-wrapper-builder:uhw_kernel.jobs.build_default_jobs@690eed74e3
  - unified-headless-wrapper-builder:uhw_kernel.jobs.read_last_run@6d45dcbd3a
  - unified-headless-wrapper-builder:uhw_kernel.jobs.write_last_run@7ca412c649
---
# Kernel jobs: the scheduler

`uhw_kernel.jobs` schedules the kernel's periodic jobs from one table, using the standard library only. The loop that ticks it is in [[uhw-kernel-job-table]].

- `Job` is one row: a name, a cadence, an action and an `enabled` flag. An action takes `now`, returns a detail dictionary and may raise. Its `ok` key defaults to true.
- `Daily` runs once a day at a wall-clock time in the application's zone, which stays fixed across summer time changes. `Every` runs a fixed number of seconds after the last run.
- `Scheduler` holds the table, the persisted `last_run`, and the jobs now running. A job never overlaps itself.
- `Scheduler.tick` runs each due job once, so a missed job runs once however many cadences passed. A job that raises fails and waits for its next cadence.
- It writes `job.started`, `job.finished` and, for a due job found running, `job.skipped`. `describe_jobs` lists every job with its last and next run.
- `run_action` runs one action and returns its detail and `ok`. An action that raises gives `ok` false and the error text.

## The five jobs and the file
- `build_default_jobs` builds `memento.verify` daily at 03:30, `archive.sweep` daily at 04:00, `log.sweep` and `tree.sweep` hourly, and `usage.rollup` daily at 00:10.
- `read_last_run` reads `jobs.json` with `file_reading.read_json_object`, and returns an empty table when it is missing. It raises `ValueError` for a corrupt file.
- `write_last_run` writes the table to a temporary file, syncs it and renames it over the old one.
