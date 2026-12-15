#!/usr/bin/env python3
"""Ephemeral countdown to "planning done for Kernel-1 to Kernel-8".

A view, not a record: every row lives in "Outstanding actions" of 00-status.md.
This script reads that table and ticks a row once the status page strikes it.
It prints the checklist: a legend of the build phases, then one section for each kernel gate, under the build phase that closes it. Run at every session's opening and close. Zero tokens.

    python3 src/captures/kernel8_planning_countdown.py            # print the checklist; writes nothing
    python3 src/captures/kernel8_planning_countdown.py --readme   # refresh the countdown in the root README.md
    python3 src/captures/kernel8_planning_countdown.py --check    # fail when the README's countdown is out of date
    python3 src/captures/kernel8_planning_countdown.py --summary  # print the Countdown summary format; writes nothing

The Countdown summary format (Rick, 2026-12-08): whatever is wholly done is one line, so what is no longer an
issue is told apart at a glance from what is still outstanding. A gate whose rows are all struck, or that has none,
is one line; a build phase whose gates are all so is one line; a gate with rows left lists only those rows, with one
line counting the rows done.

The README holds the same checklist between two marker lines, so Rick sees where things stand
at a glance (Rick, 2026-11-29, after row 155). It is refreshed at every closing, after the
status page is written (ruling protocol, Section 7). When the count reaches zero the script is
not deleted: from the start of the build of Kernel-1 to Kernel-5 it tracks what remains of the
build in the same format (rows 110 and 159 of "Outstanding actions").
"""
import pathlib
import re
import sys

REPOSITORY = pathlib.Path( __file__ ).resolve().parents[ 2 ]
STATUS_PAGE = REPOSITORY / "src/rnd/v0.0.1/00-status.md"
README = REPOSITORY / "README.md"
README_BEGIN = "<!-- countdown:begin (written by src/captures/kernel8_planning_countdown.py --readme; do not edit by hand) -->"
README_END = "<!-- countdown:end -->"

