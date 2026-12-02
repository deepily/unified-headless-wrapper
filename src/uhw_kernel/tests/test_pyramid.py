"""Voice-1 (the parser) of the voice out spec, Section 9, and unit tests of the repair, the spill and the document's name."""
import datetime

import pytest

from uhw_kernel import pyramid
from uhw_kernel.pyramid import ( build_document_name, build_document_slug, build_link_line, cut_abstract_head, finalize_pyramid,
                                 parse_pyramid, strip_spoken_syntax, write_document )

TODAY       = datetime.date( 2026, 12, 1 )
FLEET_KEY   = "ck_live_" + "a1B2_-" * 12


def reasons( text ):
    return parse_pyramid( text ).repair_reasons


# ---------------------------------------------------------------- Voice-1

def test_voice_1_well_formed_cases_need_no_repair():
    for text in ( "Done.",
                  "Done.\nIt worked.\nNothing else.",
                  "Done.\n<<<abstract\n| a | b |\n|---|---|",
                  "Done.\n<<<document persistent\n# Title\nBody",
                  "Done.\n<<<abstract\nDetail.\n<<<document transient\nFull text." ):
        parsed = parse_pyramid( text )
        assert parsed.needs_repair is False and parsed.repair_reasons == [], text


def test_voice_1_the_three_parts_are_split_at_the_markers():
    parsed = parse_pyramid( "Line one.\nLine two.\n<<<abstract\nDetail here.\n\nMore.\n<<<document persistent\n# Doc\nText\n" )
    assert parsed.spoken == [ "Line one.", "Line two." ]
    assert parsed.abstract == "Detail here.\n\nMore."
    assert ( parsed.document, parsed.document_mode ) == ( "# Doc\nText", "persistent" )


def test_voice_1_spoken_markup_is_set_and_the_syntax_is_stripped():
    for line in ( "**Done** it.", "Use `ls` now.", "See [the page](http://x/y).", "- a list item", "1. numbered", "# Heading" ):
        parsed = parse_pyramid( line )
        assert parsed.repair_reasons == [ "spoken_markup" ], line
        assert "*" not in parsed.spoken[ 0 ] and "`" not in parsed.spoken[ 0 ] and "](" not in parsed.spoken[ 0 ]
    assert parse_pyramid( "See [the page](http://x/y)." ).spoken == [ "See the page." ]
    assert parse_pyramid( "snake_case_name stays." ).repair_reasons == []


def test_voice_1_spoken_over_three_speaks_three_and_moves_the_rest_under_a_rule():
    parsed = parse_pyramid( "One.\nTwo.\nThree.\nFour.\nFive.\n<<<abstract\nOld detail." )
    assert parsed.repair_reasons == [ "spoken_over_three" ]
    assert parsed.spoken == [ "One.", "Two.", "Three." ]
    assert parsed.abstract == "Four.\nFive.\n\n---\n\nOld detail."
    assert parse_pyramid( "A.\nB.\nC.\nD." ).abstract == "D."


def test_voice_1_spoken_missing_speaks_the_first_sentence_of_the_abstract_then_the_document_then_a_fixed_line():
    assert parse_pyramid( "<<<abstract\n## Result\nIt passed. Then more.\n" ).spoken == [ "Result" ]
    assert parse_pyramid( "<<<abstract\nIt **passed**. Then more." ).spoken == [ "It passed." ]
    assert parse_pyramid( "<<<document transient\nFull text. More." ).spoken == [ "Full text." ]
    assert parse_pyramid( "" ).spoken == [ "The reply is on the card." ]
    for text in ( "<<<abstract\nx", "<<<document persistent\nx", "" ): assert "spoken_missing" in reasons( text )


def test_voice_1_marker_repeated_honors_the_first_of_each_and_the_rest_is_body_text():
    parsed = parse_pyramid( "Hi.\n<<<abstract\nA1\n<<<abstract\nA2\n<<<document transient\nD1\n<<<document persistent\nD2" )
    assert parsed.repair_reasons == [ "marker_repeated" ]
    assert parsed.abstract == "A1\n<<<abstract\nA2" and parsed.document == "D1\n<<<document persistent\nD2"
    assert parsed.document_mode == "transient"


