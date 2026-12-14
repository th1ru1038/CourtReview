# CourtReview

NBA officiating research and analytics platform.

## AI Usage

### Tools
- **Claude Code** (Anthropic): a coding assistant that reads project files, runs commands and
  writes code.
- **VibeWise**: a learning plugin that runs inside Claude Code.
- **ChatGPT**: early project ideas and planning.
- **Codex** (OpenAI): helped with the front-end redesign, the improved email-code login flow,
  cloud deployment checks, and debugging a login error found on the live site.

### What VibeWise changes
Claude Code can take a request and design and write the solution itself. That is fast, but I
could end up with working code and design choices I cannot explain. VibeWise adds instructions
that put learning and my control ahead of speed:

| Area | Claude Code on an ordinary request | With VibeWise |
|---|---|---|
| Design | May choose the approach while building | Asks for my approach, or explains options when I need help |
| Approval | Depends on the request and permission settings | Pauses at a checkpoint that describes the change before code is written |
| Learning | Explains when asked | Explains new concepts and asks me to reason about them |
| Proposals | May be mixed into the work | Aims to separate my decisions from details the AI adds |
| Memory | General project memory | Keeps local notes on decisions, progress and what I still need to review |

I also gave the AI my own working rules: present options with trade-offs, and wait for my
approval before building. These are instructions, not guarantees. The AI sometimes recommended
an option, and I accepted some of its proposals without discussing the reasons.

### My contribution
AI wrote much of the code and scaffolding. I set the project direction, reviewed the options,
made or approved the engineering choices listed below, and tested the resulting application.
When AI recommended a detail I had not chosen myself, I decided whether to accept it. I am
responsible for the final code and for explaining the choices in my demo.

### What AI assisted with
- Writing the database schema, setup script, data loader and queries
- Writing the application code, page templates and JavaScript
- Proposing design options and explaining database and web concepts
- Testing the application
- Drafting documentation, including the roadmap and this section
- Converting application queries to server-side prepared statements, adding the date, login
  and drop-down indexes, and implementing the transaction and concurrency checks
- Building the Purdue email-code login, CSRF protection, cloud deployment files, and revised UI
- Running additional checks, including SQL injection attempts, `EXPLAIN` queries, two-editor
  tests, and cloud logs

### My decisions
- The project goal: help referees investigate questionable calls using past cases
- Building the core database first, using MySQL
- A separate incident type table, so relationships are maintained
- A separate review table, to show a decision alongside other decisions
- Server-rendered pages with FastAPI
- Two linked drop-downs, so a referee can look up calls more easily
- Opening a case by its number
- Planning a case comparison feature, and deploying the current app to the cloud
- Indexing the report's date filter, login, and every drop-down query. I first chose a single
  date index; after re-checking the course FAQ, which says drop-down queries must be
  supported, I approved indexing the verdict and game drop-downs as well
- Deploying on Google App Engine with Cloud SQL and requiring a Purdue email to sign in
- Using the Shield Swap site as inspiration for CourtReview's landing page, while keeping the
  report and case editor focused on database work

### AI proposals I accepted
Required and optional fields, allowed verdict values, delete rules, a separate game table,
loading one season (2024-25), skipping duplicate and untyped source rows, a limited database
account, and Bootstrap for styling.

For Stage 3, AI proposed prepared cursors, `REPEATABLE READ` with a version check for competing
edits, and the details of the email-code session and resend limits. I reviewed and approved
these approaches. The version check prevents one editor from silently overwriting another;
the chosen isolation level keeps the report's count and case list on one consistent snapshot.

### How I verified and changed the output
- Found the NBA L2M data sources and looked through the information manually; AI wrote the
  code that loads it
- Looked through the code and confirmed it
- Reviewed the foreign keys on a case and what they reference, and how a rollback undoes changes
- Read the [MySQL foreign key documentation](https://dev.mysql.com/doc/refman/8.4/en/create-table-foreign-keys.html)
  on `CASCADE` and confirmed that deleting a case (parent) also deletes its matching reviews (child)
- Ran SQL queries and changed their filters (907 correct offensive fouls)
- Edited a real case, confirmed the change was saved, and restored the original verdict
- Added a test case and deleted it, confirming the app worked
- Used the application and requested changes: category and type drop-downs, lookup by case
  number, and a Delete button on the edit page

The AI also ran its own checks, such as comparing record counts and testing invalid input. Those
are separate from my verification.

### Stage 3 verification and changes
- I checked the live email-code login and used the deployed app to add, edit, and delete cases.
- I caught an internal server error while signing in to the deployed app. Codex traced it to a
  MySQL expression used for resend timing, changed the calculation, and checked the corrected
  prepared query against Cloud SQL before deploying the fix.
- I reviewed the index choice against the report it supports. In an `EXPLAIN` comparison for
  a seven-day game-date range, the indexed query used a range scan estimated at 14 game rows;
  excluding the index produced a scan estimated at 423 rows.
- I identified the lost-update problem when two editors change one case. The resulting version
  check was tested with two editors: the later save was refused until the page was reloaded.
- AI separately tested that injection text was treated as data, the report counts returned to
  their starting values after temporary changes, and the deployed pages and static files loaded.
  I used those results to review the implementation, and I corrected the UI and login behavior
  after trying the live app.
