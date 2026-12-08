# Debating student path: audit, 8 Dec 2026

Read-only walk of what a debating student reaches, on the demo dataset, headless Chromium at 1366x657, signed in with personal codes (`/s/<code>` and the `/join` form). Not tested: a live class debate and the team view (the demo has no debate run with students on a side), the Impromptu and Rebuttal timers beyond reading the page, and anything with a real teacher comment. One sitting of about 30 minutes; findings marked "seen" were observed, the rest are read from code.

## Summary

The pieces are good and fairly complete: a template speech with a prompt per box, a coach with live counts, fillers and "reads like Year N", autosave, cue cards (dot points or full, print, rehearse from the cards), cases with arguments and rebuttals, and practice modes. The weak points are around the edges of writing:

1. Text typed and then left within 30 seconds was lost in my test (seen). Autosave only runs every 30 s.
2. For a debating student the front page is a Model UN page. Debating is the last card, below the fold, and "Prep & practise" is the only signpost.
3. The coach counts and flags, but never says what to do next, and it sits beside the box rather than in view at laptop height.
4. A debate case's speech box starts blank and shows none of the case's arguments next to it.
5. There's no way back to an earlier version, and feedback is teacher-only.

Click count from sign-in to typing the first word of a speech: My page, Prep & practise, pick a structure and press Start (3 clicks). Good, but it relies on the student knowing to open "Prep & practise" (see item 2).

## Ranked improvements

### 1. Unsaved text is lost if the student leaves quickly (broken, seen) — M

Seen: typed 43 characters into a speech box, then navigated to the same page straight away: the box came back empty. With Playwright `fill` and a reload after 4 s: also empty. After waiting 33 s the status read "Saved automatically at 15:58." and the text survived a reload; the Save button also works. The status line is blank until the first autosave, so the student can't tell whether anything is saved.
Why it matters: club time is short and laptops are shared; a closed lid or a click on a nav link in the first half minute loses writing. This is the one thing that makes a student stop trusting the tool.
Change: save on a short debounce after typing stops (about 3 s, only if dirty), not only every 30 s; show "Saved / Saving / Not saved yet" at all times next to the box; make the leave path reliable (`pagehide` with `fetch(..., {keepalive: true})` or `navigator.sendBeacon` with the CSRF token in the body) and check it in `tests/ui` with a real navigation, not just a reload. I could not tell whether the leave path fails in real use or only under Playwright's immediate `goto`; test on the laptop before trusting either result.
Files: `app/static/js/app.js` (the `autosave` block near line 256), `app/modules/debating/templates/debating/prep_speech.html`, `prep_case.html`, `prep_routes.py` (already answers 204).

### 2. A debating student's front page is a Model UN page — S/M

Seen: `/me` opens with the big "The Session" banner, then "Your class work: Year 9 Model UN" (delegations, resolutions, tasks), then "More practice" (Quick vote, Practice committee, Classic Whip Count), and only then "Debating" with a single link "Prep and practise" and a pathway list of 14 milestones. A student who only does debating has to scroll past all of it. The top nav does have "Prep & practise", so it is findable, but nothing says "write a speech" on the first screen.
Why it matters: the owner says speech writing is the most useful thing for debaters; it should be one click from the front page.
Change: put "Carry on writing: <title> (last saved ...)" and "Write a speech" at the top of `/me` for any student who has a speech or case, or is in a debating group; collapse the Model UN blocks when the student has no delegation. Keep the Session banner but smaller below the student's own work. Optionally let the group (or a student setting) choose which club is shown first.
Files: `app/modules/people/templates/` (the `/me` page), `app/modules/debating/templates/debating/_me.html`, `app/modules/people/student_routes.py`.

### 3. The coach stays quiet about what to do and sits below the fold at laptop height — M

Seen on 1366x657: on the speech page the coach panel starts at the bottom of the screen; only the header and the time ring show next to the first box. The numbers (words, sentences, words a sentence, reads like) are below. Flagging worked: "obviously", "I think", "maybe", "basically" were listed as fillers, with the line "Cut most of them and your point sounds surer", which is useful. But a dedicated "Check" tab item, "Techniques 3/12", "Minutes" and so on leave the student to work out what matters. It did not flag "Everyone knows that" (an unsupported claim), the vague "kids are always tired", or that the hook box held the whole speech's argument.
Why it matters: this is the nearest thing to feedback a student gets while writing, and it is where a first draft improves.
Change: (a) make the coach panel sticky in the viewport and compact by default (time, words, one "next step" line); (b) add a single plain "Next step" line from the existing counts, for example "Your hook is 38 words; aim for under 25", "Your position box is empty", "No evidence in 'First reason': add a source or number", "Three fillers: cut them"; (c) add a few more patterns that fit debating (absolute claims "everyone knows / always / never", missing "because", no signpost "firstly / my second point", no example marker "for example"). All must keep the same wording in Python `re` and JS `RegExp` (`tests/api/test_coach.py`) and keep the "estimate, can be wrong" notes. Never rewrite the student's text (rule from D-100).
Files: `app/web/coach.py`, `app/modules/*/templates/_coach.html` (the `coach_layout` macro), `app/static/js` coach script, `app/static/css/app.css`.

### 4. A case's speech starts blank, away from the arguments it should use — M

