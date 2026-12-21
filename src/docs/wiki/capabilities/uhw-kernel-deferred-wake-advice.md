---
capability: uhw-kernel-deferred-wake-advice
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.deferred_wake.check_reason@05f0b00b6f
  - unified-headless-wrapper-builder:uhw_kernel.deferred_wake.format_reset_time@8226b45910
  - unified-headless-wrapper-builder:uhw_kernel.deferred_wake.is_named@d2971cc093
  - unified-headless-wrapper-builder:uhw_kernel.deferred_wake.build_manager_sentence@beea32aca6
  - unified-headless-wrapper-builder:uhw_kernel.deferred_wake.build_deferral_advice@f511565d89
---
# Deferred-wake wording

`uhw_kernel.deferred_wake` holds the words and levels for the eight ruled causes of a deferred wake. They are `configuration`, `host_capacity`, `engine_login`, `engine_quota`, `engine_refused`, `engine_silent` and the two held vetting causes, `engine_vetting_failed` and `engine_vetting_unfinished`. It sends nothing; [[uhw-kernel-admission]] decides to defer and delivers the advice.

- `check_reason` raises `ValueError` for a cause whose words are not ruled.
- `build_manager_sentence` returns the body for the manager and the human card: "<name>'s wake is deferred: <cause>. Its message is kept, and it wakes when <remedy>."
- A refused launch adds a third sentence quoting the engine.
- Each parameter belongs to one cause: a key to `configuration`, and a pool with its reset time and the present time to `engine_quota`.
- The two vetting causes take an engine, and its version when known; the line names both. The remedy is that a version of the engine passes. Any other cause refuses an engine or version.
- A missing, blank or foreign parameter raises `ValueError`.
- `build_deferral_advice` returns an `Advice` tagged as deferred. Its level is alert for the causes that need a person, and info for `host_capacity`, `engine_quota` and `engine_vetting_unfinished`.
- `format_reset_time` writes a refill time as a twelve-hour clock with the weekday. It adds the month and day when the time is six days away or more.
- `is_named` says whether a text parameter was given and is not blank.
