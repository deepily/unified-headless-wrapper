# Reuse records of the older functions of `capacity`

Reviewer: Rachel. Head read: `15ae6d7`. Rulings rest on the source; no capability page was read.

## `capacity.MemoryLines.find_crossings`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.capacity.MemoryLines.find_crossings :: rs-ad5cdbe716 :: unified-headless-wrapper-builder:uhw_kernel.capacity.MemoryLines :: RELATED :: the class it is a method of
SEARCHED unified-headless-wrapper-builder:uhw_kernel.capacity.MemoryLines.find_crossings :: rs-ad5cdbe716 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.evaluate_memory_lines :: RELATED :: the host's callers that feed it samples and act on its answer
SEARCHED unified-headless-wrapper-builder:uhw_kernel.capacity.MemoryLines.find_crossings :: rs-ad5cdbe716 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.sample_memory :: RELATED :: the host's callers that feed it samples and act on its answer
SEARCHED unified-headless-wrapper-builder:uhw_kernel.capacity.MemoryLines.find_crossings :: rs-ad5cdbe716 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.assess_pressure :: RELATED :: the like idea for context tokens, on other thresholds and state
SEARCHED unified-headless-wrapper-builder:uhw_kernel.capacity.MemoryLines.find_crossings :: rs-ad5cdbe716 :: unified-headless-wrapper-builder:uhw_kernel.manifest.validate_manifest :: UNRELATED :: does not find memory line crossings
SEARCHED unified-headless-wrapper-builder:uhw_kernel.capacity.MemoryLines.find_crossings :: rs-ad5cdbe716 :: unified-headless-wrapper-builder:uhw_kernel.api.check_voice_names :: UNRELATED :: does not find memory line crossings
SEARCHED unified-headless-wrapper-builder:uhw_kernel.capacity.MemoryLines.find_crossings :: rs-ad5cdbe716 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.singleton :: UNRELATED :: does not find memory line crossings
RULING unified-headless-wrapper-builder:uhw_kernel.capacity.MemoryLines.find_crossings :: DISTINCT it keeps which memory lines a persona has crossed and paces respins, which no other function holds :: reuse-receipt: 65d98fa94c7cb645 :: search: rs-ad5cdbe716
REUSE-OUTCOME 65d98fa94c7cb645 :: rs-ad5cdbe716 :: WROTE_NEW returns the new line and action pairs for one memory sample :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `capacity.build_oomd_reading`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.capacity.build_oomd_reading :: rs-18a56817fe :: unified-headless-wrapper-builder:uhw_kernel.__main__.read_host_oomd :: RELATED :: its caller, which runs the commands
SEARCHED unified-headless-wrapper-builder:uhw_kernel.capacity.build_oomd_reading :: rs-18a56817fe :: unified-headless-wrapper-builder:uhw_kernel.__main__.main :: UNRELATED :: does not parse the oomd answers
SEARCHED unified-headless-wrapper-builder:uhw_kernel.capacity.build_oomd_reading :: rs-18a56817fe :: unified-headless-wrapper-builder:uhw_kernel.engine_account_host.run_process :: RELATED :: runs a command; parses nothing
SEARCHED unified-headless-wrapper-builder:uhw_kernel.capacity.build_oomd_reading :: rs-18a56817fe :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_services :: UNRELATED :: does not parse the oomd answers
SEARCHED unified-headless-wrapper-builder:uhw_kernel.capacity.build_oomd_reading :: rs-18a56817fe :: unified-headless-wrapper-builder:uhw_kernel.capacity.HostConfig :: UNRELATED :: does not parse the oomd answers
SEARCHED unified-headless-wrapper-builder:uhw_kernel.capacity.build_oomd_reading :: rs-18a56817fe :: unified-headless-wrapper-builder:uhw_kernel.registry.classify_refusal :: UNRELATED :: does not parse the oomd answers
SEARCHED unified-headless-wrapper-builder:uhw_kernel.capacity.build_oomd_reading :: rs-18a56817fe :: unified-headless-wrapper-builder:uhw_kernel.session.Session.assess_pressure :: UNRELATED :: does not parse the oomd answers
SEARCHED unified-headless-wrapper-builder:uhw_kernel.capacity.build_oomd_reading :: rs-18a56817fe :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.load_context_pressure :: UNRELATED :: does not parse the oomd answers
RULING unified-headless-wrapper-builder:uhw_kernel.capacity.build_oomd_reading :: DISTINCT it parses the two systemctl answers into host.oomd, and no other function reads those answers :: reuse-receipt: 20c2a3965fd81a04 :: search: rs-18a56817fe
REUSE-OUTCOME 20c2a3965fd81a04 :: rs-18a56817fe :: WROTE_NEW returns active and user_service_pressure with null for what cannot be read :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `capacity.has_room_to_wake`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.capacity.has_room_to_wake :: rs-2e340c182f :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.has_room_to_wake :: RELATED :: the host method that only calls this function
SEARCHED unified-headless-wrapper-builder:uhw_kernel.capacity.has_room_to_wake :: rs-2e340c182f :: unified-headless-wrapper-builder:uhw_kernel.capacity.check_capacity :: RELATED :: capacity sums over batches, used to count what fits
SEARCHED unified-headless-wrapper-builder:uhw_kernel.capacity.has_room_to_wake :: rs-2e340c182f :: unified-headless-wrapper-builder:uhw_kernel.capacity.count_fitting :: RELATED :: capacity sums over batches, used to count what fits
SEARCHED unified-headless-wrapper-builder:uhw_kernel.capacity.has_room_to_wake :: rs-2e340c182f :: unified-headless-wrapper-builder:uhw_kernel.admission.admit :: RELATED :: admission of spawns and the deferral after this check says no
SEARCHED unified-headless-wrapper-builder:uhw_kernel.capacity.has_room_to_wake :: rs-2e340c182f :: unified-headless-wrapper-builder:uhw_kernel.admission.CapacityContext :: UNRELATED :: does not decide whether a persona can be woken
SEARCHED unified-headless-wrapper-builder:uhw_kernel.capacity.has_room_to_wake :: rs-2e340c182f :: unified-headless-wrapper-builder:uhw_kernel.engine_account.EngineAccount :: UNRELATED :: does not decide whether a persona can be woken
SEARCHED unified-headless-wrapper-builder:uhw_kernel.capacity.has_room_to_wake :: rs-2e340c182f :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not decide whether a persona can be woken
SEARCHED unified-headless-wrapper-builder:uhw_kernel.capacity.has_room_to_wake :: rs-2e340c182f :: unified-headless-wrapper-builder:uhw_kernel.admission.defer_wake :: RELATED :: admission of spawns and the deferral after this check says no
SEARCHED unified-headless-wrapper-builder:uhw_kernel.capacity.has_room_to_wake :: rs-2e340c182f :: unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_hibernation_advice :: UNRELATED :: does not decide whether a persona can be woken
RULING unified-headless-wrapper-builder:uhw_kernel.capacity.has_room_to_wake :: DISTINCT it applies the one-persona room check for a wake, which check_capacity does for a batch of spawns :: reuse-receipt: 459179fc77a65012 :: search: rs-2e340c182f
REUSE-OUTCOME 459179fc77a65012 :: rs-2e340c182f :: WROTE_NEW lets an awake persona through and otherwise needs one engine to fit :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `capacity.get_running_rows`

