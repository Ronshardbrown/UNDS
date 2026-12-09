# UNDS V6 — Administrative Corruption Edition

## Update the existing Render service
1. Extract the ZIP. In GitHub, upload/replace the contents of `unds-build` at the same repository root as V5. Do not upload a virtual environment, runtime room data or the ZIP itself.
2. Commit the changes. In the existing Render web service, choose Manual Deploy → Deploy latest commit. There is no need to create another service.
3. After the deployment succeeds, open the same public URL and create a fresh room for testing. Save the private Dean recovery link in a safe place. It contains the admin credential. Never put it on the TV or share it with students.
4. For the party, create a new room after rehearsal. The service must use a persistent disk mounted at `/var/data` with `UNDS_STATE_FILE=/var/data/rooms.json` if you want rooms to survive a server restart. A manually created service does not automatically apply the Blueprint configuration. Keep one instance and auto deploy off. Without persistent storage, a restart will erase the rooms, including the Dean session.

## Gameplay changes
- Dean recovery via saved browser credentials or a private recovery link.
- Student wait messages distinguish submission, answer wait and continuing to the next question.
- General bulletins are occasional and TV-only, including reactions to majority/all-wrong results. Dean powers have varied public notices.
- Withdrawal requires confirmation, voids the student session and GPA, and hides the forfeited record from standings. Re-enrollment is a fresh registration. Temporary disconnection is not voluntary withdrawal.
- Late enrollment deducts 0.20 GPA for each previously started course; joining during a course briefing or its countdown does not count that course as late. Deductions apply on top of the existing credit-weighted GPA.
- Pop quizzes and hearings take over the display and pause gameplay until a verdict. Pop quiz response window is 20 seconds, hearing window 30 seconds; expiry does not resume class. A previously manually paused game remains paused.
- Dean powers have unlimited uses, within their appropriate phases; existing +/-0.25 adjustments and 0–4 GPA cap remain.
- Defense: Dean rating 60%, peer average 40%. Dean must lock a grade or explicitly skip; skipping uses peer grades only. Group project rating remains unchanged. Three students form one trio, which the Dean grades.
- Standings after each course. Commencement: private result, valedictorian, gameplay-based superlatives, final leaderboard. Drinking-themed award is based on reckless wager misses, not real consumption. The printable diploma and fight song are available on student screens after the finale.
- Optional camera or photo library uploads, randomized academic avatar, shorter TV stages and a non-sticky Dean preview.

## Verification
17 Python server tests passed, including 2- and 9-student semester simulations; JavaScript syntax check passed. Chromium injected-state tests passed for dissertation, rating selection, intervention views, and 9-student finale layout at 1920×1080. Browser networking is blocked in this environment, so hosted end-to-end testing and device-specific camera, display and printing checks remain necessary. Do not deploy during an active party game.
