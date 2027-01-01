#!/usr/bin/env python3
"""The tracker for what remains of Phase 1 and after it (Rick, 2026-12-17, row 416 of "Outstanding actions").

A view, not a record: every row lives in "Outstanding actions" of 00-status.md. Each open row carries one milestone, as a
fixed word in square brackets at the head of its "Needed by" cell (`[relocation] the relocation …`); this script reads the
word and lists the open rows under each milestone, in the order of work. It replaces the countdown to Kernel-8 planning
(`kernel8_planning_countdown.py`, which reads 0 of 175 and is kept, unrun) and the phase chart.

    python3 src/captures/remaining_work_tracker.py            # print the tracker; writes nothing
    python3 src/captures/remaining_work_tracker.py --summary  # the same: the tracker is in the Countdown summary format
    python3 src/captures/remaining_work_tracker.py --all      # also list in full the rows that hold no milestone up
    python3 src/captures/remaining_work_tracker.py --readme   # refresh the tracker in the root README.md
    python3 src/captures/remaining_work_tracker.py --check    # fail when the tracker cannot be trusted (see check_tracker)

The Countdown summary format (Rick, 2026-12-08): whatever is wholly done is one line; what is listed is still owed.

The builder's work is not in the status page: its rows are in the task store, which planning does not read. So each build
milestone carries one line that planning copies from the builder's log, `src/uhw_kernel/BUILD.md`, at every opening
(ruling protocol, Section 2, step 8), in BUILD_LINES, with BUILD_LOG_READ_TO set to the heading time of the newest entry
read. `--check` fails while the log holds an entry newer than that. Zero tokens.
"""
import pathlib
import re
import sys

REPOSITORY = pathlib.Path( __file__ ).resolve().parents[ 2 ]
STATUS_PAGE = REPOSITORY / "src/rnd/v0.0.1/00-status.md"
BUILD_LOG = REPOSITORY / "src/uhw_kernel/BUILD.md"
README = REPOSITORY / "README.md"
README_BEGIN = "<!-- tracker:begin (written by src/captures/remaining_work_tracker.py --readme; do not edit by hand) -->"
README_END = "<!-- tracker:end -->"

# ( word, heading, what closes it, how it is shown ). The order is the order of work (Rick, 2026-12-17, as recommended).
# "listed": its open rows are listed. "counted": one line, with the count and the row numbers.
MILESTONES = [
    ( "now",        "Owed now: someone is waiting",                              "an answer, a click or a reading owed today, whatever milestone it falls under", "listed" ),
    ( "vetting",    "Phase 1 · the vetting stage's stop (build phase 7)",        "Vetting-1 to Vetting-9 green; Rick's stop", "listed" ),
    ( "pip",        "Phase 1 · the PiP port's stop (build phase 8)",             "its plan broken down, reviewed and built; the tests its plan names; Rick's stop", "listed" ),
    ( "proof",      "Phase 1 · the proof workload",                              "one AGY persona by voice for one working day on the test VM, no terminal attached", "listed" ),
    ( "relocation", "Phase 1 · the relocation into lupin, which closes Phase 1", "Kernel-1 to Kernel-8 green again, run from lupin", "listed" ),
    ( "handoff",    "The handoff to the AGY implementer (gate G1.5)",            "Convention-1 to Convention-9: an AGY implementer follows PiP on one kernel task", "listed" ),
    ( "move",       "Phase 2 · the fleet, the crew layer and the Move clock",    "the Move inventory run", "listed" ),
    ( "claude",     "Phase 3 · the Claude adapter",                              "Kernel-1 to Kernel-8 on Claude", "listed" ),
    ( "switch",     "Phase 4 and the switch-over",                               "the shadow on the development server, parity, the week, the soak", "listed" ),
    ( "delete",     "The Delete",                                                "one commit after the soak", "listed" ),
    ( "observe",    "Beside · the trust gate: a host set to `observe`",          "the trust gate's own root, `src/rnd/v0.0.1/trust-gate/00-status.md`; the kernel's rows that stand before it", "listed" ),
    ( "acts",       "Beside · the trust gate: a host set to `acts`",             "the trust gate's own root; the kernel's rows that stand before it", "listed" ),
    ( "box",        "Beside · the trust gate: the box switched on",              "the trust gate's own root; the kernel's rows that stand before it", "listed" ),
    ( "none",       "No milestone",                                              "tickets, host chores, standing rules and questions that hold nothing up", "counted" ),
    ( "check",      "To be struck once checked",                                 "done or overtaken by the record's own account; planning checks each before striking it", "counted" ),
]

# The milestones that make up Phase 1; the headline counts their open rows alone (Rick, 2026-12-30).
PHASE_ONE = ( "vetting", "pip", "proof", "relocation" )

# What is done before the first milestone, as one line.
DONE_LINE = "Phase 1 · planning and the build of Kernel-1 to Kernel-8 (build phases 1 to 6), and the kernel's side of the trust gate's contract (stage 7)"

