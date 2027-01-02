# Reuse records of the older functions of `registry`

Reviewer: Tiffany. Head read: `15ae6d7`. Rulings rest on the source; no capability page was read.

## `registry.Registry.add_trial_row`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.registry.Registry.add_trial_row :: rs-209e563956 :: unified-headless-wrapper-builder:uhw_kernel.registry.Registry :: UNRELATED :: Admission and manifest checks.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.registry.Registry.add_trial_row :: rs-209e563956 :: unified-headless-wrapper-builder:uhw_kernel.registry.Registry.mint_persona_id :: RELATED :: The identifier and the row type it uses.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.registry.Registry.add_trial_row :: rs-209e563956 :: unified-headless-wrapper-builder:uhw_kernel.registry.PersonaRow :: RELATED :: The identifier and the row type it uses.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.registry.Registry.add_trial_row :: rs-209e563956 :: unified-headless-wrapper-builder:uhw_kernel.registry.Registry.admit_spawn :: RELATED :: Creates persona rows through admission, which a trial row skips.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.registry.Registry.add_trial_row :: rs-209e563956 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: Admission and manifest checks.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.registry.Registry.add_trial_row :: rs-209e563956 :: unified-headless-wrapper-builder:uhw_kernel.admission.admit :: UNRELATED :: Admission and manifest checks.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.registry.Registry.add_trial_row :: rs-209e563956 :: unified-headless-wrapper-builder:uhw_kernel.manifest.validate_manifest :: UNRELATED :: Admission and manifest checks.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.registry.Registry.add_trial_row :: rs-209e563956 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_session :: UNRELATED :: Admission and manifest checks.
RULING unified-headless-wrapper-builder:uhw_kernel.registry.Registry.add_trial_row :: DISTINCT It creates and flushes a trial row without admission and removes it again if the write fails. :: reuse-receipt: 701d48117ad3cdb3 :: search: rs-209e563956
REUSE-OUTCOME 701d48117ad3cdb3 :: rs-209e563956 :: WROTE_NEW the registry's trial row :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `registry.migrate_from_five`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.registry.migrate_from_five :: rs-c4da0fed15 :: unified-headless-wrapper-builder:uhw_kernel.registry.Registry :: UNRELATED :: The registry and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.registry.migrate_from_five :: rs-c4da0fed15 :: unified-headless-wrapper-builder:uhw_kernel.registry.Registry.__init__ :: UNRELATED :: The registry and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.registry.migrate_from_five :: rs-c4da0fed15 :: unified-headless-wrapper-builder:uhw_kernel.registry.migrate_from_four :: RELATED :: The same kind of step for another schema, adding other fields.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.registry.migrate_from_five :: rs-c4da0fed15 :: unified-headless-wrapper-builder:uhw_kernel.registry.Registry.load :: RELATED :: Runs the migrations.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.registry.migrate_from_five :: rs-c4da0fed15 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: The registry and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.registry.migrate_from_five :: rs-c4da0fed15 :: unified-headless-wrapper-builder:uhw_kernel.registry.migrate_from_one :: RELATED :: The same kind of step for another schema, adding other fields.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.registry.migrate_from_five :: rs-c4da0fed15 :: unified-headless-wrapper-builder:uhw_kernel.registry.migrate_from_three :: RELATED :: The same kind of step for another schema, adding other fields.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.registry.migrate_from_five :: rs-c4da0fed15 :: unified-headless-wrapper-builder:uhw_kernel.registry.migrate_from_two :: RELATED :: The same kind of step for another schema, adding other fields.
RULING unified-headless-wrapper-builder:uhw_kernel.registry.migrate_from_five :: DISTINCT It adds the trial field when carrying schema five to six. :: reuse-receipt: ff70001b05de5206 :: search: rs-c4da0fed15
REUSE-OUTCOME ff70001b05de5206 :: rs-c4da0fed15 :: WROTE_NEW the migration from schema five :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `registry.migrate_from_four`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.registry.migrate_from_four :: rs-be32cfbebb :: unified-headless-wrapper-builder:uhw_kernel.registry.Registry :: UNRELATED :: Other registry and document work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.registry.migrate_from_four :: rs-be32cfbebb :: unified-headless-wrapper-builder:uhw_kernel.registry.Registry.__init__ :: UNRELATED :: Other registry and document work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.registry.migrate_from_four :: rs-be32cfbebb :: unified-headless-wrapper-builder:uhw_kernel.registry.Registry.load :: RELATED :: Runs the migrations.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.registry.migrate_from_four :: rs-be32cfbebb :: unified-headless-wrapper-builder:uhw_kernel.registry.Registry.update_row :: UNRELATED :: Other registry and document work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.registry.migrate_from_four :: rs-be32cfbebb :: unified-headless-wrapper-builder:uhw_kernel.cli.watch_persona :: UNRELATED :: Other registry and document work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.registry.migrate_from_four :: rs-be32cfbebb :: unified-headless-wrapper-builder:uhw_kernel.pyramid.finalize_pyramid :: UNRELATED :: Other registry and document work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.registry.migrate_from_four :: rs-be32cfbebb :: unified-headless-wrapper-builder:uhw_kernel.pyramid.parse_pyramid :: UNRELATED :: Other registry and document work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.registry.migrate_from_four :: rs-be32cfbebb :: unified-headless-wrapper-builder:uhw_kernel.pyramid.write_document :: UNRELATED :: Other registry and document work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.registry.migrate_from_four :: rs-be32cfbebb :: unified-headless-wrapper-builder:uhw_kernel.__main__.resolve_documents_at_start :: UNRELATED :: Other registry and document work.
RULING unified-headless-wrapper-builder:uhw_kernel.registry.migrate_from_four :: DISTINCT It adds the boxed field when carrying schema four to five. :: reuse-receipt: 2de50c9a278e6a2c :: search: rs-be32cfbebb
REUSE-OUTCOME 2de50c9a278e6a2c :: rs-be32cfbebb :: WROTE_NEW the migration from schema four :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `registry.migrate_from_one`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.registry.migrate_from_one :: rs-72b251ce27 :: unified-headless-wrapper-builder:uhw_kernel.registry.Registry :: UNRELATED :: Registry construction and memento planning.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.registry.migrate_from_one :: rs-72b251ce27 :: unified-headless-wrapper-builder:uhw_kernel.registry.Registry.__init__ :: UNRELATED :: Registry construction and memento planning.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.registry.migrate_from_one :: rs-72b251ce27 :: unified-headless-wrapper-builder:uhw_kernel.registry.Registry.load :: UNRELATED :: Runs the migrations and adds no field itself.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.registry.migrate_from_one :: rs-72b251ce27 :: unified-headless-wrapper-builder:uhw_kernel.lifecycle.plan_memento_verify :: UNRELATED :: Registry construction and memento planning.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.registry.migrate_from_one :: rs-72b251ce27 :: unified-headless-wrapper-builder:uhw_kernel.registry.migrate_from_five :: RELATED :: The same kind of step for another schema, adding other fields.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.registry.migrate_from_one :: rs-72b251ce27 :: unified-headless-wrapper-builder:uhw_kernel.registry.migrate_from_four :: RELATED :: The same kind of step for another schema, adding other fields.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.registry.migrate_from_one :: rs-72b251ce27 :: unified-headless-wrapper-builder:uhw_kernel.registry.migrate_from_three :: RELATED :: The same kind of step for another schema, adding other fields.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.registry.migrate_from_one :: rs-72b251ce27 :: unified-headless-wrapper-builder:uhw_kernel.registry.migrate_from_two :: RELATED :: The same kind of step for another schema, adding other fields.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.registry.migrate_from_one :: rs-72b251ce27 :: unified-headless-wrapper-builder:uhw_kernel.__main__.main :: UNRELATED :: Registry construction and memento planning.
RULING unified-headless-wrapper-builder:uhw_kernel.registry.migrate_from_one :: DISTINCT It adds the two memento verify fields when carrying schema one to two. :: reuse-receipt: bad835792c21906d :: search: rs-72b251ce27
REUSE-OUTCOME bad835792c21906d :: rs-72b251ce27 :: WROTE_NEW the migration from schema one :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `registry.migrate_from_three`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.registry.migrate_from_three :: rs-b84918fde5 :: unified-headless-wrapper-builder:uhw_kernel.registry.Registry :: UNRELATED :: Registry types and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.registry.migrate_from_three :: rs-b84918fde5 :: unified-headless-wrapper-builder:uhw_kernel.registry.Registry.__init__ :: UNRELATED :: Registry types and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.registry.migrate_from_three :: rs-b84918fde5 :: unified-headless-wrapper-builder:uhw_kernel.registry.Registry.load :: RELATED :: Runs the migrations.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.registry.migrate_from_three :: rs-b84918fde5 :: unified-headless-wrapper-builder:uhw_kernel.registry.PersonaRow :: UNRELATED :: Registry types and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.registry.migrate_from_three :: rs-b84918fde5 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: Registry types and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.registry.migrate_from_three :: rs-b84918fde5 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.begin_respin :: UNRELATED :: Registry types and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.registry.migrate_from_three :: rs-b84918fde5 :: unified-headless-wrapper-builder:uhw_kernel.registry.migrate_from_five :: RELATED :: The same kind of step for another schema, adding other fields.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.registry.migrate_from_three :: rs-b84918fde5 :: unified-headless-wrapper-builder:uhw_kernel.registry.migrate_from_four :: RELATED :: The same kind of step for another schema, adding other fields.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.registry.migrate_from_three :: rs-b84918fde5 :: unified-headless-wrapper-builder:uhw_kernel.registry.migrate_from_one :: RELATED :: The same kind of step for another schema, adding other fields.
RULING unified-headless-wrapper-builder:uhw_kernel.registry.migrate_from_three :: DISTINCT It adds the three held-persona fields when carrying schema three to four. :: reuse-receipt: 33356cc0fc46873d :: search: rs-b84918fde5
REUSE-OUTCOME 33356cc0fc46873d :: rs-b84918fde5 :: WROTE_NEW the migration from schema three :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `registry.migrate_from_two`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.registry.migrate_from_two :: rs-952fc4e11b :: unified-headless-wrapper-builder:uhw_kernel.registry.Registry :: UNRELATED :: Registry updates and launch work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.registry.migrate_from_two :: rs-952fc4e11b :: unified-headless-wrapper-builder:uhw_kernel.registry.Registry.__init__ :: UNRELATED :: Registry updates and launch work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.registry.migrate_from_two :: rs-952fc4e11b :: unified-headless-wrapper-builder:uhw_kernel.registry.Registry.load :: RELATED :: Runs the migrations.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.registry.migrate_from_two :: rs-952fc4e11b :: unified-headless-wrapper-builder:uhw_kernel.registry.Registry.update_row :: UNRELATED :: Registry updates and launch work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.registry.migrate_from_two :: rs-952fc4e11b :: unified-headless-wrapper-builder:uhw_kernel.registry.migrate_from_four :: RELATED :: The same kind of step for another schema.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.registry.migrate_from_two :: rs-952fc4e11b :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: Registry updates and launch work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.registry.migrate_from_two :: rs-952fc4e11b :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.record_process :: UNRELATED :: Registry updates and launch work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.registry.migrate_from_two :: rs-952fc4e11b :: unified-headless-wrapper-builder:uhw_kernel.launch.build_launch :: UNRELATED :: Registry updates and launch work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.registry.migrate_from_two :: rs-952fc4e11b :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_session :: UNRELATED :: Registry updates and launch work.
RULING unified-headless-wrapper-builder:uhw_kernel.registry.migrate_from_two :: DISTINCT It adds the idle card field when carrying schema two to three. :: reuse-receipt: 8c8e45e287d2169b :: search: rs-952fc4e11b
REUSE-OUTCOME 8c8e45e287d2169b :: rs-952fc4e11b :: WROTE_NEW the migration from schema two :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `registry.Registry.flush`

