"""
Unit tests of the Lifecycle-2 test's harness: the pieces that need no unit and no engine.

The test VM test is deselected on the unit tier, so its harness is proved here.
A clause the kernel does not meet is told apart from a failure of the harness.
The fresh `jobs.json` of open decision 4's fallback names every job of the kernel's table.
"""
import json
from datetime import datetime

import pytest

from uhw_kernel.jobs import build_default_jobs, read_last_run
from uhw_kernel.tests.test_restart_testvm import ( JOB_NAMES, LOG_ZONE, ClauseFailed, Clauses, judge_status_after_restart, render_unit_lines,
                                                   write_fresh_jobs )
from uhw_kernel.tests.test_status_figures import ZONE, build_status_document


def test_a_clause_not_held_is_recorded_and_raised_as_clause_failed_naming_it():
    """
    Verify that a clause not held is recorded and raised by name.

    Ensures:
        - every clause lands in the record with its detail
        - raise_failed raises ClauseFailed naming only the clauses not held
    """
    record  = {}
    clauses = Clauses( record )
    clauses.check( "held one", True, 1 )
    clauses.check( "missed one", False, { "reattached": 0 } )
    assert [ ( clause[ "name" ], clause[ "held" ] ) for clause in record[ "clauses" ] ] == [ ( "held one", True ), ( "missed one", False ) ]
    with pytest.raises( ClauseFailed ) as raised:
        clauses.raise_failed()
    assert "missed one" in str( raised.value ) and "held one" not in str( raised.value )


def test_every_clause_held_raises_nothing():
    """Ensures: raise_failed is silent when every clause held."""
    clauses = Clauses( {} )
    clauses.check( "held one", True, None )
    clauses.raise_failed()


def test_a_harness_failure_is_not_a_clause_failed_so_the_expected_failure_mark_never_hides_it():
    """
    Verify that the expected-failure mark cannot hide a harness failure.

    Ensures:
        - ClauseFailed is an AssertionError, so a clause reads as a failed assertion
        - a plain AssertionError is not a ClauseFailed
    """
    assert issubclass( ClauseFailed, AssertionError )
    assert not isinstance( AssertionError( "the unit did not start" ), ClauseFailed )


def test_the_fresh_jobs_file_names_every_job_of_the_kernels_table_at_one_time( tmp_path ):
    """
    Verify that the fresh jobs file names every job of the kernel's table at one time.

    Ensures:
        - write_fresh_jobs writes `jobs.json` naming the jobs `build_default_jobs` builds, and no other
        - every job carries the same time
    """
    names = { job.name for job in build_default_jobs( LOG_ZONE, { name: None for name in JOB_NAMES }, True, True ) }
    assert set( JOB_NAMES ) == names
    path  = write_fresh_jobs( tmp_path )
    times = read_last_run( path, LOG_ZONE )
    assert set( times ) == names and len( set( times.values() ) ) == 1
    assert set( json.loads( ( tmp_path / "jobs.json" ).read_text( encoding="utf-8" ) ) ) == names


def test_the_units_own_home_line_is_added_after_the_service_heading_only_when_given_and_no_search_path_ever():
    """
    Verify the test adds only its home line, and never a search path line.

    Ensures:
        - render_unit_lines adds `Environment=HOME=` after `[Service]` only when a home is given
        - it takes no search path: the unit's own line stands as rendered (row 284)
        - the rest of the unit is left as rendered
    """
    rendered = "[Unit]\nDescription=k\n\n[Service]\nEnvironment=PATH=%h/.local/bin:/usr/local/bin:/usr/bin:/bin\nType=notify\n"
    assert render_unit_lines( rendered ) == rendered
    assert render_unit_lines( rendered, "/tmp/h" ) == rendered.replace( "[Service]\n", "[Service]\nEnvironment=HOME=/tmp/h\n" )
    with pytest.raises( TypeError ): render_unit_lines( rendered, "/tmp/h", "/e" )


def test_contract_7_is_judged_as_one_clause_of_the_restart_held_on_a_good_document_and_missed_otherwise():
    """
    Verify Lifecycle-2 judges Contract-7's `/status` check as one of its clauses.

    Ensures:
        - a document as ruled holds the clause, and the answer of `systemctl` is recorded beside it
        - an oomd reading that differs from `systemctl`, and no document at all, each miss it and name the part not held
        - a missed clause is raised as ClauseFailed, never as a failure of the harness

    Raises:
        - AssertionError when a document is judged wrongly
    """
    moment  = datetime( 2026, 12, 7, 10, 0, 0, tzinfo=ZONE )
    record  = {}
    clauses = Clauses( record )
    seen    = {}
    judge_status_after_restart( build_status_document(), "inactive", moment, clauses, seen )
    assert record[ "clauses" ][ -1 ][ "held" ] is True and seen[ "contract_7" ][ "oomd_answer" ] == "inactive"
    clauses.raise_failed()
    judge_status_after_restart( build_status_document(), "active", moment, clauses, seen )
    assert record[ "clauses" ][ -1 ][ "held" ] is False and "systemctl says 'active'" in seen[ "contract_7" ][ "problem" ]
    judge_status_after_restart( None, "inactive", moment, clauses, seen )
    assert record[ "clauses" ][ -1 ][ "held" ] is False and seen[ "contract_7" ][ "problem" ].startswith( "TypeError" )
    with pytest.raises( ClauseFailed ): clauses.raise_failed()
