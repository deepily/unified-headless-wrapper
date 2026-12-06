"""
Split assistant replies into spoken, abstract, and document sections.

Parses marker lines, enforces shape rules, and repairs replies mechanically without a model.
Handles abstract spill, document naming, and atomic file writes using only the standard library.
Text written to documents or cards passes through `redact()` from `uhw_kernel.redaction`.
Neither this module nor `session_log.py` imports the other.
Callers read `kernel lupin root`, `kernel voice out documents`, and `kernel voice out abstract spill characters` and pass them as parameters.
No defaults for those settings are defined here.
"""
import os
import re
import tempfile
from pathlib import Path

from uhw_kernel.events import ResponsePyramid
from uhw_kernel.redaction import redact

MARKER_START          = "<<<"
MARKER_PATTERN        = re.compile( r"^<<<(abstract|document(?: (?:transient|persistent))?)\s*$" )
SPOKEN_LINE_LIMIT     = 3
DOCUMENT_MODES        = ( "transient", "persistent" )
DOCUMENT_FOLDERS      = { "transient": "io/tmp", "persistent": "io/write-ups" }
SLUG_LENGTH           = 40
RULE_LINE             = "---"
EMPTY_SPOKEN_SENTENCE = "The reply is on the card."
REASON_CODES          = ( "spoken_markup", "spoken_over_three", "spoken_missing", "marker_repeated", "marker_out_of_order",
                          "marker_unknown", "document_mode_missing" )

LIST_PREFIX         = re.compile( r"^\s*(?:[-*+]|\d+[.)])\s+" )
HEADING_PREFIX      = re.compile( r"^\s*#{1,6}\s+" )
LINK_SYNTAX         = re.compile( r"\[([^\]]*)\]\([^)]*\)" )
STAR_EMPHASIS       = re.compile( r"(\*{1,3})(?=\S)(.+?)(?<=\S)\1" )
UNDERSCORE_EMPHASIS = re.compile( r"(?<!\w)(_{1,3})(?=\S)(.+?)(?<=\S)\1(?!\w)" )
SENTENCE_END        = re.compile( r"^(.+?[.!?])(?:\s|$)" )


def strip_spoken_syntax( line ):
    """
    Strip list, heading, emphasis, code, and link syntax from a line.

    Requires:
        - `line` is one line of text.

    Ensures:
        - List, heading, emphasis, code, and link syntax are removed.
        - Links are replaced with their label text.
        - Leading and trailing whitespace are stripped.
        - A line without that syntax is returned as `line.strip()`.

    Raises:
        - nothing
    """
    line = LIST_PREFIX.sub( "", line )
    line = HEADING_PREFIX.sub( "", line )
    line = LINK_SYNTAX.sub( r"\1", line )
    line = line.replace( "`", "" )
    line = STAR_EMPHASIS.sub( r"\2", line )
    line = UNDERSCORE_EMPHASIS.sub( r"\2", line )
    return line.strip()


def has_spoken_markup( line ):
    """
    Report whether a line contains markdown syntax.

    Ensures:
        - Returns True when the line holds markdown emphasis, a code fence or span, a link, or list or heading syntax.
        - Returns False otherwise.

    Raises:
        - nothing
    """
    return strip_spoken_syntax( line ) != line.strip()


def find_first_sentence( text ):
    """
    Return the first sentence from the first non-empty line of text.

    Requires:
        - text is markdown, plain text, or None.

    Ensures:
        - Returns the first sentence of the first line with words after stripping spoken syntax.
        - Returns None when text is None or no line has words after stripping syntax.

    Raises:
        - nothing
    """
    if text is None: return None
    for line in text.splitlines():
        plain = strip_spoken_syntax( line )
        if plain == "": continue
        found = SENTENCE_END.match( plain )
        return found.group( 1 ) if found else plain
    return None


