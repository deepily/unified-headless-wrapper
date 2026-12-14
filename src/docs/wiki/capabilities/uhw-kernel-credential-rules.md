---
capability: uhw-kernel-credential-rules
pin_algorithm: py3.10.xb57c13
pins:
  - unified-headless-wrapper-builder:uhw_kernel.credential_rules.list_key_file_patterns@8b5da3667c
  - unified-headless-wrapper-builder:uhw_kernel.credential_rules.expand_home@2074551a95
  - unified-headless-wrapper-builder:uhw_kernel.credential_rules.find_pattern_of_path@6c75138d54
  - unified-headless-wrapper-builder:uhw_kernel.credential_rules.split_command@c0c12649aa
  - unified-headless-wrapper-builder:uhw_kernel.credential_rules.find_key_file_read@11c05d3e3f
  - unified-headless-wrapper-builder:uhw_kernel.credential_rules.is_environment_print@c92764e5ab
  - unified-headless-wrapper-builder:uhw_kernel.credential_rules.list_server_spellings@828e113c0a
  - unified-headless-wrapper-builder:uhw_kernel.credential_rules.find_word_of_text@10751f93aa
  - unified-headless-wrapper-builder:uhw_kernel.credential_rules.find_direct_call@b087980517
---
# What the credential rules read

`uhw_kernel.credential_rules` holds the readers behind the `credential_read`, `credential_print` and `direct_call` rules of [[uhw-kernel-gate-rules]]. It opens no file and reads no setting. A shell command is judged part by part, as [[uhw-kernel-command-parts]] divides it.

- `list_key_file_patterns` returns the module's fixed patterns and then the named key file.
- `expand_home` replaces a leading `~`, `$HOME` or `${HOME}` word with the home folder.
- `find_pattern_of_path` returns the first pattern a normalised path matches, or None.
- `split_command` returns one judged part's words, split again at `=`, `<` and `>`.
- `find_key_file_read` returns the pattern a `read` or `shell` shape matches, or None.
- `is_environment_print` reads a `shell` shape for a print of the environment or a key's variable.
- `list_server_spellings` returns the `host:port` spellings of the Lupin address.
- `find_direct_call` returns the word a direct-call record carries: `lupin`, `kernel`, `unknown` or None.
- `find_word_of_text` gives the same answer as `find_direct_call` for one judged part or url.
