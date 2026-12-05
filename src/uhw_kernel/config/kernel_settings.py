"""
kernel_settings.py: the kernel's single settings, each required and bounded, read once at the kernel's start.

Ruling of 2026-11-24 (row 142 of "Outstanding actions"; recorded under D62, turn-end policy, part 10). Fifty-one settings
(fifty, and `kernel launch opening seconds` of row 156) that earlier specs wrote with a value in a configuration block, or with a default in their words, are required: the
kernel refuses to start when one is absent or blank, naming it, and when one is outside its bound. Their values live
in the baseline block of lupin's settings file; this module holds none. `kernel host class` is the one exception to
the baseline block: each of lupin's host blocks states it, so that no host runs without its safeguards by omission.

Amended 2026-11-28 (row 145): the working trees' folder has `~` expanded here and is a full path once expanded; a
kind written twice, and an empty item in the list of kinds, are refused; a list of legal words is printed as
`true, false`; the host's class answers `requires_every_safeguard`.

Not read here: the tables and the settings read again at an admission (`configuration_tables.py`,
`configuration_reread.py`), the sign-in and quota settings (`engine_account_settings.py`, `quota_settings.py`),
Lupin's address and key file (`lupin_connection.py`), and the five `kernel grant …` settings, which no ruling covers
until the grant is built.

`pairs` maps every setting's name to its text, as lupin's ConfigurationManager holds the current block. Every failure
is a `ConfigurationError( key, reason )`; where it is reported, the setting's splainer line is joined to it
(`configuration_splainer.build_refusal_text`). The first bad setting met, in the order of `SETTINGS`, is the one named;
the relations between two settings are checked after every single setting has passed.

Dependency-free beyond `configuration_tables.ConfigurationError`.
"""
import os
import re
from dataclasses import dataclass
from types import MappingProxyType

from uhw_kernel.config.configuration_tables import ConfigurationError
from uhw_kernel.socket_sign_in import SECTION_FORM, SETTING as SIGN_IN_SECTION

HOST_CLASS            = "kernel host class"
HOST_CLASSES          = ( "development", "test", "production" )
SAFEGUARDED_CLASSES   = ( "production", )                     # the classes that require every safeguard
KNOWN_PAYLOAD_KINDS   = ( "dm_grade", )
PRIORITIES            = ( "low", "medium", "high", "urgent" )
MESSAGE_LIMIT_CEILING = 1048576                                # the log's bound on one record, in bytes
POST_TIMEOUT          = "kernel lupin post timeout seconds"    # the shared sender's time limit for every post (row 222)

WHOLE_NUMBER = re.compile( r"[0-9]+" )

@dataclass( frozen=True )
class Setting:
    """One required setting. kind: whole | ratio | switch | word | path | sentence | kinds | section."""
    name  : str
    kind  : str
    least : int   = None      # whole: the smallest value allowed
    most  : int   = None      # whole: the largest value allowed, None for no limit
    words : tuple = ()        # word: the values allowed, lowercase
    closed: bool  = True      # ratio: True for above 0 and at most 1, False for above 0 and below 1

def describe_whole( name, least, most=None ):
    """
    Requires:
        - least is a whole number, most a whole number or None

    Ensures:
        - returns a Setting of kind whole
    """
    return Setting( name, "whole", least=least, most=most )

def describe_switch( name ):
    """
    Ensures:
        - returns a Setting of kind switch: true or false
    """
    return Setting( name, "switch" )

def describe_word( name, *words ):
    """
    Requires:
        - words are lowercase

    Ensures:
        - returns a Setting of kind word
    """
    return Setting( name, "word", words=words )