# ( stage, [ ( row, who, what ) ] ). From 2026-11-30 (Rick) a stage is one kernel gate: a row is filed under the earliest gate
# its own "Needed by" cell names on the status page, a gate with no row is still shown, and the cascaded review of the plan,
# which Rick runs a stage of the plan at a time, closes the list. Inside a gate the rows keep the order of 2026-11-20.
# From 2026-12-01 (Rick) the list opens with what the builder waits on today: rows carried in from `src/uhw_kernel/BUILD.md`,
# and rows a session raises that the builder's next phase waits on, whatever gate they fall under, so that they are not lost
# at the foot of a gate already ticked.
# From 2026-12-02 (Rick) the open rows of that first section stand in the order of priority the builder's log gives
# (`BUILD.md`, 2026-12-02 10:53: what blocks the phase's stop first), and its done rows last.
STAGES = [
    ( "Owed to the builder now", [
        ( 181, 'a session, then Rick', "write the draft plan for what remains, Kernel-5 to Kernel-8, as stages for the cascaded review: **the builder is stopped until it is reviewed** (`BUILD.md`, 2026-12-05 20:20)" ),
        ( 207, 'Rick, then the builder', "paste the note that tells the builder what was ruled on the memory kill, Pressure-6 and the tests of the stop: **the go-ahead for phase 3's stop**" ),
        ( 204, 'Rick, then the builder', "paste the note that tells the builder what was ruled on Capacity-6 and Mode-2's last clause: the go-ahead for the rest of phase 3" ),
        ( 257, 'a session, then Rick', "say whether each stage of the cascaded review runs a code-reuse lookup for every module the plan names; the plan for Kernel-5 to Kernel-8 would be the first to carry it" ),
        ( 258, 'a session, then the builder', "send the builder the note that tells it what was ruled on the plan for Kernel-5 to Kernel-8, over the bridge after the push" ),
        ( 261, 'a session, then the builder', "send the builder the note that tells it what was confirmed on rows 242 and 253 and what changes: local time everywhere, the session log included" ),
        ( 262, 'the builder, then a session', "the session log in local time (line times, file names, the day of the roll), the six reads through the clock module, the check widened: built, then read by planning" ),
        ( 266, 'a session, then the builder', "send the builder the note that tells it what was ruled on the three faults of the inbound path (nothing asked of it now; built with the Kernel-7 stage), over the bridge after the push" ),
        ( 267, 'a session, then the builder', "send the builder the note that tells it what was confirmed on the reconnect test's guard and on its catch-up repair, with three small things for its own store, over the bridge after the push" ),
        ( 200, 'a session, then Rick', "confirm or correct the builder's seven choices for the start and the persona host: the workspace path, a missing `app timezone`, the project root, the socket's claim, a broken answer from Lupin, the approver map's sketch, the timeout setting's holder" ),
        ( 209, 'a session, then Rick', "answer the builder's four questions on the memory lines (`BUILD.md`, 2026-12-02 13:00): the manager's line for a memory crossing, the alert level on `watch.memory`, the manifest key, a first sample above both lines" ),
        ( 214, 'a session, then Rick', "answer the builder's two questions left of phase 3's stop (`BUILD.md`, 2026-12-02 13:49): what Pressure-6 compares, where the unknown pressure is made (the watch for an adopted engine was ruled 2026-12-07)" ),
        ( 335, 'Rick, in a session', "confirm or change the values the recording of rows 209 and 214 set without a click: the three reason words of an unknown pressure and their sentences first" ),
        ( 337, 'the builder', "build what was ruled on rows 209 and 214: the manager's line for a memory crossing, the six operator's overrides read, the reason on an unknown pressure, and the rest; holds no step of phase 5" ),
        ( 225, 'a session, then Rick', "answer or confirm the builder's nine items left with the outbound part of phase 4 built (`BUILD.md`, 2026-12-02 20:40): the separator of spoken lines, lupin's splainer line for the documents setting, and seven more (the interrupted result was ruled 2026-12-07)" ),
        ( 227, 'a session, then Rick', "answer or confirm the builder's seven items with Section D's test VM tests written (`BUILD.md`, 2026-12-02 23:40): Voice-2's viewer clause, and six more; item 7 is Rick's alone" ),
        ( 229, 'Rick, then the builder', "paste the note that tells the builder what was ruled on its eight questions of phase 3: four readings stand, five things change, the stored `name` removed among them" ),
        ( 228, 'Rick', "confirm the nine details the row 199 amendments set without a click (the refusal's own words; a configured spelling taken as written; the settings in force when a line is written; the schema pin's digest; number 1)" ),
        ( 191, 'a session, then Rick', "answer the builder's four questions of phase 2 (`BUILD.md`, 2026-12-01): the forgery pattern, the kernel block's head, the settings re-read's identity, the rider's version" ),
        ( 201, 'a session, then Rick', "three small corrections: the plan's `persona_name.py` row, `KEY_FORM` and a final newline, the interrupt cause `pressure_compaction` (the four fixed numbers were ruled 2026-12-07)" ),
        ( 196, 'Rick', "confirm the four details the row 189 amendment set without a click (a dropped escaped line's reason code; the drop before the count; an indented marker; a short key's offending text)" ),
        ( 203, 'Rick', "confirm the six details the row 198 amendments set without a click (at least one kill, not exactly one; 512 MiB, every page written; two sampler passes; the control's sentence; the cap's two bounds; Mode-2 counted on three clauses)" ),
        ( 208, 'Rick', "confirm the eleven details the row 206 amendments set without a click (the watch's start, wait and end; the kill record's two sizes; `session.crashed.oom_killed`; Pressure-6's two clauses; planning's reading of the seven tests with no test on the test VM)" ),
        ( 245, 'a session, then Rick', "rule or confirm the rest of the builder's entry of 2026-12-04 22:34: seat 2's three readings, the sign-in gate, the banner, the installer's interpreter" ),
        ( 197, 'a session, then Rick', "the console's levels for the record kinds its closed table does not hold: the builder asks for the failure kinds an operator needs, and five `engine.` and `kernel.` kinds" ),
        ( 199, 'a session, then Rick', "answer the builder's eight questions of phase 3 on the control API contract and the registry's row: `caller_unidentified`, the row's `name` and `last_turn_at`, three `spawn.reason` words, the body of `POST /personas`, the schema number" ),
        ( 206, 'a session, then Rick', "Pressure-6 on the real engine and the names of the tests of phase 3's stop, and with them the memory kill that empties a persona's scope: four decisions" ),
        ( 198, 'a session, then Rick', "how Capacity-6 is worded for the test VM, where AGY cannot start under the 64 MiB cap (the builder recommends 256 MiB), and Mode-2's last clause, which needs phase 5's shim; **Capacity-6 blocks phase 3's stop**" ),
        ( 190, "lupin's implementer, then Rick", "add `kernel lupin start request timeout seconds` to lupin's two files, then a deploy; five of phase 3's tests on the test VM fail without it" ),
        ( 195, 'Rick, then the builder', "paste the note that answers the builder's eight questions of phase 1: three readings stand, five things change, the two tool kinds renamed among them; the changes are built and held unmerged until it is pasted" ),
        ( 202, 'Rick', "approve the builder's task row `fffa3d81`, the engine wiring found missing at `7972efb`" ),
        ( 188, 'a session', "write the Phase 1 spec's amendment for the eleven rulings of the first stage's cascaded review; the builder's stop at the end of phase 1 waits on it" ),
        ( 189, 'a session, then Rick', "answer the builder's eight questions of phase 1 (`BUILD.md`, 2026-12-01): the build followed the spec as written in each" ),
        ( 194, 'Rick, then the builder', "paste the note that tells the builder what row 188's findings change in the reviewed plan, before `lupin_client.py` is written" ),
    ] ),
    ( "Before Kernel-1", [
        ( 107, 'a session, then Rick', 'how the four other `type: info` lines to a manager travel, and how loudly (Kernel-1, Pressure-2)' ),
        ( 108, 'Rick', 'confirm the details the row 104 amendment set without a click (Kernel-1)' ),
        ( 93, 'Rick', "refresh the test VM's July global mandates from the kit, or say they stand" ),
        ( 116, 'a session, then Rick', "make the plan of the Single persona kernel MVP (Phase 1) ready for PiP's cascaded review: nine phases, every module placed" ),
        ( 95, 'Rick', "how the builder's AH4L session is launched: launch line, folder, voice" ),
        ( 92, 'Rick, with the builder', "prove the builder's loader with one turn (the first turn itself)" ),
        ( 125, 'Rick', 'confirm the details the amendments of 2026-11-23 set without a click (Quota-12 and Capacity-8 run with Kernel-1)' ),
        ( 133, 'Rick', 'confirm the details the rows 124 and 125 amendment set without a click (Quota-14 runs with Kernel-1)' ),
        ( 145, 'Rick', 'confirm the details the row 142 amendment set without a click (Settings-1 to Settings-3 run with Kernel-1)' ),
        ( 153, 'Rick', "confirm the details the row 149 amendment set without a click (when the engine's reported model name is read; Pressure-4 runs with Kernel-1)" ),
        ( 154, 'Rick', "confirm the details the row 150 amendment set without a click (the words of the refused start without `LUPIN_ROOT`; the kernel's launch variable; Settings-5 runs with Kernel-1)" ),
        ( 155, 'Rick', "confirm the details the row 153 amendment set without a click (the record of a changed model; what `session.spawned`'s `model` holds; Pressure-4 runs with Kernel-1)" ),
        ( 156, 'a session, then Rick', 'how a launch the engine refuses, and one that never makes a first report, are caught and worded to the manager' ),
        ( 157, 'Rick', "confirm the details the row 154 amendment set without a click (the refusal's two unit lines; an empty launch word; the template's third placeholder; Settings-5 runs with Kernel-1)" ),
        ( 158, 'Rick', "confirm the details the row 155 amendment set without a click (the names around the first report; `session.spawned`'s key `model_requested`; `reported_model` a stable field; Pressure-4 runs with Kernel-1)" ),
        ( 160, 'Rick', "confirm the details the row 157 amendment set without a click (the name `get_settings_block`; a missing word before an empty one; Settings-7 runs with Kernel-2; the installer's fragment)" ),
        ( 162, 'Rick', "confirm the details the row 158 amendment set without a click (the words of `is_report`'s two refusals; the engine checked before the source; Pressure-4 runs with Kernel-1)" ),
        ( 163, 'Rick', "confirm the details the row 156 amendment set without a click (where the engine's sentence is read and how it is cut; the reasons `engine_refused` and `engine_silent`; the setting's bound; Launch-1 runs with Kernel-1)" ),
        ( 169, 'Rick', "confirm the details the row 163 amendment set without a click (the names of the new line builders; the deferred wake's two new parameters; `allow_launch()` writes no record; Launch-1 as restated, with Kernel-1)" ),
        ( 165, 'a session, then Rick', 'AGY answers every launch "--mode auto is not available for this account": which mode a persona then runs in, and whether the launch line stands' ),
        ( 170, 'Rick', "confirm the details the row 165 amendments set without a click (the names of `launch_mode.py`; what counts as no permission word; the kernel's sentence; Mode-1 runs with Kernel-1)" ),
    ] ),
    ( "Before Kernel-2", [
        ( 17, 'Rick', 'say whether the destructive-test server on port 8000 is done' ),
        ( 21, 'Rick', "admission thresholds against the usage meter's real shape" ),
        ( 22, 'Rick', 'whether both hosts share one Google account' ),
        ( 61, 'Rick', 'whether the heap setting is withdrawn' ),
        ( 106, 'a session, then Rick', 'wording and loudness for the sign-in and quota causes of a deferred wake' ),
        ( 9, 'Rick (host run)', 'the engine-account inventory, both hosts' ),
        ( 10, 'Rick (host run)', 'C20, the relaunch tree, on the test VM' ),
        ( 16, 'Rick (host run)', 'the credential inventory on the test VM' ),
        ( 122, 'a session, then Rick', 'whether the two quota keys (spawn floor, reserve) are required and bounded' ),
        ( 124, 'a session, then Rick', "whether the sign-in and quota family's other ten keys are required and bounded" ),
        ( 129, 'Rick, then the builder', 'which account the kernel signs in with on port 8000, and that it exists there' ),
        ( 136, 'Rick', 'confirm the details the rows 129, 9 and 16 amendment set without a click (the two `kernel lupin` settings)' ),
        ( 138, 'a session, then Rick', 'write the splainer line of every kernel setting ruled before 2026-11-24 that has none (Splainer-2)' ),
        ( 142, 'a session, then Rick', 'whether the 55 older settings no ruling covers are required and bounded; their splainer lines are amended with it' ),
        ( 146, "lupin's implementer, then Rick (a deploy)", "the kernel's settings written into lupin's two files from the generated fragments, deployed to the test VM, and the check there at 0 faults (Settings-4); ruled 2026-11-28" ),
        ( 149, 'a session, then Rick', "the context windows table's model names against the names the engines report (Pressure-6)" ),
        ( 150, 'Rick', 'confirm the details the row 146 amendment set without a click (what the settings check takes for required, and what it does not bound)' ),
        ( 151, "lupin's implementer, then Rick (a deploy)", 'rows 149 and 150 in lupin: the settings reader repaired, `kernel lupin root` out, two context windows lines out and four in, one splainer line reworded; deployed; the settings check at 0 faults on the test VM (Settings-4, Settings-6)' ),
        ( 161, 'a session, then Rick', "what `kernel.started`'s `config_sha256` is a digest of, now that the settings are a block of lupin's file" ),
        ( 164, "lupin's implementer, then Rick (a deploy)", "`kernel launch opening seconds` written into lupin's two files and deployed; the settings check at 0 faults on the test VM" ),
        ( 173, 'Rick', 'confirm the details the row 161 amendment set without a click (the names of `settings_digest.py`; what `names` holds; the status field is a comparison, not a latch; Settings-8 runs with Kernel-2)' ),
        ( 174, 'Rick (one file)', "the owner file `~/.lupin/kernel-owner-address` written on the test VM; `kernel lupin owner file` is in lupin's two files, deployed and checked at 0 faults (2026-11-30)" ),
        ( 175, 'Rick', "confirm the details the row 114 amendment set without a click (the names of `card_post.py`; what the owner file may hold; the refusals' words; Card-1 runs with Kernel-3)" ),
        ( 177, 'a session, then Rick', "the owner's user id, which the credential ruling puts in the kernel's configuration: no `kernel …` setting holds it" ),
    ] ),
    ( "Before Kernel-3", [
        ( 111, "lupin's implementer, then Rick (a deploy)", 'Lupin gains the notification type `info`; the ticket was corrected and filed at P0 on 2026-11-30; the kernel sends it with no fallback (Kernel-3)' ),
        ( 114, 'a session, then Rick', 'what the card posted to Lupin carries beyond its three fields (Kernel-3)' ),
        ( 176, 'a session, then Rick', "a persona's spoken reply against Lupin's door as it stands: `type`, `payload.engine`, its sender (Kernel-3)" ),
        ( 182, 'Rick', "confirm the details the row 176 amendments set without a click (an empty abstract; the null words of `voice.posted`; the names of `reply_post.py` and `socket_frames.py`; titled actions passed over; Voice-6 runs with Kernel-3)" ),
        ( 183, "lupin's implementer, then Rick (a deploy)", "lupin's merge `50cb49c7c` on the test VM: the answers of `/api/notify` carry `notification_id` (Voice-6, Kernel-3)" ),
        ( 215, 'Rick (the host), then a session', "find why port 8000 restarts by itself every few minutes on the test VM (two restarts in 480 seconds, 2026-12-02; a reply posted in a gap is lost), and rule how a stop's run treats a restart in the middle" ),
        ( 216, 'a session, then Rick', "rule the reviewed plan's open decisions that stand before the outbound half of phase 4 (twelve, with two console levels and Rick's word on a test restarting port 8000); **the builder builds nothing of phase 4 until then**" ),
        ( 219, 'Rick', "confirm the details the row 216 amendment set without a click (the record `voice.documents_off`; a failed post as a notice; exit 78; one rerun; a test reported as not run)" ),
        ( 222, 'a session, then Rick', "name the setting that bounds the kernel's posts to Lupin (the builder's question of 2026-12-02 19:35): `kernel lupin post timeout seconds`" ),
        ( 223, "lupin's implementer, then Rick (a deploy)", "`kernel lupin post timeout seconds` in lupin's two files, then a deploy to the test VM" ),
        ( 224, 'Rick (the host)', "make the test account valid on the test VM's port 8000 (its sign-in is answered 401), then run the probe of the human connected once" ),
    ] ),
    ( "Before Kernel-4", [
        ( 210, 'a session, then Rick', "what the kernel signs in with to hold a persona's socket: Lupin's socket takes a sign-in's token and refuses the kernel's key (measured 2026-12-02); **the inbound half of phase 4 cannot be built without it**" ),
        ( 211, 'a session, with Rick for two', "run the probes the draft plan for phase 4 still owes, as the kernel will stand, and correct the plan from them; two need Rick (the owner's sign-in; a restart of port 8000)" ),
        ( 212, 'a session, then Rick', "spell what phase 4's records lack (four console levels; the record kinds of a socket's life) and write reference modules for the reconnect schedule and the catch-up" ),
        ( 217, 'a session, then Rick', "rule the two decisions the review added to the inbound half of phase 4: which WebSocket client, and the socket's reconnect bounds" ),
        ( 220, 'a session, then Rick', "name how the reconnect's test asks port 8000's test queue whether someone else has a job in flight, and how it tells a deploy under way" ),
        ( 233, "lupin's implementer, then Rick (a deploy)", "`kernel lupin sign in section` in lupin's two files, then a deploy to the test VM; **the inbound half of phase 4 cannot start on the test VM without it**" ),
        ( 234, 'Rick', "confirm the eight details the row 210 amendment set without a click (the baseline's `lupin`; the three refusal statuses; one gate for the kernel; the card's sentence; the file read at each sign-in)" ),
        ( 235, 'Rick', "confirm the ten details the row 212 amendment set without a click (direct messages asked for once, a full list recorded as cut; the acknowledgement's body; every answer acknowledged; a retry on any failure)" ),
        ( 237, 'Rick', "confirm the six details the row 220 amendment set without a click (three readings, not two; an unreadable stamp holds the test back; the idle check's 30 seconds; the sentences; the names)" ),
        ( 238, 'a session, then the builder', "send the builder the note that tells it what was ruled on the guard of the reconnect's test, over the bridge, once the amendment is pushed" ),
        ( 239, 'a session, then Rick', "rule the builder's three questions from Inbox-7's first runs: the web client's 404 to a kernel persona, a live answer with no job identifier, a spawned persona with no voice name" ),
        ( 240, 'Rick', "look once at a document in Lupin's viewer on port 8000 and say whether it is rendered as a page (Voice-2's clause of phase 4's stop)" ),
        ( 242, 'Rick', "confirm the eight details the row 239 amendment set without a click (the tests' voice name; an empty asker; no check of the accounts at the start; a socket for each row not closed at the serve; the names)" ),
        ( 246, 'a session, then the builder', "send the builder the note that tells it what was ruled on its three questions, over the bridge after the push; two questions to its persona still unanswered" ),
        ( 241, 'a session, then Rick', "say how a direct message reaches a kernel persona: Lupin refuses one sent to a kernel persona's identifier, so the catch-up's list can only be empty" ),
        ( 247, 'a session, then the builder', "send the builder the note that tells it what was ruled on a direct message to a kernel persona, over the bridge after the push" ),
        ( 248, 'Rick', "confirm the four details the row 241 amendment set without a click (the test's name; how an identifier and a name are matched; no ten-minute rule for a roster row)" ),
        ( 249, 'a session, then Rick', "rule how a kernel persona's question gets its voice name in Lupin, which takes one only from a session file; the owed route's test stays an expected failure until then" ),
        ( 250, 'a session', "read the builder's repair of the skipped catch-up (`7e45f43`: it runs once after the wake) and confirm it or put it to Rick" ),
        ( 251, 'a session, then Rick', "say whether a row left `provisioning` by a crash should hold a socket, since every frame for it fails to wake" ),
        ( 252, 'a session, then the builder', "send the builder the note that tells it what was ruled on the voice name of a question and on the kernel's clock, over the bridge after the push" ),
        ( 253, 'Rick', "confirm the nine details the row 249 amendment set without a click (Inbox-9's name; the clock module's names; the repeated and the skipped hour; the seven stray reads; the parked test's new name and reason)" ),
        ( 259, 'a session, then Rick', "a message that arrives on a socket for a persona whose wake fails is dropped with no record: rule its record, and whether it is tried again" ),
        ( 260, 'a session, then Rick', "no capacity check stands before a wake, where the row 239 narrative said it decides: say where it stands" ),
        ( 268, 'a session, then Rick', "rule how `lupin persona watch` learns the hour it shows: the builder's repair is green on the test VM and puts a settings block into the code as a default; the page is written" ),
        ( 269, "Rick's word, then the builder", "run the test VM's tests on the build as pushed until green: the run of 2026-12-07 gave 2 failed, 29 passed (the watch's read of the settings; a missing import in a test)" ),
        ( 271, 'the builder, then a session', "build the ruling on the watch (each line's own time, no settings) and run the test VM's tests once more; planning reads the log" ),
    ] ),
    ( "Before Kernel-5", [
        ( 25, 'Rick', "the ticket store lands in Phase 2 but Kernel-5's `ask` rules need it: decide the order" ),
        ( 221, 'a session, then Rick', "name the piece that records that an idle episode began with voice, which TurnEnd-7's card depends on (Kernel-5)" ),
        ( 13, 'Rick (host run)', 'C15, whose result goes into `launch.py` (C16 and C15b have no stated gate)' ),
        ( 121, 'a session, then Rick', 'the sign-in and quota spec\'s older kernel lines and its warning card, under the ruled grammar; `pool blocked` worded with "token buffet"' ),
        ( 166, 'a session, then Rick', 'the engine ended, exit code 2, after one error result: whether every error result ends it, and what that does to a turn that runs into the limit (Quota-5)' ),
        ( 280, 'a session, at the draft of phase 6', 'say which gives way: Pressure-5, filed at Kernel-5, needs the memento handshake, whose module the order of work builds in phase 8' ),
        ( 367, 'a session, then Rick', "write the reference module of the reader of the owed set and put its credential to Rick: **the turn-end wave waits on it**" ),
        ( 370, 'a session', "write the one-line amendment of the acknowledgement's entry for its icon and colour (holds one requirement of the broadcasts wave)" ),
        ( 366, 'a session, then Rick', "rule whether a broadcast gets a receipt: the broadcasts spec's order ends in one, the reviewed plan gives it none" ),
        ( 371, 'the builder, then a session', "the builder builds what was ruled on rows 166, 121 and 221: the quota turn, the sign-in's hold and line, the idle card; planning reads its entry" ),
        ( 365, 'the builder', "the builder builds the two rulings on the interrupt's log line: the cause `quota_exhausted`, and the mark of a cut turn on the stop's record" ),
        ( 373, 'a session, then Rick if it is a choice', "rule on the builder's bug `ad922205` (Inbox-7 and Voice-6 red): **the stop of phase 6 waits on it**" ),
    ] ),
    ( "Before Kernel-6", [
        ( 303, 'a session', "write the eight probe scripts of the plan for phase 5; the first says what the engine does when its hook fails (**every persona launched today has such a hook**)" ),
        ( 304, 'the builder, then a session', "the builder runs the eight probes; planning corrects the plan from them, and the plan is then submitted" ),
        ( 308, 'a session, then Rick', "read the builder's thirteen points on the draft plan for phase 5 (`BUILD.md`, 2026-12-08 21:25) and correct the plan where they hold" ),
        ( 309, 'a session, then Rick', "set the vendor's hooks document beside the probes' results: it says a failing hook lets the tool run, and names other keys for a refusal than the plan prints" ),
        ( 305, 'Rick', "confirm or change the eighteen details the plan for phase 5 states where the specs are silent, before the plan is submitted" ),
        ( 179, 'a session, then Rick', "the Lupin servers the `direct_call` rule names, and the patterns of the `credential_read` rule: it holds back the three credential rules of phase 5" ),
        ( 307, 'a session', "write three reference modules for phase 5 (the shim, the gate's reply, the unreachable policy) before the stage's first wave" ),
        ( 306, 'a session, then Rick', "give a home to every gate rule the plan for phase 5 does not build (Rick, 2026-12-08)" ),
        ( 319, 'a session', "write into the plan for the tool gate everything ruled on it on 2026-12-09 (the twelve rulings, the eighteen details, refuse when the kernel cannot be reached), then record it: **the plan cannot be submitted before this**" ),
        ( 322, 'a session, then Rick', "say in which stage the voice tool server is started for kernel personas, in Phase 2 (its tool list is read and the seven entries are written, 2026-12-09)" ),
        ( 312, 'Rick, then a session', "read the narrative on saying plainly that a caller's word is taken on a host that cannot make scopes, and rule its six decisions; the design then goes into the plan (Rick, 2026-12-09)" ),
        ( 323, 'Rick, in a session', "read the narrative and confirm or change the eleven values the recording set without a click (the setting's name for an unreachable kernel first); the plan for the tool gate is then submitted" ),
        ( 324, 'a session', "write the reference module of the one table of built-in tools, and add the new setting to the settings module the kernel settings check runs" ),
        ( 320, 'Rick or the development server', "the setting for an unreachable kernel in lupin's two files, the development server alone set to allow, then a deploy" ),
        ( 344, 'a session, then Rick', "Rick's word on the stop after phase 5: planning reads the as-built records beside the plan first; **the builder is stopped**" ),
        ( 349, 'a session, then Rick', "rule whether a quoted mention passes the rules that read every word (a key file, `/logout` or `DROP` named in a commit message): the builder's question; **it stops her change, and so the stop after phase 5**" ),
        ( 346, 'the builder, then a session, then Rick', "the builder builds the one function that gives every rule its parts of a command line (text handed to a shell judged, quoted text not), lists her reviewers' readings, and offers it again: **the stop after phase 5 waits on it**" ),
        ( 347, 'Rick, in a session', "confirm or change the seven details the row 343 amendment set without a click (which shells, the `-c` in a cluster, wrapper words, `eval`, substitutions in double quotes, an unclosed quote); of the tool gate, so one at a time" ),
        ( 343, 'a session, then Rick', "confirm or change how the tool gate's history rule reads a line of several parts: each part judged (the fix of bug 22988a50), and a `;` inside quotes also splits; protected, one at a time" ),
        ( 334, 'a session, then Rick', "answer the builder's twelve items owed to planning from the build of phase 5 (her card of 2026-12-11, 21:16): the plan's contradiction on the start's record, the own-task test, the start-up scope check, and four more; none holds a step" ),
    ] ),
    ( "Before Kernel-7", [
        ( 316, 'the builder, then Rick', "the builder builds what was ruled on the as-built review of phases 1 to 4, ten items; **the stop after phase 4 waits on it and then on Rick's word**" ),
        ( 167, 'a session, then Rick', 'the crash-loop notice, a plain crash, and the `is ready`, `is retired` and `was not dismissed` lines, under the ruled grammar (Kernel-7)' ),
        ( 263, 'Rick', "confirm the nine details the amendment for rows 251, 259 and 260 set without a click (two record kinds and their fields; rows settled before the reattach plan; the card's words; Lifecycle-8 and Inbox-10 with Kernel-7)" ),
        ( 264, 'a session, then Rick', "say what finds an engine started for a new persona whose row the kernel was killed before naming; the start that closes the row does not look for it" ),
        ( 273, 'Rick', "confirm the details the amendment for row 167 set without a click (six new words for a manager's lines, the builders' names, the guard's notice sent even after a memory kill was told)" ),
        ( 274, 'a session, then the builder', 'send the builder the note on row 167: the crash-loop notice and the memento line are worded, and the two requirements the Kernel-7 plan held back are released' ),
        ( 276, 'a session', "carry row 167's rulings into the Kernel-7 plan when it is revised after its review" ),
        ( 277, 'a session, then Rick', "read the cascaded review of the Kernel-7 plan and put to Rick what it leaves unruled (the builder's count: fourteen open decisions, seven sub-questions, sixteen details)" ),
        ( 278, 'Rick', "confirm the seven values the row 277 amendments set without a click (the order of the start card's tests, the unit's result file, two constants of the stop's budget, the sweep of an unregistered folder, the dry run's answers)" ),
        ( 279, "Rick, then Lupin's implementer", 'set `kernel job memento verify enabled` to false in Lupin\'s settings until phase 8 (Rick, 2026-12-07)' ),
        ( 281, 'a session, then the builder', 'send the builder the note on rows 277 and 276: the review\'s open items are ruled and the reviewed plan is corrected' ),
        ( 282, 'a session, then Rick if it is a choice', "answer the builder's four questions from the first wave of the Kernel-7 stage (the shared clone, the worktree root in the settings copy, what else can change lupin's checkout during a test, Voice-5's count after a refused launch)" ),
        ( 284, 'a session, then Rick if it is a choice', "answer the builder's ten questions left from waves 2 and 3 of the Kernel-7 stage; none holds a step (the first, the unit's PATH, was ruled 2026-12-07)" ),
        ( 285, 'the builder, then a session', "the builder builds the seven rulings of its rows gate (the unit's PATH line, the complete level table and its test, two defaults removed, the kill watch at adoption, Voice-4's clause); planning reads its entry" ),
        ( 287, 'Rick', "confirm the seven details the amendment on an engine whose row does not name its process set without a click (the two commands, what counts as found, 5 seconds each, the record's name and fields)" ),
        ( 290, 'a session, then Rick if it is a choice', "answer the builder's seven questions from wave 4 of the Kernel-7 stage (`/status`'s `fleet`, `log.segment` at `info`, how a fake engine reaches the unit for Lifecycle-3's cut run, and four details it set)" ),
        ( 288, 'the builder, then a session', "the builder builds the six rulings on an engine whose row does not name its process (a start ends the scope of every row it does not take back; a launch frees the name first; `session.scope_ended`; Lifecycle-9); planning reads its entry" ),
        ( 291, 'a session, then Rick if it is a choice', "answer the builder's three questions from wave 5 of the Kernel-7 stage (three readings of the scope ruling, whether the stop's card counts a killed persona, two tests that now see the restart block first)" ),
        ( 292, 'the builder, then a session', "the builder builds the rulings on its seven questions of wave 4: **Lifecycle-3's cut run under the real unit**, the sockets' close as the stop's first act, `describe_jobs( zone )`; planning reads its entry" ),
        ( 293, 'Rick', "approve the builder's two task rows held for approval, `24bbb855` (the early end of a start's scope step, which the builder's gate waits on) and `81a19233`" ),
        ( 294, 'the builder, then a session', "the builder builds the three changes ruled on its ten questions of waves 2 and 3: the unit's start-limit lines moved to `[Unit]`, a fault after a message is with its session not recorded as undelivered, the store's names removed at a start and at a crash; planning reads its entry" ),
        ( 297, 'the builder, then a session', "the builder builds the five changes ruled on its last seven questions: the stop's card names the killed, both cards agree with one, the start's card reads `HH:MM:SS`, `stopped_in_turn` is a cut turn, Voice-5's census leaves out a refused launch; planning reads its entry" ),
        ( 298, 'a session, then Rick if it is a choice', "answer the builder's question of 2026-12-08 11:55: what a switched-off job's `next_run` reads (a time in the past as built; Contract-7 skips the check)" )
    ] ),
    ( "Before Kernel-8", [
    ] ),
    ( "The cascaded review of the plan, a stage at a time", [
        ( 178, 'a session, then Rick', "write the draft plan for Kernel-1 and Kernel-2 from the Phase 1 spec and its amendments, once rows 174, 175 and 177 are closed; each later stage's draft is written from the drafts before it" ),
        ( 117, 'Rick', "run PiP's cascaded review on each stage of the plan, first Kernel-1 and Kernel-2; its handoff writes the plan stub manifest; import it and approve the rows" ),
        ( 213, 'Rick, then a session', "say who corrects a reviewed plan (the builder's loader forbids it `src/rnd/`), and correct the first stage's: its count, its table, the sampler's connection" ),
    ] ),
]


