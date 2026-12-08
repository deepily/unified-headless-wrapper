---
capability: uhw-kernel-startup-settings
pin_algorithm: py3.10.xb57c13
pins:
  - unified-headless-wrapper-builder:uhw_kernel.__main__.RuntimeSettings@2b4b15a51e
  - unified-headless-wrapper-builder:uhw_kernel.__main__.DocumentsSettings@c34e6644d6
  - unified-headless-wrapper-builder:uhw_kernel.__main__.check_documents_folders@3f077bd12a
  - unified-headless-wrapper-builder:uhw_kernel.__main__.resolve_documents_at_start@dc2b0ddc04
  - unified-headless-wrapper-builder:uhw_kernel.__main__.map_runtime_settings@bc1ee695a8
---
# Kernel runtime and document settings

These `uhw_kernel.__main__` types and functions turn kernel settings into what each module receives. The start itself is in [[uhw-kernel-startup]].

- `RuntimeSettings` holds validated runtime settings with no defaults. Its `build_session_settings` builds one persona's `SessionSettings`, and `build_crash_guard` builds the `CrashGuard` from the crash-loop count and minutes.
- `map_runtime_settings` builds `RuntimeSettings` from kernel values, admission configuration and host memory.
- `DocumentsSettings` holds the document mode (`write` or `off`) and spill threshold. `are_written` says whether documents are written; `build_voice_out` builds the session's voice-out settings.
- `check_documents_folders` returns whether the required folders exist and are writable.
- `resolve_documents_at_start` settles the document settings once, checking folders only when required.
