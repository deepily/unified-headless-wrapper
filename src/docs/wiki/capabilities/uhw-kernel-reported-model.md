---
capability: uhw-kernel-reported-model
pin_algorithm: py3.10.xb57c13
pins:
  - unified-headless-wrapper-builder:uhw_kernel.reported_model.is_placeholder_name@d9d8b2792d
  - unified-headless-wrapper-builder:uhw_kernel.reported_model.is_report@b462945362
  - unified-headless-wrapper-builder:uhw_kernel.reported_model.begin_launch@624daa9992
  - unified-headless-wrapper-builder:uhw_kernel.reported_model.read_report@92c8d575c1
---
# The model name an engine reports

`uhw_kernel.reported_model` holds the first model name an engine reports after a launch.

- `is_placeholder_name` is True for a name wholly in angle brackets.
- `is_report` is True only for the one source where that engine gives its own model name. An unknown engine or source raises ValueError.
- `begin_launch` returns a reading that holds no name.
- `read_report` returns the new reading and a record. The first name gives `session.model_reported`. A later unseen name gives `session.model_changed` and leaves the held name. A blank, placeholder or repeated name gives no record.
