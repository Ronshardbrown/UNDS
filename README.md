# V7 update — The Accreditation Scandal Edition

See [V7-RELEASE-NOTES.md](V7-RELEASE-NOTES.md) for current gameplay changes, tests and deployment instructions. Create a fresh room after updating. Older documentation below describes earlier versions.

# University of No Damn Sense | Version 0.2 | Dean edition

A mobile-first, shared-room party game for 5–9 guests plus the host. All four courses, orientation, and commencement are included. The Dean is a non-competing administrator with private answer keys, prompts, judging and discretionary powers.

## Run locally (Python 3.10+)

1. Extract this ZIP. Open a terminal in the extracted `unds-build` folder.
2. Run `python -m pip install -r requirements.txt`.
3. Run `python server.py` (Windows may use `py` instead of `python`).
4. Open `http://localhost:8000` on the computer. Create a party room to open the Dean’s office. Save your optional Dean selfie and name, then share the QR code. The Dean does not enroll or receive a GPA.
5. For a same-Wi-Fi rehearsal, use the computer's LAN IP instead of `localhost` (for example `http://192.168.1.20:8000`), allow the port through the local firewall if needed, and create a room using that address so the QR code points to the reachable address. Do not expose the development server directly to the internet.
6. Open the separate TV display on a computer connected to the TV or on a compatible TV browser; keep that display open. Guests scan the QR code or open the join link. Use separate browser profiles/incognito sessions to test more than one student on a computer.

## Deployment

This archive is a runnable prototype, not a deployed public website. Use a hosting environment that supports a long-running Python web process, HTTPS, and the `PORT` environment variable. Install `requirements.txt` and start with `python server.py`. Keep one process/instance only: rooms are stored in that instance's memory, not a database. A restart or redeploy clears all rooms. Before actual party use, add durable room storage, review room access and data protections, and test on actual iPhones, Android devices and the TV. No external hosting account or URL has been created. The simple development HTTP server is not a hardened public production server.

## Game flow

- Orientation: five-character room code, QR and optional compressed selfie; random major and digital ID.
- Academically Unqualified: ten randomized questions (four traps, three general, two college, one hard); 30 seconds per question, three confidence wagers, explanations at reveal.
- Academic Probation: six randomized fictional dilemmas, personal points and selected classmate penalties, one shield per student.
- Group Project From Hell: two randomized projects, shuffled teams (individual pitches when two or three students), confidential role instructions, optional shared outline, timed pitches and peer grades. Teams rebalance between projects; an absent speaker is replaced by an active teammate. A team with no active members is omitted.
- Dissertation Defense: randomized individual topics, required terminology, preparation and speaking timers, peer voting.
- Commencement: GPA standings, unique award categories, printable/save-as-PDF diplomas (via browser printing), and the original fight song lyrics.

## Attendance and scoring

- New students join the next eligible question/project; a late student can be added to the defense queue. If a student has already missed a course, it is not counted against their GPA.
- Inactivity after 65 seconds marks a student disconnected. Reopening the same browser restores the session token and active state unless the Dean manually withdrew them. The host can readmit a withdrawn student.
- The GPA is a normalized mean of each course's completed graded activities, capped at 4.0. Students with three or more graded courses can qualify for valedictorian. Nonresponses do not hold up a round; automatic timers advance even if not everybody submits. This prototype does not penalize skipped responses, so scoring fairness is still a rehearsal item.
- The Dean can pause, advance, extend by 30 seconds, skip, close late enrollment, withdraw/readmit students, broadcast announcements and erase the room.
- The default timed game is roughly 40–50 minutes of programmed gameplay with six to ten players, plus enrollment, discussions and awards; use pause/extend to get closer to 45–60 minutes. Timing is an estimate, not a measured party run.

## Privacy

Photos are optional, reduced in size on the device, and stored only in memory. Everyone with the room code can view public student profiles, photos, and scores; do not distribute the code publicly. The TV does not receive secret answers or private roles. Keep the Dean's browser private. Clear the room at the end. No accounts or external image services are required. A new browser/device cannot restore a student automatically without that browser's local session data.

## Verification and remaining work

Run `python -m unittest -v test_game test_dean` and `node --check public/app.js` (Node optional; used to check JavaScript syntax). The server-side full-semester, timer, attendance and access tests passed; HTTP enrollment, page serving and QR generation passed. Chromium is available but its navigation to the local game server was blocked by the environment administrator; browser smoke testing could not complete. HTTP smoke tests confirmed host enrollment rejection, administrative authentication and private state separation. Actual device/camera/TV behavior and public deployment remain untested. The UI and content are first-pass drafts; the profanity, drama and final visual polish need a party rehearsal and review. Automatic hearing triggers, peer voting on hearing verdicts, individual secret role completion scoring and arbitrary grade edits are not implemented; the fight song is displayed as lyrics rather than played as audio.

## Dean edition controls

