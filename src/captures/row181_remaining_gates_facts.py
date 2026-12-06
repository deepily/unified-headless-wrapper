#!/usr/bin/env python3
"""row181_remaining_gates_facts.py: what remains of the Single persona kernel MVP (Phase 1) after
Kernel-4, counted from this checkout (row 181 of "Outstanding actions").

    python3 src/captures/row181_remaining_gates_facts.py > src/captures/out/row181-remaining-gates-facts-<host>-<date>.txt

Read-only, zero tokens, a few seconds. It reads this checkout (and, for block H, lupin's) and writes nothing, and prints eight blocks:

  A  the acceptance tests the record files at Kernel-5, Kernel-6, Kernel-7 and Kernel-8, from
     t19_acceptance_phase_check.sh (the owning spec's cell and the Phase 1 spec's), each with the
     spec row that last words it (file, line, first cell)
  B  the lines of the two stage plans that name what they left to later stages
  C  the rows of "Outstanding actions" still open before each of those gates, from
     kernel8_planning_countdown.py
  D  for each row the narrative weighs: struck or open, and its "Needed by" cell
  E  what is built: which modules of phases 4 to 8 exist under src/uhw_kernel/, the count of test
     files, and the headings of BUILD.md's newest entries
  F  the two stage plans' sizes: lines, phases named, open decisions
  G  planning's reading of the phase that proves each test, under the rule of 2026-11-30 (inferred)
  H  whether lupin's checkout, where the host has one, names the ticket store (read, not run)
"""
import pathlib, re, subprocess, sys

REPO     = pathlib.Path( __file__ ).resolve().parents[ 2 ]
RND      = REPO / "src/rnd/v0.0.1"
SPECS    = RND / "specs"
STATUS   = RND / "00-status.md"
KERNEL   = REPO / "src/uhw_kernel"
PLANS    = [ RND / "plans/2026.11.30-plan-stage-1-kernel-1-and-kernel-2.md", RND / "plans/2026.12.02-plan-stage-2-kernel-3-and-kernel-4.md" ]
REVIEWED = [ RND / "plans/reviews/stage-1/2026.12.01-plan-stage-1-kernel-1-and-kernel-2-reviewed.md", RND / "plans/reviews/stage-2/2026.12.02-plan-stage-2-kernel-3-and-kernel-4-reviewed.md" ]
GATES    = [ "Kernel-5", "Kernel-6", "Kernel-7", "Kernel-8" ]
ROWS     = [ 181, 25, 221, 121, 166, 179, 167, 13, 14, 213, 117, 178, 85, 53, 200, 249, 250, 251 ]
MODULES  = [ "notifications.py", "turn_end.py", "log/sweep.py", "gate.py", "shim/jetski_family_hook.py", "vetting.py", "provision.py", "first_turn.py", "respin.py", "lupin_compat.py", "interrupt_exit.py" ]
TEST_ID  = r"[A-Z][A-Za-z]+-\d+[a-z]?"

def run( *command ):
    return subprocess.run( [ str( c ) for c in command ], capture_output=True, text=True, cwd=REPO ).stdout

def sort_key( test ):
    family, number = test.split( "-" )
    return ( family, int( re.sub( r"\D", "", number ) ) )

def find_last_spec_rows( wanted ):
    """The acceptance-table row that last words each test: the newest amendment wins, then the later line."""
    rows = {}
    for path in sorted( SPECS.glob( "*.md" ) ):
        heading = "body"
        for number, line in enumerate( path.read_text( encoding="utf-8" ).splitlines(), 1 ):
            if line.startswith( "## " ): heading = line[ 3: ].strip()
            match = re.match( r"^\| \**(" + TEST_ID + r")\** \| (.*)\|\s*$", line )
            if match and match.group( 1 ) in wanted:
                date = re.match( r"Amendment \((\d{4}-\d{2}-\d{2})", heading )
                key  = ( date.group( 1 ) if date else path.name[ :10 ].replace( ".", "-" ), number )
                if match.group( 1 ) not in rows or key >= rows[ match.group( 1 ) ][ 0 ]:
                    rows[ match.group( 1 ) ] = ( key, path.name, number, match.group( 2 ).split( " | " )[ 0 ].strip() )
    return rows

