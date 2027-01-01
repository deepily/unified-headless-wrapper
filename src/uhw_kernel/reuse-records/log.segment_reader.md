# Reuse records of the older functions of `log.segment_reader`

Reviewer: Rachel. Head read: `15ae6d7`. Rulings rest on the source; no capability page was read.

## `log.segment_reader.read_records_newest_first`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.segment_reader.read_records_newest_first :: rs-148ab17d78 :: unified-headless-wrapper-builder:uhw_kernel.session_log.list_segment_paths :: RELATED :: list segment paths only
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.segment_reader.read_records_newest_first :: rs-148ab17d78 :: unified-headless-wrapper-builder:uhw_kernel.session_log.SessionLog.list_segments :: RELATED :: list segment paths only
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.segment_reader.read_records_newest_first :: rs-148ab17d78 :: unified-headless-wrapper-builder:uhw_kernel.watch.read_records :: RELATED :: reads forward and follows the log
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.segment_reader.read_records_newest_first :: rs-148ab17d78 :: unified-headless-wrapper-builder:uhw_kernel.vetting_trial.build_run_directory :: UNRELATED :: does not read records newest first
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.segment_reader.read_records_newest_first :: rs-148ab17d78 :: unified-headless-wrapper-builder:uhw_kernel.session_log.read_last_sequence :: RELATED :: reads one number from the segments
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.segment_reader.read_records_newest_first :: rs-148ab17d78 :: unified-headless-wrapper-builder:uhw_kernel.worktree.run_git :: UNRELATED :: does not read records newest first
RULING unified-headless-wrapper-builder:uhw_kernel.log.segment_reader.read_records_newest_first :: DISTINCT it yields whole records newest first and lazily, dropping a cut last line, which no other reader does :: reuse-receipt: ab372d2ceb05803f :: search: rs-148ab17d78
REUSE-OUTCOME ab372d2ceb05803f :: rs-148ab17d78 :: WROTE_NEW generates parsed objects from the newest segment back :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```