def read_struck_rows():
    """Return ( every row number, the struck row numbers ) from the status page's table."""
    every, struck = set(), set()
    for line in STATUS_PAGE.read_text().split( "\n" ):
        match = re.match( r"\| (~~)?(\d+)(~~)? \|", line )
        if match:
            every.add( int( match.group( 2 ) ) )
            if match.group( 1 ):
                struck.add( int( match.group( 2 ) ) )
    return every, struck


# The gate numbers are names, not an order (Rick, 2026-12-06, after row 181): they are the rows of the Phase 1 spec's acceptance
# table, and the gates are built in the order of its Section 13, which is 1, 2, 3, 4, 7, 6, 5, 8. The checklist opens with this
# table as its legend and lists the gates under the build phase that closes them, each with its place in the build.
# ( build phase, what is built, [ gate ] )
BUILD_ORDER = [
    ( "1 to 3", "the types, the session and the inbox, the registry, the launch", [ "Kernel-1", "Kernel-2" ] ),
    ( "4", "notifications, outbound and then inbound", [ "Kernel-3", "Kernel-4", "Kernel-7" ] ),
    ( "5", "the tool gate and its shim", [ "Kernel-6" ] ),
    ( "6", "interrupt and resume on the real engine", [ "Kernel-5", "Kernel-8" ] ),
]
PLACES = [ "first", "second", "third", "fourth", "fifth", "sixth", "seventh", "eighth" ]


