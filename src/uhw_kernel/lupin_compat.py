"""
Boundary module for kernel access to functionality otherwise imported from lupin.

Uses only the standard library and local copies, with no direct imports from lupin.
Defines `LISTENER_PREFIX` for socket paths; no other file may define this prefix.
Defines the role-keyed list of Lupin's container names, which the gate's rules and the restart guard read.
Writes the `broadcast-acks` entry in the file form of Lupin's `CommonsStore.post`, which Lupin's readers parse.
Re-exports `BaseWebSocketListener` and `RECONNECT_JITTER_FRACTION` from local copies for the persona socket.
At relocation, those copies are removed and this module imports lupin's originals.
"""

import fcntl
import json
import os

LISTENER_PREFIX = "cc-listener-"

# Lupin's commons file form, mirrored from `lupin_mcp/commons_store.py` and never imported (D45).
ACK_TOPIC             = "broadcast-acks"
ACK_SUMMARY_CHARS     = 200
ENTRY_SEPARATOR       = "\n<<<__lupin_commons_entry_boundary__>>>\n"
SCHEMA_VERSION        = 1
DEFAULT_PERSONA_ICON  = "\U0001F4AC"
DEFAULT_PERSONA_COLOR = "#888888"

# Lupin's containers by the role each plays; no other file spells these names.
CONTAINERS = { "dev_server": "lupin-rest-dev", "dev_database": "lupin-postgres", "test_server": "lupin-rest-test", "test_database": "lupin-pgvector-test" }

from uhw_kernel.lupin_listener import BaseWebSocketListener                           # noqa: E402,F401
from uhw_kernel.lupin_listener_figures import RECONNECT_JITTER_FRACTION               # noqa: E402,F401


def build_ack_entry( broadcast_id, status, body, persona_id, persona_name, deferred_reason=None ):
    """
    Build the `broadcast-acks` entry of one broadcast, as the spec's `ack_entry` gives it.

    Requires:
        - status is `completed` or `deferred`.

    Ensures:
        - returns the entry's topic, body (the status), sender, name and metadata `{ kind, broadcast_id, status, body_summary }`,
          with `deferred_reason` when given.
        - a body over 200 characters is cut to 197 and ended with `...`.

    Raises:
        - AssertionError for another status.
    """
    assert status in ( "completed", "deferred" ), status
    summary  = body if len( body ) <= ACK_SUMMARY_CHARS else body[ :ACK_SUMMARY_CHARS - 3 ] + "..."
    metadata = { "kind": "ack", "broadcast_id": broadcast_id, "status": status, "body_summary": summary }
    if deferred_reason: metadata[ "deferred_reason" ] = deferred_reason
    return { "topic": ACK_TOPIC, "body": status, "sender_session_id": persona_id, "persona_name": persona_name, "metadata": metadata }


def write_broadcast_ack( lupin_root, stamp, entry, icon=DEFAULT_PERSONA_ICON, color=DEFAULT_PERSONA_COLOR ):
    """
    Append one acknowledgement to `<lupin_root>/io/commons/broadcast-acks.md`.

    Requires:
        - entry is a `build_ack_entry` result; stamp is the entry's written time, ISO-8601.

    Ensures:
        - the folder and the file are created when absent.
        - under an exclusive `flock`, an empty file first gets the reserved topic's frontmatter, then the separator and the
          entry are appended and flushed.

    Raises:
        - OSError when the folder or the file cannot be written.
    """
    folder = os.path.join( lupin_root, "io", "commons" )
    os.makedirs( folder, exist_ok=True )
    metadata = { **entry[ "metadata" ], "_persona_color": color, "_session_id": entry[ "sender_session_id" ] }
    text     = ( f"## {stamp} | {entry[ 'persona_name' ]} {icon} #{entry[ 'sender_session_id' ]}\n"
                 f"**metadata**: `{json.dumps( metadata, ensure_ascii=False )}`\n\n"
                 f"{entry[ 'body' ].strip()}\n" )
    with open( os.path.join( folder, f"{entry[ 'topic' ]}.md" ), "a+", encoding="utf-8" ) as file:
        fcntl.flock( file.fileno(), fcntl.LOCK_EX )
        try:
            file.seek( 0, os.SEEK_END )
            if file.tell() == 0:
                file.write( f"---\ntopic: {entry[ 'topic' ]}\nreserved: true\nschema_version: {SCHEMA_VERSION}\ncreated: {stamp}\n---\n" )
            file.write( ENTRY_SEPARATOR )
            file.write( text )
            file.flush()                                                          # in the file before the lock is released
        finally:
            fcntl.flock( file.fileno(), fcntl.LOCK_UN )
