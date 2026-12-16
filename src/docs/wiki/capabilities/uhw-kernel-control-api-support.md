---
capability: uhw-kernel-control-api-support
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.api.describe_row@f034977f72
  - unified-headless-wrapper-builder:uhw_kernel.api.describe_row_of@5069c55b0a
  - unified-headless-wrapper-builder:uhw_kernel.api.fail_invalid@de23d6441d
  - unified-headless-wrapper-builder:uhw_kernel.api.find_job_table@19446dce19
  - unified-headless-wrapper-builder:uhw_kernel.api.refuse_unknown_job@0bfd91a1bf
  - unified-headless-wrapper-builder:uhw_kernel.api.start_after_reply@98497af129
  - unified-headless-wrapper-builder:uhw_kernel.api.find_row@981003d511
  - unified-headless-wrapper-builder:uhw_kernel.api.find_idempotent_reply@effbf3f50d
  - unified-headless-wrapper-builder:uhw_kernel.api.keep_idempotent_reply@e0ff6ac679
  - unified-headless-wrapper-builder:uhw_kernel.api.check_voice_names@d2c3c2b5b9
  - unified-headless-wrapper-builder:uhw_kernel.api.check_overrides@8351dac24d
---
# Kernel control API lookups and validation

These helpers in `uhw_kernel.api` serve the routes built by [[uhw-kernel-control-api]].

## Lookups and replies
- `find_row` returns a persona's row or raises `persona_not_found`. `describe_row` and `describe_row_of` turn a row, or the persona's live session, into the dictionary a route returns. A missing `pressure` or `memory` reading goes out as `unknown` or `uncapped`, never null.
- `find_job_table` returns the job table, or raises `state_conflict` when none is connected. `refuse_unknown_job` raises `invalid_value` for a name the table does not hold.
- `find_idempotent_reply` returns the cached reply for a fresh idempotency key and evicts expired entries first. `keep_idempotent_reply` stores a reply for `kernel idempotency minutes`.
- `start_after_reply` runs a coroutine in the background after a 202 reply; its failures do not reach the caller.

## Validation
- `check_voice_names` rejects a voice name that is not in canonical key form, before any state changes.
- `check_overrides` raises `unknown_field` for an unknown override key and `invalid_value` for a count below 1.
- `fail_invalid` raises `invalid_value` naming the field.
