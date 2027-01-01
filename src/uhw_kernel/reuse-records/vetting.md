# Reuse records of the older functions of `vetting`

Reviewer: Rachel. Head read: `15ae6d7`. Rulings rest on the source; no capability page was read.

## `vetting.build_program_key`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.build_program_key :: rs-2bdc00f358 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_reread.get_file_identity :: RELATED :: Reads a file identity of path, size and time for configuration reread.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.build_program_key :: rs-2bdc00f358 :: unified-headless-wrapper-builder:uhw_kernel.vetting.read_program_key :: RELATED :: Builds the values and calls it.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.build_program_key :: rs-2bdc00f358 :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.read_file_facts :: UNRELATED :: Digests, clocks and frame builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.build_program_key :: rs-2bdc00f358 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.quick_smoke_test :: UNRELATED :: Digests, clocks and frame builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.build_program_key :: rs-2bdc00f358 :: unified-headless-wrapper-builder:uhw_kernel.settings_digest.compute_canonical_digest :: UNRELATED :: Digests, clocks and frame builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.build_program_key :: rs-2bdc00f358 :: unified-headless-wrapper-builder:uhw_kernel.watch.cut_clock :: UNRELATED :: Digests, clocks and frame builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.build_program_key :: rs-2bdc00f358 :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_message_from_frame :: UNRELATED :: Digests, clocks and frame builders.
RULING unified-headless-wrapper-builder:uhw_kernel.vetting.build_program_key :: DISTINCT It names the three values of a program file's key. :: reuse-receipt: fdf32033bae18d96 :: search: rs-2bdc00f358
REUSE-OUTCOME fdf32033bae18d96 :: rs-2bdc00f358 :: WROTE_NEW the cache key of a program file :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `vetting.change_entry`

The lookup answered `BUDGET_SPENT` and left 28 of 128 entries unchecked.

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.change_entry :: rs-0607324076 :: unified-headless-wrapper-builder:uhw_kernel.file_reading.read_json_object :: UNRELATED :: Loaders, thread hand-offs and settlements that call for other work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.change_entry :: rs-0607324076 :: unified-headless-wrapper-builder:uhw_kernel.gate_settlement.build_settle_gate :: UNRELATED :: Loaders, thread hand-offs and settlements that call for other work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.change_entry :: rs-0607324076 :: unified-headless-wrapper-builder:uhw_kernel.api.KernelServices :: UNRELATED :: Loaders, thread hand-offs and settlements that call for other work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.change_entry :: rs-0607324076 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.GuardPool.run_call :: UNRELATED :: Loaders, thread hand-offs and settlements that call for other work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.change_entry :: rs-0607324076 :: unified-headless-wrapper-builder:uhw_kernel.job_table.run_on_loop :: UNRELATED :: Loaders, thread hand-offs and settlements that call for other work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.change_entry :: rs-0607324076 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_on_loop :: UNRELATED :: Loaders, thread hand-offs and settlements that call for other work.
RULING unified-headless-wrapper-builder:uhw_kernel.vetting.change_entry :: DISTINCT It is the one write of the vetted-versions file, applying a change to one entry. :: reuse-receipt: fc4773448b5804a2 :: search: rs-0607324076
REUSE-OUTCOME fc4773448b5804a2 :: rs-0607324076 :: WROTE_NEW the change of a vetting entry :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `vetting.decide_at_launch`

The lookup answered `BUDGET_SPENT` and left 28 of 128 entries unchecked.

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.decide_at_launch :: rs-91c4931ade :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.check_vetting :: RELATED :: The launch steps above it.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.decide_at_launch :: rs-91c4931ade :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_answer :: RELATED :: Calls it for a stored entry.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.decide_at_launch :: rs-91c4931ade :: unified-headless-wrapper-builder:uhw_kernel.session.Session.ask_vetting :: RELATED :: The launch steps above it.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.decide_at_launch :: rs-91c4931ade :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_launch_with_files :: UNRELATED :: Record builders and entry points.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.decide_at_launch :: rs-91c4931ade :: unified-headless-wrapper-builder:uhw_kernel.kept_lines.build_record :: UNRELATED :: Record builders and entry points.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.decide_at_launch :: rs-91c4931ade :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: Record builders and entry points.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.decide_at_launch :: rs-91c4931ade :: unified-headless-wrapper-builder:uhw_kernel.control_api.create_application :: UNRELATED :: Record builders and entry points.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.decide_at_launch :: rs-91c4931ade :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.main :: UNRELATED :: Record builders and entry points.
RULING unified-headless-wrapper-builder:uhw_kernel.vetting.decide_at_launch :: DISTINCT It says from the policy and the stored verdict whether to launch, refuse or try. :: reuse-receipt: 27397f6d9e8d1c50 :: search: rs-91c4931ade
REUSE-OUTCOME 27397f6d9e8d1c50 :: rs-91c4931ade :: WROTE_NEW the launch decision of an entry :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `vetting.decide_verdict`

