"""
Malformed replies for the fake engine, one for each of the seven repair codes.

Each entry triggers its repair code alone and pairs it with the exact expected spoken text. The scripted engine answers `malformed:<code>` with the reply, and tests read the same table. This module uses only the standard library and no kernel imports, so the scripted engine can load it directly.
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
