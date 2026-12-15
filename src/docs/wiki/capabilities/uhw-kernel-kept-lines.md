---
capability: uhw-kernel-kept-lines
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.kept_lines.build_record@fff0545aff
  - unified-headless-wrapper-builder:uhw_kernel.kept_lines.collect_kept_lines@8adc26987e
  - unified-headless-wrapper-builder:uhw_kernel.kept_lines.build_records@74591bef13
  - unified-headless-wrapper-builder:uhw_kernel.kept_lines.delete_files@6d8878634b
  - unified-headless-wrapper-builder:uhw_kernel.kept_lines.collect_records_at_start@19e071e314
---
# Kept lines at the kernel's start

`uhw_kernel.kept_lines` turns the lines a persona's shim kept while the kernel was unreachable into `gate.unreachable` records in the kernel's log.

- The folder where a persona's shim keeps lines is formed by the shim's `build_state_folder`. It may not exist.
- `collect_kept_lines` reads the kept lines of the folders of open rows and deletes nothing. A closed row's folder is not read.
- It first reads each claimed file `gate-unreachable.jsonl.*`, whatever process left it. It then renames the kept file to a claimed file of its own and reads that. A line the shim keeps meanwhile goes to a fresh file.
- `build_record` builds `gate.unreachable` with the persona id, the decision, the wait in milliseconds and the time decided. A missing or unreadable field gives None, so no record is lost.
- `collect_records_at_start` reads the kept lines of every open row for the start and deletes nothing. It returns the records to write and the entries whose files to delete.
- `delete_files` deletes the files of those entries once their records are written. A file already gone is no error.
- `build_records` builds one record for each line, in the order read.
- A duplicate after a crash is accepted; a lost line is not.
