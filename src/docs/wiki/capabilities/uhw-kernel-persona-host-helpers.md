---
capability: uhw-kernel-persona-host-helpers
pin_algorithm: py3.10.xb57c13
pins:
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.KillCounterCalls@e3dc86c49a
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.LaunchKills@d65eac4119
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.LaunchKills.__init__@56cc254999
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.LaunchKills.find_new_kills@dbdd0e7a39
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.LaunchKills.is_kill_told@a8ac005594
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.LaunchKills.stop@493e2e77c9
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.is_process_alive@8faf5bd94d
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.AdoptedProcess@cf65e03e99
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.AdoptedProcess.__init__@47c8ca3000
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.AdoptedProcess.is_running@1be682acf1
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.AdoptedProcess.close@82475d4c39
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.AdoptedProcess.wait@73996874fc
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.read_available@5a6c0af5ce
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.build_adopted_process@f64ee0a317
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.read_engine_version@d34db2a1d1
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.find_shim_refusal@437000de87
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.get_loop_if_running@f4b1407134
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.find_scope_path@2913574147
---
# Persona host: adopted engines and kill-watch helpers

`uhw_kernel.persona_host` manages the personas of one kernel. This page is its module-level helpers. The class is on [[uhw-kernel-persona-host-launch]], [[uhw-kernel-persona-host-watch]] and [[uhw-kernel-persona-host-wake]].

- `KillCounterCalls` holds the four file calls the kill watch uses.
- `LaunchKills` is the memory kill state of one launch of one persona. `find_new_kills` counts new kills under the launch's lock. `is_kill_told` says whether any was told. `stop` ends the watch at its next timeout.
- `is_process_alive` checks whether a process with that id exists.
- `AdoptedProcess` is an engine this kernel did not start, shaped like an asyncio subprocess. `is_running` checks it, `wait` returns its exit code and `close` closes the three pipe ends it took over.
- `read_available` reads the bytes on a descriptor without blocking. `build_adopted_process` builds an `AdoptedProcess` from adopted pipe descriptors and drains buffered output.
- `read_engine_version` reads the engine binary's version.
- `find_shim_refusal` runs the shim's self-test and names why a launch must be refused, if it must.
- `get_loop_if_running` returns the event loop running in this thread, or None.
- `find_scope_path` returns the cgroup scope path for a persona process.
