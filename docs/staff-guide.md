# Staff guide

For teachers helping with debating and Model UN. You don't need to know anything about the software to use this.

## Before class (the coordinator does this once)

1. On the coordinator's laptop, double-click `start_platform.bat`. A black window opens and prints two web addresses. Leave it open the whole session; closing it stops the platform.
2. Students open the address, for example `http://10.1.2.3:8080/`. It opens on The Session's title screen: **Play The Session** starts a game straight away, and **Sign in** (with the code on their card) keeps their progress. The personal address on their sign-in card, or `/join`, signs them in directly.
3. Staff open the same address and choose **Staff & classes** in the bottom-right corner, choose their name and type their passphrase. Signed-in staff see their Dashboard at that address. The coordinator sets staff passphrases under **People → Staff**.

The laptop and every student laptop must be on the same school Wi-Fi. If students can't reach the address, see "If something goes wrong".

## Starting an activity

On the Dashboard, choose **Start an activity**:

1. **What you're running:** UNAA or Evatt Model UN, a class debate, public speaking, or your own format.
2. **Who's taking part today:** tick them, or use **Tick all** for a year level. **Find a student** searches by name and **Show** narrows the list to one year level; anyone already ticked stays ticked. Students stay on the list once entered. For first-timers, open **First time here?**, type one per line with their year level after the name (for example "Sam L, 9") and press **Add and tick them**.
3. **Difficulty:** junior, middle or senior, or let it suggest one from the year levels of the students ticked. It sets speech times and which motions and impromptu topics come up.
4. Press **Start**.

Any number of students works:
- **Model UN** shares the countries out. Countries without a student are voted by the engine.
- **Debates:** more than eight students are split into several debates on the same motion.
- **Public speaking** takes everyone ticked.

Everything is saved as you go. Next time, find it on the Dashboard under **In progress**:
- **Resume** asks who's here today. Last time's students are ticked: untick anyone away and tick anyone joining, then press **Continue**.
  - **Speaking round:** anyone who has spoken keeps their place. Students who are away leave the rest of the order, and new students go on the end.
  - **Debate:** an away student's slot is freed for someone new.
  - **Model UN:** newcomers get a country. Students who are away need nothing.
- **Open** goes straight in with nothing changed.

Year levels are set or changed under **People → Students**.

**Saved groups** (People → Groups): name the students you often run together, for example "Debating Jr BGO", and tick them. A student can be in several groups.
- On **Start an activity** or **Who's here today?**, press **Tick Debating Jr BGO** to tick the whole group, then untick anyone who's away.
- You can also tick students and use **Save the ticked students as a group**.
- Anyone can use a group; only the person who made it, or the coordinator, can change it.

**Teacher access** (People → Teacher access) decides which students each teacher sees. You only need it when a teacher should see some students and not others.

## Students signing in

1. Print **sign-in cards** from **People → Students** (all students, or one year level): one card per student, with their own address and a six-character code. The code already knows the student's name; there is no list of names to pick from.
2. A student opens the address on their card, or goes to `/join` and types their code. They're in, as themselves, on any school laptop. Signing in on another laptop signs them out of the first one.
3. A student who's away simply doesn't sign in. Nothing waits for them: in a vote, the engine casts their country's vote, labelled computed, and if they arrive in time their own vote replaces it.
4. Lost card, or a code seen by someone else? On the class page, **Show** reveals a student's code; **Manage → New code** gives them a new one and stops the old one.

At most 25 students can be in one live session. Everything also works with fewer, down to one.

## Model UN

**Set up (coordinator or class teacher):** MUN → conference → committee. Add delegations (countries) and **Allocate** students to them. Countries without a student are still voted, by the prediction engine, and labelled "computed".

**Several students on one country** is fine, in any numbers (one on France, four on Australia):
- Each of them has every tab.
- Everything they do is signed with their name and country, for example "Ben G, Australia": messages, points, motions, the speakers list, amendments and signatures.
- They can read each other's speech drafts but not change them.
- A country still has **one vote**, cast by the **head of delegation** (set on the committee page). If the head is away, a co-delegate who is here can cast it. Whip-count predictions and friends and foes stay individual, so everyone practises.

