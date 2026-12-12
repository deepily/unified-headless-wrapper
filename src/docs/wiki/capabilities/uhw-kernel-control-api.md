---
capability: uhw-kernel-control-api
pin_algorithm: py3.10.xb57c13
pins:
  - unified-headless-wrapper-builder:uhw_kernel.api.SpawnBody@ba75823ced
  - unified-headless-wrapper-builder:uhw_kernel.api.MessageBody@c09820af72
  - unified-headless-wrapper-builder:uhw_kernel.api.InterruptBody@65488d488b
  - unified-headless-wrapper-builder:uhw_kernel.api.JobRunBody@361fd91a2b
  - unified-headless-wrapper-builder:uhw_kernel.api.RespinBody@ba20e5e652
  - unified-headless-wrapper-builder:uhw_kernel.api.KernelServices@81069154c4
  - unified-headless-wrapper-builder:uhw_kernel.control_api.build_actor@b858d78c47
  - unified-headless-wrapper-builder:uhw_kernel.api.build_application@1674669329
  - unified-headless-wrapper-builder:uhw_kernel.api.collect_contract_items@712626db75
  - unified-headless-wrapper-builder:uhw_kernel.api.find_removed_contract_items@73e49b5efc
  - unified-headless-wrapper-builder:uhw_kernel.api.GateBody@0c772c057c
  - unified-headless-wrapper-builder:uhw_kernel.api.read_tool_payload@b433e53c55
  - unified-headless-wrapper-builder:uhw_kernel.api.write_call_record@95a57c9fda
---
# Kernel control API

`uhw_kernel.api` builds the kernel's FastAPI application, the routes that `uhw_kernel.cli` and other callers reach over the kernel socket. See [[uhw-kernel-control-api-support]] for lookups and validation.

## Application and bodies
- `build_application` builds the application with the contract routes and error handlers. It requires a `KernelServices`. It adds `/health` and `/whoami`, and logs each refusal as `api.refused`, or `api.version_refused` for an unsupported API version.
- `KernelServices` bundles the state, registries and callbacks the routes use, including the job table and background tasks.
  It also holds the gate's rules, the function that settles their effects, and whether every safeguard is required.
- `control_api.build_actor` builds the `actor` that every record a route writes carries, and the body of `/whoami`.
- `SpawnBody` is the body of `POST /personas`: a role, a count and template overrides.
- `MessageBody`, `InterruptBody` and `RespinBody` are the bodies of the persona's messages, interrupt and respin routes. `RespinBody`'s `now` cuts a running turn; false waits for the turn's end.
- `JobRunBody` is the body of `POST /jobs/{name}/run`; `dry_run` applies to `log.sweep` alone.
- `GateBody` is the body of `POST /gate`: the persona, the engine and the hook's payload as the engine gave it.
- `read_tool_payload` reads the gate's fields from a hook payload. They are the tool, its arguments, the call and conversation identifiers, the step and the model name. A missing or malformed tool call gives an empty tool and arguments.
- `write_call_record` writes the one record of a gate call. With `durable` true it returns only after the log's write resolves; otherwise it does not wait on the disk.
- `collect_contract_items` lists what callers can rely on from an OpenAPI document. `find_removed_contract_items` returns committed items the generated contract lacks; a removal fails the suite unless `API_VERSION` has risen.