SETTINGS = (
    # the session and the voice
    describe_word(   "kernel engine update policy", "trust", "vet" ),
    describe_whole(  "kernel watch held turn seconds", 1 ),
    describe_whole(  "kernel interrupt exit seconds", 5, 180 ),
    describe_whole(  "kernel launch opening seconds", 1 ),                 # added 2026-11-29 (row 156): fifty-one settings
    describe_word(   "kernel voice out documents", "write", "upload", "off", "auto" ),
    describe_whole(  "kernel voice out abstract spill characters", 1 ),
    describe_whole(  POST_TIMEOUT, 1, 60 ),                              # added 2026-12-02 (row 222): fifty-two settings
    Setting(         SIGN_IN_SECTION, "section" ),                       # added 2026-12-04 (row 210): fifty-three settings
    # the log
    describe_whole(  "kernel log segment max megabytes", 1 ),
    describe_whole(  "kernel log retain minutes", 1 ),
    describe_whole(  "kernel log persona max megabytes", 1 ),
    describe_whole(  "kernel log frame max kilobytes", 1 ),
    describe_whole(  "kernel log stderr lines per minute", 1 ),
    # the fleet
    Setting(         "kernel fleet worktree root", "path" ),
    describe_whole(  "kernel fleet gate claim seconds", 1 ),
    describe_whole(  "kernel fleet idle hibernate minutes", 0 ),
    describe_whole(  "kernel fleet idle advise hours", 1 ),
    describe_whole(  "kernel fleet kept tree sweep hours", 1 ),
    # the host
    describe_word(   HOST_CLASS, *HOST_CLASSES ),
    Setting(         "kernel host pressure ratio", "ratio", closed=True ),
    Setting(         "kernel host pressure rearm", "ratio", closed=False ),
    describe_whole(  "kernel host memory sample seconds", 1 ),
    describe_whole(  "kernel host memory log minutes", 1 ),
    describe_whole(  "kernel host idle hibernate minutes under pressure", 1 ),
    # the kernel's lifecycle
    describe_whole(  "kernel stop drain seconds", 0 ),
    describe_whole(  "kernel stop grace seconds", 1 ),
    describe_whole(  "kernel crash loop count", 1 ),
    describe_whole(  "kernel crash loop minutes", 1 ),
    describe_whole(  "kernel gate retry seconds", 0 ),
    describe_whole(  "kernel memento verify max age hours", 1 ),
    describe_whole(  "kernel archive retention days", 1 ),
    describe_switch( "kernel job memento verify enabled" ),
    describe_switch( "kernel job archive sweep enabled" ),
    # the end of a turn
    describe_switch( "kernel turn end pokes" ),
    describe_whole(  "kernel turn end poke cap", 1 ),
    describe_whole(  "kernel turn end recheck seconds", 1 ),
    describe_whole(  "kernel turn end stalled after pokes", 1 ),
    describe_whole(  "kernel turn end verify after seconds", 0 ),
    describe_whole(  "kernel turn end hold max seconds", 1 ),
    describe_switch( "kernel turn end idle card" ),
    describe_switch( "kernel turn end goal line" ),
    Setting(         "kernel turn end goal line manager", "sentence" ),
    Setting(         "kernel turn end goal line worker", "sentence" ),
    Setting(         "kernel turn end goal line default", "sentence" ),
    # the inbox
    describe_switch( "kernel inbox grade dms" ),
    Setting(         "kernel inbox admitted payload kinds", "kinds" ),
    describe_word(   "kernel inbox broadcast result priority", *PRIORITIES ),
    # the control API
    describe_whole(  "kernel accept seconds", 1 ),
    describe_whole(  "kernel client retry seconds", 0 ),
    describe_whole(  "kernel idempotency minutes", 1 ),
    describe_whole(  "kernel interrupt hold seconds", 0 ),
    describe_whole(  "kernel upgrade respin spacing seconds", 0 ),
    describe_whole(  "kernel message limit bytes", 1, MESSAGE_LIMIT_CEILING ),
)

def get_present_value( pairs, key ):
    """Ensures: the setting's text, stripped. Raises: ConfigurationError when the setting is absent or blank."""
    if key not in pairs:
        raise ConfigurationError( key, "missing: the key is required" )
    value = str( pairs[ key ] ).strip()
    if value == "":
        raise ConfigurationError( key, "blank: the key is required" )
    return value

def parse_whole( setting, value ):
    """
    Requires:
        - value is the setting's text, stripped

    Ensures:
        - returns the whole number within the setting's bounds

    Raises:
        - ConfigurationError naming the setting
    """
    if not WHOLE_NUMBER.fullmatch( value ):
        raise ConfigurationError( setting.name, f"not a whole number: {value!r}" )
    number = int( value )
    if number < setting.least:
        raise ConfigurationError( setting.name, f"below {setting.least}: {value!r}" )
    if setting.most is not None and number > setting.most:
        raise ConfigurationError( setting.name, f"above {setting.most}: {value!r}" )
    return number

def parse_ratio( setting, value ):
    """
    Ensures:
        - returns a number above 0 and at most 1 (closed) or below 1 (not closed)

    Raises:
        - ConfigurationError naming the setting
    """
    try:
        number = float( value )
    except ValueError:
        raise ConfigurationError( setting.name, f"not a number: {value!r}" ) from None
    if not ( 0 < number <= 1 if setting.closed else 0 < number < 1 ):
        raise ConfigurationError( setting.name, f"outside the range above 0 and {'at most' if setting.closed else 'below'} 1: {value!r}" )
    return number

def parse_switch( setting, value ):
    """Lupin's own reader takes every word but `true` for false and says nothing; the kernel refuses the others."""
    word = value.lower()
    if word not in ( "true", "false" ):
        raise ConfigurationError( setting.name, f"not one of the following values [true, false]: {value!r}" )
    return word == "true"

