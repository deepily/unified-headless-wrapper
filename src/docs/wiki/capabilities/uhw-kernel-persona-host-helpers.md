---
capability: uhw-kernel-persona-host-helpers
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.KillCounterCalls@8414951999
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.LaunchKills@2aac021add
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.LaunchKills.__init__@cecbad15ec
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.LaunchKills.find_new_kills@3c1b0f9552
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.LaunchKills.is_kill_told@2e73eef687
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.LaunchKills.stop@7966ebf11d
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.is_process_alive@ab26b73bb8
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.AdoptedProcess@0b1983565d
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.AdoptedProcess.__init__@85af93f876
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.AdoptedProcess.is_running@e5bcaaafcb
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.AdoptedProcess.close@3becdd78ca
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.AdoptedProcess.wait@c3bc7ad52e
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.read_available@4ad961a843
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.build_adopted_process@683d0a29b3
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.read_engine_version@6dbd9b0270
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.find_shim_refusal@fb9b363089
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.get_loop_if_running@ab0130275b
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.find_scope_path@bdb4859f5f
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.is_hold_lifted_by@f43181b77f
---
# Persona host: adopted engines and kill-watch helpers

`uhw_kernel.persona_host` manages the personas of one kernel. This page is its module-level helpers. The class is on [[uhw-kernel-persona-host-launch]], [[uhw-kernel-persona-host-watch]] and [[uhw-kernel-persona-host-wake]].

- `KillCounterCalls` holds the four file calls the kill watch uses.
- `LaunchKills` is the memory kill state of one launch of one persona. `find_new_kills` counts new kills under the launch's lock. `is_kill_told` says whether any was told. `stop` ends the watch at its next timeout.
- `is_process_alive` checks whether a process with that id exists.
- `AdoptedProcess` is an engine this kernel did not start, shaped like an asyncio subprocess. `is_running` checks it, `wait` returns its exit code and `close` closes the three pipe ends it took over.
- `read_available` reads the bytes on a descriptor without blocking. `build_adopted_process` builds an `AdoptedProcess` from adopted pipe descriptors and drains buffered output.
- `read_engine_version` reads the engine binary's version.
- `find_shim_refusal` runs the shim's self-test and names why a launch must be refused, if it must. Given a box, the self-test is boxed and must also reach the kernel's socket.
- `is_hold_lifted_by` says whether a message lifts a hold. Only a person's own message lifts an operator's hold: a `voice` message, and for a socket frame one sent `human_to_ai`.
- `get_loop_if_running` returns the event loop running in this thread, or None.
- `find_scope_path` returns the cgroup scope path for a persona process.
