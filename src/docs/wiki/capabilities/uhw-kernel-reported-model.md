---
capability: uhw-kernel-reported-model
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.reported_model.is_placeholder_name@88c8017d14
  - unified-headless-wrapper-builder:uhw_kernel.reported_model.is_report@d789cff80f
  - unified-headless-wrapper-builder:uhw_kernel.reported_model.begin_launch@d8f0967278
  - unified-headless-wrapper-builder:uhw_kernel.reported_model.read_report@a050352e1a
  - unified-headless-wrapper-builder:uhw_kernel.reported_model.compare_with_request@26f85e5f84
---
# The model name an engine reports

`uhw_kernel.reported_model` holds the first model name an engine reports after a launch.

- `is_placeholder_name` is True for a name wholly in angle brackets.
- `is_report` is True only for the one source where that engine gives its own model name. An unknown engine or source raises ValueError.
- `begin_launch` returns a reading that holds no name.
- `read_report` returns the new reading and a record. The first name gives `session.model_reported`. A later unseen name gives `session.model_changed` and leaves the held name. A blank, placeholder or repeated name gives no record.
- `compare_with_request` compares the model a launch asked for with the reported one after normalizing both. It returns None when they match, `( asked, None )` when the engine reported no usable name, and `( asked, reported )` when they differ.