Looked up by Tiberius, worktree on `313f07d` (`7c3122a` plus the flush change). Rulings rest on the source.

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.registry.Registry.flush :: rs-14dd9ac76f :: unified-headless-wrapper-builder:uhw_kernel.rendered_places.write_whole_file :: RELATED :: it calls this to write the file
SEARCHED unified-headless-wrapper-builder:uhw_kernel.registry.Registry.flush :: rs-14dd9ac76f :: unified-headless-wrapper-builder:uhw_kernel.registry.Registry :: RELATED :: the class this method belongs to
SEARCHED unified-headless-wrapper-builder:uhw_kernel.registry.Registry.flush :: rs-14dd9ac76f :: unified-headless-wrapper-builder:uhw_kernel.inbox.Ledger.save :: RELATED :: writes its own document through the same writer
SEARCHED unified-headless-wrapper-builder:uhw_kernel.registry.Registry.flush :: rs-14dd9ac76f :: unified-headless-wrapper-builder:uhw_kernel.jobs.write_last_run :: RELATED :: writes its own document through the same writer
SEARCHED unified-headless-wrapper-builder:uhw_kernel.registry.Registry.flush :: rs-14dd9ac76f :: unified-headless-wrapper-builder:uhw_kernel.launch.write_launch_files :: RELATED :: writes launch files through the same writer
SEARCHED unified-headless-wrapper-builder:uhw_kernel.registry.Registry.flush :: rs-14dd9ac76f :: unified-headless-wrapper-builder:uhw_kernel.memento_files.write_mirror_record :: RELATED :: writes a memento copy through the same writer
SEARCHED unified-headless-wrapper-builder:uhw_kernel.registry.Registry.flush :: rs-14dd9ac76f :: unified-headless-wrapper-builder:uhw_kernel.manifest.write_rendered_manifest :: RELATED :: writes a manifest through the same writer
SEARCHED unified-headless-wrapper-builder:uhw_kernel.registry.Registry.flush :: rs-14dd9ac76f :: unified-headless-wrapper-builder:uhw_kernel.registry.Registry.update_row :: RELATED :: a caller
SEARCHED unified-headless-wrapper-builder:uhw_kernel.registry.Registry.flush :: rs-14dd9ac76f :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.provision :: UNRELATED :: does not write the registry
SEARCHED unified-headless-wrapper-builder:uhw_kernel.registry.Registry.flush :: rs-14dd9ac76f :: unified-headless-wrapper-builder:uhw_kernel.worktree.remove_empty_folders :: UNRELATED :: does not write the registry
SEARCHED unified-headless-wrapper-builder:uhw_kernel.registry.Registry.flush :: rs-14dd9ac76f :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.prepare_service :: UNRELATED :: does not write the registry
RULING unified-headless-wrapper-builder:uhw_kernel.registry.Registry.flush :: DISTINCT it serialises the registry's rows and hands them to the general whole-file writer, which no other function does for the registry :: reuse-receipt: 2aa12f8bff50f557 :: search: rs-14dd9ac76f
REUSE-OUTCOME 2aa12f8bff50f557 :: rs-14dd9ac76f :: WROTE_NEW calls write_whole_file with mode 0600 :: a0b70957-71bf-4354-807a-9aa2a3e492e5#diff
```