def read_markers( lines ):
    """
    Parse marker lines and count unrecognized lines starting with `<<<`.

    Ensures:
        - returns a tuple of (markers, unknown_count).
        - markers lists (line_index, kind, mode) for each line matching the probe grammar.
        - kind is "abstract" or "document", and mode is the optional second word or None.
        - unknown_count counts lines starting with `<<<` that do not match the grammar.

    Raises:
        - nothing
    """
    markers, unknown = [], 0
    for index, line in enumerate( lines ):
        if not line.startswith( "<<<" ): continue
        found = MARKER_PATTERN.match( line )
        if found is None:
            unknown += 1
            continue
        words = found.group( 1 ).split()
        markers.append( ( index, words[ 0 ], words[ 1 ] if len( words ) > 1 else None ) )
    return markers, unknown


def parse_pyramid( text ):
    """
    Parse a final assistant message into a ResponsePyramid with repair metadata.

    Requires:
        - `text` is the final assistant message of a turn.

    Ensures:
        - Returns a `ResponsePyramid` with `spoken`, `abstract`, `document`, `mode`, `needs_repair`, and `repair_reasons`.
        - Honors the first abstract marker and the first document marker after it.
        - Honors the first document marker when no abstract marker is present.
        - Treats other `<<<` lines as body text and strips a single leading space before `<<<`.
        - Populates `spoken` with up to three non-empty, syntax-stripped lines before the first honored marker.
        - Sets `abstract` and `document` to the stripped section bodies, or `None` when absent or empty.
        - Lists every fired code in `repair_reasons` in `REASON_CODES` order, and sets `needs_repair` when any fired.

    Raises:
        - nothing
    """
    lines                  = text.split( "\n" )
    markers, unknown_count = read_markers( lines )
    abstracts = [ marker for marker in markers if marker[ 1 ] == "abstract" ]
    documents = [ marker for marker in markers if marker[ 1 ] == "document" ]
    honored_abstract = abstracts[ 0 ] if abstracts else None
    after            = [ marker for marker in documents if honored_abstract is None or marker[ 0 ] > honored_abstract[ 0 ] ]
    honored_document = after[ 0 ] if after else None

    sections = { "spoken": [], "abstract": [], "document": [] }
    section  = "spoken"
    for index, line in enumerate( lines ):
        if honored_abstract is not None and index == honored_abstract[ 0 ]: section = "abstract"; continue
        if honored_document is not None and index == honored_document[ 0 ]: section = "document"; continue
        sections[ section ].append( line[ 1: ] if line.startswith( " <<<" ) else line )

    heard    = [ line.strip() for line in sections[ "spoken" ] if line.strip() ]
    heard_before_drop = len( heard )
    heard    = [ line for line in heard if not line.startswith( MARKER_START ) ]       # a `<<<` line is never spoken (row 189, answer 4)
    dropped  = heard_before_drop - len( heard )
    abstract = "\n".join( sections[ "abstract" ] ).strip() or None
    document = "\n".join( sections[ "document" ] ).strip() or None
    mode     = None
    reasons  = []

    if any( has_spoken_markup( line ) for line in heard ): reasons.append( "spoken_markup" )
    if len( heard ) > SPOKEN_LINE_LIMIT:
        reasons.append( "spoken_over_three" )
        rest     = "\n".join( heard[ SPOKEN_LINE_LIMIT: ] )
        abstract = rest if abstract is None else f"{rest}\n\n{RULE_LINE}\n\n{abstract}"
        heard    = heard[ :SPOKEN_LINE_LIMIT ]
    spoken = [ line for line in ( strip_spoken_syntax( line ) for line in heard ) if line != "" ]
    if not spoken:
        reasons.append( "spoken_missing" )
        sentence = find_first_sentence( abstract )
        if sentence is None: sentence = find_first_sentence( document )
        spoken = [ sentence if sentence is not None else EMPTY_SPOKEN_SENTENCE ]
    if len( abstracts ) > 1 or len( documents ) > 1: reasons.append( "marker_repeated" )
    if honored_abstract is not None and any( marker[ 0 ] < honored_abstract[ 0 ] for marker in documents ):
        reasons.append( "marker_out_of_order" )
    if unknown_count > 0: reasons.append( "marker_unknown" )
    if dropped > 0 and not { "marker_repeated", "marker_out_of_order", "marker_unknown" } & set( reasons ) and "spoken_markup" not in reasons:
        reasons.append( "spoken_markup" )                     # the escaped line fires none of the marker codes: no reply loses a line unrecorded
    if honored_document is not None:
        mode = honored_document[ 2 ]
        if mode is None:
            mode = "transient"
            reasons.append( "document_mode_missing" )
    reasons = [ code for code in REASON_CODES if code in reasons ]          # always in the order of REASON_CODES, whichever step fired
    return ResponsePyramid( spoken, abstract, document, mode, needs_repair=bool( reasons ), repair_reasons=reasons )


