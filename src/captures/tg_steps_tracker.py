#!/usr/bin/env python3
"""
Trust gate: the steps from here to the finished trust gate, in four groups, as one checklist. Zero tokens.

    python3 src/captures/tg_steps_tracker.py            # print the checklist
    python3 src/captures/tg_steps_tracker.py --write    # write src/rnd/v0.0.1/trust-gate/steps-tracker.md
    python3 src/captures/tg_steps_tracker.py --check    # exit 1 while that file differs from what the pages give

The checklist is a view, never a second record. A step that names rows is done when every one of them is struck: a
trust-gate row on the trust gate's status page, a kernel row on the kernel's, which is only read. A step that no row
can prove (a build, a run, a ruling) is done when its date is typed in `STEPS` here, by the session that saw it done,
and the checklist says so beside it. The steps, their order and what each waits on are typed here and nowhere else.
Made 2026-12-18 on Rick's word, to follow the work until Monday evening, 2026-12-21, and after.
"""
import argparse, os, re, sys

HERE     = os.path.dirname( os.path.abspath( __file__ ) )
CHECKOUT = os.path.dirname( os.path.dirname( HERE ) )
ROOT     = os.path.join( CHECKOUT, "src/rnd/v0.0.1/trust-gate" )
TARGET   = os.path.join( ROOT, "steps-tracker.md" )

# Who can move a step before Monday evening, 2026-12-21. Planning's reading on 2026-12-18, corrected here as it changes.
PLANNING = "planning, now"
RICK     = "Rick and the development server"
RADIO    = "Mr. Radio, from Monday 10:00"
KERNEL   = "the kernel's builder, paused on Rick's word"
KROOT    = "the kernel's root"
LATER    = "not before Monday evening"

