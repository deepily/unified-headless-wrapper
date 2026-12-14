---
capability: uhw-kernel-watch
pin_algorithm: py3.10.xb57c13
pins:
  - unified-headless-wrapper-builder:uhw_kernel.watch.cut_clock@b678a5a191
  - unified-headless-wrapper-builder:uhw_kernel.watch.UnixConnection@6b058c0246
  - unified-headless-wrapper-builder:uhw_kernel.watch.UnixConnection.__init__@92a3da532f
  - unified-headless-wrapper-builder:uhw_kernel.watch.UnixConnection.connect@c4d8d932a2
  - unified-headless-wrapper-builder:uhw_kernel.watch.get_log_directory@3ecf4c0d82
  - unified-headless-wrapper-builder:uhw_kernel.watch.read_records@9497d757c1
  - unified-headless-wrapper-builder:uhw_kernel.watch.render@91e802d123
  - unified-headless-wrapper-builder:uhw_kernel.watch.watch@6c1ec96451
  - unified-headless-wrapper-builder:uhw_kernel.watch.main@266c975d34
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
