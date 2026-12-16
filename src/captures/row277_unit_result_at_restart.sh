#!/usr/bin/env bash
# Row 277 of "Outstanding actions" (the Kernel-7 plan's open decision 14: how the start's card knows its reason).
# Zero tokens. Asks systemd one thing: when a unit is killed by its watchdog and started again, what does the
# NEW run read of the unit's `Result`? The plan's option a reads "watchdog" there. Also recorded: what
# ExecStopPost is handed (SERVICE_RESULT), and the host's boot identifier.
#
# A transient user unit under its own name; the kernel's unit and socket are not touched. Removed at the end.
#   src/captures/row277_unit_result_at_restart.sh            # prints, and writes src/captures/out/row277-...txt
set -u
here="$(cd "$(dirname "$0")" && pwd)"
out="$here/out/row277-unit-result-at-restart-$(hostname)-$(date +%Y%m%d).txt"
unit="row277-result-probe-$$"
work="$(mktemp -d)"
trap 'systemctl --user stop "$unit.service" >/dev/null 2>&1; systemctl --user reset-failed "$unit.service" >/dev/null 2>&1; rm -rf "$work"' EXIT

cat > "$work/run.sh" <<EOF
#!/usr/bin/env bash
# Each start: write what this run reads of its own unit, say READY, then never pet the watchdog.
n=\$(( \$(cat "$work/starts" 2>/dev/null || echo 0) + 1 )); echo "\$n" > "$work/starts"
{
  echo "start \$n: \$(systemctl --user show "$unit.service" -p Result -p NRestarts -p ExecMainCode -p ExecMainStatus | tr '\n' ' ')"
  echo "start \$n: environment names from systemd: \$(env | grep -o '^\(SERVICE_RESULT\|EXIT_CODE\|EXIT_STATUS\|WATCHDOG_USEC\|NOTIFY_SOCKET\|INVOCATION_ID\)' | tr '\n' ' ')"
} >> "$work/seen"
systemd-notify --ready
sleep 600
EOF
cat > "$work/post.sh" <<EOF
#!/usr/bin/env bash
echo "ExecStopPost: SERVICE_RESULT=\${SERVICE_RESULT:-} EXIT_CODE=\${EXIT_CODE:-} EXIT_STATUS=\${EXIT_STATUS:-}" >> "$work/seen"
EOF
chmod +x "$work/run.sh" "$work/post.sh"

{
  echo "# row 277: what a restarted unit reads of its own Result after a watchdog kill"
  echo "host: $(hostname) · $(TZ=America/New_York date "+%Y-%m-%d %H:%M:%S %Z") · systemd $(systemctl --version | head -1 | awk '{print $2}')"
  echo "boot_id: $(cat /proc/sys/kernel/random/boot_id)"
  if ! systemctl --user show-environment >/dev/null 2>&1; then echo "no user manager reachable: not run"; exit 0; fi
  systemd-run --user --quiet --unit="$unit" -p Type=notify -p NotifyAccess=all -p WatchdogSec=2 \
      -p Restart=always -p RestartSec=1 -p ExecStopPost="$work/post.sh" "$work/run.sh" || { echo "systemd-run refused: not run"; exit 0; }
  for _ in $(seq 1 40); do [ "$(cat "$work/starts" 2>/dev/null || echo 0)" -ge 2 ] && break; sleep 0.5; done
  sleep 1
  echo "starts seen: $(cat "$work/starts" 2>/dev/null || echo 0)"
  cat "$work/seen" 2>/dev/null
  echo "from outside, during the second run: $(systemctl --user show "$unit.service" -p Result -p NRestarts | tr '\n' ' ')"
  echo "journal: $(journalctl --user -u "$unit.service" --no-pager -o cat 2>/dev/null | grep -i -m2 'watchdog' | tr '\n' '|')"
} 2>&1 | tee "$out"
