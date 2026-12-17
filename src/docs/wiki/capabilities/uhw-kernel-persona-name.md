---
capability: uhw-kernel-persona-name
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.persona_name.get_display_name@35086fe491
  - unified-headless-wrapper-builder:uhw_kernel.persona_name.get_name_of@14a148424c
  - unified-headless-wrapper-builder:uhw_kernel.persona_name.NameRefused@2f5c1eb7e3
  - unified-headless-wrapper-builder:uhw_kernel.persona_name.NameRefused.__init__@b6a64d30c4
  - unified-headless-wrapper-builder:uhw_kernel.persona_name.is_key_form@e3423be9a2
  - unified-headless-wrapper-builder:uhw_kernel.persona_name.kernel_accepts@e082a5ea77
  - unified-headless-wrapper-builder:uhw_kernel.persona_name.build_error_body@a5bb0a042a
  - unified-headless-wrapper-builder:uhw_kernel.persona_name.get_icon_and_color@82d6690fa8
---
# Persona names

`uhw_kernel.persona_name` turns a stored voice persona key into the name people see, and refuses a name that is not a key.

- `get_display_name` returns the display name for a voice persona key. It falls back to the role when there is none.
- `get_name_of` does the same for a registry row, under the settings in force.
- `get_icon_and_color` returns the icon and colour Lupin's voice settings hold for a voice persona key. Each is None when the key is empty or its setting is absent or blank.
- `is_key_form` is True when a name is in stored key form, such as `maria` or `mr radio`.
- `kernel_accepts` accepts a name already in key form and refuses any other with `NameRefused`.
- `NameRefused` carries a cause word, a message and detail fields. `build_error_body` turns it into the control interface's error body, 422 `invalid_value`.
