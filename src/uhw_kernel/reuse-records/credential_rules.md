# Reuse records of the older functions of `credential_rules`

Reviewer: Rachel. Head read: `15ae6d7`. Rulings rest on the source; no capability page was read.

## `credential_rules.find_direct_call`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.credential_rules.find_direct_call :: rs-8a4e874626 :: unified-headless-wrapper-builder:uhw_kernel.credential_rules.find_word_of_text :: RELATED :: it calls this for each text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.credential_rules.find_direct_call :: rs-8a4e874626 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_direct_call :: RELATED :: the rule that uses this word
SEARCHED unified-headless-wrapper-builder:uhw_kernel.credential_rules.find_direct_call :: rs-8a4e874626 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_command_texts :: UNRELATED :: does not find a call's direct-call word
SEARCHED unified-headless-wrapper-builder:uhw_kernel.credential_rules.find_direct_call :: rs-8a4e874626 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_command_parts :: UNRELATED :: does not find a call's direct-call word
SEARCHED unified-headless-wrapper-builder:uhw_kernel.credential_rules.find_direct_call :: rs-8a4e874626 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_shape_acts :: UNRELATED :: does not find a call's direct-call word
SEARCHED unified-headless-wrapper-builder:uhw_kernel.credential_rules.find_direct_call :: rs-8a4e874626 :: unified-headless-wrapper-builder:uhw_kernel.command_parts.list_judged_parts :: UNRELATED :: does not find a call's direct-call word
SEARCHED unified-headless-wrapper-builder:uhw_kernel.credential_rules.find_direct_call :: rs-8a4e874626 :: unified-headless-wrapper-builder:uhw_kernel.engine_account.get_pool_name :: UNRELATED :: does not find a call's direct-call word
SEARCHED unified-headless-wrapper-builder:uhw_kernel.credential_rules.find_direct_call :: rs-8a4e874626 :: unified-headless-wrapper-builder:uhw_kernel.persona_name.get_display_name :: UNRELATED :: does not find a call's direct-call word
SEARCHED unified-headless-wrapper-builder:uhw_kernel.credential_rules.find_direct_call :: rs-8a4e874626 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.__init__ :: UNRELATED :: does not find a call's direct-call word
SEARCHED unified-headless-wrapper-builder:uhw_kernel.credential_rules.find_direct_call :: rs-8a4e874626 :: unified-headless-wrapper-builder:uhw_kernel.control_api.PeerProtocol :: UNRELATED :: does not find a call's direct-call word
SEARCHED unified-headless-wrapper-builder:uhw_kernel.credential_rules.find_direct_call :: rs-8a4e874626 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_quota :: UNRELATED :: does not find a call's direct-call word
RULING unified-headless-wrapper-builder:uhw_kernel.credential_rules.find_direct_call :: DISTINCT it combines the words of a call's acts and url into one direct-call word by rank, which the per-text classifier does not :: reuse-receipt: 9e821946d16fb764 :: search: rs-8a4e874626
REUSE-OUTCOME 9e821946d16fb764 :: rs-8a4e874626 :: WROTE_NEW returns kernel, lupin, unknown or None for the whole call :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `credential_rules.expand_home`

`fetch_similar` refused to send this definition (`EXCLUDED_SENSITIVE_CONTENT`), so there is no receipt; the search is keyed on the entry.

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.credential_rules.expand_home :: rs-fcd9557a02 :: unified-headless-wrapper-builder:uhw_kernel.pyramid.strip_spoken_syntax :: UNRELATED :: does not expand a home spelling
SEARCHED unified-headless-wrapper-builder:uhw_kernel.credential_rules.expand_home :: rs-fcd9557a02 :: unified-headless-wrapper-builder:uhw_kernel.credential_invariants.check_credential_invariants :: UNRELATED :: does not expand a home spelling
SEARCHED unified-headless-wrapper-builder:uhw_kernel.credential_rules.expand_home :: rs-fcd9557a02 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_rules :: UNRELATED :: does not expand a home spelling
SEARCHED unified-headless-wrapper-builder:uhw_kernel.credential_rules.expand_home :: rs-fcd9557a02 :: unified-headless-wrapper-builder:uhw_kernel.credential_invariants.list_credential_paths :: UNRELATED :: does not expand a home spelling
SEARCHED unified-headless-wrapper-builder:uhw_kernel.credential_rules.expand_home :: rs-fcd9557a02 :: unified-headless-wrapper-builder:uhw_kernel.lupin_listener.BaseWebSocketListener._login :: UNRELATED :: does not expand a home spelling
RULING unified-headless-wrapper-builder:uhw_kernel.credential_rules.expand_home :: DISTINCT it replaces a leading tilde or HOME spelling with a given home, which no candidate does :: reuse-receipt: excluded :: search: rs-fcd9557a02
REUSE-OUTCOME excluded :: rs-fcd9557a02 :: WROTE_NEW unified-headless-wrapper-builder:uhw_kernel.credential_rules.expand_home returns the path under the passed home, not the process's :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `credential_rules.find_key_file_read`

