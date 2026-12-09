---
capability: uhw-kernel-deferred-wake-advice
pin_algorithm: py3.10.xb57c13
pins:
  - unified-headless-wrapper-builder:uhw_kernel.deferred_wake.check_reason@7ac3a03c4b
  - unified-headless-wrapper-builder:uhw_kernel.deferred_wake.format_reset_time@46cb0e5c7a
  - unified-headless-wrapper-builder:uhw_kernel.deferred_wake.is_named@5afad56ea2
  - unified-headless-wrapper-builder:uhw_kernel.deferred_wake.build_manager_sentence@6f99c889f1
  - unified-headless-wrapper-builder:uhw_kernel.deferred_wake.build_deferral_advice@7a724992c8
---
# Deferred-wake wording

`uhw_kernel.deferred_wake` holds the words and levels for the six ruled causes of a deferred wake. They are `configuration`, `host_capacity`, `engine_login`, `engine_quota`, `engine_refused` and `engine_silent`. It sends nothing; [[uhw-kernel-admission]] decides to defer and delivers the advice.

- `check_reason` raises `ValueError` for a cause whose words are not ruled.
- `build_manager_sentence` returns the body for the manager and the human card: "<name>'s wake is deferred: <cause>. Its message is kept, and it wakes when <remedy>."
- A refused launch adds a third sentence quoting the engine.
- Each parameter belongs to one cause: a key to `configuration`, and a pool with its reset time and the present time to `engine_quota`.
- A missing, blank or foreign parameter raises `ValueError`.
- `build_deferral_advice` returns an `Advice` tagged as deferred. Its level is alert for the causes that need a person, and info for `host_capacity` and `engine_quota`.
- `format_reset_time` writes a refill time as a twelve-hour clock with the weekday. It adds the month and day when the time is six days away or more.
- `is_named` says whether a text parameter was given and is not blank.