**Resolution workspace:** each paragraph has one editor at a time. Choose **Edit** to take a paragraph; others see who is editing. Anyone else proposes a change as an **amendment**, which the class supports or the chair puts to a vote. **History** shows every version and can restore one. **Undo** (top of the page) undoes your last action.

**Whip count and prediction:** the committee's **Evidence** page records what each country has said, with its source. **Prediction** shows the chance the resolution passes, the countries most likely to swing it, and **Create lobbying tasks** to turn the swing list into lobbying tasks. Predictions are estimates: the page shows how uncertain each country is, and "unknown" where there's no evidence.

**The live room:** on the chair console:
- **Gavel** knocks twice, and **One tap** once.
- **Placards up** lists students who have raised their placard: **Recognise** puts them on the speakers list.
- **Breaking news** sends a news flash to every screen. Evatt's fictional Veloria crisis has six scripted updates, or you can write your own.

The projector shows a title card at each stage, a vote reveal with the PASSED or FAILED stamp, and the **whip map** (also under Whip map on the console): the class's predictions and the real vote on a world map.

**World map** (committee page, and students' prepare page): the committee's countries on a world map, coloured by the UN regional groups, or with a bloc or alliance (EU, NATO, African Union, ASEAN, G20, BRICS and more) lit up. Students see which groups their country is in and who else in the room shares them. The memberships were entered from memory and are marked unchecked until someone checks them in Admin. To hear sounds, click **Turn on sound** on the projector once; browsers need a click before playing sound. Admin → **Sound and motion** sets where sounds play (the projector only, by default) and whether things move.

**Running a live session (chair):** start it from **Start** (Model UN, then a scenario), or open one for an existing committee under **Model UN → Your committees**. The chair console has:
- **Speakers list:** add delegations, **Next speaker**, **Yield**. Students can add themselves from their own screen.
- **Timers:** start, pause, extend. A student who needs more time can be given an adjustment (WCAG 2.2.1); it applies only to them.
- **Motions:** record a motion, a second, then pass it "with no objection" or put it to a vote.
- **Votes (divisions):** open a vote on a paragraph, amendment or the whole resolution. Students vote on their own devices; computed countries vote automatically. Close the vote to see the result under the committee's voting rules (Security Council vetoes included).
- **Who gets which country:** when you start a Model UN activity, choose under Options → **Model UN countries**: at random (the default), **students choose** (each picks on their screen; close choosing on the console when you're ready and anyone left is seated at random), or **the Chair assigns them** (on the committee page). The Countries card at the top of the chair console shows who is still waiting and lets you change your mind during the session. Up to four students can share a country; the first to take it is head of delegation.
- **Scenarios:** under **Start → Model UN**, pick a scenario card; or on the **Model UN** page, press **Run with a class** on any scenario. Students can play any scenario on their own with no setup from you: **Play solo** (signed in, their games are saved) or, with no code at all, **Play solo as a guest** from the sign-in page (nothing is kept). To add a scenario, see `docs/pack-authoring.md`.
- **Contributions (scoring):** every student starts each session at 0 and earns points for what they do: answering the roll, speaking, points and motions, amendments, and calling votes correctly in a whip count, with a cap on each so no one runs away with it. **Contributions** on the console shows everyone and lets you add +1 to +3 with a reason (the student sees it). Students see only their own.
- **The board (projector):** press **Open the board** on the chair console. It opens in a new window: drag it to the projector screen (with the display extended, not mirrored) and press F11. The board follows everything you do on the console by itself; you never touch it during the lesson. It plays each stage change (a scroll, or the doors closing for voting), lights countries as they answer the roll, follows the speaker on the map, drops each vote onto the map and stamps the result with a wax seal. Click **Turn on sound** on the board once. If the projector computer struggles, use **Plain view** (a link under Tools), or turn motion off in Admin → Sound and motion.
- **Minutes:** generated from what happened; edit, print or download as Word.

**The committee flow (D-068).** A session has six stages: roll call, agenda, opening statements, **the floor**, voting procedure and debrief. The guide at the top of the chair console shows what to say at each one. The debate happens out loud; the platform records it and puts it on every screen.
- **Before the lesson:** students open **Prepare** from their page: their country brief (with evidence badges), the proposed resolution, and a pad for their opening statement in their own words.
- **On the floor:** ask "Are there any points or motions on the floor?" Take motions most disruptive first. An unmoderated caucus is at most 10 minutes a motion; students move to extend it when it ends. With no motion, the general speakers list continues.
- **Points:** students raise their placard and can also log the point on their device. Waiting points appear at the top of the floor panel: **Answered**, **Decline**, or for a right of reply **Grant** (they go to the top of the list).
- **Amendments:** students draft privately, then submit. Everyone sees submitted amendments on the **Amendment board** as tracked changes, can sign them and suggest edits; the sponsors accept or decline suggestions. When an amendment has its signatories (a fifth of the delegations with students, at least two), **Bring to the floor**: the speakers list switches to speakers for and against it. Then **Vote on the amendment**; if it passes, the clause changes on every screen. **Accept as friendly** adds it with no vote.
- **Close debate** (two-thirds; nine in the Security Council) moves the committee into voting procedure. Vote on the resolution; if a delegation moves for a roll-call vote, the guide shows the order (drawn by lot). If the resolution fails and another draft is ready, **Reopen the floor with it**.
- **Messages:** students can message other delegations from the Messages tab. They are not marked, and students are told that you can read them: **Delegate messages** (under Tools) shows every message, and **Hide** removes one from both students' screens. No messages in voting procedure.
- **Friends and foes and speech drafts** belong to each student and are private. Erasing a student deletes them.
- **Security Council:** the vote panel and the projector warn as soon as a permanent member votes no ("Veto").

If the chair's laptop or browser crashes, open the chair console again: everything is as it was. Students' screens catch up by themselves.

## Debating and public speaking

The Debating page leads with two classroom tools and the students' preparation. Tournaments and carnivals are lower down.

**Class debate:** Debating → **New class debate**. Choose the class (optional: it suggests names and lets each student see their own scores), pick or type a motion, and type each team's speakers (first names only; **Fill empty places from the class list at random** does it for you). Set the speakers per team, the speech length, the warning bell, preparation time and reply speeches. **Set it up.**

**Speaking round:** Debating → **New speaking round**. One first name per line (**The whole class in random order** fills it). Choose **Prepared** (students bring a speech; add a topic after a dash if you like) or **Impromptu** (each speaker gets a surprise topic when their turn starts, with thinking time first).

**Running it:** open **the projector view** on the screen the class sees, and keep your own page in front of you. **Space** starts or pauses the timer, **→** moves to the next speaker, **←** goes back; a presentation clicker works too. The timer shows the bells: green while speaking, amber after the warning bell (one ring), red at time (two rings), and it keeps counting past time. The bell sounds on your laptop; switch it off under the controls. Each speaker's time is recorded when you move on. If the laptop restarts, open the page again: the run is where you left it.

**Scores and results:** score each speaker (matter, manner, method for debates; the speech rubric for speeches), add a comment, pick the winner. Students whose typed name matched the class list see their own time, scores and comment under **Prep and practise**; nobody sees anyone else's. Names that didn't match the class list stay on that run only and are replaced with "Speaker 1", "Speaker 2" after a year.

**Student preparation:** Debating → **Student preparation** → choose a class. Each student's debate cases (arguments and rebuttals), speech drafts and practice speeches. Open a case to score each argument and rebuttal on its rubric and leave a comment. The "structure check" the students see only counts which parts they've written; quality is your score.

**What students can do on their own** (their **Prep and practise** page):
- **Debate case:** pick a motion and a side; write a team line, a definition, and arguments in four parts (claim, reasoning, example, impact).
- **Rebuttal:** for every motion in the bank, the other side's three likely arguments are listed; students rebut each in four steps (they say, but, because, so), and add arguments they expect. The listed arguments are starting points written for the platform, labelled as not evidence; edit them under Admin → Likely arguments for each motion.
- **Speeches:** fifteen prepared-speech structures in three groups. **Speeches:** persuasive, informative, personal story, tribute, motivated sequence, problem and solution, and write it your way. **Debating:** first affirmative, first negative, second speaker, third speaker and reply. **Model UN:** opening speech, right of reply and a speech for an amendment. Each has a prompt for each part, a live word count and speaking-time estimate, a rehearsal view and printable cue cards (D-105).
- **Practise a speech:** impromptu (a topic from the bank, thinking time on a structure card, then the speech), prepared (rehearse their own speech) or a rebuttal drill (answer one likely argument in a minute). Bells ring as in class. They score themselves and save it; you can comment under **Practice speeches**.

Topics, templates and likely arguments are all editable under Admin (Debating group).

## Tournaments and carnivals

**Events:** Debating → **New event** (class debates, a house carnival or a competition). In **Setup**, add teams (or **Make teams** from a class), rooms and adjudicators.

**Rounds:** **Generate the draw**. Round 1 is a random draw; later rounds are power-paired (teams on the same wins meet). The draw never repeats a pairing or puts two teams from the same house together where it can avoid it, and balances affirmative and negative. Anything it couldn't avoid is shown on the draw. You can swap teams by hand.

**Ballots:** each adjudicator opens their debate's ballot and scores every speaker (matter, manner, method). The winner must be the team with more points; if the totals are level, choose the winner. A panel decides by majority; a 1–1 split goes to the chair adjudicator.

**Results:** the ladder and speaker tab update as ballots come in. Students see only their own scores and feedback.

**House points:** **Award house points for this round** (or for all rounds, or final placings) adds points from the house points rules (Admin → House points rules; set these to the school's real rules). Every entry shows who added it and why. To fix a mistake, **Reverse** the entry; nothing is ever deleted. A corrected ballot moves the win points on the next award.

**Run sheets and MC scripts:** Documents → choose one; edit, print or download as Word.

**Practice in class (any number of students):** Debating → **Practice**. Tick who's here and the platform splits them into debates: 1 student gets solo speech practice with a timer, 2 debate one-on-one, 3 adds a student adjudicator, and bigger groups get full rooms with student adjudicators so no one sits out.

## Speeches, cue cards and debate teams (students)

**The speech coach** sits beside every speech box: prepared speeches, debate speeches, and Model UN opening statements and drafts. Students can hide it, and it stays hidden on that laptop until they open it again.
- **Time dial:** the speaking time at a slow, steady or quick pace, against the speech's target. It shows "on time", how much is left, or how far over.
- **Counts:** words, sentences, words a sentence, and the year level the speech reads at. The year level is an estimate from sentence and word length.
- **Check:** repeated words, fillers ("really", "just", "I think"), sentences too long to say in one breath, and many sentences that start the same way. In Model UN it also flags "I/me/my", because delegates speak for their country.
- **Techniques:** rhetorical questions, the rule of three, facts and figures, a call to action and more, each with what it does and an example. Each is ticked when the student uses it, and clicking one shows where. Debating adds rebuttal and the team line. Model UN adds diplomatic address and references to the resolution.
- **Show in the writing:** marks repeats, fillers, long sentences, techniques or where each minute falls, right in the text. Only the screen changes; the writing doesn't.
- **Phrases:** set phrases to click in where the cursor is. In Model UN these are "Honourable Chair, distinguished delegates", "The delegation of *their country* …", points and motions, and yielding. Debating has signposting and rebuttal starters. The student types over the "…".
- **Listen:** reads the speech aloud in the laptop's own voice, highlighting each word. It shows only when the laptop has an offline voice, so the writing never leaves the machine.

Everything is counted in the browser, and nothing is sent anywhere or saved. The techniques are spotted by simple word patterns, and the panel says so. Teachers see the same panel, read-only, beside a student's speech or debate case under **Student preparation**.


Under **Prep and practise**, students can:
- **Write a speech:** with a structure, or "Write it your way" (one box: paste or type the whole speech).
- **Write out their speech for a debate,** at the bottom of their debate case.
- **Make cue cards** from either: **dot points** (their own sentences shortened, never new words) or the **full speech**. They can edit any card, then print four to an A4 landscape page with cut lines and card numbers, in normal or large text.

Their writing saves itself every 30 seconds and when they leave the page. The page opens with "Carry on where you left off", so next club or next class they pick up straight away.

**Debate teams:** students on the same side of a class debate see each other's arguments and speeches (read-only), with a flag on arguments that look alike, so they can split the points before the debate. The other side can't see them. On the debate's page, **Teams' preparation** shows both sides to you, with a comment box for each team; each team sees only its own comment.

**Rehearsing:** from their cue cards, students press **Rehearse with these cards**: one card at a time, a timer and bells, and the arrow keys or a clicker to move on.

**Writing and rehearsing a prepared speech** (D-105, D-106):
- **A check for each part:** the speech coach's Check tab lists each part of the structure and what it usually has (a hook: a question, a figure or a story; a rebuttal: naming what the other side said). It is advice, and any one will do.
- **Delivery marks:** students type `/` where they'll pause and `*word*` for a word to stress, or use the two buttons under the title. The marks show when they rehearse, on the teleprompter, on full cue cards and in Word, and never count as words.
- **Teleprompter:** Rehearse → **Teleprompter** scrolls the whole speech past two gold markers at a chosen pace. It can start the timer too, and has a full-screen mode.
- **Record yourself:** on Rehearse, students can record a run-through and listen back. The recording stays in the browser and never reaches the platform; they can save it to the laptop. The first time, the browser asks to use the microphone.
- **After you rehearse:** seven ticks ("I paused after my main points" …) and one goal for next time. You see their latest ticks and goal on their speech.
- **Drafts:** **Save as a draft** keeps a copy; **Drafts and compare** shows what changed between any two, and they can go back to one. You can read their drafts from their speech.
- **Word:** students and teachers can download a speech as a Word document.

**Your feedback on a speech** (Student preparation → a student's speech): **Comment on …** under any part, or choose one paragraph of it; the student sees your comment under that part as they write. At the bottom, score the written speech on its rubric (structure, ideas and evidence, language, audience and purpose; 1–5 with descriptors) and add an overall comment.

**Student preparation** (Debating page): choose a saved group, a year level or everyone to see each student's cases, speeches, how much of their speech is written and when they last saved.

## Students' own pages

Students see **Me**: their delegation, tasks, live session, debates and their pathway milestones; **Prep and practise** holds their debate cases, speeches, practice and their scores from class debates and speaking rounds. Teachers record milestones under **People → student**.

## Fixing mistakes

- **Undo** undoes your last action (or a whole group of changes made at once).
- **History** on a paragraph or any admin table restores an earlier version.
- Deleted things can be restored for 30 days (Admin → the table → "Show deleted").
- House points and ballots are corrected by reversing or re-entering, never by deleting.

## Demo mode

The coordinator can switch to the **demo** dataset (Admin → Data). It holds fake students and a ready-made conference and debating event, for training and trying things out. A banner shows when demo data is on. Nothing in demo mode touches the real data.

## If something goes wrong

- **Students can't reach the address:** check the laptop and the device are on the same Wi-Fi, and that Windows allowed the app through the firewall when first asked (if not, the coordinator allows "Python" in Windows Defender Firewall). Some school networks block devices from reaching each other; ask ICT.
- **A page says "reload":** the coordinator switched or restored the data. Reload the page.
- **The black window closed:** double-click `start_platform.bat` again. Nothing is lost: every change is saved as it is made.
- **A student's code doesn't work:** check it on the class page (**Show**). If it was seen by someone else or the card is lost, **Manage → New code** issues a new one and stops the old one. Too many wrong tries locks that laptop out for 30 seconds.
- **Something looks wrong in a vote or score:** don't delete anything. Tell the coordinator, who can see exactly who changed what (Admin → Change log) and undo it.

## Privacy, in short

Students are minors. Use first names only. Don't type anything into the platform you wouldn't put on a class noticeboard. AI features are off unless the school approves them. See the Privacy page in the platform and `docs/privacy-summary.md`.