Seen: the case page is one long page: team line, arguments, rebuttals (collapsed), then "4. Your speech" as an empty box. The arguments and rebuttals are far above it, so the student scrolls up and down, or retypes. The cue-card note says that until the speech is written, cards are made from arguments and rebuttals, which is a good fallback, but the speech itself has no helper.
Why it matters: the step from "I have claims" to "I have a speech" is where students stall.
Change: next to the speech box, show a read-only checklist of the student's own claims and rebuttals ("Your claim 1: ...", ticked once a similar phrase appears in the speech), plus a button "Start the speech from my case" that fills the speech box with the student's own claim, reasoning, example and impact text in order, one paragraph per argument, for the student to rewrite. This is the student's own words, not generated (consistent with "never write student work"). Also give the case page a short jump menu (1 Set up, 2 Arguments, 3 Rebuttals, 4 Speech).
Files: `app/modules/debating/templates/debating/prep_case.html`, `prep.py`, `prep_routes.py`.

### 5. Dot-point cue cards cut the meaning, not the filler — S/M

Seen: "Convince you that homework should be banned" lost "Today I want to" (fine), but "Everyone knows that, obviously, kids are always tired" kept the filler, "Maybe it is basically bad" kept hedges, and "According to research from 2019, students who sleep more ..." ended with an ellipsis just where the point is. Also "I think that maybe it is basically bad" became a capitalised "Maybe it is basically bad".
Why it matters: dot points are what a student holds while speaking; the hook's evidence is exactly what they must not lose.
Change: when cutting a sentence to dot-point length, keep the end (the claim) as well as the start, or break on a comma; drop fillers that the coach already lists (`app/web/coach.py`'s filler list) when making dots; keep numbers and years. Let the student see "cut" words by showing the full sentence on hover or in the edit box (they can already edit cards).
Files: `app/modules/debating/cuecards.py` (`build`, `fit_for_print`), `tests/` for cue cards.

### 6. Empty-state and orientation on Prep & practise — S

Seen: the page has four blocks side by side; "Start a debate case" holds a drop-down of about 140 motions in one list, with "Type my own (below)" first. Year-level grouping exists in the code (`levels`) but the options appear as a flat list in the screenshot text, with no headings I could see. After a speech exists, the "Carry on where you left off" card is good.
Change: group the motions under Junior / Middle / Senior headings (`<optgroup>`), put the student's year level's group first (`student.year_level` is already stored), and show 3 suggested motions as buttons. Move "Write a speech" before "Start a debate case" for students with no speech yet.
Files: `app/modules/debating/templates/debating/prep_home.html`, `prep_routes.py`.

### 7. No version history, no self-check against a checklist — M

Seen: nothing on the speech page offers an earlier draft, and the only feedback beyond the coach is "Your teacher: <comment>" (`prep_speech.html` line 8), which needs the teacher to come back. Practice results are scored by the student ("Score yourself honestly").
Change: keep the last N saves of each speech (the Writer already logs changes; the change log could back "Restore an earlier version"), and add a short self-review box under the speech ("Did I hook in the first 20 seconds? Is each reason backed by an example? Did I answer the other side?") whose answers are stored with the speech and shown to the teacher. Keep AI out of it.
Files: `app/modules/debating/prep.py`, `prep_speech.html`, a new migration for `prep_speech_review` (new numbered file; don't edit applied ones).

### 8. Rehearse and "save it as a practice speech" — S

Seen: the speech Rehearse page says "When you're done, save it as a practice speech to score yourself", but the page shows only the card, timer, Back and Next part. I did not see where the save happens at the end (not exercised: I didn't run the timer through). The Practice page lists "0 practice speeches" and "Your first one counts toward the First speech milestone", so students can finish a rehearsal and not have it count.
Change: at the last card, show the final time against the target and one button "Save this practice" (with a one-line self-score), and link it to the pathway milestone. Verify the current ending before changing.
Files: `app/modules/debating/templates/debating/prep_rehearse.html`, `cards_rehearse.html`, `app/static/js/speaking.js`, `routes.py` (`/me/practice`).

### 9. Smaller things seen

- Times mix zones: the "Carry on" card says "last saved 2026-12-08 04:57" (the `when` filter, UTC) while the autosave status said "15:58" (browser local time). Use one (local, Melbourne) — S, `app/web` `when` filter.
- After typing a code on `/join`, the address bar still reads `/join` although the page is "Hi Yuki" (boosted form post). Pressing Enter in the field in my first run did not sign in; the button did (second run, with typed keys). Retest by hand — S.
- "Write it your way" (paste a finished speech) is a good entry for students who already have a draft; give it a line on the front page ("Already have a speech? Paste it").
- Cue-card print: "2 cards, four to an A4 page (landscape)" renders fine as text; I did not print to PDF, so size and cut lines are unchecked here (D-087 notes cover this).
- The pathway ("0 of 14 milestones") lists Model UN items to a debating student; filter by the student's club.
- Not reviewed: the team view (`/me/team/<run>`), the class runner on the student side, and rebuttal drill timers.

## Suggested order of work

1 (autosave) first, as it is a trust bug; then 2 and 3 (front page and coach), which change what a student sees in the first minute; then 4 and 5; the rest as time allows.

Screenshots were kept outside the repo.
