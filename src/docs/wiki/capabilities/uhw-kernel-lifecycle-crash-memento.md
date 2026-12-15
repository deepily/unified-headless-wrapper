---
capability: uhw-kernel-lifecycle-crash-memento
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.lifecycle.CrashGuard@701c140049
  - unified-headless-wrapper-builder:uhw_kernel.lifecycle.CrashGuard.__init__@83aaf07e90
  - unified-headless-wrapper-builder:uhw_kernel.lifecycle.CrashGuard.record@9f35450e52
  - unified-headless-wrapper-builder:uhw_kernel.lifecycle.CrashGuard.clear@02db09abcc
  - unified-headless-wrapper-builder:uhw_kernel.lifecycle.build_crash_block@208e0951cb
  - unified-headless-wrapper-builder:uhw_kernel.lifecycle.build_kernel_block@c7dce18405
  - unified-headless-wrapper-builder:uhw_kernel.lifecycle.find_due_mementos@953a6a8b58
  - unified-headless-wrapper-builder:uhw_kernel.lifecycle.read_newest_memento_times@5c773653d5
  - unified-headless-wrapper-builder:uhw_kernel.lifecycle.build_memento_due_block@1cf4b31c31
  - unified-headless-wrapper-builder:uhw_kernel.lifecycle.MementoVerifyPlan@35d80dcafb
  - unified-headless-wrapper-builder:uhw_kernel.lifecycle.plan_memento_verify@9d703c254a
  - unified-headless-wrapper-builder:uhw_kernel.lifecycle.count_expected_voice_results@deb30496c1
---
# Lifecycle: crashes and mementos

This is the second half of `uhw_kernel.lifecycle`. The descriptor and stop parts are on [[uhw-kernel-lifecycle-start-stop]].

- `CrashGuard` treats `kernel crash loop count` crashes within `kernel crash loop minutes` as a loop. It keeps a table of each persona's sightings.
- `record` records a crash for a persona and reports whether the threshold is met. `clear` forgets a persona's crashes.
- `build_crash_block` builds the first block of the turn after a crash, in the inbox grammar. It repeats the message the crash cut and never runs it again.
- `build_kernel_block` builds a block of the form `[kernel HH:MM:SS <kind>]` and a sentence.
- `find_due_mementos` returns the persona ids whose newest memento is stale or missing. A persona with turns and no record is also due.
- `read_newest_memento_times` reads each persona's newest memento record time from the mirror.
- `build_memento_due_block` builds the `memento due` block a due persona is sent.
- `MementoVerifyPlan` is what one run of the verify does, decided before anything is written. `plan_memento_verify` decides it, with a manager told once a cadence later.
- `count_expected_voice_results` counts the `voice.result` records a log folder must hold. It subtracts interrupted turns and refused launches from the result frames.