def test_voice_1_marker_out_of_order_makes_an_early_document_marker_body_text():
    parsed = parse_pyramid( "Hi.\n<<<document persistent\nD\n<<<abstract\nA" )
    assert parsed.repair_reasons == [ "marker_out_of_order" ]
    assert parsed.document is None and parsed.abstract == "A"
    assert parsed.spoken == [ "Hi.", "D" ]                       # the misplaced marker is dropped, never spoken


def test_voice_1_marker_unknown_is_body_text():
    parsed = parse_pyramid( "Hi.\n<<<abstract\nA\n<<<appendix\nB\n<<<document later\nC" )
    assert parsed.repair_reasons == [ "marker_unknown" ]
    assert parsed.abstract == "A\n<<<appendix\nB\n<<<document later\nC" and parsed.document is None


def test_voice_1_document_mode_missing_becomes_transient():
    parsed = parse_pyramid( "Hi.\n<<<document\nText" )
    assert parsed.repair_reasons == [ "document_mode_missing" ] and parsed.document_mode == "transient"


def test_voice_1_a_line_with_one_leading_space_before_the_marker_is_body_text_without_the_space():
    parsed = parse_pyramid( "Hi.\n<<<abstract\nKeep:\n <<<document persistent\nnot a marker" )
    assert parsed.needs_repair is False and parsed.document is None
    assert parsed.abstract == "Keep:\n<<<document persistent\nnot a marker"
    escaped = parse_pyramid( " <<<abstract\nHi." )
    assert escaped.spoken == [ "Hi." ] and escaped.repair_reasons == [ "spoken_markup" ]      # an escaped line, once its space is removed, is dropped and recorded


def test_voice_1_reason_codes_come_in_the_order_of_the_table():
    text = "**A**\nB\nC\nD\n<<<document\nd\n<<<abstract\na\n<<<abstract\nz\n<<<appendix"
    assert reasons( text ) == [ "spoken_markup", "spoken_over_three", "marker_repeated", "marker_out_of_order", "marker_unknown" ]
    assert reasons( "A.\n<<<document\nd\n<<<abstract" ) == [ "marker_out_of_order" ]
    codes = reasons( text )
    assert codes == sorted( codes, key=pyramid.REASON_CODES.index )


def test_voice_1_the_parser_never_raises_and_changes_no_word():
    for text in ( "", "\n\n", "<<<", "<<<abstract", "x\r\n<<<abstract\r\ny", "ünïcode.\n<<<abstract\nb" ):
        assert parse_pyramid( text ).spoken
    parsed = parse_pyramid( "Fine.\nGood.\n<<<abstract\nThe same words, kept." )
    assert parsed.abstract == "The same words, kept."


def test_strip_spoken_syntax_leaves_plain_text_alone():
    assert strip_spoken_syntax( "  plain words, 2 * 3 = 6 and a_b  " ) == "plain words, 2 * 3 = 6 and a_b"


# ---------------------------------------------------------------- the document

def test_the_slug_is_folded_cut_and_never_empty():
    assert build_document_slug( "Hello, World! It's 5 o'clock." ) == "hello-world-it-s-5-o-clock"
    assert build_document_slug( "---" ) == "reply" and build_document_slug( "" ) == "reply"
    assert len( build_document_slug( "word " * 30 ) ) <= 40
    assert build_document_slug( "The quarterly numbers for the northeast, restated" ) == "the-quarterly-numbers-for-the-northeast"   # no hyphen left by the cut