# The builder's work, one line for each build milestone, copied by planning from the builder's log at every opening.
BUILD_LOG_READ_TO = "2027-01-01 02:30"
BUILD_LINES = {
    "vetting":    "all six sections built; the real engine's trial passed on its third run (offered commit `809ca99`; her figures). **Rick passed the stop, by voice to the builder, 2026-12-21 at about 18:12; her rows are closed** (her entry of 18:20). Left: the smoke after the switch to `vet`, which waits on lupin's implementer writing the `vet` line for the test VM and on Rick saying it is written; planning's own reading (row 419) and her three items (row 430). **The mini project of the two small gate changes (rows 424 and 425) is built and reviewed (her entry of 20:00: `9ee86a0` and `4c8bc27`; 21 met, 0 deviated; 3824 tests pass, 1 fails for a change of the trust gate's reader; her figures) **and checked by planning on 2026-12-30: as ruled, rows 424 and 425 struck**. **The failing test is rewritten as three and merged (her entry of 2026-12-30 12:22: `2dc0978`; the unit tier 3836 passed, 0 failed; her figures); row 434 struck.** She starts no trial of AGY 1.6.6 without Rick's word (row 436). **Her entry of 13:40: the install script's three checks are built and reviewed (`81e9d31`; row 439, item 2), the contract's revision 5 is in the kernel's records (`0e98a67`), the unit tier 3851 passed, 0 failed (her figures). The kernel's AGY sign-in reads lapsed under the service on AGY 1.6.6; Rick ruled the repair on 2026-12-30 (row 441: AGY's own token-storage variable, to the usage read and every engine), and it is not built.** The boxed test VM tier waits on it. **Her entry of 16:15: nothing built; she measured that a link left at the render's temporary name, or at `.agents`, lets a persona take over the gate's hook file (row 442)** **Her entry of 2026-12-31 12:32, by its heading: the forced vetting trial of AGY 1.6.7 passes (not read or checked by planning, row 448).**",
    "pip":        "**the plan was submitted on Rick's word (2026-12-21, 18:43) and its cascaded review is done but for one answer of Rick's** (her entry of 20:20: Sections AK to AP, about 140 findings, 2 foundational; the reviewed plan is `src/rnd/v0.0.1/plans/reviews/stage-8/2026.12.21-plan-stage-8-the-pip-port-reviewed.md`). Nothing is built. **Rick answered the held-message question by voice at about 21:00 (her entry of 21:10): no text in the log and no separate store, the notification system already holding it; his reason covers four kinds of message and not an operator's send or a kernel block, which planning brought back to him.** **Rick ruled it on 2026-12-30: the waiting messages are not kept and one card says which were lost; planning's answers to the review's questions are given (row 435).** Before the build: Rick's approval of the six section rows **Her entry of 2026-12-30 17:25: Rick said yes to the import at about 17:14; the plan's 11 rows are in her store and wait for his approval.** **From her entries of 2026-12-31 and 2027-01-01, read by planning by their headings only but for the newest two: Sections AK and AL and the first part of AM are built and reviewed and not merged; row 442's build and the repair of the leak are merged; the kernel's half of the machine-wide hook file is merged (00:10). The merge of the three parts waits for the builder's clone of PiP (row 428, Rick's run) and then for the skills list and its templates; her questions (12) to (62) wait for planning (row 448).** **Her entry of 2027-01-01 02:30, read in full: the hook file is made with one name from the start (merged `320de01`; the unit tier 4,007 passed, none failed, her figures); both halves of the box's change are live since 06:36 (`a2d00ff`); the reuse lookups of 518 older functions are not begun; the skills list is drafted, 22 skills in four groups, not built.**",
    "relocation": "not broken down; worked under lupin's own instructions, after the stop of build phase 8",
}


def read_rows():
    """Return { row number: ( struck, cells ) } from the status page's "Outstanding actions" table."""
    lines = STATUS_PAGE.read_text().split( "\n" )
    start = next( index for index, line in enumerate( lines ) if line.startswith( "## Outstanding actions" ) )
    end = next( index for index, line in enumerate( lines ) if index > start and line.startswith( "## " ) )
    rows = {}
    for line in lines[ start:end ]:
        match = re.match( r"\| (~~)?(\d+)(~~)? \|", line )
        if match:
            rows[ int( match.group( 2 ) ) ] = ( bool( match.group( 1 ) ), [ cell.strip() for cell in re.split( r"(?<!\\)\|", line )[ 1:-1 ] ] )
    return rows


def read_milestone( cells ):
    """Return the word at the head of a row's "Needed by" cell, the last but one, or None when it has none."""
    match = re.match( r"\[([a-z]+)\]", cells[ -2 ] )
    return match.group( 1 ) if match else None


def list_open_rows( rows ):
    """Return { word or None: [ row numbers ] } for the open rows."""
    listed = {}
    for row, ( struck, cells ) in sorted( rows.items() ):
        if not struck:
            listed.setdefault( read_milestone( cells ), [] ).append( row )
    return listed


