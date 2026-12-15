---
capability: uhw-kernel-clock
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.kernel_clock.get_zone@e724e62ff3
  - unified-headless-wrapper-builder:uhw_kernel.kernel_clock.get_now@5081082263
  - unified-headless-wrapper-builder:uhw_kernel.kernel_clock.read_seconds@2ce746d138
  - unified-headless-wrapper-builder:uhw_kernel.kernel_clock.read_moment@4e3b90d483
  - unified-headless-wrapper-builder:uhw_kernel.kernel_clock.format_time@c7e4464793
  - unified-headless-wrapper-builder:uhw_kernel.kernel_clock.format_precise_time@294e198c6a
  - unified-headless-wrapper-builder:uhw_kernel.kernel_clock.get_import_targets@17e9131cdc
  - unified-headless-wrapper-builder:uhw_kernel.kernel_clock.get_dotted_names@9200a0b1c6
  - unified-headless-wrapper-builder:uhw_kernel.kernel_clock.get_last_parts@016a61bae0
  - unified-headless-wrapper-builder:uhw_kernel.kernel_clock.is_stray_call@838b25039d
  - unified-headless-wrapper-builder:uhw_kernel.kernel_clock.is_stray_text@2cb0011608
  - unified-headless-wrapper-builder:uhw_kernel.kernel_clock.is_stray_node@a8c4634add
  - unified-headless-wrapper-builder:uhw_kernel.kernel_clock.find_stray_clock_reads@13f950b096
---
# Kernel clock

`uhw_kernel.kernel_clock` is the one place the kernel reads, writes and shows time. It uses the `app timezone` setting and never the host's zone or UTC.

- `get_zone` returns the application's `ZoneInfo`. It raises `KernelError` `internal_error` when the setting is absent, blank or no zone.
- `get_now` returns the present time, or a given instant, as a datetime in that zone.
- `read_seconds` reads an ISO 8601 time into epoch seconds. A time with no offset is local time in the zone; a `Z` is its instant.
- `read_moment` is the same read, returned as a datetime in the zone. Both raise `ValueError` for a text that is no time.
- `format_time` writes an instant as local time with its offset, to the second. `format_precise_time` writes it to the microsecond.
- `find_stray_clock_reads` returns the line number and line of each place in a kernel file that reads the host's clock or zone. It also finds a written time read by hand. It also finds any explicit UTC.

The stray-read check reads the parsed tree, so a comment or docstring that names a call is no read.

- `get_import_targets` maps each imported name to what it stands for.
- `get_dotted_names` resolves a chain of names through the imports.
- `get_last_parts` cuts dotted names to their last parts.
- `is_stray_call` says whether a call is a stray clock read.
- `is_stray_text` says whether a node writes UTC as text.
- `is_stray_node` says whether any node is a stray read.
