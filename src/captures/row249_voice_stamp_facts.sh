#!/usr/bin/env bash
# Row 249: how a kernel persona's question gets its voice name in Lupin. The facts the narrative states, read from the two
# checkouts on the test VM. Zero tokens. It reads files only: no server is asked anything and nothing is written but the output
# file under src/captures/out/.
#
#     bash src/captures/row249_voice_stamp_facts.sh
#
set -u
here="$( cd "$( dirname "${BASH_SOURCE[0]}" )/../.." && pwd )"
lupin="${LUPIN_CHECKOUT:-/mnt/lupin-data/lupin}"
builder="${BUILDER_CLONE:-/mnt/lupin-data/unified-headless-wrapper-builder}"
door="$lupin/src/cosa/rest/routers/notifications.py"
repository="$lupin/src/cosa/rest/db/repositories/notification_repository.py"
models="$lupin/src/cosa/rest/postgres_models.py"
bridge="$lupin/src/lupin_cli/claude_code/hooks/lib/session_bridge.py"
catch_up="$here/src/uhw_kernel/socket_catch_up.py"
vm_test="$here/src/uhw_kernel/tests/test_inbound_testvm.py"
out="$here/src/captures/out/row249-voice-stamp-facts-$( hostname -s )-$( TZ=America/New_York date +%Y%m%d ).txt"

{
echo "row 249 · the voice name on a kernel persona's question · $( TZ=America/New_York date '+%Y-%m-%d %H:%M %Z' ) · $( hostname -s )"
echo "this repository $( git -C "$here" rev-parse --short HEAD ) · lupin $( git -C "$lupin" rev-parse --short=10 HEAD ) · the builder's clone $( git -C "$builder" rev-parse --short HEAD )"

echo; echo "== 1. Lupin's lookup of a sender's voice name (notifications.py)"
echo "-- where it comes from (the import):"
grep -n 'get_voice_persona as _bridge_get_voice_persona\|_bridge_get_voice_persona = None' "$door"
echo "-- the lookup:"
grep -n '^def _voice_persona_for_sender_id' "$door"
echo "-- its callers, outside its own definition and comments: $( grep -n '_voice_persona_for_sender_id' "$door" | grep -v '^[0-9]*:def \|^[0-9]*: *#\|`_voice_persona_for_sender_id`' | wc -l )"
grep -n '_voice_persona_for_sender_id' "$door" | grep -v '^[0-9]*:def \|^[0-9]*: *#\|`_voice_persona_for_sender_id`' | cut -c1-150
echo "-- the stamp on a question that wants an answer:"
grep -n 'sender_persona = voice_persona_payload.get' "$door" | cut -c1-150
grep -n 'response-required ask has NO voice persona' "$door" | cut -c1-110

echo; echo "== 2. What the door takes on the request (POST /api/notify)"
first="$( grep -n '^async def notify_user' "$door" | head -1 | cut -d: -f1 )"
last="$( awk -v from="$first" 'NR > from && /^\):/ { print NR; exit }' "$door" )"
echo "-- the signature is lines $first to $last; parameters read from the query: $( sed -n "${first},${last}p" "$door" | grep -c '= Query(' )"
echo "-- of them, those whose name holds 'persona' or 'voice': $( sed -n "${first},${last}p" "$door" | grep '= Query(' | sed 's/^ *//; s/:.*//' | grep -c -i 'persona\|voice' )"
sed -n "${first},${last}p" "$door" | grep '= Query(' | sed 's/^ *//; s/:.*//' | tr '\n' ' '; echo

echo; echo "== 3. The list of answers owed"
grep -n '"/notifications/answers-owed",' "$door"
grep -n 'Notification.sender_persona == sender_persona' "$repository"
echo "-- the creation time it returns, and the column it reads:"
grep -n '"created_at" *: n.created_at.isoformat' "$door" | cut -c1-120
line="$( awk '/^class Notification\(/ { inside = 1 } inside && /^    created_at:/ { print NR; exit }' "$models" )"
sed -n "${line},$(( line + 1 ))p" "$models" | sed "s/^/$line+: /"

echo; echo "== 4. The session file the lookup reads"
grep -n 'cc-{host pid}.json' "$bridge" | cut -c1-140
grep -n 'Skips bridge files whose PID is dead' "$bridge" | cut -c1-150
files="$( ls "$HOME"/.claude/sessions/cc-[0-9]*.json 2>/dev/null | wc -l )"
named="$( grep -l '"voice_persona": *{' "$HOME"/.claude/sessions/cc-[0-9]*.json 2>/dev/null | wc -l )"
echo "-- session files on this host now: $files; of them holding a voice name: $named"

echo; echo "== 5. The kernel's side"
echo "-- what the catch-up reads of an owed answer (socket_catch_up.py), by field:"
echo "   responded_at: $( sed -n '120,175p' "$catch_up" | grep -c 'responded_at' ) lines; created_at: $( sed -n '120,175p' "$catch_up" | grep -c 'created_at' ) lines (lines 120 to 175, the answers' half)"
grep -n 'def build_answers_request\|"persona": voice_name' "$catch_up" | cut -c1-140
echo "-- the test held on the test VM:"
grep -n 'xfail( strict=True' "$vm_test" | cut -c1-120
grep -n '^def test_inbox_7_the_owed_route' "$vm_test" | cut -c1-140
echo "-- the builder's facts file (io/tmp/p4e-inbox7-host-facts.json):"
cat "$builder/io/tmp/p4e-inbox7-host-facts.json" 2>/dev/null || echo "   absent"
} | tee "$out"
echo; echo "written: $out"