The lookup answered `BUDGET_SPENT` and left 28 of 128 entries unchecked.

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.decide_verdict :: rs-fbb40d461a :: unified-headless-wrapper-builder:uhw_kernel.builtin_tools.compare_vetting_reply :: UNRELATED :: Reply checks and configuration readers.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.decide_verdict :: rs-fbb40d461a :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_one_trial :: UNRELATED :: Reply checks and configuration readers.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.decide_verdict :: rs-fbb40d461a :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.check_vetting :: UNRELATED :: Reply checks and configuration readers.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.decide_verdict :: rs-fbb40d461a :: unified-headless-wrapper-builder:uhw_kernel.persona_name.NameRefused.__init__ :: UNRELATED :: Reply checks and configuration readers.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.decide_verdict :: rs-fbb40d461a :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.read_evidence :: RELATED :: Calls it.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.decide_verdict :: rs-fbb40d461a :: unified-headless-wrapper-builder:uhw_kernel.vetting_trial.compare_tools :: RELATED :: Makes the comparison it reads.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.decide_verdict :: rs-fbb40d461a :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.probe_and_store :: UNRELATED :: Reply checks and configuration readers.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.decide_verdict :: rs-fbb40d461a :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager._get_typed_value :: UNRELATED :: Reply checks and configuration readers.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.decide_verdict :: rs-fbb40d461a :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager.exists :: UNRELATED :: Reply checks and configuration readers.
RULING unified-headless-wrapper-builder:uhw_kernel.vetting.decide_verdict :: DISTINCT It decides a trial's verdict from the three checks. :: reuse-receipt: 7d917f802612713d :: search: rs-fbb40d461a
REUSE-OUTCOME 7d917f802612713d :: rs-fbb40d461a :: WROTE_NEW the verdict of a trial :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `vetting.find_previous_interrupt`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.find_previous_interrupt :: rs-bf2288f0d7 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_vetted_data :: UNRELATED :: Host reads and rendering.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.find_previous_interrupt :: rs-bf2288f0d7 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.describe_engines :: UNRELATED :: Host reads and rendering.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.find_previous_interrupt :: rs-bf2288f0d7 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_answer :: UNRELATED :: Host reads and rendering.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.find_previous_interrupt :: rs-bf2288f0d7 :: unified-headless-wrapper-builder:uhw_kernel.vetting.read_vetted_engines :: RELATED :: Reads the data it searches.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.find_previous_interrupt :: rs-bf2288f0d7 :: unified-headless-wrapper-builder:uhw_kernel.vetting.is_judged :: RELATED :: The test of a judged entry that it uses.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.find_previous_interrupt :: rs-bf2288f0d7 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: Host reads and rendering.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.find_previous_interrupt :: rs-bf2288f0d7 :: unified-headless-wrapper-builder:uhw_kernel.inbox.render_envelope :: UNRELATED :: Host reads and rendering.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.find_previous_interrupt :: rs-bf2288f0d7 :: unified-headless-wrapper-builder:uhw_kernel.api.KernelServices :: UNRELATED :: Host reads and rendering.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.find_previous_interrupt :: rs-bf2288f0d7 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.requeue_crash_block :: UNRELATED :: Host reads and rendering.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.find_previous_interrupt :: rs-bf2288f0d7 :: unified-headless-wrapper-builder:uhw_kernel.vetting.record_verdict :: UNRELATED :: Host reads and rendering.
RULING unified-headless-wrapper-builder:uhw_kernel.vetting.find_previous_interrupt :: DISTINCT It finds the interrupt answer of the engine's latest judged entry. :: reuse-receipt: d5dae8255a7843ec :: search: rs-bf2288f0d7
REUSE-OUTCOME d5dae8255a7843ec :: rs-bf2288f0d7 :: WROTE_NEW the previous interrupt answer :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `vetting.find_spawn_reason`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.find_spawn_reason :: rs-b6cb1cdad2 :: unified-headless-wrapper-builder:uhw_kernel.vetting_trial.build_unfinished :: UNRELATED :: Other reason words, types and loaders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.find_spawn_reason :: rs-b6cb1cdad2 :: unified-headless-wrapper-builder:uhw_kernel.launch_outcome.get_reason :: UNRELATED :: Other reason words, types and loaders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.find_spawn_reason :: rs-b6cb1cdad2 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.close_unfinished :: RELATED :: Use it.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.find_spawn_reason :: rs-b6cb1cdad2 :: unified-headless-wrapper-builder:uhw_kernel.persona_name.NameRefused :: UNRELATED :: Other reason words, types and loaders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.find_spawn_reason :: rs-b6cb1cdad2 :: unified-headless-wrapper-builder:uhw_kernel.vetting.TrialOutcome :: UNRELATED :: Other reason words, types and loaders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.find_spawn_reason :: rs-b6cb1cdad2 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.tell_unfinished :: UNRELATED :: Other reason words, types and loaders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.find_spawn_reason :: rs-b6cb1cdad2 :: unified-headless-wrapper-builder:uhw_kernel.launch.LaunchRefused :: UNRELATED :: Other reason words, types and loaders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.find_spawn_reason :: rs-b6cb1cdad2 :: unified-headless-wrapper-builder:uhw_kernel.persona_name.NameRefused.__init__ :: UNRELATED :: Other reason words, types and loaders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.find_spawn_reason :: rs-b6cb1cdad2 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.play :: UNRELATED :: Other reason words, types and loaders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.find_spawn_reason :: rs-b6cb1cdad2 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.settle_vetting :: RELATED :: Use it.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.find_spawn_reason :: rs-b6cb1cdad2 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.quick_smoke_test :: UNRELATED :: Other reason words, types and loaders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.find_spawn_reason :: rs-b6cb1cdad2 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager.__init__ :: UNRELATED :: Other reason words, types and loaders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.find_spawn_reason :: rs-b6cb1cdad2 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.load_context_windows :: UNRELATED :: Other reason words, types and loaders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.find_spawn_reason :: rs-b6cb1cdad2 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.load_memory :: UNRELATED :: Other reason words, types and loaders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.find_spawn_reason :: rs-b6cb1cdad2 :: unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.parse_switch :: UNRELATED :: Other reason words, types and loaders.
RULING unified-headless-wrapper-builder:uhw_kernel.vetting.find_spawn_reason :: DISTINCT It maps an unfinished cause to the spawn reason word. :: reuse-receipt: aa1fc196ff1896db :: search: rs-b6cb1cdad2
REUSE-OUTCOME aa1fc196ff1896db :: rs-b6cb1cdad2 :: WROTE_NEW the spawn reason of an unfinished trial :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `vetting.find_version_by_program_key`

