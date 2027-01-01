# Reuse records of the older functions of `job_table`

Reviewer: Rachel. Head read: `15ae6d7`. Rulings rest on the source; no capability page was read.

## `job_table.JobTable.__init__`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.__init__ :: rs-0c69d1f05e :: unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable :: RELATED :: the class and its builder
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.__init__ :: rs-0c69d1f05e :: unified-headless-wrapper-builder:uhw_kernel.session.Session.get_now :: UNRELATED :: does not set up a job table
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.__init__ :: rs-0c69d1f05e :: unified-headless-wrapper-builder:uhw_kernel.kernel_clock.get_now :: RELATED :: the application clock it uses by default
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.__init__ :: rs-0c69d1f05e :: unified-headless-wrapper-builder:uhw_kernel.job_table.build_job_table :: RELATED :: the class and its builder
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.__init__ :: rs-0c69d1f05e :: unified-headless-wrapper-builder:uhw_kernel.jobs.Scheduler :: UNRELATED :: does not set up a job table
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.__init__ :: rs-0c69d1f05e :: unified-headless-wrapper-builder:uhw_kernel.kernel_clock.get_zone :: UNRELATED :: does not set up a job table
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.__init__ :: rs-0c69d1f05e :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_zone :: UNRELATED :: does not set up a job table
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.__init__ :: rs-0c69d1f05e :: unified-headless-wrapper-builder:uhw_kernel.persona_host._Clock.time :: UNRELATED :: does not set up a job table
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.__init__ :: rs-0c69d1f05e :: unified-headless-wrapper-builder:uhw_kernel.quota_keeper.QuotaKeeper.get_moment :: UNRELATED :: does not set up a job table
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.__init__ :: rs-0c69d1f05e :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_application_time :: UNRELATED :: does not set up a job table
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.__init__ :: rs-0c69d1f05e :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not set up a job table
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.__init__ :: rs-0c69d1f05e :: unified-headless-wrapper-builder:uhw_kernel.control_api.create_application :: UNRELATED :: does not set up a job table
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.__init__ :: rs-0c69d1f05e :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.__init__ :: UNRELATED :: does not set up a job table
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.__init__ :: rs-0c69d1f05e :: unified-headless-wrapper-builder:uhw_kernel.session.SessionCollaborators :: UNRELATED :: does not set up a job table
SEARCHED unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.__init__ :: rs-0c69d1f05e :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.main :: UNRELATED :: does not set up a job table
RULING unified-headless-wrapper-builder:uhw_kernel.job_table.JobTable.__init__ :: DISTINCT it sets up the job table's scheduler, zone, previews, thread runner and clock :: reuse-receipt: 829084d04216ecdf :: search: rs-0c69d1f05e
REUSE-OUTCOME 829084d04216ecdf :: rs-0c69d1f05e :: WROTE_NEW holds the collaborators and an empty forced set :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```
