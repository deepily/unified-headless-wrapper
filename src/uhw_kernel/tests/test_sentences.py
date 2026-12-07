"""
Tests for sentence counting and full-stop masking in uhw_kernel.sentences.

Covers structure-line filtering, pointer runs, prose-line extraction, and the reply shapes that voice.result counts for spoken_sentences.
"""
import time

from uhw_kernel.sentences import count_sentences, find_prose_lines, mask_full_stops


def test_each_sentence_end_counts_once():
    """
    Verify that count_sentences counts four period-terminated sentences as four.

    Ensures:
        - count_sentences returns 4 for four period-terminated sentences.

    Raises:
        - AssertionError when count_sentences returns a count other than 4.
    """
    assert count_sentences( "One claim. Two claims. Three claims. Four claims." ) == 4


def test_a_prose_line_with_no_full_stop_still_counts_as_one():
    """
    Verify that count_sentences returns 1 for a prose line without a trailing period.

    Ensures:
        - count_sentences returns 1 for a prose line with no trailing period.

    Raises:
        - AssertionError when count_sentences does not return 1.
    """
    assert count_sentences( "Removed the emoji" ) == 1


def test_an_empty_text_or_one_of_structure_only_counts_nothing():
    """
    Verify count_sentences returns zero for empty or structure-only text.

    Ensures:
        - count_sentences returns 0 for an empty string.
        - count_sentences returns 0 for text containing only headings and rules.

    Raises:
        - AssertionError when count_sentences returns a non-zero count.
    """
    assert count_sentences( "" ) == 0
    assert count_sentences( "\n\n## A heading\n***\n" ) == 0


def test_a_whole_line_pointer_is_structure_and_the_same_token_mid_sentence_counts():
    """
    Verify standalone pointers count as zero sentences and inline pointers count as one.

    Ensures:
        - File paths, hashes, URLs, and markdown links on their own line return zero.
        - Sentences containing a file path or hash inline return one.

    Raises:
        - AssertionError when any sentence count check fails.
    """
    for pointer in ( "running_fifo_queue.py:422", "e0bb5a94", "https://x.io/a/b", "[Open: note.md](/app/docs?path=lupin/io/tmp/note.md)" ):
        assert count_sentences( pointer ) == 0, pointer
    assert count_sentences( "Fix the leak in running_fifo_queue.py:422 today." ) == 1
    assert count_sentences( "I am recording to row e0bb5a94 now." ) == 1


def test_a_plain_eight_digit_number_is_not_a_row_id():
    """
    Verify that an eight-digit number counts as one sentence.

    Ensures:
        - count_sentences returns 1 for an eight-digit numeric string.

    Raises:
        - AssertionError when count_sentences does not return 1.
    """
    assert count_sentences( "20260821" ) == 1


def test_every_structure_line_shape_contributes_no_claim():
    """
    Verify that non-prose markdown structures add zero to the sentence count.

    Ensures:
        - count_sentences returns 1 when prose is paired with tables, headings, rules, and code fences.

    Raises:
        - AssertionError when any structural markdown line is counted as a sentence.
    """
    body = "The one real claim is here.\n\n| col | col |\n|-----|-----|\n| a   | b   |\n## A heading\n***\n```\ncode. more.\n```"
    assert count_sentences( body ) == 1


def test_a_bullet_with_prose_counts_and_its_marker_is_removed():
    """
    Verify that list and blockquote markers are stripped before prose sentence counting.

    Ensures:
        - `find_prose_lines` strips leading `- ` and `> ` markers from prose lines.
        - `count_sentences` counts sentences across unordered and ordered list items.

    Raises:
        - AssertionError when marker stripping or sentence counting produces unexpected results.
    """
    assert find_prose_lines( "- The build is green.\n> Quoted claim." ) == [ "The build is green.", "Quoted claim." ]
    assert count_sentences( "- One.\n- Two.\n1. Three." ) == 3


def test_three_claims_then_pointer_lines_stay_at_three():
    """
    Verify that trailing pointer lines do not add to the sentence count.

    Ensures:
        - Passes when `count_sentences` returns 3 for three sentences followed by a file reference and hash.

    Raises:
        - AssertionError when `count_sentences` returns any value other than 3.
    """
    assert count_sentences( "Krishna has the row.\nThe theory is refuted.\nTell me if you agree.\nrunning_fifo_queue.py:422\ne0bb5a94" ) == 3


def test_a_run_of_pointers_on_one_line_is_structure_and_a_line_of_prose_is_not():
    """
    Verify count_sentences ignores pointer-only lines and counts prose containing pointers.

    Ensures:
        - A line containing only file paths and URLs is excluded from the sentence count.
        - A prose sentence embedding file paths is included in the sentence count.

    Raises:
        - AssertionError when count_sentences returns a count other than 3 for either case.
    """
    assert count_sentences( "Verdict.\nSupport one.\nSupport two.\nsrc/a.py src/b.py https://example.com/x" ) == 3
    assert count_sentences( "Verdict.\nSupport one.\nThe fix landed in src/a.py and src/b.py." ) == 3


def test_the_run_rule_fails_fast_on_a_long_near_miss_and_matches_a_long_run():
    """
    Verify the path-run rule fails fast on a near-miss and matches a long run.

    Ensures:
        - Counting sentences on 120 paths plus a trailing non-pointer returns 1 in under 2 seconds.
        - Counting sentences on a sentence followed by 200 paths returns 1.

    Raises:
        - AssertionError when any count or timing assertion fails.
    """
    near_miss = " ".join( f"src/a{index}.py" for index in range( 120 ) ) + " not-a-pointer!"
    started   = time.time()
    assert count_sentences( near_miss ) == 1
    assert time.time() - started < 2.0
    assert count_sentences( "Verdict.\n" + " ".join( f"src/a{index}.py" for index in range( 200 ) ) ) == 1


def test_periods_that_end_no_sentence_are_masked_to_the_same_length():
    """
    Verify non-terminal periods are masked without changing string length.

    Checks abbreviations, version numbers, filenames, IP addresses, and ellipses in one sentence.

    Ensures:
        - mask_full_stops preserves string length and leaves only the terminal period.
        - count_sentences counts the sample text as a single sentence.

    Raises:
        - AssertionError when length changes, extra periods remain, or sentence count differs from one.
    """
    text = "See e.g. version 0.2.0 and v1.7 in job.py:12 or 127.0.0.1... then we end."
    masked = mask_full_stops( text )
    assert len( masked ) == len( text ) and masked.count( "." ) == 1
    assert count_sentences( text ) == 1


def test_inline_code_counts_nothing_of_its_own():
    """
    Verify that punctuation inside inline code does not add to the sentence count.

    Raises:
        - AssertionError when `count_sentences` counts periods inside backtick spans as sentence boundaries.
    """
    assert count_sentences( "Run `pytest -q. now.` before the push." ) == 1


def test_an_abbreviation_is_masked_as_a_substring_as_the_reference_does():
    """
    Verify that `p.` is masked inside words as in the reference.

    The reference replaces `p.` wherever it appears, so a word ending in `p` loses its trailing period. This behaviour is kept as ported.

    Ensures:
        - `count_sentences("We stop. We go.")` returns 1.

    Raises:
        - AssertionError when the sentence count is not 1.
    """
    assert count_sentences( "We stop. We go." ) == 1
