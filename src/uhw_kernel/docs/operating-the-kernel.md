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
