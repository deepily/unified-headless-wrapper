---
capability: uhw-kernel-config-kernel-settings
pin_algorithm: py3.10.xb57c13
pins:
  - unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.Setting@f6e8018d5a
  - unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.describe_whole@cd9594b3cc
  - unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.describe_switch@e43d9f3c16
  - unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.describe_word@cb7206f312
  - unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.get_present_value@7804755e0b
  - unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.parse_whole@e4a6d554b7
  - unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.parse_ratio@dc8990020e
  - unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.parse_switch@40de2af7b5
  - unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.parse_word@e263481d1a
  - unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.parse_path@68366f8ec4
  - unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.parse_sentence@ecc2a68b24
  - unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.parse_kinds@3fdfda9b14
  - unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.parse_section@82278f459d
  - unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.check_relations@f02f914dbf
  - unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.read_kernel_settings@55b6fcb8e4
  - unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.requires_every_safeguard@1c4753be9e
---
# Kernel settings

`kernel_settings` parses and validates the required `kernel …` settings at start. It fails loudly on a missing or malformed value, so a bad file stops the start instead of running on a default.

## Kernel settings
- `Setting` is one required setting. `get_present_value` returns its stripped text.
- The parsers turn text into a value or reject it.
- They are `parse_whole`, `parse_ratio`, `parse_switch` (only true or false), `parse_word`, `parse_path` (expands `~`, must end absolute), `parse_sentence`, `parse_kinds` and `parse_section` (a `~/.lupin/config` section name).
- `describe_whole`, `describe_switch` and `describe_word` give the plain description of what each expects.
- `check_relations` verifies the four relations between settings. The fourth refuses `kernel gate unreachable decision = allow` on a host class that requires every safeguard, and names both settings. `read_kernel_settings` parses all settings from pairs into a read-only mapping.
- `requires_every_safeguard` says whether a host class requires every safeguard.