`fetch_similar` refused to send this definition (`EXCLUDED_SENSITIVE_CONTENT`), so there is no receipt; the search is keyed on the entry.

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.credential_rules.find_key_file_read :: rs-18f766c6a1 :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_message_from_frame :: UNRELATED :: does not find a key file read
SEARCHED unified-headless-wrapper-builder:uhw_kernel.credential_rules.find_key_file_read :: rs-18f766c6a1 :: unified-headless-wrapper-builder:uhw_kernel.socket_catch_up.build_answer_message :: UNRELATED :: does not find a key file read
SEARCHED unified-headless-wrapper-builder:uhw_kernel.credential_rules.find_key_file_read :: rs-18f766c6a1 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not find a key file read
SEARCHED unified-headless-wrapper-builder:uhw_kernel.credential_rules.find_key_file_read :: rs-18f766c6a1 :: unified-headless-wrapper-builder:uhw_kernel.builtin_tools.build_gate_shapes :: UNRELATED :: does not find a key file read
SEARCHED unified-headless-wrapper-builder:uhw_kernel.credential_rules.find_key_file_read :: rs-18f766c6a1 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.main :: UNRELATED :: does not find a key file read
RULING unified-headless-wrapper-builder:uhw_kernel.credential_rules.find_key_file_read :: DISTINCT it answers the read rule for a whole call from the key file patterns, which no candidate does :: reuse-receipt: excluded :: search: rs-18f766c6a1
REUSE-OUTCOME excluded :: rs-18f766c6a1 :: WROTE_NEW unified-headless-wrapper-builder:uhw_kernel.credential_rules.find_key_file_read checks a read's path or each word of a shell's acts against the patterns :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `credential_rules.find_pattern_of_path`

