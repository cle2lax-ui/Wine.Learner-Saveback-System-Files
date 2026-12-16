# Tasting Notes 2.0 — design and release status

Live (v2.54, service worker btn-v2.54, released Nov 16, 2026): https://cle2lax-ui.github.io/tasting-notes/ (repo cle2lax-ui/tasting-notes, files at repo root)
The old /v2/ preview folder now only redirects to the main link and unregisters its own service worker.
Proposal page (historical; the compass in it was rejected): https://claude.ai/artifact/31uqhXXdTYkfTgzGqMNH8n

## Decisions
- Aroma Compass rejected entirely: no wheel, no fingerprint, no Guide me.
- "For this wine" suggestions rejected and removed. Lexicon opens at Fruit.
- Kept: written WSET-style prose on the card; card = PDF layout (portrait, up to 3 per page); one rail control for ordinal scales; Notebook and Tasting tabs (v2.15: Notebook first; the Taste tab is labeled Tasting); comments collapsed until tapped; no boxes inside boxes; sticky stage index; Change sheet for date/number/event/new/open; sync dot on the settings button; list-first Notebook (on iPad since v2.12: one centered list; a wine opens full screen with Done); color only with meaning; one photo per cluster; fruit clusters ordered by wine type (others fold under More fruit); free-form descriptors.
- Welcome screen restyled to the 2.0 look. Safari Home Screen steps are lettered A, B, C (the choices above are numbered) and say: tap the menu icon (three lines), then Share.
- Scale terms are written "Medium Plus" / "Medium Minus" (v2.41; Steve's choice, replacing "Medium (+)" / "Medium (−)"). Never abbreviate. Palate "Same as the nose" prints "Palate confirms the aromas listed above", plus any extra flavors.
- Rails: same length everywhere, line through the dot centers, filled from the left to the chosen dot (Taste, card, PDF).

## v2.1 (Nov 16, 2026)
- Finished stages fold to a one-line summary once you work in a later stage; tap the header to reopen. Saved wines open with finished stages folded.
- Guess and actual fields suggest WSET grape, country and region names plus your own past entries. Scoring treats synonyms and labels as the same answer (Shiraz = Syrah, Pinot Grigio = Pinot Gris, Primitivo = Zinfandel, USA = United States, "Barolo DOCG" = Barolo; accents and punctuation ignored).
- Delete a wine: Delete on the card, or swipe a Notebook row left for Edit / PDF / Delete. Confirmation required; a synced wine's row is also removed from the Google Sheet (tombstones keep it from re-importing).

## v2.2 (Nov 16, 2026)
- Clear selections button at the bottom of the Taste page with an "Are you sure?" confirmation (Cancel / Clear). Clears every answer, descriptor, note, guess and actual; keeps date, wine number, event and label photo. On a saved wine the saved copy changes only after Save.

## v2.3 (Nov 16, 2026)
- Selected rail dot reduced from 30px to 24px (4px halo), still centered on the line.
- Update fix: v2.2 could load stale scripts because the service worker filled its new cache through the browser's HTTP cache. Now scripts are versioned (app.js?v=2.3), the install fetches bypass the HTTP cache, and index.html carries BUILD: if the loaded app.js version differs, it clears the caches and reloads once.

## v2.4 (Nov 16, 2026)
- Clear moved into the fixed Save bar (left side, red, reset-arrow icon) so it is always on screen; same Are you sure? step. Bar labels stay on one line on phones.

## v2.5 (Nov 16, 2026)
- Bug: the app link (https://cle2lax-ui.github.io/tasting-notes/) appeared in a wine's aromas and flavors. No app code writes it; it came in through the descriptor typing box (most likely iOS's keyboard suggestion of a recently copied link). Fix: logic.js isJunkTok/cleanDescs; links and emails are refused when typed or added in the Lexicon, stripped on save, and loadRows repairs any saved note (marks it dirty so the clean version syncs to the Sheet), with a one-time notice. Descriptor inputs now have autocorrect off.

## v2.6 (Nov 16, 2026)
- Conclusions: only the quality rating (e.g. "Very Good") is bold and larger on its own line, card and PDF (v2.8). The BLIC terms follow as a normal sentence ("Balance, length and intensity.") ahead of the reasoning.
- Comments (appearance, nose, palate, quality and aging reasoning) flow into each section's written note in the same weight and color; no separate styling.

## v2.7 (Nov 16, 2026)
- Notebook default sort: Date & Wine #, descending (newest date first; within a day, highest wine number first). Older saved ascending choices are reset once (dv:2 marker); Reset in Filter returns to newest first.

## v2.9 (Nov 16, 2026)
- Staying current without swiping the app closed: a web app can't close itself on iOS, but it can reload. Update checks every 10 minutes and on return to the app; a found update reloads at the next pause (20 s without a tap or keystroke, no sheet, card or dialog open). After 4 hours open the app checks and refreshes itself the same way. The note in progress is kept as the on-device draft (not saved into the Notebook half-finished) and restored, along with the Taste/Notebook view; a toast confirms. Code: app2.js safeReload/freshCheck; build2.py swaps the ported controllerchange handler.
- Devices on 2.8 or older still need one close-and-reopen to reach 2.9; after that, updates arrive on their own.

## v2.10 (Nov 16, 2026)
- Aromas and Flavors: "Open the Lexicon" link became a "Pick from the Lexicon" pill button (book icon, burgundy outline). "Same as the nose" on Palate is a pill toggle button that fills burgundy with a check when on.

## v2.11 (Nov 16, 2026)
- Update checks are once a day (app2.js dailyCheck, last check stored in localStorage btn-upd-check; tested on open, on return to the app, and hourly while open, but only asks the server when 24 hours have passed). The 10-minute check and the 4-hour refresh are gone. A found update still loads at the next 20-second pause with the note kept. Note: iOS/Chrome also check on their own when the app is launched fresh.

## v2.12 (Nov 16, 2026)
- iPad (900px and wider): the side-by-side list + card is gone. The Notebook is one centered list (980px, search bar aligned); tapping a wine opens the card full screen with a sticky Done bar, prose and Structure side by side at up to 1100px. app2.js WIDEQ forced off; CSS in style.css v2.12 block.

## v2.13 (Nov 16, 2026)
- Bug: "Could not open your tasting notebook. Can't find variable: answerKey". Cause: a device still controlled by an early 2.0-era service worker (matches cached files ignoring ?v=) mixed a fresh app2.js with an old cached logic.js; the v2.3 self-heal only compared app.js, so it missed it. Fix: build2.py stamps every script with its build (window.__V), index.html checks all six; any stale script, or a ReferenceError at start-up, clears the caches, re-fetches every script with cache:'reload', and reloads (at most once a minute; shows "Updating Tasting Notes…" meanwhile). Tested upgrading from 2.0.2 with a partial cache and from 2.12.

## v2.14 (Nov 16, 2026)
- Taste stage "Identity" renamed "Wine Identity and Photo" (heading and stage index). The stage index now scrolls to keep the current stage's tab in view on phones.

## v2.15 (Nov 16, 2026)
- App opens on the Notebook. Exceptions: an unsaved note in progress opens on Tasting; ?view=taste; the view kept across an update reload. Tabs order Notebook / Tasting (Taste renamed Tasting). Empty notebook shows "Your notebook is empty" / "Click Tasting above to start a new tasting note" (Tasting is a link that switches views). Test scripts now load ?view=taste.

## v2.16 (Nov 16, 2026): full-sentence written note (card and PDF)
- One sentence per assessed term, SAT term capitalized: "The wine is Clear." "The color is Deep Ruby." "The nose is Clean." "The aromatic intensity is Medium (+)." "The wine is Developing." "The wine is Dry." "The acidity is …" "The tannins are Medium (+) and ripe, fine-grained." (tannin description joins when 4 words or fewer, else its own sentence) "The alcohol / body / flavor intensity / finish is …".
- Hazy or Unclean add ", which may indicate a fault."
- Descriptors grouped by Lexicon origin (WORDHOME .t): one group of primary → "The wine has aromas of …"; otherwise "primary aromas of …, and secondary aromas of …" (three groups take semicolons). Own words → "There are also notes of …". Ripeness words → "The fruit character is Ripe." Same for flavors; "Same as the nose" → "Palate confirms the aromas listed above, with additional flavors of …".
- Conclusions: bold rating alone; then "The wine shows balance, length and intensity." reasoning, "The wine is (not) suitable for further aging.", aging reasoning. Comments follow each section as written.
- Code: app2.js andList/term/descSentences/prose.

## v2.17 (Nov 16, 2026)
- Select mode: Share PDF is the highlighted (primary) button; Send to a Friend is a plain button before it.
- Card on iPad portrait (700px and wider) opens full screen like landscape, sized exactly to the screen (it was a centered panel nearly as wide as the screen). Single column below 900px.
- No page wider than the screen: html/body overflow-x clip; header tightened under 350px (the first-gen iPhone SE header was 35px too wide, which makes iOS zoom out); card footer buttons wrap.

## v2.18 (Nov 18, 2026): stability and overhead pass
- Service worker (now generated whole by build2.py): code cache per release (btn-vX); fonts, aroma photos, icons and jsPDF in btn-assets-<content hash>, kept across releases and only filled where missing. An update downloads about 12 files instead of 120.
- store.js shrinkImage decodes a label photo once (full 1600px, thumbnail drawn from it) and frees canvases.
- Draft saved to localStorage 300ms after typing pauses, plus on pagehide / app hidden; clearDraft cancels a pending write.
- spy() throttled with requestAnimationFrame; Notebook search debounced 120ms; .rw2 rows use content-visibility:auto.
- Google sign-in script preloads only when connected, during first-run setup, or when Settings opens.
- Card panel scroll resets for each wine; iPad Notebook list scrolls with the page (no inner scroller).
- ask(msg, yes, no, danger) gives a red confirm button: Delete, Clear, Remove photo, Discard changes, Disconnect.
- Phone selection bar: count, All Shown, Done on row one; Send to a Friend and Share PDF on row two.
- Removed: split-pane card code (WIDEQ, cardPane, .cur), norm(), colLetter(), .clearsel CSS, 3 italic font files.
- User-facing names: PDF heading "Tasting Notes", backup/CSV files "Tasting Notes…", privacy/credits headers. The Google Sheet, Drive folder and backup format id keep "Blind Tasting Notes" so existing data still matches.

## v2.19 (Nov 18, 2026): lost label photos (11/16 session)
- Cause (reproduced on 2.18): adding a photo is asynchronous (resize + IndexedDB, a few seconds for a camera photo). Tapping Save / Save & Next Wine before it finished saved the wine without hasPhoto, so it was never uploaded to Drive or linked in the Sheet (other devices never got it; Edit showed "Add photo"), and the late callback set hasPhoto on the next wine instead.
- Fix: app.js PHOTO_BUSY — Save waits ("Adding photo…") and the photo callback targets the wine it was added to; if that wine was already saved, API.appMarkPhoto(id) marks the stored note (orphan photo of an unsaved, discarded wine is removed).
- Repair: store.js loadRows reconciles flags with the photos actually on the device: photo present but unflagged → hasPhoto + photoFix (sync uploads it and writes the link, merging any newer Sheet edits first); flagged but missing → flag cleared so the Sheet copy is fetched again. Skipped if the photo list can't be read.
- Recovery depends on the photo files still being on the device where they were taken; the app repairs them the first time it opens there.

## v2.20 (Nov 18, 2026)
- Sync on open: the app does try on every open, but Google's access lasts about an hour and Safari only lets it be renewed from a tap. New: a gold "Google needs a tap before your notes can sync. [Sync now]" bar under the header whenever the sync state is signin (one tap signs in and syncs).
- Photo not restored by 2.19 (Stein Pinot Noir): the 2.19 repair only finds a photo stored under the wine's own id. A photo can also sit on the device under an id no wine has (interrupted/raced save, replaced wine), or live only on the other device, or never have been stored (the old double decode of a large camera photo could fail after the screen had moved on). New: photo box offers "Use a photo on this device (n)" when unattached photos exist; picking one moves it to this wine (re-uploaded on sync); "Delete the photos left over" clears them. A start-up toast says when unattached photos exist. Toasts stay up longer for longer messages.

## v2.21 (Nov 18, 2026)
- Label photo viewer: solid dark backdrop, a Done pill at top right (safe-area aware), "Tap Done or swipe down to close" hint, swipe down past 90px closes with the photo following the finger, tap outside the photo closes, Escape closes. The page underneath is locked (body.locked, touch-action none, touchmove prevented) and the image can't be dragged or long-pressed (the old viewer let iOS start an image drag / scroll the sheet below, which looked like a freeze).

## v2.22 (Nov 18, 2026)
- The score's label on the Notebook card and the PDF reads "Blind Tasting Guess" (was "Score"), so it isn't mistaken for a quality rating. Card label wraps to three short lines; PDF title column narrowed to make room.

## v2.23 (Nov 18, 2026)
- Always opens on the Notebook. The v2.15 exception (open on Tasting when an unsaved draft exists) is gone; that is what the iPhone hit (it had an unsaved note, possibly one left by the old photo race). The draft is still restored into Tasting, with a toast: "Your unsaved note for … is waiting in Tasting". The only other exception is an update reload, which keeps the view the person was on.

## v2.24 (Nov 18, 2026)
- Notebook detail page: header is photo + date/wine + name + identity line only (full width, less wrapping) and is sticky under the Done bar (--phh measured when the card opens). "Blind Tasting Guess  2/4" (or "Tasted open / Not scored") is a row at the end, above Edit / Share PDF / Delete. The PDF keeps the score at top right.

## v2.25 (Nov 18, 2026)
- Bug (another user, creating a new Sheet at install): "Failed to execute 'transaction' on 'IDBDatabase': The database connection is closing." store.js cached one IndexedDB connection forever; iOS closes it while the app is backgrounded (Google's sign-in window), and a failed open was also cached. Fix: db.onclose / onversionchange drop the connection; a transaction that hits a closed/lost connection (InvalidStateError, UnknownError) reopens and runs once more; failed or blocked opens aren't cached. Reproduced on 2.24 and verified fixed with the fake Google test.

## v2.26 (Nov 18, 2026)
- First-tap renewal: when the Sync state is signin, the first click on a button, link, tab, rating or Notebook row (capture phase, app2.js AUTOTAP) calls Sync.sync(true), which opens Google's window inside that tap; the tapped action still happens. Not triggered by text boxes, labels (photo picker), the viewer, dialogs or Sync now. One try per lapse; on failure the Sync now bar shows. Verified with the fake Google test (window opened with user activation; state went signin → synced).
- Steve was offered a small token helper (Cloudflare Worker + client secret, refresh token on device) to remove the Google window entirely; he chose the first-tap version.

## v2.27 (Nov 18, 2026): varied phrasing within a flight — REVERTED in v2.28 (Steve prefers the single plain WSET wording for every wine; don't reintroduce)
- app2.js VOICE: four phrasings for each sentence type (clarity, color, condition, aromatic intensity, development, descriptor lead, own words, fruit character, sweetness, acidity, tannin, alcohol, body, flavor intensity, finish, BLIC, aging). A wine's place among wines sharing its date + event (ordered by wine number) picks the voice: wine 1 = plain wording, 2-4 rotate, from wine 5 on the slots recombine ((i + round*slot) % 4) so neighbours differ. A wine alone on its date/event always uses the plain wording. SAT terms stay capitalized; "Palate confirms the aromas listed above" stays as Steve worded it. Applies to card and PDF.

## v2.29 (Nov 19, 2026): written note follows the WSET L4 Tasting Guidance (Issue 1.4, 2023)
Mapping of guidance → note (card and PDF, app2.js descParts / qualityReasons / agingReasons / prose):
- One SAT level per component, component always named ("The acidity is Medium (+)."); SAT terms capitalized.
- Clarity (0 marks) and Condition (0 marks) omitted unless Hazy / Unclean ("…which may indicate a fault").
- Appearance: "The color intensity is Medium and the color is Ruby." then other observations (taster's comment).
- Nose in SAT order: aroma intensity → aroma characteristics → development → comment.
- Aromas/flavors: specific descriptors introduced by their Lexicon cluster, grouped by type: "primary aromas of red fruit (red cherry), black fruit (…) and herbal (mint); secondary aromas of oak (vanilla, charred wood); and tertiary aromas of bottle age (earth, tobacco)". Only-primary → "aromas of …". "Simple" chosen → "simple aromas of …" (marks are given for noting simplicity). Ripe/Unripe/Dried/Cooked → "The fruit character is …". Own words → "There are also notes of …".
- Palate in SAT order: sweetness, acidity, tannins (+ nature), alcohol, body, flavor intensity, flavor characteristics, other observations (taster's palate comment: texture, pétillance), finish.
- "Same as the nose": "Palate confirms the aromas listed above: primary flavors of …" (flavors written out — marks go to named flavors; Steve's phrase kept).
- Quality is its own section: bold level, then reasons built from the note for each ticked BLIC reason (balance names the actual components and levels, sweetness vs acidity for sweet wines, integrated alcohol when High; intensity; length; complexity with example descriptors per type), then the taster's reasoning.
- Bottle aging is its own section in SAT wording ("suitable / not suitable for bottle aging"); taster's reason if written, otherwise reasons from the note (concentration and structure + tertiary development; or Fully Developed will keep not improve; or lacks concentration / simple fruit will fade).

## v2.30 (Nov 20, 2026): Professional reviews — automatic review finder REMOVED in v2.31 (Steve chose links only)
- Wine page (side column after Guess and actual): locked until the producer is filled in. Then search links (Wine-Searcher, Decanter and James Suckling via Google site: search, CellarTracker, Vivino, web). With the review finder set up: cards with critic, score, Gemini's one-line summary, vintage (other vintages flagged red) and source link; "AI summaries of public pages" note; Search again.
- Review finder = Google Apps Script in the owner's account (reviews/Code.gs, also claude/blind_tasting/ReviewsFinder.gs): POST {wine, vintage, grape, region, country} → Gemini (MODEL default gemini-2.5-flash) with google_search tool → JSON list; a review is kept only if its site matches a page in the grounding metadata (redirect links resolved to real URLs); 6-hour cache; MAX_PER_DAY 150; GEMINI_KEY in Script Properties; deploy as Web app, Execute as Me, Anyone. GET = health check.
- App: Settings › Professional Reviews (link stored in localStorage btn-reviews-url, Save and Test). Search runs once when a revealed wine is saved or opened; stored in the new Sheet column "Professional Reviews" as text: "Searched <date> for: <query>" then "Critic | score | vintage | summary | link" lines; re-searched when producer or vintage change. PDF adds a Professional reviews section. Clear selections clears it. Guide: reviews-setup.html. Privacy page updated.
- Nov 20: gemini-2.5-flash was retired (error named gemini-3.8-flash). Script default is now gemini-3.8-flash; when Google's error names a replacement model, the script switches to it and saves it in MODEL. Steve's quick fix: Script property MODEL = gemini-3.8-flash. Grounding for Gemini 3+: 5,000 free search requests a month shared across models (per Google's docs, Nov 2026).
- Free-tier background: Google Custom Search JSON API is closed to new customers and ends Jan 1, 2027; Brave dropped its free tier; Gemini's free tier includes Google Search grounding (limits can change).

## v2.31 (Nov 20, 2026)
- Gemini review finder dropped: Google's free plan no longer includes Search grounding for current models (gemini-2.5-flash retired; 3.8 Flash grounding needs billing), and Steve found the setup cumbersome. Removed: Settings section, auto search, Sheet column/QS entry, PDF section, reviews-setup.html, reviews/Code.gs, privacy paragraph. (ReviewsFinder.gs stays in the project only as history.)
- Wine page "Professional reviews" = two links once the producer is filled in: Wine-Searcher (critics' scores aggregated) and Google "<wine> <vintage> wine review" (Decanter, Suckling and more). Apostrophes stripped from the search text. Locked before the reveal.
- Showing Google's result previews inline isn't possible without a search API (closed/paid) or scraping Google (blocked, against terms).

## v2.32 (Nov 20, 2026): automatic approximate retail price
- Source: Tavily Search API in keyless mode (header X-Tavily-Access-Mode: keyless, no account or key; rate-limited, numbers unpublished). Verified it answers browser calls from the app's origin (CORS OK) using the built-in browser on Steve's computer.
- When a revealed wine (producer filled in) is saved or opened: POST api.tavily.com/search {query: "<producer> <vintage> price 750ml", max_results 10, search_depth basic}. app2.js prPick reads the results: skips social/directory/video sites and list pages; requires the wine's distinctive words (grape names don't count); prefers pages with the vintage; skips magnums/half bottles/cases; uses Wine-Searcher's "Avg Price" when shown; otherwise first price after the wine's name on each retailer page, then the median (lower third when prices spread more than 1.8x).
- Live trial (11 wines): Jamet Côte-Rôtie 2019 $281 (Wine-Searcher avg), Ridge Monte Bello 2019 $267, Musar 2016 $71, Kim Crawford SB 2024 $17, Bollinger Special Cuvée $80, Stein Pinot Noir $34, Pépière Briords 2022 $33, Cloudy Bay 2024 $35, Penfolds Bin 389 2021 ~$70; Presqu'ile Quintessence 2021 and Dr. Loosen Erdener Treppchen Auslese 2020: none found (better than a wrong price).
- Stored as price (number text) + priceSrc ("auto:<url>" | "none:<query>" | "" = typed by taster). Sheet columns "Approx. Retail Price" and "Price Source". A typed price is never replaced. Shown in the wine header ("Approx. retail $281  wine-searcher.com ›" or "your price"), in Tasting (Wine Identity: Approx. retail price field), and the PDF identity line. Clear selections clears it. Privacy page updated.

## v2.33 (Nov 20, 2026)
- Approx. price row in the Wine Identity grid (Guess/Actual) on the Notebook detail page; also in the PDF identity line.
- Professional reviews found automatically via Tavily keyless search (same as prices): critic score + ~30-word excerpt from critic sites (Decanter, James Suckling, Wine Spectator, Vinous, Jancis Robinson, Wine Advocate, etc.), score-only when quoted by retailers. Up to 5, vintage-preferred. Saved to the Sheet (reviews column), shown on the wine page and in the PDF. Search again link.

## v2.34 (Nov 20, 2026)
- Bug: reviews appeared but the price didn't. Causes: the price and review searches fired at the same moment (keyless Tavily can refuse the second; the failure was silent), and the Wine Identity price row only existed when a price was already stored and wasn't repainted when one arrived.
- Fix: app2.js tavily() runs searches one at a time (400 ms apart) and retries once after a busy/server error. The "Approx. price" row always shows once the producer is filled in: the price, "Searching…", or "Not found · Search again"; it updates live while the page is open.

## v2.35 (Nov 20, 2026): wider review net
- Sources: about 40 critic sites (added Wine & Spirits, The Wine Independent, Owen Bargreen, WineAlign, The Real Review, Jasper Morris, Burghound, Jamie Goode, Gismondi, Kerin O'Keefe, Doctor Wine, Vinum, Guía Peñín, RVF, Bettane+Desseauve, Gilbert & Gaillard, Raymond Chan, Bob Campbell, Tyson Stelzer and more) and 29 shops/aggregators that print critics' scores (wine.com, K&L, Total Wine, Wine Library, Wally's, Astor, Zachys, BBR, Wine Society, Vivino, Wine-Searcher, LCBO, SAQ, CellarTracker…). More critic names map to their publication (Neal Martin → Vinous, William Kelley → Wine Advocate, Lisa Perrotti-Brown → The Wine Independent…). Shop shorthand read: WS 93, 94 JS, RP 96+, JD, VM, AG, W&S, BH, DEC, TA, JH, LPB, OB.
- Searches per wine (Tavily include_domains): 1) critics + shops together; 2) open web only if fewer than 3 found; 3) other vintages only if none for this vintage. Earlier empty results are re-searched once (stamp "(wide)" in the stored text). Excerpts skip the wine's own heading line.
- Found live: keyless Tavily has a DAILY cap per network (429 daily_cap_reached, retry_after_seconds). Likely the main reason many wines showed nothing. Now: the app pauses searches until the reset (localStorage btn-tv-pause) and says so on the wine page (reviews and price), instead of "No reviews found". A free Tavily key (1,000 searches/month) would lift it; not added (Steve wanted no setup).
- include_domains with keyless mode not yet verified live (cap was reached during testing); if refused (400/422) the app falls back to a plain search.

## v2.36 (Nov 20, 2026)
- PDF: Professional reviews moved from the left (written note) column to the right column, under Structure and Guess and actual: small caps heading, critic bold with score right-aligned in gold, quoted excerpt, source line ("via shop" for scores quoted by shops; other vintages flagged red). app2.js reviewsPdf (reviewsProse removed).

## v2.37 (Nov 20, 2026)
- Steve hit the keyless daily cap while browsing the Notebook (my live tests from his browser also counted). Added Settings › Prices & Reviews: paste a Tavily key (tvly-…), Save and Test (401/403 → not accepted, nothing saved), Remove Key. Stored per device in localStorage btn-tavily-key (not synced, not in the Sheet); field shows it masked. With a key: Authorization: Bearer, no keyless header, no daily pause. Privacy page updated. Free Tavily plan: 1,000 credits/month.

## v2.38 (Nov 21, 2026)
- PDF: "Approx. price" row added under Vintage in Guess and actual (Actual column), matching the wine page; the identity line keeps "Approx. retail $X" too.

## v2.39 (Nov 21, 2026)
- Reviews: at most three shown (wine page and PDF), in Steve's order: James Suckling, Jeb Dunnuck, Jancis Robinson, Wine Spectator, Decanter, Vinous, Wine Enthusiast, then others (quoted first, then by score). app2.js RV_ORDER/rvTop. Up to five still stored.

## v2.40 (Nov 21, 2026): design pass (all 19 suggestions)
- Tasting: Quality rail labels "Very Good" (two lines, broken between words on six-point rails) and "Outstanding" (no hyphen). Stage tab "Identity" (stage heading keeps "Wine Identity and Photo"). Identity stage: Guess/Actual grid, then "Blind Tasting Guess" score row (renamed from Score), then a "The reveal" subheading over producer, price, photo. Guess fields show a green check / red cross icon live. Photo is a pill button with camera icon ("Add label photo" / "Replace photo"). Add-comment links, Change, photo links: 44 pt tap areas.
- Wine page: identity line in whole parts; separators drop at line starts (flex wrap, clipped dots). Price only in the Guess and actual grid with its source link (header price removed). Blind Tasting Guess sits right under Guess and actual; Professional reviews close the page. Score-only reviews are slim one-line rows. One quiet line: "More reviews: Wine-Searcher · Google · Search again". Empty state: "The critics haven't weighed in on this one yet." Price and reviews fade in when they arrive.
- PDF: review scores in Archivo bold gold; when reviews would run more than 12 pt past the written note, excerpts drop to 6 pt and two lines.
- Save moment (app2.js saveMoment, once per wine, localStorage btn-moment): after saving a revealed blind wine, a card fills the four answer dots one by one, then "N of 4" in gold (4 of 4 gets a gold glint). Save & Next: small card, auto-closes, "Now Wine N". Save: modal with Flight summary (if 2+ wines) and Done. Reduced-motion respected.
- Flight summary (flightSummary): from the save moment or "Summary ›" on any Notebook date/event header with 2+ wines. Wines, blind score total, best call, top critic score; list of wines (tap opens the wine); Share PDF.
- Notebook: "Synced N min ago" (or Syncing… / Sync paused / Not synced) at the end of the line under search.

## v2.41 (Nov 21, 2026)
- Half point: naming one grape of a blend earns ½ (Syrah vs "Grenache, Syrah, Mourvèdre" or GSM). logic.js grapeSet (splits on , / & + ; and, spaced dash; GSM/SGM expand; synonyms; ignores blend/cuvée/dominant) and answerPoints: same answer or same set of grapes = 1, any shared grape = ½ (either direction), else 0. Grape only; country/region/vintage stay all-or-nothing. hits are true / 0.5 / false; score can be 2.5, shown "2½" (fmtScore) in list, wine page, Tasting, moment, summary, PDF. Half marks: Tasting field gold with ½ icon, wine page "½" in gold (class hf; .h is the column heading class), half-green dot, PDF gold ½. Score is computed on load, so every existing wine is re-scored automatically (the Sheet has no score column).
- Medium Plus / Medium Minus: logic.js L lists use the new words; canon() reads legacy "Medium(+)", "Medium (+)", "Med +" etc. (legacyMed). store.js loadRows rewrites stored notes once and marks them dirty, so the Sheet gets the new words on the next sync (each device migrates its own copy). Rails show the two words on two lines. Written notes: "The acidity is Medium Plus."
- PDF: long answers step down in size; a long actual answer (a blend) wraps to two lines.

## v2.42 (Nov 21, 2026)
- Nose › Development is a rail like the other ordinal scales (Youthful · Developing · Fully Developed), was chips. Same three values as before (Steve's L4 list; no Tired/Past its best).

## v2.43 (Nov 21, 2026)
- Steve's first real test (Tilia Chardonnay 2025, open, Amaru Bucktown): both "reviews" were junk — a Wine Spectator ratings table row ("Tilia 2007 83 $9 Chardonnay Mendoza…") and Gismondi's A–Z winery index. Fixes (app2.js): critic pages must have the wine's distinctive word (prKey) in the title or address and must not be list pages (RV_LISTPAGE url patterns: wineries/producers/search/tag/category/lists/a-z/index/page N, wine-ratings/<topic>, ?page/?s/?q; RV_LISTTITLE: wineries, producers, A–Z, index, Ratings:, best, top N, under $, N wines, buying guide, search results, archive). Excerpts must read like a tasting note (rvProse: 8+ words, under 12% numbers/prices, not a comma list of names, has tasting vocabulary) or are dropped; a critic page with no score and no real excerpt is skipped. Shop pages that are lists are skipped. Stored items are filtered the same way when shown (rvGood), and every wine is re-searched once under the new rules (stamp "(v3)").
- His screenshot showed the wine page drifted right on iPhone (Done/Delete clipped); not reproducible in Chromium at 320–430 px. Guard: card panel overflow-x hidden, overscroll-behavior-x none; price source and review text may wrap anywhere.

## v2.44 (Nov 21, 2026)
- Fallback ratings, only when no professional review is found: Wine-Searcher critics' average ("Critics Score NN / 100") and Vivino community rating ("3.6 ★ · 2,140 ratings"). Read from Vivino/Wine-Searcher pages already in the results, else one extra search ("<wine> <vintage> rating", include_domains vivino.com + wine-searcher.com). Page must name the wine; list pages skipped; vintage preferred, other vintages flagged. Stored as items with critic "Wine-Searcher critics" / "Vivino community" (RV_AGG); never counted as professional reviews, never in the three-review list or the flight summary's top critic score. Wine page: dashed rows under "The critics haven't weighed in on this one yet." PDF: section titled RATINGS. Wines with no professional reviews are re-searched once (stamp v4).
- Wine-Searcher's roles: price source (Avg Price), a page that can quote critics' scores ("via wine-searcher.com"), the More reviews link, and now the critics' average fallback. Vivino: quoted critics' scores and the community fallback; its star average is never shown as a review.

## v2.45 (Nov 22, 2026)
- Tilia Chardonnay showed no Vivino rating. Vivino's page (/en/tilia-chardonnay/w/87732, no year in the address) puts the wine's rating only at the top of the page text: "3.5 / 4789 ratings" (the 2025 vintage has "Not enough ratings yet"; the winery footer reads "3.5 42,494 total ratings"). Tavily's search snippet is a chunk matched to the query (the wine description), so the rating never reached the app. Fix: the ratings search asks for include_raw_content and reads the first 5,000 characters of page text; searches by wine name without the vintage (Vivino's page covers every vintage); tighter rating patterns (rating then count, or count then average; ignores "total ratings" and "count ratings"); count shown with commas; no year → "all vintages". Wines with no professional reviews re-checked once (stamp v5). Could not test live: the keyless allowance on Steve's network was used up; tested with Vivino's actual page text.

## v2.46 (Nov 22, 2026)
- Structure dashboard (wine page and PDF): white wines leave out the Tannin row unless a tannin level was entered (app2.js profRows). Rosé and red always show it.

## v2.47 (Nov 22, 2026)
- Tilia still had no Vivino rating after v2.45. Not testable live (sandbox can't reach Tavily; keyless allowance on Steve's network used up). Likely causes covered: the search result may not carry Vivino's page text (raw_content empty), or the Vivino page wasn't among the results, or a different Tilia wine's page (Malbec) matched. Fixes: Vivino pages must contain every word of the wine's name incl. grape (rvNameOk); if no rating yet, find the wine's Vivino page (/w/<id>), searching "<name> vivino" if needed, then read it with Tavily Extract (tavily('', {urls:[u]}) → POST /extract) and parse it. Page text read up to 20,000 characters. Troubleshooting: when no Vivino rating is found, the stored text gets a line "Note: no Vivino page for this wine was found" or "Note: Vivino page found (<url>) but its rating could not be read" (ignored by the app; visible in the Sheet's Professional Reviews cell). Wines with no professional reviews re-checked once (stamp v6).

## v2.48 (Nov 22, 2026)
- iPad: scrolling the wine page or Settings sometimes froze while the Notebook text moved behind it. Cause: body.locked was only overflow:hidden, which iOS Safari doesn't honor for touch scrolling, the sheets had no overscroll containment, and Settings (ported openSettings) never set body.locked. Fix (app.js): a MutationObserver watches every overlay (.sheet/.lx/.welcome/.lightbox .show) and pins the page while any is open (body position fixed at -scrollY, restored exactly on close); drags on a dimmed backdrop are ignored; CSS .sheet .panel / .card-sheet .panel overscroll-behavior: contain.

## v2.49 (Nov 22, 2026)
- Steve wants the Vivino community rating (and Wine-Searcher critics' average) whenever a wine has fewer than three critic reviews, not only none (example: Juggernaut Pinot Noir). Search, storage, wine page and PDF now use < 3 pro reviews as the trigger. Wine page: rating rows under the review cards. PDF: PROFESSIONAL REVIEWS then a RATINGS subheading. Wines with fewer than three reviews re-checked once (stamp v7).

## v2.50 (Nov 22, 2026)
- Juggernaut Pinot Noir: app showed Wine Enthusiast 80, the WE page says 88. Cause: WE pages never write "NN points" for the wine itself (it's "Rating" then the number in the data block) but do carry a scale note "receving a rating below 80 points are not reviewed" and a Top Rated list "94Points Girlan…"; the old pattern took the first "80 points". (Also: my v2.49 message mentioned a James Suckling 91 for Juggernaut — that was test data, said plainly to Steve; no JS review of it was found.)
- rvScore rewritten: labelled "Rating/Score/Rated NN" first; bare "NN points" skipped after below/under/above/least/scale/range/between/from/of, in ranges (80-100, or higher), and in no-space "NNPoints" list entries. Wine Enthusiast/winemag pages: labelled rating only. Critic pages that match the wine but give no score in the snippet are read with Tavily Extract (one call, up to five pages). Excerpts skip site boilerplate (deemed unacceptable, not reviewed, rating below, our scores/scale, tasted blind, tasting policy, paywall, members only). Wines whose stored scores came from critics' pages re-checked once (stamp v8).

## v2.51 (Nov 22, 2026): reviews verified with live searches
- Steve required live testing (no invented sample results). He provided a separate Tavily key for Claude's testing (used only in browser scripts on his computer, never stored in the app or files). Method: a temporary copy of the build at /tasting-notes/test/ (removed after), run in the built-in browser with a fetch wrapper adding the test key; real wines saved, stored results read back.
- Live findings and fixes: (1) Wine Enthusiast pages can't be read by Tavily Extract ("Failed to fetch url") and the search passage varies by wording; only some passages carry "Rating 88". Fix: when a critic page about the wine has no score, ask again with the page's own title + "Rating Price Winery", then "aromas palate rating price", then "review rating", stopping when found; passages from repeat searches are merged (separate sentences). (2) A page whose first passage is boilerplate was dropped before those retries; now kept as a bare candidate. (3) The combined critics+shops search let store pages crowd out WE; critics' sites are searched on their own again, then shops, then the open web. (4) Rapid searches hit Tavily's per-minute limit (429) and the rest of a wine's searches were skipped; searches now 750 ms apart, 429 retried after 6 s then 20 s. (5) Wrong wines: Ridge Monte Bello Chardonnay (Wine Spectator) for the Cabernet; Slovenian Tilia Estate Chardonnay Vivino page for Tilia Chardonnay. rvNameOk now rejects pages naming another grape, and Vivino pages whose own name adds words. (6) Vivino: Tavily's page text gives "Available prices for a 4.1 Californian …" (no ratings count); read as the wine's average. Tilia's Vivino page text in Tavily is a stub with no rating (can't be fixed from the app). (7) Wine-Searcher: titles all start "Best local price for…" (were rejected as list pages); critics' average read from "87 / 100 39 Critic Reviews". (8) Prices: a blog post ($17) was accepted; only shop pages count now; a second wording if the first finds nothing.
- Excerpt cleanup: WE score key ("Classic The Pinnacle of quality…") and repeated sentences dropped.
- Final live run (round 9): Juggernaut PN 2022 WE 88 (matches WE), Wine-Searcher critics 85 (9 reviews), Vivino 4.1; Juggernaut PN 2021 WE 87 (matches WE), Vivino 4.1/3.9; Ridge Monte Bello 2019 James Suckling 99 and Vinous 98 (via wineaccess.com), WE 96, price $267; Tilia Chardonnay 2025 WE note on the 2014 vintage (flagged), price $15. Presqu'ile Quintessence PN 2021: no critic coverage found. Results vary somewhat between runs (Tavily passages/results differ per call).
- Re-check stamp v10.

## v2.52 (Nov 22, 2026)
- Correction: the "Presqu'ile Quintessence Pinot Noir 2021" in v2.51's live run came from Claude's earlier sample data, not Steve's Notebook. Steve's wine is entered as "Chateau Presquie Quintessence" (the estate publishes as Château Pesquié, Ventoux). The search engine finds Pesquié pages for "Presquie", but the app's name check rejected them (presquie ≠ pesquie).
- Fix: lev1/hasWord — a word of 7+ letters matches a page word that differs by one letter added, dropped or changed; used in rvNameOk, rvPick, rvAggPick and prPick (and Vivino's extra-word check).
- Live run (Steve's spelling): 2022 → James Suckling 90, Jeb Dunnuck 94, Wine Spectator 90, Wine Enthusiast 93, Wine Advocate 94 (via wine.com), price $29 (Wine-Searcher); 2019 → WE note, Wine-Searcher critics 91 (7 reviews), price $27.

## v2.53 (Nov 22, 2026): half point for a close region
- Rules Steve approved: exact or synonym = 1; same sub-region = ½ (Cornas vs Crozes-Hermitage, Pauillac vs Margaux, Gevrey vs Vosne, Oakville vs Rutherford, Barolo vs Barbaresco, Condrieu vs Côte-Rôtie); naming the sub-region itself = ½ ("Northern Rhône" for Cornas, "Napa" for Oakville, "Mosel" for Piesport); same broad region only = 0 (Cornas vs Châteauneuf, Pauillac vs Pomerol, Meursault vs Gevrey); a region not on the map = exact match only.
- logic.js REGION_TREE: ~94 sub-regions, ~1,000 names incl. aliases ("Country|Region|Sub-region (aliases): appellation (aliases); …"), covering France (Bordeaux banks/Entre-Deux-Mers, Burgundy Chablis/Nuits/Beaune/Chalonnaise/Mâconnais, Beaujolais crus, N/S Rhône, Loire 4, Champagne, Languedoc, Roussillon, Provence, SW, Jura), Italy, Spain, Portugal, Germany, Austria, USA (Napa, Sonoma, Mendocino, Santa Barbara, Central Coast, Sierra/Lodi, Willamette, S Oregon, Columbia Valley, Finger Lakes), Australia (by zone), NZ, South Africa, Argentina, Chile. Built from Claude's knowledge of the WSET groupings (not yet cross-checked line by line against the D3 textbooks).
- regionKey (St/Ste → Saint/Sainte, answerKey synonyms), regionNode (exact, then ±'valley'/'district', then one-letter spelling difference for 7+ letters). answerPoints(g, a, kind) with kind 'grape' | 'region'. Half marks reuse the grape styling (gold ½). Scores are computed on load, so every wine is re-scored.
- Example (Domaine Vincent Paris, Cornas, guessed Crozes Hermitage): 2½ of 4.

## v2.54 (Nov 22, 2026): region map audited against D3
- Source: D3: Wines of the World (Aug 2026, Issue 1.7), all three PDF parts in the project (text extracted, ~1.4M chars). Every map name checked against the text (accent/punctuation-insensitive); each chapter scanned for appellations/sub-regions/districts not on the map (suffix-tagged AOC/DOC/DOCG/DO/DOCa/DOQ/AVA/PDO/IGP/VR/VT and capitalized names in appellation sentences); short names whose only hits were ordinary words or producers removed (Brand, Peel, Zonda, Lima, Mainz, Worms; Kumeu → West Auckland).
- Result: 1,007 places in 130 sub-regions, rows in D3 chapter order with D3 section refs; 233 added from D3 (e.g. Bordeaux regional AOCs, Burgundy regional/Hautes Côtes, Alsace grand crus named in D3, Muscadet crus communaux, Cabardès, Malepère, Saint-Chinian Berlou/Roquebrun, Germany's Saale-Unstrut/Sachsen/Baden Bereiche, Wien, Tokaj, Greece, Italian DOCs (Lago di Caldaro, Santa Maddalena, Valpantena, Delle Venezie, Pomino, Rosso Piceno, Offida, Castelli Romani, Cesanese del Piglio, Campi Flegrei, Vesuvio, Vulture…), Navarra subzones, Rías Baixas subzones, Portugal DOCs/VRs, New York, Canada, California Central Valley/North Coast/Mendocino AVAs, Chile Costa/Entre Cordilleras/Andes, SA wards/districts, Australian zones and regions, NZ North Island/Nelson/Waitaki, China provinces); 106 regrouped to follow D3 sections (Spain, Portugal, Italy's central/southern regions, Beaujolais, Germany, Sierra Foothills vs Central Valley, Riverina into South Eastern Australia); 194 old names not in D3 text kept (often D4/D5 or map-only: Prosecco, Cava, Franciacorta, Port…); Champagne flagged as D4.
- Scoring effect: groups follow D3 sections, e.g. Dão vs Bairrada and Rioja vs Ribera del Duero now 0; Ribera del Duero vs Bierzo ½. Map file: /home/claude/regions_final_d3.txt (session); app copy in logic.js REGION_TREE (chapter prefix dropped).
- Deliverable: Tasting_Notes_Region_Map_D3.xlsx (Region Map with D3 ref, section, Named in D3 text?, Audit change; Sub-regions; By Country; Audit Summary; Scoring Rules).

## Source
- lexicon.js (LEXFAM, WSET_LISTS), app.js (Taste, folding, Change sheet, Lexicon), app2.js (Notebook, swipe, delete, card, prose, PDF, start-up). index.html built from shell.html + style.css + settings/welcome/modal markup and JS ported from 1.10 by build2.py (session-local; the repo is the backup). logic.js has synonym matching (answerKey/sameAnswer); store.js has appDelete; google.js deletes Sheet rows for tombstoned wines.
- Works the same on Android (Chrome) and iPhone/iPad: one web app at one link; installed Home Screen copies update themselves.
