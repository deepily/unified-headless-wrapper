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
