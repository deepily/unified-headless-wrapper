---
capability: uhw-kernel-watch
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.watch.cut_clock@4f49bdab1e
  - unified-headless-wrapper-builder:uhw_kernel.watch.UnixConnection@a5051d5f36
  - unified-headless-wrapper-builder:uhw_kernel.watch.UnixConnection.__init__@1db5235383
  - unified-headless-wrapper-builder:uhw_kernel.watch.UnixConnection.connect@998b696342
  - unified-headless-wrapper-builder:uhw_kernel.watch.get_log_directory@20535f12d8
  - unified-headless-wrapper-builder:uhw_kernel.watch.read_records@f077a1a81f
  - unified-headless-wrapper-builder:uhw_kernel.watch.render@7437759b8a
  - unified-headless-wrapper-builder:uhw_kernel.watch.watch@f49c7cf9d3
  - unified-headless-wrapper-builder:uhw_kernel.watch.main@813dff526e
---
# Watching a persona's log

`uhw_kernel.watch` is the read-only tail behind `lupin persona watch`. It needs no credential.

- `cut_clock` cuts the clock a row shows from a line's timestamp, without converting it.
- `UnixConnection` is an HTTP connection over a Unix socket.
- `UnixConnection.__init__` takes the socket's path.
- `UnixConnection.connect` opens the socket.
- `get_log_directory` asks the kernel for a persona's log folder.
- `read_records` yields every record and follows new segments.
- `render` returns one display row.
- `watch` prints a log in the `conversation`, `work` or `everything` view.
- `main` takes the persona id and view.