The lookup answered `BUDGET_SPENT` and left 28 of 128 entries unchecked.

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.find_version_by_program_key :: rs-1d97b59e25 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_vetted_data :: UNRELATED :: Other engine listings and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.find_version_by_program_key :: rs-1d97b59e25 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.describe_engines :: UNRELATED :: Other engine listings and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.find_version_by_program_key :: rs-1d97b59e25 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_vetted_version :: RELATED :: Calls it.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.find_version_by_program_key :: rs-1d97b59e25 :: unified-headless-wrapper-builder:uhw_kernel.cli.list_engines :: UNRELATED :: Other engine listings and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.find_version_by_program_key :: rs-1d97b59e25 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: Other engine listings and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.find_version_by_program_key :: rs-1d97b59e25 :: unified-headless-wrapper-builder:uhw_kernel.config.utility_stand_in.register_stand_in :: UNRELATED :: Other engine listings and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.find_version_by_program_key :: rs-1d97b59e25 :: unified-headless-wrapper-builder:uhw_kernel.launch_outcome.is_quiet_turn :: UNRELATED :: Other engine listings and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.find_version_by_program_key :: rs-1d97b59e25 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager._scan_and_update_keys :: UNRELATED :: Other engine listings and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.find_version_by_program_key :: rs-1d97b59e25 :: unified-headless-wrapper-builder:uhw_kernel.control_api.identify_caller :: UNRELATED :: Other engine listings and unrelated steps.
RULING unified-headless-wrapper-builder:uhw_kernel.vetting.find_version_by_program_key :: DISTINCT It finds the judged version made from this very program file. :: reuse-receipt: fda6cc4d0498643e :: search: rs-1d97b59e25
REUSE-OUTCOME fda6cc4d0498643e :: rs-1d97b59e25 :: WROTE_NEW the version behind a program key :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```
