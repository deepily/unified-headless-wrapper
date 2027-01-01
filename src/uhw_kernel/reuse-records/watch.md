# Reuse records of the older functions of `watch`

Reviewer: Tiffany. Head read: `15ae6d7`. Rulings rest on the source; no capability page was read.

## `watch.cut_clock`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.watch.cut_clock :: rs-0f0e5b8c00 :: unified-headless-wrapper-builder:uhw_kernel.watch.render :: RELATED :: Prints it.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.watch.cut_clock :: rs-0f0e5b8c00 :: unified-headless-wrapper-builder:uhw_kernel.kernel_clock.format_time :: UNRELATED :: Formats and parsers of other time forms.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.watch.cut_clock :: rs-0f0e5b8c00 :: unified-headless-wrapper-builder:uhw_kernel.inbox.format_clock :: UNRELATED :: Formats and parsers of other time forms.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.watch.cut_clock :: rs-0f0e5b8c00 :: unified-headless-wrapper-builder:uhw_kernel.kernel_clock.read_moment :: UNRELATED :: Formats and parsers of other time forms.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.watch.cut_clock :: rs-0f0e5b8c00 :: unified-headless-wrapper-builder:uhw_kernel.quota_keeper.QuotaKeeper.get_moment :: UNRELATED :: Formats and parsers of other time forms.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.watch.cut_clock :: rs-0f0e5b8c00 :: unified-headless-wrapper-builder:uhw_kernel.kernel_clock.format_precise_time :: UNRELATED :: Formats and parsers of other time forms.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.watch.cut_clock :: rs-0f0e5b8c00 :: unified-headless-wrapper-builder:uhw_kernel.inbox.format_cursor :: UNRELATED :: Formats and parsers of other time forms.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.watch.cut_clock :: rs-0f0e5b8c00 :: unified-headless-wrapper-builder:uhw_kernel.restart_guard.parse_instant :: UNRELATED :: Formats and parsers of other time forms.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.watch.cut_clock :: rs-0f0e5b8c00 :: unified-headless-wrapper-builder:uhw_kernel.inbox.parse_cursor :: UNRELATED :: Formats and parsers of other time forms.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.watch.cut_clock :: rs-0f0e5b8c00 :: unified-headless-wrapper-builder:uhw_kernel.kernel_clock.read_seconds :: UNRELATED :: Formats and parsers of other time forms.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.watch.cut_clock :: rs-0f0e5b8c00 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_application_time :: UNRELATED :: Formats and parsers of other time forms.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.watch.cut_clock :: rs-0f0e5b8c00 :: unified-headless-wrapper-builder:uhw_kernel.launch.build_spawn_environment :: UNRELATED :: Formats and parsers of other time forms.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.watch.cut_clock :: rs-0f0e5b8c00 :: unified-headless-wrapper-builder:uhw_kernel.__main__.run_start_checks :: UNRELATED :: Formats and parsers of other time forms.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.watch.cut_clock :: rs-0f0e5b8c00 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_request :: UNRELATED :: Formats and parsers of other time forms.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.watch.cut_clock :: rs-0f0e5b8c00 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.main :: UNRELATED :: Formats and parsers of other time forms.
RULING unified-headless-wrapper-builder:uhw_kernel.watch.cut_clock :: DISTINCT It cuts the clock from a logged timestamp as written, marking universal time. :: reuse-receipt: ae5c780f448e388c :: search: rs-0f0e5b8c00
REUSE-OUTCOME ae5c780f448e388c :: rs-0f0e5b8c00 :: WROTE_NEW the clock of a watched log line :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```
