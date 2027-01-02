#!/usr/bin/env python3
"""
Trust gate: every planning task of this root, finished or not, as one list. Zero tokens.

    python3 src/captures/tg_planning_task_list.py            # print the list
    python3 src/captures/tg_planning_task_list.py --write    # write src/rnd/v0.0.1/trust-gate/planning-task-list.md
    python3 src/captures/tg_planning_task_list.py --check    # exit 1 while that file differs from what the pages give

The list is a view, never a second record. It is read from the trust gate's status page (`00-status.md`: the rows of
"Outstanding actions" and the session log) and its register (`01-design.md`: the decisions and the open items). A row is
finished when its number is struck on the status page; an item when its key is struck in the register. Two things are
typed here and nowhere else, and are corrected here when they change: the stages' table (`STAGES`), and which band of
work each open row belongs to (`BANDS`). An open row that `BANDS` does not name is listed under "Not yet placed", so a
new row is never lost.
"""
import argparse, os, re, sys

HERE     = os.path.dirname( os.path.abspath( __file__ ) )
CHECKOUT = os.path.dirname( os.path.dirname( HERE ) )
ROOT     = os.path.join( CHECKOUT, "src/rnd/v0.0.1/trust-gate" )
TARGET   = os.path.join( ROOT, "planning-task-list.md" )

STAGES = [   # stage, what it is, its plan, where it stands
    ( "1", "The plain reader: a command line read into acts", "plans/2026.12.15-plan-stage-1-the-plain-reader.md", "ruled, planned, reviewed, built; stop passed 2026-12-16" ),
    ( "2", "The rules that read acts: five rules", "plans/2026.12.15-plan-stage-2-the-rules-that-read-acts.md", "ruled, planned, reviewed, built; stop passed 2026-12-16" ),
    ( "3", "The box: the launch line, its lists, how it is stopped", "plans/2026.12.16-plan-stage-3-the-box.md", "ruled, planned, reviewed, built; stop passed 2026-12-17; not switched on" ),
    ( "—", "The first plan, of the full act reader", "plans/2026.12.14-plan-stage-1-the-act-reader.md", "reviewed and revised; set aside 2026-12-15 when the reader was simplified; its corpus phase was built, the rest is kept and not built" ),
]
BANDS = [
    ( "Before the box is switched on (this closes the gap)", [ 103, 101, 100, 96, 99, 87, 97, 104, 55, 85, 118, 73, 77, 133, 134, 135, 31 ] ),
    ( "Before the reader is set to `acts`",                   [ 102, 109, 111, 112, 84, 98, 105, 106, 90, 95, 76, 13, 25 ] ),
    ( "With a later stage, or waiting on something outside this root", [ 71, 107, 119, 120, 121, 122, 123, 108, 110, 94, 27, 6, 61, 35, 91, 51 ] ),
    ( "Housekeeping, with no gate",                           [ 47, 75, 83, 60, 42, 64, 66 ] ),
]
OPENING = "2026-12-13"   # the six opening rulings, whose register rows name no date (the status page: "TG-Decision-1 to TG-Decision-6 ruled 2026-12-13")
ITEM_NEEDS = {   # what planning each open register item still needs, in words; typed here
    "TG-Item-3":  "three sittings and the switch: a manager's merge (row 87), the snapshot before a discard (row 71), the run of a real engine boxed under the kernel (row 55), then the ruling that switches the box on",
    "TG-Item-4":  "ruled 2026-12-21, three for three as recommended; the recording is owed (row 108): the reference, the seam's amendment, one field in the contract on its own click, a handoff to the kernel's root, one small change for the builder; no stage of its own",
    "TG-Item-5":  "not begun, and waits on the kernel's ticket store and a lupin ticket (row 6): a narrative, a walk-through, a plan, its review",
    "TG-Item-6":  "not begun: the corpus exists and is checked; the four measures and the bar are a narrative and a walk-through, after the judge",
    "TG-Item-10": "not begun, and waits on the kernel's ticket store: each rule's acts, mode, text and key walked; the lock list in the bounds; a plan, its review",
    "TG-Item-11": "not begun, and can start: a narrative, a walk-through, a second function in the contract by its own revision, a plan, its review; the kernel's phase 8 needs it",
    "TG-Item-12": "not begun, and waits on the box being on and on a count of live refusals (row 51)",
    "TG-Item-13": "not begun, and waits on the box being on and on a capture on each engine",
}


