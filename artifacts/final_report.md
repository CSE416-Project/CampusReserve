# **CampusReserve Final Report**

## **Summary**

CampusReserve is a working, deployed room-booking site for Stony Brook student organizations that shows real 25Live availability, but it cannot yet write bookings back to 25Live, and that is the main thing standing between it and real-world use.

We built it for CSE 416 (Fall 2026\) as a friendlier layer over 25Live, the university's system of record for rooms. Club leaders search every campus space with live availability, request bookings, join waitlists, and track decisions in one place. Administrators approve or deny requests, verify e-board members, and export approved bookings to 25Live's import tool. Anyone else can also try it with a username-only general account.

The site runs on Render (frontend and FastAPI backend) with a Supabase Postgres database. Our late-semester work moved from adding features to the obstacles that keep it from real use: the 25Live write gap, reliability on free hosting, and getting it in front of clubs.

## **The problem**

Every registered student organization at SBU has to book rooms through 25Live. However, club leaders have expressed that 25Live is hard to learn, hard to search, and unreliable about whether a room is actually free. 

Our interviews with leaders from technical, media and performance clubs surfaced five recurring problems:

| Problem | What leaders told us |
| ----- | ----- |
| Outdated interface | "It's not intuitive and the interface is old."One former leader had to route every booking through their program advisor. |
| Buried features | Setup and cleanup time is hidden; too many filters; no single view of a club's own requests. |
| No contact between clubs | Clubs using a room back-to-back can't coordinate handoffs. |
| Misleading availability | Rooms look free while another club's request is pending or the building is closed, so requests get denied late. |
| No notifications | No reliable way to learn when a request is approved or denied. |

Our primary audience is SBU itself: the project was guided by Student Affairs and Undergraduate Student Government leaders.

## **What we built**

CampusReserve has three account types, each seeing only what its role needs; the server enforces this with per-role permission scopes, not just hidden buttons.

| Role | What they can do |
| ----- | ----- |
| General account (username \+ password, no verification) | Search all rooms with live availability, view room details, view the campus map. Can not book rooms. Option to add email for password resets. |
| Club leader (SBU email, verified by an admin per club) | Everything a general account can do, can book rooms (with event details), join waitlists, track requests, message other clubs, post in the forum, comment on rooms. |
| Administrator | Approve or deny requests with a reason, verify e-board members, manage rooms and closures, analytics, export approved bookings to 25Live. |

Features that answer the five problems:

* **Accurate availability:** a room shows as booked if it overlaps with existing 25Live events, closed hours, one of our approved bookings or a closure. Pending requests from other clubs are shown, not hidden. A Postgres exclusion constraint makes double-booking impossible even under concurrent approvals.  
* **Search that works:** Filter by date and time, building, type, capacity and feature. View a full campus map with clickable building pins and room photos.  
* **One place for requests:** Shows current requests, waitlists positions that promote automatically on cancellation, and admin approvals that update live.  
* **Notifications:** in-app notifications plus email (through Brevo) for decisions, verifications and new direct messages.  
* **Communication:** direct messages between people, a forum, and comments on each room.  
* **Accessibility and devices:** an accessibility widget (dyslexia, low vision, contrast and more), a phone layout with a bottom tab bar, and a tablet layout.

**Stack:** React (Vite) frontend; Python FastAPI backend with SQLAlchemy; Postgres on Supabase; frontend and backend hosted on Render; GitHub Actions for CI.

    View figure: artifacts/final_report_fig.png

The backend reads 25Live's public data on a 30-minute refresh; the dashed path is the one we can't automate yet, so approved bookings reach 25Live through an admin's CSV upload.

## **From project to product**

The biggest obstacles to real use were never missing features: they were access to 25Live, getting clubs to switch habits, and keeping a free-hosted site reliable. We ranked them and spent our late-semester effort accordingly.

| Obstacle | Why it matters | Can we fix it ourselves? |
| ----- | ----- | ----- |
| No write access to 25Live | A CampusReserve booking doesn't reserve the room, so clubs must still book in 25Live. | No: it needs the university. |
| Adoption | Clubs have an existing habit (25Live plus emailing staff); a better tool doesn't spread by itself. | Partly. |
| Reliability on free hosting | Outages and slow first loads lose new users at the first impression. | Yes. |
| Usability for first-time visitors | People leave if they can't find a room in the first minute. | Yes. |

### **What we did about each**

