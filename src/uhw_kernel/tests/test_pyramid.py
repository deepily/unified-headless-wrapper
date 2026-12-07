"""
Unit tests for pyramid parsing, repair, abstract spilling, and document naming.
"""
import datetime

import pytest

from uhw_kernel import pyramid
from uhw_kernel.pyramid import ( build_document_name, build_document_slug, build_link_line, cut_abstract_head, finalize_pyramid,
                                 parse_pyramid, strip_spoken_syntax, write_document )

TODAY       = datetime.date( 2026, 12, 1 )
FLEET_KEY   = "ck_live_" + "a1B2_-" * 12


def reasons( text ):
    """
    Return the repair reasons produced by parsing the given pyramid text.

    Ensures:
        - Returns the `repair_reasons` attribute of the `parse_pyramid(text)` result.

    Raises:
        - nothing
    """
    return parse_pyramid( text ).repair_reasons


# ---------------------------------------------------------------- Voice-1

def test_voice_1_well_formed_cases_need_no_repair():
    """
    Verify well-formed voice 1 pyramid texts parse without repair flags.

    Tests five valid samples covering plain text, multiline text, abstract blocks,
    persistent documents, and combined abstract and transient document blocks.

    Ensures:
        - Each sample parses with needs_repair set to False and empty repair_reasons.

    Raises:
        - AssertionError when any sample triggers repair or records repair reasons.
    """
    for text in ( "Done.",
                  "Done.\nIt worked.\nNothing else.",
                  "Done.\n<<<abstract\n| a | b |\n|---|---|",
                  "Done.\n<<<document persistent\n# Title\nBody",
                  "Done.\n<<<abstract\nDetail.\n<<<document transient\nFull text." ):
        parsed = parse_pyramid( text )
        assert parsed.needs_repair is False and parsed.repair_reasons == [], text


def test_voice_1_the_three_parts_are_split_at_the_markers():
    """
    Verify that parse_pyramid splits input into spoken, abstract, and document parts.

    Ensures:
        - Spoken lines, abstract text, document text, and persistent mode match expected values.

    Raises:
        - AssertionError when any parsed field differs from the expected value.
    """
    parsed = parse_pyramid( "Line one.\nLine two.\n<<<abstract\nDetail here.\n\nMore.\n<<<document persistent\n# Doc\nText\n" )
    assert parsed.spoken == [ "Line one.", "Line two." ]
    assert parsed.abstract == "Detail here.\n\nMore."
    assert ( parsed.document, parsed.document_mode ) == ( "# Doc\nText", "persistent" )


def test_voice_1_spoken_markup_is_set_and_the_syntax_is_stripped():
    """
    Verify that spoken markup is stripped and recorded as a repair reason.

    Ensures:
        - Markdown syntax sets the spoken_markup repair reason and is removed from spoken text.
        - Markdown links preserve their visible text in the spoken output.
        - Underscores in snake_case identifiers do not trigger the spoken_markup repair reason.

    Raises:
        - AssertionError when parse_pyramid fails to strip markup or misclassifies snake_case.
    """
    for line in ( "**Done** it.", "Use `ls` now.", "See [the page](http://x/y).", "- a list item", "1. numbered", "# Heading" ):
        parsed = parse_pyramid( line )
        assert parsed.repair_reasons == [ "spoken_markup" ], line
        assert "*" not in parsed.spoken[ 0 ] and "`" not in parsed.spoken[ 0 ] and "](" not in parsed.spoken[ 0 ]
    assert parse_pyramid( "See [the page](http://x/y)." ).spoken == [ "See the page." ]
    assert parse_pyramid( "snake_case_name stays." ).repair_reasons == []


