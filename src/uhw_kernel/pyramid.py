"""The response pyramid: the spoken, abstract and document split of a reply (voice out spec, Sections 4 to 6).

Extends `parse_pyramid` of `src/captures/c9_c10_pyramid_probe.py`: the parser keeps the probe's marker grammar and adds
the four shape rules, the seven reason codes and their mechanical repair (no model, no new word), the abstract spill,
the document's name and its atomic write. Text written to a document or left on the card passes through `redact()`,
imported from `redaction.py` (neither this module nor `session_log.py` imports the other). Standard library only.

Settings are parameters: the caller reads `kernel lupin root`, `kernel voice out documents` and
`kernel voice out abstract spill characters` from the kernel's settings; nothing here has a default for them.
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
    Requires: line is one line of text
    Ensures: the line with list, heading, emphasis, code and link syntax removed (a link becomes its label), trimmed;
             a line holding none of that syntax comes back as `line.strip()`
    """
    line = LIST_PREFIX.sub( "", line )
    line = HEADING_PREFIX.sub( "", line )
    line = LINK_SYNTAX.sub( r"\1", line )
    line = line.replace( "`", "" )
    line = STAR_EMPHASIS.sub( r"\2", line )
    line = UNDERSCORE_EMPHASIS.sub( r"\2", line )
    return line.strip()


def has_spoken_markup( line ):
    """Ensures: True when the line holds markdown emphasis, a code fence or span, a link, or list or heading syntax."""
    return strip_spoken_syntax( line ) != line.strip()


def find_first_sentence( text ):
    """
    Requires: text is markdown or plain text, or None
    Ensures: the first sentence of the first line of text that has any words once its syntax is stripped; None when none has
    """
    if text is None: return None
    for line in text.splitlines():
        plain = strip_spoken_syntax( line )
        if plain == "": continue
        found = SENTENCE_END.match( plain )
        return found.group( 1 ) if found else plain
    return None


def read_markers( lines ):
    """Ensures: ( markers, unknown_count ): markers is [ ( line index, "abstract" | "document", mode word or None ) ] for each
    line that is a marker by the probe's grammar; unknown_count counts the other lines that begin `<<<`."""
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
    Requires: text is the final assistant message of a turn
    Ensures:
        - returns a ResponsePyramid; never raises
        - the honored markers are the first abstract marker and the first document marker after it (the first document
          marker when there is no abstract marker); every other `<<<` line is body text, and a line beginning ` <<<`
          (one space) is body text with the space removed
        - spoken holds the lines before the first honored marker that are not empty once their syntax is stripped, and after repair at most three
        - abstract and document are the stripped bodies, None when absent or empty
        - repair_reasons lists, in the order of REASON_CODES, every code that fired; needs_repair is true when any did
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
    Ensures: the line lower-cased, each run of non-alphanumerics folded to one hyphen, leading and trailing hyphens
             dropped, then cut at SLUG_LENGTH characters and a hyphen left at the end dropped; `reply` when nothing is left
    """
    slug = re.sub( r"[^a-z0-9]+", "-", first_spoken_line.lower() ).strip( "-" )[ :SLUG_LENGTH ].rstrip( "-" )
    return slug if slug else "reply"


def build_document_name( today, persona_id, slug ):
    """Requires: today is a date. Ensures: `yyyy.mm.dd-<persona_id>-<slug>.md`."""
    return f"{today.strftime( '%Y.%m.%d' )}-{persona_id}-{slug}.md"


def build_link_line( document_mode, name ):
    """Ensures: the line the kernel appends to the abstract, `[Open: <name>](/app/docs?path=lupin/<folder>/<name>)`."""
    return f"[Open: {name}](/app/docs?path=lupin/{DOCUMENT_FOLDERS[ document_mode ]}/{name})"


def find_free_name( folder, name ):
    """Ensures: `name` when no such file is in folder, else the name with `-2`, `-3`, … before `.md`, the first free one."""
    if not ( folder / name ).exists(): return name
    stem, number = name[ :-len( ".md" ) ], 2
    while ( folder / f"{stem}-{number}.md" ).exists(): number += 1
    return f"{stem}-{number}.md"


def write_document( lupin_root, document_mode, persona_id, first_spoken_line, content, today ):
    """
    Requires:
        - lupin_root is the folder named by `kernel lupin root`, holding `io/tmp` and `io/write-ups`
        - document_mode is "transient" or "persistent"; content is the document's text
    Ensures:
        - writes `content` after `redact()` under io/tmp (transient) or io/write-ups (persistent), named by
          build_document_name, a collision taking `-2`, `-3`, …; the write is atomic (temp file, then os.replace)
        - returns ( the name, the path relative to lupin_root )
        - never writes outside those two folders and never deletes a file
    Raises: ValueError for another mode; FileNotFoundError when the folder is missing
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
    """Ensures: the head of the abstract: cut at the last blank line at or before threshold; with no blank line there, at
    threshold on a word boundary (at threshold itself when the head holds no space)."""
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
    Requires:
        - pyramid comes from parse_pyramid; the other arguments are the three settings and the date as the caller read them
        - spill_threshold_characters is a positive integer
    Ensures:
        - the abstract passes through `redact()`
        - documents off: the document block, after `redact()`, stays on the card after the abstract under a `---` rule; no file, no spill
        - an abstract over the threshold (counted after redact(), before the link line) is written whole, with the
          document block after a `---` rule if there is one, as a document whose mode is the model's (`persistent` wins
          over `transient`; `transient` when the model gave none); the card keeps the head (cut_abstract_head), a blank
          line and the link line, and abstract_spilled is True
        - a model-written document with no spill is written as it is, in the model's mode, and the link line follows the abstract
        - sets document_mode and document_path; changes no word of the model's text
        - returns the same pyramid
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
