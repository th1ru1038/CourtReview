# CourtReview

NBA officiating research and analytics platform.

## AI Usage

### Tools
- **Claude Code** (Anthropic): a coding assistant that reads project files, runs commands and
  writes code.
- **VibeWise**: a learning plugin that runs inside Claude Code.
- **ChatGPT**: early project ideas and planning.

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
Claude Code wrote most of the project code. I made the design decisions listed under "My
decisions", tested the application, requested changes and can explain how it works.

### What AI assisted with
- Writing the database schema, setup script, data loader and queries
- Writing the application code, page templates and JavaScript
- Proposing design options and explaining database and web concepts
- Testing the application
- Drafting documentation, including the roadmap and this section

### My decisions
- The project goal: help referees investigate questionable calls using past cases
- Building the core database first, using MySQL
- A separate incident type table, so relationships are maintained
- A separate review table, to show a decision alongside other decisions
- Server-rendered pages with FastAPI
- Two linked drop-downs, so a referee can look up calls more easily
- Opening a case by its number
- Building case comparison in Stage 3, and deploying to the cloud

### AI proposals I accepted
Required and optional fields, allowed verdict values, delete rules, a separate game table,
loading one season (2024-25), skipping duplicate and untyped source rows, a limited database
account, and Bootstrap for styling.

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