Repeated by the author (Tiberius) after the tidy of the repeated functions, worktree on `361b134`. Rulings rest on the source.

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.capacity.get_running_rows :: rs-97aa169782 :: unified-headless-wrapper-builder:uhw_kernel.quota_turn.is_running :: RELATED :: the same test over one dict row; both read NOT_RUNNING
SEARCHED unified-headless-wrapper-builder:uhw_kernel.capacity.get_running_rows :: rs-97aa169782 :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.get_registry_states :: UNRELATED :: does not filter rows to the running ones
SEARCHED unified-headless-wrapper-builder:uhw_kernel.capacity.get_running_rows :: rs-97aa169782 :: unified-headless-wrapper-builder:uhw_kernel.registry.Registry.count_census :: UNRELATED :: does not filter rows to the running ones
SEARCHED unified-headless-wrapper-builder:uhw_kernel.capacity.get_running_rows :: rs-97aa169782 :: unified-headless-wrapper-builder:uhw_kernel.registry.Registry.list_rows :: RELATED :: lists rows without filtering by state
SEARCHED unified-headless-wrapper-builder:uhw_kernel.capacity.get_running_rows :: rs-97aa169782 :: unified-headless-wrapper-builder:uhw_kernel.lifecycle.plan_reattach :: UNRELATED :: does not filter rows to the running ones
SEARCHED unified-headless-wrapper-builder:uhw_kernel.capacity.get_running_rows :: rs-97aa169782 :: unified-headless-wrapper-builder:uhw_kernel.capacity.sum_committed_bytes :: RELATED :: its caller
SEARCHED unified-headless-wrapper-builder:uhw_kernel.capacity.get_running_rows :: rs-97aa169782 :: unified-headless-wrapper-builder:uhw_kernel.admission.admit :: UNRELATED :: does not filter rows to the running ones
SEARCHED unified-headless-wrapper-builder:uhw_kernel.capacity.get_running_rows :: rs-97aa169782 :: unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.build_signature :: UNRELATED :: does not filter rows to the running ones
SEARCHED unified-headless-wrapper-builder:uhw_kernel.capacity.get_running_rows :: rs-97aa169782 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not filter rows to the running ones
SEARCHED unified-headless-wrapper-builder:uhw_kernel.capacity.get_running_rows :: rs-97aa169782 :: unified-headless-wrapper-builder:uhw_kernel.registry.Registry.admit_spawn :: UNRELATED :: does not filter rows to the running ones
SEARCHED unified-headless-wrapper-builder:uhw_kernel.capacity.get_running_rows :: rs-97aa169782 :: unified-headless-wrapper-builder:uhw_kernel.capacity.has_room_to_wake :: UNRELATED :: does not filter rows to the running ones
SEARCHED unified-headless-wrapper-builder:uhw_kernel.capacity.get_running_rows :: rs-97aa169782 :: unified-headless-wrapper-builder:uhw_kernel.admission.defer_wake :: UNRELATED :: does not filter rows to the running ones
RULING unified-headless-wrapper-builder:uhw_kernel.capacity.get_running_rows :: DISTINCT it filters a list of row objects to those running; is_running judges one row held as a dict :: reuse-receipt: ca7a14134239777c :: search: rs-97aa169782
REUSE-OUTCOME ca7a14134239777c :: rs-97aa169782 :: WROTE_NEW filters by quota_turn's NOT_RUNNING states :: 52f760d1-d23f-488c-adfb-fad4efe30895#diff
```