def test_voice_1_spoken_over_three_speaks_three_and_moves_the_rest_under_a_rule():
    """
    Verify parse_pyramid keeps three spoken lines and moves overflow into the abstract.

    Ensures:
        - `spoken_over_three` is recorded in `repair_reasons`.
        - Only the first three spoken lines remain in `spoken`.
        - Overflow lines prepend existing abstract text separated by a horizontal rule.
        - Overflow lines become the abstract when no prior abstract exists.

    Raises:
        - AssertionError when any assertion fails.
    """
    parsed = parse_pyramid( "One.\nTwo.\nThree.\nFour.\nFive.\n<<<abstract\nOld detail." )
    assert parsed.repair_reasons == [ "spoken_over_three" ]
    assert parsed.spoken == [ "One.", "Two.", "Three." ]
    assert parsed.abstract == "Four.\nFive.\n\n---\n\nOld detail."
    assert parse_pyramid( "A.\nB.\nC.\nD." ).abstract == "D."


def test_voice_1_spoken_missing_speaks_the_first_sentence_of_the_abstract_then_the_document_then_a_fixed_line():
    """
    Verify spoken fallback order when the spoken section is missing.

    Checks heading extraction, Markdown stripping, document fallback, and the default card message. Also verifies that each missing-spoken input records the spoken_missing reason.

    Ensures:
        - parse_pyramid falls back from abstract heading or first sentence to document first sentence, then the fixed line.
        - reasons includes spoken_missing for abstract-only, document-only, and empty inputs.

    Raises:
        - AssertionError when any spoken fallback or reason assertion fails.
    """
    assert parse_pyramid( "<<<abstract\n## Result\nIt passed. Then more.\n" ).spoken == [ "Result" ]
    assert parse_pyramid( "<<<abstract\nIt **passed**. Then more." ).spoken == [ "It passed." ]
    assert parse_pyramid( "<<<document transient\nFull text. More." ).spoken == [ "Full text." ]
    assert parse_pyramid( "" ).spoken == [ "The reply is on the card." ]
    for text in ( "<<<abstract\nx", "<<<document persistent\nx", "" ): assert "spoken_missing" in reasons( text )


def test_voice_1_marker_repeated_honors_the_first_of_each_and_the_rest_is_body_text():
    """
    Verify repeated markers keep the first occurrence and treat later ones as body text.

    Ensures:
        - parse_pyramid records marker_repeated in repair_reasons.
        - Duplicate abstract and document markers remain in their section bodies.
        - document_mode reflects the first document marker (transient).

    Raises:
        - AssertionError when any parsed field or repair reason does not match.
    """
    parsed = parse_pyramid( "Hi.\n<<<abstract\nA1\n<<<abstract\nA2\n<<<document transient\nD1\n<<<document persistent\nD2" )
    assert parsed.repair_reasons == [ "marker_repeated" ]
    assert parsed.abstract == "A1\n<<<abstract\nA2" and parsed.document == "D1\n<<<document persistent\nD2"
    assert parsed.document_mode == "transient"


def test_voice_1_marker_out_of_order_makes_an_early_document_marker_body_text():
    """
    Verify that an early document marker is dropped and its body becomes spoken text.

    Ensures:
        - repair_reasons equals ["marker_out_of_order"].
        - document is None and abstract equals "A".
        - spoken equals ["Hi.", "D"] without including the misplaced marker.

    Raises:
        - AssertionError when parse_pyramid does not match the expected output.
    """
    parsed = parse_pyramid( "Hi.\n<<<document persistent\nD\n<<<abstract\nA" )
    assert parsed.repair_reasons == [ "marker_out_of_order" ]
    assert parsed.document is None and parsed.abstract == "A"
    assert parsed.spoken == [ "Hi.", "D" ]                       # the misplaced marker is dropped, never spoken


