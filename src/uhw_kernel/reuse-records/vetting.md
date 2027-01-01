# Reuse records of the older functions of `vetting`

Reviewer: Tiffany. Head read: `15ae6d7`. Rulings rest on the source; no capability page was read.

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

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.change_entry :: rs-3c3307437e :: unified-headless-wrapper-builder:uhw_kernel.vetting.read_vetted_engines :: RELATED :: The read it starts from.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.change_entry :: rs-3c3307437e :: unified-headless-wrapper-builder:uhw_kernel.file_reading.read_json_object :: UNRELATED :: Loaders, thread hand-offs and settlements that call for other work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.change_entry :: rs-3c3307437e :: unified-headless-wrapper-builder:uhw_kernel.vetting.record_verdict :: RELATED :: Callers that hand it their change.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.change_entry :: rs-3c3307437e :: unified-headless-wrapper-builder:uhw_kernel.vetting.rewrite_program_key :: RELATED :: Callers that hand it their change.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.change_entry :: rs-3c3307437e :: unified-headless-wrapper-builder:uhw_kernel.gate_settlement.build_settle_gate :: UNRELATED :: Loaders, thread hand-offs and settlements that call for other work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.change_entry :: rs-3c3307437e :: unified-headless-wrapper-builder:uhw_kernel.api.KernelServices :: UNRELATED :: Loaders, thread hand-offs and settlements that call for other work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.change_entry :: rs-3c3307437e :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.GuardPool.run_call :: UNRELATED :: Loaders, thread hand-offs and settlements that call for other work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.change_entry :: rs-3c3307437e :: unified-headless-wrapper-builder:uhw_kernel.job_table.run_on_loop :: UNRELATED :: Loaders, thread hand-offs and settlements that call for other work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.change_entry :: rs-3c3307437e :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_on_loop :: UNRELATED :: Loaders, thread hand-offs and settlements that call for other work.
RULING unified-headless-wrapper-builder:uhw_kernel.vetting.change_entry :: DISTINCT It is the one write of the vetted-versions file, applying a change to one entry. :: reuse-receipt: 71715cdaff5628cc :: search: rs-3c3307437e
REUSE-OUTCOME 71715cdaff5628cc :: rs-3c3307437e :: WROTE_NEW the change of a vetting entry :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `vetting.decide_at_launch`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.decide_at_launch :: rs-3fde9fce91 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.check_vetting :: RELATED :: The launch steps above it.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.decide_at_launch :: rs-3fde9fce91 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_answer :: RELATED :: Calls it for a stored entry.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.decide_at_launch :: rs-3fde9fce91 :: unified-headless-wrapper-builder:uhw_kernel.vetting.VettingAnswer :: RELATED :: The answer type built from its result.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.decide_at_launch :: rs-3fde9fce91 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.ask_vetting :: RELATED :: The launch steps above it.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.decide_at_launch :: rs-3fde9fce91 :: unified-headless-wrapper-builder:uhw_kernel.vetting.is_judged :: RELATED :: Tests for either verdict, while this separates them and reads the policy.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.decide_at_launch :: rs-3fde9fce91 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_launch_with_files :: UNRELATED :: Record builders and entry points.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.decide_at_launch :: rs-3fde9fce91 :: unified-headless-wrapper-builder:uhw_kernel.kept_lines.build_record :: UNRELATED :: Record builders and entry points.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.decide_at_launch :: rs-3fde9fce91 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: Record builders and entry points.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.decide_at_launch :: rs-3fde9fce91 :: unified-headless-wrapper-builder:uhw_kernel.control_api.create_application :: UNRELATED :: Record builders and entry points.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.decide_at_launch :: rs-3fde9fce91 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.main :: UNRELATED :: Record builders and entry points.
RULING unified-headless-wrapper-builder:uhw_kernel.vetting.decide_at_launch :: DISTINCT It says from the policy and the stored verdict whether to launch, refuse or try. :: reuse-receipt: a3495f63021e9e02 :: search: rs-3fde9fce91
REUSE-OUTCOME a3495f63021e9e02 :: rs-3fde9fce91 :: WROTE_NEW the launch decision of an entry :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `vetting.decide_verdict`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.decide_verdict :: rs-6e95d65370 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.read_evidence :: RELATED :: Calls it.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.decide_verdict :: rs-6e95d65370 :: unified-headless-wrapper-builder:uhw_kernel.vetting.TrialOutcome :: RELATED :: The outcome type built from its result.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.decide_verdict :: rs-6e95d65370 :: unified-headless-wrapper-builder:uhw_kernel.vetting_trial.find_shell_call :: UNRELATED :: Pick evidence from frames and records.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.decide_verdict :: rs-6e95d65370 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.run :: RELATED :: The trial that ends in such a verdict.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.decide_verdict :: rs-6e95d65370 :: unified-headless-wrapper-builder:uhw_kernel.vetting_trial.find_gate_asks :: UNRELATED :: Pick evidence from frames and records.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.decide_verdict :: rs-6e95d65370 :: unified-headless-wrapper-builder:uhw_kernel.builtin_tools.compare_vetting_reply :: UNRELATED :: Reply checks and configuration readers.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.decide_verdict :: rs-6e95d65370 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_one_trial :: UNRELATED :: Reply checks and configuration readers.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.decide_verdict :: rs-6e95d65370 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.check_vetting :: UNRELATED :: Reply checks and configuration readers.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.decide_verdict :: rs-6e95d65370 :: unified-headless-wrapper-builder:uhw_kernel.vetting_trial.read_hook_state :: RELATED :: Classes the hook evidence that one of its checks is told.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.decide_verdict :: rs-6e95d65370 :: unified-headless-wrapper-builder:uhw_kernel.vetting_trial.compare_tools :: RELATED :: Makes the comparison it reads.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.decide_verdict :: rs-6e95d65370 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.probe_and_store :: UNRELATED :: Reply checks and configuration readers.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.decide_verdict :: rs-6e95d65370 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager._get_typed_value :: UNRELATED :: Reply checks and configuration readers.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.decide_verdict :: rs-6e95d65370 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager.exists :: UNRELATED :: Reply checks and configuration readers.
RULING unified-headless-wrapper-builder:uhw_kernel.vetting.decide_verdict :: DISTINCT It decides a trial's verdict from the three checks. :: reuse-receipt: 19a7311279c93077 :: search: rs-6e95d65370
REUSE-OUTCOME 19a7311279c93077 :: rs-6e95d65370 :: WROTE_NEW the verdict of a trial :: 9da055ed-3038-441d-875a-019d134a56eb#diff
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

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.find_version_by_program_key :: rs-21a987e84b :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_vetted_data :: UNRELATED :: Other engine listings and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.find_version_by_program_key :: rs-21a987e84b :: unified-headless-wrapper-builder:uhw_kernel.vetting.read_vetted_engines :: RELATED :: Supplies the data it searches.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.find_version_by_program_key :: rs-21a987e84b :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.describe_engines :: UNRELATED :: Other engine listings and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.find_version_by_program_key :: rs-21a987e84b :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_vetted_version :: RELATED :: Calls it.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.find_version_by_program_key :: rs-21a987e84b :: unified-headless-wrapper-builder:uhw_kernel.vetting.read_program_key :: RELATED :: Builds the key it is given.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.find_version_by_program_key :: rs-21a987e84b :: unified-headless-wrapper-builder:uhw_kernel.cli.list_engines :: UNRELATED :: Other engine listings and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.find_version_by_program_key :: rs-21a987e84b :: unified-headless-wrapper-builder:uhw_kernel.vetting.is_judged :: RELATED :: The test it applies to each entry.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.find_version_by_program_key :: rs-21a987e84b :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: Other engine listings and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.find_version_by_program_key :: rs-21a987e84b :: unified-headless-wrapper-builder:uhw_kernel.config.utility_stand_in.register_stand_in :: UNRELATED :: Other engine listings and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.find_version_by_program_key :: rs-21a987e84b :: unified-headless-wrapper-builder:uhw_kernel.launch_outcome.is_quiet_turn :: UNRELATED :: Other engine listings and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.find_version_by_program_key :: rs-21a987e84b :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager._scan_and_update_keys :: UNRELATED :: Other engine listings and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.find_version_by_program_key :: rs-21a987e84b :: unified-headless-wrapper-builder:uhw_kernel.control_api.identify_caller :: UNRELATED :: Other engine listings and unrelated steps.
RULING unified-headless-wrapper-builder:uhw_kernel.vetting.find_version_by_program_key :: DISTINCT It finds the judged version made from this very program file. :: reuse-receipt: 1734e4592da9cd72 :: search: rs-21a987e84b
REUSE-OUTCOME 1734e4592da9cd72 :: rs-21a987e84b :: WROTE_NEW the version behind a program key :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `vetting.find_vetted_engines_path`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.find_vetted_engines_path :: rs-761945c2db :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.get_kernel_directory :: UNRELATED :: Kernel directory and host work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.find_vetted_engines_path :: rs-761945c2db :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_vetted_path :: RELATED :: The host's method for its own record's path.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.find_vetted_engines_path :: rs-761945c2db :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_vetted_data :: UNRELATED :: Kernel directory and host work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.find_vetted_engines_path :: rs-761945c2db :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: Kernel directory and host work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.find_vetted_engines_path :: rs-761945c2db :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.__init__ :: UNRELATED :: Kernel directory and host work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.find_vetted_engines_path :: rs-761945c2db :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.prepare_service :: UNRELATED :: Kernel directory and host work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.find_vetted_engines_path :: rs-761945c2db :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_session :: UNRELATED :: Kernel directory and host work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.find_vetted_engines_path :: rs-761945c2db :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.run :: UNRELATED :: Kernel directory and host work.
RULING unified-headless-wrapper-builder:uhw_kernel.vetting.find_vetted_engines_path :: DISTINCT It joins a home folder to the vetted-versions file's path, and no other symbol names that path. :: reuse-receipt: 20e734bcf1bebd24 :: search: rs-761945c2db
REUSE-OUTCOME 20e734bcf1bebd24 :: rs-761945c2db :: WROTE_NEW the path of the vetted record :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `vetting.is_judged`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.is_judged :: rs-7c80437fda :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_answer :: UNRELATED :: Verdict types and unrelated readers.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.is_judged :: rs-7c80437fda :: unified-headless-wrapper-builder:uhw_kernel.gate.Decision :: UNRELATED :: Verdict types and unrelated readers.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.is_judged :: rs-7c80437fda :: unified-headless-wrapper-builder:uhw_kernel.vetting.VettingAnswer :: UNRELATED :: Verdict types and unrelated readers.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.is_judged :: rs-7c80437fda :: unified-headless-wrapper-builder:uhw_kernel.vetting.TrialOutcome :: UNRELATED :: Verdict types and unrelated readers.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.is_judged :: rs-7c80437fda :: unified-headless-wrapper-builder:uhw_kernel.vetting.decide_at_launch :: RELATED :: Reads the same verdict to decide a launch.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.is_judged :: rs-7c80437fda :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.read_evidence :: UNRELATED :: Verdict types and unrelated readers.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.is_judged :: rs-7c80437fda :: unified-headless-wrapper-builder:uhw_kernel.session.Session.ask_vetting :: UNRELATED :: Verdict types and unrelated readers.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.is_judged :: rs-7c80437fda :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_gate_answer :: UNRELATED :: Verdict types and unrelated readers.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.is_judged :: rs-7c80437fda :: unified-headless-wrapper-builder:uhw_kernel.vetting.decide_verdict :: UNRELATED :: Verdict types and unrelated readers.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.is_judged :: rs-7c80437fda :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.Ticket :: UNRELATED :: Verdict types and unrelated readers.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.is_judged :: rs-7c80437fda :: unified-headless-wrapper-builder:uhw_kernel.lupin_connection.load_lupin_connection :: UNRELATED :: Verdict types and unrelated readers.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.is_judged :: rs-7c80437fda :: unified-headless-wrapper-builder:uhw_kernel.config.engine_account_settings.load_pool_names :: UNRELATED :: Verdict types and unrelated readers.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.is_judged :: rs-7c80437fda :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: Verdict types and unrelated readers.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.is_judged :: rs-7c80437fda :: unified-headless-wrapper-builder:uhw_kernel.config.utility_stand_in.register_stand_in :: UNRELATED :: Verdict types and unrelated readers.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.is_judged :: rs-7c80437fda :: unified-headless-wrapper-builder:uhw_kernel.launch_outcome.is_quiet_turn :: UNRELATED :: Verdict types and unrelated readers.
RULING unified-headless-wrapper-builder:uhw_kernel.vetting.is_judged :: DISTINCT It is the test that an entry holds a passed or refused verdict. :: reuse-receipt: b2438794162e332f :: search: rs-7c80437fda
REUSE-OUTCOME b2438794162e332f :: rs-7c80437fda :: WROTE_NEW the test of a judged entry :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `vetting.read_program_key`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.read_program_key :: rs-21274d7d39 :: unified-headless-wrapper-builder:uhw_kernel.vetting.build_program_key :: RELATED :: Builds the key it returns.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.read_program_key :: rs-21274d7d39 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_reread.get_file_identity :: RELATED :: Reads inode, size and time of a configuration file.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.read_program_key :: rs-21274d7d39 :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.read_file_facts :: UNRELATED :: File facts and paths for other purposes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.read_program_key :: rs-21274d7d39 :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.read_folder_time :: UNRELATED :: File facts and paths for other purposes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.read_program_key :: rs-21274d7d39 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: File facts and paths for other purposes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.read_program_key :: rs-21274d7d39 :: unified-headless-wrapper-builder:uhw_kernel.cli.get_socket_path :: UNRELATED :: File facts and paths for other purposes.
RULING unified-headless-wrapper-builder:uhw_kernel.vetting.read_program_key :: DISTINCT It finds the program a launch runs and keys it by real path, inode and modified time. :: reuse-receipt: 82f4449b770c8728 :: search: rs-21274d7d39
REUSE-OUTCOME 82f4449b770c8728 :: rs-21274d7d39 :: WROTE_NEW the key of an engine's program file :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `vetting.read_vetted_engines`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.read_vetted_engines :: rs-6ea1633287 :: unified-headless-wrapper-builder:uhw_kernel.file_reading.read_json_object :: UNRELATED :: Text readers, requests and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.read_vetted_engines :: rs-6ea1633287 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_text_file :: UNRELATED :: Text readers, requests and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.read_vetted_engines :: rs-6ea1633287 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_vetted_data :: RELATED :: The host's guarded read above it.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.read_vetted_engines :: rs-6ea1633287 :: unified-headless-wrapper-builder:uhw_kernel.file_reading.read_text_file :: UNRELATED :: Text readers, requests and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.read_vetted_engines :: rs-6ea1633287 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.describe_engines :: UNRELATED :: Text readers, requests and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.read_vetted_engines :: rs-6ea1633287 :: unified-headless-wrapper-builder:uhw_kernel.rendered_places.read_plain_text :: UNRELATED :: Text readers, requests and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.read_vetted_engines :: rs-6ea1633287 :: unified-headless-wrapper-builder:uhw_kernel.lupin_sender.send_request :: UNRELATED :: Text readers, requests and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.read_vetted_engines :: rs-6ea1633287 :: unified-headless-wrapper-builder:uhw_kernel.session.SessionCollaborators :: UNRELATED :: Text readers, requests and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.read_vetted_engines :: rs-6ea1633287 :: unified-headless-wrapper-builder:uhw_kernel.registry.Registry.admit_spawn :: UNRELATED :: Text readers, requests and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.read_vetted_engines :: rs-6ea1633287 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: Text readers, requests and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.read_vetted_engines :: rs-6ea1633287 :: unified-headless-wrapper-builder:uhw_kernel.api.find_idempotent_reply :: UNRELATED :: Text readers, requests and wiring.
RULING unified-headless-wrapper-builder:uhw_kernel.vetting.read_vetted_engines :: DUPLICATE :: reuse-receipt: fed69e874af6b02f
REUSE-OUTCOME fed69e874af6b02f :: rs-6ea1633287 :: REUSED unified-headless-wrapper-builder:uhw_kernel.file_reading.read_json_object :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `vetting.record_verdict`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.record_verdict :: rs-bf256f00ce :: unified-headless-wrapper-builder:uhw_kernel.vetting.change_entry :: RELATED :: The writer it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.record_verdict :: rs-bf256f00ce :: unified-headless-wrapper-builder:uhw_kernel.kernel_clock.format_time :: RELATED :: Formats the time it stores.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.record_verdict :: rs-bf256f00ce :: unified-headless-wrapper-builder:uhw_kernel.kernel_clock.format_precise_time :: UNRELATED :: Time formats, host steps and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.record_verdict :: rs-bf256f00ce :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_one_trial :: RELATED :: Calls it.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.record_verdict :: rs-bf256f00ce :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_application_time :: UNRELATED :: Formats a time for the shim.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.record_verdict :: rs-bf256f00ce :: unified-headless-wrapper-builder:uhw_kernel.quota_keeper.QuotaKeeper.get_moment :: UNRELATED :: Time formats, host steps and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.record_verdict :: rs-bf256f00ce :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.check_vetting :: UNRELATED :: Time formats, host steps and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.record_verdict :: rs-bf256f00ce :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_forced_vetting :: UNRELATED :: Time formats, host steps and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.record_verdict :: rs-bf256f00ce :: unified-headless-wrapper-builder:uhw_kernel.vetting.TrialOutcome :: UNRELATED :: The outcome type.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.record_verdict :: rs-bf256f00ce :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.read_evidence :: UNRELATED :: Reads a trial's evidence and stores no verdict.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.record_verdict :: rs-bf256f00ce :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.__init__ :: UNRELATED :: Time formats, host steps and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.record_verdict :: rs-bf256f00ce :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: Time formats, host steps and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.record_verdict :: rs-bf256f00ce :: unified-headless-wrapper-builder:uhw_kernel.inbox.render_envelope :: UNRELATED :: Time formats, host steps and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.record_verdict :: rs-bf256f00ce :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_session :: UNRELATED :: Time formats, host steps and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.record_verdict :: rs-bf256f00ce :: unified-headless-wrapper-builder:uhw_kernel.vetting.find_previous_interrupt :: UNRELATED :: Time formats, host steps and wiring.
RULING unified-headless-wrapper-builder:uhw_kernel.vetting.record_verdict :: DISTINCT It writes the verdict's fields on a version's entry through change_entry and keeps what the tool gate wrote. :: reuse-receipt: c355d6f60252ecb9 :: search: rs-bf256f00ce
REUSE-OUTCOME c355d6f60252ecb9 :: rs-bf256f00ce :: WROTE_NEW the storing of a trial's verdict :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `vetting.rewrite_program_key`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.rewrite_program_key :: rs-5c32f1985b :: unified-headless-wrapper-builder:uhw_kernel.vetting.change_entry :: RELATED :: The writer and the test it uses.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.rewrite_program_key :: rs-5c32f1985b :: unified-headless-wrapper-builder:uhw_kernel.vetting.is_judged :: RELATED :: The writer and the test it uses.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.rewrite_program_key :: rs-5c32f1985b :: unified-headless-wrapper-builder:uhw_kernel.vetting.find_version_by_program_key :: UNRELATED :: Other vetting reads and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.rewrite_program_key :: rs-5c32f1985b :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_vetted_version :: UNRELATED :: Reads a version and calls this, and rewrites no key itself.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.rewrite_program_key :: rs-5c32f1985b :: unified-headless-wrapper-builder:uhw_kernel.vetting.read_vetted_engines :: UNRELATED :: Other vetting reads and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.rewrite_program_key :: rs-5c32f1985b :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_session :: UNRELATED :: Other vetting reads and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.rewrite_program_key :: rs-5c32f1985b :: unified-headless-wrapper-builder:uhw_kernel.turn_end.decide_turn_end :: UNRELATED :: Other vetting reads and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.rewrite_program_key :: rs-5c32f1985b :: unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge.judge_turn_end :: UNRELATED :: Other vetting reads and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.rewrite_program_key :: rs-5c32f1985b :: unified-headless-wrapper-builder:uhw_kernel.gate_settlement.build_settle_gate :: UNRELATED :: Other vetting reads and unrelated steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting.rewrite_program_key :: rs-5c32f1985b :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: Other vetting reads and unrelated steps.
RULING unified-headless-wrapper-builder:uhw_kernel.vetting.rewrite_program_key :: DISTINCT It rewrites only the program key of a judged entry. :: reuse-receipt: 5a01c99ea1fb26be :: search: rs-5c32f1985b
REUSE-OUTCOME 5a01c99ea1fb26be :: rs-5c32f1985b :: WROTE_NEW the refresh of a judged version's program key :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```