- The private teleprompter changes by course and supplies a trivia answer key, private responses, suggested commentary, project roles and defense follow-up prompts. The student and TV APIs omit private Dean data.
- Discretionary powers per semester: three hearings, two pardons, three favoritism awards, three misconduct penalties, two oral pop quizzes, two project complications. Custom broadcasts are unlimited. Use the target selector and optional reason field.
- Hearings and oral pop quizzes pause normal gameplay for up to 30 seconds. The Dean chooses +0.25 GPA, −0.25 GPA or dismissal. On timeout, normal play resumes without a penalty (or stays paused if it was already paused). Hearings are manually triggered. Pardon reverses one Dean-issued violation; GPA is capped at 0–4.
- Project interference is broadcast to both teams during preparation. It adds a scenario complication; it does not automatically change the timer or budget.
- During project/defense voting, the Dean can optionally rate each team or presenter 1–5. The Dean grade is 25% of the final activity score if peers voted, otherwise the sole available grade. Without Dean input, peer scores are unchanged.
- At commencement, confer six optional Dean awards in addition to the automatic awards. They appear on the TV and recipients’ diplomas.
- Dean selfie and display name are optional; saved photos appear on official broadcasts. Keep the Dean token private. Open the TV using the TV link, and use other browsers/devices for student testing.
- All Dean additions have server-side tests; JavaScript syntax is checked. Browser/camera/TV testing and hosting remain pending.

## Version 0.3 — Party Show Edition (supersedes the older gameplay details above)

- All four courses begin with untimed rules, an ungraded practice question and readiness confirmation. The Dean can use Next phase to override a stalled gate. Late arrivals enter at an eligible phase; team membership is fixed for each assignment.
- Trivia ends early when all eligible active students answer. Each student sees a large check or cross, explanation, course points and the change relative to a neutral 50-point baseline. Continue is untimed and advances when all eligible active students acknowledge it (or the Dean overrides).
- Academic Probation now uses 20 rewritten fictional case files. The one-use immunity blocks incoming classmate penalties for the selected case and is consumed when submitted, even if no penalty occurs. Results itemize base grade, incoming and blocked penalties, and final points. Scoring remains intentionally fictional, not a moral judgment.
- Group projects start with an untimed team gathering and ready confirmation; each team gets a distinct scenario within the round. Peer ratings in both presentation games have no deadline and advance after all eligible active voters submit. The Dean may score while voting remains open; once the final peer vote is processed the rating window closes.
- Majors are free text with three non-repeating randomized suggestion sets per room (and a Shuffle button). Bulletins expire after about six seconds. Student standby screens replace inactive gameplay, and ID details are collapsed during class. Active count is in the Dean’s attendance section and readiness progress is displayed only when relevant.
- Commencement stages: expelled (GPA < 2.50), graduating leaderboard, then animated valedictorian reveal. Valedictorian still requires grades in at least three courses, a GPA >= 2.50 and no withdrawal. If nobody qualifies, no valedictorian is awarded. Expelled students get a notice instead of a diploma.
- Updated stage-first student/TV screens and rose-toned Dean dashboard. Browser automation is blocked by this environment; verify the layouts on real phones and a TV before the party.

### Upgrade from 0.2
Stop the old server with Ctrl+C. Extract this ZIP into a separate folder (do not overwrite your existing folder until you have backed it up). In Terminal, `cd` into the new `unds-build` folder, then run `python3 -m venv .venv`, `source .venv/bin/activate`, `python3 -m pip install -r requirements.txt`, and `python3 server.py`. Open http://localhost:8000 and create a **new** room; old room data is not migrated. Server state remains in memory, so stopping the server clears rooms. Use two separate student browser profiles plus a Dean profile for testing. The new server tests run with `python3 -m unittest test_v03 -v`. Legacy tests are retained for reference but assert old phase behavior.

## Version 0.4 — Founding Class Edition (current)
- Approved crest, header wordmark and icon integrated; modern sans-serif interface. Diploma uses original full crest and a fictional Ron Brown Dean signature. Print styles isolate the diploma; select landscape if your browser overrides the page setting.
- Courses: GEN 101 and ETH 303 (3 credits each), BUS 404 (4), RES 505 (5). GPA = credit-weighted average of the graded course percentages, scaled to 4.0, plus Dean adjustments, capped at 0–4. Only completed graded courses count for late arrivals. Valedictorian still requires three graded courses and GPA >=2.50.
- Course description: numbered instructions, actual task examples, practice feedback, separate readiness and three-second countdown. Practice is ungraded; any valid selection can proceed after feedback.
- Academic Probation: six cases, including three class-wide cases. Decision choices indicate scope, not amounts. Targeted choices deduct from the assigned classmate; class-wide choices deduct from all other students who submitted. Each participant sees only their own anonymous itemized deductions. Shield cancels incoming penalties for a single case, consumed upon submission even if unused; does not change the base grade. Reveal is untimed and all eligible students confirm Continue. Dean has private access to submitted choices; public scores may allow guesses, but source names are not displayed.
- One group project, 150-second preparation and 60-second pitch per team. Random pairs, with one trio if odd; separate scenarios and colored team letters. If only one team remains, Dean may grade it or advance manually. If fewer than two students remain, course is skipped. Team memberships remain fixed after allocation. Peer reviews remain untimed. Dissertation: 15-second prep, 60-second defense.
- Six new server tests pass (`python3 -m unittest test_v04 -v`); JS syntax checked. Prior tests are archived and describe earlier rules. Browser navigation blocked by environment; real device/print preview and deployment remain unverified. This is still a local in-memory prototype: a restart clears sessions. No public URL is provisioned. See local run steps above. Use a new room after upgrading.