def test_row_189_repair_reasons_stay_in_the_order_of_the_reason_codes():
    from uhw_kernel.pyramid import REASON_CODES
    for text, expected in [ ( "a\nb\nc\nd\n <<<abstract", [ "spoken_over_three", "spoken_markup" ] ),
                            ( " <<<abstract\n", [ "spoken_missing", "spoken_markup" ] ) ]:
        reasons = parse_pyramid( text ).repair_reasons
        assert reasons == [ code for code in REASON_CODES if code in reasons ], ( text, reasons )
        assert set( reasons ) == set( expected ), ( text, reasons )


def test_row_189_a_marker_line_is_never_spoken_whatever_its_kind():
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
    ( tmp_path / "io" / "tmp" ).mkdir( parents=True )
    ( tmp_path / "io" / "write-ups" ).mkdir( parents=True )
    return tmp_path


def test_a_document_is_written_after_redaction_in_its_folder_and_a_collision_takes_a_number( lupin_root ):
    name, path = write_document( lupin_root, "transient", "a1b2c3d4", "Plan it.", f"key {FLEET_KEY}", TODAY )
    assert ( name, path ) == ( "2026.12.01-a1b2c3d4-plan-it.md", "io/tmp/2026.12.01-a1b2c3d4-plan-it.md" )
    assert FLEET_KEY not in ( lupin_root / path ).read_text() and "<redacted:fleet_key:" in ( lupin_root / path ).read_text()
    assert write_document( lupin_root, "transient", "a1b2c3d4", "Plan it.", "x", TODAY )[ 0 ].endswith( "plan-it-2.md" )
    assert write_document( lupin_root, "transient", "a1b2c3d4", "Plan it.", "x", TODAY )[ 0 ].endswith( "plan-it-3.md" )
    assert write_document( lupin_root, "persistent", "a1b2c3d4", "Plan it.", "x", TODAY )[ 1 ].startswith( "io/write-ups/" )
    assert sorted( path.name for path in ( lupin_root / "io" / "tmp" ).iterdir() if path.name.startswith( ".tmp-" ) ) == []


def test_a_document_refuses_an_unknown_mode_and_a_missing_folder( lupin_root, tmp_path_factory ):
    with pytest.raises( ValueError ): write_document( lupin_root, "forever", "a1b2c3d4", "x", "y", TODAY )
    with pytest.raises( FileNotFoundError ): write_document( tmp_path_factory.mktemp( "empty" ), "transient", "a1b2c3d4", "x", "y", TODAY )


# ---------------------------------------------------------------- the spill

def test_a_model_written_document_is_written_and_linked_without_a_spill( lupin_root ):
    parsed = finalize_pyramid( parse_pyramid( "Report ready.\n<<<abstract\nShort.\n<<<document persistent\nFull." ),
                               "a1b2c3d4", lupin_root, True, 2000, TODAY )
    assert parsed.abstract_spilled is False and parsed.document_mode == "persistent"
    assert parsed.document_path == "io/write-ups/2026.12.01-a1b2c3d4-report-ready.md"
    assert parsed.abstract == "Short.\n\n[Open: 2026.12.01-a1b2c3d4-report-ready.md](/app/docs?path=lupin/io/write-ups/2026.12.01-a1b2c3d4-report-ready.md)"
    assert ( lupin_root / parsed.document_path ).read_text() == "Full."


def test_a_short_abstract_with_no_document_writes_nothing( lupin_root ):
    parsed = finalize_pyramid( parse_pyramid( "Hi.\n<<<abstract\nShort." ), "a1b2c3d4", lupin_root, True, 2000, TODAY )
    assert ( parsed.abstract, parsed.document_path, parsed.document_mode, parsed.abstract_spilled ) == ( "Short.", None, None, False )
    assert list( ( lupin_root / "io" ).rglob( "*.md" ) ) == []


