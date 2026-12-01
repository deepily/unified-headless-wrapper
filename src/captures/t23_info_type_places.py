#!/usr/bin/env python3
"""Row 111 of "Outstanding actions": every place in lupin that lists the notification types, at the checkout's head.
Zero tokens; reads lupin, writes nothing.

The ticket for the type `info` (context exhaustion spec, the amendment of 2026-11-21, row 107, "The Lupin change")
names six places by file and line as lupin stood at `27e646d0ed`. This prints where each stands now, what else lists
the types, and what `/api/notify` accepts today.

Run: python3 src/captures/t23_info_type_places.py [--lupin /mnt/lupin-data/lupin]
"""
import pathlib, re, subprocess, sys

DEFAULT_LUPIN = pathlib.Path( "/mnt/lupin-data/lupin" )
# ( what the ticket calls it, file under src/, the line the ticket gave, a pattern that finds the list today )
TICKET_PLACES = (
    ( "the door's type check",            "cosa/rest/routers/notifications.py",                 "958",          r"valid_types\s*=\s*\[" ),
    ( "the models' enum",                 "lupin_cli/notifications/notification_models.py",     "121",          r"class NotificationType\b" ),
    ( "the sync sender's choices",        "lupin_cli/notifications/notify_user_sync.py",        "810",          r"choices=\[\s*\"task\"" ),
    ( "the async sender's choices",       "lupin_cli/notifications/notify_user_async.py",       "395",          r"choices=\[\s*\"task\"" ),
    ( "the web client, first place",      "lupin_app/static/js/notifications.js",               "5127",         r"const typeIcons\s*=" ),
    ( "the web client, second place",     "lupin_app/static/js/notifications.js",               "7136 to 7184", r"case \"progress\":" ),
    ( "the multiplexer's types",          "lupin_app/static/js/multiplexer/shared/types.ts",    "none given",   r"[\"']progress[\"']\s*\|\s*[\"']alert[\"']|[\"']alert[\"']\s*\|" ),
)
QUOTED_PAIR = re.compile( r"""["']task["']\s*[,:|]?.{0,40}["']progress["']|["']progress["'].{0,40}["']alert["']|PROGRESS\s*=\s*["']progress["']""" )
SKIPPED     = ( "/rnd/", "/node_modules/", "/dist/", "/.venv", "/__pycache__/" )
SUFFIXES    = ( ".py", ".js", ".ts", ".tsx", ".sql", ".html" )

def find_lines( path, pattern ):
    if not path.exists(): return None
    return [ ( number, line.strip() ) for number, line in enumerate( path.read_text( encoding="utf-8", errors="replace" ).splitlines(), 1 ) if re.search( pattern, line ) ]

def main( arguments ):
    lupin = pathlib.Path( arguments[ arguments.index( "--lupin" ) + 1 ] ) if "--lupin" in arguments else DEFAULT_LUPIN
    src   = lupin / "src"
    head  = subprocess.run( [ "git", "-C", str( lupin ), "rev-parse", "--short=10", "HEAD" ], capture_output=True, text=True ).stdout.strip()
    print( f"lupin at {head} ({lupin}); the ticket was written against 27e646d0ed" )

    print( "\n== A. the ticket's places, then and now" )
    named = set()
    for label, relative, then, pattern in TICKET_PLACES:
        found = find_lines( src / relative, pattern )
        named.add( relative )
        if found is None: print( f"   {label:30} {relative}: the file is not there" ); continue
        where = ", ".join( str( number ) for number, _ in found ) or "no list of the types in this file"
        print( f"   {label:30} {relative}: ticket line {then}; now line {where}" )

    print( "\n== B. what the door accepts today" )
    source = ( src / "cosa/rest/routers/notifications.py" ).read_text( encoding="utf-8" )
    match  = re.search( r"valid_types\s*=\s*\[(.*?)\]", source, re.S )
    types  = re.findall( r'"([^"]+)"', match.group( 1 ) ) if match else []
    print( f"   {len( types )} types: {', '.join( types )}" )
    print( f"   `info` among them: {'yes' if 'info' in types else 'no'}" )

    print( "\n== C. the enums" )
    for relative in ( "lupin_cli/notifications/notification_models.py", "lupin_cli/notifications/notification_types.py" ):
        path = src / relative
        if not path.exists(): print( f"   {relative}: not there" ); continue
        lines = path.read_text( encoding="utf-8" ).splitlines()
        for number, line in enumerate( lines, 1 ):
            if re.match( r"class NotificationType\b", line ):
                values = []
                for following in lines[ number: ]:
                    if following.strip() == "" and values: break
                    found = re.match( r"\s+[A-Z_]+\s*=\s*[\"']([a-z_]+)[\"']", following )
                    if found: values.append( found.group( 1 ) )
                    elif values and not following.startswith( " " ): break
                print( f"   {relative}:{number}: {len( values )} values: {', '.join( values )}" )

    print( "\n== D. every other file under src that lists the types (not rnd, not built files)" )
    others = 0
    for path in sorted( src.rglob( "*" ) ):
        text = str( path )
        if not path.is_file() or path.suffix not in SUFFIXES or any( part in text for part in SKIPPED ): continue
        relative = str( path.relative_to( src ) )
        if relative in named: continue
        found = [ ( number, line.strip() ) for number, line in enumerate( path.read_text( encoding="utf-8", errors="replace" ).splitlines(), 1 ) if QUOTED_PAIR.search( line ) ]
        for number, line in found:
            others += 1
            print( f"   {relative}:{number}: {line[ :150 ]}" )
    print( f"   {others} lines in files the ticket does not name" )
    return 0

if __name__ == "__main__":
    sys.exit( main( sys.argv[ 1: ] ) )
