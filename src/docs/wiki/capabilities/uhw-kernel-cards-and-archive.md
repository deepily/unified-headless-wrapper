---
capability: uhw-kernel-cards-and-archive
pin_algorithm: py3.10.xb57c13
pins:
  - unified-headless-wrapper-builder:uhw_kernel.card_post.read_owner_address@4ca592f25a
  - unified-headless-wrapper-builder:uhw_kernel.card_post.silence_card@22195e736f
  - unified-headless-wrapper-builder:uhw_kernel.card_post.build_card_query@62abcc5707
  - unified-headless-wrapper-builder:uhw_kernel.card_post.build_card_request@e777789c28
  - unified-headless-wrapper-builder:uhw_kernel.card_post.is_posted@a4bd52b993
  - unified-headless-wrapper-builder:uhw_kernel.card_poster.CardPoster@5494e87f53
  - unified-headless-wrapper-builder:uhw_kernel.archive_sweep.get_archive_directory@18fe9d21fc
  - unified-headless-wrapper-builder:uhw_kernel.archive_sweep.is_archive_name@1833c4e223
  - unified-headless-wrapper-builder:uhw_kernel.archive_sweep.classify_archive@fd6f6a0237
  - unified-headless-wrapper-builder:uhw_kernel.archive_sweep.sweep_archive@c7a3ab4e74
  - unified-headless-wrapper-builder:uhw_kernel.archive_sweep.build_archive_sweep_action@08fbab84f4
---
# Kernel notification cards and archive sweep

The kernel posts notification cards to the human through Lupin, and it deletes old persona archives on a schedule. The card sources, the kernel's start and stop, and the job table call these.

## Posting cards
- `read_owner_address` reads the single owner address from the configured owner file. It raises `ValueError` for a blank or relative path, an unreadable file, or a file without a single address.
- `build_card_query` builds the five-field query (`message`, `priority`, `type`, `target_user`, `sender_id`). A silenced card's query ends with a sixth field, `suppress_ding`, set to `true`. It raises `ValueError` for any other extra field. `build_card_request` gives the address and headers for a bodyless POST.
- `silence_card` returns a copy of a card with `suppress_ding` set to True, so Lupin posts it without ringing. The kernel's stop and restart cards use it.
- `is_posted` is true only for a 2xx status whose reply says `delivered` is true. Lupin answers 200 with `delivered` false for a disconnected human, and that card is not posted.
- `CardPoster` is the one card writer of a kernel. Before `begin_serving` its `post_card` holds each card on `pending`. After it, each card is posted once on the event loop, from any thread. A card handed over after the loop has closed writes one `advice.undelivered`. When the log cannot be written either, the card is dropped with one line on standard error. The poster raises nothing. `begin_serving` posts the pending cards, but holds them and returns False when no time limit is set.
- A card that cannot be built, or that Lupin does not deliver, writes one `advice.undelivered` record through `write_undelivered` and is never sent again. `wait_for_posts` waits for the posts to end, within a limit if given, and `abandon_pending` records every card still unposted when the stop's wait runs out.

## Archive sweep
- `get_archive_directory` is `<home>/.lupin/archive`. `is_archive_name` accepts only `ah4l-*.tar.gz` and `ah4l-*.manifest.json` directly in that folder.
- `classify_archive` lists the files past the retention and those kept, deleting nothing. A missing folder gives two empty lists.
- `sweep_archive` deletes only the expired files and returns the deleted and kept names. A file that cannot be deleted is kept and noted in the detail.
- `build_archive_sweep_action` builds the action the job table takes for `archive.sweep`.
