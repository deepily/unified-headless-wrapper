---
capability: uhw-kernel-kept-lines
pin_algorithm: py3.10.xb57c13
pins:
  - unified-headless-wrapper-builder:uhw_kernel.kept_lines.find_state_folder@4272da4aec
  - unified-headless-wrapper-builder:uhw_kernel.kept_lines.build_record@b179d1bd3a
  - unified-headless-wrapper-builder:uhw_kernel.kept_lines.collect_kept_lines@b87b9a59f6
  - unified-headless-wrapper-builder:uhw_kernel.kept_lines.build_records@db350f702b
  - unified-headless-wrapper-builder:uhw_kernel.kept_lines.delete_files@2c3be51b79
  - unified-headless-wrapper-builder:uhw_kernel.kept_lines.read_kept_lines_at_start@024fb505cf
  - unified-headless-wrapper-builder:uhw_kernel.kept_lines.collect_records_at_start@0e6bdb2a6f
---
# Kept lines at the kernel's start

`uhw_kernel.kept_lines` turns the lines a persona's shim kept while the kernel was unreachable into `gate.unreachable` records in the kernel's log.

- `find_state_folder` returns the folder where a persona's shim keeps lines. The folder may not exist.
- `collect_kept_lines` reads the kept lines of the folders of open rows and deletes nothing. A closed row's folder is not read.
- It first reads each claimed file `gate-unreachable.jsonl.*`, whatever process left it. It then renames the kept file to a claimed file of its own and reads that. A line the shim keeps meanwhile goes to a fresh file.
- `build_record` builds `gate.unreachable` with the persona id, the decision, the wait in milliseconds and the time decided. A missing or unreadable field gives None, so no record is lost.
- `collect_records_at_start` reads the kept lines of every open row for the start and deletes nothing. It returns the records to write and the entries whose files to delete.
- `delete_files` deletes the files of those entries once their records are written. A file already gone is no error.
- `build_records` builds one record for each line, in the order read.
- `read_kept_lines_at_start` writes a record for each kept line of the open rows, then deletes the files. It returns the number of records written. Every record is written before any file is deleted.
- A duplicate after a crash is accepted; a lost line is not.
