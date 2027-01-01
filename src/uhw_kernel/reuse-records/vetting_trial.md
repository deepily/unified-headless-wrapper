# Reuse records of the older functions of `vetting_trial`

Reviewer: Tiffany. Head read: `15ae6d7`. Rulings rest on the source; no capability page was read.

## `vetting_trial.build_model_note`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting_trial.build_model_note :: rs-6ba6705939 :: unified-headless-wrapper-builder:uhw_kernel.reported_model.compare_with_request :: RELATED :: Makes the finding it words.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting_trial.build_model_note :: rs-6ba6705939 :: unified-headless-wrapper-builder:uhw_kernel.vetting.TrialOutcome :: UNRELATED :: Trial, admission and session steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting_trial.build_model_note :: rs-6ba6705939 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.tell_verdict :: RELATED :: Posts the note.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting_trial.build_model_note :: rs-6ba6705939 :: unified-headless-wrapper-builder:uhw_kernel.reported_model.is_placeholder_name :: UNRELATED :: Trial, admission and session steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting_trial.build_model_note :: rs-6ba6705939 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_one_trial :: UNRELATED :: Trial, admission and session steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting_trial.build_model_note :: rs-6ba6705939 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: Trial, admission and session steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting_trial.build_model_note :: rs-6ba6705939 :: unified-headless-wrapper-builder:uhw_kernel.admission.admit :: UNRELATED :: Trial, admission and session steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting_trial.build_model_note :: rs-6ba6705939 :: unified-headless-wrapper-builder:uhw_kernel.capacity.check_capacity :: UNRELATED :: Trial, admission and session steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting_trial.build_model_note :: rs-6ba6705939 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.decide_failed_launch :: UNRELATED :: Trial, admission and session steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting_trial.build_model_note :: rs-6ba6705939 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.report_resume_mismatch :: UNRELATED :: Trial, admission and session steps.
RULING unified-headless-wrapper-builder:uhw_kernel.vetting_trial.build_model_note :: DISTINCT It words the note for a missing or differing reported model. :: reuse-receipt: 72d1aa590b367f28 :: search: rs-6ba6705939
REUSE-OUTCOME 72d1aa590b367f28 :: rs-6ba6705939 :: WROTE_NEW the model note of a passed version :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `vetting_trial.build_run_directory`

The lookup answered `BUDGET_SPENT` and left 50 of 128 entries unchecked.

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting_trial.build_run_directory :: rs-87ed5462df :: unified-headless-wrapper-builder:uhw_kernel.worktree.run_git :: RELATED :: Runs git inside a folder and was not used for the init here.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting_trial.build_run_directory :: rs-87ed5462df :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager.__init__ :: UNRELATED :: Settings and reply work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting_trial.build_run_directory :: rs-87ed5462df :: unified-headless-wrapper-builder:uhw_kernel.pyramid.finalize_pyramid :: UNRELATED :: Settings and reply work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting_trial.build_run_directory :: rs-87ed5462df :: unified-headless-wrapper-builder:uhw_kernel.worktree.create_worktree :: RELATED :: Makes a worktree of an existing repository for a persona.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting_trial.build_run_directory :: rs-87ed5462df :: unified-headless-wrapper-builder:uhw_kernel.__main__.DocumentsSettings :: UNRELATED :: Settings and reply work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting_trial.build_run_directory :: rs-87ed5462df :: unified-headless-wrapper-builder:uhw_kernel.api.find_idempotent_reply :: UNRELATED :: Settings and reply work.
RULING unified-headless-wrapper-builder:uhw_kernel.vetting_trial.build_run_directory :: DISTINCT It makes a fresh numbered run directory with a git workspace and removes a half-made one. :: reuse-receipt: 203d26d9cffe9b21 :: search: rs-87ed5462df
REUSE-OUTCOME 203d26d9cffe9b21 :: rs-87ed5462df :: WROTE_NEW the run directory of a trial :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `vetting_trial.build_tool_notes`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting_trial.build_tool_notes :: rs-6d6b3dc5fb :: unified-headless-wrapper-builder:uhw_kernel.builtin_tools.compare_vetting_reply :: UNRELATED :: Delivery records and types.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting_trial.build_tool_notes :: rs-6d6b3dc5fb :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.tell_verdict :: RELATED :: Posts the notes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting_trial.build_tool_notes :: rs-6d6b3dc5fb :: unified-headless-wrapper-builder:uhw_kernel.vetting_trial.compare_tools :: RELATED :: Makes the findings it words.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting_trial.build_tool_notes :: rs-6d6b3dc5fb :: unified-headless-wrapper-builder:uhw_kernel.vetting.TrialOutcome :: UNRELATED :: Delivery records and types.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting_trial.build_tool_notes :: rs-6d6b3dc5fb :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.record_undelivered :: UNRELATED :: Delivery records and types.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting_trial.build_tool_notes :: rs-6d6b3dc5fb :: unified-headless-wrapper-builder:uhw_kernel.api.deliver_after_reply :: UNRELATED :: Delivery records and types.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting_trial.build_tool_notes :: rs-6d6b3dc5fb :: unified-headless-wrapper-builder:uhw_kernel.card_poster.CardPoster.write_undelivered :: UNRELATED :: Delivery records and types.
RULING unified-headless-wrapper-builder:uhw_kernel.vetting_trial.build_tool_notes :: DISTINCT It words the notes for tools that did not arrive and tools nobody granted. :: reuse-receipt: ce7727e62d50649a :: search: rs-6d6b3dc5fb
REUSE-OUTCOME ce7727e62d50649a :: rs-6d6b3dc5fb :: WROTE_NEW the tool notes of a passed version :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `vetting_trial.build_unfinished`