def clean( text ): return re.sub( r"\s+", " ", text.replace( "~~", "" ).replace( "**", "" ) ).strip()


def shorten( text, limit=210 ):
    """The first sentence of a cell, without marks, at most `limit` characters."""
    text  = clean( text )
    match = re.search( r"(?<=[a-z0-9`)\"'])[.:;] (?=[A-Z(`])", text )
    if match and 40 <= match.start() <= limit: text = text[ : match.start() ]
    return text if len( text ) <= limit else text[ : limit - 1 ].rsplit( " ", 1 )[ 0 ] + "…"


def read_rows( status ):
    """Return [ ( number, finished, title, who, needed by, last date named ) ] in the page's order."""
    rows = []
    for line in status.split( "\n" ):
        match = re.match( r"^\| (~~)?(\d+)(~~)? \| ", line )
        if not match: continue
        cells = line.strip().strip( "|" ).split( " | " )
        dates = re.findall( r"20\d\d-\d\d-\d\d", line )
        rows.append( ( int( match.group( 2 ) ), bool( match.group( 1 ) ), shorten( cells[ 1 ] ), clean( cells[ 2 ] )[ :70 ] if len( cells ) > 2 else "",
                       clean( cells[ 4 ] )[ :110 ] if len( cells ) > 4 else "", dates[ -1 ] if dates else "" ) )
    return rows


def read_register( design ):
    """Return ( decisions [ ( key, name, first date ) ], items [ ( key, finished, name, state ) ] )."""
    decisions, items = [], []
    for line in design.split( "\n" ):
        cells = line.strip().strip( "|" ).split( " | " )
        key   = clean( cells[ 0 ] ) if cells else ""
        if re.fullmatch( r"TG-Decision-\d+", key ):
            ruled      = re.search( r"[Rr]uled (20\d\d-\d\d-\d\d)", line ) or re.search( r"(20\d\d-\d\d-\d\d)", line )
            amendments = len( re.findall( r"\*\*Amended ", line ) )
            decisions.append( ( key, clean( cells[ 1 ] ), ruled.group( 1 ) if ruled else OPENING, amendments ) )
        elif re.fullmatch( r"TG-Item-\d+", key ):
            state = clean( cells[ -1 ] )
            items.append( ( key, cells[ 0 ].strip().startswith( "~~" ), clean( cells[ 1 ] ), shorten( state[ state.rfind( "resolved:" ) : ] if "resolved:" in state else state, 230 ) ) )
    return decisions, items


def read_sessions( status ):
    """Return [ ( date and session, what it did ) ] from the session log, oldest first."""
    log = status[ status.index( "## Session log" ) : ]
    found = re.findall( r"^- \*\*(20\d\d-\d\d-\d\d[^*]*)\*\* · \*\*(.+?)\*\*", log, flags=re.M )
    return [ ( clean( when ), shorten( what, 230 ) ) for when, what in reversed( found ) ]


