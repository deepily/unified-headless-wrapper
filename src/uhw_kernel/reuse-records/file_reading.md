# Reuse records of the older functions of `file_reading`

Reviewer: Rachel. Head read: `15ae6d7`. Rulings rest on the source; no capability page was read.

## `file_reading.find_field_value`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.file_reading.find_field_value :: rs-9829c19f94 :: unified-headless-wrapper-builder:uhw_kernel.memory_kill_watch.read_oom_kill_count :: RELATED :: callers of this function
SEARCHED unified-headless-wrapper-builder:uhw_kernel.file_reading.find_field_value :: rs-9829c19f94 :: unified-headless-wrapper-builder:uhw_kernel.capacity.CgroupReader :: RELATED :: callers of this function
SEARCHED unified-headless-wrapper-builder:uhw_kernel.file_reading.find_field_value :: rs-9829c19f94 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.parse_whole_number :: UNRELATED :: does not read a field of a two-word file
SEARCHED unified-headless-wrapper-builder:uhw_kernel.file_reading.find_field_value :: rs-9829c19f94 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_text_file :: UNRELATED :: does not read a field of a two-word file
SEARCHED unified-headless-wrapper-builder:uhw_kernel.file_reading.find_field_value :: rs-9829c19f94 :: unified-headless-wrapper-builder:uhw_kernel.__main__.read_total_memory_bytes :: UNRELATED :: does not read a field of a two-word file
SEARCHED unified-headless-wrapper-builder:uhw_kernel.file_reading.find_field_value :: rs-9829c19f94 :: unified-headless-wrapper-builder:uhw_kernel.config.engine_account_settings.parse_whole_number_at_least :: UNRELATED :: does not read a field of a two-word file
SEARCHED unified-headless-wrapper-builder:uhw_kernel.file_reading.find_field_value :: rs-9829c19f94 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_launch_with_files :: UNRELATED :: does not read a field of a two-word file
SEARCHED unified-headless-wrapper-builder:uhw_kernel.file_reading.find_field_value :: rs-9829c19f94 :: unified-headless-wrapper-builder:uhw_kernel.kept_lines.build_record :: UNRELATED :: does not read a field of a two-word file
SEARCHED unified-headless-wrapper-builder:uhw_kernel.file_reading.find_field_value :: rs-9829c19f94 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not read a field of a two-word file
SEARCHED unified-headless-wrapper-builder:uhw_kernel.file_reading.find_field_value :: rs-9829c19f94 :: unified-headless-wrapper-builder:uhw_kernel.control_api.create_application :: UNRELATED :: does not read a field of a two-word file
SEARCHED unified-headless-wrapper-builder:uhw_kernel.file_reading.find_field_value :: rs-9829c19f94 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.main :: UNRELATED :: does not read a field of a two-word file
RULING unified-headless-wrapper-builder:uhw_kernel.file_reading.find_field_value :: DISTINCT it is the one reader of a two-word-line file's field, which the kill watch and the memory reader both call :: reuse-receipt: f773c9966beb1de9 :: search: rs-9829c19f94
REUSE-OUTCOME f773c9966beb1de9 :: rs-9829c19f94 :: WROTE_NEW returns the int beside the key or None :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `file_reading.read_json_object`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.file_reading.read_json_object :: rs-508984f71b :: unified-headless-wrapper-builder:uhw_kernel.vetting.read_vetted_engines :: RELATED :: reads the vetted-engines index with its own tolerance of a missing or broken file
SEARCHED unified-headless-wrapper-builder:uhw_kernel.file_reading.read_json_object :: rs-508984f71b :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_text_file :: RELATED :: return raw text, not a parsed object
SEARCHED unified-headless-wrapper-builder:uhw_kernel.file_reading.read_json_object :: rs-508984f71b :: unified-headless-wrapper-builder:uhw_kernel.file_reading.read_text_file :: RELATED :: return raw text, not a parsed object
SEARCHED unified-headless-wrapper-builder:uhw_kernel.file_reading.read_json_object :: rs-508984f71b :: unified-headless-wrapper-builder:uhw_kernel.rendered_places.read_plain_text :: UNRELATED :: does not read a JSON object file
SEARCHED unified-headless-wrapper-builder:uhw_kernel.file_reading.read_json_object :: rs-508984f71b :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_vetted_data :: UNRELATED :: does not read a JSON object file
SEARCHED unified-headless-wrapper-builder:uhw_kernel.file_reading.read_json_object :: rs-508984f71b :: unified-headless-wrapper-builder:uhw_kernel.manifest.load_manifest :: RELATED :: loads a manifest of another format with key checks
SEARCHED unified-headless-wrapper-builder:uhw_kernel.file_reading.read_json_object :: rs-508984f71b :: unified-headless-wrapper-builder:uhw_kernel.cli.call_kernel :: UNRELATED :: does not read a JSON object file
SEARCHED unified-headless-wrapper-builder:uhw_kernel.file_reading.read_json_object :: rs-508984f71b :: unified-headless-wrapper-builder:uhw_kernel.jobs.run_action :: UNRELATED :: does not read a JSON object file
SEARCHED unified-headless-wrapper-builder:uhw_kernel.file_reading.read_json_object :: rs-508984f71b :: unified-headless-wrapper-builder:uhw_kernel.pyramid.finalize_pyramid :: UNRELATED :: does not read a JSON object file
SEARCHED unified-headless-wrapper-builder:uhw_kernel.file_reading.read_json_object :: rs-508984f71b :: unified-headless-wrapper-builder:uhw_kernel.pyramid.parse_pyramid :: UNRELATED :: does not read a JSON object file
SEARCHED unified-headless-wrapper-builder:uhw_kernel.file_reading.read_json_object :: rs-508984f71b :: unified-headless-wrapper-builder:uhw_kernel.pyramid.write_document :: UNRELATED :: does not read a JSON object file
RULING unified-headless-wrapper-builder:uhw_kernel.file_reading.read_json_object :: DISTINCT it reads a file that must hold a JSON object, empty when absent and refused otherwise, and no candidate has that contract :: reuse-receipt: e9c73516cfee357f :: search: rs-508984f71b
REUSE-OUTCOME e9c73516cfee357f :: rs-508984f71b :: WROTE_NEW returns the dict, an empty dict, or raises ValueError naming the path :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `file_reading.read_text_file`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.file_reading.read_text_file :: rs-37e42583c2 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_text_file :: RELATED :: reads utf-8 text and lets a read error raise, where this one returns None
SEARCHED unified-headless-wrapper-builder:uhw_kernel.file_reading.read_text_file :: rs-37e42583c2 :: unified-headless-wrapper-builder:uhw_kernel.capacity.CgroupReader :: UNRELATED :: does not read a file's whole text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.file_reading.read_text_file :: rs-37e42583c2 :: unified-headless-wrapper-builder:uhw_kernel.capacity.CgroupReader.__init__ :: UNRELATED :: does not read a file's whole text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.file_reading.read_text_file :: rs-37e42583c2 :: unified-headless-wrapper-builder:uhw_kernel.rendered_places.read_plain_text :: RELATED :: reads a regular file inside an open directory without following links
SEARCHED unified-headless-wrapper-builder:uhw_kernel.file_reading.read_text_file :: rs-37e42583c2 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_kept_lines :: RELATED :: read specific files with their own rules
SEARCHED unified-headless-wrapper-builder:uhw_kernel.file_reading.read_text_file :: rs-37e42583c2 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.read_boot_id :: RELATED :: read specific files with their own rules
SEARCHED unified-headless-wrapper-builder:uhw_kernel.file_reading.read_text_file :: rs-37e42583c2 :: unified-headless-wrapper-builder:uhw_kernel.file_reading.read_json_object :: UNRELATED :: does not read a file's whole text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.file_reading.read_text_file :: rs-37e42583c2 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.build_persona_bounds :: UNRELATED :: does not read a file's whole text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.file_reading.read_text_file :: rs-37e42583c2 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_vetted_data :: UNRELATED :: does not read a file's whole text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.file_reading.read_text_file :: rs-37e42583c2 :: unified-headless-wrapper-builder:uhw_kernel.vetting.read_vetted_engines :: UNRELATED :: does not read a file's whole text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.file_reading.read_text_file :: rs-37e42583c2 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_launch_with_files :: UNRELATED :: does not read a file's whole text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.file_reading.read_text_file :: rs-37e42583c2 :: unified-headless-wrapper-builder:uhw_kernel.__main__.run_service :: UNRELATED :: does not read a file's whole text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.file_reading.read_text_file :: rs-37e42583c2 :: unified-headless-wrapper-builder:uhw_kernel.capacity.check_capacity :: UNRELATED :: does not read a file's whole text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.file_reading.read_text_file :: rs-37e42583c2 :: unified-headless-wrapper-builder:uhw_kernel.card_poster.CardPoster.begin_serving :: UNRELATED :: does not read a file's whole text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.file_reading.read_text_file :: rs-37e42583c2 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager.get :: UNRELATED :: does not read a file's whole text
RULING unified-headless-wrapper-builder:uhw_kernel.file_reading.read_text_file :: DISTINCT it is the plain whole-file read that returns None on any OSError, which the other readers pass in as their reader :: reuse-receipt: 309ed87d15300506 :: search: rs-37e42583c2
REUSE-OUTCOME 309ed87d15300506 :: rs-37e42583c2 :: WROTE_NEW returns the text or None :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```