def write_gates( gates ):
    """Return the gates as a phrase: 'Kernel-3, Kernel-4, then Kernel-7'."""
    return gates[ 0 ] if len( gates ) == 1 else ", ".join( gates[ :-1 ] ) + ( ", then " if len( gates ) > 2 else " and " ) + gates[ -1 ]


def build_legend():
    """Return the lines of the legend: the gates in the order they are built, and the table of build phases."""
    order = [ gate for _, _, gates in BUILD_ORDER for gate in gates ]
    assert sorted( order ) == [ f"Kernel-{n}" for n in range( 1, 9 ) ], "BUILD_ORDER must name each gate once"
    lines = [ "**The gate numbers are names, not an order.** The gates are built in this order: "
              + ", ".join( gate.split( "-" )[ 1 ] for gate in order ) + ".",
              "",
              "| Build phase | What is built | Gates it closes |",
              "|---|---|---|" ]
    lines += [ f"| {phase} | {what} | {write_gates( gates )} |" for phase, what, gates in BUILD_ORDER ]
    return lines


def list_sections():
    """Return [ ( kind, heading, rows ) ] in the order shown: the builder's section, each build phase with its gates, the rest.

    kind is 'phase' for a build phase's heading (rows is None), 'stage' for a gate's rows under it, and 'apart' for a
    section of rows that stands under no build phase and is headed as a build phase is.
    """
    stages = dict( STAGES )
    placed = { f"Before {gate}" for _, _, gates in BUILD_ORDER for gate in gates }
    assert placed <= set( stages ), "a gate of BUILD_ORDER has no section in STAGES"
    sections, place = [], 0
    first, *others = [ stage for stage, _ in STAGES if stage not in placed ]
    sections.append( ( "apart", first, stages[ first ] ) )
    for phase, what, gates in BUILD_ORDER:
        sections.append( ( "phase", f"Build phase {phase}: {what} (closes {write_gates( gates )})", None ) )
        for gate in gates:
            sections.append( ( "stage", f"Before {gate}, {PLACES[ place ]} to be built", stages[ f"Before {gate}" ] ) )
            place += 1
    sections += [ ( "apart", stage, stages[ stage ] ) for stage in others ]
    return sections