def print_census():
    print( "== A. Acceptance tests the record files at each remaining gate ==" )
    check = run( REPO / "src/captures/t19_acceptance_phase_check.sh" )
    tests = {}
    for line in check.splitlines():
        cells = [ c.strip() for c in line.split( " | " ) ]
        if len( cells ) == 5 and re.fullmatch( TEST_ID, cells[ 0 ] ): tests[ cells[ 0 ] ] = cells[ 1: ]
    print( f"tests in the checker's census: {len( tests )}" )
    summary = [ l for l in check.splitlines() if l.startswith( "summary" ) ]
    print( "checker:", summary[ 0 ] if summary else "no summary line" )
    def names( test, gate ):
        """True when the owning spec's cell or the Phase 1 spec's files the test at the gate itself, not before or after it."""
        cell = tests[ test ][ 0 ] + " " + tests[ test ][ 1 ]
        return bool( re.search( gate + r"\b", cell ) ) and not re.search( r"(after|before) " + gate + r"\b", cell )
    wanted = { t for t in tests if any( names( t, g ) for g in GATES ) }
    beside = sorted( t for t, c in tests.items() if re.search( r"(after|before) Kernel-[5678]\b", c[ 0 ] + " " + c[ 1 ] ) )
    last   = find_last_spec_rows( wanted )
    for gate in GATES:
        here  = sorted( ( t for t in wanted if names( t, gate ) ), key=sort_key )
        whole = [ t for t in here if not re.search( r"Kernel-3; the roll", tests[ t ][ 0 ] ) ]
        print( f"\n{gate}: {len( here )} tests named; {len( whole )} without Console-2, whose roll alone stands here" if len( whole ) != len( here ) else f"\n{gate}: {len( here )} tests named" )
        for test in here:
            spec_cell, phase1_cell, _, verdict = tests[ test ]
            where = f"{last[ test ][ 1 ]}:{last[ test ][ 2 ]}" if test in last else "no table row found"
            gist  = last[ test ][ 3 ][ :150 ] if test in last else ""
            print( f"  {test:13} spec cell: {spec_cell[ :60 ]} | Phase 1 spec: {phase1_cell[ :40 ]} | {verdict}" )
            print( f"  {'':13} {where} | {gist}" )
    print( "\nfiled before or after one of these gates, and so not counted at it:", ", ".join( f"{t} ({tests[ t ][ 0 ][ :40 ]})" for t in beside ) )
    families = {}
    for test in wanted: families.setdefault( test.split( "-" )[ 0 ], [] ).append( test )
    print( "\nfamilies touched:", ", ".join( f"{f} {len( families[ f ] )}" for f in sorted( families ) ) )

def print_left_over():
    print( "\n== B. What the two stage plans left to later stages ==" )
    for plan in PLANS:
        lines   = plan.read_text( encoding="utf-8" ).splitlines()
        inside  = False
        print( f"\n{plan.relative_to( REPO )} ({len( lines )} lines)" )
        for number, line in enumerate( lines, 1 ):
            if re.match( r"^#{2,3} ", line ): inside = bool( re.search( r"later stages|Left to later", line ) )
            if inside and line.strip(): print( f"  {number}: {line[ :330 ]}" )

def print_countdown():
    print( "\n== C. Rows still open before each remaining gate (kernel8_planning_countdown.py) ==" )
    section = None
    for line in run( sys.executable, REPO / "src/captures/kernel8_planning_countdown.py" ).splitlines():
        if line.startswith( "**" ) and "rows left" in line: print( line )
        if line.startswith( "## " ):
            section = line
            if re.search( r"Kernel-[5678]|cascaded review|builder now", line ): print( line )
        elif line.startswith( "- [ ]" ) and section and re.search( r"Kernel-[5678]|cascaded review", section ): print( "  " + line[ :230 ] )

def print_rows():
    print( "\n== D. The rows the narrative weighs: state and \"Needed by\" ==" )
    lines = STATUS.read_text( encoding="utf-8" ).splitlines()
    for row in ROWS:
        found = [ ( n, l ) for n, l in enumerate( lines, 1 ) if re.match( rf"^\| (~~)?\**{row}\**(~~)? \|", l ) ]
        if not found: print( f"  row {row}: not found as a table row" ); continue
        number, line = found[ 0 ]
        cells  = [ c.strip() for c in line.strip().strip( "|" ).split( " | " ) ]
        struck = cells[ 0 ].startswith( "~~" )
        needed = cells[ 4 ][ :140 ] if len( cells ) > 4 else "?"
        state  = cells[ 5 ][ :70 ] if len( cells ) > 5 else "?"
        print( f"  row {row:3} status page line {number}: {'struck' if struck else 'open  '} | needed by: {needed} | state begins: {state}" )

