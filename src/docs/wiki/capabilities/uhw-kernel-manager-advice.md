---
capability: uhw-kernel-manager-advice
pin_algorithm: py3.10.xb57c13
pins:
  - unified-headless-wrapper-builder:uhw_kernel.manager_advice.check_level@692708dc31
  - unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_count@00aa629900
  - unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_pressure_advice@bd794ae444
  - unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_compaction_advice@7eb286816e
  - unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_hibernation_advice@158fcaef04
  - unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_unmerged_advice@448602b078
  - unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_held_advice@0a38eb3cdb
  - unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_held_call_advice@f6116be71c
  - unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_quiet_turn_advice@11cf35ce38
  - unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_refused_launch_cause@58364eec19
  - unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_silent_launch_cause@99bba60156
  - unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_refused_launch_advice@8e6c6c6fc7
  - unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_silent_launch_advice@79bf2249b0
  - unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_kill_advice@1cdb3663d0
  - unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_crash_loop_advice@1079d46ddc
  - unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_crash_advice@c61e3b94b8
  - unified-headless-wrapper-builder:uhw_kernel.manager_advice.choose_crash_word@432e40d9a9
  - unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_overdue_memento_advice@0fa0fd1107
  - unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_manager_block@b3e6c400ce
  - unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_human_card@eb9679f3c1
  - unified-headless-wrapper-builder:uhw_kernel.manager_advice.advise_manager@fbcaf827db
  - unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_undelivered_fields@a964588785
---
# Advice to a persona's manager

`uhw_kernel.manager_advice` words what the kernel tells a persona's manager, and the human, about that persona. Each `build_*_advice` function returns one line.

- Pressure, compaction, hibernation and unmerged work: `build_pressure_advice`, `build_compaction_advice`, `build_hibernation_advice` and `build_unmerged_advice`.
- A tool call or turn gone quiet: `build_held_call_advice` and `build_quiet_turn_advice`, both on the shared `build_held_advice`.
- Launches: `build_refused_launch_advice` and `build_silent_launch_advice`, with `build_refused_launch_cause` and `build_silent_launch_cause` wording the cause.
- Failures: `build_kill_advice` for a memory kill, `build_crash_advice` for one crash and `build_crash_loop_advice` for a loop. `choose_crash_word` picks the one line a crash sends.
- `build_overdue_memento_advice` words a memento still owed at the next day's check.
- `check_level` accepts only `alert` and `info`. It raises `ValueError` for any other level.
- `build_count` writes a number with its unit, singular for exactly one, such as `1 hour` and `24 hours`.
- `build_manager_block` formats a non-urgent `kernel` block for the manager's inbox. `build_human_card` builds the card for the human.
- `advise_manager` tells a persona's manager once. `build_undelivered_fields` builds the fields of an `advice.undelivered` event.
