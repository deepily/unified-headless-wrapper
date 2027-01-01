# Reuse records of the older functions of `kept_lines`

Reviewer: Rachel. Head read: `15ae6d7`. Rulings rest on the source; no capability page was read.

## `kept_lines.build_record`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kept_lines.build_record :: rs-9d45f1f0d0 :: unified-headless-wrapper-builder:uhw_kernel.gate.build_unreachable_record :: RELATED :: the gate route's builder, which validates; the blank-time rule is written in both
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kept_lines.build_record :: rs-9d45f1f0d0 :: unified-headless-wrapper-builder:uhw_kernel.deferred_wake.is_named :: UNRELATED :: does not build a kept line's record
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kept_lines.build_record :: rs-9d45f1f0d0 :: unified-headless-wrapper-builder:uhw_kernel.kept_lines.build_records :: RELATED :: applies this to many entries
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kept_lines.build_record :: rs-9d45f1f0d0 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_unreachable_line :: RELATED :: makes the line this later reads
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kept_lines.build_record :: rs-9d45f1f0d0 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_kept_lines :: UNRELATED :: does not build a kept line's record
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kept_lines.build_record :: rs-9d45f1f0d0 :: unified-headless-wrapper-builder:uhw_kernel.kept_lines.collect_kept_lines :: UNRELATED :: does not build a kept line's record
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kept_lines.build_record :: rs-9d45f1f0d0 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.run :: UNRELATED :: does not build a kept line's record
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kept_lines.build_record :: rs-9d45f1f0d0 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_session :: UNRELATED :: does not build a kept line's record
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kept_lines.build_record :: rs-9d45f1f0d0 :: unified-headless-wrapper-builder:uhw_kernel.turn_end.decide_turn_end :: UNRELATED :: does not build a kept line's record
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kept_lines.build_record :: rs-9d45f1f0d0 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not build a kept line's record
RULING unified-headless-wrapper-builder:uhw_kernel.kept_lines.build_record :: DISTINCT it makes a start record from any kept line with a persona id and never drops one, where the gate's builder returns None for an unreadable line :: reuse-receipt: ed5a71be409541e0 :: search: rs-9d45f1f0d0
REUSE-OUTCOME ed5a71be409541e0 :: rs-9d45f1f0d0 :: WROTE_NEW returns the kind and fields, None for a missing field :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `kept_lines.build_records`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kept_lines.build_records :: rs-5c582590aa :: unified-headless-wrapper-builder:uhw_kernel.kept_lines.build_record :: RELATED :: it calls this for each line
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kept_lines.build_records :: rs-5c582590aa :: unified-headless-wrapper-builder:uhw_kernel.gate.build_unreachable_record :: UNRELATED :: does not build the records of kept entries
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kept_lines.build_records :: rs-5c582590aa :: unified-headless-wrapper-builder:uhw_kernel.session.Session.record :: UNRELATED :: does not build the records of kept entries
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kept_lines.build_records :: rs-5c582590aa :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_unreachable_line :: UNRELATED :: does not build the records of kept entries
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kept_lines.build_records :: rs-5c582590aa :: unified-headless-wrapper-builder:uhw_kernel.kept_lines.collect_records_at_start :: UNRELATED :: does not build the records of kept entries
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kept_lines.build_records :: rs-5c582590aa :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.keep_line :: UNRELATED :: does not build the records of kept entries
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kept_lines.build_records :: rs-5c582590aa :: unified-headless-wrapper-builder:uhw_kernel.kept_lines.collect_kept_lines :: RELATED :: gives the entries
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kept_lines.build_records :: rs-5c582590aa :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.build_opaque_act :: UNRELATED :: does not build the records of kept entries
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kept_lines.build_records :: rs-5c582590aa :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_request :: UNRELATED :: does not build the records of kept entries
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kept_lines.build_records :: rs-5c582590aa :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.claim_kept_lines :: UNRELATED :: does not build the records of kept entries
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kept_lines.build_records :: rs-5c582590aa :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not build the records of kept entries
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kept_lines.build_records :: rs-5c582590aa :: unified-headless-wrapper-builder:uhw_kernel.caller_word.find_refused_pair :: UNRELATED :: does not build the records of kept entries
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kept_lines.build_records :: rs-5c582590aa :: unified-headless-wrapper-builder:uhw_kernel.cli.call_kernel :: UNRELATED :: does not build the records of kept entries
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kept_lines.build_records :: rs-5c582590aa :: unified-headless-wrapper-builder:uhw_kernel.lupin_client.read_approver_accounts :: UNRELATED :: does not build the records of kept entries
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kept_lines.build_records :: rs-5c582590aa :: unified-headless-wrapper-builder:uhw_kernel.persona_host.build_adopted_process :: UNRELATED :: does not build the records of kept entries
RULING unified-headless-wrapper-builder:uhw_kernel.kept_lines.build_records :: DISTINCT it flattens every entry's lines into records, which no other function does :: reuse-receipt: 8e602bc669cbe635 :: search: rs-5c582590aa
REUSE-OUTCOME 8e602bc669cbe635 :: rs-5c582590aa :: WROTE_NEW returns one record per line in order :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `kept_lines.collect_kept_lines`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kept_lines.collect_kept_lines :: rs-11af80957f :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.claim_kept_lines :: RELATED :: claims for the shim's own hand-over, not for the start
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kept_lines.collect_kept_lines :: rs-11af80957f :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.find_claimed_files :: RELATED :: The two shim functions it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kept_lines.collect_kept_lines :: rs-11af80957f :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_kept_lines :: RELATED :: The two shim functions it calls.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kept_lines.collect_kept_lines :: rs-11af80957f :: unified-headless-wrapper-builder:uhw_kernel.kept_lines.collect_records_at_start :: RELATED :: its caller
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kept_lines.collect_kept_lines :: rs-11af80957f :: unified-headless-wrapper-builder:uhw_kernel.log.segment_reader.read_records_newest_first :: RELATED :: Reads a persona's log segments, not the kept lines files.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kept_lines.collect_kept_lines :: rs-11af80957f :: unified-headless-wrapper-builder:uhw_kernel.cli.call_kernel :: UNRELATED :: does not collect kept lines at start
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kept_lines.collect_kept_lines :: rs-11af80957f :: unified-headless-wrapper-builder:uhw_kernel.caller_word.find_refused_pair :: UNRELATED :: does not collect kept lines at start
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kept_lines.collect_kept_lines :: rs-11af80957f :: unified-headless-wrapper-builder:uhw_kernel.lupin_client.read_approver_accounts :: UNRELATED :: does not collect kept lines at start
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kept_lines.collect_kept_lines :: rs-11af80957f :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not collect kept lines at start
RULING unified-headless-wrapper-builder:uhw_kernel.kept_lines.collect_kept_lines :: DISTINCT it gathers every open row's kept and claimed lines at start, claiming by rename and deleting nothing :: reuse-receipt: 45f7247b7d423397 :: search: rs-11af80957f
REUSE-OUTCOME 45f7247b7d423397 :: rs-11af80957f :: WROTE_NEW returns the entries with their files :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `kept_lines.collect_records_at_start`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kept_lines.collect_records_at_start :: rs-8d4cf2d006 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_kept_lines :: UNRELATED :: does not collect the start's records
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kept_lines.collect_records_at_start :: rs-8d4cf2d006 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.find_claimed_files :: RELATED :: finds claimed files in one folder
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kept_lines.collect_records_at_start :: rs-8d4cf2d006 :: unified-headless-wrapper-builder:uhw_kernel.kept_lines.collect_kept_lines :: RELATED :: it calls both
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kept_lines.collect_records_at_start :: rs-8d4cf2d006 :: unified-headless-wrapper-builder:uhw_kernel.kept_lines.build_records :: RELATED :: it calls both
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kept_lines.collect_records_at_start :: rs-8d4cf2d006 :: unified-headless-wrapper-builder:uhw_kernel.log.segment_reader.read_records_newest_first :: RELATED :: Reads log records, while this reads the kept lines of open rows.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kept_lines.collect_records_at_start :: rs-8d4cf2d006 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.claim_kept_lines :: UNRELATED :: does not collect the start's records
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kept_lines.collect_records_at_start :: rs-8d4cf2d006 :: unified-headless-wrapper-builder:uhw_kernel.registry.Registry :: RELATED :: The registry it loads.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kept_lines.collect_records_at_start :: rs-8d4cf2d006 :: unified-headless-wrapper-builder:uhw_kernel.__main__.main :: UNRELATED :: does not collect the start's records
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kept_lines.collect_records_at_start :: rs-8d4cf2d006 :: unified-headless-wrapper-builder:uhw_kernel.capacity.get_running_rows :: UNRELATED :: does not collect the start's records
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kept_lines.collect_records_at_start :: rs-8d4cf2d006 :: unified-headless-wrapper-builder:uhw_kernel.watch.read_records :: UNRELATED :: does not collect the start's records
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kept_lines.collect_records_at_start :: rs-8d4cf2d006 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.prepare_service :: UNRELATED :: does not collect the start's records
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kept_lines.collect_records_at_start :: rs-8d4cf2d006 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.read_evidence :: UNRELATED :: does not collect the start's records
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kept_lines.collect_records_at_start :: rs-8d4cf2d006 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_session :: UNRELATED :: does not collect the start's records
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kept_lines.collect_records_at_start :: rs-8d4cf2d006 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not collect the start's records
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kept_lines.collect_records_at_start :: rs-8d4cf2d006 :: unified-headless-wrapper-builder:uhw_kernel.archive_sweep.classify_archive :: UNRELATED :: does not collect the start's records
RULING unified-headless-wrapper-builder:uhw_kernel.kept_lines.collect_records_at_start :: DISTINCT it loads the registry and returns the start's records with the entries to delete, which no other function does :: reuse-receipt: 5ea90571081f042d :: search: rs-8d4cf2d006
REUSE-OUTCOME 5ea90571081f042d :: rs-8d4cf2d006 :: WROTE_NEW composes collect_kept_lines and build_records :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `kept_lines.delete_files`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kept_lines.delete_files :: rs-66e2f173d9 :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.apply_sweep :: RELATED :: deletes swept log files with records
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kept_lines.delete_files :: rs-66e2f173d9 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.find_claimed_files :: UNRELATED :: does not delete kept-line files
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kept_lines.delete_files :: rs-66e2f173d9 :: unified-headless-wrapper-builder:uhw_kernel.job_table.build_log_sweep_actions :: UNRELATED :: does not delete kept-line files
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kept_lines.delete_files :: rs-66e2f173d9 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.settle_kept_lines :: RELATED :: settles the shim's claimed files by the answer it got, deleting or returning them
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kept_lines.delete_files :: rs-66e2f173d9 :: unified-headless-wrapper-builder:uhw_kernel.kept_lines.collect_records_at_start :: UNRELATED :: does not delete kept-line files
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kept_lines.delete_files :: rs-66e2f173d9 :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_sweep :: UNRELATED :: does not delete kept-line files
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kept_lines.delete_files :: rs-66e2f173d9 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not delete kept-line files
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kept_lines.delete_files :: rs-66e2f173d9 :: unified-headless-wrapper-builder:uhw_kernel.cli.call_kernel :: UNRELATED :: does not delete kept-line files
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kept_lines.delete_files :: rs-66e2f173d9 :: unified-headless-wrapper-builder:uhw_kernel.caller_word.find_refused_pair :: UNRELATED :: does not delete kept-line files
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kept_lines.delete_files :: rs-66e2f173d9 :: unified-headless-wrapper-builder:uhw_kernel.lupin_client.read_approver_accounts :: UNRELATED :: does not delete kept-line files
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kept_lines.delete_files :: rs-66e2f173d9 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.build_adopted_process :: UNRELATED :: does not delete kept-line files
RULING unified-headless-wrapper-builder:uhw_kernel.kept_lines.delete_files :: DISTINCT it deletes the entries' files once their records are logged, ignoring a file already gone :: reuse-receipt: 9d9d6cce6c42ef3f :: search: rs-66e2f173d9
REUSE-OUTCOME 9d9d6cce6c42ef3f :: rs-66e2f173d9 :: WROTE_NEW removes each entry's file :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```
