# UHW · trust gate · the builder's log

Kept by the trust-gate builder (Mr. Radio). Newest entry first.

## 2026-12-13 (night) · bubblewrap on the test VM: install, smoke test, the two measurements (trust-gate row 12; the reader contract's spec, Section 12)

**Host:** `lupin-host-test`, Ubuntu 22.04.5, kernel `6.8.0-1077-gcp`, `kernel.unprivileged_userns_clone = 1`. Repository HEAD `9dab437`.
**Account:** `admin_rickruiz_altostrat_com` (uid 1721846087), no sudo. This is the account the kernel's hook runs under on this host (`ps` shows `src/uhw_kernel/shim/jetski_family_hook.py` running as it).

### 1. Install

Done by Rick before this session (`apt-get install bubblewrap`); not repeated here.

### 2. Record

| Command | Result |
|---|---|
| `command -v bwrap` | `/usr/bin/bwrap` |
| `bwrap --version` | `bubblewrap 0.6.1` |

### 3. Smoke test

`B` = `bwrap --die-with-parent --ro-bind / / --dev /dev --proc /proc`

| Step | Command | Exit | Result | Expected |
|---|---|---|---|---|
| 3a | `B --tmpfs /tmp -- true` | 0 | | pass |
| 3b | `B --tmpfs /tmp -- touch "$HOME/bwrap-probe"` | 1 | `touch: cannot touch '…/bwrap-probe': Read-only file system`; the file does not exist afterwards | pass |
| 3c | `B --bind /tmp /tmp -- sh -c 'echo ok > /tmp/bwrap-probe && cat /tmp/bwrap-probe'` | 0 | printed `ok`; `/tmp/bwrap-probe` removed afterwards | pass |

### 4. The two measurements

Run from a Python parent holding the process it launched (`subprocess.Popen`), as the kernel does. The scripts were kept out of the repository.

**4b · pipes, bare bwrap (`B --tmpfs /tmp -- cat`)**

| Check | Result |
|---|---|
| `echo hello \| B … -- cat` | `hello\n`, exit 0 |
| 28 bytes including a tab, a NUL and byte `0xff` | returned unchanged, exit 0 |
| 8 MiB of random bytes | returned unchanged, exit 0 |
| inner `echo err >&2; exit 7` | stderr `err\n` passes; the parent sees exit 7 |
| closing the parent's end of stdin | reaches the inner process: `sh -c 'cat >/dev/null; echo got-eof'` stayed alive while stdin was open, printed `got-eof` and exited 0 once it was closed |

Pipes pass unchanged, and the inner exit status is reported when the inner process exits by itself.

**4a · SIGTERM sent to the process the parent holds**

The inner process was `sh -c "trap 'echo TERM > <file>' TERM; sleep 304 & wait"`, so it records a SIGTERM if one arrives, and it has a child (`sleep`), as an engine has its tools. Three runs per line; all three agreed each time.

| Launch | Parent's return code | Did the inner process get SIGTERM? | `sleep` (the grandchild) left running |
|---|---|---|---|
| `B …` (with `--die-with-parent`) | −15 | no | **yes** |
| bwrap without `--die-with-parent` | −15 | no | **yes** |
| `systemd-run --user --scope --quiet B …` | −15 | no | **yes** |
| `B --unshare-pid …` | −15 | no | no |
| `systemd-run --user --scope --quiet B --unshare-pid …` | −15 | no | no |

A plain `sleep 30` run directly under bwrap (the step as written) ended in every case: return code −15 at the parent, the sleep gone a second later, bare and under the scope.

What the table shows:

1. **bwrap does not pass SIGTERM on.** The signal kills bwrap itself; the process inside never sees it, so it gets no chance to shut down cleanly.
2. **The parent sees −15, bwrap's own death, not the engine's exit status.**
3. **`--die-with-parent` reaches only bwrap's direct child**, and kills it without a SIGTERM first. A child of that process, such as a tool an engine started, keeps running. Only `--unshare-pid` takes the whole tree down with it.
4. **`systemd-run --user --scope` changes none of this.** It replaces itself with bwrap, so the process the parent holds is bwrap.

**Not measured:** stopping the scope unit (`systemctl --user stop <scope>`), which signals every process in it; and whether a real engine behaves differently from `sh`.

## Owed to planning

1. **The box's launch line (ruling 6) and what the kernel's stop does.** A kernel that stops an engine by sending SIGTERM to the process it holds, with the box inside, gives the engine no SIGTERM, and without `--unshare-pid` leaves the engine's children running. The measurements are in the 2026-12-13 entry above. Planning has to choose: put `--unshare-pid` on the box's line, make the kernel stop the scope instead of the process, put a small signal-forwarding init inside the box, or send ruling 6 back. I have built nothing on any of them.

## Readings for the stage batch

None yet.
