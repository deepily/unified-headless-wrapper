---
capability: uhw-kernel-shared-readers
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.kernel_errors.KernelError@ab1508152e
  - unified-headless-wrapper-builder:uhw_kernel.file_reading.read_text_file@a5fd1a5a5f
  - unified-headless-wrapper-builder:uhw_kernel.file_reading.find_field_value@63044c7e1a
  - unified-headless-wrapper-builder:uhw_kernel.file_reading.read_json_object@2413b8242f
---
# Shared errors and file readers

Two small modules any kernel module may import. `uhw_kernel.kernel_errors` has the refusal; `uhw_kernel.file_reading` has three file readers.

- `KernelError` is a refusal made before anything changed. It carries a catalogued `code`, a `message` of one sentence, and detail fields. An uncatalogued code fails an assertion.
- `kernel_errors` holds the catalogue: each code's HTTP status and whether the caller may retry. `control_api` re-exports the names.
- `read_text_file` returns a file's text, or None for any `OSError`.
- `find_field_value` returns the integer on the first two-word line whose first word is the key, as in `memory.stat`. It returns None when there is none, and raises `ValueError` when the value is no integer.
- `read_json_object` returns a file's JSON object, or an empty dict when the file is absent. It raises `ValueError` for text that is not JSON or not an object.
