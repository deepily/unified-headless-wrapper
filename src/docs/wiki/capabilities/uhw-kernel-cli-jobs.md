---
capability: uhw-kernel-cli-jobs
pin_algorithm: py3.10.xb57c13
pins:
  - unified-headless-wrapper-builder:uhw_kernel.cli.format_job@7a0ac0b7fb
  - unified-headless-wrapper-builder:uhw_kernel.cli.list_jobs@4c366881e5
  - unified-headless-wrapper-builder:uhw_kernel.cli.wait_for_job@c359649620
  - unified-headless-wrapper-builder:uhw_kernel.cli.force_job@621576ae29
  - unified-headless-wrapper-builder:uhw_kernel.cli.run_job@3ba07f0c5d
  - unified-headless-wrapper-builder:uhw_kernel.cli.format_swept_row@51a1f75c7f
  - unified-headless-wrapper-builder:uhw_kernel.cli.sweep_logs@20c3f5568f
---
# Kernel command line, jobs and sweep

These `uhw_kernel.cli` commands run the kernel's jobs. The rest of the command line is in [[uhw-kernel-cli]].

- `list_jobs` prints the job table, one line per job, through `format_job`.
- `run_job` forces one run of a job (`lupin kernel job run <name>`) and waits for its end through `force_job`. It raises `UsageError` for a name the table does not hold.
- `wait_for_job` polls `GET /jobs` until the job stops running, because the route answers 202 before the run ends.
- `sweep_logs` lists what the log sweep would delete, and with `--apply` forces the run. `format_swept_row` formats one row of the dry run.