def build_document_slug( first_spoken_line ):
    """
    Build a hyphenated document slug from the first spoken line.

    Ensures:
        - Lower-cases the input and replaces each run of non-alphanumerics with one hyphen.
        - Strips leading and trailing hyphens, then truncates to `SLUG_LENGTH` characters.
        - Removes any trailing hyphen left after truncation.
        - Returns `reply` when the resulting slug is empty.

    Raises:
        - nothing
    """
    slug = re.sub( r"[^a-z0-9]+", "-", first_spoken_line.lower() ).strip( "-" )[ :SLUG_LENGTH ].rstrip( "-" )
    return slug if slug else "reply"


def build_document_name( today, persona_id, slug ):
    """Requires: today is a date. Ensures: `yyyy.mm.dd-<persona_id>-<slug>.md`."""
    return f"{today.strftime( '%Y.%m.%d' )}-{persona_id}-{slug}.md"


def build_link_line( document_mode, name ):
    """
    Build the markdown link line the kernel appends to the abstract.

    Requires:
        - `document_mode` is a key in `DOCUMENT_FOLDERS`

    Ensures:
        - returns `[Open: <name>](/app/docs?path=lupin/<folder>/<name>)` using the folder for `document_mode`

    Raises:
        - KeyError when `document_mode` is not in `DOCUMENT_FOLDERS`
    """
    return f"[Open: {name}](/app/docs?path=lupin/{DOCUMENT_FOLDERS[ document_mode ]}/{name})"


def find_free_name( folder, name ):
    """
    Return an unused Markdown filename in `folder` based on `name`.

    Requires:
        - `name` ends with `.md`.

    Ensures:
        - Returns `name` when `folder / name` does not exist.
        - Otherwise returns the first unused `<stem>-<n>.md` starting at `n = 2`.

    Raises:
        - nothing
    """
    if not ( folder / name ).exists(): return name
    stem, number = name[ :-len( ".md" ) ], 2
    while ( folder / f"{stem}-{number}.md" ).exists(): number += 1
    return f"{stem}-{number}.md"


def write_document( lupin_root, document_mode, persona_id, first_spoken_line, content, today ):
    """
    Atomically write redacted document content to the transient or persistent folder.

    Requires:
        - lupin_root is the kernel lupin root folder containing io/tmp and io/write-ups.
        - document_mode is "transient" or "persistent".
        - content is the document text.

    Ensures:
        - Writes redacted content to io/tmp for transient or io/write-ups for persistent.
        - Names the file via build_document_name, appending -2, -3, and so on on collision.
        - Writes atomically via a temporary file and os.replace.
        - Returns a tuple of the filename and its path relative to lupin_root.
        - Never writes outside those two folders and never deletes a file.

    Raises:
        - ValueError when document_mode is not a known mode.
        - FileNotFoundError when the target folder does not exist.
    """
    if document_mode not in DOCUMENT_MODES: raise ValueError( f"unknown document mode {document_mode!r}: knows {', '.join( DOCUMENT_MODES )}" )
    folder = Path( lupin_root ) / DOCUMENT_FOLDERS[ document_mode ]
    if not folder.is_dir(): raise FileNotFoundError( f"{folder} is missing: the kernel does not create it" )
    name = find_free_name( folder, build_document_name( today, persona_id, build_document_slug( first_spoken_line ) ) )
    with tempfile.NamedTemporaryFile( "w", encoding="utf-8", dir=folder, prefix=".tmp-", delete=False ) as temporary:
        temporary.write( redact( content ) )
    os.replace( temporary.name, folder / name )
    return name, f"{DOCUMENT_FOLDERS[ document_mode ]}/{name}"