**25Live write access.** We designed around the gap rather than pretend it isn't there. Approved bookings export as a CSV for 25Live's own import tool, so admins do one upload instead of retyping every booking. Every booking attempt now shows a notice that it is a test booking, with a link to make the real reservation in 25Live. Behind a swappable sync provider, automatic push can be switched on the day access is granted. We contacted the Registrar's office about write access but have not had a response yet.

**Adoption.** We lowered the cost of trying the site: a general account needs only a username and password, and search is useful on its own, even without booking. We collected contact emails for about 480 SBU clubs, shown on the Clubs page, and emailed every club organization to advertise CampusReserve. We also met with Student Affairs at the start of the project and at check-ins through the semester; utilizing their feature suggestions to shape what we built.

**Reliability.** Real outages drove three fixes:

* **Database connections ran out.** Room endpoints held a connection while waiting seconds on 25Live, and Supabase's session pooler caps the app at 15 connections. We released connections before slow 25Live calls and converted to the transaction pooler, which shares connections per query.  
* **The server ran out of memory and restarted.** The 25Live cache never shrank. We added time-based expiry (6 hours for old bookings, 26 hours for other data), a photo cache capped at 40 images and 30 MB, and trimmed cached responses to the fields we use.  
* **The free server sleeps.** A scheduled ping keeps it awake.

**Usability.** We added clear loading states, merged duplicate room types, made the filter panel scroll on its own, fixed the low-vision mode in narrow windows, and checked every page on phone, tablet and desktop widths.

### **Results**

* **Clubs:** we emailed every club organization on our list (about 480 addresses). Gathered replies and recorded sign-ups.  
* **Student Affairs:** we met at the start of the project and at check-ins; their feature suggestions went into the product.  
* **Registrar (25Live write access):** contacted; no response yet.

## **Testing and quality**

Our backend has more than 600 automated tests, and every pull request must pass them before merging.

* **Backend tests (pytest):** every router is covered, including permissions per role, booking conflicts, waitlists, email notifications, pagination, general accounts and the 25Live integration (with 25Live replaced by test fakes). Tests run on a real, throwaway Postgres database, because the double-booking constraint is itself under test; each test rolls back so tests stay independent.  
* **Continuous integration (GitHub Actions):** linting with ruff, the full test suite against a fresh Postgres container, and the frontend build, on every push to `main` and every pull request.  
* **Browser checks:** we clicked through the main flows (sign-up, search, booking, approval, profile email, accessibility modes) in a real browser against a fake backend, at phone, tablet and desktop widths.  
* **Accessibility:** keyboard-reachable dialogs with focus trapping, screen-reader labels, reduced-motion support, and an accessibility widget whose modes (dyslexia, low vision, contrast) we checked for layout breakage.

One gap: we have no automated frontend tests, so UI regressions are caught by hand.

## **Retrospective**

The product works end-to-end on real 25Live data; what held it back was outside the code.

### **What worked**

* **Reading 25Live directly.** Querying guest-visible 25Live data, rather than keeping our own copy, kept availability accurate, which was the problem leaders complained about most.  
* **Designing for the missing write access from day one.** The swappable sync provider and the CSV export meant the gap never blocked the rest of the system.  
* **The approval workflow.** Request → approval → waitlist promotion → notification → export holds together, and the database constraint makes double-booking impossible.  
* **Tests and CI.** The test suite caught real regressions, including a change that broke the transaction handling in room endpoints.  
* **Accessibility and mobile.** Treated as first-class from the start instead of bolted on at the end.

### **What didn't**

* **No write access to 25Live.** We reached out to the Registrar but have had no response, so bookings in CampusReserve stay test bookings.  
* **Free hosting shaped the product.** Several "bugs" were really free-tier limits: Supabase's 15-connection cap, Render's 512 MB memory limit and its sleeping server. Each caused visible outages before we fixed it.  
* **Late attention to adoption.** Student Affairs guided us from the start, but we emailed clubs only late in the semester, so we have little usage data.  
* **Duplicate and messy upstream data.** 25Live room types and club names are inconsistent ("Meeting Room" vs "meeting room", shortened club names), which needed cleanup code we hadn't planned.  
* **Merge conflicts in shared files.** Several features touched the same files (App.jsx, api.js), and copying whole files over newer versions nearly undid teammates' work. Applying changes as patches on the current branch fixed that.

### **What we learned**

An institution's system of record and users' habits decide whether a tool gets used, more than its feature list. If we started again, we would ask for 25Live access and recruit pilot clubs in the first weeks, and build features around what those clubs asked for.

