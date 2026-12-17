---
capability: uhw-kernel-control-api-rules
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.control_api.build_error_response@bf7a677c9f
  - unified-headless-wrapper-builder:uhw_kernel.control_api.find_state_refusal@81d85a42f8
  - unified-headless-wrapper-builder:uhw_kernel.control_api.parse_client@38325cebfe
  - unified-headless-wrapper-builder:uhw_kernel.control_api.find_version_refusal@d78f8127de
  - unified-headless-wrapper-builder:uhw_kernel.control_api.build_upgrade_plan@f7613f674e
  - unified-headless-wrapper-builder:uhw_kernel.control_api.decide_interrupt@19ba175061
  - unified-headless-wrapper-builder:uhw_kernel.control_api.validate_patch@ba81c8f112
  - unified-headless-wrapper-builder:uhw_kernel.control_api.decide_send_disposition@e8c0bfcf22
  - unified-headless-wrapper-builder:uhw_kernel.control_api.create_application@a2ca160657
  - unified-headless-wrapper-builder:uhw_kernel.control_api.require_persona_itself@7c44884d9e
  - unified-headless-wrapper-builder:uhw_kernel.control_api.require_release_caller@902aad7655
  - unified-headless-wrapper-builder:uhw_kernel.control_api.require_no_operator_hold@fb72238f9e
  - unified-headless-wrapper-builder:uhw_kernel.control_api.read_covers@a0505eeb39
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
- `decide_interrupt` returns whether to signal, the reply and an optional hold. The hold is made only when the hold seconds are above zero: an operator's hold, stored in the one form, that covers everything. It raises `persona_closed` for a closed persona.
- `decide_send_disposition` returns `held_crash_looping`, `deferred_quota` for a persona in the state `quota_blocked`, `deferred_login` for one in `login_held`, `running`, `queued`, `waking` or `deferred_capacity`.
- It raises for a closed persona and for a message over 1 MiB.
- `validate_patch` returns the changes of a persona patch. It refuses unknown fields and settings, and cuts a topic to 64 characters.
- A persona may change only its own topic.
- `require_persona_itself` admits only the persona the path names to declare its own hold. It raises `not_your_persona` for another persona and for the operator.
- `require_release_caller` admits the operator to lift any hold. It admits the persona to lift its own hold, except one the operator placed, which raises `operator_only`. It raises `not_your_persona` for another persona.
- `require_no_operator_hold` refuses a persona's declaration with `operator_only` while the operator's hold stands. A hold whose lifetime has passed, or one that is not the operator's, passes.
- `read_covers` reads the `covers` of a hold request into a list of kind and id pairs. The kind must be `task` or `report` and the id a non-blank string, or it raises `invalid_value`.
