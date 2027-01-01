# Reuse records of the older functions of `session_log`

Reviewer: Tiffany. Head read: `15ae6d7`. Rulings rest on the source; no capability page was read.

## `session_log.list_segment_paths`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session_log.list_segment_paths :: rs-b1448cd873 :: unified-headless-wrapper-builder:uhw_kernel.session_log.SessionLog.list_segments :: RELATED :: The writer's method that calls it.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session_log.list_segment_paths :: rs-b1448cd873 :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.list_folder_files :: RELATED :: Walk the same folders for the sweep and for reading.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session_log.list_segment_paths :: rs-b1448cd873 :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_sweep :: UNRELATED :: Record reading and service work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session_log.list_segment_paths :: rs-b1448cd873 :: unified-headless-wrapper-builder:uhw_kernel.watch.read_records :: UNRELATED :: Record reading and service work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session_log.list_segment_paths :: rs-b1448cd873 :: unified-headless-wrapper-builder:uhw_kernel.log.segment_reader.read_records_newest_first :: RELATED :: Walk the same folders for the sweep and for reading.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.session_log.list_segment_paths :: rs-b1448cd873 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.find_previous_run_records :: UNRELATED :: Record reading and service work.
RULING unified-headless-wrapper-builder:uhw_kernel.session_log.list_segment_paths :: DISTINCT It is the one listing of a log directory's segments, oldest first. :: reuse-receipt: 407332014d0a99cc :: search: rs-b1448cd873
REUSE-OUTCOME 407332014d0a99cc :: rs-b1448cd873 :: WROTE_NEW the sorted list of log segments :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```
