# Reuse records of the older functions of `archive_sweep`

Reviewer: Rachel. Head read: `15ae6d7`. Rulings rest on the source; no capability page was read.

## `archive_sweep.build_archive_sweep_action`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.archive_sweep.build_archive_sweep_action :: rs-f599eb07ec :: unified-headless-wrapper-builder:uhw_kernel.archive_sweep.sweep_archive :: RELATED :: the sweep the action calls
SEARCHED unified-headless-wrapper-builder:uhw_kernel.archive_sweep.build_archive_sweep_action :: rs-f599eb07ec :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_kernel_job_actions :: RELATED :: puts this action among the kernel's job actions
SEARCHED unified-headless-wrapper-builder:uhw_kernel.archive_sweep.build_archive_sweep_action :: rs-f599eb07ec :: unified-headless-wrapper-builder:uhw_kernel.archive_sweep.get_archive_directory :: RELATED :: gives the folder argument
SEARCHED unified-headless-wrapper-builder:uhw_kernel.archive_sweep.build_archive_sweep_action :: rs-f599eb07ec :: unified-headless-wrapper-builder:uhw_kernel.job_table.build_job_table :: RELATED :: the table that takes the action
SEARCHED unified-headless-wrapper-builder:uhw_kernel.archive_sweep.build_archive_sweep_action :: rs-f599eb07ec :: unified-headless-wrapper-builder:uhw_kernel.archive_sweep.classify_archive :: UNRELATED :: does not build the archive sweep's action
SEARCHED unified-headless-wrapper-builder:uhw_kernel.archive_sweep.build_archive_sweep_action :: rs-f599eb07ec :: unified-headless-wrapper-builder:uhw_kernel.session.Session.get_now :: UNRELATED :: does not build the archive sweep's action
SEARCHED unified-headless-wrapper-builder:uhw_kernel.archive_sweep.build_archive_sweep_action :: rs-f599eb07ec :: unified-headless-wrapper-builder:uhw_kernel.jobs.Job :: UNRELATED :: does not build the archive sweep's action
SEARCHED unified-headless-wrapper-builder:uhw_kernel.archive_sweep.build_archive_sweep_action :: rs-f599eb07ec :: unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler :: UNRELATED :: does not build the archive sweep's action
SEARCHED unified-headless-wrapper-builder:uhw_kernel.archive_sweep.build_archive_sweep_action :: rs-f599eb07ec :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_whole_folder :: RELATED :: the log sweep's own actions, over other folders
SEARCHED unified-headless-wrapper-builder:uhw_kernel.archive_sweep.build_archive_sweep_action :: rs-f599eb07ec :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.apply_sweep :: RELATED :: the log sweep's own actions, over other folders
SEARCHED unified-headless-wrapper-builder:uhw_kernel.archive_sweep.build_archive_sweep_action :: rs-f599eb07ec :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.__init__ :: UNRELATED :: does not build the archive sweep's action
SEARCHED unified-headless-wrapper-builder:uhw_kernel.archive_sweep.build_archive_sweep_action :: rs-f599eb07ec :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_persona_folder :: RELATED :: the log sweep's own actions, over other folders
SEARCHED unified-headless-wrapper-builder:uhw_kernel.archive_sweep.build_archive_sweep_action :: rs-f599eb07ec :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_segments :: RELATED :: the log sweep's own actions, over other folders
RULING unified-headless-wrapper-builder:uhw_kernel.archive_sweep.build_archive_sweep_action :: DISTINCT it binds the archive folder and retention into the action the job table takes, and no other function builds the archive.sweep action :: reuse-receipt: 260497a1782c2b2b :: search: rs-f599eb07ec
REUSE-OUTCOME 260497a1782c2b2b :: rs-f599eb07ec :: WROTE_NEW returns a callable of now that runs sweep_archive :: 9da055ed-3038-441d-875a-019d134a56eb#older-functions
```

## `archive_sweep.classify_archive`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.archive_sweep.classify_archive :: rs-3a426644be :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.list_folder_files :: RELATED :: helpers and the row type it calls from the log sweep
SEARCHED unified-headless-wrapper-builder:uhw_kernel.archive_sweep.classify_archive :: rs-3a426644be :: unified-headless-wrapper-builder:uhw_kernel.job_table.build_log_sweep_actions :: UNRELATED :: does not classify archive files
SEARCHED unified-headless-wrapper-builder:uhw_kernel.archive_sweep.classify_archive :: rs-3a426644be :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.read_file_facts :: UNRELATED :: does not classify archive files
SEARCHED unified-headless-wrapper-builder:uhw_kernel.archive_sweep.classify_archive :: rs-3a426644be :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.is_past_retention :: RELATED :: helpers and the row type it calls from the log sweep
SEARCHED unified-headless-wrapper-builder:uhw_kernel.archive_sweep.classify_archive :: rs-3a426644be :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.get_age_minutes :: RELATED :: helpers and the row type it calls from the log sweep
SEARCHED unified-headless-wrapper-builder:uhw_kernel.archive_sweep.classify_archive :: rs-3a426644be :: unified-headless-wrapper-builder:uhw_kernel.archive_sweep.sweep_archive :: RELATED :: the caller, which deletes what this lists
SEARCHED unified-headless-wrapper-builder:uhw_kernel.archive_sweep.classify_archive :: rs-3a426644be :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_sweep :: RELATED :: classify log folders and segments by other rules, not the archive's names
SEARCHED unified-headless-wrapper-builder:uhw_kernel.archive_sweep.classify_archive :: rs-3a426644be :: unified-headless-wrapper-builder:uhw_kernel.cli.sweep_logs :: UNRELATED :: does not classify archive files
SEARCHED unified-headless-wrapper-builder:uhw_kernel.archive_sweep.classify_archive :: rs-3a426644be :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.SweptFile :: RELATED :: helpers and the row type it calls from the log sweep
SEARCHED unified-headless-wrapper-builder:uhw_kernel.archive_sweep.classify_archive :: rs-3a426644be :: unified-headless-wrapper-builder:uhw_kernel.rendered_places.read_entry :: UNRELATED :: does not classify archive files
SEARCHED unified-headless-wrapper-builder:uhw_kernel.archive_sweep.classify_archive :: rs-3a426644be :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_persona_folder :: RELATED :: classify log folders and segments by other rules, not the archive's names
SEARCHED unified-headless-wrapper-builder:uhw_kernel.archive_sweep.classify_archive :: rs-3a426644be :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_segments :: RELATED :: classify log folders and segments by other rules, not the archive's names
SEARCHED unified-headless-wrapper-builder:uhw_kernel.archive_sweep.classify_archive :: rs-3a426644be :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.read_evidence :: UNRELATED :: does not classify archive files
SEARCHED unified-headless-wrapper-builder:uhw_kernel.archive_sweep.classify_archive :: rs-3a426644be :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.run :: UNRELATED :: does not classify archive files
RULING unified-headless-wrapper-builder:uhw_kernel.archive_sweep.classify_archive :: DISTINCT it splits the archive folder's files by name and age, which the log sweep's classifiers do for log folders only :: reuse-receipt: b04961c7af2cff07 :: search: rs-3a426644be
REUSE-OUTCOME b04961c7af2cff07 :: rs-3a426644be :: WROTE_NEW lists expired and kept archive files by the log sweep's own age helpers :: 9da055ed-3038-441d-875a-019d134a56eb#older-functions
```