# id, the step, whose it is, trust-gate rows, kernel rows, who can move it by Monday evening, what it waits on, done by hand (a date) or None
STEPS = [
    ( "A", "Switch the box on, which closes the gap", [
        ( "A1", "The configuration change ticket is filed at P1 and promoted to P0", "planning, the kernel builder's persona, Rick", [ 100 ], [], PLANNING, "", None ),
        ( "A2", "The ticket's change is made on the development server and promoted to the test VM; the line is checked there", "lupin's writer on the development server, Rick, then planning", [ 101 ], [], RICK, "the ticket copier's copy of the row; the promotion", None ),
        ( "A3", "The kernel stops running git in a boxed persona's worktree", "the kernel's root and its builder", [ 85 ], [], KERNEL, "the kernel's root has not carried it into its page", None ),
        ( "A4", "The ruling on a manager's merge is recorded: the kernel lands; the hold on the working branch is ruled again (the file's hold was measured not to hold) and recorded", "planning, Rick", [ 97, 104 ], [], PLANNING, "", None ),
        ( "A5", "The hold on the folder of branches is built, and its stop passes; planning's box agreement points at the new reference (row 113)", "Mr. Radio, planning", [ 117 ], [], RADIO, "Mr. Radio's offer, planning's runs and Rick's word on the stop (row 117); he began 2026-12-21, 18:46", None ),
        ( "A6", "The kernel's test tier is run with the box on", "the kernel's builder", [], [], KERNEL, "A2, or the same line set in the test VM's own file", "2026-12-30" ),
        ( "A7", "The install script gains its two checks, and bubblewrap is on every host that runs the kernel", "the kernel's root", [], [ 404 ], KROOT, "", None ),
        ( "A7a", "The engine's machine-wide folder, `~/.gemini/config`, is held read-only in the box: the one known way out (ruled 2027-01-01, row 133)", "Mr. Radio, planning, Rick at the stop", [ 133 ], [], RADIO, "planning's amendment, reference and comparison; the stop; one boxed engine run", None ),
        ( "A7b", "The other ways out the review of the hold showed are closed or dismissed: two ruled and being built, one waiting on a measure (row 135)", "Mr. Radio, planning, Rick", [ 135 ], [], RADIO, "the build's stop; Mr. Radio's measure of the engine's own state folder, then Rick", None ),
        ( "A8", "Rick's ruling strikes the gap, for Antigravity personas", "Rick", [ 31, 134 ], [], LATER, "A7a and A7b, as he ruled on 2027-01-01 (row 134)", None ),
        ( "A9", "Claude Code's state folders inside the box; gates a boxed Claude Code persona only, not A8", "planning", [ 77 ], [], PLANNING, "", None ),
    ] ),
    ( "B", "Set the reader to `acts`", [
        ( "B1", "The ruling on a bare redirection is recorded", "planning", [ 98 ], [], PLANNING, "", None ),
        ( "B2", "The bare redirection is built into the plain reader, and its stop passes; planning's agreement script points at the new reference (row 106, done 2026-12-21)", "Mr. Radio, planning", [ 112 ], [], RICK, "the filed run of the rules agreement after the commit; Rick's word on the stop", None ),
        ( "B2a", "Three more forms of a redirection that no act carries are ruled and recorded (row 105)", "Rick, then planning", [ 105 ], [], PLANNING, "", None ),
        ( "B2b", "The three forms are built into the plain reader with the hold's build, and the stop passes; planning's reader agreement points at the new reference (row 113)", "Mr. Radio, planning", [ 117 ], [], RADIO, "the same stop as A5 (row 117)", None ),
        ( "B3", "The seven good cases the kernel's present gate matches are judged", "planning", [ 90 ], [], PLANNING, "", None ),
        ( "B4", "The parser's two libraries are in the kernel's environment on each host", "Mr. Radio; Rick for the development server", [ 13 ], [], RADIO, "", None ),
        ( "B5", "The comparison of the two readers and the canary are written; the canary run once on the test VM", "planning", [ 25 ], [], PLANNING, "", None ),
        ( "B6", "When the reader goes to `acts` is ruled: on the test VM, after the kernel's git fix, the builder's stop and the canary (row 109)", "planning, Rick", [ 109 ], [], RICK, "", None ),
        ( "B7", "The reader's ticket is reworded from `observe` to `acts` and held; the canary passes on AGY 1.6.1", "planning, Mr. Radio", [ 102, 111 ], [], PLANNING, "the push; Rick's word for the canary's run", None ),
        ( "B8", "The reader is set to `acts` on the test VM", "Rick", [], [], LATER, "B2, B7, and the kernel's git in a persona's worktree (A3)", "2026-12-30" ),
    ] ),
    ( "C", "The relocation into lupin, with the kernel (`src/lupin_trust_gate/`); the kernel's milestones, read from its page", [
        ( "C1", "The vetting stage's stop (the kernel's build phase 7): 3 of 6 sections merged on 2026-12-17", "the kernel's builder, Rick", [], [ 384, 55 ], KERNEL, "Rick's go for the paused build", None ),
        ( "C2", "The convention-kit port's stop (build phase 8): no plan written", "the kernel's root and its builder", [], [ 168, 329, 362, 399, 418 ], LATER, "C1", None ),
        ( "C3", "The proof workload: one persona by voice for one working day (its decisions were ruled 2026-12-21, kernel row 352; the day itself is not run)", "the kernel's root, Rick", [], [], LATER, "C2", None ),
        ( "C4", "The relocation itself: both packages run from lupin, the kernel's eight gates green again", "the kernel's builder", [], [ 89, 126, 127, 128, 130, 131, 184, 385, 398 ], LATER, "C3", None ),
    ] ),
    ( "D", "What is left of the trust gate after that; each a narrative, Rick's rulings, a plan and its review", [
        ( "D1", "The file rule; the kernel's phase 8 needs it: narrated 2026-12-18, three decisions and one short turn on a real engine wait on Rick (row 107); then a plan", "planning, then Rick", [ 107 ], [], RICK, "Rick's allowance of the turn, then a sitting", None ),
        ( "D2", "Scope from the kernel's records: ruled and recorded 2026-12-21, four for four (row 108); one condition for the kernel's builder, told by handoff (row 110); no stage of its own", "planning; the kernel's root and its builder", [ 108, 110 ], [], KROOT, "the kernel's root takes up the handoff", None ),
        ( "D3", "The rules that ask, a third stage", "planning", [ 94, 27 ], [], LATER, "the kernel's ticket store", None ),
        ( "D4", "The judge, as an ask category of lupin's prediction engine", "planning; Rick for the lupin ticket", [ 6 ], [], LATER, "the kernel's ticket store; a lupin ticket", None ),
        ( "D5", "The evaluation corpus's four measures and the promotion bar", "planning, then Rick", [], [], LATER, "D4", None ),
        ( "D6", "Typed verbs for the frequent operations", "planning", [ 51 ], [], LATER, "the box on (A8); a count of live refusals", None ),
        ( "D7", "Running exactly the words that were approved", "planning", [], [], LATER, "the box on (A8); a capture on each engine", None ),
    ] ),
]


