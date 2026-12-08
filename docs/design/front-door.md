# The front door and the staff dashboard (8 Dec 2026)

Built to the charter at the top of `CLAUDE.md`. Screenshots: `docs/design/img/front-door/` (`before-*` from `main`,
`after-*` from this branch; regenerate with `python tools/front_door_shots.py before|after`, demo data only).

## The problem

The front door grew card by card across builds. `/` was a plain white school page with four cards: The Session, a
student sign-in, a staff sign-in and the frozen classic Whip Count. Solo play had four doors (The Session, Quick vote,
Practice committee, classic Whip Count), sign-in had three or four (student code, staff passphrase, Session account,
guest), and The Session's game look only began a click later. A student at the lunchtime club needed three clicks to
reach the game's title screen and about nine to be playing.

## What changed, page by page

| Page | Before | After |
|---|---|---|
| `/` (not signed in) | White school page, four cards (`before-front-*.png`) | **The Session's title screen itself** (`after-front-*.png`): one primary action, **Play The Session**; Continue appears only when there is a game to continue; Sign in (code), How it works, New session (choose everything), Player account, Your record, Almanac, Settings; **Staff & classes** in the bottom-right corner, with Accessibility and Privacy |
| `/session/new?quick=1` | (new) | The setup opens on the briefing with a first session chosen: the first open scenario (Beginner first), the seat with the most delegations sharing its main aim, Quick length, Easy rivals. **Take your seat** starts it; **Choose your own** goes back to step 1 with the choices kept |
| `/` (staff) | Dashboard: Start, In progress, Saved groups (`before-dashboard-*.png`) | Three zones (`after-dashboard-*.png`): **Start something** (Start an activity, start with a saved group, Groups, Print sign-in cards), **The Session** (students' results with the count of finished sessions, player accounts for the Coordinator, Play it yourself), **In progress** (the Resume list, unchanged) |
| `/me` (student) | Delegations and tasks first; The Session one line in "Practise on your own" (`before-me-*.png`) | "Live now" (only when a class session is open), then **The Session** in mahogany and brass (Play or New session, Your record, Title screen, and up to three games to continue), then **Your class work**, then **More practice** (`after-me-*.png`) |
| `/join` | Code form plus a "Play as a guest" card with a Quick vote link | Code form plus one line: "No code? Play The Session as a guest" (to `/`) |
| `/session` | Title screen | The same screen as `/`; its corner link says "Back to your dashboard" for staff and "Back to your page" for a signed-in student |

Why the front door *is* the title screen rather than a new screen that links to it: a separate title screen would be a
third look and an extra click. Reusing `session_title.html` (with `front=True` for the school kicker) keeps one look,
and the quick-start preset turns "two clicks to the game" into "two clicks to playing".

## What moved where

| Thing | Was | Now |
|---|---|---|
| Classic Whip Count | Card on `/`; Admin → Data and safety | Student: My page → More practice. Staff: Model UN → More practice line. Page renamed "Classic Whip Count" |
| Quick vote | `/join` guest card; My page "Practise on your own"; Model UN | My page → More practice; Model UN → More practice line |
| Practice committee | Linked from Quick vote's page only | My page → More practice (and still from Quick vote's page) |
| Staff sign-in | Card on `/` | Quiet corner link "Staff & classes" on `/`; header link on every school page (unchanged) |
| Session results and accounts | Model UN page; Admin | Also on the Dashboard's The Session zone |
| Saved groups | Their own Dashboard card | Inside Start something ("Or start with a saved group") |

## Launchers (not run: Windows only)

- `launch_platform.ps1` (the desktop shortcut) opens the front door once, instead of a staff window and an InPrivate
  student window. Signed-in staff see their Dashboard there.
- `play_session.bat` is unchanged: it opens The Session alone, like a game.
- `start_platform.bat` and `.ps1` open no browser; the console now prints the front door's address for students too
  (`app/__main__.py`), not `/join`.

## Checks

- `tests/api/test_front_door.py`: title equals h1, one primary action to `/session/new?quick=1`, the club's ways in,
  one staff door, the leftovers gone from `/` but still working, the quick-start preset, the staff Dashboard's zones,
  a student's page with The Session first and a game to continue.
- `tests/ui/test_front_door_ui.py`: the front door fits 1366×657, 1536×753 and 1920×969 with every way in visible and
  no page scroll, axe-clean at 1366×657; a guest is playing after two clicks and sees the game to continue on return;
  Choose your own keeps the preset choices.

## Two doors and a club chooser (8 Dec 2026, later the same day)

Ben's decision: a Model UN club and a debating club both use the platform; for a debating student the most useful
thing is speech writing. Students keep ONE account (the personal code) and choose the club after signing in. This
replaces the one-screen front door above for people who are not signed in; the title screen is still at `/session`.

| Page | What it is |
|---|---|
| `/` (not signed in) | Two equal tiles, **Model UN** and **Debating**, shown every time (nothing remembered). **Staff & classes**, Accessibility and Privacy in the corner. Staff still land on the Dashboard |
| `/club/mun` (public) | **Play The Session** (`/session/new?quick=1`, guest or signed in; a smaller link to the title screen `/session`) and **Class Model UN** (sign in with a code, then your page in Model UN mode) |
| `/club/debating` (public) | **Sign in with your code**, with what is inside listed: speech coach, cue cards, cases and rebuttals, impromptu and speaking practice (all under `/me/prep` and `/me/practice`) |
| `/club/choose` (student) | "Which club today?": two tiles to `/me?club=mun` and `/me?club=debating` |
| `/me?club=debating` | Leads with **Write a speech** (Prep and practise, timed practice), then the Debating card, then Model UN below |
| `/me?club=mun` | The Session and class work first (as before), the Debating card below |

How the club travels: the doors link to `/join?club=<club>`; the sign-in form carries it as a hidden field, and
`/s/<code>?club=<club>` works too. A valid club (only `mun` or `debating`) sends the student straight to `/me?club=<club>`;
signing in with no club goes to `/club/choose`. `/me?club=` also remembers the choice in a 12-hour HttpOnly cookie
(`soc_club`) so `/me` without the parameter keeps the mode; sign-in without a club clears it. Anything else in
`club` is ignored (`student_routes.clean_club`), and it is never used as a redirect target. With no club chosen
`/me` is the Model UN layout plus a "Choose a club" link; a "Switch to ..." link is always on the page.

Cost: from the front door a guest now needs three clicks to be playing The Session (door, Play, Take your seat)
rather than two. The look is The Session's (stage, banner, buttons) until the theme is redone.

Checks: `tests/api/test_two_doors.py`, `tests/api/test_front_door.py`, `tests/ui/test_front_door_ui.py`.
