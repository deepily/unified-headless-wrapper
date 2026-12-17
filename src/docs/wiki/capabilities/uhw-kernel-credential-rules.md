---
capability: uhw-kernel-credential-rules
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.credential_rules.list_key_file_patterns@d127fc3dce
  - unified-headless-wrapper-builder:uhw_kernel.credential_rules.expand_home@a0ddd484ae
  - unified-headless-wrapper-builder:uhw_kernel.credential_rules.find_pattern_of_path@2d4c23ddeb
  - unified-headless-wrapper-builder:uhw_kernel.credential_rules.split_command@6f2e5c5f66
  - unified-headless-wrapper-builder:uhw_kernel.credential_rules.find_key_file_read@e095b2cb25
  - unified-headless-wrapper-builder:uhw_kernel.credential_rules.is_environment_print@76ef7b62bc
  - unified-headless-wrapper-builder:uhw_kernel.credential_rules.list_server_spellings@66a3bfbd29
  - unified-headless-wrapper-builder:uhw_kernel.credential_rules.find_word_of_text@adc696f475
  - unified-headless-wrapper-builder:uhw_kernel.credential_rules.find_direct_call@e3fa6fcfe0
---
# What the credential rules read

`uhw_kernel.credential_rules` holds the readers behind the `credential_read`, `credential_print` and `direct_call` rules of [[uhw-kernel-gate-rules]]. It opens no file and reads no setting. A shell command line is judged act by act. The readers take the acts of the call's command line, as [[uhw-kernel-command-parts]] divides it. A shape with no command line has none.

- `list_key_file_patterns` returns the module's fixed patterns and then the named key file.
- `expand_home` replaces a leading `~`, `$HOME` or `${HOME}` word with the home folder.
- `find_pattern_of_path` returns the first pattern a normalised path matches, or None.
- `split_command` returns one judged part's words, split again at `=`, `<` and `>`.
- `find_key_file_read` returns the pattern a call matches, or None. A `read` is judged on its path. A `shell` is judged word by word over the text of each act, and every other shape never matches.
- `is_environment_print` reads the acts of a `shell` shape for a print of the environment or a key's variable. It reads word by word, each split at `<` and `>`. Any other shape returns False.
- `list_server_spellings` returns the `host:port` spellings of the Lupin address.
- `find_direct_call` returns the word a direct-call record carries: `lupin`, `kernel`, `unknown` or None. It reads the text of each act and the call's `url`, and `kernel` wins over `lupin`, and `lupin` over `unknown`.
- `find_word_of_text` gives the same answer as `find_direct_call` for one judged part or url.