def build( status, design ):
    rows, ( decisions, items ), sessions = read_rows( status ), read_register( design ), read_sessions( status )
    by_number = { row[ 0 ]: row for row in rows }
    open_rows, done_rows = [ row for row in rows if not row[ 1 ] ], [ row for row in rows if row[ 1 ] ]
    box  = lambda finished: "[x]" if finished else "[ ]"
    out  = [ "# Trust gate · every planning task, finished or not", "",
             "**A view, never a second record.** Printed by `src/captures/tg_planning_task_list.py --write` from the status page and the register of this folder; never edited by hand. `[x]` is finished, `[ ]` is not. A row's number is its number in \"Outstanding actions\" (\"trust-gate row N\").", "",
             "> **THE GAP.** Until the box is switched on, nothing stops a persona from removing or overwriting what lies outside its own worktree; the gate refuses only what it can prove. The box is built and is not switched on.", "",
             "## The count", "",
             "| | Finished | Not finished | All |", "|---|---|---|---|",
             f"| Stages planned and built | {sum( 'stop passed' in stage[ 3 ] for stage in STAGES )} | 0 | {sum( stage[ 0 ] != '—' for stage in STAGES )} |",
             f"| Decisions ruled | {len( decisions )} | | {len( decisions )} |",
             f"| Register items | {sum( item[ 1 ] for item in items )} | {sum( not item[ 1 ] for item in items )} | {len( items )} |",
             f"| Rows of \"Outstanding actions\" | {len( done_rows )} | {len( open_rows )} | {len( rows )} |",
             f"| Planning sessions in the session log | {len( sessions )} | | {len( sessions )} |", "",
             "## 1. The stages", "", "| | Stage | What | Plan | Where it stands |", "|---|---|---|---|---|" ]
    out += [ f"| {box( 'stop passed' in where )} | {stage} | {what} | `{plan}` | {where} |" for stage, what, plan, where in STAGES ]
    out += [ "", "## 2. The decisions ruled", "", "| | Decision | First ruled | Amendments its register row records |", "|---|---|---|---|" ]
    out += [ f"| [x] | {name} ({key}) | {when} | {amendments if amendments else 'none'} |" for key, name, when, amendments in decisions ]
    out += [ "", "## 3. The register's items", "", "Each open item is a whole piece of planning: a narrative, Rick's rulings, a plan, its cascaded review.", "",
             "| | Item | What planning it still needs, or how it closed |", "|---|---|---|" ]
    out += [ f"| {box( finished )} | {name} ({key}) | {state if finished else ITEM_NEEDS.get( key, state )} |" for key, finished, name, state in items ]
    out += [ "", f"## 4. Open rows, by what they hold up ({len( open_rows )})", "" ]
    placed = set()
    for title, numbers in BANDS:
        here = [ by_number[ number ] for number in numbers if number in by_number and not by_number[ number ][ 1 ] ]
        placed.update( row[ 0 ] for row in here )
        if not here: continue
        out += [ f"### {title}", "", "| | Row | Task | Whose | Needed by |", "|---|---|---|---|---|" ]
        out += [ f"| [ ] | {number} | {task} | {who} | {needed} |" for number, _, task, who, needed, _ in here ] + [ "" ]
    rest = [ row for row in open_rows if row[ 0 ] not in placed ]
    if rest:
        out += [ "### Not yet placed", "", "| | Row | Task | Whose | Needed by |", "|---|---|---|---|---|" ]
        out += [ f"| [ ] | {number} | {task} | {who} | {needed} |" for number, _, task, who, needed, _ in rest ] + [ "" ]
    out += [ f"## 5. Finished rows ({len( done_rows )})", "", "| | Row | Task | Last dated |", "|---|---|---|---|" ]
    out += [ f"| [x] | {number} | {task} | {when} |" for number, _, task, _, _, when in sorted( done_rows ) ]
    out += [ "", f"## 6. The sessions in the session log ({len( sessions )})", "", "| | When | What it did |", "|---|---|---|" ]
    out += [ f"| [x] | {when} | {what} |" for when, what in sessions ]
    return "\n".join( out ) + "\n"


def main():
    parser = argparse.ArgumentParser( description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter )
    parser.add_argument( "--write", action="store_true" ); parser.add_argument( "--check", action="store_true" )
    arguments = parser.parse_args()
    text = build( open( os.path.join( ROOT, "00-status.md" ), encoding="utf-8" ).read(), open( os.path.join( ROOT, "01-design.md" ), encoding="utf-8" ).read() )
    if arguments.check:
        same = os.path.exists( TARGET ) and open( TARGET, encoding="utf-8" ).read() == text
        print( "planning-task-list.md is current" if same else "planning-task-list.md differs from the pages: run with --write" ); sys.exit( 0 if same else 1 )
    if arguments.write:
        with open( TARGET, "w", encoding="utf-8" ) as file: file.write( text )
        print( "written: " + os.path.relpath( TARGET, CHECKOUT ) )
    else: print( text, end="" )


if __name__ == "__main__":
    main()