def write_sections( struck, every, phase_form, stage_form ):
    """Return the checklist's lines below its head, each heading written by the form given."""
    lines = []
    for kind, heading, rows in list_sections():
        if kind == "phase":
            lines += [ "", phase_form.format( heading ) ]
            continue
        left = sum( 1 for row, _, _ in rows if row not in struck )
        form = phase_form if kind == "apart" else stage_form
        lines += [ "", form.format( f"{heading} ({left} of {len( rows )} left)" if rows else f"{heading} (nothing owed)" ) ]
        if rows:
            lines.append( "" )
        for row, who, what in rows:
            assert row in every, f"row {row} is not in the status page's table"
            lines.append( f"- [{'x' if row in struck else ' '}] **Row {row}** · {who} · {what}" )
    return lines


def write_summary_sections( struck, every ):
    """Return the lines of the Countdown summary format below its head: one line for whatever is wholly done, the open rows of the rest."""
    sections = list_sections()
    lines, index = [], 0

    def is_done( rows ):
        return all( row in struck for row, _, _ in rows )

    def write_done( heading, rows ):
        return f"- **Done** · {heading}: all {len( rows )} rows" if rows else f"- **Nothing owed** · {heading}"

    def write_open( heading, rows, form ):
        open_rows = [ ( row, who, what ) for row, who, what in rows if row not in struck ]
        done = len( rows ) - len( open_rows )
        found = [ "", form.format( f"{heading} ({len( open_rows )} of {len( rows )} left)" ), "" ]
        if done: found.append( f"- **Done** · {done} of its {len( rows )} rows, not listed" )
        for row, who, what in open_rows:
            assert row in every, f"row {row} is not in the status page's table"
            found.append( f"- [ ] **Row {row}** · {who} · {what}" )
        return found

    while index < len( sections ):
        kind, heading, rows = sections[ index ]
        index += 1
        if kind == "apart":
            lines += [ "", write_done( heading, rows ) ] if is_done( rows ) else write_open( heading, rows, "## {}" )
            continue
        gates = []
        while index < len( sections ) and sections[ index ][ 0 ] == "stage":
            gates.append( sections[ index ] )
            index += 1
        if all( is_done( gate_rows ) for _, _, gate_rows in gates ):
            total = sum( len( gate_rows ) for _, _, gate_rows in gates )
            lines += [ "", f"- **Done** · {heading}: all {total} rows" if total else f"- **Nothing owed** · {heading}" ]
            continue
        lines += [ "", f"## {heading}" ]
        for _, gate_heading, gate_rows in gates:
            lines += [ "", write_done( gate_heading, gate_rows ) ] if is_done( gate_rows ) else write_open( gate_heading, gate_rows, "### {}" )
    return lines