def parse_word( setting, value ):
    """
    Ensures:
        - returns the lowercase word when it is one of the setting's words

    Raises:
        - ConfigurationError naming the setting
    """
    word = value.lower()
    if word not in setting.words:
        raise ConfigurationError( setting.name, f"not one of the following values [{', '.join( setting.words )}]: {value!r}" )
    return word

def parse_path( setting, value ):
    """Ensures: the path with `~` expanded to the account's home folder, as the key file's is. Raises: when it is not then a full path."""
    path = os.path.expanduser( value )
    if not os.path.isabs( path ):
        raise ConfigurationError( setting.name, f"not a full path once `~` is expanded: {path!r}" )
    return path

def parse_sentence( setting, value ):
    """
    Ensures:
        - returns the text when it is one line

    Raises:
        - ConfigurationError naming the setting
    """
    if "\n" in value or "\r" in value:
        raise ConfigurationError( setting.name, "more than one line" )
    return value

def parse_kinds( setting, value ):
    """
    Ensures:
        - returns a tuple of known kinds, each written once, separated by commas

    Raises:
        - ConfigurationError naming the setting for an empty, unknown or repeated kind
    """
    kinds = []
    for kind in ( item.strip().lower() for item in value.split( "," ) ):
        if kind == "":
            raise ConfigurationError( setting.name, f"an empty kind in the list: {value!r}" )
        if kind not in KNOWN_PAYLOAD_KINDS:
            raise ConfigurationError( setting.name, f"not one of the following values [{', '.join( KNOWN_PAYLOAD_KINDS )}]: {kind!r}" )
        if kind in kinds:
            raise ConfigurationError( setting.name, f"a kind written twice: {kind!r}" )
        kinds.append( kind )
    return tuple( kinds )

def parse_section( setting, value ):
    """
    Ensures:
        - returns the name of a section of `~/.lupin/config`: lowercase letters, digits and single hyphens (row 210, detail 2)

    Raises:
        - ConfigurationError naming the setting
    """
    if not SECTION_FORM.fullmatch( value ):
        raise ConfigurationError( setting.name, f"not a section's name (lowercase letters, digits and single hyphens): {value!r}" )
    return value

PARSERS = MappingProxyType( {
    "whole": parse_whole, "ratio": parse_ratio, "switch": parse_switch, "word": parse_word,
    "path": parse_path, "sentence": parse_sentence, "kinds": parse_kinds, "section": parse_section,
} )

def check_relations( values ):
    """The three bounds that name a second setting. Raises: ConfigurationError naming the setting that is bounded."""
    if values[ "kernel log persona max megabytes" ] < 2 * values[ "kernel log segment max megabytes" ]:
        raise ConfigurationError( "kernel log persona max megabytes", "below twice `kernel log segment max megabytes`: the two newest segments are always kept" )
    if not values[ "kernel host pressure rearm" ] < values[ "kernel host pressure ratio" ]:
        raise ConfigurationError( "kernel host pressure rearm", "not below `kernel host pressure ratio`" )
    if values[ "kernel interrupt hold seconds" ] > values[ "kernel turn end hold max seconds" ]:
        raise ConfigurationError( "kernel interrupt hold seconds", "above `kernel turn end hold max seconds`" )

def read_kernel_settings( pairs ):
    """
    Requires: pairs maps every setting's name to its text
    Ensures : a read-only mapping from each name in SETTINGS to its value: an int, a float, a bool, a lowercase word,
              a full path with `~` expanded, a sentence, or a tuple of kinds
    Raises  : ConfigurationError for the first setting that is absent, blank or outside its bound, then for the
              first relation between two settings that does not hold
    """
    values = {}
    for setting in SETTINGS:
        values[ setting.name ] = PARSERS[ setting.kind ]( setting, get_present_value( pairs, setting.name ) )
    check_relations( values )
    return MappingProxyType( values )

def requires_every_safeguard( host_class ):
    """
    Ensures: True on a production host, False on a development or a test host. The one question the host's class
             answers in the four places that read it, each a safeguard found missing: the gate cannot be reached, so a
             tool call is refused (True) or allowed; the persona account is privileged, or other accounts can read
             process memory, so the start is refused (True) or the fact is recorded; a persona's memory cannot be
             capped, so the persona is refused (True) or starts uncapped.
    Raises : ConfigurationError for a word that is no class
    """
    if host_class not in HOST_CLASSES:
        raise ConfigurationError( HOST_CLASS, f"not one of the following values [{', '.join( HOST_CLASSES )}]: {host_class!r}" )
    return host_class in SAFEGUARDED_CLASSES
