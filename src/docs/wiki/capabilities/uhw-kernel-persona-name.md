---
capability: uhw-kernel-persona-name
pin_algorithm: py3.10.xb57c13
pins:
  - unified-headless-wrapper-builder:uhw_kernel.persona_name.get_display_name@8b8392ded7
  - unified-headless-wrapper-builder:uhw_kernel.persona_name.get_name_of@36942f7175
  - unified-headless-wrapper-builder:uhw_kernel.persona_name.NameRefused@0e71d6e179
  - unified-headless-wrapper-builder:uhw_kernel.persona_name.NameRefused.__init__@24656c43f4
  - unified-headless-wrapper-builder:uhw_kernel.persona_name.is_key_form@be9de2f4d4
  - unified-headless-wrapper-builder:uhw_kernel.persona_name.kernel_accepts@ec644436a4
  - unified-headless-wrapper-builder:uhw_kernel.persona_name.build_error_body@554e071a35
---
# Persona names

`uhw_kernel.persona_name` turns a stored voice persona key into the name people see, and refuses a name that is not a key.

- `get_display_name` returns the display name for a voice persona key. It falls back to the role when there is none.
- `get_name_of` does the same for a registry row, under the settings in force.
- `is_key_form` is True when a name is in stored key form, such as `maria` or `mr radio`.
- `kernel_accepts` accepts a name already in key form and refuses any other with `NameRefused`.
- `NameRefused` carries a cause word, a message and detail fields. `build_error_body` turns it into the control interface's error body, 422 `invalid_value`.
