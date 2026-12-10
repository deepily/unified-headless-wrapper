---
capability: uhw-kernel-service-start
pin_algorithm: py3.10.xb57c13
pins:
  - unified-headless-wrapper-builder:uhw_kernel.kernel_service.ServiceRefused@76cebea8bb
  - unified-headless-wrapper-builder:uhw_kernel.kernel_service.ServiceContext@fbe8423289
  - unified-headless-wrapper-builder:uhw_kernel.kernel_service.get_kernel_directory@3119131a7d
  - unified-headless-wrapper-builder:uhw_kernel.kernel_service.probe_kernel@3524a9710e
  - unified-headless-wrapper-builder:uhw_kernel.kernel_service.claim_socket@20b1668849
  - unified-headless-wrapper-builder:uhw_kernel.kernel_service.settle_rows_in_passage@78465bd439
  - unified-headless-wrapper-builder:uhw_kernel.kernel_service.kill_engine@5971d6d518
  - unified-headless-wrapper-builder:uhw_kernel.kernel_service.is_process_alive@8faf5bd94d
  - unified-headless-wrapper-builder:uhw_kernel.kernel_service.end_scopes_not_taken_back@1ebc31dd14
  - unified-headless-wrapper-builder:uhw_kernel.kernel_service.apply_start_plan@1a4565d33e
  - unified-headless-wrapper-builder:uhw_kernel.kernel_service.prepare_service@2a0a67bb11
---
# Kernel service: preparing the start

`uhw_kernel.kernel_service` prepares and serves the kernel. `prepare_service` runs before `kernel.started` is written. See [[uhw-kernel-service-start-reason]] and [[uhw-kernel-service-serve]].

- `prepare_service` loads the registry, claims the socket and applies the start plan. It returns a `ServiceContext`: the registry, the socket path and the figures `kernel.started` later carries.
- `ServiceRefused` is a refusal of these steps: one sentence for standard error, exit code 78, never retried.
- `get_kernel_directory` returns `<home>/.lupin/kernel`.
- `probe_kernel` asks a socket `GET /health` and returns the process id. It returns None when nothing answers.
- `claim_socket` removes a stale socket file. It raises `ServiceRefused` when another kernel answers on the path.

## Rows a killed kernel left
- `apply_start_plan` reads the descriptor store, settles the rows in passage, then applies the reattach plan to the rows as settled.
- `settle_rows_in_passage` settles each row left `provisioning`, `dismissing` or `respinning`. It returns one `registry.row_settled` payload per row.
- `is_process_alive` says whether a process id exists. `kill_engine` sends SIGKILL to the engine's process group, or to the process alone.
- `end_scopes_not_taken_back` ends the memory scope of each settled row and each row marked `resume_pending`. It returns one `session.scope_ended` payload per scope ended.
