#!/usr/bin/env bash
# Row 284, item 2 (2026-12-08): is `StartLimitIntervalSec=300` in force when it stands in `[Service]`, as the kernel's unit and the
# kernel lifecycle spec's template have it, or only when it stands in `[Unit]`? Zero tokens, about 2 s.
# Two throwaway user units, written, loaded, read and removed. Neither is ever started; no kernel and no engine is touched.
set -u
folder="${HOME}/.config/systemd/user"
as_built="uhw-row284-limit-in-service.service"
moved="uhw-row284-limit-in-unit.service"
mkdir -p "${folder}"
cat > "${folder}/${as_built}" <<UNIT
[Unit]
Description=UHW probe: the start limit written in [Service], as the kernel's unit has it (never started; removed at once)

[Service]
Type=oneshot
ExecStart=/bin/true
Restart=on-failure
RestartSec=5
StartLimitIntervalSec=300
StartLimitBurst=5
UNIT
cat > "${folder}/${moved}" <<UNIT
[Unit]
Description=UHW probe: the start limit written in [Unit] (never started; removed at once)
StartLimitIntervalSec=300
StartLimitBurst=5

[Service]
Type=oneshot
ExecStart=/bin/true
Restart=on-failure
RestartSec=5
UNIT
systemctl --user daemon-reload
echo "systemd=$( systemctl --version | head -1 )"
echo "manager_default=$( systemctl --user show -p DefaultStartLimitIntervalUSec -p DefaultStartLimitBurst | tr '\n' ' ' )"
for unit in "${as_built}" "${moved}"; do
  echo "${unit}: $( systemctl --user show "${unit}" -p LoadState -p StartLimitIntervalUSec -p StartLimitBurst | tr '\n' ' ' )"
  systemd-analyze --user verify "${folder}/${unit}" 2>&1 | grep -i 'StartLimit' | sed "s|${HOME}|~|g; s|^|${unit} verify: |"
done
echo "kernel_template: $( grep -n 'StartLimit\|^\[' "$( dirname "$0" )/../uhw_kernel/lupin-kernel.service" | tr '\n' ' ' )"
rm -f "${folder}/${as_built}" "${folder}/${moved}"
systemctl --user daemon-reload
echo "units_removed=$( [ ! -e "${folder}/${as_built}" ] && [ ! -e "${folder}/${moved}" ] && echo yes || echo no )"
