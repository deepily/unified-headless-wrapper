# Operating the kernel

Notes for whoever runs the kernel on a host.

## A host that cannot make scopes

The kernel says this at every start on its standard error, in its log as `kernel.callers_asserted`, and as the first line of `lupin kernel status`:

```text
This host cannot make scopes (`systemd-run` is not installed), so the kernel cannot see which process is calling it: it takes each caller's word for which persona it is, and engines run with no memory cap.
```

What follows from it:

- A process of the same account can call the tool gate as any persona on such a host.
- No engine has a memory cap.
- Such a host is for development and for trying things.
- Never use it for a fleet anyone depends on.

To make scopes, install `systemd-run` (the `systemd` package) and start the kernel again.

## A host that may not let tools run when the kernel is down

`kernel gate unreachable decision` is `deny` unless a host's own block says `allow`. A host whose `kernel host class` requires every safeguard (production) refuses to start with `allow`. A host set to `allow` records `kernel.gate_unreachable_allows` at every start.

## The engine's sign-in is read from a file

The kernel sends two variables to the usage read and to every engine it launches: `GEMINI_FORCE_FILE_STORAGE=true` and `AGY_CLI_FORCE_FILE_TOKEN_STORAGE=1`. No settings key switches them. Sign in with both set, as the lapse card says.

AGY 1.6.6 keeps two sign-ins in two files. With neither the second variable nor an SSH variable in its environment, it reads an older file. The kernel then records a good sign-in as lapsed.

What is assumed and not established:

1. The variable is not in Google's documentation. It is known from a finding on the development server and from running it.
2. While it is set, AGY is said not to see a sign-in held only in a desktop keyring. This is not tested. No host that runs the kernel keeps one, and the rule is a file, always.
3. Why the older file no longer signs in has not been read.
4. The value `1` is what the kernel sends; `true` also worked.

## If it comes back to bite

What it would look like, and what to do.

1. The kernel's `engine.login` goes `lapsed`, or an engine it started says "authentication required", while `agy login --status` at a terminal says signed in. AGY has changed where it looks. Run `src/captures/row441_agy_sign_in_file_by_session.sh`. The kernel is right only while its line "both variables, as the kernel" answers success and opens the same file as "SSH_CONNECTION, real". If it fails or opens another file, the variable is no longer taken, or the file a terminal writes has moved.
2. A sign-in made at a desktop, not over SSH, is not seen by the kernel. This is expected under assumption 2: sign in with both variables set, as the lapse card says.
3. After any AGY upgrade, run the script before anything is concluded about a lapse. It is run with the vetting of a new version, and its kept output names the version.
4. There is a second way, if the variable stops being taken. The script's line "marker alone" shows whether an SSH variable set by the kernel still selects the terminal's file. It was ruled and then withdrawn on 2026-12-30. It tells AGY it is in a remote session when it is not. Using it would be a new ruling.
5. To back it out, remove `AGY_CLI_FORCE_FILE_TOKEN_STORAGE` from `FILE_STORAGE_ENVIRONMENT` in `config/engine_account_settings.py`. The service then reads the older file and needs a sign-in of its own, made with the SSH variables removed. This has not been tried.

The ruling is the sign-in and quota spec's second amendment of 2026-12-30 (row 441).
