# Capability index

One line per capability: `[[slug]]`, what it covers, the packages it spans.

- [[uhw-kernel]]: the single-persona Lupin kernel, from admission and launch to the persona's session, inbox and replies. `uhw_kernel`
- [[uhw-kernel-admission]]: the five admission checks and deferred wakes. `uhw_kernel.admission`
- [[uhw-kernel-control-api]]: the control application, its request bodies and contract guard. `uhw_kernel.api`
- [[uhw-kernel-control-api-support]]: route lookups, idempotent replies and request validation. `uhw_kernel.api`
- [[uhw-kernel-cli]]: the `lupin` command line for personas and status. `uhw_kernel.cli`
- [[uhw-kernel-cli-jobs]]: the job and log-sweep commands. `uhw_kernel.cli`
- [[uhw-kernel-startup]]: the kernel's start, refusal checks and host preparation. `uhw_kernel.__main__`
- [[uhw-kernel-startup-settings]]: runtime and document settings built at start. `uhw_kernel.__main__`
