---
capability: uhw-kernel-startup-settings
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.__main__.RuntimeSettings@3eab5303ed
  - unified-headless-wrapper-builder:uhw_kernel.__main__.DocumentsSettings@df044928ac
  - unified-headless-wrapper-builder:uhw_kernel.__main__.check_documents_folders@28f9558fca
  - unified-headless-wrapper-builder:uhw_kernel.__main__.resolve_documents_at_start@ab8716febc
  - unified-headless-wrapper-builder:uhw_kernel.__main__.map_runtime_settings@e09de2104a
---
# Kernel runtime and document settings

These `uhw_kernel.__main__` types and functions turn kernel settings into what each module receives. The start itself is in [[uhw-kernel-startup]].

- `RuntimeSettings` holds validated runtime settings, none with a default but the turn-end settings, which default to None. Its `build_session_settings` builds one persona's `SessionSettings`, with those settings among its parts, and `build_crash_guard` builds the `CrashGuard` from the crash-loop count and minutes.
- `map_runtime_settings` builds `RuntimeSettings` from kernel values, admission configuration and host memory, and builds the turn-end settings from the kernel values.
- `DocumentsSettings` holds the document mode (`write` or `off`) and spill threshold. `are_written` says whether documents are written; `build_voice_out` builds the session's voice-out settings.
- `check_documents_folders` returns whether the required folders exist and are writable.
- `resolve_documents_at_start` settles the document settings once, checking folders only when required.
