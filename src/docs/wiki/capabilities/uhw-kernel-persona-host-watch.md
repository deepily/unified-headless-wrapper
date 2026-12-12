---
capability: uhw-kernel-persona-host-watch
pin_algorithm: py3.10.xb57c13
pins:
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_memento_verify@b5aa5eb843
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_memento_verify_cadence@abfa6eea5a
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.apply_memento_verify@a45147ba47
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_on_loop@ff6ce342b7
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.record_process@abe721fd17
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_launch_kills@d1b07fa203
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.begin_kill_watch@c1452cdbfa
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.begin_adopted_kill_watch@d49c4a6870
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_kill_watch@b00e28e438
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.tell_kill@400efb5f21
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_kills_at_engine_end@9120df5659
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.is_kill_told@623b34a83d
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_memory_sampler@aa409518d0
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.sample_memory@7475c2745a
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.evaluate_memory_lines@a046ad6206
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.park_descriptors@4dc6859092
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.release_descriptors@df10ea6f4b
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_crash_guard@5688ff4ea9
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.record_crash@b038680095
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.clear_crash_loop@9f491d8780
---
# Persona host: mementos, memory and crashes

These `PersonaHost` methods watch a running persona. The decisions behind them are on [[uhw-kernel-lifecycle-crash-memento]] and [[uhw-kernel-memory-kill-watch]].

- `run_memento_verify` runs the job `memento.verify`. `get_memento_verify_cadence` returns its cadence. `apply_memento_verify` writes one run on the kernel's loop.
- `run_on_loop` runs a function on the kernel's loop. `record_process` records the session's process and conversation on the row.
- `get_launch_kills` returns the `LaunchKills` for a persona's process, replacing it on a new process.
- `begin_kill_watch` and `begin_adopted_kill_watch` start the watch of a new launch and of an engine taken back at the kernel's start. `run_kill_watch` is the watch's thread.
- `tell_kill` reports a cgroup OOM kill for a launch. `is_kill_told` says whether one was told.
- `read_kills_at_engine_end` is the session's collaborator, called the instant its engine process has ended.
- `run_memory_sampler` samples memory for every running row on a fixed interval until stop is set. `sample_memory` does one pass.
- `evaluate_memory_lines` checks a persona's memory thresholds and writes a record of each crossing.
- `park_descriptors` pushes a process's three pipe descriptors to the store. `release_descriptors` sends `FDSTOREREMOVE=1` for each of the persona's three names.
- `get_crash_guard` returns the kernel's one crash guard, built on first use. `record_crash` hands it one crash in a turn and writes what it decides.
- `clear_crash_loop` forgets a persona's crashes and clears its flag, as a re-spin or a dismissal does.
