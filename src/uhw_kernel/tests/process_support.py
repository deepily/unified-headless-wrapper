"""
Process facts the test VM tests read from the host about an engine's processes.

One copy for every test that ends an engine and asks what it left behind.
"""
import subprocess
from pathlib import Path


def list_descendants( process_id ):
    """Ensures: ( pid, command line ) of every process below the one given, from `ps`."""
    table    = [ line.split( None, 2 ) for line in subprocess.run( [ "ps", "-eo", "pid=,ppid=,args=" ], capture_output=True, text=True ).stdout.splitlines() ]
    children = {}
    for pid, parent, command in table: children.setdefault( int( parent ), [] ).append( ( int( pid ), command ) )
    found, queue = [], [ process_id ]
    while queue:
        for pid, command in children.get( queue.pop(), [] ):
            found.append( ( pid, command ) )
            queue.append( pid )
    return found


def is_gone_or_zombie( process_id ):
    """Ensures: True when `/proc` holds no such process, or holds it as a zombie."""
    return not Path( f"/proc/{process_id}" ).exists() or "Z" in Path( f"/proc/{process_id}/stat" ).read_text().split( ")" )[ -1 ][ :3 ]
