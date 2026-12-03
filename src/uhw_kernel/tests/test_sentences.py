"""
sentences.py alone: the port of the DM tutor's counter (lupin `src/tests/unit/test_dm_tutor_sentences.py`, the count tests,
less the two DM-only structure lines), and the reply shapes `voice.result`'s `spoken_sentences` counts.
"""
import time

from uhw_kernel.sentences import count_sentences, find_prose_lines, mask_full_stops


def test_each_sentence_end_counts_once():
    assert count_sentences( "One claim. Two claims. Three claims. Four claims." ) == 4


def test_a_prose_line_with_no_full_stop_still_counts_as_one():
    assert count_sentences( "Removed the emoji" ) == 1


def test_an_empty_text_or_one_of_structure_only_counts_nothing():
    assert count_sentences( "" ) == 0
    assert count_sentences( "\n\n## A heading\n***\n" ) == 0


def test_a_whole_line_pointer_is_structure_and_the_same_token_mid_sentence_counts():
    for pointer in ( "running_fifo_queue.py:422", "e0bb5a94", "https://x.io/a/b", "[Open: note.md](/app/docs?path=lupin/io/tmp/note.md)" ):
        assert count_sentences( pointer ) == 0, pointer
    assert count_sentences( "Fix the leak in running_fifo_queue.py:422 today." ) == 1
    assert count_sentences( "I am recording to row e0bb5a94 now." ) == 1


def test_a_plain_eight_digit_number_is_not_a_row_id():
    assert count_sentences( "20260821" ) == 1


def test_every_structure_line_shape_contributes_no_claim():
    body = "The one real claim is here.\n\n| col | col |\n|-----|-----|\n| a   | b   |\n## A heading\n***\n```\ncode. more.\n```"
    assert count_sentences( body ) == 1


def test_a_bullet_with_prose_counts_and_its_marker_is_removed():
    assert find_prose_lines( "- The build is green.\n> Quoted claim." ) == [ "The build is green.", "Quoted claim." ]
    assert count_sentences( "- One.\n- Two.\n1. Three." ) == 3


def test_three_claims_then_pointer_lines_stay_at_three():
    assert count_sentences( "Krishna has the row.\nThe theory is refuted.\nTell me if you agree.\nrunning_fifo_queue.py:422\ne0bb5a94" ) == 3


def test_a_run_of_pointers_on_one_line_is_structure_and_a_line_of_prose_is_not():
    assert count_sentences( "Verdict.\nSupport one.\nSupport two.\nsrc/a.py src/b.py https://example.com/x" ) == 3
    assert count_sentences( "Verdict.\nSupport one.\nThe fix landed in src/a.py and src/b.py." ) == 3


def test_the_run_rule_fails_fast_on_a_long_near_miss_and_matches_a_long_run():
    near_miss = " ".join( f"src/a{index}.py" for index in range( 120 ) ) + " not-a-pointer!"
    started   = time.time()
    assert count_sentences( near_miss ) == 1
    assert time.time() - started < 2.0
    assert count_sentences( "Verdict.\n" + " ".join( f"src/a{index}.py" for index in range( 200 ) ) ) == 1


def test_periods_that_end_no_sentence_are_masked_to_the_same_length():
    text = "See e.g. version 0.2.0 and v1.7 in job.py:12 or 127.0.0.1... then we end."
    masked = mask_full_stops( text )
    assert len( masked ) == len( text ) and masked.count( "." ) == 1
    assert count_sentences( text ) == 1


def test_inline_code_counts_nothing_of_its_own():
    assert count_sentences( "Run `pytest -q. now.` before the push." ) == 1


def test_an_abbreviation_is_masked_as_a_substring_as_the_reference_does():
    """The reference replaces `p.` wherever it stands, so a word ending in p loses its full stop; ported as it is."""
    assert count_sentences( "We stop. We go." ) == 1
