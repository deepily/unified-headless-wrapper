#!/usr/bin/env bash
# Row 303, probe 3 of the plan for phase 5 (the tool gate and its shim). The work and its cost are in row303_tool_gate_probe.py.
# usage: row303_probe_3_hook_past_its_limit.sh [--stand-in] [--keep]
exec python3 "$( dirname "${BASH_SOURCE[0]}" )/row303_tool_gate_probe.py" limit "$@"