def test_voice_1_marker_unknown_is_body_text():
    """
    Verify unknown markers stay in body text and record a repair reason.

    Ensures:
        - Unknown markers remain in the preceding section's body text.
        - The repair reasons list contains `"marker_unknown"` and `document` is `None`.

    Raises:
        - AssertionError when the parsed pyramid does not match expectations.
    """
    parsed = parse_pyramid( "Hi.\n<<<abstract\nA\n<<<appendix\nB\n<<<document later\nC" )
    assert parsed.repair_reasons == [ "marker_unknown" ]
    assert parsed.abstract == "A\n<<<appendix\nB\n<<<document later\nC" and parsed.document is None


def test_voice_1_document_mode_missing_becomes_transient():
    """
    Verify that a document fence without a mode defaults to transient.

    Ensures:
        - parse_pyramid records document_mode_missing in repair_reasons and sets document_mode to transient.

    Raises:
        - AssertionError when the parsed repair reasons or document mode do not match.
    """
    parsed = parse_pyramid( "Hi.\n<<<document\nText" )
    assert parsed.repair_reasons == [ "document_mode_missing" ] and parsed.document_mode == "transient"


def test_voice_1_a_line_with_one_leading_space_before_the_marker_is_body_text_without_the_space():
    """
    Verify that a single leading space escapes a pyramid marker.

    Checks both an escaped marker inside an abstract body and an escaped marker in spoken text.

    Ensures:
        - An escaped marker inside a section is kept as body text with its leading space removed.
        - An escaped marker in spoken text is dropped and recorded as a spoken_markup repair reason.

    Raises:
        - AssertionError when parse_pyramid fails to unescape or record the escaped marker.
    """
    parsed = parse_pyramid( "Hi.\n<<<abstract\nKeep:\n <<<document persistent\nnot a marker" )
    assert parsed.needs_repair is False and parsed.document is None
    assert parsed.abstract == "Keep:\n<<<document persistent\nnot a marker"
    escaped = parse_pyramid( " <<<abstract\nHi." )
    assert escaped.spoken == [ "Hi." ] and escaped.repair_reasons == [ "spoken_markup" ]      # an escaped line, once its space is removed, is dropped and recorded


def test_voice_1_reason_codes_come_in_the_order_of_the_table():
    """
    Verify that reason codes are returned in pyramid.REASON_CODES table order.

    Ensures:
        - `reasons` returns all five triggered codes in `pyramid.REASON_CODES` order for a multi-violation input.
        - `reasons` returns `["marker_out_of_order"]` for an out-of-order marker input.

    Raises:
        - AssertionError when returned reason codes do not match the expected values or order.
    """
    text = "**A**\nB\nC\nD\n<<<document\nd\n<<<abstract\na\n<<<abstract\nz\n<<<appendix"
    assert reasons( text ) == [ "spoken_markup", "spoken_over_three", "marker_repeated", "marker_out_of_order", "marker_unknown" ]
    assert reasons( "A.\n<<<document\nd\n<<<abstract" ) == [ "marker_out_of_order" ]
    codes = reasons( text )
    assert codes == sorted( codes, key=pyramid.REASON_CODES.index )


def test_voice_1_the_parser_never_raises_and_changes_no_word():
    """
    Verify parse_pyramid handles edge inputs and preserves abstract text.

    Ensures:
        - parse_pyramid returns non-empty spoken text for empty, malformed, CRLF, and Unicode inputs
        - parse_pyramid preserves the exact wording of the abstract section

    Raises:
        - AssertionError when an assertion fails
    """
    for text in ( "", "\n\n", "<<<", "<<<abstract", "x\r\n<<<abstract\r\ny", "ünïcode.\n<<<abstract\nb" ):
        assert parse_pyramid( text ).spoken
    parsed = parse_pyramid( "Fine.\nGood.\n<<<abstract\nThe same words, kept." )
    assert parsed.abstract == "The same words, kept."


