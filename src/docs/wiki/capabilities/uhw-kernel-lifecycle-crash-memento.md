---
capability: uhw-kernel-lifecycle-crash-memento
pin_algorithm: py3.10.xb57c13
pins:
  - unified-headless-wrapper-builder:uhw_kernel.lifecycle.CrashGuard@cbb7ba7302
  - unified-headless-wrapper-builder:uhw_kernel.lifecycle.CrashGuard.__init__@ffc074c1f7
  - unified-headless-wrapper-builder:uhw_kernel.lifecycle.CrashGuard.record@00501ab753
  - unified-headless-wrapper-builder:uhw_kernel.lifecycle.CrashGuard.clear@fe5301cfc4
  - unified-headless-wrapper-builder:uhw_kernel.lifecycle.build_crash_block@b583899ca8
  - unified-headless-wrapper-builder:uhw_kernel.lifecycle.build_kernel_block@b5c03c7193
  - unified-headless-wrapper-builder:uhw_kernel.lifecycle.find_due_mementos@73d2c16d37
  - unified-headless-wrapper-builder:uhw_kernel.lifecycle.read_newest_memento_times@90676f2da1
  - unified-headless-wrapper-builder:uhw_kernel.lifecycle.build_memento_due_block@a233329604
  - unified-headless-wrapper-builder:uhw_kernel.lifecycle.MementoVerifyPlan@2944b433a7
  - unified-headless-wrapper-builder:uhw_kernel.lifecycle.plan_memento_verify@d4badbc89a
  - unified-headless-wrapper-builder:uhw_kernel.lifecycle.count_expected_voice_results@9f7cae69a8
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
