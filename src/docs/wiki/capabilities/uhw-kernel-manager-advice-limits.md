---
capability: uhw-kernel-manager-advice-limits
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_pressure_advice@e6a1cc5e47
  - unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_memory_advice@ba88ddd557
  - unified-headless-wrapper-builder:uhw_kernel.manager_advice.check_respin_action@bffb775e01
  - unified-headless-wrapper-builder:uhw_kernel.manager_advice.format_cap_gibibytes@e6873bf747
---
# Advice on a persona's limits

`uhw_kernel.manager_advice` words the two limit crossings. The other lines are on [[uhw-kernel-manager-advice]].

- `build_pressure_advice` words a persona that crossed its context re-spin line.
- `build_memory_advice` words an engine that crossed the re-spin line of its memory cap.
- `format_cap_gibibytes` writes a cap in gibibytes, whole when it is whole.
- `check_respin_action` raises `ValueError` unless an action is `respin` or `advise`.
