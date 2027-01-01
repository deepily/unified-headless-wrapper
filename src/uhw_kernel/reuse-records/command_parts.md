# Reuse records of the older functions of `command_parts`

Reviewer: Rachel. Head read: `15ae6d7`. Rulings rest on the source; no capability page was read.

## `command_parts.find_closing`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.find_closing :: rs-537d3be898 :: unified-headless-wrapper-builder:uhw_kernel.pyramid.finalize_pyramid :: UNRELATED :: does not find a span's closing character
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.find_closing :: rs-537d3be898 :: unified-headless-wrapper-builder:uhw_kernel.lupin_connection.read_lupin_key :: UNRELATED :: does not find a span's closing character
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.find_closing :: rs-537d3be898 :: unified-headless-wrapper-builder:uhw_kernel.reply_post.build_reply_query :: UNRELATED :: does not find a span's closing character
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.find_closing :: rs-537d3be898 :: unified-headless-wrapper-builder:uhw_kernel.__main__.DocumentsSettings :: UNRELATED :: does not find a span's closing character
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.find_closing :: rs-537d3be898 :: unified-headless-wrapper-builder:uhw_kernel.api.find_idempotent_reply :: UNRELATED :: does not find a span's closing character
RULING unified-headless-wrapper-builder:uhw_kernel.command_parts.find_closing :: DISTINCT it finds the closer of a shell substitution span with nesting and backslashes, and no candidate scans for one :: reuse-receipt: e52b0abbbe0bb398 :: search: rs-537d3be898
REUSE-OUTCOME e52b0abbbe0bb398 :: rs-537d3be898 :: WROTE_NEW returns the index of the matching closer or the text's length :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `command_parts.find_shell_text`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.find_shell_text :: rs-7dd24f26e3 :: unified-headless-wrapper-builder:uhw_kernel.command_parts.list_handed_texts :: RELATED :: its caller
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.find_shell_text :: rs-7dd24f26e3 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_command_parts :: UNRELATED :: does not find a shell's command text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.find_shell_text :: rs-7dd24f26e3 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_command_texts :: UNRELATED :: does not find a shell's command text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.find_shell_text :: rs-7dd24f26e3 :: unified-headless-wrapper-builder:uhw_kernel.command_parts.split_words :: RELATED :: splits the words it takes
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.find_shell_text :: rs-7dd24f26e3 :: unified-headless-wrapper-builder:uhw_kernel.cli.read_options :: RELATED :: reads the kernel command line's own options, not a shell's
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.find_shell_text :: rs-7dd24f26e3 :: unified-headless-wrapper-builder:uhw_kernel.command_parts.list_judged_parts :: UNRELATED :: does not find a shell's command text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.find_shell_text :: rs-7dd24f26e3 :: unified-headless-wrapper-builder:uhw_kernel.command_parts.split_outside_quotes :: UNRELATED :: does not find a shell's command text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.find_shell_text :: rs-7dd24f26e3 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_strings :: UNRELATED :: does not find a shell's command text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.find_shell_text :: rs-7dd24f26e3 :: unified-headless-wrapper-builder:uhw_kernel.builtin_tools.build_gate_shapes :: UNRELATED :: does not find a shell's command text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.find_shell_text :: rs-7dd24f26e3 :: unified-headless-wrapper-builder:uhw_kernel.builtin_tools.map_tool_call :: UNRELATED :: does not find a shell's command text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.find_shell_text :: rs-7dd24f26e3 :: unified-headless-wrapper-builder:uhw_kernel.cli.main :: UNRELATED :: does not find a shell's command text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.find_shell_text :: rs-7dd24f26e3 :: unified-headless-wrapper-builder:uhw_kernel.gate.digest_arguments :: UNRELATED :: does not find a shell's command text
RULING unified-headless-wrapper-builder:uhw_kernel.command_parts.find_shell_text :: DISTINCT it reads a shell's option words to find the text given after -c, and no other function does :: reuse-receipt: 017c21c0847943e6 :: search: rs-7dd24f26e3
REUSE-OUTCOME 017c21c0847943e6 :: rs-7dd24f26e3 :: WROTE_NEW returns that text or None :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `command_parts.list_handed_texts`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.list_handed_texts :: rs-131d37cf3a :: unified-headless-wrapper-builder:uhw_kernel.command_parts.find_shell_text :: RELATED :: it calls this for each shell
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.list_handed_texts :: rs-131d37cf3a :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_command_parts :: RELATED :: read the parts and texts of a call after reading, not what a part hands on
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.list_handed_texts :: rs-131d37cf3a :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_command_texts :: RELATED :: read the parts and texts of a call after reading, not what a part hands on
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.list_handed_texts :: rs-131d37cf3a :: unified-headless-wrapper-builder:uhw_kernel.command_parts.split_outside_quotes :: UNRELATED :: does not list handed texts
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.list_handed_texts :: rs-131d37cf3a :: unified-headless-wrapper-builder:uhw_kernel.command_parts.list_judged_parts :: RELATED :: its caller, which recurses into what it returns
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.list_handed_texts :: rs-131d37cf3a :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.Act :: UNRELATED :: does not list handed texts
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.list_handed_texts :: rs-131d37cf3a :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_shape_acts :: RELATED :: read the parts and texts of a call after reading, not what a part hands on
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.list_handed_texts :: rs-131d37cf3a :: unified-headless-wrapper-builder:uhw_kernel.cli.read_options :: UNRELATED :: does not list handed texts
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.list_handed_texts :: rs-131d37cf3a :: unified-headless-wrapper-builder:uhw_kernel.capacity.build_scope_command :: UNRELATED :: does not list handed texts
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.list_handed_texts :: rs-131d37cf3a :: unified-headless-wrapper-builder:uhw_kernel.builtin_tools.build_gate_shapes :: UNRELATED :: does not list handed texts
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.list_handed_texts :: rs-131d37cf3a :: unified-headless-wrapper-builder:uhw_kernel.builtin_tools.map_tool_call :: UNRELATED :: does not list handed texts
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.list_handed_texts :: rs-131d37cf3a :: unified-headless-wrapper-builder:uhw_kernel.cli.main :: UNRELATED :: does not list handed texts
RULING unified-headless-wrapper-builder:uhw_kernel.command_parts.list_handed_texts :: DISTINCT it collects the texts one part hands to eval or a shell, and no other function does :: reuse-receipt: df49148c01ee834c :: search: rs-131d37cf3a
REUSE-OUTCOME df49148c01ee834c :: rs-131d37cf3a :: WROTE_NEW joins eval's arguments and takes a shell's -c text :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `command_parts.list_judged_parts`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.list_judged_parts :: rs-86130d7a57 :: unified-headless-wrapper-builder:uhw_kernel.command_parts.split_outside_quotes :: RELATED :: it calls these for each level
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.list_judged_parts :: rs-86130d7a57 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_command_parts :: RELATED :: give the parts of a call from acts already read
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.list_judged_parts :: rs-86130d7a57 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_strings :: RELATED :: the reader that wraps its parts into acts
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.list_judged_parts :: rs-86130d7a57 :: unified-headless-wrapper-builder:uhw_kernel.command_parts.list_programs :: RELATED :: flattens its result into program names
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.list_judged_parts :: rs-86130d7a57 :: unified-headless-wrapper-builder:uhw_kernel.command_parts.list_handed_texts :: RELATED :: it calls these for each level
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.list_judged_parts :: rs-86130d7a57 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_shape_acts :: UNRELATED :: does not list a line's judged parts
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.list_judged_parts :: rs-86130d7a57 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_judged_shapes :: RELATED :: give the parts of a call from acts already read
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.list_judged_parts :: rs-86130d7a57 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_acts :: RELATED :: the reader that wraps its parts into acts
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.list_judged_parts :: rs-86130d7a57 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_command_texts :: UNRELATED :: does not list a line's judged parts
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.list_judged_parts :: rs-86130d7a57 :: unified-headless-wrapper-builder:uhw_kernel.command_parts.split_words :: UNRELATED :: does not list a line's judged parts
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.list_judged_parts :: rs-86130d7a57 :: unified-headless-wrapper-builder:uhw_kernel.session_log.redact_strings :: UNRELATED :: does not list a line's judged parts
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.list_judged_parts :: rs-86130d7a57 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager._build_inheritance_list :: UNRELATED :: does not list a line's judged parts
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.list_judged_parts :: rs-86130d7a57 :: unified-headless-wrapper-builder:uhw_kernel.inbox.Inbox.catch_up :: UNRELATED :: does not list a line's judged parts
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.list_judged_parts :: rs-86130d7a57 :: unified-headless-wrapper-builder:uhw_kernel.builtin_tools.find_names_in_reply :: UNRELATED :: does not list a line's judged parts
RULING unified-headless-wrapper-builder:uhw_kernel.command_parts.list_judged_parts :: DISTINCT it walks a line and every text handed on or substituted, outermost first, which no other function does :: reuse-receipt: 02a83f7f6ac24e04 :: search: rs-86130d7a57
REUSE-OUTCOME 02a83f7f6ac24e04 :: rs-86130d7a57 :: WROTE_NEW returns each judged part recursively :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `command_parts.list_program_words`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.list_program_words :: rs-7664d78ac6 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_part_programs :: RELATED :: return only the program names, through this function
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.list_program_words :: rs-7664d78ac6 :: unified-headless-wrapper-builder:uhw_kernel.command_parts.list_programs :: RELATED :: applies it across a whole line
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.list_program_words :: rs-7664d78ac6 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.list_text_programs :: RELATED :: return only the program names, through this function
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.list_program_words :: rs-7664d78ac6 :: unified-headless-wrapper-builder:uhw_kernel.command_parts.split_words :: RELATED :: splits the words it reads
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.list_program_words :: rs-7664d78ac6 :: unified-headless-wrapper-builder:uhw_kernel.command_parts.split_outside_quotes :: UNRELATED :: does not pick a part's program words
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.list_program_words :: rs-7664d78ac6 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_command_parts :: UNRELATED :: does not pick a part's program words
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.list_program_words :: rs-7664d78ac6 :: unified-headless-wrapper-builder:uhw_kernel.credential_rules.split_command :: RELATED :: splits words for credential rules by another method and names no program
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.list_program_words :: rs-7664d78ac6 :: unified-headless-wrapper-builder:uhw_kernel.command_parts.list_judged_parts :: UNRELATED :: does not pick a part's program words
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.list_program_words :: rs-7664d78ac6 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_strings :: UNRELATED :: does not pick a part's program words
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.list_program_words :: rs-7664d78ac6 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_command_texts :: UNRELATED :: does not pick a part's program words
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.list_program_words :: rs-7664d78ac6 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.main :: UNRELATED :: does not pick a part's program words
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.list_program_words :: rs-7664d78ac6 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager.__init__ :: UNRELATED :: does not pick a part's program words
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.list_program_words :: rs-7664d78ac6 :: unified-headless-wrapper-builder:uhw_kernel.__main__.build_settings_reader :: UNRELATED :: does not pick a part's program words
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.list_program_words :: rs-7664d78ac6 :: unified-headless-wrapper-builder:uhw_kernel.builtin_tools.build_gate_shapes :: UNRELATED :: does not pick a part's program words
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.list_program_words :: rs-7664d78ac6 :: unified-headless-wrapper-builder:uhw_kernel.launch.build_spawn_environment :: UNRELATED :: does not pick a part's program words
RULING unified-headless-wrapper-builder:uhw_kernel.command_parts.list_program_words :: DISTINCT it decides which words of one part may be the program run, after assignments and prefix words, and the other listers call it :: reuse-receipt: cdedcc5ddaa30ae6 :: search: rs-7664d78ac6
REUSE-OUTCOME cdedcc5ddaa30ae6 :: rs-7664d78ac6 :: WROTE_NEW returns program and argument pairs :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `command_parts.list_programs`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.list_programs :: rs-bebdc43056 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_part_programs :: RELATED :: the same listing for one part's text, built on the same source
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.list_programs :: rs-bebdc43056 :: unified-headless-wrapper-builder:uhw_kernel.command_parts.list_program_words :: RELATED :: it calls these
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.list_programs :: rs-bebdc43056 :: unified-headless-wrapper-builder:uhw_kernel.command_parts.list_judged_parts :: RELATED :: it calls these
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.list_programs :: rs-bebdc43056 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.list_text_programs :: RELATED :: the same listing for one part's text, built on the same source
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.list_programs :: rs-bebdc43056 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_command_parts :: UNRELATED :: does not list a line's programs
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.list_programs :: rs-bebdc43056 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_strings :: RELATED :: the readers that build acts holding programs
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.list_programs :: rs-bebdc43056 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_command_texts :: UNRELATED :: does not list a line's programs
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.list_programs :: rs-bebdc43056 :: unified-headless-wrapper-builder:uhw_kernel.command_parts.split_outside_quotes :: UNRELATED :: does not list a line's programs
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.list_programs :: rs-bebdc43056 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.Act :: UNRELATED :: does not list a line's programs
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.list_programs :: rs-bebdc43056 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_acts :: RELATED :: the readers that build acts holding programs
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.list_programs :: rs-bebdc43056 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_kill_key :: UNRELATED :: does not list a line's programs
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.list_programs :: rs-bebdc43056 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.is_database_command :: UNRELATED :: does not list a line's programs
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.list_programs :: rs-bebdc43056 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_liveness :: UNRELATED :: does not list a line's programs
RULING unified-headless-wrapper-builder:uhw_kernel.command_parts.list_programs :: DISTINCT it names the programs of every judged part of a whole line, while list_text_programs names them for one part only :: reuse-receipt: 5233c355fbc20ca7 :: search: rs-bebdc43056
REUSE-OUTCOME 5233c355fbc20ca7 :: rs-bebdc43056 :: WROTE_NEW flattens list_program_words over list_judged_parts :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `command_parts.split_outside_quotes`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.split_outside_quotes :: rs-647b6f65de :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_command_parts :: UNRELATED :: does not divide a command line
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.split_outside_quotes :: rs-647b6f65de :: unified-headless-wrapper-builder:uhw_kernel.command_parts.list_judged_parts :: RELATED :: its caller, which recurses over both lists
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.split_outside_quotes :: rs-647b6f65de :: unified-headless-wrapper-builder:uhw_kernel.command_parts.find_closing :: RELATED :: it calls this for each substitution's end
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.split_outside_quotes :: rs-647b6f65de :: unified-headless-wrapper-builder:uhw_kernel.session_log.SessionLog.build_line :: UNRELATED :: does not divide a command line
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.split_outside_quotes :: rs-647b6f65de :: unified-headless-wrapper-builder:uhw_kernel.session_log.cap_data :: UNRELATED :: does not divide a command line
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.split_outside_quotes :: rs-647b6f65de :: unified-headless-wrapper-builder:uhw_kernel.settings_digest.build_canonical_text :: UNRELATED :: does not divide a command line
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.split_outside_quotes :: rs-647b6f65de :: unified-headless-wrapper-builder:uhw_kernel.cli.build_spawn_body :: UNRELATED :: does not divide a command line
RULING unified-headless-wrapper-builder:uhw_kernel.command_parts.split_outside_quotes :: DISTINCT it divides a line at separators outside quotes and pulls out substitutions, which no other function does :: reuse-receipt: 8baff7252122642b :: search: rs-647b6f65de
REUSE-OUTCOME 8baff7252122642b :: rs-647b6f65de :: WROTE_NEW returns the parts and the substitution texts :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `command_parts.split_words`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.split_words :: rs-dca0b0eda3 :: unified-headless-wrapper-builder:uhw_kernel.credential_rules.split_command :: RELATED :: splits command text for credential rules, also breaking at assignments, by other rules
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.split_words :: rs-dca0b0eda3 :: unified-headless-wrapper-builder:uhw_kernel.command_parts.split_outside_quotes :: RELATED :: divides a line into parts, a step before words
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.split_words :: rs-dca0b0eda3 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_command_parts :: UNRELATED :: does not split a part into words
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.split_words :: rs-dca0b0eda3 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_strings :: UNRELATED :: does not split a part into words
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.split_words :: rs-dca0b0eda3 :: unified-headless-wrapper-builder:uhw_kernel.command_parts.list_handed_texts :: UNRELATED :: does not split a part into words
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.split_words :: rs-dca0b0eda3 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_command_texts :: UNRELATED :: does not split a part into words
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.split_words :: rs-dca0b0eda3 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_acts :: UNRELATED :: does not split a part into words
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.split_words :: rs-dca0b0eda3 :: unified-headless-wrapper-builder:uhw_kernel.command_parts.list_program_words :: RELATED :: its caller
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.split_words :: rs-dca0b0eda3 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.list_text_programs :: UNRELATED :: does not split a part into words
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.split_words :: rs-dca0b0eda3 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_judged_shapes :: UNRELATED :: does not split a part into words
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.split_words :: rs-dca0b0eda3 :: unified-headless-wrapper-builder:uhw_kernel.card_post.read_owner_address :: UNRELATED :: does not split a part into words
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.split_words :: rs-dca0b0eda3 :: unified-headless-wrapper-builder:uhw_kernel.lupin_connection.read_lupin_key :: UNRELATED :: does not split a part into words
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.split_words :: rs-dca0b0eda3 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager._get_typed_value :: UNRELATED :: does not split a part into words
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.split_words :: rs-dca0b0eda3 :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.normalize_model_name :: UNRELATED :: does not split a part into words
SEARCHED unified-headless-wrapper-builder:uhw_kernel.command_parts.split_words :: rs-dca0b0eda3 :: unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.get_present_value :: UNRELATED :: does not split a part into words
RULING unified-headless-wrapper-builder:uhw_kernel.command_parts.split_words :: DISTINCT it splits one part by the shell's quoting with a plain split as fallback, and no other splitter has that fallback rule :: reuse-receipt: 7af252fe585af934 :: search: rs-dca0b0eda3
REUSE-OUTCOME 7af252fe585af934 :: rs-dca0b0eda3 :: WROTE_NEW returns shlex words, else whitespace words :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```