def print_built():
    print( "\n== E. What is built (this checkout's src/uhw_kernel/) ==" )
    for module in MODULES:
        path = KERNEL / module
        print( f"  {module:28} {'present, ' + str( len( path.read_text( encoding='utf-8' ).splitlines() ) ) + ' lines' if path.exists() else 'absent'}" )
    print( f"  modules (*.py outside tests/): {len( [ p for p in KERNEL.rglob( '*.py' ) if 'tests' not in p.parts ] )}" )
    print( f"  test files (tests/test_*.py): {len( list( ( KERNEL / 'tests' ).glob( 'test_*.py' ) ) )}" )
    print( "  last commit touching src/uhw_kernel/:", run( "git", "log", "--oneline", "-1", "--", "src/uhw_kernel" ).strip()[ :110 ] )
    print( "  HEAD:", run( "git", "rev-parse", "--short", "HEAD" ).strip() )
    build = ( KERNEL / "BUILD.md" ).read_text( encoding="utf-8" ).splitlines()
    heads = [ ( n, l ) for n, l in enumerate( build, 1 ) if l.startswith( "## " ) ][ :4 ]
    for number, line in heads: print( f"  BUILD.md:{number}: {line[ :150 ]}" )
    for number, line in enumerate( build[ :40 ], 1 ):
        for figure in re.findall( r"\*\*(\d+ passed[^*]*)\*\*", line ): print( f"  BUILD.md:{number}: the builder's figure: {figure}" )

def print_plans():
    print( "\n== F. The two stage plans ==" )
    for path in PLANS + REVIEWED:
        lines     = path.read_text( encoding="utf-8" ).splitlines()
        phases    = sorted( set( re.findall( r"^#{2,3} Phase (\d+)", "\n".join( lines ), re.M ) ), key=int )
        start     = next( ( n for n, l in enumerate( lines ) if re.match( r"^#{2,3} Open decisions", l ) ), None )
        decisions = 0
        if start is not None:
            for line in lines[ start + 1: ]:
                if re.match( r"^## ", line ): break
                if re.match( r"^(\*\*|#{3,4} )Open decision \d+", line ): decisions += 1
        print( f"  {path.relative_to( RND )}: {len( lines )} lines; phase headings {phases or 'none'}; open decisions counted {decisions if start is not None else 'no such heading'}" )

READING = {   # planning's reading under the rule of 2026-11-30 (row 178); not in the record, and unruled
    "the rest of phase 4 (no new gate module; `log/sweep.py`)": "Contract-2:Kernel-7 half, Contract-7:Kernel-7 half, Inbox-4, Lifecycle-2, Lifecycle-3, Lifecycle-4, Lifecycle-5, Lifecycle-6, Log-2, Log-3, Voice-5",
    "phase 5, filed at Kernel-5, driving `gate.py`":            "Tools-3, Tools-4, Tools-5, Quota-11, TurnEnd-3",
    "phase 5, carried from Kernel-1 to Kernel-3":               "Contract-2:gate half, Contract-4, Mode-2:last clause, Pressure-6:the equality, Console-2:the tool call, Log-6:the tool call",
    "phase 6, filed at Kernel-5":                               "Broadcast-1, Broadcast-2, Contract-6:real engine half, Inbox-5, Interrupt-3, Log-5, Name-5, Pressure-5, Quota-5, Quota-6, Quota-9, TurnEnd-2, TurnEnd-5, TurnEnd-7",
    "phase 7 (vetting), carried from Kernel-1 and Kernel-2":    "Contract-8, Interrupt-4, Interrupt-5, Tools-2",
    "phase 8, carried from Kernel-2":                           "Bootstrap-1",
    "name a ticket in their own words":                         "Tools-4, Log-5",
}

def print_reading():
    print( "\n== G. Planning's reading of where each test is proved (the rule of 2026-11-30; inferred, unruled) ==" )
    for where, tests in READING.items():
        items = [ t.strip() for t in tests.split( "," ) ]
        print( f"  {len( items ):2} · {where}: {', '.join( items )}" )

def print_lupin( lupin=pathlib.Path( "/mnt/lupin-data/lupin" ) ):
    print( "\n== H. The ticket store in lupin's checkout (read, not run) ==" )
    if not ( lupin / "src/cosa" ).is_dir(): print( "  no lupin checkout at", lupin ); return
    print( "  lupin HEAD:", subprocess.run( [ "git", "-C", str( lupin ), "rev-parse", "--short=10", "HEAD" ], capture_output=True, text=True ).stdout.strip() )
    for needle in ( "/api/asks", "tool_approval", "ask_wait" ):
        hits = subprocess.run( [ "grep", "-rlF", "--include=*.py", needle, str( lupin / "src" ) ], capture_output=True, text=True ).stdout.split()
        print( f"  files under src/ naming {needle!r}: {len( hits )}" + ( " · " + ", ".join( h.replace( str( lupin ) + "/", "" ) for h in hits[ :4 ] ) if hits else "" ) )

if __name__ == "__main__":
    print( "row181_remaining_gates_facts.py · checkout", REPO )
    print_census(); print_left_over(); print_countdown(); print_rows(); print_built(); print_plans(); print_reading(); print_lupin()
