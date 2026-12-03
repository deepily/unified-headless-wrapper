"""
The fake engine's malformed replies (Voice-4; the plan of stage 2, phase 4, Section D, D3; Phase 1 spec, line 287): one reply for
each of the pyramid's seven repair codes, each firing that code alone, with the spoken text the post must carry, exactly.

The scripted engine answers `malformed:<code>` with the reply; the tests read the same table. Standard library only, and no
import from the kernel, so the scripted engine can load it as a script beside it.
"""

MALFORMED_REPLIES = {
    "spoken_markup"         : ( "The **build** is `green`.\n<<<abstract\nTwo tests were added.",
                                "The build is green." ),
    "spoken_over_three"     : ( "One is done.\nTwo is done.\nThree is done.\nFour is done.\n<<<abstract\nThe rest.",
                                "One is done.\nTwo is done.\nThree is done." ),
    "spoken_missing"        : ( "<<<abstract\nThe build is green. Two tests were added.",
                                "The build is green." ),
    "marker_repeated"       : ( "The build is green.\n<<<abstract\nFirst part.\n<<<abstract\nSecond part.",
                                "The build is green." ),
    "marker_out_of_order"   : ( "The build is green.\n<<<document transient\nThe document.\n<<<abstract\nThe abstract.",
                                "The build is green.\nThe document." ),
    "marker_unknown"        : ( "The build is green.\n<<<abstract\nThe abstract.\n<<<summary\nMore of it.",
                                "The build is green." ),
    "document_mode_missing" : ( "The build is green.\n<<<abstract\nThe abstract.\n<<<document\nThe document's body.",
                                "The build is green." ),
}
