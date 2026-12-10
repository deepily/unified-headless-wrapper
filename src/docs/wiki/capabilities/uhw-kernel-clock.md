---
capability: uhw-kernel-clock
pin_algorithm: py3.10.xb57c13
pins:
  - unified-headless-wrapper-builder:uhw_kernel.kernel_clock.get_zone@44c89ca838
  - unified-headless-wrapper-builder:uhw_kernel.kernel_clock.get_now@ef6fe88f9f
  - unified-headless-wrapper-builder:uhw_kernel.kernel_clock.read_seconds@7d9644d89d
  - unified-headless-wrapper-builder:uhw_kernel.kernel_clock.read_moment@b80369673e
  - unified-headless-wrapper-builder:uhw_kernel.kernel_clock.format_time@a195272866
  - unified-headless-wrapper-builder:uhw_kernel.kernel_clock.format_precise_time@41baa1a378
  - unified-headless-wrapper-builder:uhw_kernel.kernel_clock.find_stray_clock_reads@d5b510adb4
---
# Kernel clock

`uhw_kernel.kernel_clock` is the one place the kernel reads, writes and shows time. It uses the `app timezone` setting and never the host's zone or UTC.

- `get_zone` returns the application's `ZoneInfo`. It raises `KernelError` `internal_error` when the setting is absent, blank or no zone.
- `get_now` returns the present time, or a given instant, as a datetime in that zone.
- `read_seconds` reads an ISO 8601 time into epoch seconds. A time with no offset is local time in the zone; a `Z` is its instant.
- `read_moment` is the same read, returned as a datetime in the zone. Both raise `ValueError` for a text that is no time.
- `format_time` writes an instant as local time with its offset, to the second. `format_precise_time` writes it to the microsecond.
- `find_stray_clock_reads` returns the line number and line of each place in a kernel file that reads the host's clock or zone. It also finds a written time read by hand. It also finds any explicit UTC.