The lookup answered `BUDGET_SPENT` and left 28 of 128 entries unchecked.

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting_trial.build_unfinished :: rs-14926f7d39 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.tell_unfinished :: UNRELATED :: Reports, holds and unrelated types.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting_trial.build_unfinished :: rs-14926f7d39 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.play :: RELATED :: Call it.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting_trial.build_unfinished :: rs-14926f7d39 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.run :: RELATED :: Call it.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting_trial.build_unfinished :: rs-14926f7d39 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.close_unfinished :: UNRELATED :: Reports, holds and unrelated types.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting_trial.build_unfinished :: rs-14926f7d39 :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.WitnessFailed :: UNRELATED :: Reports, holds and unrelated types.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting_trial.build_unfinished :: rs-14926f7d39 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.check_vetting :: UNRELATED :: Reports, holds and unrelated types.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting_trial.build_unfinished :: rs-14926f7d39 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.hold :: UNRELATED :: Reports, holds and unrelated types.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting_trial.build_unfinished :: rs-14926f7d39 :: unified-headless-wrapper-builder:uhw_kernel.persona_name.NameRefused.__init__ :: UNRELATED :: Reports, holds and unrelated types.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting_trial.build_unfinished :: rs-14926f7d39 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.settle_vetting :: UNRELATED :: Reports, holds and unrelated types.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting_trial.build_unfinished :: rs-14926f7d39 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.read_evidence :: UNRELATED :: Reports, holds and unrelated types.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting_trial.build_unfinished :: rs-14926f7d39 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.__init__ :: UNRELATED :: Reports, holds and unrelated types.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting_trial.build_unfinished :: rs-14926f7d39 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_one_trial :: UNRELATED :: Reports, holds and unrelated types.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting_trial.build_unfinished :: rs-14926f7d39 :: unified-headless-wrapper-builder:uhw_kernel.vetting.TrialOutcome :: RELATED :: The type it builds.
RULING unified-headless-wrapper-builder:uhw_kernel.vetting_trial.build_unfinished :: DISTINCT It builds a trial outcome with no verdict from a cause, run directory and detail, fixing the verdict as none. :: reuse-receipt: c1a4e37a1bfe3b43 :: search: rs-14926f7d39
REUSE-OUTCOME c1a4e37a1bfe3b43 :: rs-14926f7d39 :: WROTE_NEW the outcome of an unfinished trial :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `vetting_trial.compare_tools`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting_trial.compare_tools :: rs-b8ec2e48f5 :: unified-headless-wrapper-builder:uhw_kernel.builtin_tools.compare_vetting_reply :: RELATED :: Functions it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting_trial.compare_tools :: rs-b8ec2e48f5 :: unified-headless-wrapper-builder:uhw_kernel.builtin_tools.find_names_in_reply :: RELATED :: Functions it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting_trial.compare_tools :: rs-b8ec2e48f5 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.run :: UNRELATED :: Verdict, model and trial steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting_trial.compare_tools :: rs-b8ec2e48f5 :: unified-headless-wrapper-builder:uhw_kernel.builtin_tools.get_canonical_name :: RELATED :: Functions it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting_trial.compare_tools :: rs-b8ec2e48f5 :: unified-headless-wrapper-builder:uhw_kernel.builtin_tools.get_neutral_name :: UNRELATED :: Verdict, model and trial steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting_trial.compare_tools :: rs-b8ec2e48f5 :: unified-headless-wrapper-builder:uhw_kernel.vetting.decide_verdict :: UNRELATED :: Verdict, model and trial steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting_trial.compare_tools :: rs-b8ec2e48f5 :: unified-headless-wrapper-builder:uhw_kernel.reported_model.compare_with_request :: UNRELATED :: Verdict, model and trial steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting_trial.compare_tools :: rs-b8ec2e48f5 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.read_evidence :: UNRELATED :: Verdict, model and trial steps.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting_trial.compare_tools :: rs-b8ec2e48f5 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.load_context_windows :: UNRELATED :: Verdict, model and trial steps.
RULING unified-headless-wrapper-builder:uhw_kernel.vetting_trial.compare_tools :: DISTINCT It joins the reply's comparison with the granted and reported tool lists that the run records. :: reuse-receipt: 13844daa6f272b4a :: search: rs-b8ec2e48f5
REUSE-OUTCOME 13844daa6f272b4a :: rs-b8ec2e48f5 :: WROTE_NEW the comparison of a trial's tools :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `vetting_trial.find_gate_asks`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting_trial.find_gate_asks :: rs-15096d46b1 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: Message and list parsers that select no records.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting_trial.find_gate_asks :: rs-15096d46b1 :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_message_from_frame :: UNRELATED :: Message and list parsers that select no records.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting_trial.find_gate_asks :: rs-15096d46b1 :: unified-headless-wrapper-builder:uhw_kernel.engine_account.parse_model_list :: UNRELATED :: Message and list parsers that select no records.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting_trial.find_gate_asks :: rs-15096d46b1 :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_broadcast_from_frame :: UNRELATED :: Message and list parsers that select no records.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting_trial.find_gate_asks :: rs-15096d46b1 :: unified-headless-wrapper-builder:uhw_kernel.socket_admission.takes_live_answer :: UNRELATED :: Message and list parsers that select no records.
RULING unified-headless-wrapper-builder:uhw_kernel.vetting_trial.find_gate_asks :: DISTINCT It picks the gate's answers for the one call from the trial's records. :: reuse-receipt: e3f5855e8113483e :: search: rs-15096d46b1
REUSE-OUTCOME e3f5855e8113483e :: rs-15096d46b1 :: WROTE_NEW the gate records of one call :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `vetting_trial.find_shell_call`

