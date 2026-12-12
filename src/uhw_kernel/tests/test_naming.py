"""
Verifies that the kernel package holds no engine names outside the two-entry allow-list.

Runs at every stop. Also tests the engine-name scanner's pattern matching, allow-list scoping, and documentation exclusion.
"""

import os
import tempfile

import uhw_kernel
from uhw_kernel.tests import engine_neutral_names as names
from uhw_kernel.tests.project_paths import get_package_root

# Names assembled from fragments, so this file holds none.
SHORT        = names.SHORT
LISTENER     = names.LISTENER_PREFIX
SESSION_ID   = SHORT + "_session_id"
VENDOR_SPOT  = names.VENDOR + "." + "code"
VENDOR_CONST = "CLAUDE" + "_CODE_USE_VERTEX"


def build_package( files ):
    """Ensures: returns a temporary package root holding the files ( relative path -> text )."""
    root = tempfile.mkdtemp()
    for relative_path, text in files.items():
        path = os.path.join( root, relative_path )
        os.makedirs( os.path.dirname( path ), exist_ok=True )
        with open( path, "w", encoding="utf-8" ) as handle: handle.write( text )
    return root


def test_naming_1_the_kernel_package_holds_no_engine_name_outside_the_allow_list():
    """
    Verify that the uhw_kernel package contains no disallowed engine names.

    Ensures:
        - The scan of the uhw_kernel package root returns an empty list.

    Raises:
        - AssertionError when names.scan_package reports any match in the uhw_kernel package.
    """
    root = str( get_package_root() )
    assert names.scan_package( root ) == []


def test_the_pattern_finds_every_shape_the_inventory_counts():
    """
    Verify find_engine_names matches every counted engine-name shape.

    Ensures:
        - each sample token is returned as the sole match by names.find_engine_names

    Raises:
        - AssertionError when names.find_engine_names does not return the sample token as the sole match
    """
    words = (
        SESSION_ID, LISTENER + "1a2b3c4d", "broadcast-to-" + SHORT + "-sessions", "notifications_" + SHORT + "_focus_state",
        "claude" + "_code", VENDOR_SPOT, "claude" + "-code-section", "LUPIN_" + names.UPPER + "_VENV", names.UPPER + "_VENV",
        names.PRODUCT + "Job", names.MIXED + "TranscriptTailer", names.UPPER + "NotificationListener", "blocker-" + SHORT,
    )
    for word in words:
        assert names.find_engine_names( word ) == [ word ], word


def test_the_pattern_leaves_ordinary_words_alone():
    """
    Verify that ordinary words and identifiers produce no engine name matches.

    Ensures:
        - `names.find_engine_names` returns an empty list for each ordinary word tested.

    Raises:
        - AssertionError when any tested word matches an engine name pattern.
    """
    for word in ( "access_token", "success", "gcc-12", "account_id", "soccer", "bcc_list", "persona_id",
                  "persona-listener-1a2b3c4d", "voice persona pool", "CCTV", "ACCEPT" ):
        assert names.find_engine_names( word ) == [], word


def test_a_clean_package_with_its_two_allowed_entries_passes():
    """
    Verify that a clean package with two allowed entries passes the naming scan.

    Ensures:
        - names.scan_package returns an empty list for a package with only allowed entries.

    Raises:
        - AssertionError when names.scan_package returns any violations.
    """
    root = build_package( {
        "lupin_compat.py"   : f'LISTENER_PREFIX = "{LISTENER}"\n',
        "engines/claude.py" : f'LOCAL_PART = "{VENDOR_SPOT}"\nENVIRONMENT = [ "{VENDOR_CONST}" ]\n',
        "inbox.py"          : "name = listener_prefix + persona_id\n",
    } )
    assert names.scan_package( root ) == []


def test_an_engine_name_anywhere_else_is_a_violation_with_file_and_line():
    """
    Verify that engine names outside allowed files are reported with file and line.

    Ensures:
        - `names.scan_package` reports each engine-name match with its relative path, line number, and token.

    Raises:
        - AssertionError when `names.scan_package` does not return the expected violations.
    """
    root = build_package( { "inbox.py": f'ok = 1\nname = f"{LISTENER}{{persona_id}}"\n', "tests/test_inbox.py": f"{SESSION_ID} = 1\n" } )
    assert names.scan_package( root ) == [ ( "inbox.py", 2, LISTENER + "{persona_id}" ), ( "tests/test_inbox.py", 1, SESSION_ID ) ]


def test_the_allow_list_covers_only_its_own_literal():
    """
    Verify the allow-list excludes only its own literal during package scanning.

    Ensures:
        - The allow-listed literal in `lupin_compat.py` is omitted from scan results.
        - Other disallowed names in `lupin_compat.py` and `engines/claude.py` are still reported.

    Raises:
        - AssertionError when the reported names do not match the expected list.
    """
    root  = build_package( { "lupin_compat.py": f'A = "{LISTENER}"\nB = "{SESSION_ID}"\n', "engines/claude.py": SHORT + "_pid = 1\n" } )
    found = [ name for _, _, name in names.scan_package( root ) ]
    assert found == [ SESSION_ID, SHORT + "_pid" ]


def test_documentation_is_not_scanned():
    """
    Verify that package scanning ignores Markdown documentation files.

    Ensures:
        - `names.scan_package` returns an empty list when only `README.md` contains a listener name.

    Raises:
        - AssertionError when `names.scan_package` reports a match in `README.md`.
    """
    root = build_package( { "README.md": f"The old name was {LISTENER}{{id}}.\n" } )
    assert names.scan_package( root ) == []
