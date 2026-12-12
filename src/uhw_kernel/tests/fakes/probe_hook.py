#!/usr/bin/env python3
"""
Jetski/AGY hook probe that logs hook payloads and optionally denies pre-tool calls.

Reads one JSON hook payload from stdin. The event name is argv[1] when given, else the payload's `hookEventName`.
Appends each event record to the JSONL file in UHW_PROBE_LOG (default /tmp/uhw-hook-probe.jsonl).
A `pre_tool` or `PreToolUse` event is a pre-tool event. For those, denies calls containing UHW_DENY_ME, all calls when UHW_DENY_ALL=1, or calls matching UHW_DENY_TOOL.
Always exits 0 because Jetski treats a non-zero exit as a hook failure.
"""
import json, os, sys, time

SENTINEL = "UHW_DENY_ME"
REASON   = "UHW-VETO-7731: blocked by the capture hook"
NAMES    = { "UHW_PROBE_TAG", "UHW_PROBE_BLOCK", "UHW_PROBE_EXPANDED",      # exact names only: a prefix match once
             "LUPIN_PERSONA_ID", "CLAUDE_SESSION_ID", "CLAUDE_PROJECT_DIR", "PWD",    # logged LUPIN_DEV_PASSWORD (2026-10-15)
             "UHW_DENY_ALL", "UHW_DENY_TOOL" }


def tool_part( payload ):
    """
    Return the tool-call section of the payload.

    Isolating this section ensures a sentinel in the user prompt never triggers a deny.

    Requires:
        - payload is a mapping.

    Ensures:
        - returns the first matching value for toolCall, tool_call, or tool_input, or payload itself.

    Raises:
        - nothing
    """
    for key in ( "toolCall", "tool_call", "tool_input" ):
        if key in payload:
            return payload[ key ]
    return payload


def main():
    """
    Log a hook invocation from stdin and write a JSON response to stdout.

    Reads the event name from the first CLI argument, else from the payload's `hookEventName`, and parses stdin as JSON. Invalid JSON is stored under an "unparsed" key. For "pre_tool" events, denies the call if the tool payload contains the sentinel or matches `UHW_DENY_TOOL`. Setting `UHW_DENY_ALL` to "1" also denies it.

    Ensures:
        - Appends one JSON line with timestamp, event, deny flag, parent PID, selected environment variables, and payload to `UHW_PROBE_LOG` (defaulting to `/tmp/uhw-hook-probe.jsonl`).
        - Prints both pairs of keys (`decision` and `reason`, `allow_tool` and `deny_reason`) for a pre-tool event, or `{}` otherwise.

    Raises:
        - OSError when the probe log file cannot be opened or written.
    """
    raw = sys.stdin.read()
    try: payload = json.loads( raw )
    except ValueError: payload = { "unparsed": raw }
    event = sys.argv[ 1 ] if len( sys.argv ) > 1 else ( payload.get( "hookEventName", "unknown" ) if isinstance( payload, dict ) else "unknown" )
    pre_tool = event in ( "pre_tool", "PreToolUse" )
    part = tool_part( payload )
    name = part.get( "name" ) if isinstance( part, dict ) else None
    deny = pre_tool and ( SENTINEL in json.dumps( part ) or os.environ.get( "UHW_DENY_ALL" ) == "1"
                                     or bool( name ) and name == os.environ.get( "UHW_DENY_TOOL" ) )
    with open( os.environ.get( "UHW_PROBE_LOG", "/tmp/uhw-hook-probe.jsonl" ), "a" ) as log:
        log.write( json.dumps( { "t": time.time(), "event": event, "deny": deny, "ppid": os.getppid(),
                                 "env": { k: v for k, v in os.environ.items() if k in NAMES },
                                 "payload": payload } ) + "\n" )
    if pre_tool:                                  # both pairs of keys, as the shim prints them; never `{}` for a pre-tool event
        print( json.dumps( { "decision": "deny", "reason": REASON, "allow_tool": False, "deny_reason": REASON } if deny else { "decision": "allow", "allow_tool": True } ) )
    else:
        print( "{}" )


try:
    main()
except Exception:
    print( json.dumps( { "allow_tool": True } ) )
sys.exit( 0 )