def test_strip_spoken_syntax_leaves_plain_text_alone():
    """
    Verify that strip_spoken_syntax preserves plain text and trims outer whitespace.

    Ensures:
        - Plain text with punctuation, math operators, and underscores passes through unchanged.
        - Leading and trailing whitespace is trimmed.

    Raises:
        - AssertionError when strip_spoken_syntax modifies the inner text or retains outer whitespace.
    """
    assert strip_spoken_syntax( "  plain words, 2 * 3 = 6 and a_b  " ) == "plain words, 2 * 3 = 6 and a_b"


# ---------------------------------------------------------------- the document

def test_the_slug_is_folded_cut_and_never_empty():
    """
    Verify that build_document_slug folds case, truncates cleanly, and avoids empty slugs.

    Ensures:
        - punctuation and mixed case fold into lowercase hyphen-separated tokens
        - empty or punctuation-only inputs fall back to "reply"
        - long inputs truncate to at most 40 characters without a trailing hyphen

    Raises:
        - AssertionError when build_document_slug violates any slug formatting rule
    """
    assert build_document_slug( "Hello, World! It's 5 o'clock." ) == "hello-world-it-s-5-o-clock"
    assert build_document_slug( "---" ) == "reply" and build_document_slug( "" ) == "reply"
    assert len( build_document_slug( "word " * 30 ) ) <= 40
    assert build_document_slug( "The quarterly numbers for the northeast, restated" ) == "the-quarterly-numbers-for-the-northeast"   # no hyphen left by the cut


def test_row_189_repair_reasons_stay_in_the_order_of_the_reason_codes():
    """
    Verify that repair reasons follow the canonical reason-code order.

    Parses two malformed inputs that trigger multiple repair reasons and checks both the order and the exact set of reported codes.

    Ensures:
        - Reported repair reasons match the expected set and appear in canonical order.

    Raises:
        - AssertionError when repair reasons are out of order or differ from expected codes.
    """
    from uhw_kernel.pyramid import REASON_CODES
    for text, expected in [ ( "a\nb\nc\nd\n <<<abstract", [ "spoken_over_three", "spoken_markup" ] ),
                            ( " <<<abstract\n", [ "spoken_missing", "spoken_markup" ] ) ]:
        reasons = parse_pyramid( text ).repair_reasons
        assert reasons == [ code for code in REASON_CODES if code in reasons ], ( text, reasons )
        assert set( reasons ) == set( expected ), ( text, reasons )


def test_row_189_a_marker_line_is_never_spoken_whatever_its_kind():
    """
    Verify marker lines are never spoken and document helpers format names and links.

    Ensures:
        - Marker lines starting with `<<<` are omitted from `parse_pyramid` spoken output.
        - Inline `<<` and mid-line `<<<` tokens remain in spoken output.
        - `build_document_name` and `build_link_line` produce expected filenames and markdown links.

    Raises:
        - AssertionError when any assertion fails.
    """
    assert parse_pyramid( "Done.\n<<<summary\nMore." ).spoken == [ "Done.", "More." ]
    assert parse_pyramid( "Done.\n  <<<anything\nMore." ).spoken == [ "Done.", "More." ]
    assert parse_pyramid( "One << two.\na <<<b" ).spoken == [ "One << two.", "a <<<b" ]
    only = parse_pyramid( "<<<document\nBody" )
    assert "<<<document" not in only.spoken
    assert build_document_name( TODAY, "a1b2c3d4", "plan" ) == "2026.12.01-a1b2c3d4-plan.md"
    assert build_link_line( "transient", "x.md" ) == "[Open: x.md](/app/docs?path=lupin/io/tmp/x.md)"
    assert build_link_line( "persistent", "x.md" ) == "[Open: x.md](/app/docs?path=lupin/io/write-ups/x.md)"


@pytest.fixture
def lupin_root( tmp_path ):
    """
    Create a temporary Lupin root directory with io subdirectories.

    Requires:
        - tmp_path is a writable Path provided by pytest.

    Ensures:
        - Returns tmp_path with io/tmp and io/write-ups directories created.

    Raises:
        - nothing
    """
    ( tmp_path / "io" / "tmp" ).mkdir( parents=True )
    ( tmp_path / "io" / "write-ups" ).mkdir( parents=True )
    return tmp_path