## V0.5: Stability & Polish Edition / Render deployment

Use a new room for the party. A rehearsal room can be populated with two or nine simulated students from the Dean's dashboard while it is empty. Simulated students automatically ready up, answer and vote; the Dean can use Next phase to accelerate timed presentations. In a two-person rehearsal the single group needs an optional Dean score or a manual Next phase because there are no opposing teams.

### Recommended hosting: Render Starter + 1 GB persistent disk

1. Extract the ZIP. Create a private GitHub repository, and upload the **contents** of the `unds-build` directory (not the ZIP or the enclosing directory). Keep `render.yaml`, `server.py`, `content.py`, `requirements.txt` and `public/` at the root. Do not upload a virtual environment, room database, photos or secrets.
2. Sign in at https://dashboard.render.com/ and select New > Blueprint. Connect the repository and review the cost before approving. The included `render.yaml` requests one Starter web service and one 1 GB persistent disk. Auto-deploy is disabled to avoid interruptions during the party. No separate database or domain is needed. Use one instance only.
3. If configuring manually instead: New > Web Service, Python runtime, build command `pip install -r requirements.txt`, start command `python server.py`, health check `/health`. Choose Starter, attach a 1 GB disk mounted at `/var/data`, and set environment variable `UNDS_STATE_FILE=/var/data/rooms.json`. The server reads Render's PORT automatically. Set auto-deploy off. Deploy manually when you need to update.
4. Open the HTTPS address Render supplies. Create a new room, open the TV view in another browser tab, and share the guest join QR code or link. Do not send the private Dean session to students. Test with two independent real phones and the TV before using the party room. Avoid restarting/deploying during play.
5. A server restart restores persisted room data. Timed phases restore paused; the Dean should press Resume after reconnecting. Delete room data using the Dean controls after the party and delete the hosting service/disk when done if you no longer need it. Guest photos are optional and visible to participants; keep the room code within the guest group. Render's disk snapshot retention and browser caches may outlive deletion of an individual room.

### Local test

From the folder: `python3 -m venv .venv`, `source .venv/bin/activate`, `python3 -m pip install -r requirements.txt`, `python3 server.py`. Optionally start with `UNDS_STATE_FILE=./rooms.json python3 server.py` for restart persistence. Navigate to http://localhost:8000. For a free Render rehearsal without persistent disk, omit UNDS_STATE_FILE; state will be lost on process restart. Use a new room for each rehearsal.

### Verification

`python -m unittest test_v04 test_v05 -v` covers ten server checks (including entire 2- and 9-student semesters, persistence, rehearsal, late join/withdrawal). `node --check public/app.js` checks syntax. `browser_check.py` is an optional developer-only Chromium rendering regression using actual server state injected into isolated browser pages; it requires Playwright and Chromium. It tests both presenters, peer rating selection, hidden untimed timer, and phone/Dean/TV viewport widths. Browser network navigation was blocked in the build environment, so hosted device testing and print preview are still required.

## V7.1 — Central Dean’s Office (recovery hotfix)

No gameplay or content changes. On the admissions page select **Open Dean’s Office · Admin login**, or visit `/?view=office` directly. In Render, open the existing service > Environment, add `UNDS_DEAN_KEY` with a strong private random value of at least 24 characters, save and deploy the latest code. For example, generate a key on your Mac with `openssl rand -hex 24` and save it in your password manager. Never commit the key to GitHub or share it with guests. No additional service is required. The key is checked on the server on every office request and is not written to browser storage; ordinary room-specific Dean recovery links continue working.

The central office lists surviving rooms, allows reopening them as Dean, permanently deleting a room (with confirmation), and creating a new one. Stale browser links can be forgotten without deleting server records. Missing rooms receive a recovery screen instead of repeatedly polling an invalid link. Deleted rooms, or rooms lost during a restart with no persistent state, cannot be recovered. Confirm your existing persistent disk and `UNDS_STATE_FILE=/var/data/rooms.json` if you want rooms to survive deployments. Never delete the disk to fix a stale link.

For local testing: set `UNDS_DEAN_KEY` in the environment before launching the server. `python -m unittest test_v04 test_v05 test_v06 test_v07 test_v071 -v` exercises 25 tests, including HTTP authorization, persistent recovery and deletion. Browser rendering regression also passes; test the hosted office on your own devices after deployment.
