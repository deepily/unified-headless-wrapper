#!/usr/bin/env bash
# Row 212: the facts the narrative of 2026-12-04 states about the records of phase 4's inbound part, zero tokens, read-only.
# Run from the planning checkout (any host that also holds lupin's checkout). Prints names and counts only.
set -u
here="$( cd "$( dirname "$0" )/../.." && pwd )"
lupin="${1:-/mnt/lupin-data/lupin}"
kernel="$here/src/uhw_kernel"
specs="$here/src/rnd/v0.0.1/specs"
say() { printf '%-50s%s\n' "$1" "$2"; }
say kinds_with_a_level_in_the_mapper        "$( sed -n '/^LEVELS = {/,/^}/p' "$kernel/log/mapper.py" | grep -c '^    "' )"
say inbox_kinds_with_a_level                "$( sed -n '/^LEVELS = {/,/^}/p' "$kernel/log/mapper.py" | grep -o '"inbox\.[a-z_]*"' | tr '\n' ' ' )"
say inbox_kinds_the_build_writes            "$( grep -oh '"inbox\.[a-z_]*"' "$kernel"/*.py | sort -u | tr '\n' ' ' )"
say socket_kinds_in_any_spec                "$( grep -oh '`socket\.[a-z_]*' "$specs"/*.md | sort -u | wc -l )"
say socket_kinds_in_the_build               "$( grep -oh '"socket\.[a-z_]*"' "$kernel"/*.py | sort -u | wc -l )"
say catch_up_built_in                       "$( grep -n 'def catch_up' "$kernel/inbox.py" | cut -d: -f1,2 | tr -d ' ' )"
say catch_up_called_from                    "$( grep -ln '\.catch_up(' "$kernel"/*.py | xargs -n1 basename 2>/dev/null | tr '\n' ' ' )"
say fetchers_for_lupins_routes_built        "$( grep -l 'answers-owed\|/api/dm/list' "$kernel"/*.py 2>/dev/null | wc -l )"
say copied_listener_class_in_the_build      "$( grep -l 'class BaseWebSocketListener' "$kernel"/*.py 2>/dev/null | wc -l )"
say lupin_answers_owed_parameters           "$( sed -n '/^async def get_answers_owed/,/^):/p' "$lupin/src/cosa/rest/routers/notifications.py" | grep -o '^    [a-z_0-9]*:' | tr -d ' :' | tr '\n' ' ' )"
say lupin_answers_owed_item_fields          "$( sed -n '/^def _project_owed_answer/,/^    }/p' "$lupin/src/cosa/rest/routers/notifications.py" | grep -o '^        "[a-z_0-9]*"' | tr -d ' "' | tr '\n' ' ' )"
say lupin_answers_owed_ack_route            "$( grep -c '"/notifications/answers-owed/ack"' "$lupin/src/cosa/rest/routers/notifications.py" )"
say lupin_dm_list_parameters                "$( sed -n '/^async def list_dms/,/^) -> JSONResponse/p' "$lupin/src/cosa/rest/routers/dm.py" | grep -o '^    [a-z_0-9]*:' | tr -d ' :' | tr '\n' ' ' )"
say lupin_listener_hooks                    "$( grep -o 'async def _on_[a-z_]*\|async def _handle_event\|async def _connect_and_listen' "$lupin/src/cosa/agents/utils/proxy_agents/base_listener.py" | sed 's/async def //' | tr '\n' ' ' )"
say lupin_deployed_tree_head                "$( git -C "$lupin" rev-parse --short=10 HEAD )"
say planning_checkout_head                  "$( git -C "$here" rev-parse --short HEAD )"