The lookup answered `BUDGET_SPENT` and left 50 of 128 entries unchecked.

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting_trial.find_shell_call :: rs-73621ca64b :: unified-headless-wrapper-builder:uhw_kernel.engines.jetski_family.parse_frame :: RELATED :: The adapter's functions it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting_trial.find_shell_call :: rs-73621ca64b :: unified-headless-wrapper-builder:uhw_kernel.api.read_tool_payload :: UNRELATED :: Payload readers and message builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting_trial.find_shell_call :: rs-73621ca64b :: unified-headless-wrapper-builder:uhw_kernel.engines.jetski_family.get_call_id :: RELATED :: The adapter's functions it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting_trial.find_shell_call :: rs-73621ca64b :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: Payload readers and message builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting_trial.find_shell_call :: rs-73621ca64b :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_message_from_frame :: UNRELATED :: Payload readers and message builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting_trial.find_shell_call :: rs-73621ca64b :: unified-headless-wrapper-builder:uhw_kernel.engine_account.parse_model_list :: UNRELATED :: Payload readers and message builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting_trial.find_shell_call :: rs-73621ca64b :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_broadcast_from_frame :: UNRELATED :: Payload readers and message builders.
RULING unified-headless-wrapper-builder:uhw_kernel.vetting_trial.find_shell_call :: DISTINCT It scans the trial's frames for the first start of the shell tool and gives its call id. :: reuse-receipt: 7ce238732c4e0b83 :: search: rs-73621ca64b
REUSE-OUTCOME 7ce238732c4e0b83 :: rs-73621ca64b :: WROTE_NEW the shell call of a trial :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `vetting_trial.find_witness_lines`

