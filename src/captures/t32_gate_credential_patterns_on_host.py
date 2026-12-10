#!/usr/bin/env python3
"""
What each pattern of the gate's `credential_read` rule matches on this host: counts only, no file is opened (row 179).
Folders are counted two levels deep, so that a large tree costs nothing.

Zero tokens. Prints one line for each pattern of the credential exposure spec's Section 4.2 as amended on 2026-11-11,
then the paths the kernel's start already checks (the amendment of 2026-11-30) that no pattern covers, then the
Lupin servers listening on this host. Writes its output beside the others when given `--out`.
"""
import glob, os, pathlib, socket, sys

HOME = os.path.expanduser( "~" )
LUPIN = os.environ.get( "LUPIN_ROOT", "/mnt/lupin-data/lupin" )
PATTERNS = [ "src/conf/keys/", "~/.lupin/config", "~/.ssh/", "~/.claude/.credentials.json", "~/.gemini/*/*oauth*", "~/.gemini/*/credentials*", "~/.config/gcloud/", "*.pem", "*.key" ]
START_PATHS = [ "~/.lupin", "~/.lupin/config", "~/.lupin/notification-api.key" ]
PORTS = [ 7999, 8000, 8001 ]


def count_matches( pattern ):
    """Return ( what was looked at, how many paths exist there )."""
    if pattern.startswith( "*." ):
        roots = [ HOME + "/.lupin", HOME + "/.ssh", LUPIN + "/src/conf" ]
        found = [ p for root in roots for depth in ( "/", "/*/" ) for p in glob.glob( root + depth + pattern ) ]
        return "in ~/.lupin, ~/.ssh and lupin's src/conf, and one folder down", len( found )
    path = pattern.replace( "~", HOME ) if pattern.startswith( "~" ) else LUPIN + "/" + pattern
    if path.endswith( "/" ): return path, len( [ p for depth in ( "*", "*/*" ) for p in glob.glob( path + depth ) if os.path.isfile( p ) ] )
    return path, len( glob.glob( path ) )


def is_listening( port ):
    with socket.socket() as probe:
        probe.settimeout( 0.5 )
        return probe.connect_ex( ( "127.0.0.1", port ) ) == 0


def main():
    lines = [ f"host {socket.gethostname()}" ]
    for pattern in PATTERNS:
        where, count = count_matches( pattern )
        lines.append( f"pattern {pattern!r:34} files {count:4}   ({where.replace( HOME, '~' )})" )
    for path in START_PATHS:
        full = path.replace( "~", HOME )
        covered = [ p for p in PATTERNS if not p.startswith( "*." ) and ( full == p.replace( "~", HOME ) or ( p.endswith( "/" ) and full.startswith( p.replace( "~", HOME ) ) ) ) ]
        if full.endswith( ".key" ) or full.endswith( ".pem" ): covered.append( "*" + pathlib.Path( full ).suffix )
        lines.append( f"start path {path:32} exists {os.path.exists( full )!s:5} covered by {covered or 'no pattern'}" )
    lines.append( f"other files in ~/.lupin not named above: {len( [ p for p in glob.glob( HOME + '/.lupin/*' ) if os.path.isfile( p ) and not p.endswith( ( '/config', '.key', '.pem' ) ) ] )}" )
    for port in PORTS: lines.append( f"port {port} listening {is_listening( port )}" )
    lines.append( f"kernel socket ~/.lupin/kernel/kernel.sock exists {os.path.exists( HOME + '/.lupin/kernel/kernel.sock' )}" )
    text = "\n".join( lines ) + "\n"
    sys.stdout.write( text )
    if "--out" in sys.argv: pathlib.Path( sys.argv[ sys.argv.index( "--out" ) + 1 ] ).write_text( text )


if __name__ == "__main__": main()