def test_a_document_is_written_after_redaction_in_its_folder_and_a_collision_takes_a_number( lupin_root ):
    """
    Verify write_document redacts secrets, routes folders, and numbers collisions.

    Requires:
        - lupin_root is a writable test root directory.

    Ensures:
        - Transient documents land in io/tmp/ with redacted fleet keys.
        - Filename collisions receive sequential numeric suffixes.
        - Persistent documents land in io/write-ups/ and no .tmp- files remain.

    Raises:
        - AssertionError when any document writing or redaction check fails.
    """
    name, path = write_document( lupin_root, "transient", "a1b2c3d4", "Plan it.", f"key {FLEET_KEY}", TODAY )
    assert ( name, path ) == ( "2026.12.01-a1b2c3d4-plan-it.md", "io/tmp/2026.12.01-a1b2c3d4-plan-it.md" )
    assert FLEET_KEY not in ( lupin_root / path ).read_text() and "<redacted:fleet_key:" in ( lupin_root / path ).read_text()
    assert write_document( lupin_root, "transient", "a1b2c3d4", "Plan it.", "x", TODAY )[ 0 ].endswith( "plan-it-2.md" )
    assert write_document( lupin_root, "transient", "a1b2c3d4", "Plan it.", "x", TODAY )[ 0 ].endswith( "plan-it-3.md" )
    assert write_document( lupin_root, "persistent", "a1b2c3d4", "Plan it.", "x", TODAY )[ 1 ].startswith( "io/write-ups/" )
    assert sorted( path.name for path in ( lupin_root / "io" / "tmp" ).iterdir() if path.name.startswith( ".tmp-" ) ) == []


def test_a_document_refuses_an_unknown_mode_and_a_missing_folder( lupin_root, tmp_path_factory ):
    """
    Verify that write_document rejects an unknown mode and a missing folder.

    Ensures:
        - Passing an unknown mode raises ValueError.
        - Passing a root without the expected folder raises FileNotFoundError.

    Raises:
        - nothing
    """
    with pytest.raises( ValueError ): write_document( lupin_root, "forever", "a1b2c3d4", "x", "y", TODAY )
    with pytest.raises( FileNotFoundError ): write_document( tmp_path_factory.mktemp( "empty" ), "transient", "a1b2c3d4", "x", "y", TODAY )


# ---------------------------------------------------------------- the spill

def test_a_model_written_document_is_written_and_linked_without_a_spill( lupin_root ):
    """
    Verify a persistent document is saved and linked without spilling the abstract.

    Requires:
        - lupin_root is a writable temporary directory path.

    Ensures:
        - finalize_pyramid writes the document body to the expected persistent path.
        - The abstract remains unspilled and includes the markdown link to the saved document.

    Raises:
        - AssertionError when any finalization or file-content assertion fails.
    """
    parsed = finalize_pyramid( parse_pyramid( "Report ready.\n<<<abstract\nShort.\n<<<document persistent\nFull." ),
                               "a1b2c3d4", lupin_root, True, 2000, TODAY )
    assert parsed.abstract_spilled is False and parsed.document_mode == "persistent"
    assert parsed.document_path == "io/write-ups/2026.12.01-a1b2c3d4-report-ready.md"
    assert parsed.abstract == "Short.\n\n[Open: 2026.12.01-a1b2c3d4-report-ready.md](/app/docs?path=lupin/io/write-ups/2026.12.01-a1b2c3d4-report-ready.md)"
    assert ( lupin_root / parsed.document_path ).read_text() == "Full."