## `archive_sweep.get_archive_directory`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.archive_sweep.get_archive_directory :: rs-95b075a758 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_kernel_job_actions :: RELATED :: callers' side of the archive sweep
SEARCHED unified-headless-wrapper-builder:uhw_kernel.archive_sweep.get_archive_directory :: rs-95b075a758 :: unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.parse_path :: UNRELATED :: does not name the archive folder
SEARCHED unified-headless-wrapper-builder:uhw_kernel.archive_sweep.get_archive_directory :: rs-95b075a758 :: unified-headless-wrapper-builder:uhw_kernel.archive_sweep.classify_archive :: RELATED :: take the folder it names
SEARCHED unified-headless-wrapper-builder:uhw_kernel.archive_sweep.get_archive_directory :: rs-95b075a758 :: unified-headless-wrapper-builder:uhw_kernel.job_table.build_job_table :: UNRELATED :: does not name the archive folder
SEARCHED unified-headless-wrapper-builder:uhw_kernel.archive_sweep.get_archive_directory :: rs-95b075a758 :: unified-headless-wrapper-builder:uhw_kernel.archive_sweep.build_archive_sweep_action :: RELATED :: callers' side of the archive sweep
SEARCHED unified-headless-wrapper-builder:uhw_kernel.archive_sweep.get_archive_directory :: rs-95b075a758 :: unified-headless-wrapper-builder:uhw_kernel.archive_sweep.sweep_archive :: RELATED :: take the folder it names
RULING unified-headless-wrapper-builder:uhw_kernel.archive_sweep.get_archive_directory :: DISTINCT it names the archive folder under a home, and no other function gives that path :: reuse-receipt: 5fbf44fe623aacd7 :: search: rs-95b075a758
REUSE-OUTCOME 5fbf44fe623aacd7 :: rs-95b075a758 :: WROTE_NEW joins home with ARCHIVE_FOLDER :: 9da055ed-3038-441d-875a-019d134a56eb#older-functions
```

## `archive_sweep.is_archive_name`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.archive_sweep.is_archive_name :: rs-ae2b850a92 :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.list_folder_files :: RELATED :: the listing it filters and its caller
SEARCHED unified-headless-wrapper-builder:uhw_kernel.archive_sweep.is_archive_name :: rs-ae2b850a92 :: unified-headless-wrapper-builder:uhw_kernel.rendered_places.read_entry :: UNRELATED :: does not test an archive's name
SEARCHED unified-headless-wrapper-builder:uhw_kernel.archive_sweep.is_archive_name :: rs-ae2b850a92 :: unified-headless-wrapper-builder:uhw_kernel.archive_sweep.classify_archive :: RELATED :: the listing it filters and its caller
SEARCHED unified-headless-wrapper-builder:uhw_kernel.archive_sweep.is_archive_name :: rs-ae2b850a92 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.__init__ :: UNRELATED :: does not test an archive's name
SEARCHED unified-headless-wrapper-builder:uhw_kernel.archive_sweep.is_archive_name :: rs-ae2b850a92 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not test an archive's name
SEARCHED unified-headless-wrapper-builder:uhw_kernel.archive_sweep.is_archive_name :: rs-ae2b850a92 :: unified-headless-wrapper-builder:uhw_kernel.builtin_tools.compare_vetting_reply :: UNRELATED :: does not test an archive's name
SEARCHED unified-headless-wrapper-builder:uhw_kernel.archive_sweep.is_archive_name :: rs-ae2b850a92 :: unified-headless-wrapper-builder:uhw_kernel.manifest.find_role_mismatch :: UNRELATED :: does not test an archive's name
SEARCHED unified-headless-wrapper-builder:uhw_kernel.archive_sweep.is_archive_name :: rs-ae2b850a92 :: unified-headless-wrapper-builder:uhw_kernel.cli.spawn_personas :: UNRELATED :: does not test an archive's name
RULING unified-headless-wrapper-builder:uhw_kernel.archive_sweep.is_archive_name :: DISTINCT it tests a name against the two archive patterns, which no other function does :: reuse-receipt: 1b878b04d0495adb :: search: rs-ae2b850a92
REUSE-OUTCOME 1b878b04d0495adb :: rs-ae2b850a92 :: WROTE_NEW answers True only for an ah4l tarball or manifest with no folder in its name :: 9da055ed-3038-441d-875a-019d134a56eb#older-functions
```

