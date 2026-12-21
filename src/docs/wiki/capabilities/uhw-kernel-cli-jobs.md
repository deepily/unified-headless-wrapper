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
  - unified-headless-wrapper-builder:uhw_kernel.cli.format_engine@0505aadf33
  - unified-headless-wrapper-builder:uhw_kernel.cli.list_engines@53933277be
  - unified-headless-wrapper-builder:uhw_kernel.cli.vet_engine@9555a7c0d8
---
# Kernel command line, jobs and sweep

These `uhw_kernel.cli` commands run the kernel's jobs. The rest of the command line is in [[uhw-kernel-cli]].

- `list_jobs` prints the job table, one line per job, through `format_job`.
- `run_job` forces one run of a job (`lupin kernel job run <name>`) and waits for its end through `force_job`. It raises `UsageError` for a name the table does not hold.
- `wait_for_job` polls `GET /jobs` until the job stops running, because the route answers 202 before the run ends.
- `sweep_logs` lists what the log sweep would delete, and with `--apply` forces the run. `format_swept_row` formats one row of the dry run.
- `list_engines` prints the vetted-versions file one line per engine version; `--json` prints it raw.
- `format_engine` builds one line: engine, version, verdict, cause, time vetted and `running` during a run. A value not yet set prints as `-`.
- `vet_engine` forces a trial of an engine's installed version: `lupin kernel vet <engine>`, option `--model NAME`. It returns 0 at the route's 202 and says to read the answer with `lupin kernel engines`.
