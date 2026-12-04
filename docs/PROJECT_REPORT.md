# SkillSwap — Smart Skill Exchange and Student Learning Marketplace

## Abstract

SkillSwap is a web application that helps students learn from one another through reciprocal skill exchanges and affordable paid one-to-one lessons. A student records teaching skills and learning goals. The system recommends partners whose interests complement those skills. Students send requests, agree on goals through private messages, and confirm a session time. After both participants acknowledge completion, they can leave feedback. Students may also publish lesson listings and track direct payment confirmations, creating an opportunity to earn while studying.

## Problem and objectives

Students may have useful practical knowledge while lacking money for courses or access to suitable mentors. Learning partners can be difficult to find outside existing social circles. Informal arrangements also lack clear scheduling, progress records, and feedback.

The objectives are to discover complementary skills across colleges; support a fair exchange of teaching time; enable students to offer paid personal lessons; organise requests, communication, and sessions; and provide basic community moderation and trustworthy review eligibility.

## Scope

There are two roles: student and administrator. A student can teach, learn, and publish paid lessons with the same account. An administrator manages users, skills, listings, and reports. All colleges are permitted; college names and skill levels are self-reported. The interface is English; profiles record a preferred teaching language. Paid prices are denominated in INR.

Included: web-based discovery, reciprocal recommendations, booking lifecycle, private messages, session confirmation, schedule conflict detection, calendar export, feedback, notifications, and direct payment tracking.

Excluded: built-in video calls, recorded courses, card/UPI checkout, automated payouts/refunds, institutional verification, accredited certificates, and a native mobile app.

## Technology and architecture

| Layer | Implementation |
| --- | --- |
| Presentation | Django templates, HTML5, CSS, JavaScript |
| Application | Python and Django 6.0 |
| Business rules | Explicit service functions with database transactions |
| Data access | Django ORM and migrations |
| Local data | MySQL via PyMySQL; SQLite quick demonstration |
| Online data | PostgreSQL via psycopg; Neon deployment configuration |
| Authentication | Django password hashing, session cookies, CSRF protection |
| Local web serving | Threaded standard-library WSGI demo server on loopback port 8020 |
| Online web serving | Vercel Django WSGI runtime |
| Administration | Custom staff overview plus Django admin |

Requests pass through routing, authentication, and forms. Forms validate submitted data. Views delegate important transitions to `services.py`. Services enforce ownership, legal states, transaction locks, and schedule conflicts before writing relational records. Templates render escaped data. JavaScript enhances navigation and form submission without replacing server validation.

## Core data model

| Entity | Purpose and key relations |
| --- | --- |
| User | Login and student profile; college, language, timezone, availability |
| Skill | Canonical skill catalogue and category |
| SkillEntry | User–skill relation with teach/learn intent and proficiency |
| Listing | Tutor's paid lesson, skill, price, duration, mode, availability flag |
| Booking | Sender/recipient agreement; swap or paid; price and title snapshot |
| Session | One session per booking; proposed and confirmed times, venue, completion confirmations |
| Feedback | Reviewer and recipient; one review per student per completed session |
| Message | Participant-only conversation linked to an accepted booking |
| Notification | Student-specific activity update |
| Block | A directional block that excludes interaction in either direction |
| Report | A moderation report with resolution state |
| LoginAttempt | Database-backed attempt counters used for throttling |

```mermaid
erDiagram
    User ||--o{ SkillEntry : lists
    Skill ||--o{ SkillEntry : describes
    User ||--o{ Listing : teaches
    User ||--o{ Booking : participates
    Listing o|--o{ Booking : requested
    Booking ||--o| Session : schedules
    Booking ||--o{ Message : contains
    Session ||--o{ Feedback : receives
```

Foreign keys preserve relational consistency. Uniqueness constraints prevent duplicate skill intentions, duplicate feedback, and duplicate blocks. Booking participants must differ, and review scores are bounded to 1–5. Deleting or pausing a listing does not change an existing booking's price snapshot.

## Recommendation algorithm

Let `T(A)` be the skills A can teach and `L(A)` be the skills A wants to learn. For candidate B:

1. Compute `gain = L(A) ∩ T(B)`.
2. Compute `give = T(A) ∩ L(B)`.
3. Recommend B only if both sets are non-empty.
4. Exclude A, inactive profiles, and either-direction blocks.
5. Rank by `10 × (|gain| + |give|) + language_bonus`, where the bonus is 3 for a shared preferred language.
6. Show actual intersecting skills so the student can understand the recommendation.

This is a rule-based recommendation system, not a trained machine-learning model. It is appropriate for an explainable first version and requires no paid inference service. It does not infer actual calendar availability from the profile's free-text availability note.

## Workflows and integrity

An exchange begins with a pending request. Only its recipient can accept or decline it. Either participant may cancel an active request. A reverse-direction pending request of the same type is prevented. Paid bookings copy listing title, price, and duration at request time.

After acceptance, either participant may propose a future session within 180 days. The other student confirms it. Confirmed sessions must not overlap any confirmed session involving either participant; adjacent sessions are permitted. Database locks serialize competing student scheduling writes on transactional databases. The default demo SQLite database is intended for low-volume local use and does not offer the same row locking as MySQL/PostgreSQL.

After the session end time, each participant confirms completion. Both confirmations are required before the session becomes completed and reviews open. A no-show report creates a distinct session state; it does not automatically assign a rating or financial penalty.

For paid lessons, the learner reports a direct payment; only the tutor can confirm receipt. No provider settlement is inferred. Cancellation does not automatically reverse payment or generate a refund. Money never moves through this application.

## Security and privacy

Private booking and calendar pages require participant checks. Listing edits require the listing's teacher. Staff functions require staff membership. State changes use POST with CSRF tokens. User-generated content is escaped in templates. Login attempts are throttled using database-backed counters. Password reset does not disclose whether an email exists. Production configuration requires a random secret, exact allowed hosts, HTTPS cookies, and persistent database configuration.

Student email addresses are excluded from public profile pages. Names, college names, skills, profile introductions, availability, language, and reviews are public. Profiles and skill competence are not institutionally verified. Administrators may suspend accounts, pause listings, review reports, and moderate records.

## Testing and evaluation

The automated suite covers reciprocal matching, one-way exclusions, duplicate requests, self-requests, participant permissions, blocked users, price snapshots, inactive listings, two-party payment confirmation, schedule proposal confirmation, future-time validation, overlap and adjacency, two-party completion, review eligibility and bounds, cancellation, message privacy and escaping, listing ownership, calendar privacy, public email privacy, page rendering, staff restrictions, CSRF, login throttling, safe redirects, and reset privacy.

See `VALIDATION.md` for actual run results. A test workflow is included for MySQL 8.4 in GitHub Actions; its latest repository status is authoritative for that run.

## Limitations and future work

Direct barter needs mutual demand; students without reciprocal matches can browse paid lessons. A future credit system could permit indirect exchanges, but requires issuance, expiry, and abuse rules. Further work could include verified college email domains, structured recurring availability, provider-backed checkout with signed webhooks, refund policies, video integration, improved accessibility audits, email reminders, and recommendation evaluation using real opt-in student feedback.

## Running and presenting

A laptop with Python 3.12–3.14 and a modern browser is sufficient for the SQLite demonstration. MySQL is needed to demonstrate the MySQL configuration. Internet is required for the hosted version, first dependency installation unless using the supplied offline package, and external video meetings. Follow the README and `DEMO_GUIDE.md` for a reproducible presentation.
