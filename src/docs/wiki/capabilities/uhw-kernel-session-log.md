---
capability: uhw-kernel-session-log
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.session_log.LogSettings@f1432245fd
  - unified-headless-wrapper-builder:uhw_kernel.session_log.is_durable_kind@9f9cafa204
  - unified-headless-wrapper-builder:uhw_kernel.session_log.redact_strings@06ca4c9630
  - unified-headless-wrapper-builder:uhw_kernel.session_log.find_largest_string@cf97cbf711
  - unified-headless-wrapper-builder:uhw_kernel.session_log.cap_data@8a4ae6c3d0
  - unified-headless-wrapper-builder:uhw_kernel.session_log.list_segment_paths@ca74811534
  - unified-headless-wrapper-builder:uhw_kernel.session_log.read_last_sequence@af22dc03e5
---
# The session log's single writer

`uhw_kernel.session_log` writes one JSONL log for each log directory. Every line passes through `redact()`, carries local time in `app timezone`, and the segment rolls at the local day. Only `SessionLog` creates, appends to and ends segment files.

- `LogSettings` holds the writer's two required settings.
- `is_durable_kind` says whether a kind is synced before it resolves.
- `redact_strings` redacts every string in a nested value.
- `find_largest_string` finds the longest string by bytes in a nested value.
- `cap_data` truncates the longest string of a record over the byte limit; several large strings can still exceed it.
- `list_segment_paths` lists a directory's segments, oldest first.
- `read_last_sequence` reads the last sequence number from the newest complete line.