def read_struck( path ):
    """Return { row number: whether it is struck } for every row of a status page's tables."""
    struck = {}
    for line in open( path, encoding="utf-8" ).read().split( "\n" ):
        match = re.match( r"^\| (~~)?(\d+)(~~)? \| ", line )
        if match: struck[ int( match.group( 2 ) ) ] = bool( match.group( 1 ) )
    return struck


def judge_step( step, ours, kernels ):
    """Return ( done, how it is known ) for one step."""
    _, _, _, tg_rows, kernel_rows, _, _, by_hand = step
    if by_hand: return True, f"typed in the script, {by_hand}"
    named = [ ( "trust-gate row", n, ours.get( n ) ) for n in tg_rows ] + [ ( "kernel row", n, kernels.get( n ) ) for n in kernel_rows ]
    if not named: return False, "no row: marked in the script when seen done"
    left = [ f"{kind} {n}" + ( " (not found)" if state is None else "" ) for kind, n, state in named if not state ]
    if left: return False, "open: " + ", ".join( left )
    return True, "struck: " + ", ".join( f"{kind} {n}" for kind, n, _ in named )


def render():
    """Return the checklist as markdown, from the two status pages and `STEPS`."""
    ours    = read_struck( os.path.join( ROOT, "00-status.md" ) )
    kernels = read_struck( os.path.join( CHECKOUT, "src/rnd/v0.0.1/00-status.md" ) )
    judged  = [ ( key, name, [ ( step, ) + judge_step( step, ours, kernels ) for step in steps ] ) for key, name, steps in STEPS ]
    out = [ "# Trust gate · the steps from here, in four groups", "",
            "**A view, never a second record.** Printed by `src/captures/tg_steps_tracker.py --write` from the two status pages and the script's own list of steps; never edited by hand. `[x]` is done, `[ ]` is not. Made 2026-12-18 to follow the work until Monday evening, 2026-12-21, and after.", "",
            "> **THE GAP.** Until the box is switched on, nothing stops a persona from removing or overwriting what lies outside its own worktree; the gate refuses only what it can prove. The box is built and is not switched on.", "",
            "## The count", "", "| Group | Done | Left | All |", "|---|---|---|---|" ]
    for key, name, steps in judged:
        done = sum( 1 for _, finished, _ in steps if finished )
        out.append( f"| {key}. {name.split( ';' )[ 0 ].split( ',' )[ 0 ]} | {done} | {len( steps ) - done} | {len( steps )} |" )
    every = [ entry for _, _, steps in judged for entry in steps ]
    done  = sum( 1 for _, finished, _ in every if finished )
    out.append( f"| **All four** | **{done}** | **{len( every ) - done}** | **{len( every )}** |" )
    movers = [ ( step[ 0 ], step[ 5 ] ) for step, finished, _ in every if not finished and step[ 5 ] != LATER ]
    out += [ "", "## What can move before Monday evening", "", "Planning's reading of who can act, typed in the script; it promises nothing.", "" ]
    for who in ( PLANNING, RICK, RADIO, KERNEL, KROOT ):
        ids = [ key for key, mover in movers if mover == who ]
        if ids: out.append( f"- **{who[ 0 ].upper() + who[ 1: ]}:** {', '.join( ids )}" )
    for key, name, steps in judged:
        out += [ "", f"## {key}. {name[ 0 ].upper() + name[ 1: ]}", "", "| | Step | What | Whose | By Monday evening | Waits on | How it is known |", "|---|---|---|---|---|---|---|" ]
        for step, finished, how in steps:
            out.append( f"| [{'x' if finished else ' '}] | {step[ 0 ]} | {step[ 1 ]} | {step[ 2 ]} | {'done' if finished else step[ 5 ]} | {step[ 6 ] or 'nothing'} | {how} |" )
    return "\n".join( out ) + "\n"


def main():
    parser = argparse.ArgumentParser( description="The trust gate's steps from here, as a checklist." )
    parser.add_argument( "--write", action="store_true", help="write steps-tracker.md" )
    parser.add_argument( "--check", action="store_true", help="exit 1 while steps-tracker.md differs" )
    args = parser.parse_args()
    text = render()
    if args.write:
        open( TARGET, "w", encoding="utf-8" ).write( text )
        print( f"written: {os.path.relpath( TARGET, CHECKOUT )}" )
    elif args.check:
        current = open( TARGET, encoding="utf-8" ).read() if os.path.exists( TARGET ) else ""
        if current != text:
            print( "steps-tracker.md differs from what the pages give: run --write" ); sys.exit( 1 )
        print( "steps-tracker.md is current" )
    else:
        sys.stdout.write( text )


if __name__ == "__main__":
    main()
