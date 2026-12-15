---
capability: uhw-kernel-lupin-listener
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.lupin_listener.build_socket_address@fce6c68fbe
  - unified-headless-wrapper-builder:uhw_kernel.lupin_listener.BaseWebSocketListener@9d19507b35
  - unified-headless-wrapper-builder:uhw_kernel.lupin_listener.BaseWebSocketListener.__init__@f03b6c1d6e
  - unified-headless-wrapper-builder:uhw_kernel.lupin_listener.BaseWebSocketListener.is_connected@675f940415
  - unified-headless-wrapper-builder:uhw_kernel.lupin_listener.BaseWebSocketListener.authorization@885bbd3f61
  - unified-headless-wrapper-builder:uhw_kernel.lupin_listener.BaseWebSocketListener.run@eb4bbcf4ee
  - unified-headless-wrapper-builder:uhw_kernel.lupin_listener.BaseWebSocketListener.stop@a0301b624a
---
# Lupin WebSocket listener

`uhw_kernel.lupin_listener` is the base WebSocket client under each persona socket. See [[uhw-kernel-persona-socket]] and [[uhw-kernel-lupin-link]].

- `build_socket_address` builds the WebSocket address of a listener's queue from the Lupin address and a session name.
- `BaseWebSocketListener` signs in, subscribes to events and sends each one to its callback.
- `run` connects, signs in and receives. It reconnects with exponential backoff, without a limit on attempts, and returns when `stop` is called.
- `stop` ends the listener and closes an open connection.
- `is_connected` says whether the socket is connected and signed in. `authorization` returns the last bearer token, or None before the first sign-in.
