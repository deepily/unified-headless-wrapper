---
capability: uhw-kernel-control-api
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.api.SpawnBody@6f90f973ee
  - unified-headless-wrapper-builder:uhw_kernel.api.MessageBody@aba756411f
  - unified-headless-wrapper-builder:uhw_kernel.api.InterruptBody@57b3bf42e8
  - unified-headless-wrapper-builder:uhw_kernel.api.JobRunBody@23414f346e
  - unified-headless-wrapper-builder:uhw_kernel.api.RespinBody@ddf56c70be
  - unified-headless-wrapper-builder:uhw_kernel.api.KernelServices@35c5e86f5a
  - unified-headless-wrapper-builder:uhw_kernel.control_api.build_actor@def5155610
  - unified-headless-wrapper-builder:uhw_kernel.api.build_application@8fdae8769a
  - unified-headless-wrapper-builder:uhw_kernel.api.collect_contract_items@bc5fe73144
  - unified-headless-wrapper-builder:uhw_kernel.api.find_removed_contract_items@c9f63b51be
  - unified-headless-wrapper-builder:uhw_kernel.api.GateBody@0b372365e0
  - unified-headless-wrapper-builder:uhw_kernel.api.VetBody@c19792f420
  - unified-headless-wrapper-builder:uhw_kernel.api.read_tool_payload@4f2f26ffa5
  - unified-headless-wrapper-builder:uhw_kernel.api.write_call_record@a47a54663d
---
# Kernel control API

`uhw_kernel.api` builds the kernel's FastAPI application, the routes that `uhw_kernel.cli` and other callers reach over the kernel socket. See [[uhw-kernel-control-api-support]] for lookups and validation.

## Application and bodies
- `build_application` builds the application with the contract routes and error handlers. It requires a `KernelServices`. It adds `/health` and `/whoami`, and logs each refusal as `api.refused`, or `api.version_refused` for an unsupported API version.
  - The status route returns the kernel, start, host, fleet, sockets, jobs and `engine_account` sections.
  - The hold routes are in [[uhw-kernel-control-api-holds]].
  - The engine routes are operator-only. `GET /engines` returns the vetted-versions file entry by entry, `verdict: none` for a version with no verdict and `running` while a run is in progress. `POST /engines/{binary}/vet` claims a forced trial of the installed version under the registry lock and answers 202 at once; the verdict replaces the stored one. An engine the host does not know is refused as `invalid_value` on `binary`, and a kernel with no host as `state_conflict`.
  - The gate route, under `acts`, has the reader judge the call before the rules decide it. Under `observe` and `acts` it also puts each write or edit to the trust gate before deciding. A witness then starts after the reply and decides nothing.
- `KernelServices` bundles the state, registries and callbacks the routes use, including the job table and background tasks.
  It also holds the gate's rules, the function that settles their effects, and whether every safeguard is required. Its `gate_reading` is the trust gate's reader under `observe` or `acts` and None under `strings`. Its engine callables `list_engines`, `force_vetting` and `is_vetting` are None when no host is connected. `is_vetting` says whether the engine update policy is `vet`. Then a message to a persona that must wake is delivered after the reply. Its hold fields are in [[uhw-kernel-control-api-holds]]. Its status figures also carry `engine_account`.
- `control_api.build_actor` builds the `actor` that every record a route writes carries, and the body of `/whoami`.
- `SpawnBody` is the body of `POST /personas`: a role, a count and template overrides.
- `MessageBody`, `InterruptBody` and `RespinBody` are the bodies of the persona's messages, interrupt and respin routes. `RespinBody`'s `now` cuts a running turn; false waits for the turn's end.
- `JobRunBody` is the body of `POST /jobs/{name}/run`; `dry_run` applies to `log.sweep` alone.
- `VetBody` is the body of `POST /engines/{binary}/vet`: the forced run's optional `model`.
- `GateBody` is the body of `POST /gate`: the persona, the engine and the hook's payload as the engine gave it.
- `read_tool_payload` reads the gate's fields from a hook payload. They are the tool, its arguments, the call and conversation identifiers, the step and the model name. A missing or malformed tool call gives an empty tool and arguments.
- `write_call_record` writes the one record of a gate call. With `durable` true it returns only after the log's write resolves; otherwise it does not wait on the disk.
- `collect_contract_items` lists what callers can rely on from an OpenAPI document. `find_removed_contract_items` returns committed items the generated contract lacks; a removal fails the suite unless `API_VERSION` has risen.
