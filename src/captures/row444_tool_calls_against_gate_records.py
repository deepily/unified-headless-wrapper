#!/usr/bin/env python3
"""
Row 444: can the kernel notice a tool call the gate gave no verdict for, from its own records alone?

Zero tokens, read-only. Reads every persona session log of this host's kernel
(~/.lupin/kernel/personas/<persona>/log/*.jsonl) and joins two kinds of record the kernel already writes:

    - `engine.frame` with event_kind `tool_start` / `tool_end`: the engine's own account of a tool call,
      keyed by `conversation_id` and `step_index` of its `step_update`.
    - `gate.allow`, `gate.would_deny`, `gate.deny`, `gate.ask`: the kernel's answer to the hook,
      keyed by `conversation_id` and `step`.

It prints, by month-day: tool calls the engine started, how many have a verdict under the same key in the same
segment, how the two are ordered in time, what a denied call's `tool_end` looks like, and every started call
with no verdict, with its tool, so that the false alarms of a guard built on this join can be counted.

Usage:  python3 src/captures/row444_tool_calls_against_gate_records.py [--list]
        --list prints every unmatched call, not only the counts.
"""
import collections, glob, json, os, sys

VERDICTS = ( "gate.allow", "gate.would_deny", "gate.deny", "gate.ask" )
ROOT     = os.path.expanduser( "~/.lupin/kernel/personas" )


def read_segment( path ):
    """
    Requires: path names a session log segment.
    Ensures:  returns its records as a list of dictionaries, skipping lines that are not JSON objects.
    Raises:   nothing
    """
    records = []
    try:
        with open( path, errors="replace" ) as handle:
            for line in handle:
                try: record = json.loads( line )
                except ValueError: continue
                if isinstance( record, dict ): records.append( record )
    except OSError: pass
    return records


def main( arguments ):
    """
    Requires: arguments is the list of command words.
    Ensures:  prints the join's figures; returns 0.
    Raises:   nothing
    """
    list_all = "--list" in arguments
    by_day   = collections.defaultdict( collections.Counter )
    totals   = collections.Counter()
    unmatched, denied_ends, late = [], collections.Counter(), []
    segments = sorted( glob.glob( os.path.join( ROOT, "*", "log", "*.jsonl" ) ) )
    for path in segments:
        records  = read_segment( path )
        day      = os.path.basename( path )[ 5:10 ]
        starts, ends, verdicts, unreachable = {}, {}, {}, 0
        for record in records:
            kind, data = record.get( "kind" ), record.get( "data" ) or {}
            if kind == "engine.frame" and data.get( "event_kind" ) in ( "tool_start", "tool_end" ):
                update = ( data.get( "raw" ) or {} ).get( "step_update" ) or {}
                key    = ( update.get( "conversation_id" ), update.get( "step_index" ) )
                ( starts if data[ "event_kind" ] == "tool_start" else ends ).setdefault( key, ( record, update ) )
            elif kind in VERDICTS:
                verdicts.setdefault( ( data.get( "conversation_id" ), data.get( "step" ) ), [] ).append( record )
            elif kind == "gate.unreachable": unreachable += 1
        has_gate = bool( verdicts ) or unreachable
        for key, ( record, update ) in starts.items():
            by_day[ day ][ "started" ] += 1; totals[ "started" ] += 1
            answers = verdicts.get( key )
            if answers:
                by_day[ day ][ "matched" ] += 1; totals[ "matched" ] += 1
                answer = answers[ 0 ]
                gap    = answer.get( "monotonic", 0 ) - record.get( "monotonic", 0 )
                totals[ "verdict_after_start" if gap >= 0 else "verdict_before_start" ] += 1
                end = ends.get( key )
                if end is not None:
                    end_gap = end[ 0 ].get( "monotonic", 0 ) - answer.get( "monotonic", 0 )
                    totals[ "verdict_before_end" if end_gap >= 0 else "verdict_after_end" ] += 1
                    if end_gap < 0: late.append( ( path, key, round( end_gap, 3 ) ) )
                    if answer[ "kind" ] == "gate.deny":
                        info   = end[ 1 ].get( "tool_info" ) or {}
                        reason = ( answer.get( "data" ) or {} ).get( "reason" ) or ""
                        output = json.dumps( info.get( "output", end[ 1 ].get( "error", "" ) ) )
                        denied_ends[ ( end[ 1 ].get( "state" ), "reason in the end frame" if reason[ :30 ] and reason[ :30 ] in json.dumps( end[ 1 ] ) else "reason absent: " + output[ :80 ] ) ] += 1
                else:
                    totals[ "matched_no_end_frame" ] += 1
            else:
                word = "unmatched_in_gated_segment" if has_gate else "unmatched_in_segment_without_any_gate_record"
                by_day[ day ][ word ] += 1; totals[ word ] += 1
                unmatched.append( ( path, key, update.get( "tool_name" ), word, unreachable ) )
        for key, answers in verdicts.items():
            totals[ "verdicts" ] += len( answers )
            if len( answers ) > 1: totals[ "keys_with_more_than_one_verdict" ] += 1
            if key not in starts:
                sub = any( ( a.get( "data" ) or {} ).get( "from_subagent" ) for a in answers )
                totals[ "verdict_without_start_frame_from_subagent" if sub else "verdict_without_start_frame" ] += 1
            if key[ 1 ] is None: totals[ "verdict_without_step" ] += 1
    print( f"segments read: {len( segments )}" )
    print( "\nby month-day: started / matched / unmatched in a gated segment / unmatched in a segment with no gate record at all" )
    for day in sorted( by_day ):
        c = by_day[ day ]
        print( f"  {day}  {c[ 'started' ]:5d} {c[ 'matched' ]:5d} {c[ 'unmatched_in_gated_segment' ]:5d} {c[ 'unmatched_in_segment_without_any_gate_record' ]:5d}" )
    print( "\ntotals" )
    for word in sorted( totals ): print( f"  {word:48s} {totals[ word ]}" )
    print( "\na denied call's end frame (state, where the refusal's reason is)" )
    for ( state, where ), count in denied_ends.most_common(): print( f"  {count:4d}  {state}  {where}" )
    print( "\nunmatched calls by tool" )
    for ( tool, word ), count in collections.Counter( ( u[ 2 ], u[ 3 ] ) for u in unmatched ).most_common(): print( f"  {count:4d}  {tool}  {word}" )
    if late:
        print( "\nverdicts recorded after the call's end frame (first ten)" )
        for item in late[ :10 ]: print( "  ", item )
    if list_all:
        print( "\nevery unmatched call" )
        for path, key, tool, word, unreachable in unmatched: print( f"  {os.path.relpath( path, ROOT )}  step {key[ 1 ]}  {tool}  {word}  gate.unreachable in segment: {unreachable}" )
    return 0


if __name__ == "__main__":
    sys.exit( main( sys.argv[ 1: ] ) )
