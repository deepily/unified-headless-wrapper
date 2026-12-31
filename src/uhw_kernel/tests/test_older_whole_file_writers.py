"""
The kernel's four older writers, each writing through the shared whole-file writer.

Each wrote its temporary file at `<path>.tmp` before, and a link left at that name was written through.
"""
import datetime
import json
import os
from zoneinfo import ZoneInfo

import pytest

from uhw_kernel.engine_account_host import ENGINE_SETTINGS_FILES, apply_overage_setting
from uhw_kernel.inbox import Ledger
from uhw_kernel.jobs import write_last_run
from uhw_kernel.manifest import write_rendered_manifest
from uhw_kernel.tests.test_launch import make_manifest

ZONE = ZoneInfo( "America/New_York" )


def save_ledger( folder ):
    """Ensures: returns the path `Ledger.save` wrote."""
    ledger = Ledger( str( folder / "inbox.json" ), ZONE )
    ledger.save()
    return folder / "inbox.json"


def save_last_run( folder ):
    """Ensures: returns the path `write_last_run` wrote."""
    write_last_run( str( folder / "jobs.json" ), { "job": datetime.datetime( 2026, 12, 31, tzinfo=ZONE ) }, ZONE )
    return folder / "jobs.json"


def save_manifest( folder ):
    """Ensures: returns the path `write_rendered_manifest` wrote."""
    return folder / os.path.basename( write_rendered_manifest( str( folder ), make_manifest() ) )


def save_engine_settings( folder ):
    """Ensures: returns the engine settings file `apply_overage_setting` rewrote."""
    path = folder / ENGINE_SETTINGS_FILES[ 0 ]
    path.parent.mkdir( parents=True, exist_ok=True )
    if not path.exists(): path.write_text( "{}" )
    apply_overage_setting( str( folder ), "allow", lambda kind, data: None )
    return path


@pytest.mark.parametrize( "save", [ save_ledger, save_last_run, save_manifest, save_engine_settings ] )
def test_a_link_at_the_old_temporary_name_is_not_written_through( tmp_path, save ):
    """Ensures: the linked file keeps its text and no new temporary file is left."""
    folder, victim = tmp_path / "own", tmp_path / "victim"
    folder.mkdir()
    victim.write_text( "untouched" )
    path = save( folder )
    if save is save_engine_settings: path.write_text( "{}" )
    os.symlink( victim, str( path ) + ".tmp" )
    save( folder )
    assert victim.read_text() == "untouched" and path.is_file() and not path.is_symlink() and path.read_text()
    assert [ name for name in os.listdir( path.parent ) if name.endswith( ".tmp" ) ] == [ path.name + ".tmp" ]
