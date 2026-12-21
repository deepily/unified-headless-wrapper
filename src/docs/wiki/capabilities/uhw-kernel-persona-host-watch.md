---
capability: uhw-kernel-persona-host-watch
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_memento_verify@7d6081eee0
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_memento_verify_cadence@4447b720a1
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.apply_memento_verify@8a3187a600
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_on_loop@67c8ed4609
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.record_process@aec15d8a13
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_launch_kills@3b64a7280b
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.begin_kill_watch@93bdaf8817
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.begin_adopted_kill_watch@34121a5354
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_kill_watch@6bbfac3734
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.tell_kill@c19bfccccd
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_kills_at_engine_end@89e65d57a8
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.is_kill_told@8b4cfe21b0
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_memory_sampler@21ae6c20a0
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.sample_memory@9ff891614d
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.evaluate_memory_lines@d4aae05896
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.park_descriptors@adb3cf01ee
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.release_descriptors@00798d7862
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_crash_guard@ddd034465b
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.record_crash@df88829bd7
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.clear_crash_loop@f7fce1c5a1
---
# Persona host: mementos, memory and crashes

These `PersonaHost` methods watch a running persona. The decisions behind them are on [[uhw-kernel-lifecycle-crash-memento]] and [[uhw-kernel-memory-kill-watch]].

- `run_memento_verify` runs the job `memento.verify`. `get_memento_verify_cadence` returns its cadence. `apply_memento_verify` writes one run on the kernel's loop.
- `run_on_loop` runs a function on the kernel's loop. `record_process` records the session's process and conversation on the row.
- `get_launch_kills` returns the `LaunchKills` for a persona's process, replacing it on a new process.
- `begin_kill_watch` and `begin_adopted_kill_watch` start the watch of a new launch and of an engine taken back at the kernel's start. `run_kill_watch` is the watch's thread.
- `tell_kill` reports a cgroup OOM kill for a launch. `is_kill_told` says whether one was told.
- `read_kills_at_engine_end` is the session's collaborator, called the instant its engine process has ended.
- `run_memory_sampler` samples memory for every running row on a fixed interval until stop is set. `sample_memory` does one pass and skips a vetting trial's row, which is not a persona.
- `evaluate_memory_lines` checks a persona's memory thresholds and writes a record of each crossing. The re-spin line also tells the manager.
- `park_descriptors` pushes a process's three pipe descriptors to the store. `release_descriptors` sends `FDSTOREREMOVE=1` for each of the persona's three names.
- `get_crash_guard` returns the kernel's one crash guard, built on first use. `record_crash` hands it one crash in a turn and writes what it decides.
- `clear_crash_loop` forgets a persona's crashes and clears its flag, as a re-spin or a dismissal does.
