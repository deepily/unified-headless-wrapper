---
capability: uhw-kernel-lupin-link
pin_algorithm: py3.10.xb57c13
pins:
  - unified-headless-wrapper-builder:uhw_kernel.lupin_root.read_lupin_root@00c2b8e64e
  - unified-headless-wrapper-builder:uhw_kernel.lupin_root.read_launch_words@6b1059ae02
  - unified-headless-wrapper-builder:uhw_kernel.lupin_root.get_settings_block@03e91d0e49
  - unified-headless-wrapper-builder:uhw_kernel.lupin_root.build_launch_refusal_text@c4d5e0421e
  - unified-headless-wrapper-builder:uhw_kernel.lupin_connection.LupinConnection@b95d3c46b1
  - unified-headless-wrapper-builder:uhw_kernel.lupin_connection.load_lupin_connection@043178a1be
  - unified-headless-wrapper-builder:uhw_kernel.lupin_connection.read_lupin_key@c2f42052cb
  - unified-headless-wrapper-builder:uhw_kernel.lupin_connection.read_start_request_timeout@2c521868e9
  - unified-headless-wrapper-builder:uhw_kernel.lupin_client.LupinUnreachable@e77c060f63
  - unified-headless-wrapper-builder:uhw_kernel.lupin_client.LupinRefused@e02e2cf33b
  - unified-headless-wrapper-builder:uhw_kernel.lupin_client.read_approver_accounts@3dff271bfd
  - unified-headless-wrapper-builder:uhw_kernel.lupin_client.build_status_sentence@0c7c46c368
  - unified-headless-wrapper-builder:uhw_kernel.lupin_sender.send_request@b07763706b
  - unified-headless-wrapper-builder:uhw_kernel.lupin_sender.send_request_in_thread@80180881cb
  - unified-headless-wrapper-builder:uhw_kernel.lupin_sender.read_error_reply@edddf85d97
  - unified-headless-wrapper-builder:uhw_kernel.lupin_sender.read_json_reply@5944a653c1
---
# Reaching Lupin

These modules reach Lupin over HTTP and WebSocket and import nothing from lupin. The WebSocket listener is on [[uhw-kernel-lupin-listener]].

- `read_lupin_root` reads and checks the lupin checkout path from the environment. `read_launch_words` reads the three required launch words.
- `get_settings_block` decodes the settings block name from the launch words. `build_launch_refusal_text` words a refused launch for the operator.
- `LupinConnection` is the server address and the path of the key file. `load_lupin_connection` builds it from the kernel settings.
- `read_lupin_key` reads the key and never logs it. `read_start_request_timeout` reads the start timeout, a whole number from 1 to 60.
- `read_approver_accounts` fetches the approver accounts with one GET. `build_status_sentence` words a non-200 answer.
- `LupinUnreachable` fails the start with exit code 1, and the unit retries it. `LupinRefused` refuses it with exit code 78, never retried.
- `send_request` sends one request and returns the status and parsed JSON reply. `send_request_in_thread` does so off the event loop.
- `read_error_reply` and `read_json_reply` read an answer body. Each returns None when the body cannot be read as JSON.