def shorten_what( cells, width=150 ):
    """Return a row's "What" cell as one short plain line."""
    text = re.sub( r"\*\*|~~", "", cells[ 1 ] )
    return text if len( text ) <= width else text[ :width ].rsplit( " ", 1 )[ 0 ] + " …"


def read_newest_build_entry():
    """Return the heading time of the newest entry of the builder's log, 'YYYY-MM-DD HH:MM', or None when there is no log."""
    if not BUILD_LOG.exists():
        return None
    times = re.findall( r"^## (\d{4}-\d{2}-\d{2} \d{2}:\d{2})", BUILD_LOG.read_text(), re.MULTILINE )
    return max( times ) if times else None


def build_tracker( every=False ):
    """Return the tracker's lines: a milestone with no open row and no build line is one line."""
    rows = read_rows()
    listed = list_open_rows( rows )
    struck = sum( 1 for is_struck, _ in rows.values() if is_struck )
    counts = { word: len( listed.get( word, [] ) ) for word in PHASE_ONE }
    lines = [ f"**Phase 1: {sum( counts.values() )} rows open** (the vetting stage {counts[ 'vetting' ]}, the PiP port {counts[ 'pip' ]}, "
              f"the proof workload {counts[ 'proof' ]}, the relocation {counts[ 'relocation' ]}), and {len( listed.get( 'now', [] ) )} owed now. "
              f"On the whole page, every later phase included: {len( rows ) - struck} open, {struck} struck; the struck rows carry no milestone, "
              "so no count of them is Phase 1's alone. Whatever is wholly done is one line; what is listed is still owed. "
              "The rows are those of \"Outstanding actions\" in `src/rnd/v0.0.1/00-status.md`; the builder's own rows are in its task store, "
              f"and each build stage's line below is copied from its log (read to its entry of {BUILD_LOG_READ_TO}).", "",
              f"- **Done** · {DONE_LINE}", "" ]
    for word, heading, closes, shown in MILESTONES:
        mine, build_line = listed.get( word, [] ), BUILD_LINES.get( word )
        if not mine and not build_line:
            lines += [ f"- **No row open** · {heading}: {closes}", "" ]
        elif shown == "counted" and not every:
            lines += [ f"- **{len( mine )} rows** · {heading} ({closes}): " + ", ".join( str( row ) for row in mine ), "" ]
        else:
            lines += [ f"### {heading}", "", f"Closed by: {closes}. **{len( mine )} open.**", "" ]
            lines += [ f"- **The build:** {build_line}." ] if build_line else []
            lines += [ f"- [ ] **{row}** · {rows[ row ][ 1 ][ 2 ][ :60 ]} · {shorten_what( rows[ row ][ 1 ] )}" for row in mine ]
            lines.append( "" )
    return lines


def build_readme_block():
    """Return the README's block, between and including its two marker lines."""
    return "\n".join( [ README_BEGIN, "" ] + build_tracker() + [ README_END ] )


def check_tracker():
    """Return the faults: an open row with no milestone or an unknown one, a builder's entry not yet read, a README out of date."""
    listed = list_open_rows( read_rows() )
    words = { word for word, _, _, _ in MILESTONES }
    faults = [ f"open row {row} has no milestone word at the head of its \"Needed by\" cell" for row in listed.get( None, [] ) ]
    faults += [ f"open row {row} carries the unknown milestone [{word}]" for word in sorted( set( listed ) - words - { None } ) for row in listed[ word ] ]
    faults += [ f"BUILD_LINES names the unknown milestone {word}" for word in sorted( set( BUILD_LINES ) - words ) ]
    newest = read_newest_build_entry()
    if newest and newest > BUILD_LOG_READ_TO:
        faults.append( f"the builder's log has an entry of {newest}, newer than BUILD_LOG_READ_TO ({BUILD_LOG_READ_TO}): read it, then refresh BUILD_LINES" )
    text = README.read_text()
    if text.count( README_BEGIN ) != 1 or text.count( README_END ) != 1:
        faults.append( "the README does not hold the tracker's two marker lines once each" )
    elif text[ text.index( README_BEGIN ):text.index( README_END ) + len( README_END ) ] != build_readme_block():
        faults.append( "the README's tracker differs from what the status page gives: run --readme" )
    return faults


def write_readme():
    """Rewrite the README's block from the status page."""
    text = README.read_text()
    assert text.count( README_BEGIN ) == 1 and text.count( README_END ) == 1, "the README must hold the tracker's two marker lines once each"
    README.write_text( text[ :text.index( README_BEGIN ) ] + build_readme_block() + text[ text.index( README_END ) + len( README_END ): ] )


def main( arguments ):
    if "--check" in arguments:
        faults = check_tracker()
        print( "\n".join( faults ) if faults else "ok: every open row has a milestone, the builder's log is read, the README is current" )
        return 1 if faults else 0
    if "--readme" in arguments:
        write_readme()
        print( "README.md: the tracker is refreshed" )
        return 0
    print( "\n".join( [ "# What remains", "" ] + build_tracker( every="--all" in arguments ) ) )
    return 0


if __name__ == "__main__":
    sys.exit( main( sys.argv[ 1: ] ) )