def build_summary():
    """Return the countdown in the Countdown summary format: the count, the legend, then the sections summarized."""
    every, struck = read_struck_rows()
    total = sum( len( rows ) for _, rows in STAGES )
    remaining = sum( 1 for _, rows in STAGES for row, _, _ in rows if row not in struck )
    head = [ "# Countdown, summary format: planning done for Kernel-1 to Kernel-8", "",
             f"**{remaining} of {total} rows left.** Whatever is wholly done is one line; what is listed is still owed.", "" ] + build_legend()
    return "\n".join( head + write_summary_sections( struck, every ) )


def build_checklist():
    every, struck = read_struck_rows()
    total = sum( len( rows ) for _, rows in STAGES )
    remaining = sum( 1 for _, rows in STAGES for row, _, _ in rows if row not in struck )
    head = [
        "# Countdown: planning done for Kernel-1 to Kernel-8",
        "",
        f"**{remaining} of {total} rows left.** Ephemeral: a view of \"Outstanding actions\" in",
        "`src/rnd/v0.0.1/00-status.md`, which stays the one list. A row ticks when the status page",
        "strikes it. At zero the script turns to the build of Kernel-1 to Kernel-5 (rows 110 and 159).",
        "",
        "Not counted: the builder's own rows (27, 34, 35, 55, 109), which need no planning, and the",
        "relocation's rows (86, 88, 89, 100, 102), which follow Kernel-8. A row a later session adds with a",
        "Kernel-1 to Kernel-8 need must be added to `STAGES` by hand.",
        "",
    ] + build_legend()
    return "\n".join( head + write_sections( struck, every, "## {}", "### {}" ) ), remaining, total


