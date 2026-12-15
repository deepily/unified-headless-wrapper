---
capability: uhw-kernel-admission
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.admission.CapacityContext@a4eb4990b7
  - unified-headless-wrapper-builder:uhw_kernel.admission.QuotaContext@8c8644bfb6
  - unified-headless-wrapper-builder:uhw_kernel.admission.admit@305d6bc61f
  - unified-headless-wrapper-builder:uhw_kernel.admission.build_resume_deferred_record@8a36b26a6c
  - unified-headless-wrapper-builder:uhw_kernel.admission.defer_wake@b99e71bd80
---
# Kernel admission and deferred wakes

`uhw_kernel.admission` decides whether the kernel may start or wake a persona. The spawn and wake paths call it; it never launches anything itself.

## The five checks
- `admit` runs the five admission checks in order. The caller holds the registry lock and creates the admitted rows under the same lock. It takes the requested count, the existing rows (each has `state`, `role` and `engine`), the frozen configuration, and the two context objects below.
- `CapacityContext` carries the inputs of the capacity check: the requested engine, the host figures and the memory table.
- `QuotaContext` carries the inputs of check 5, the engine account's admission check. It says whether the request is a wake.

## Deferring a wake
- `defer_wake` defers a persona's wake, notifies the manager, and cascades alerts up through hibernated managers. It writes one `session.resume_deferred` record, then delivers the manager's block and Rick's card.
- `build_resume_deferred_record` builds that record. The valid reasons are `host_capacity` (with a fit), `configuration` (with a key), `engine_login`, and `engine_quota` (with a pool).
