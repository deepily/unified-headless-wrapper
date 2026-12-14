---
capability: uhw-kernel-session-log-writer
pin_algorithm: py3.10.xb57c13
pins:
  - unified-headless-wrapper-builder:uhw_kernel.session_log.SessionLog@b220c34365
  - unified-headless-wrapper-builder:uhw_kernel.session_log.SessionLog.__init__@a73e90a062
  - unified-headless-wrapper-builder:uhw_kernel.session_log.SessionLog.start@d9e50c748d
  - unified-headless-wrapper-builder:uhw_kernel.session_log.SessionLog.append@0b61071181
  - unified-headless-wrapper-builder:uhw_kernel.session_log.SessionLog.close@eb46627360
  - unified-headless-wrapper-builder:uhw_kernel.session_log.SessionLog.list_segments@2b41615624
  - unified-headless-wrapper-builder:uhw_kernel.session_log.SessionLog.build_segment_path@6072360622
  - unified-headless-wrapper-builder:uhw_kernel.session_log.SessionLog.open_segment@f670dde949
  - unified-headless-wrapper-builder:uhw_kernel.session_log.SessionLog.build_line@5abc77563e
  - unified-headless-wrapper-builder:uhw_kernel.session_log.SessionLog.write_line@12cc1860f1
  - unified-headless-wrapper-builder:uhw_kernel.session_log.SessionLog.is_roll_due@a1b027c0c9
  - unified-headless-wrapper-builder:uhw_kernel.session_log.SessionLog.drain@65f345c068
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