def build_readme_block():
    """Return the countdown as the README shows it: the count, the legend, then each build phase and gate in bold with its rows."""
    every, struck = read_struck_rows()
    stand = re.search( r"^## Where things stand \((.+?)\)", STATUS_PAGE.read_text(), re.M )
    total = sum( len( rows ) for _, rows in STAGES )
    remaining = sum( 1 for _, rows in STAGES for row, _, _ in rows if row not in struck )
    lines = [ README_BEGIN, "",
              f"**{remaining} of {total} rows left** before planning is done for Kernel-1 to Kernel-8"
              + ( f" (as of {stand.group( 1 )})." if stand else "." ),
              "A row is a row of \"Outstanding actions\" in [`00-status.md`](src/rnd/v0.0.1/00-status.md), which stays the one list;"
              " it is ticked here when that page strikes it.", "" ] + build_legend()
    lines += write_sections( struck, every, "#### {}", "**{}**" )
    return "\n".join( lines + [ "", README_END ] )


def split_readme():
    """Return ( text before the block, the block, text after it ); fails when the two marker lines are not there once each."""
    text = README.read_text()
    assert text.count( README_BEGIN ) == 1 and text.count( README_END ) == 1, "README.md: the countdown's two marker lines must each occur once"
    start, end = text.index( README_BEGIN ), text.index( README_END ) + len( README_END )
    return text[ :start ], text[ start:end ], text[ end: ]


if __name__ == "__main__":
    if "--readme" in sys.argv[ 1: ]:
        before, _, after = split_readme()
        README.write_text( before + build_readme_block() + after )
        print( f"README.md: the countdown refreshed ({README})" )
    elif "--check" in sys.argv[ 1: ]:
        _, block, _ = split_readme()
        if block != build_readme_block():
            sys.exit( "README.md: the countdown is out of date; run src/captures/kernel8_planning_countdown.py --readme" )
        print( "README.md: the countdown is current" )
    elif "--summary" in sys.argv[ 1: ]:
        print( build_summary() )
    else:
        checklist, remaining, total = build_checklist()
        print( checklist )