def test_a_short_abstract_with_no_document_writes_nothing( lupin_root ):
    """
    Verify finalizing a short abstract without a document writes no markdown files.

    Requires:
        - lupin_root is a Path pointing to the test root directory.

    Ensures:
        - The parsed abstract stays inline with no document path, mode, or spill flag set.
        - No markdown files are created under the io directory.

    Raises:
        - nothing
    """
    parsed = finalize_pyramid( parse_pyramid( "Hi.\n<<<abstract\nShort." ), "a1b2c3d4", lupin_root, True, 2000, TODAY )
    assert ( parsed.abstract, parsed.document_path, parsed.document_mode, parsed.abstract_spilled ) == ( "Short.", None, None, False )
    assert list( ( lupin_root / "io" ).rglob( "*.md" ) ) == []


def test_an_abstract_over_the_threshold_spills_to_a_transient_document_and_the_card_keeps_the_head( lupin_root ):
    """
    Verify that an oversized abstract spills to a transient document and keeps its head.

    Requires:
        - lupin_root is a writable temporary directory path.

    Ensures:
        - finalize_pyramid marks the abstract as spilled in transient mode.
        - The card abstract keeps the first two paragraphs and appends a link.
        - The transient file stores the full stripped abstract text.

    Raises:
        - AssertionError when spill metadata, link format, or file contents do not match.
    """
    abstract = "First paragraph here.\n\nSecond paragraph here.\n\n" + "tail " * 100
    parsed   = finalize_pyramid( parse_pyramid( f"Big one.\n<<<abstract\n{abstract}" ), "a1b2c3d4", lupin_root, True, 60, TODAY )
    assert parsed.abstract_spilled is True and parsed.document_mode == "transient"
    head, _, link = parsed.abstract.partition( "\n\n[Open:" )
    assert head == "First paragraph here.\n\nSecond paragraph here." and link.startswith( " 2026.12.01-a1b2c3d4-big-one.md](/app/docs?path=lupin/io/tmp/" )
    assert ( lupin_root / parsed.document_path ).read_text() == abstract.strip()


def test_a_spill_merges_the_model_document_after_a_rule_and_persistent_wins( lupin_root ):
    """
    Verify that an abstract spill merges the model document after a rule in persistent mode.

    Requires:
        - lupin_root is a writable temporary root directory.

    Ensures:
        - parsed.document_mode is "persistent" and the file is written under "io/write-ups/".
        - The written file ends with a horizontal rule followed by the model document text.

    Raises:
        - AssertionError when the merged file content or document mode does not match.
    """
    parsed = finalize_pyramid( parse_pyramid( "Big.\n<<<abstract\n" + "word " * 50 + "\n<<<document persistent\nDOC" ),
                               "a1b2c3d4", lupin_root, True, 40, TODAY )
    assert parsed.document_mode == "persistent" and parsed.document_path.startswith( "io/write-ups/" )
    assert ( lupin_root / parsed.document_path ).read_text().endswith( "\n\n---\n\nDOC" )


def test_the_head_is_cut_on_a_word_boundary_when_there_is_no_blank_line():
    """
    Verify `cut_abstract_head` cuts on word boundaries, blank lines, and character limits.

    Ensures:
        - Word-boundary truncation stops before the length limit when no blank line exists.
        - Blank-line truncation takes precedence when a double newline appears before the limit.
        - Hard character truncation applies when no whitespace exists within the limit.

    Raises:
        - AssertionError when any truncation check fails.
    """
    assert cut_abstract_head( "alpha beta gamma delta", 12 ) == "alpha beta"
    assert cut_abstract_head( "alpha beta\n\ngamma delta", 15 ) == "alpha beta"
    assert cut_abstract_head( "abcdefghij", 5 ) == "abcde"


