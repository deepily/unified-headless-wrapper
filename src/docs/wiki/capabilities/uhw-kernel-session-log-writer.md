---
capability: uhw-kernel-session-log-writer
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.session_log.SessionLog@6f4cb91ab1
  - unified-headless-wrapper-builder:uhw_kernel.session_log.SessionLog.__init__@effe466820
  - unified-headless-wrapper-builder:uhw_kernel.session_log.SessionLog.start@1ef27ba71f
  - unified-headless-wrapper-builder:uhw_kernel.session_log.SessionLog.append@8486c75fc8
  - unified-headless-wrapper-builder:uhw_kernel.session_log.SessionLog.close@958f510aba
  - unified-headless-wrapper-builder:uhw_kernel.session_log.SessionLog.list_segments@49825911dd
  - unified-headless-wrapper-builder:uhw_kernel.session_log.SessionLog.build_segment_path@6a87e4adf4
  - unified-headless-wrapper-builder:uhw_kernel.session_log.SessionLog.open_segment@a525f51c8e
  - unified-headless-wrapper-builder:uhw_kernel.session_log.SessionLog.build_line@074f3cf6be
  - unified-headless-wrapper-builder:uhw_kernel.session_log.SessionLog.write_line@9903284b82
  - unified-headless-wrapper-builder:uhw_kernel.session_log.SessionLog.is_roll_due@e6b352bbe5
  - unified-headless-wrapper-builder:uhw_kernel.session_log.SessionLog.drain@06f4cc5209
---
# The session log's writer class

`uhw_kernel.session_log.SessionLog` appends records to segments. Its module's functions are on [[uhw-kernel-session-log]].

- `SessionLog` is the one writer of a log directory.
- `SessionLog.__init__` starts the log closed.
- `SessionLog.start` opens a segment and starts the draining task.
- `SessionLog.append` queues a record and returns a future for its write.
- `SessionLog.close` drains, syncs and closes.
- `SessionLog.list_segments` lists this directory's segments.
- `SessionLog.build_segment_path` names a new segment that sorts after every other.
- `SessionLog.open_segment` opens a segment with a synced `log.segment` header.
- `SessionLog.build_line` builds one redacted line and advances the sequence.
- `SessionLog.write_line` appends a line to the open segment.
- `SessionLog.is_roll_due` returns `size`, `day` or None.
- `SessionLog.drain` writes queued records in order, one fsync for a batch with a durable record.
