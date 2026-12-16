# Unified Headless Wrapper

![The Lupin kernel drawn as a walking castle in cutaway: a top deck of services brokered from the Lupin server, two decks of services the kernel owns, and five build phases in the undercarriage](images/walking-castle-cutaway-systems-as-above-ground-brokered-or-owned-services.png)

*The Lupin kernel as a walking castle. Top deck: what the kernel brokers from the Lupin server on port 7999. Middle decks: what the kernel owns. Undercarriage: the five build phases.*

This repository is scaffolding. It exists to design, measure and build the first version of the **Lupin kernel**: one service per host that runs every Lupin persona as a warm, headless agent process on any of three engines (Claude Code, Jetski and Antigravity (AGY)), each driven as NDJSON on stdin and stdout with one process per conversation. The kernel retires AH4L, the Claude-only ad hoc harness Lupin uses today. The picture is the design in one frame. The kernel owns whatever must be engine-neutral and local to the host: agent processes, identity and roles, conversations, workspaces and configuration, the tool gate, inbox routing, narration, asks and escalation, fleet health and capacity, and the session logs. Everything else it brokers from the running Lupin server over REST and WebSocket instead of building again: notifications, tasks, direct messages and the commons, ticketed asks, the preference learner, files and documents.

The repository is short-lived by design. The work runs in the five phases under the castle: a survey of the three engines' headless behavior (done); a single-persona kernel with the AGY adapter, specified here and built here under `src/uhw_kernel/`; then fleet and crew, a second adapter for Claude Code, and last, parity with AH4L and its excision. Once the Phase 1 acceptance tests (Kernel-1 to Kernel-8) pass, the package relocates to `src/lupin_kernel/` in [deepily/lupin](https://github.com/deepily/lupin), and every later phase is written there. From then on this repository is no longer where the kernel is developed; what it keeps is the record of how the design was reached, one ruled decision at a time.

## Architecture

The diagram is narrower than the picture above: it shows the v0.0.1 prototype wrapper in `src/`, a single-persona loop whose adapters and frame handling the kernel's engine layer reuses.

```mermaid
flowchart TB
    inbox["Utterance inbox"] --> loop["run_persona loop"]
    loop --> speaker["Speaker"]
    loop --> session["Session<br/>one warm process per conversation"]
    session --> store["PersonaStore"]
    session --> cc["ClaudeCode adapter"]
    session --> jf["JetskiFamily adapter"]
    cc <--> claude["claude"]
    jf <--> jet["jetski or agy"]
```

Adapters translate each engine's protocol into one normalized event stream, so nothing above the adapter is engine-specific. Adding an engine means writing one adapter class.

## Status

**Prototype (v0.0.1).** The wrapper passes its test script against a mock engine that replays captured frames. It has not yet been run end to end against a real engine, and the Claude Code interrupt path is unverified.

**Design.** The Lupin kernel is being specified one register item at a time. As of 2026-11-11: decisions D1 to D68 ruled, Phase 0 captures complete, Phase 1 specified (acceptance tests Kernel-1 to Kernel-8), no kernel code written yet. This README does not track progress; [`src/rnd/v0.0.1/00-status.md`](src/rnd/v0.0.1/00-status.md) does. The one exception is the countdown below.

## Where we are: the countdown

What planning still owes before the kernel's first eight gates (Kernel-1 to Kernel-8) can be built. Refreshed by script at the close of every session, after the status page is written. Once the build of Kernel-1 to Kernel-5 begins, what remains of the build is tracked here in the same format.

<!-- countdown:begin (written by src/captures/kernel8_planning_countdown.py --readme; do not edit by hand) -->