## **How AI was used**

We used AI assistants (Claude) throughout, mostly to debug production problems, write and extend code and tests, and review pull requests; every change still went through our own review and CI.

| Area | What AI did | How we checked it |
| ----- | ----- | ----- |
| Debugging production | Traced the CORS errors to database connection exhaustion, diagnosed the Supabase connection cap and the cache memory leak, and proposed the fixes. | Reproduced against logs; CI; watched memory on Render after deployment. |
| Features | Drafted the responsive layout, campus map, email notifications, pagination, general accounts, club emails and the test-booking notice. | Code review in pull requests; clicked through in the browser. |
| Tests | Wrote pytest tests for new endpoints and fixed failing ones. | CI on every pull request. |
| Code review | Reviewed teammates' pull requests for bugs before approval. | Final decision by the team. |
| Data and scripts | Wrote migrations and import scripts (club emails, 25Live CSV checks). | Ran previews before writing to the database. |

### **Where AI got it wrong**

The AI was wrong often enough that checking its work was part of the process:

* **Overwrote a teammate's file.** It rewrote our `mailer.py` instead of extending it, which broke an import elsewhere. CI caught it, and we restored the original and added only the new mode.  
* **Worked from stale code.** When it only had an older copy of the repository, it produced files that would have deleted teammates' newer work (for example an older `api.js`). We switched to applying changes as patches on the current branch.  
* **Code that would crash.** One suggested snippet read a variable before it was declared, which would have blanked the app; another duplicated a refresher that already existed.  
* **Missed environment details.** Its import script didn't turn off prepared statements, which Supabase's transaction pooler can't handle, so the first real run failed (safely, with nothing saved).

The lesson: AI sped up debugging and boilerplate a lot, but only with the real, current code in front of it, and with tests and a human review behind it.

## **Next steps**

With another year, we would make CampusReserve an official pilot rather than a parallel tool, in this order:

1. **Get 25Live access through the university.** Follow up with the Registrar, whom we contacted without a response, for API read and write access or approval as a front end. Student Affairs, who know the project, can help make the case. Turn on automatic push in the sync provider.  
2. **Pilot with 5–10 clubs** recruited from the club email list, ideally ones that book often. Measure how many of their bookings go through CampusReserve versus 25Live or email, and what stops them.  
3. **Sign in with SBU login (SSO)** so club leaders don't need a separate account, and verification can lean on official club rosters instead of manual admin checks.  
4. **Hosting the site can rely on:** a paid tier or university hosting, uptime monitoring, and error alerts.  
5. **Feedback in the app:** a short feedback form and basic usage analytics, so the next features come from pilot clubs, not our guesses.

## **Appendix: repository and running it**

**Repository layout**

| Folder | What's in it |
| ----- | ----- |
| `frontend/src/pages` | One component per page (Find a space, Approvals, Clubs, Profile, …) |
| `frontend/src/components` | Shared pieces: header, booking calendar, campus map, room photos, modals |
| `frontend/src/a11y` | Accessibility widget, settings and zoom-aware layout |
| `frontend/src/api.js` | The only file that talks to the backend; turns server data into what pages use |
| `server/routers` | FastAPI endpoints, one file per area (auth, rooms, requests, admin, …) |
| `server/services` | 25Live client and cache, booking logic, email, notifications, pagination |
| `server/models` | SQLAlchemy tables |
| `server/migrations` | SQL to run in Supabase for schema changes |
| `server/tests` | pytest suite |

**Running locally**

1. Backend: in `server/`, create and activate a virtual environment, `pip install -r requirements.txt`, set `DATABASE_URL` in `server/.env`, then `uvicorn main:app --reload --port 8000`.  
2. Frontend: in `frontend/`, `npm install`, set `VITE_API_URL=http://localhost:8000` in `.env.local`, then `npm run dev` and open `http://localhost:5173`. Without `VITE_API_URL` the site runs on built-in demo data.  
3. Tests: `pytest` in `server/` (needs a local Postgres).

**Deployment notes**

* Render redeploys the backend and frontend automatically when `main` changes.  
* Use Supabase's transaction pooler (port 6543); the app turns off prepared statements for it.  
* Run any new file in `server/migrations` in the Supabase SQL editor before deploying the code that needs it.  
* Email goes through Brevo's HTTP API (`EMAIL_MODE=brevo`), because Render's free plan blocks SMTP.