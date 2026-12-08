# Capability index

One line per capability: `[[slug]]`, what it covers, the packages it spans.

- [[uhw-kernel]]: the single-persona Lupin kernel, from admission and launch to the persona's session, inbox and replies. `uhw_kernel`
- [[uhw-kernel-config-manager]]: the copied ConfigurationManager and its `cosa.utils.util` stand-ins. `uhw_kernel.config`
- [[uhw-kernel-config-admission-reread]]: admission settings, the file-change reader and the refusal text. `uhw_kernel.config`
- [[uhw-kernel-config-tables]]: context and memory tables. `uhw_kernel.config`
- [[uhw-kernel-config-quota]]: quota settings. `uhw_kernel.config`
- [[uhw-kernel-config-kernel-settings]]: required kernel settings. `uhw_kernel.config`
- [[uhw-kernel-config-account-settings]]: engine account settings. `uhw_kernel.config`
- [[uhw-kernel-capacity]]: host memory budget, admission capacity check, memory lines, pressure, cgroup scopes and OOM-kill reports. `uhw_kernel.capacity`
- [[uhw-kernel-builtin-tools]]: built-in tool list validation, gate shapes, unknown-tool records and vetting-reply comparison. `uhw_kernel.builtin_tools`
- [[uhw-kernel-cards-and-archive]]: notification card posting to Lupin and the archive retention sweep. `uhw_kernel.card_post`, `uhw_kernel.card_poster`, `uhw_kernel.archive_sweep`
- [[uhw-kernel-admission]]: the five admission checks and deferred wakes. `uhw_kernel.admission`
- [[uhw-kernel-control-api]]: the control application, its request bodies and contract guard. `uhw_kernel.api`
- [[uhw-kernel-control-api-support]]: route lookups, idempotent replies and request validation. `uhw_kernel.api`
- [[uhw-kernel-cli]]: the `lupin` command line for personas and status. `uhw_kernel.cli`
- [[uhw-kernel-cli-jobs]]: the job and log-sweep commands. `uhw_kernel.cli`
- [[uhw-kernel-startup]]: the kernel's start, refusal checks and host preparation. `uhw_kernel.__main__`
- [[uhw-kernel-startup-settings]]: runtime and document settings built at start. `uhw_kernel.__main__`