def test_the_card_carries_no_secret_and_the_threshold_counts_after_redaction( lupin_root ):
    """
    Verify that abstract redaction removes the secret before checking the spill threshold.

    A 72-character key is replaced by a short marker, so the finalized abstract does not spill.

    Requires:
        - `lupin_root` is a valid test directory fixture.

    Ensures:
        - `FLEET_KEY` is absent from `parsed.abstract`.
        - `parsed.abstract_spilled` is `False`.

    Raises:
        - AssertionError when the secret remains in the abstract or the abstract spills.
    """
    parsed = finalize_pyramid( parse_pyramid( f"Hi.\n<<<abstract\n{FLEET_KEY}" ), "a1b2c3d4", lupin_root, True, 2000, TODAY )
    assert FLEET_KEY not in parsed.abstract and parsed.abstract_spilled is False     # 72 characters become a short marker


def test_documents_off_leaves_the_document_block_on_the_card_redacted_and_writes_no_file( lupin_root ):
    """
    Verify disabled documents keep redacted text in abstract and write no files.

    Requires:
        - lupin_root is a path fixture for checking written files.

    Ensures:
        - Abstract includes redacted document text, separated by a divider when an abstract exists.
        - Document fields remain None, abstract_spilled is False, and no markdown files are written.

    Raises:
        - AssertionError when finalize_pyramid writes a file or leaves secrets unredacted.
    """
    parsed = finalize_pyramid( parse_pyramid( f"Hi.\n<<<abstract\nA\n<<<document transient\nD {FLEET_KEY}" ), "a1b2c3d4", lupin_root, False, 1, TODAY )
    assert parsed.abstract.startswith( "A\n\n---\n\nD <redacted:fleet_key:" ) and FLEET_KEY not in parsed.abstract
    assert parsed.document is None and parsed.document_path is None and not parsed.abstract_spilled
    assert list( ( lupin_root / "io" ).rglob( "*.md" ) ) == []
    only = finalize_pyramid( parse_pyramid( f"Hi.\n<<<document transient\nD {FLEET_KEY}" ), "a1b2c3d4", lupin_root, False, 1, TODAY )
    assert only.abstract.startswith( "D <redacted:fleet_key:" ) and FLEET_KEY not in only.abstract


def test_an_abstract_of_exactly_the_threshold_does_not_spill_and_one_more_does( lupin_root ):
    """
    Verify that abstract spilling triggers only when length exceeds the threshold.

    Requires:
        - lupin_root is a writable test directory fixture.

    Ensures:
        - An abstract matching the 50-character threshold stays inline with no document path.
        - An abstract of 51 characters spills and populates a document path.

    Raises:
        - AssertionError when spill behavior or document path assignment violates the threshold.
    """
    exact = finalize_pyramid( parse_pyramid( "Hi.\n<<<abstract\n" + "x" * 50 ), "a1b2c3d4", lupin_root, True, 50, TODAY )
    assert exact.abstract_spilled is False and exact.document_path is None and exact.abstract == "x" * 50
    over  = finalize_pyramid( parse_pyramid( "Hi.\n<<<abstract\n" + "x" * 51 ), "a1b2c3d4", lupin_root, True, 50, TODAY )
    assert over.abstract_spilled is True and over.document_path is not None


def test_a_spoken_line_made_only_of_syntax_is_dropped_and_spoken_missing_runs_when_none_is_left():
    """
    Verify syntax-only spoken lines are dropped and spoken_missing runs when none remain.

    Ensures:
        - A syntax-only line before a real line is dropped from spoken output.
        - When only syntax precedes an abstract, the first abstract sentence is spoken and spoken_missing is recorded.
        - When input contains only syntax, the fallback card reply is spoken.

    Raises:
        - AssertionError when any assertion fails.
    """
    assert parse_pyramid( "``\nreal line" ).spoken == [ "real line" ]
    parsed = parse_pyramid( "``\n<<<abstract\nIt is on the card. More." )
    assert parsed.spoken == [ "It is on the card." ] and "spoken_missing" in parsed.repair_reasons
    assert parse_pyramid( "``" ).spoken == [ "The reply is on the card." ]
