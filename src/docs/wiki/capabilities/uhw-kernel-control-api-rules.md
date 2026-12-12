---
capability: uhw-kernel-control-api-rules
pin_algorithm: py3.10.xb57c13
pins:
  - unified-headless-wrapper-builder:uhw_kernel.control_api.build_error_response@0bb6272bca
  - unified-headless-wrapper-builder:uhw_kernel.control_api.find_state_refusal@a4ac12229f
  - unified-headless-wrapper-builder:uhw_kernel.control_api.parse_client@90ed326a95
  - unified-headless-wrapper-builder:uhw_kernel.control_api.find_version_refusal@a590dadcda
  - unified-headless-wrapper-builder:uhw_kernel.control_api.build_upgrade_plan@5a78c38fbc
  - unified-headless-wrapper-builder:uhw_kernel.control_api.decide_interrupt@9ec89999f6
  - unified-headless-wrapper-builder:uhw_kernel.control_api.validate_patch@773eca0d90
  - unified-headless-wrapper-builder:uhw_kernel.control_api.decide_send_disposition@9806d4329f
  - unified-headless-wrapper-builder:uhw_kernel.control_api.create_application@f601d22066
---
# Control API: states, versions and route rules

`uhw_kernel.control_api` also holds the shared checks and the pure rules behind the routes. It serves over the kernel's Unix socket and imports nothing from Lupin. See [[uhw-kernel-control-api-callers]] for caller identity.

- `create_application` builds the FastAPI application with the error handler, `/health` and `/whoami`. Its shared checks identify the caller and refuse by state and by contract version.
- Each accepted answer carries the `Lupin-Kernel-Api` header with the supported range.
- `build_error_response` builds the JSON error from a `KernelError`. It adds `Retry-After: 1` when the error is retryable.
- `find_state_refusal` refuses all but `/health` while starting. While stopping it admits reads, the gate, the hold and the interrupt.
- `parse_client` reads a `Lupin-Client` header such as `tool-server/0.3.1 api=1` into name, build and version.
- `find_version_refusal` returns `api_version_unsupported` for a version outside the kernel's range, and `None` when no version is named.
- `build_upgrade_plan` sorts open personas into current, upgrade pending and re-spin now. A row with no contract number counts as below the minimum.
- `decide_interrupt` returns whether to signal, the reply and an optional hold. It raises `persona_closed` for a closed persona.
- `decide_send_disposition` returns `held_crash_looping`, `running`, `queued`, `waking` or `deferred_capacity`.
- It raises for a closed persona and for a message over 1 MiB.
- `validate_patch` returns the changes of a persona patch. It refuses unknown fields and settings, and cuts a topic to 64 characters.
- A persona may change only its own topic.
