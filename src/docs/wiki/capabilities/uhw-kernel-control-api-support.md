---
capability: uhw-kernel-control-api-support
pin_algorithm: py3.10.xb57c13
pins:
  - unified-headless-wrapper-builder:uhw_kernel.api.describe_row@e3e490df67
  - unified-headless-wrapper-builder:uhw_kernel.api.describe_row_of@67e3f09c31
  - unified-headless-wrapper-builder:uhw_kernel.api.fail_invalid@87b44a9745
  - unified-headless-wrapper-builder:uhw_kernel.api.find_job_table@85136833b1
  - unified-headless-wrapper-builder:uhw_kernel.api.refuse_unknown_job@7a3c1547f0
  - unified-headless-wrapper-builder:uhw_kernel.api.start_after_reply@50783f61d9
  - unified-headless-wrapper-builder:uhw_kernel.api.find_row@44150434b2
  - unified-headless-wrapper-builder:uhw_kernel.api.find_idempotent_reply@d42b054a5e
  - unified-headless-wrapper-builder:uhw_kernel.api.keep_idempotent_reply@6bb49ad5a8
  - unified-headless-wrapper-builder:uhw_kernel.api.check_voice_names@ba3bf24196
  - unified-headless-wrapper-builder:uhw_kernel.api.check_overrides@0a54761e64
---
# Kernel control API lookups and validation

These helpers in `uhw_kernel.api` serve the routes built by [[uhw-kernel-control-api]].

## Lookups and replies
- `find_row` returns a persona's row or raises `persona_not_found`. `describe_row` and `describe_row_of` turn a row, or the persona's live session, into the dictionary a route returns.
- `find_job_table` returns the job table, or raises `state_conflict` when none is connected. `refuse_unknown_job` raises `invalid_value` for a name the table does not hold.
- `find_idempotent_reply` returns the cached reply for a fresh idempotency key and evicts expired entries first. `keep_idempotent_reply` stores a reply for `kernel idempotency minutes`.
- `start_after_reply` runs a coroutine in the background after a 202 reply; its failures do not reach the caller.

## Validation
- `check_voice_names` rejects a voice name that is not in canonical key form, before any state changes.
- `check_overrides` raises `unknown_field` for an unknown override key and `invalid_value` for a count below 1.
- `fail_invalid` raises `invalid_value` naming the field.