**20 of 175 rows left** before planning is done for Kernel-1 to Kernel-8 (as of 2026-12-15, late evening: **row 357 is ruled, six decisions for six as recommended: the kernel's side of the trust gate's contract is a stage of its own in the kernel's build, planned and sent through the cascaded review, built after the stop of phase 6; the launch wrap is its second wave; nothing reaches the builder before the reviewed plan (row 377).
A row is a row of "Outstanding actions" in [`00-status.md`](src/rnd/v0.0.1/00-status.md), which stays the one list; it is ticked here when that page strikes it.

**The gate numbers are names, not an order.** The gates are built in this order: 1, 2, 3, 4, 7, 6, 5, 8.

| Build phase | What is built | Gates it closes |
|---|---|---|
| 1 to 3 | the types, the session and the inbox, the registry, the launch | Kernel-1 and Kernel-2 |
| 4 | notifications, outbound and then inbound | Kernel-3, Kernel-4, then Kernel-7 |
| 5 | the tool gate and its shim | Kernel-6 |
| 6 | interrupt and resume on the real engine | Kernel-5 and Kernel-8 |

#### Owed to the builder now (8 of 34 left)

- [x] **Row 181** · a session, then Rick · write the draft plan for what remains, Kernel-5 to Kernel-8, as stages for the cascaded review: **the builder is stopped until it is reviewed** (`BUILD.md`, 2026-12-05 20:20)
- [x] **Row 207** · Rick, then the builder · paste the note that tells the builder what was ruled on the memory kill, Pressure-6 and the tests of the stop: **the go-ahead for phase 3's stop**
- [x] **Row 204** · Rick, then the builder · paste the note that tells the builder what was ruled on Capacity-6 and Mode-2's last clause: the go-ahead for the rest of phase 3
- [x] **Row 257** · a session, then Rick · say whether each stage of the cascaded review runs a code-reuse lookup for every module the plan names; the plan for Kernel-5 to Kernel-8 would be the first to carry it
- [x] **Row 258** · a session, then the builder · send the builder the note that tells it what was ruled on the plan for Kernel-5 to Kernel-8, over the bridge after the push
- [x] **Row 261** · a session, then the builder · send the builder the note that tells it what was confirmed on rows 242 and 253 and what changes: local time everywhere, the session log included
- [x] **Row 262** · the builder, then a session · the session log in local time (line times, file names, the day of the roll), the six reads through the clock module, the check widened: built, then read by planning
- [x] **Row 266** · a session, then the builder · send the builder the note that tells it what was ruled on the three faults of the inbound path (nothing asked of it now; built with the Kernel-7 stage), over the bridge after the push
- [x] **Row 267** · a session, then the builder · send the builder the note that tells it what was confirmed on the reconnect test's guard and on its catch-up repair, with three small things for its own store, over the bridge after the push
- [ ] **Row 200** · a session, then Rick · confirm or correct the builder's seven choices for the start and the persona host: the workspace path, a missing `app timezone`, the project root, the socket's claim, a broken answer from Lupin, the approver map's sketch, the timeout setting's holder
- [x] **Row 209** · a session, then Rick · answer the builder's four questions on the memory lines (`BUILD.md`, 2026-12-02 13:00): the manager's line for a memory crossing, the alert level on `watch.memory`, the manifest key, a first sample above both lines
- [x] **Row 214** · a session, then Rick · answer the builder's two questions left of phase 3's stop (`BUILD.md`, 2026-12-02 13:49): what Pressure-6 compares, where the unknown pressure is made (the watch for an adopted engine was ruled 2026-12-07)
- [ ] **Row 335** · Rick, in a session · confirm or change the values the recording of rows 209 and 214 set without a click: the three reason words of an unknown pressure and their sentences first
- [ ] **Row 337** · the builder · build what was ruled on rows 209 and 214: the manager's line for a memory crossing, the six operator's overrides read, the reason on an unknown pressure, and the rest; holds no step of phase 5
- [ ] **Row 225** · a session, then Rick · answer or confirm the builder's nine items left with the outbound part of phase 4 built (`BUILD.md`, 2026-12-02 20:40): the separator of spoken lines, lupin's splainer line for the documents setting, and seven more (the interrupted result was ruled 2026-12-07)
- [ ] **Row 227** · a session, then Rick · answer or confirm the builder's seven items with Section D's test VM tests written (`BUILD.md`, 2026-12-02 23:40): Voice-2's viewer clause, and six more; item 7 is Rick's alone
- [x] **Row 229** · Rick, then the builder · paste the note that tells the builder what was ruled on its eight questions of phase 3: four readings stand, five things change, the stored `name` removed among them
- [x] **Row 228** · Rick · confirm the nine details the row 199 amendments set without a click (the refusal's own words; a configured spelling taken as written; the settings in force when a line is written; the schema pin's digest; number 1)
- [ ] **Row 191** · a session, then Rick · answer the builder's four questions of phase 2 (`BUILD.md`, 2026-12-01): the forgery pattern, the kernel block's head, the settings re-read's identity, the rider's version
- [ ] **Row 201** · a session, then Rick · three small corrections: the plan's `persona_name.py` row, `KEY_FORM` and a final newline, the interrupt cause `pressure_compaction` (the four fixed numbers were ruled 2026-12-07)
- [x] **Row 196** · Rick · confirm the four details the row 189 amendment set without a click (a dropped escaped line's reason code; the drop before the count; an indented marker; a short key's offending text)
- [x] **Row 203** · Rick · confirm the six details the row 198 amendments set without a click (at least one kill, not exactly one; 512 MiB, every page written; two sampler passes; the control's sentence; the cap's two bounds; Mode-2 counted on three clauses)
- [x] **Row 208** · Rick · confirm the eleven details the row 206 amendments set without a click (the watch's start, wait and end; the kill record's two sizes; `session.crashed.oom_killed`; Pressure-6's two clauses; planning's reading of the seven tests with no test on the test VM)
- [ ] **Row 245** · a session, then Rick · rule or confirm the rest of the builder's entry of 2026-12-04 22:34: seat 2's three readings, the sign-in gate, the banner, the installer's interpreter
- [x] **Row 197** · a session, then Rick · the console's levels for the record kinds its closed table does not hold: the builder asks for the failure kinds an operator needs, and five `engine.` and `kernel.` kinds
- [x] **Row 199** · a session, then Rick · answer the builder's eight questions of phase 3 on the control API contract and the registry's row: `caller_unidentified`, the row's `name` and `last_turn_at`, three `spawn.reason` words, the body of `POST /personas`, the schema number
- [x] **Row 206** · a session, then Rick · Pressure-6 on the real engine and the names of the tests of phase 3's stop, and with them the memory kill that empties a persona's scope: four decisions
- [x] **Row 198** · a session, then Rick · how Capacity-6 is worded for the test VM, where AGY cannot start under the 64 MiB cap (the builder recommends 256 MiB), and Mode-2's last clause, which needs phase 5's shim; **Capacity-6 blocks phase 3's stop**
- [x] **Row 190** · lupin's implementer, then Rick · add `kernel lupin start request timeout seconds` to lupin's two files, then a deploy; five of phase 3's tests on the test VM fail without it
- [x] **Row 195** · Rick, then the builder · paste the note that answers the builder's eight questions of phase 1: three readings stand, five things change, the two tool kinds renamed among them; the changes are built and held unmerged until it is pasted
- [x] **Row 202** · Rick · approve the builder's task row `fffa3d81`, the engine wiring found missing at `7972efb`
- [x] **Row 188** · a session · write the Phase 1 spec's amendment for the eleven rulings of the first stage's cascaded review; the builder's stop at the end of phase 1 waits on it
- [x] **Row 189** · a session, then Rick · answer the builder's eight questions of phase 1 (`BUILD.md`, 2026-12-01): the build followed the spec as written in each
- [x] **Row 194** · Rick, then the builder · paste the note that tells the builder what row 188's findings change in the reviewed plan, before `lupin_client.py` is written

#### Build phase 1 to 3: the types, the session and the inbox, the registry, the launch (closes Kernel-1 and Kernel-2)

**Before Kernel-1, first to be built (0 of 21 left)**

- [x] **Row 107** · a session, then Rick · how the four other `type: info` lines to a manager travel, and how loudly (Kernel-1, Pressure-2)
- [x] **Row 108** · Rick · confirm the details the row 104 amendment set without a click (Kernel-1)
- [x] **Row 93** · Rick · refresh the test VM's July global mandates from the kit, or say they stand
- [x] **Row 116** · a session, then Rick · make the plan of the Single persona kernel MVP (Phase 1) ready for PiP's cascaded review: nine phases, every module placed
- [x] **Row 95** · Rick · how the builder's AH4L session is launched: launch line, folder, voice
- [x] **Row 92** · Rick, with the builder · prove the builder's loader with one turn (the first turn itself)
- [x] **Row 125** · Rick · confirm the details the amendments of 2026-11-23 set without a click (Quota-12 and Capacity-8 run with Kernel-1)
- [x] **Row 133** · Rick · confirm the details the rows 124 and 125 amendment set without a click (Quota-14 runs with Kernel-1)
- [x] **Row 145** · Rick · confirm the details the row 142 amendment set without a click (Settings-1 to Settings-3 run with Kernel-1)
- [x] **Row 153** · Rick · confirm the details the row 149 amendment set without a click (when the engine's reported model name is read; Pressure-4 runs with Kernel-1)
- [x] **Row 154** · Rick · confirm the details the row 150 amendment set without a click (the words of the refused start without `LUPIN_ROOT`; the kernel's launch variable; Settings-5 runs with Kernel-1)
- [x] **Row 155** · Rick · confirm the details the row 153 amendment set without a click (the record of a changed model; what `session.spawned`'s `model` holds; Pressure-4 runs with Kernel-1)
- [x] **Row 156** · a session, then Rick · how a launch the engine refuses, and one that never makes a first report, are caught and worded to the manager
- [x] **Row 157** · Rick · confirm the details the row 154 amendment set without a click (the refusal's two unit lines; an empty launch word; the template's third placeholder; Settings-5 runs with Kernel-1)
- [x] **Row 158** · Rick · confirm the details the row 155 amendment set without a click (the names around the first report; `session.spawned`'s key `model_requested`; `reported_model` a stable field; Pressure-4 runs with Kernel-1)
- [x] **Row 160** · Rick · confirm the details the row 157 amendment set without a click (the name `get_settings_block`; a missing word before an empty one; Settings-7 runs with Kernel-2; the installer's fragment)
- [x] **Row 162** · Rick · confirm the details the row 158 amendment set without a click (the words of `is_report`'s two refusals; the engine checked before the source; Pressure-4 runs with Kernel-1)
- [x] **Row 163** · Rick · confirm the details the row 156 amendment set without a click (where the engine's sentence is read and how it is cut; the reasons `engine_refused` and `engine_silent`; the setting's bound; Launch-1 runs with Kernel-1)
- [x] **Row 169** · Rick · confirm the details the row 163 amendment set without a click (the names of the new line builders; the deferred wake's two new parameters; `allow_launch()` writes no record; Launch-1 as restated, with Kernel-1)
- [x] **Row 165** · a session, then Rick · AGY answers every launch "--mode auto is not available for this account": which mode a persona then runs in, and whether the launch line stands
- [x] **Row 170** · Rick · confirm the details the row 165 amendments set without a click (the names of `launch_mode.py`; what counts as no permission word; the kernel's sentence; Mode-1 runs with Kernel-1)

**Before Kernel-2, second to be built (0 of 24 left)**

- [x] **Row 17** · Rick · say whether the destructive-test server on port 8000 is done
- [x] **Row 21** · Rick · admission thresholds against the usage meter's real shape
- [x] **Row 22** · Rick · whether both hosts share one Google account
- [x] **Row 61** · Rick · whether the heap setting is withdrawn
- [x] **Row 106** · a session, then Rick · wording and loudness for the sign-in and quota causes of a deferred wake
- [x] **Row 9** · Rick (host run) · the engine-account inventory, both hosts
- [x] **Row 10** · Rick (host run) · C20, the relaunch tree, on the test VM
- [x] **Row 16** · Rick (host run) · the credential inventory on the test VM
- [x] **Row 122** · a session, then Rick · whether the two quota keys (spawn floor, reserve) are required and bounded
- [x] **Row 124** · a session, then Rick · whether the sign-in and quota family's other ten keys are required and bounded
- [x] **Row 129** · Rick, then the builder · which account the kernel signs in with on port 8000, and that it exists there
- [x] **Row 136** · Rick · confirm the details the rows 129, 9 and 16 amendment set without a click (the two `kernel lupin` settings)
- [x] **Row 138** · a session, then Rick · write the splainer line of every kernel setting ruled before 2026-11-24 that has none (Splainer-2)
- [x] **Row 142** · a session, then Rick · whether the 55 older settings no ruling covers are required and bounded; their splainer lines are amended with it
- [x] **Row 146** · lupin's implementer, then Rick (a deploy) · the kernel's settings written into lupin's two files from the generated fragments, deployed to the test VM, and the check there at 0 faults (Settings-4); ruled 2026-11-28
- [x] **Row 149** · a session, then Rick · the context windows table's model names against the names the engines report (Pressure-6)
- [x] **Row 150** · Rick · confirm the details the row 146 amendment set without a click (what the settings check takes for required, and what it does not bound)
- [x] **Row 151** · lupin's implementer, then Rick (a deploy) · rows 149 and 150 in lupin: the settings reader repaired, `kernel lupin root` out, two context windows lines out and four in, one splainer line reworded; deployed; the settings check at 0 faults on the test VM (Settings-4, Settings-6)
- [x] **Row 161** · a session, then Rick · what `kernel.started`'s `config_sha256` is a digest of, now that the settings are a block of lupin's file
- [x] **Row 164** · lupin's implementer, then Rick (a deploy) · `kernel launch opening seconds` written into lupin's two files and deployed; the settings check at 0 faults on the test VM
- [x] **Row 173** · Rick · confirm the details the row 161 amendment set without a click (the names of `settings_digest.py`; what `names` holds; the status field is a comparison, not a latch; Settings-8 runs with Kernel-2)
- [x] **Row 174** · Rick (one file) · the owner file `~/.lupin/kernel-owner-address` written on the test VM; `kernel lupin owner file` is in lupin's two files, deployed and checked at 0 faults (2026-11-30)
- [x] **Row 175** · Rick · confirm the details the row 114 amendment set without a click (the names of `card_post.py`; what the owner file may hold; the refusals' words; Card-1 runs with Kernel-3)
- [x] **Row 177** · a session, then Rick · the owner's user id, which the credential ruling puts in the kernel's configuration: no `kernel …` setting holds it

#### Build phase 4: notifications, outbound and then inbound (closes Kernel-3, Kernel-4, then Kernel-7)

**Before Kernel-3, third to be built (0 of 11 left)**

- [x] **Row 111** · lupin's implementer, then Rick (a deploy) · Lupin gains the notification type `info`; the ticket was corrected and filed at P0 on 2026-11-30; the kernel sends it with no fallback (Kernel-3)
- [x] **Row 114** · a session, then Rick · what the card posted to Lupin carries beyond its three fields (Kernel-3)
- [x] **Row 176** · a session, then Rick · a persona's spoken reply against Lupin's door as it stands: `type`, `payload.engine`, its sender (Kernel-3)
- [x] **Row 182** · Rick · confirm the details the row 176 amendments set without a click (an empty abstract; the null words of `voice.posted`; the names of `reply_post.py` and `socket_frames.py`; titled actions passed over; Voice-6 runs with Kernel-3)
- [x] **Row 183** · lupin's implementer, then Rick (a deploy) · lupin's merge `50cb49c7c` on the test VM: the answers of `/api/notify` carry `notification_id` (Voice-6, Kernel-3)
- [x] **Row 215** · Rick (the host), then a session · find why port 8000 restarts by itself every few minutes on the test VM (two restarts in 480 seconds, 2026-12-02; a reply posted in a gap is lost), and rule how a stop's run treats a restart in the middle
- [x] **Row 216** · a session, then Rick · rule the reviewed plan's open decisions that stand before the outbound half of phase 4 (twelve, with two console levels and Rick's word on a test restarting port 8000); **the builder builds nothing of phase 4 until then**
- [x] **Row 219** · Rick · confirm the details the row 216 amendment set without a click (the record `voice.documents_off`; a failed post as a notice; exit 78; one rerun; a test reported as not run)
- [x] **Row 222** · a session, then Rick · name the setting that bounds the kernel's posts to Lupin (the builder's question of 2026-12-02 19:35): `kernel lupin post timeout seconds`
- [x] **Row 223** · lupin's implementer, then Rick (a deploy) · `kernel lupin post timeout seconds` in lupin's two files, then a deploy to the test VM
- [x] **Row 224** · Rick (the host) · make the test account valid on the test VM's port 8000 (its sign-in is answered 401), then run the probe of the human connected once

**Before Kernel-4, fourth to be built (0 of 27 left)**

- [x] **Row 210** · a session, then Rick · what the kernel signs in with to hold a persona's socket: Lupin's socket takes a sign-in's token and refuses the kernel's key (measured 2026-12-02); **the inbound half of phase 4 cannot be built without it**
- [x] **Row 211** · a session, with Rick for two · run the probes the draft plan for phase 4 still owes, as the kernel will stand, and correct the plan from them; two need Rick (the owner's sign-in; a restart of port 8000)
- [x] **Row 212** · a session, then Rick · spell what phase 4's records lack (four console levels; the record kinds of a socket's life) and write reference modules for the reconnect schedule and the catch-up
- [x] **Row 217** · a session, then Rick · rule the two decisions the review added to the inbound half of phase 4: which WebSocket client, and the socket's reconnect bounds
- [x] **Row 220** · a session, then Rick · name how the reconnect's test asks port 8000's test queue whether someone else has a job in flight, and how it tells a deploy under way
- [x] **Row 233** · lupin's implementer, then Rick (a deploy) · `kernel lupin sign in section` in lupin's two files, then a deploy to the test VM; **the inbound half of phase 4 cannot start on the test VM without it**
- [x] **Row 234** · Rick · confirm the eight details the row 210 amendment set without a click (the baseline's `lupin`; the three refusal statuses; one gate for the kernel; the card's sentence; the file read at each sign-in)
- [x] **Row 235** · Rick · confirm the ten details the row 212 amendment set without a click (direct messages asked for once, a full list recorded as cut; the acknowledgement's body; every answer acknowledged; a retry on any failure)
- [x] **Row 237** · Rick · confirm the six details the row 220 amendment set without a click (three readings, not two; an unreadable stamp holds the test back; the idle check's 30 seconds; the sentences; the names)
- [x] **Row 238** · a session, then the builder · send the builder the note that tells it what was ruled on the guard of the reconnect's test, over the bridge, once the amendment is pushed
- [x] **Row 239** · a session, then Rick · rule the builder's three questions from Inbox-7's first runs: the web client's 404 to a kernel persona, a live answer with no job identifier, a spawned persona with no voice name
- [x] **Row 240** · Rick · look once at a document in Lupin's viewer on port 8000 and say whether it is rendered as a page (Voice-2's clause of phase 4's stop)
- [x] **Row 242** · Rick · confirm the eight details the row 239 amendment set without a click (the tests' voice name; an empty asker; no check of the accounts at the start; a socket for each row not closed at the serve; the names)
- [x] **Row 246** · a session, then the builder · send the builder the note that tells it what was ruled on its three questions, over the bridge after the push; two questions to its persona still unanswered
- [x] **Row 241** · a session, then Rick · say how a direct message reaches a kernel persona: Lupin refuses one sent to a kernel persona's identifier, so the catch-up's list can only be empty
- [x] **Row 247** · a session, then the builder · send the builder the note that tells it what was ruled on a direct message to a kernel persona, over the bridge after the push
- [x] **Row 248** · Rick · confirm the four details the row 241 amendment set without a click (the test's name; how an identifier and a name are matched; no ten-minute rule for a roster row)
- [x] **Row 249** · a session, then Rick · rule how a kernel persona's question gets its voice name in Lupin, which takes one only from a session file; the owed route's test stays an expected failure until then
- [x] **Row 250** · a session · read the builder's repair of the skipped catch-up (`7e45f43`: it runs once after the wake) and confirm it or put it to Rick
- [x] **Row 251** · a session, then Rick · say whether a row left `provisioning` by a crash should hold a socket, since every frame for it fails to wake
- [x] **Row 252** · a session, then the builder · send the builder the note that tells it what was ruled on the voice name of a question and on the kernel's clock, over the bridge after the push
- [x] **Row 253** · Rick · confirm the nine details the row 249 amendment set without a click (Inbox-9's name; the clock module's names; the repeated and the skipped hour; the seven stray reads; the parked test's new name and reason)
- [x] **Row 259** · a session, then Rick · a message that arrives on a socket for a persona whose wake fails is dropped with no record: rule its record, and whether it is tried again
- [x] **Row 260** · a session, then Rick · no capacity check stands before a wake, where the row 239 narrative said it decides: say where it stands
- [x] **Row 268** · a session, then Rick · rule how `lupin persona watch` learns the hour it shows: the builder's repair is green on the test VM and puts a settings block into the code as a default; the page is written
- [x] **Row 269** · Rick's word, then the builder · run the test VM's tests on the build as pushed until green: the run of 2026-12-07 gave 2 failed, 29 passed (the watch's read of the settings; a missing import in a test)
- [x] **Row 271** · the builder, then a session · build the ruling on the watch (each line's own time, no settings) and run the test VM's tests once more; planning reads the log

**Before Kernel-7, fifth to be built (6 of 23 left)**

- [x] **Row 316** · the builder, then Rick · the builder builds what was ruled on the as-built review of phases 1 to 4, ten items; **the stop after phase 4 waits on it and then on Rick's word**
- [x] **Row 167** · a session, then Rick · the crash-loop notice, a plain crash, and the `is ready`, `is retired` and `was not dismissed` lines, under the ruled grammar (Kernel-7)
- [x] **Row 263** · Rick · confirm the nine details the amendment for rows 251, 259 and 260 set without a click (two record kinds and their fields; rows settled before the reattach plan; the card's words; Lifecycle-8 and Inbox-10 with Kernel-7)
- [x] **Row 264** · a session, then Rick · say what finds an engine started for a new persona whose row the kernel was killed before naming; the start that closes the row does not look for it
- [x] **Row 273** · Rick · confirm the details the amendment for row 167 set without a click (six new words for a manager's lines, the builders' names, the guard's notice sent even after a memory kill was told)
- [x] **Row 274** · a session, then the builder · send the builder the note on row 167: the crash-loop notice and the memento line are worded, and the two requirements the Kernel-7 plan held back are released
- [x] **Row 276** · a session · carry row 167's rulings into the Kernel-7 plan when it is revised after its review
- [x] **Row 277** · a session, then Rick · read the cascaded review of the Kernel-7 plan and put to Rick what it leaves unruled (the builder's count: fourteen open decisions, seven sub-questions, sixteen details)
- [x] **Row 278** · Rick · confirm the seven values the row 277 amendments set without a click (the order of the start card's tests, the unit's result file, two constants of the stop's budget, the sweep of an unregistered folder, the dry run's answers)
- [x] **Row 279** · Rick, then Lupin's implementer · set `kernel job memento verify enabled` to false in Lupin's settings until phase 8 (Rick, 2026-12-07)
- [x] **Row 281** · a session, then the builder · send the builder the note on rows 277 and 276: the review's open items are ruled and the reviewed plan is corrected
- [x] **Row 282** · a session, then Rick if it is a choice · answer the builder's four questions from the first wave of the Kernel-7 stage (the shared clone, the worktree root in the settings copy, what else can change lupin's checkout during a test, Voice-5's count after a refused launch)
- [x] **Row 284** · a session, then Rick if it is a choice · answer the builder's ten questions left from waves 2 and 3 of the Kernel-7 stage; none holds a step (the first, the unit's PATH, was ruled 2026-12-07)
- [x] **Row 285** · the builder, then a session · the builder builds the seven rulings of its rows gate (the unit's PATH line, the complete level table and its test, two defaults removed, the kill watch at adoption, Voice-4's clause); planning reads its entry
- [x] **Row 287** · Rick · confirm the seven details the amendment on an engine whose row does not name its process set without a click (the two commands, what counts as found, 5 seconds each, the record's name and fields)
- [x] **Row 290** · a session, then Rick if it is a choice · answer the builder's seven questions from wave 4 of the Kernel-7 stage (`/status`'s `fleet`, `log.segment` at `info`, how a fake engine reaches the unit for Lifecycle-3's cut run, and four details it set)
- [ ] **Row 288** · the builder, then a session · the builder builds the six rulings on an engine whose row does not name its process (a start ends the scope of every row it does not take back; a launch frees the name first; `session.scope_ended`; Lifecycle-9); planning reads its entry
- [x] **Row 291** · a session, then Rick if it is a choice · answer the builder's three questions from wave 5 of the Kernel-7 stage (three readings of the scope ruling, whether the stop's card counts a killed persona, two tests that now see the restart block first)
- [ ] **Row 292** · the builder, then a session · the builder builds the rulings on its seven questions of wave 4: **Lifecycle-3's cut run under the real unit**, the sockets' close as the stop's first act, `describe_jobs( zone )`; planning reads its entry
- [ ] **Row 293** · Rick · approve the builder's two task rows held for approval, `24bbb855` (the early end of a start's scope step, which the builder's gate waits on) and `81a19233`
- [ ] **Row 294** · the builder, then a session · the builder builds the three changes ruled on its ten questions of waves 2 and 3: the unit's start-limit lines moved to `[Unit]`, a fault after a message is with its session not recorded as undelivered, the store's names removed at a start and at a crash; planning reads its entry
- [ ] **Row 297** · the builder, then a session · the builder builds the five changes ruled on its last seven questions: the stop's card names the killed, both cards agree with one, the start's card reads `HH:MM:SS`, `stopped_in_turn` is a cut turn, Voice-5's census leaves out a refused launch; planning reads its entry
- [ ] **Row 298** · a session, then Rick if it is a choice · answer the builder's question of 2026-12-08 11:55: what a switched-off job's `next_run` reads (a time in the past as built; Contract-7 skips the check)

#### Build phase 5: the tool gate and its shim (closes Kernel-6)

**Before Kernel-6, sixth to be built (3 of 20 left)**

- [x] **Row 303** · a session · write the eight probe scripts of the plan for phase 5; the first says what the engine does when its hook fails (**every persona launched today has such a hook**)
- [x] **Row 304** · the builder, then a session · the builder runs the eight probes; planning corrects the plan from them, and the plan is then submitted
- [x] **Row 308** · a session, then Rick · read the builder's thirteen points on the draft plan for phase 5 (`BUILD.md`, 2026-12-08 21:25) and correct the plan where they hold
- [x] **Row 309** · a session, then Rick · set the vendor's hooks document beside the probes' results: it says a failing hook lets the tool run, and names other keys for a refusal than the plan prints
- [x] **Row 305** · Rick · confirm or change the eighteen details the plan for phase 5 states where the specs are silent, before the plan is submitted
- [x] **Row 179** · a session, then Rick · the Lupin servers the `direct_call` rule names, and the patterns of the `credential_read` rule: it holds back the three credential rules of phase 5
- [x] **Row 307** · a session · write three reference modules for phase 5 (the shim, the gate's reply, the unreachable policy) before the stage's first wave
- [x] **Row 306** · a session, then Rick · give a home to every gate rule the plan for phase 5 does not build (Rick, 2026-12-08)
- [x] **Row 319** · a session · write into the plan for the tool gate everything ruled on it on 2026-12-09 (the twelve rulings, the eighteen details, refuse when the kernel cannot be reached), then record it: **the plan cannot be submitted before this**
- [ ] **Row 322** · a session, then Rick · say in which stage the voice tool server is started for kernel personas, in Phase 2 (its tool list is read and the seven entries are written, 2026-12-09)
- [x] **Row 312** · Rick, then a session · read the narrative on saying plainly that a caller's word is taken on a host that cannot make scopes, and rule its six decisions; the design then goes into the plan (Rick, 2026-12-09)
- [x] **Row 323** · Rick, in a session · read the narrative and confirm or change the eleven values the recording set without a click (the setting's name for an unreachable kernel first); the plan for the tool gate is then submitted
- [x] **Row 324** · a session · write the reference module of the one table of built-in tools, and add the new setting to the settings module the kernel settings check runs
- [ ] **Row 320** · Rick or the development server · the setting for an unreachable kernel in lupin's two files, the development server alone set to allow, then a deploy
- [x] **Row 344** · a session, then Rick · Rick's word on the stop after phase 5: planning reads the as-built records beside the plan first; **the builder is stopped**
- [x] **Row 349** · a session, then Rick · rule whether a quoted mention passes the rules that read every word (a key file, `/logout` or `DROP` named in a commit message): the builder's question; **it stops her change, and so the stop after phase 5**
- [x] **Row 346** · the builder, then a session, then Rick · the builder builds the one function that gives every rule its parts of a command line (text handed to a shell judged, quoted text not), lists her reviewers' readings, and offers it again: **the stop after phase 5 waits on it**
- [x] **Row 347** · Rick, in a session · confirm or change the seven details the row 343 amendment set without a click (which shells, the `-c` in a cluster, wrapper words, `eval`, substitutions in double quotes, an unclosed quote); of the tool gate, so one at a time
- [x] **Row 343** · a session, then Rick · confirm or change how the tool gate's history rule reads a line of several parts: each part judged (the fix of bug 22988a50), and a `;` inside quotes also splits; protected, one at a time
- [ ] **Row 334** · a session, then Rick · answer the builder's twelve items owed to planning from the build of phase 5 (her card of 2026-12-11, 21:16): the plan's contradiction on the start's record, the own-task test, the start-up scope check, and four more; none holds a step

#### Build phase 6: interrupt and resume on the real engine (closes Kernel-5 and Kernel-8)

**Before Kernel-5, seventh to be built (2 of 12 left)**

- [x] **Row 25** · Rick · the ticket store lands in Phase 2 but Kernel-5's `ask` rules need it: decide the order
- [x] **Row 221** · a session, then Rick · name the piece that records that an idle episode began with voice, which TurnEnd-7's card depends on (Kernel-5)
- [x] **Row 13** · Rick (host run) · C15, whose result goes into `launch.py` (C16 and C15b have no stated gate)
- [x] **Row 121** · a session, then Rick · the sign-in and quota spec's older kernel lines and its warning card, under the ruled grammar; `pool blocked` worded with "token buffet"
- [x] **Row 166** · a session, then Rick · the engine ended, exit code 2, after one error result: whether every error result ends it, and what that does to a turn that runs into the limit (Quota-5)
- [x] **Row 280** · a session, at the draft of phase 6 · say which gives way: Pressure-5, filed at Kernel-5, needs the memento handshake, whose module the order of work builds in phase 8
- [x] **Row 367** · a session, then Rick · write the reference module of the reader of the owed set and put its credential to Rick: **the turn-end wave waits on it**
- [x] **Row 370** · a session · write the one-line amendment of the acknowledgement's entry for its icon and colour (holds one requirement of the broadcasts wave)
- [x] **Row 366** · a session, then Rick · rule whether a broadcast gets a receipt: the broadcasts spec's order ends in one, the reviewed plan gives it none
- [ ] **Row 371** · the builder, then a session · the builder builds what was ruled on rows 166, 121 and 221: the quota turn, the sign-in's hold and line, the idle card; planning reads its entry
- [ ] **Row 365** · the builder · the builder builds the two rulings on the interrupt's log line: the cause `quota_exhausted`, and the mark of a cut turn on the stop's record
- [x] **Row 373** · a session, then Rick if it is a choice · rule on the builder's bug `ad922205` (Inbox-7 and Voice-6 red): **the stop of phase 6 waits on it**

**Before Kernel-8, eighth to be built (nothing owed)**

#### The cascaded review of the plan, a stage at a time (1 of 3 left)

- [x] **Row 178** · a session, then Rick · write the draft plan for Kernel-1 and Kernel-2 from the Phase 1 spec and its amendments, once rows 174, 175 and 177 are closed; each later stage's draft is written from the drafts before it
- [x] **Row 117** · Rick · run PiP's cascaded review on each stage of the plan, first Kernel-1 and Kernel-2; its handoff writes the plan stub manifest; import it and approve the rows
- [ ] **Row 213** · Rick, then a session · say who corrects a reviewed plan (the builder's loader forbids it `src/rnd/`), and correct the first stage's: its count, its table, the sampler's connection

<!-- countdown:end -->

## Start here

For a person or a Claude Code session picking up the design work, in this order:

1. [`CLAUDE.md`](CLAUDE.md) and [`AGENTS.md`](AGENTS.md): the loaders for the ruling protocol, so every Claude Code or Antigravity (AGY) session opened in this repo loads it at start.
2. [`src/rnd/v0.0.1/02-ruling-protocol.md`](src/rnd/v0.0.1/02-ruling-protocol.md): **the ruling protocol.** How a register item goes from open to ruled: grounding in the record and the code, the narrative, the one-decision-at-a-time walk-through, recording the ruling, the session close, and the house style rules.
3. [`src/rnd/v0.0.1/00-status.md`](src/rnd/v0.0.1/00-status.md): where the work stands and the next three items. Read first in every session, update last.
4. [`src/rnd/v0.0.1/01-framework.md`](src/rnd/v0.0.1/01-framework.md): the master design. Read the sections the item names, not the whole file.

## Repository layout

```
unified-headless-wrapper/
├── AGENTS.md                     loader for the ruling protocol, Antigravity (AGY)
├── CLAUDE.md                     loader for the ruling protocol, Claude Code
├── README.md                     this file
├── LICENSE                       Apache License 2.0
├── .gitignore
├── hook.ndjson                   empty; committed with "Add hooks", candidate for removal
├── hook_block.ndjson             empty; committed with "Add hooks", candidate for removal
├── images/                       the README's hero image
└── src/
    ├── lupin_headless.py         the v0.0.1 prototype wrapper
    ├── fake_engine.py            mock engine for the prototype
    ├── test_headless.py          scenario script for the prototype
    ├── captures/                 capture and inventory scripts, RUNBOOK.md, out/
    └── rnd/v0.0.1/               the design record
        ├── 00-status.md          where things stand; read first, update last
        ├── 01-framework.md       master design: decisions, components, register
        ├── 02-ruling-protocol.md how each item is ruled and recorded
        ├── chronicle.md          one narrative entry per session
        ├── narratives/           one cold-readable write-up per item
        ├── specs/                one ruled specification per item, plus foundations
        ├── transcripts/          one transcript per session
        ├── evidence/             analyses of capture rounds
        ├── captures/             the first AGY capture bundle, kept with the record
        ├── kernel-explainer/     shareable explainer page and figures
        └── archive/              superseded documents
```

### The prototype: `src/`

| Path | What it is |
|---|---|
| `src/lupin_headless.py` | The wrapper: engine adapters, `Session`, `PersonaStore`, `Speaker` and the single-persona loop |
| `src/fake_engine.py` | Mock engine reproducing the captured stream-json behavior of both protocol families |
| `src/test_headless.py` | Scenario script that drives the wrapper through the mock |

Phase 1 kernel code will be built in this repo at `src/uhw_kernel/` (decision D45) and move to lupin's `src/lupin_kernel/` once Kernel-1 to Kernel-8 pass (D38).

### Captures: `src/captures/`

Scripts that measure engine behavior or inventory a host before a design depends on it. The current invocation is always the top block of [`RUNBOOK.md`](src/captures/RUNBOOK.md).

| Pattern or file | What it is |
|---|---|
| `cNN_<what>.py` / `.sh` | Capture CNN from framework Section 14 (C1 to C20). These spend engine calls |
| `tNN_<what>.py` / `.sh` | Zero-token host inventory or probe for register item TNN (T08, T19, T22, T25, T31, T32) |
| `run_engine.sh`, `agy_round.sh`, `claude_round.sh`, `jetski_followup.sh`, `capabilities_followup.sh`, `capabilities_round2.sh` | Round drivers: run a set of captures for one engine and write one bundle to paste back |
| `common.sh`, `capture_lib.py` | Shared plumbing sourced or imported by the captures |
| `drive.py` | Sends turns to one stream-json engine process, records every frame, summarizes each turn |
| `facts.py` | Reduces a capture's output folder to `facts.json` and a verdict |
| `probe_hook.py`, `probe_mcp.py` | Hook probe and dependency-free MCP server for C1 to C3 |
| `approval_hook.py`, `approval_mcp.py` | Tool-approval hook and the MCP server that plays the human, for C18 |
| `out/` | Results: `<capture>-<engine>-<timestamp>/` per run and `<item>-<host>-<date>.txt` per inventory |

`src/captures/.gitignore` commits only the readable results (bundles, `verdict.txt`, `facts.json`, `results*.tsv`, `spoken*.txt`, `tool-map.tsv`, `version.txt`). Raw frames, hook and MCP logs, engine stderr and MCP configuration backups stay local because they carry full payloads and tokens.

### The design record: `src/rnd/v0.0.1/`

| Path | What it is |
|---|---|
| `00-status.md` | Phase, open items, the next three, the working rhythm and the session log (newest first). Holds no design |
| `01-framework.md` | The master design, and the one document every facet branches out from. Section 1 decisions log (D-numbers); 2 conclusions from reading the code; 3 to 13 design per component (architecture, core types, engine layer, voice in, voice out, tool gate, turn-end policy, fleet, observability, AH4L coverage, persona bootstrap); 14 captures; 15 build phases and gates; 16 fill-in order; 17 risks; 18 Lupin application changes; 19 platform and operations; 20 TODO register (T-numbers); 21 companion documents |
| `02-ruling-protocol.md` | The ruling protocol (see Start here) |
| `chronicle.md` | The design process as narrative, one entry per session, written at its close: what was asked, read, found, corrected and ruled. A reconstruction; the transcripts are the record |
| `narratives/` | `YYYY.MM.DD-tNN-<slug>.md`: the plain-language write-up of one item, readable cold: problems, options with pros, cons and a recommendation, and the decisions table with the rulings |
| `specs/` | `YYYY.MM.DD-tNN-<slug>-spec.md`: the ruled design of one item, with its reference Python module and tests inlined and its acceptance tests; later items append amendment sections rather than rewrite. The October foundations sit beside them: the AH4L capability inventory, the role table, the ticketed-asks spec, the interfaces figure and the Phase 1 kernel and Jetski-family adapter spec. `t22-reference/` is the T22 reference module from before it was inlined, now redundant |
| `transcripts/` | `YYYY.MM.DD-tNN.md`: one per session, written from inside it at its close. Rick's turns verbatim, the assistant's abridged, tool activity in brackets |
| `evidence/` | Written analyses of the capture rounds: Phase 0 parts A (AGY) and B (Jetski), Jetski C11 to C14, the Claude round, the AGY round, AGY capabilities |
| `captures/2026.10.15-agy/` | The first AGY capture bundle (C1 to C4 and the pyramid results), kept beside the evidence that cites it |
| `kernel-explainer/` | A shareable explainer of the Lupin kernel and its four interfaces: `lupin-kernel.html`, four SVG figures, and `build_svgs.py`, which regenerates the figures from `style.inc` |
| `archive/` | Superseded: the 2026-10-12 prototype design document and build order, and the 2026-10-26 design gap review |

### Names used across the record

| Name | Meaning |
|---|---|
| AH4L | The ad hoc harness for Lupin: today's Claude-only harness, which the kernel retires |
| UHW | This repo, the unified headless wrapper |
| Lupin kernel | The host service UHW is designing: one per host, runs every persona, gates every tool call |
| AGY, Jetski | The two Jetski-family engine binaries; AGY runs on the development server and the test VM, Jetski on the work laptop |
| D-numbers | Decisions, framework Section 1 |
| T-numbers | Register items, framework Section 20; one working session (or more) per item |
| C-numbers | Captures, framework Section 14; the script names carry them |
| Kernel-1, Convention-9, Quota-1 … | Acceptance tests and gates, each prefixed with a word saying what it proves |

The working branch is `wip-v0.0.1-2026.10.15-planning-prep`.

## Usage

Requires Python 3.10+ on a POSIX system, with no third-party packages.

```bash
# Talk to an engine; typing while it speaks is a barge-in
python3 src/lupin_headless.py --engine agy --persona alpha

# Run the mock-engine scenarios
cd src && python3 test_headless.py
```

Options: `--engine claude|jetski|agy`, `--persona <id>`, `--system <prompt>`, `--cwd <dir>`, `--skip-permissions` to auto-approve tools, `--new` to forget the persona's stored session.

## License

Apache License 2.0. See [LICENSE](LICENSE).
