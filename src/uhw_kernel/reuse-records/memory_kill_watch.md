# Reuse records of the older functions of `memory_kill_watch`

Reviewer: Rachel. Head read: `15ae6d7`. Rulings rest on the source; no capability page was read.

## `memory_kill_watch.get_seeded_kill_count`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.memory_kill_watch.get_seeded_kill_count :: rs-e4c58e5df2 :: unified-headless-wrapper-builder:uhw_kernel.memory_kill_watch.KillCount :: UNRELATED :: does not seed a kill count
SEARCHED unified-headless-wrapper-builder:uhw_kernel.memory_kill_watch.get_seeded_kill_count :: rs-e4c58e5df2 :: unified-headless-wrapper-builder:uhw_kernel.memory_kill_watch.read_oom_kill_count :: RELATED :: reads the count from the file's text with the same zero default
SEARCHED unified-headless-wrapper-builder:uhw_kernel.memory_kill_watch.get_seeded_kill_count :: rs-e4c58e5df2 :: unified-headless-wrapper-builder:uhw_kernel.capacity.CgroupReader :: UNRELATED :: does not seed a kill count
SEARCHED unified-headless-wrapper-builder:uhw_kernel.memory_kill_watch.get_seeded_kill_count :: rs-e4c58e5df2 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.begin_adopted_kill_watch :: RELATED :: its caller
SEARCHED unified-headless-wrapper-builder:uhw_kernel.memory_kill_watch.get_seeded_kill_count :: rs-e4c58e5df2 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.LaunchKills :: UNRELATED :: does not seed a kill count
SEARCHED unified-headless-wrapper-builder:uhw_kernel.memory_kill_watch.get_seeded_kill_count :: rs-e4c58e5df2 :: unified-headless-wrapper-builder:uhw_kernel.capacity.CgroupReader.sample :: UNRELATED :: does not seed a kill count
SEARCHED unified-headless-wrapper-builder:uhw_kernel.memory_kill_watch.get_seeded_kill_count :: rs-e4c58e5df2 :: unified-headless-wrapper-builder:uhw_kernel.memory_kill_watch.read_counter :: UNRELATED :: does not seed a kill count
SEARCHED unified-headless-wrapper-builder:uhw_kernel.memory_kill_watch.get_seeded_kill_count :: rs-e4c58e5df2 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_launch_kills :: UNRELATED :: does not seed a kill count
SEARCHED unified-headless-wrapper-builder:uhw_kernel.memory_kill_watch.get_seeded_kill_count :: rs-e4c58e5df2 :: unified-headless-wrapper-builder:uhw_kernel.memory_kill_watch.KillCount.find_new_kills :: UNRELATED :: does not seed a kill count
SEARCHED unified-headless-wrapper-builder:uhw_kernel.memory_kill_watch.get_seeded_kill_count :: rs-e4c58e5df2 :: unified-headless-wrapper-builder:uhw_kernel.memory_kill_watch.open_kill_counter :: UNRELATED :: does not seed a kill count
SEARCHED unified-headless-wrapper-builder:uhw_kernel.memory_kill_watch.get_seeded_kill_count :: rs-e4c58e5df2 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_session :: UNRELATED :: does not seed a kill count
SEARCHED unified-headless-wrapper-builder:uhw_kernel.memory_kill_watch.get_seeded_kill_count :: rs-e4c58e5df2 :: unified-headless-wrapper-builder:uhw_kernel.capacity.CgroupReader.__init__ :: UNRELATED :: does not seed a kill count
SEARCHED unified-headless-wrapper-builder:uhw_kernel.memory_kill_watch.get_seeded_kill_count :: rs-e4c58e5df2 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.quick_smoke_test :: UNRELATED :: does not seed a kill count
SEARCHED unified-headless-wrapper-builder:uhw_kernel.memory_kill_watch.get_seeded_kill_count :: rs-e4c58e5df2 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_reread.AdmissionConfigurationReader.__init__ :: UNRELATED :: does not seed a kill count
RULING unified-headless-wrapper-builder:uhw_kernel.memory_kill_watch.get_seeded_kill_count :: DISTINCT it states the ruled start count of an adopted engine, zero when the file gave none :: reuse-receipt: 31e96c675439745b :: search: rs-e4c58e5df2
REUSE-OUTCOME 31e96c675439745b :: rs-e4c58e5df2 :: WROTE_NEW returns the count or zero :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```