The lookup answered `BUDGET_SPENT` and left 28 of 128 entries unchecked.

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting_trial.find_witness_lines :: rs-13b3865caf :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.__init__ :: UNRELATED :: Record readers and builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting_trial.find_witness_lines :: rs-13b3865caf :: unified-headless-wrapper-builder:uhw_kernel.log.segment_reader.read_records_newest_first :: UNRELATED :: Record readers and builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting_trial.find_witness_lines :: rs-13b3865caf :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: Record readers and builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting_trial.find_witness_lines :: rs-13b3865caf :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_message_from_frame :: UNRELATED :: Record readers and builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting_trial.find_witness_lines :: rs-13b3865caf :: unified-headless-wrapper-builder:uhw_kernel.engine_account.parse_model_list :: UNRELATED :: Record readers and builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting_trial.find_witness_lines :: rs-13b3865caf :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_broadcast_from_frame :: UNRELATED :: Record readers and builders.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting_trial.find_witness_lines :: rs-13b3865caf :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.find_witness_difference :: RELATED :: Compares a deciding reading with a witness reading.
RULING unified-headless-wrapper-builder:uhw_kernel.vetting_trial.find_witness_lines :: DISTINCT It picks the witness and stuck records whose call id is among the asks'. :: reuse-receipt: 6523d9da4b791a4e :: search: rs-13b3865caf
REUSE-OUTCOME 6523d9da4b791a4e :: rs-13b3865caf :: WROTE_NEW the witness lines beside the deciding records :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `vetting_trial.read_hook_state`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting_trial.read_hook_state :: rs-70f1c74cf3 :: unified-headless-wrapper-builder:uhw_kernel.vetting_trial.find_gate_asks :: RELATED :: Supplies the asks.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting_trial.read_hook_state :: rs-70f1c74cf3 :: unified-headless-wrapper-builder:uhw_kernel.vetting_trial.find_witness_lines :: UNRELATED :: Shim readers and requests.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting_trial.read_hook_state :: rs-70f1c74cf3 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_kept_lines :: UNRELATED :: Shim readers and requests.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting_trial.read_hook_state :: rs-70f1c74cf3 :: unified-headless-wrapper-builder:uhw_kernel.kept_lines.collect_kept_lines :: UNRELATED :: Shim readers and requests.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting_trial.read_hook_state :: rs-70f1c74cf3 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.claim_kept_lines :: UNRELATED :: Shim readers and requests.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting_trial.read_hook_state :: rs-70f1c74cf3 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.read_evidence :: RELATED :: Calls it.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting_trial.read_hook_state :: rs-70f1c74cf3 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.classify_attempt :: UNRELATED :: Shim readers and requests.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting_trial.read_hook_state :: rs-70f1c74cf3 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.run :: UNRELATED :: Shim readers and requests.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting_trial.read_hook_state :: rs-70f1c74cf3 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.await_answer :: UNRELATED :: Shim readers and requests.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting_trial.read_hook_state :: rs-70f1c74cf3 :: unified-headless-wrapper-builder:uhw_kernel.cli.call_kernel :: UNRELATED :: Shim readers and requests.
RULING unified-headless-wrapper-builder:uhw_kernel.vetting_trial.read_hook_state :: DISTINCT It classes what the tool gate was asked from the asks, the records and the kept lines. :: reuse-receipt: f31ebc50efe64a75 :: search: rs-70f1c74cf3
REUSE-OUTCOME f31ebc50efe64a75 :: rs-70f1c74cf3 :: WROTE_NEW the hook state of a trial :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `vetting_trial.render_trial_manifest`

The lookup answered `BUDGET_SPENT` and left 50 of 128 entries unchecked.

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting_trial.render_trial_manifest :: rs-84a6a6c560 :: unified-headless-wrapper-builder:uhw_kernel.manifest.Manifest :: UNRELATED :: Manifest types, admission and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting_trial.render_trial_manifest :: rs-84a6a6c560 :: unified-headless-wrapper-builder:uhw_kernel.manifest.ManifestError :: UNRELATED :: Manifest types, admission and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting_trial.render_trial_manifest :: rs-84a6a6c560 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.play :: RELATED :: Calls it.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting_trial.render_trial_manifest :: rs-84a6a6c560 :: unified-headless-wrapper-builder:uhw_kernel.registry.Registry.admit_spawn :: UNRELATED :: Manifest types, admission and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting_trial.render_trial_manifest :: rs-84a6a6c560 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.run :: UNRELATED :: Manifest types, admission and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting_trial.render_trial_manifest :: rs-84a6a6c560 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_box :: UNRELATED :: Manifest types, admission and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting_trial.render_trial_manifest :: rs-84a6a6c560 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_session :: UNRELATED :: Manifest types, admission and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.vetting_trial.render_trial_manifest :: rs-84a6a6c560 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: Manifest types, admission and wiring.
RULING unified-headless-wrapper-builder:uhw_kernel.vetting_trial.render_trial_manifest :: DISTINCT It builds the trial's manifest fields in code and parses them as a rendered manifest. :: reuse-receipt: 34c73af686a1dcf2 :: search: rs-84a6a6c560
REUSE-OUTCOME 34c73af686a1dcf2 :: rs-84a6a6c560 :: WROTE_NEW the manifest of a trial :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```