`fetch_similar` refused to send this definition (`EXCLUDED_SENSITIVE_CONTENT`), so there is no receipt; the search is keyed on the entry.

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.credential_rules.find_pattern_of_path :: rs-fcb602f8af :: unified-headless-wrapper-builder:uhw_kernel.worktree.append_exclude_patterns :: RELATED :: write exclude patterns into a worktree, matching nothing
SEARCHED unified-headless-wrapper-builder:uhw_kernel.credential_rules.find_pattern_of_path :: rs-fcb602f8af :: unified-headless-wrapper-builder:uhw_kernel.worktree.create_worktree :: RELATED :: write exclude patterns into a worktree, matching nothing
SEARCHED unified-headless-wrapper-builder:uhw_kernel.credential_rules.find_pattern_of_path :: rs-fcb602f8af :: unified-headless-wrapper-builder:uhw_kernel.capacity.MemoryLines.find_crossings :: UNRELATED :: does not match a path against patterns
SEARCHED unified-headless-wrapper-builder:uhw_kernel.credential_rules.find_pattern_of_path :: rs-fcb602f8af :: unified-headless-wrapper-builder:uhw_kernel.credential_invariants.check_credential_invariants :: UNRELATED :: does not match a path against patterns
SEARCHED unified-headless-wrapper-builder:uhw_kernel.credential_rules.find_pattern_of_path :: rs-fcb602f8af :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_rules :: UNRELATED :: does not match a path against patterns
RULING unified-headless-wrapper-builder:uhw_kernel.credential_rules.find_pattern_of_path :: DISTINCT it matches one path against patterns with folder, suffix and segment forms, which no candidate does :: reuse-receipt: excluded :: search: rs-fcb602f8af
REUSE-OUTCOME excluded :: rs-fcb602f8af :: WROTE_NEW unified-headless-wrapper-builder:uhw_kernel.credential_rules.find_pattern_of_path returns the first matching pattern or None :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `credential_rules.find_word_of_text`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.credential_rules.find_word_of_text :: rs-3b9b250ff9 :: unified-headless-wrapper-builder:uhw_kernel.credential_rules.find_direct_call :: RELATED :: its caller for a whole call
SEARCHED unified-headless-wrapper-builder:uhw_kernel.credential_rules.find_word_of_text :: rs-3b9b250ff9 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_direct_call :: RELATED :: the rule that uses the word
SEARCHED unified-headless-wrapper-builder:uhw_kernel.credential_rules.find_word_of_text :: rs-3b9b250ff9 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_command_parts :: UNRELATED :: does not classify a text's destination
SEARCHED unified-headless-wrapper-builder:uhw_kernel.credential_rules.find_word_of_text :: rs-3b9b250ff9 :: unified-headless-wrapper-builder:uhw_kernel.command_parts.list_judged_parts :: UNRELATED :: does not classify a text's destination
SEARCHED unified-headless-wrapper-builder:uhw_kernel.credential_rules.find_word_of_text :: rs-3b9b250ff9 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.list_text_programs :: UNRELATED :: does not classify a text's destination
SEARCHED unified-headless-wrapper-builder:uhw_kernel.credential_rules.find_word_of_text :: rs-3b9b250ff9 :: unified-headless-wrapper-builder:uhw_kernel.command_parts.list_handed_texts :: UNRELATED :: does not classify a text's destination
SEARCHED unified-headless-wrapper-builder:uhw_kernel.credential_rules.find_word_of_text :: rs-3b9b250ff9 :: unified-headless-wrapper-builder:uhw_kernel.command_parts.list_program_words :: UNRELATED :: does not classify a text's destination
SEARCHED unified-headless-wrapper-builder:uhw_kernel.credential_rules.find_word_of_text :: rs-3b9b250ff9 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_command_texts :: UNRELATED :: does not classify a text's destination
SEARCHED unified-headless-wrapper-builder:uhw_kernel.credential_rules.find_word_of_text :: rs-3b9b250ff9 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_part_programs :: UNRELATED :: does not classify a text's destination
SEARCHED unified-headless-wrapper-builder:uhw_kernel.credential_rules.find_word_of_text :: rs-3b9b250ff9 :: unified-headless-wrapper-builder:uhw_kernel.credential_rules.split_command :: UNRELATED :: does not classify a text's destination
SEARCHED unified-headless-wrapper-builder:uhw_kernel.credential_rules.find_word_of_text :: rs-3b9b250ff9 :: unified-headless-wrapper-builder:uhw_kernel.lupin_listener.BaseWebSocketListener._login :: UNRELATED :: does not classify a text's destination
SEARCHED unified-headless-wrapper-builder:uhw_kernel.credential_rules.find_word_of_text :: rs-3b9b250ff9 :: unified-headless-wrapper-builder:uhw_kernel.credential_invariants.check_credential_invariants :: UNRELATED :: does not classify a text's destination
SEARCHED unified-headless-wrapper-builder:uhw_kernel.credential_rules.find_word_of_text :: rs-3b9b250ff9 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_rules :: UNRELATED :: does not classify a text's destination
SEARCHED unified-headless-wrapper-builder:uhw_kernel.credential_rules.find_word_of_text :: rs-3b9b250ff9 :: unified-headless-wrapper-builder:uhw_kernel.credential_invariants.list_credential_paths :: UNRELATED :: does not classify a text's destination
SEARCHED unified-headless-wrapper-builder:uhw_kernel.credential_rules.find_word_of_text :: rs-3b9b250ff9 :: unified-headless-wrapper-builder:uhw_kernel.job_table.build_log_sweep_actions :: UNRELATED :: does not classify a text's destination
RULING unified-headless-wrapper-builder:uhw_kernel.credential_rules.find_word_of_text :: DISTINCT it classifies one text by socket, server spellings and token shapes, and find_direct_call only ranks its answers :: reuse-receipt: 9ec85daea5050169 :: search: rs-3b9b250ff9
REUSE-OUTCOME 9ec85daea5050169 :: rs-3b9b250ff9 :: WROTE_NEW returns kernel, lupin, unknown or None for one text :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `credential_rules.is_environment_print`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.credential_rules.is_environment_print :: rs-48b0e9d06b :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_credential_print :: RELATED :: the rule that calls it
SEARCHED unified-headless-wrapper-builder:uhw_kernel.credential_rules.is_environment_print :: rs-48b0e9d06b :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_command_parts :: UNRELATED :: does not find an environment print
SEARCHED unified-headless-wrapper-builder:uhw_kernel.credential_rules.is_environment_print :: rs-48b0e9d06b :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_shape_acts :: UNRELATED :: does not find an environment print
SEARCHED unified-headless-wrapper-builder:uhw_kernel.credential_rules.is_environment_print :: rs-48b0e9d06b :: unified-headless-wrapper-builder:uhw_kernel.credential_rules.split_command :: RELATED :: split words, one step before this test
SEARCHED unified-headless-wrapper-builder:uhw_kernel.credential_rules.is_environment_print :: rs-48b0e9d06b :: unified-headless-wrapper-builder:uhw_kernel.command_parts.list_handed_texts :: UNRELATED :: does not find an environment print
SEARCHED unified-headless-wrapper-builder:uhw_kernel.credential_rules.is_environment_print :: rs-48b0e9d06b :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_command_texts :: UNRELATED :: does not find an environment print
SEARCHED unified-headless-wrapper-builder:uhw_kernel.credential_rules.is_environment_print :: rs-48b0e9d06b :: unified-headless-wrapper-builder:uhw_kernel.command_parts.find_shell_text :: UNRELATED :: does not find an environment print
SEARCHED unified-headless-wrapper-builder:uhw_kernel.credential_rules.is_environment_print :: rs-48b0e9d06b :: unified-headless-wrapper-builder:uhw_kernel.command_parts.list_judged_parts :: UNRELATED :: does not find an environment print
SEARCHED unified-headless-wrapper-builder:uhw_kernel.credential_rules.is_environment_print :: rs-48b0e9d06b :: unified-headless-wrapper-builder:uhw_kernel.command_parts.split_words :: RELATED :: split words, one step before this test
SEARCHED unified-headless-wrapper-builder:uhw_kernel.credential_rules.is_environment_print :: rs-48b0e9d06b :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_acts :: UNRELATED :: does not find an environment print
SEARCHED unified-headless-wrapper-builder:uhw_kernel.credential_rules.is_environment_print :: rs-48b0e9d06b :: unified-headless-wrapper-builder:uhw_kernel.__main__.run_start_checks :: UNRELATED :: does not find an environment print
SEARCHED unified-headless-wrapper-builder:uhw_kernel.credential_rules.is_environment_print :: rs-48b0e9d06b :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager._get_typed_value :: UNRELATED :: does not find an environment print
SEARCHED unified-headless-wrapper-builder:uhw_kernel.credential_rules.is_environment_print :: rs-48b0e9d06b :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.decide_start_reason :: UNRELATED :: does not find an environment print
SEARCHED unified-headless-wrapper-builder:uhw_kernel.credential_rules.is_environment_print :: rs-48b0e9d06b :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_message_from_frame :: UNRELATED :: does not find an environment print
RULING unified-headless-wrapper-builder:uhw_kernel.credential_rules.is_environment_print :: DISTINCT it finds a print command or a secret variable in a shell call's acts, which no other function does :: reuse-receipt: 4c2f8d105a10638b :: search: rs-48b0e9d06b
REUSE-OUTCOME 4c2f8d105a10638b :: rs-48b0e9d06b :: WROTE_NEW returns True for an environment print :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `credential_rules.list_key_file_patterns`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.credential_rules.list_key_file_patterns :: rs-473271cc5a :: unified-headless-wrapper-builder:uhw_kernel.lupin_connection.read_key_file_path :: RELATED :: read the key file's path from settings, which this takes as given
SEARCHED unified-headless-wrapper-builder:uhw_kernel.credential_rules.list_key_file_patterns :: rs-473271cc5a :: unified-headless-wrapper-builder:uhw_kernel.box_host_check.read_key_file_setting :: RELATED :: read the key file's path from settings, which this takes as given
SEARCHED unified-headless-wrapper-builder:uhw_kernel.credential_rules.list_key_file_patterns :: rs-473271cc5a :: unified-headless-wrapper-builder:uhw_kernel.credential_invariants.check_credential_invariants :: UNRELATED :: does not list the read rule's patterns
SEARCHED unified-headless-wrapper-builder:uhw_kernel.credential_rules.list_key_file_patterns :: rs-473271cc5a :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_rules :: UNRELATED :: does not list the read rule's patterns
SEARCHED unified-headless-wrapper-builder:uhw_kernel.credential_rules.list_key_file_patterns :: rs-473271cc5a :: unified-headless-wrapper-builder:uhw_kernel.control_api.create_application :: UNRELATED :: does not list the read rule's patterns
SEARCHED unified-headless-wrapper-builder:uhw_kernel.credential_rules.list_key_file_patterns :: rs-473271cc5a :: unified-headless-wrapper-builder:uhw_kernel.credential_invariants.list_credential_paths :: RELATED :: lists the paths the credential check reads, not the read rule's patterns
SEARCHED unified-headless-wrapper-builder:uhw_kernel.credential_rules.list_key_file_patterns :: rs-473271cc5a :: unified-headless-wrapper-builder:uhw_kernel.lupin_listener.BaseWebSocketListener._login :: UNRELATED :: does not list the read rule's patterns
RULING unified-headless-wrapper-builder:uhw_kernel.credential_rules.list_key_file_patterns :: DISTINCT it appends the named key file to the fixed patterns and refuses a blank name :: reuse-receipt: 1074b0cb44766f1d :: search: rs-473271cc5a
REUSE-OUTCOME 1074b0cb44766f1d :: rs-473271cc5a :: WROTE_NEW returns the nine patterns and the key file :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `credential_rules.list_server_spellings`