## `archive_sweep.sweep_archive`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.archive_sweep.sweep_archive :: rs-c8e27b4bec :: unified-headless-wrapper-builder:uhw_kernel.archive_sweep.classify_archive :: RELATED :: classifier, wrappers and table of this job
SEARCHED unified-headless-wrapper-builder:uhw_kernel.archive_sweep.sweep_archive :: rs-c8e27b4bec :: unified-headless-wrapper-builder:uhw_kernel.archive_sweep.build_archive_sweep_action :: RELATED :: classifier, wrappers and table of this job
SEARCHED unified-headless-wrapper-builder:uhw_kernel.archive_sweep.sweep_archive :: rs-c8e27b4bec :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_kernel_job_actions :: RELATED :: classifier, wrappers and table of this job
SEARCHED unified-headless-wrapper-builder:uhw_kernel.archive_sweep.sweep_archive :: rs-c8e27b4bec :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.apply_sweep :: RELATED :: the log sweep's deletion, which takes SweptFile rows and writes cleanup records; this one returns a job detail instead
SEARCHED unified-headless-wrapper-builder:uhw_kernel.archive_sweep.sweep_archive :: rs-c8e27b4bec :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.list_folder_files :: RELATED :: log sweep listing and classifying; they delete nothing of the archive
SEARCHED unified-headless-wrapper-builder:uhw_kernel.archive_sweep.sweep_archive :: rs-c8e27b4bec :: unified-headless-wrapper-builder:uhw_kernel.jobs.run_action :: RELATED :: runs it as a job
SEARCHED unified-headless-wrapper-builder:uhw_kernel.archive_sweep.sweep_archive :: rs-c8e27b4bec :: unified-headless-wrapper-builder:uhw_kernel.job_table.build_job_table :: RELATED :: classifier, wrappers and table of this job
SEARCHED unified-headless-wrapper-builder:uhw_kernel.archive_sweep.sweep_archive :: rs-c8e27b4bec :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_sweep :: RELATED :: log sweep listing and classifying; they delete nothing of the archive
SEARCHED unified-headless-wrapper-builder:uhw_kernel.archive_sweep.sweep_archive :: rs-c8e27b4bec :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.is_past_retention :: RELATED :: log sweep listing and classifying; they delete nothing of the archive
SEARCHED unified-headless-wrapper-builder:uhw_kernel.archive_sweep.sweep_archive :: rs-c8e27b4bec :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_whole_folder :: RELATED :: log sweep listing and classifying; they delete nothing of the archive
SEARCHED unified-headless-wrapper-builder:uhw_kernel.archive_sweep.sweep_archive :: rs-c8e27b4bec :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_persona_folder :: RELATED :: log sweep listing and classifying; they delete nothing of the archive
SEARCHED unified-headless-wrapper-builder:uhw_kernel.archive_sweep.sweep_archive :: rs-c8e27b4bec :: unified-headless-wrapper-builder:uhw_kernel.log.sweep.classify_segments :: RELATED :: log sweep listing and classifying; they delete nothing of the archive
SEARCHED unified-headless-wrapper-builder:uhw_kernel.archive_sweep.sweep_archive :: rs-c8e27b4bec :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.read_evidence :: UNRELATED :: does not delete archive files
RULING unified-headless-wrapper-builder:uhw_kernel.archive_sweep.sweep_archive :: DISTINCT it unlinks the archive's expired files and reports failures, while the log sweep's apply_sweep removes log files and folders with its own records :: reuse-receipt: 9b18ace42a7eedb2 :: search: rs-c8e27b4bec
REUSE-OUTCOME 9b18ace42a7eedb2 :: rs-c8e27b4bec :: WROTE_NEW deletes what classify_archive marks expired and returns deleted, kept and failed :: 9da055ed-3038-441d-875a-019d134a56eb#older-functions
```
