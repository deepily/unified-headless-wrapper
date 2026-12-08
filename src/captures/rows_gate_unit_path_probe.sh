#!/usr/bin/env bash
# The builder's rows gate (2026-12-07), the unit's search path: does systemd expand `%h` in an `Environment=PATH=` line of a user unit,
# and does a process started under that line find the engine by its bare name? Zero tokens, about 3 s.
# A throwaway user unit, `uhw-rows-gate-path-probe.service`, written, run once and removed; it starts no kernel and no engine.
set -u
unit="uhw-rows-gate-path-probe.service"
folder="${HOME}/.config/systemd/user"
out="$( mktemp )"
mkdir -p "${folder}"
cat > "${folder}/${unit}" <<UNIT
[Unit]
Description=UHW probe: the search path of a user unit (removed at once)

[Service]
Type=oneshot
Environment=PATH=%h/.local/bin:/usr/local/bin:/usr/bin:/bin
ExecStart=/bin/sh -c 'echo "path=\$\${PATH}" > ${out}; for engine in agy claude python3; do echo "\$\${engine}=\$\$( command -v \$\${engine} || echo not-found )" >> ${out}; done'
UNIT
systemctl --user daemon-reload
systemctl --user start "${unit}"; echo "start_exit=$?"
echo "systemd=$( systemctl --version | head -1 )"
echo "manager_path=$( systemctl --user show-environment | grep '^PATH=' | cut -d= -f2- )"
cat "${out}"
rm -f "${folder}/${unit}" "${out}"
systemctl --user daemon-reload
echo "unit_removed=$( [ ! -e "${folder}/${unit}" ] && echo yes || echo no )"
