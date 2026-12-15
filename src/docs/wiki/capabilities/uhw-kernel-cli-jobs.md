---
capability: uhw-kernel-cli-jobs
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.cli.format_job@8e0eac5a42
  - unified-headless-wrapper-builder:uhw_kernel.cli.list_jobs@f51a20c72f
  - unified-headless-wrapper-builder:uhw_kernel.cli.wait_for_job@7fa3b926c5
  - unified-headless-wrapper-builder:uhw_kernel.cli.force_job@75c19b2788
  - unified-headless-wrapper-builder:uhw_kernel.cli.run_job@0202693adf
  - unified-headless-wrapper-builder:uhw_kernel.cli.format_swept_row@5da47ff9de
  - unified-headless-wrapper-builder:uhw_kernel.cli.sweep_logs@df56cd6c1a
---
# Kernel command line, jobs and sweep

These `uhw_kernel.cli` commands run the kernel's jobs. The rest of the command line is in [[uhw-kernel-cli]].

- `list_jobs` prints the job table, one line per job, through `format_job`.
- `run_job` forces one run of a job (`lupin kernel job run <name>`) and waits for its end through `force_job`. It raises `UsageError` for a name the table does not hold.
- `wait_for_job` polls `GET /jobs` until the job stops running, because the route answers 202 before the run ends.
- `sweep_logs` lists what the log sweep would delete, and with `--apply` forces the run. `format_swept_row` formats one row of the dry run.
