---
capability: uhw-kernel-inbox
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.inbox.Ledger@e7c9a14310
  - unified-headless-wrapper-builder:uhw_kernel.inbox.render_envelope@07a0d2520a
  - unified-headless-wrapper-builder:uhw_kernel.inbox.build_block@33e03447f7
  - unified-headless-wrapper-builder:uhw_kernel.inbox.build_header@64a92d8061
  - unified-headless-wrapper-builder:uhw_kernel.inbox.sanitize@8f8d895099
  - unified-headless-wrapper-builder:uhw_kernel.inbox.is_same_day@014f1b031a
  - unified-headless-wrapper-builder:uhw_kernel.inbox.format_clock@e19aeb6185
  - unified-headless-wrapper-builder:uhw_kernel.inbox.format_cursor@d8bea6f827
  - unified-headless-wrapper-builder:uhw_kernel.inbox.parse_cursor@ec57a6a502
---
# Persona inbox

`uhw_kernel.inbox` builds the merged-turn envelope a persona reads, tracks what was delivered, and pulls what a dropped socket missed. It uses the standard library and the kernel's clock and whole-file writer, and touches no socket or engine.

## The envelope
- `render_envelope` joins the rider's prepended text, a count line, the message blocks and the rider's appended text. The count line appears for two or more blocks.
- When a tool was interrupted, the `kernel` interrupt block comes first and names the tool call, unless no tool was open.
- `build_block` returns a message's header, a newline and its sanitized body. A `kernel` message already has its header and is returned as it stands. An `answer` shows `Question:` and `Answer:`.
- `build_header` builds the bracketed header line. It shows the date only when the message did not arrive today, and raises `ValueError` for an unknown kind.
- `sanitize` puts one space before any body line that would parse as a header. Nothing is cut.
- `is_same_day`, `format_clock` and `format_cursor` read time in the application's zone. `parse_cursor` returns epoch seconds; a cursor with no offset is local time.

## The ledger and the queue
- `Ledger` holds one persona's `inbox.json`: the acknowledged notification ids, newest last, capped at 500, and the answers and direct-message cursors. See [[uhw-kernel-inbox-queue]].
- `acknowledge` appends ids and moves the cursors forward, never back, then saves atomically. `save` writes the file whole, through `write_whole_file` of [[uhw-kernel-rendered-places]].
- `load` reads the file, or rebuilds the ledger from the session log. `seed_dm_cursor` sets the direct-message cursor to now on a first run, so old items are not surfaced.
- `has_seen` says whether an id was acknowledged.