`fetch_similar` refused to send this definition (`EXCLUDED_SENSITIVE_CONTENT`), so there is no receipt; the search is keyed on the entry.

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.credential_rules.list_server_spellings :: rs-10a05cc3b5 :: unified-headless-wrapper-builder:uhw_kernel.builtin_tools.map_tool_call :: UNRELATED :: does not spell a server's address
SEARCHED unified-headless-wrapper-builder:uhw_kernel.credential_rules.list_server_spellings :: rs-10a05cc3b5 :: unified-headless-wrapper-builder:uhw_kernel.credential_rules.find_direct_call :: RELATED :: use the spellings to classify a call
SEARCHED unified-headless-wrapper-builder:uhw_kernel.credential_rules.list_server_spellings :: rs-10a05cc3b5 :: unified-headless-wrapper-builder:uhw_kernel.control_api.PeerProtocol :: UNRELATED :: does not spell a server's address
SEARCHED unified-headless-wrapper-builder:uhw_kernel.credential_rules.list_server_spellings :: rs-10a05cc3b5 :: unified-headless-wrapper-builder:uhw_kernel.credential_rules.find_word_of_text :: RELATED :: use the spellings to classify a call
SEARCHED unified-headless-wrapper-builder:uhw_kernel.credential_rules.list_server_spellings :: rs-10a05cc3b5 :: unified-headless-wrapper-builder:uhw_kernel.credential_invariants.check_credential_invariants :: UNRELATED :: does not spell a server's address
RULING unified-headless-wrapper-builder:uhw_kernel.credential_rules.list_server_spellings :: DISTINCT it lists the host and port spellings of the configured server, loopback names included, which no candidate does :: reuse-receipt: excluded :: search: rs-10a05cc3b5
REUSE-OUTCOME excluded :: rs-10a05cc3b5 :: WROTE_NEW unified-headless-wrapper-builder:uhw_kernel.credential_rules.list_server_spellings returns every spelling as a tuple :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `credential_rules.split_command`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.credential_rules.split_command :: rs-c670b0f7a9 :: unified-headless-wrapper-builder:uhw_kernel.command_parts.split_words :: RELATED :: the same shlex split with the same fallback, which this function writes out again
SEARCHED unified-headless-wrapper-builder:uhw_kernel.credential_rules.split_command :: rs-c670b0f7a9 :: unified-headless-wrapper-builder:uhw_kernel.command_parts.split_outside_quotes :: UNRELATED :: does not split a part into words for the credential rules
SEARCHED unified-headless-wrapper-builder:uhw_kernel.credential_rules.split_command :: rs-c670b0f7a9 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_command_parts :: UNRELATED :: does not split a part into words for the credential rules
SEARCHED unified-headless-wrapper-builder:uhw_kernel.credential_rules.split_command :: rs-c670b0f7a9 :: unified-headless-wrapper-builder:uhw_kernel.command_parts.list_judged_parts :: UNRELATED :: does not split a part into words for the credential rules
SEARCHED unified-headless-wrapper-builder:uhw_kernel.credential_rules.split_command :: rs-c670b0f7a9 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_strings :: UNRELATED :: does not split a part into words for the credential rules
SEARCHED unified-headless-wrapper-builder:uhw_kernel.credential_rules.split_command :: rs-c670b0f7a9 :: unified-headless-wrapper-builder:uhw_kernel.command_parts.find_shell_text :: UNRELATED :: does not split a part into words for the credential rules
SEARCHED unified-headless-wrapper-builder:uhw_kernel.credential_rules.split_command :: rs-c670b0f7a9 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.list_text_programs :: UNRELATED :: does not split a part into words for the credential rules
SEARCHED unified-headless-wrapper-builder:uhw_kernel.credential_rules.split_command :: rs-c670b0f7a9 :: unified-headless-wrapper-builder:uhw_kernel.command_parts.find_closing :: UNRELATED :: does not split a part into words for the credential rules
SEARCHED unified-headless-wrapper-builder:uhw_kernel.credential_rules.split_command :: rs-c670b0f7a9 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_judged_shapes :: UNRELATED :: does not split a part into words for the credential rules
SEARCHED unified-headless-wrapper-builder:uhw_kernel.credential_rules.split_command :: rs-c670b0f7a9 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.Act :: UNRELATED :: does not split a part into words for the credential rules
SEARCHED unified-headless-wrapper-builder:uhw_kernel.credential_rules.split_command :: rs-c670b0f7a9 :: unified-headless-wrapper-builder:uhw_kernel.credential_invariants.check_credential_invariants :: UNRELATED :: does not split a part into words for the credential rules
SEARCHED unified-headless-wrapper-builder:uhw_kernel.credential_rules.split_command :: rs-c670b0f7a9 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_rules :: UNRELATED :: does not split a part into words for the credential rules
SEARCHED unified-headless-wrapper-builder:uhw_kernel.credential_rules.split_command :: rs-c670b0f7a9 :: unified-headless-wrapper-builder:uhw_kernel.credential_invariants.list_credential_paths :: UNRELATED :: does not split a part into words for the credential rules
SEARCHED unified-headless-wrapper-builder:uhw_kernel.credential_rules.split_command :: rs-c670b0f7a9 :: unified-headless-wrapper-builder:uhw_kernel.lupin_listener.BaseWebSocketListener._login :: UNRELATED :: does not split a part into words for the credential rules
SEARCHED unified-headless-wrapper-builder:uhw_kernel.credential_rules.split_command :: rs-c670b0f7a9 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_credential_print :: UNRELATED :: does not split a part into words for the credential rules
RULING unified-headless-wrapper-builder:uhw_kernel.credential_rules.split_command :: EXTEND unified-headless-wrapper-builder:uhw_kernel.command_parts.split_words :: reuse-receipt: e4df67ba4cb443ae
REUSE-OUTCOME e4df67ba4cb443ae :: rs-c670b0f7a9 :: EXTENDED unified-headless-wrapper-builder:uhw_kernel.command_parts.split_words :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```
