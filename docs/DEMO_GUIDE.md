# SkillSwap — Showcase and Handoff Guide

## Before the presentation

Extract the project ZIP. Run `START_SKILLSWAP.bat` and keep the terminal open. Use `http://127.0.0.1:8020/`. The default local setup creates sample profiles and enables the documented local sample logins. Create your own administrator with `CREATE_ADMIN.bat`; never share an admin password in the public repository.

For a genuine MySQL demonstration, configure MySQL using the README and rerun the launcher. SQLite is a convenience demo option, not a MySQL server.

Use a normal browser window for `demo_arjun` and an InPrivate/incognito window for `demo_sara`. Both local sample passwords are `LearnTogether!2026`. Do not put real personal or payment information into sample accounts.

## Suggested 8-minute demonstration

1. **Problem and purpose (45 seconds):** students already have useful knowledge but may not afford classes. Explain free reciprocal exchanges and paid peer lessons.
2. **Profile and skill catalogue (60 seconds):** show Arjun's college, Python teaching skill, Graphic Design learning goal, language, timezone, and availability. Point out that any college can join.
3. **Explainable matching (60 seconds):** open mutual matches. Sara can teach Graphic Design and wants Python. Explain the two intersections and language bonus. Do not describe the ranking as an AI confidence score.
4. **Request and conversation (90 seconds):** send a swap request as Arjun. Open Sara's incoming requests, accept, and send a message. Refresh Arjun's request page to show persistence and the private conversation.
5. **Schedule and calendar (60 seconds):** propose a future date and meeting venue. Confirm from the other account. Show My Sessions and download the calendar event. Explain conflict prevention.
6. **Paid marketplace (60 seconds):** show a paid lesson and its price. Create a listing with a clear outcome and duration. Request and accept a lesson between the two accounts.
7. **Payment tracking and reviews (45 seconds):** explain the learner-report/tutor-confirm flow without pretending that money has been transferred. Explain that reviews open only after the session end time and both completion confirmations.
8. **Administrator and code (60 seconds):** show the staff overview, moderation pages, GitHub README, models, services, migrations, and test suite.

If you need to demonstrate real completion, arrange a 30-minute swap ahead of the presentation and confirm completion after it ends. Do not change the clock or alter production records to pretend a session happened. Automated tests exercise completion transitions in an isolated test database.

## Clear answers for common viva questions

**What makes this a smart platform?**
It recommends complementary teaching and learning skills, explains the recommendation, and validates important request and session rules. It does not require an LLM.

**How is a match calculated?**
Both `A wants ∩ B teaches` and `B wants ∩ A teaches` must be non-empty. More complementary skills and a shared language improve the rank.

**Why have both swaps and paid lessons?**
Swaps remove the need for money when demand is reciprocal. Paid lessons let a skilled student teach someone who has no matching skill to offer.

**Is payment integrated?**
No. Students arrange payment directly. The app records both sides' confirmations. There is no in-app wallet, automatic payout, gateway settlement, or automatic refund.

**Why Django?**
It provides routing, forms, ORM, migrations, session authentication, CSRF protection, and an administration interface in one Python framework.

**Which database is used?**
MySQL is supported for the local academic setup. SQLite makes the initial demo easier. The hosted configuration uses PostgreSQL with Neon. The business models use Django's ORM for portability.

**Can one student approve their own session proposal?**
No. The other participant must confirm the time.

**How do you prevent double booking?**
The service compares the proposed interval with confirmed intervals for both students, using strict overlap boundaries. On MySQL/PostgreSQL, student row locks serialize concurrent scheduling updates.

**Can anyone review anyone?**
No. Reviews require participation, a completed session confirmed by both users, and a unique reviewer/session combination.

**Are college identities and skill levels verified?**
No. They are self-reported in this version. Sample profiles are clearly marked. Verification is future work.

**How are private messages protected?**
Every booking page checks that the logged-in user is a participant. Messages can be submitted only on accepted, unblocked bookings. Template escaping prevents entered HTML from becoming script.

**What is the project's main limitation?**
Reciprocal matching depends on who joins and what they want. Payment settlement and institutional verification are not automated. Real usage would need stronger abuse controls and operational monitoring.

## Handoff checklist for your friend

- Share the repository URL and the source ZIP or local handoff package.
- Run the launcher on their own laptop and create their own local database/admin.
- Read the matching and scheduling functions before presenting.
- Confirm which database is actually running; do not label SQLite as MySQL.
- Use sample data honestly and describe the payment boundary accurately.
- Follow college rules about attribution and AI-assisted development.
