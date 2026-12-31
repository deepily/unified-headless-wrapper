---
capability: uhw-kernel-lupin-link
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.lupin_root.read_lupin_root@07340e8a9c
  - unified-headless-wrapper-builder:uhw_kernel.lupin_root.read_launch_words@f72f5763fe
  - unified-headless-wrapper-builder:uhw_kernel.lupin_root.get_settings_block@602fe17b54
  - unified-headless-wrapper-builder:uhw_kernel.lupin_root.build_launch_refusal_text@5508f52324
  - unified-headless-wrapper-builder:uhw_kernel.lupin_connection.LupinConnection@818536eac0
  - unified-headless-wrapper-builder:uhw_kernel.lupin_connection.read_key_file_path@1636d93f74
  - unified-headless-wrapper-builder:uhw_kernel.lupin_connection.load_lupin_connection@31c2ef2b76
  - unified-headless-wrapper-builder:uhw_kernel.lupin_connection.read_lupin_key@1232e53e5f
  - unified-headless-wrapper-builder:uhw_kernel.lupin_connection.read_start_request_timeout@aaaeb735aa
  - unified-headless-wrapper-builder:uhw_kernel.lupin_client.LupinUnreachable@92d7d3673e
  - unified-headless-wrapper-builder:uhw_kernel.lupin_client.LupinRefused@71f491e4db
  - unified-headless-wrapper-builder:uhw_kernel.lupin_client.read_approver_accounts@2c74375e80
  - unified-headless-wrapper-builder:uhw_kernel.lupin_client.build_status_sentence@9da4019a9f
  - unified-headless-wrapper-builder:uhw_kernel.lupin_sender.send_request@ef97356ee0
  - unified-headless-wrapper-builder:uhw_kernel.lupin_sender.send_request_in_thread@d01eaf558d
  - unified-headless-wrapper-builder:uhw_kernel.lupin_sender.read_error_reply@a778c57d58
  - unified-headless-wrapper-builder:uhw_kernel.lupin_sender.read_json_reply@ac32946b5b
  - unified-headless-wrapper-builder:uhw_kernel.lupin_compat.build_ack_entry@a8a00d542a
  - unified-headless-wrapper-builder:uhw_kernel.lupin_compat.write_broadcast_ack@7f063b50e2
---
# Reaching Lupin

These modules reach Lupin over HTTP, WebSocket and its commons files, and import nothing from lupin. The WebSocket listener is on [[uhw-kernel-lupin-listener]].

- `build_ack_entry` builds the `broadcast-acks` entry of one broadcast, in the file form of Lupin's commons store. The status is `completed` or `deferred`. It carries the persona's icon and colour as given, None included. A body over 200 characters is cut to 197 and ends with `...`.
- `write_broadcast_ack` appends that entry to `<lupin root>/io/commons/broadcast-acks.md` under an exclusive file lock. An icon or colour of None is written as Lupin's own default. An empty file first gets the topic's frontmatter.
- `read_lupin_root` reads and checks the lupin checkout path from the environment. `read_launch_words` reads the three required launch words.
- `get_settings_block` decodes the settings block name from the launch words. `build_launch_refusal_text` words a refused launch for the operator.
- `LupinConnection` is the server address and the path of the key file. `load_lupin_connection` builds it from the kernel settings, the path through `read_key_file_path`.
- `read_key_file_path` returns `kernel lupin key file` with `~` expanded. It opens no file and raises `ConfigurationError` for a missing, blank or relative path.
- `read_lupin_key` reads the key and never logs it. `read_start_request_timeout` reads the start timeout, a whole number from 1 to 60.
- `read_approver_accounts` fetches the approver accounts with one GET. `build_status_sentence` words a non-200 answer.
- `LupinUnreachable` fails the start with exit code 1, and the unit retries it. `LupinRefused` refuses it with exit code 78, never retried.
- `send_request` sends one request and returns the status and parsed JSON reply. `send_request_in_thread` does so off the event loop.
- `read_error_reply` and `read_json_reply` read an answer body. Each returns None when the body cannot be read as JSON.