def test_an_abstract_over_the_threshold_spills_to_a_transient_document_and_the_card_keeps_the_head( lupin_root ):
    abstract = "First paragraph here.\n\nSecond paragraph here.\n\n" + "tail " * 100
    parsed   = finalize_pyramid( parse_pyramid( f"Big one.\n<<<abstract\n{abstract}" ), "a1b2c3d4", lupin_root, True, 60, TODAY )
    assert parsed.abstract_spilled is True and parsed.document_mode == "transient"
    head, _, link = parsed.abstract.partition( "\n\n[Open:" )
    assert head == "First paragraph here.\n\nSecond paragraph here." and link.startswith( " 2026.12.01-a1b2c3d4-big-one.md](/app/docs?path=lupin/io/tmp/" )
    assert ( lupin_root / parsed.document_path ).read_text() == abstract.strip()


def test_a_spill_merges_the_model_document_after_a_rule_and_persistent_wins( lupin_root ):
    parsed = finalize_pyramid( parse_pyramid( "Big.\n<<<abstract\n" + "word " * 50 + "\n<<<document persistent\nDOC" ),
                               "a1b2c3d4", lupin_root, True, 40, TODAY )
    assert parsed.document_mode == "persistent" and parsed.document_path.startswith( "io/write-ups/" )
    assert ( lupin_root / parsed.document_path ).read_text().endswith( "\n\n---\n\nDOC" )


def test_the_head_is_cut_on_a_word_boundary_when_there_is_no_blank_line():
    assert cut_abstract_head( "alpha beta gamma delta", 12 ) == "alpha beta"
    assert cut_abstract_head( "alpha beta\n\ngamma delta", 15 ) == "alpha beta"
    assert cut_abstract_head( "abcdefghij", 5 ) == "abcde"


def test_the_card_carries_no_secret_and_the_threshold_counts_after_redaction( lupin_root ):
    parsed = finalize_pyramid( parse_pyramid( f"Hi.\n<<<abstract\n{FLEET_KEY}" ), "a1b2c3d4", lupin_root, True, 2000, TODAY )
    assert FLEET_KEY not in parsed.abstract and parsed.abstract_spilled is False     # 72 characters become a short marker


def test_documents_off_leaves_the_document_block_on_the_card_redacted_and_writes_no_file( lupin_root ):
    parsed = finalize_pyramid( parse_pyramid( f"Hi.\n<<<abstract\nA\n<<<document transient\nD {FLEET_KEY}" ), "a1b2c3d4", lupin_root, False, 1, TODAY )
    assert parsed.abstract.startswith( "A\n\n---\n\nD <redacted:fleet_key:" ) and FLEET_KEY not in parsed.abstract
    assert parsed.document is None and parsed.document_path is None and not parsed.abstract_spilled
    assert list( ( lupin_root / "io" ).rglob( "*.md" ) ) == []
    only = finalize_pyramid( parse_pyramid( f"Hi.\n<<<document transient\nD {FLEET_KEY}" ), "a1b2c3d4", lupin_root, False, 1, TODAY )
    assert only.abstract.startswith( "D <redacted:fleet_key:" ) and FLEET_KEY not in only.abstract


def test_an_abstract_of_exactly_the_threshold_does_not_spill_and_one_more_does( lupin_root ):
    exact = finalize_pyramid( parse_pyramid( "Hi.\n<<<abstract\n" + "x" * 50 ), "a1b2c3d4", lupin_root, True, 50, TODAY )
    assert exact.abstract_spilled is False and exact.document_path is None and exact.abstract == "x" * 50
    over  = finalize_pyramid( parse_pyramid( "Hi.\n<<<abstract\n" + "x" * 51 ), "a1b2c3d4", lupin_root, True, 50, TODAY )
    assert over.abstract_spilled is True and over.document_path is not None


def test_a_spoken_line_made_only_of_syntax_is_dropped_and_spoken_missing_runs_when_none_is_left():
    assert parse_pyramid( "``\nreal line" ).spoken == [ "real line" ]
    parsed = parse_pyramid( "``\n<<<abstract\nIt is on the card. More." )
    assert parsed.spoken == [ "It is on the card." ] and "spoken_missing" in parsed.repair_reasons
    assert parse_pyramid( "``" ).spoken == [ "The reply is on the card." ]