def cut_abstract_head( abstract, threshold ):
    """
    Return the leading head of an abstract up to a character threshold.

    Ensures:
        - Cuts at the last blank line at or before threshold when one exists.
        - Without a blank line, cuts at threshold on a word boundary.
        - Cuts at threshold itself when the head contains no space.
        - Strips trailing whitespace from the returned head.

    Raises:
        - nothing
    """
    window = abstract[ :threshold + 1 ]
    blank  = window.rfind( "\n\n" )
    if blank > 0: return abstract[ :blank ].rstrip()
    head = abstract[ :threshold ]
    if len( abstract ) > threshold and not abstract[ threshold ].isspace():
        space = head.rfind( " " )
        if space > 0: head = head[ :space ]
    return head.rstrip()


def finalize_pyramid( pyramid, persona_id, lupin_root, documents_enabled, spill_threshold_characters, today ):
    """
    Redact a parsed pyramid, spill long abstracts, and write any document file.

    Requires:
        - pyramid comes from parse_pyramid.
        - spill_threshold_characters is a positive integer.

    Ensures:
        - Redacts pyramid.abstract when present.
        - When documents_enabled is False, appends redacted pyramid.document after a rule line and writes no file.
        - When redacted abstract exceeds spill_threshold_characters, writes it with any document block to a file.
        - On spill, keeps the cut abstract head with a link line and sets abstract_spilled to True.
        - When a document exists without spill, writes it as given and appends the link line.
        - Uses pyramid.document_mode when set, or transient otherwise, and sets document_mode and document_path.
        - Returns the same pyramid instance.

    Raises:
        - nothing
    """
    abstract = redact( pyramid.abstract ) if pyramid.abstract is not None else None
    if not documents_enabled:
        if pyramid.document is not None:
            document = redact( pyramid.document )
            pyramid.abstract = document if abstract is None else f"{abstract}\n\n{RULE_LINE}\n\n{document}"
            pyramid.document = None
            pyramid.document_mode = None
        else:
            pyramid.abstract = abstract
        return pyramid
    first_line = pyramid.spoken[ 0 ] if pyramid.spoken else ""
    if abstract is not None and len( abstract ) > spill_threshold_characters:
        content = abstract if pyramid.document is None else f"{abstract}\n\n{RULE_LINE}\n\n{pyramid.document}"
        mode    = pyramid.document_mode if pyramid.document_mode is not None else "transient"
        name, path = write_document( lupin_root, mode, persona_id, first_line, content, today )
        pyramid.abstract         = f"{cut_abstract_head( abstract, spill_threshold_characters )}\n\n{build_link_line( mode, name )}"
        pyramid.abstract_spilled = True
    elif pyramid.document is not None:
        mode = pyramid.document_mode if pyramid.document_mode is not None else "transient"
        name, path = write_document( lupin_root, mode, persona_id, first_line, pyramid.document, today )
        link = build_link_line( mode, name )
        pyramid.abstract = link if abstract is None else f"{abstract}\n\n{link}"
    else:
        pyramid.abstract = abstract
        return pyramid
    pyramid.document_mode = mode
    pyramid.document_path = path
    return pyramid
