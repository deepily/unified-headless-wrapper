---
capability: uhw-kernel-config-kernel-settings
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.Setting@e34594f175
  - unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.describe_whole@18102dc558
  - unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.describe_switch@56d47807d9
  - unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.describe_word@cd05fa4e31
  - unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.get_present_value@d817b90e18
  - unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.parse_whole@437fc8566b
  - unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.parse_ratio@d0e16b1230
  - unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.parse_switch@d5dfa5a533
  - unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.parse_word@7c079bf64a
  - unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.parse_path@ab672cd44a
  - unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.parse_sentence@62db6b77f6
  - unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.parse_kinds@63d0527729
  - unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.parse_section@98488cb1d2
  - unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.check_relations@8927a7269c
  - unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.read_kernel_settings@796f116d72
  - unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.requires_every_safeguard@32ac069217
  - unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.parse_folders@000d14bb50
  - unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.read_shared_folders@7de77518e1
---
# Kernel settings

`kernel_settings` parses and validates the required `kernel …` settings at start. It fails loudly on a missing or malformed value, so a bad file stops the start instead of running on a default.

## Kernel settings
- `Setting` is one required setting. `get_present_value` returns its stripped text.
- The parsers turn text into a value or reject it.
- They are `parse_whole`, `parse_ratio`, `parse_switch` (only true or false), `parse_word`, `parse_path` (expands `~`, must end absolute), `parse_sentence`, `parse_kinds` and `parse_section` (a `~/.lupin/config` section name).
- `parse_folders` reads a comma-separated list of folders into a tuple of full paths, `~` expanded, in the order written. A blank value names none. It raises `ConfigurationError` naming the setting for an empty item or a folder that is not a full path.
- `describe_whole`, `describe_switch` and `describe_word` give the plain description of what each expects.
- `check_relations` verifies the four relations between settings. The fourth refuses `kernel gate unreachable decision = allow` on a host class that requires every safeguard, and names both settings. `read_kernel_settings` parses all settings from pairs into a read-only mapping.
- A missing or blank setting refuses the start. A blank `folders` setting is the exception: it reads as no folders. An absent one still refuses.
- `read_shared_folders` returns the folders `kernel gate box shared writable folders` names, as a tuple of full paths with `~` expanded, in the order written. A blank value gives the empty tuple. An absent setting, an empty item or a folder that is not a full path raises `ConfigurationError` naming the setting.
- `requires_every_safeguard` says whether a host class requires every safeguard.

