"""
Tests that the unit's two start-limit lines stand in `[Unit]`, for Lifecycle-2.

systemd 249 reads both lines under `[Unit]` alone. Under `[Service]` it ignores them and the window falls to 10 s.
A kernel that fails at every start is then started again without end.
"""
import pathlib
from uhw_kernel.tests.project_paths import get_package_root

PACKAGE             = get_package_root()
UNIT_TEMPLATE       = PACKAGE / "lupin-kernel.service"
START_LIMIT_KEYS    = ( "StartLimitIntervalSec", "StartLimitBurst" )
START_LIMIT_SECTION = "Unit"

AS_BUILT = """[Unit]
Description=Lupin kernel
[Service]
Restart=on-failure
RestartSec=5
StartLimitIntervalSec=300
StartLimitBurst=5
WatchdogSec=60                                ; the event loop pings every 20 s
[Install]
WantedBy=default.target
"""


def read_unit_sections( text ):
    """
    Read which keys a unit file sets, section by section.

    Requires:
        - text is a unit file's text; a comment follows `;` or `#`

    Ensures:
        - returns { section: [ key, ... ] } in the file's order; a key before any section is under ""

    Raises:
        - nothing
    """
    sections, section = {}, ""
    for line in text.splitlines():
        line = line.split( ";", 1 )[ 0 ].strip()
        if not line or line.startswith( "#" ): continue
        if line.startswith( "[" ) and line.endswith( "]" ):
            section = line[ 1:-1 ]
            sections.setdefault( section, [] )
        elif "=" in line:
            sections.setdefault( section, [] ).append( line.split( "=", 1 )[ 0 ].strip() )
    return sections


def find_misplaced_start_limits( text ):
    """
    Find the start-limit lines the service manager would ignore.

    Requires:
        - text is a unit file's text

    Ensures:
        - returns [ ( key, section ), ... ] for each of START_LIMIT_KEYS written outside `[Unit]`, in the file's order
        - an empty list for a unit that writes them under `[Unit]` or not at all

    Raises:
        - nothing
    """
    return [ ( key, section ) for section, keys in read_unit_sections( text ).items() if section != START_LIMIT_SECTION
             for key in keys if key in START_LIMIT_KEYS ]


def test_the_unit_template_writes_both_start_limit_lines_under_unit():
    """
    Verify that the template holds both start-limit lines, each once, under `[Unit]` alone.

    Raises:
        - AssertionError when either line is missing, repeated or outside `[Unit]`.
    """
    text     = UNIT_TEMPLATE.read_text( encoding="utf-8" )
    sections = read_unit_sections( text )
    assert find_misplaced_start_limits( text ) == [], find_misplaced_start_limits( text )
    assert [ key for key in sections[ START_LIMIT_SECTION ] if key in START_LIMIT_KEYS ] == list( START_LIMIT_KEYS )
    assert "StartLimitIntervalSec=300\n" in text and "StartLimitBurst=5\n" in text


def test_the_check_finds_both_lines_when_they_stand_under_service():
    """
    Verify that the check names both lines when they stand under `[Service]`.

    Raises:
        - AssertionError when the check does not name both lines.
    """
    assert find_misplaced_start_limits( AS_BUILT ) == [ ( "StartLimitIntervalSec", "Service" ), ( "StartLimitBurst", "Service" ) ]
    assert read_unit_sections( AS_BUILT )[ "Service" ][ -1 ] == "WatchdogSec"
