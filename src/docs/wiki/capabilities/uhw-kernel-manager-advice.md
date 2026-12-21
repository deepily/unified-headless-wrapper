---
capability: uhw-kernel-manager-advice
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.manager_advice.check_level@29a9fb070b
  - unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_count@1ed6a4b597
  - unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_compaction_advice@c363e10705
  - unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_hibernation_advice@fc647ed3d3
  - unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_unmerged_advice@e5abb8b359
  - unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_held_advice@2e85aec3ad
  - unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_held_call_advice@ad4ac12354
  - unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_quiet_turn_advice@35c6645523
  - unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_refused_launch_cause@7a4bd9d2bc
  - unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_silent_launch_cause@363b683a8d
  - unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_refused_launch_advice@8a69a97c04
  - unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_silent_launch_advice@7c66791268
  - unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_kill_advice@598cce33fa
  - unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_crash_loop_advice@ab501028ee
  - unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_crash_advice@ba42698cd1
  - unified-headless-wrapper-builder:uhw_kernel.manager_advice.choose_crash_word@502d3f2c2a
  - unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_overdue_memento_advice@8484c9e893
  - unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_manager_block@b65eb27826
  - unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_human_card@9bda5ea272
  - unified-headless-wrapper-builder:uhw_kernel.manager_advice.advise_manager@24122d8bb6
  - unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_undelivered_fields@59e508afef
---
# Advice to a persona's manager

`uhw_kernel.manager_advice` words what the kernel tells a persona's manager, and the human, about that persona. Each `build_*_advice` function returns one line.

- Compaction, hibernation and unmerged work: `build_compaction_advice`, `build_hibernation_advice` and `build_unmerged_advice`.
- Pressure and memory lines are on [[uhw-kernel-manager-advice-limits]]. Vetting and undelivered lines are on [[uhw-kernel-manager-advice-vetting]].
- A tool call or turn gone quiet: `build_held_call_advice` and `build_quiet_turn_advice`, both on the shared `build_held_advice`.
- Launches: `build_refused_launch_advice` and `build_silent_launch_advice`, with `build_refused_launch_cause` and `build_silent_launch_cause` wording the cause.
- Failures: `build_kill_advice` for a memory kill, `build_crash_advice` for one crash and `build_crash_loop_advice` for a loop. `choose_crash_word` picks the one line a crash sends.
- `build_overdue_memento_advice` words a memento still owed at the next day's check.
- `check_level` accepts only `alert` and `info`. It raises `ValueError` for any other level.
- `build_count` writes a number with its unit, singular for exactly one, such as `1 hour` and `24 hours`.
- `build_manager_block` formats a non-urgent `kernel` block for the manager's inbox. `build_human_card` builds the card for the human.
- `advise_manager` tells a persona's manager once. `build_undelivered_fields` builds the fields of an `advice.undelivered` event.
