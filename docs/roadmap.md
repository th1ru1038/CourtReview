# CourtReview roadmap

Written 2026-11-30. This is a plan, not a list of finished features. Estimates are rough.

## The goal

A referee, officiating analyst or trainer has a questionable call. CourtReview finds similar
past cases and compares their decisions, assessments and reasoning, so the original call can be
backed up or challenged. A person makes the judgment.

## Built so far

- MySQL database: `game`, `incident_type`, `incident_case`, `review`
- 2024-25 NBA Last Two Minute (L2M) data, loaded once from `atlhawksfanatic/L2M`
- Search by category, type, verdict and dates, with summary counts
- Add, edit and delete a case and its first review
- Category and type drop-downs built from the database
- Opening a case by its number

## Decided

- Stage 2 is submitted without a comparison feature; comparison is built for Stage 3.
- Cloud deployment of the app and database **will be done** (extra credit).

## 1. Core goal (by December 11)

- [ ] Select one incident to investigate
- [ ] Decide what makes two cases "comparable" (type of contact and type of foul matter most)
- [ ] Retrieve comparable cases with structured database filters
- [ ] Compare their decisions, assessments, supporting evidence and reasoning
- [ ] Decide how to record point of contact (the L2M data has no column for it)

## 2. Stage 3 requirements (due December 11)

- [ ] Explain SQL injection protection (queries use `%s` placeholders)
- [ ] Add indexes and show which query or report each one supports
- [ ] Explain transactions, concurrent access and the isolation level chosen
- [ ] "AI Usage": tools, tasks, and how the output was verified or changed
- [ ] 5-10 minute demo; submit the code link and app URL

## 3. Cloud deployment (confirmed)

- [ ] Choose a provider (Google Cloud, AWS or Azure)
- [ ] Deploy both the database and the app
- [ ] Add a login feature (planned for Stage 3), before or with deployment
- [ ] Set strong database passwords (local MySQL root has none)
- [ ] Add CSRF protection; until login and this exist, anyone with the address could change data
- [ ] Keep the URL available 12/11 to 12/23, then delete the instances and data

## 4. Data and design

- [ ] Team table; player table; player-team pairs that keep past teams
- [ ] Optional current team per player, limited to recorded pairs
- [ ] Archive past players (open; a cache was considered and the chosen design has none)
- [ ] Link cases to players and teams (many source rows have no team)
- [ ] Referees
- [ ] A screen to add more reviews to a case, and possibly a final ruling beside them
- [ ] More seasons of data
- [ ] A look you are happy with

## 5. Ambitious ideas (after the core works)

Raised at different points. None is approved for building.

- **Officiating research assistant:** describe a play and get relevant NBA rules, comparable
  reviewed plays and a cited brief for a human reviewer, saying when evidence is insufficient
- **Free-text search** over play descriptions and reasons (information retrieval)
- **RAG** to support retrieval and writing the brief
- **MCP** tools that expose the lookup functions to an AI assistant
- **Officiating consistency analysis**, for example by crew or call type (needs referee data)
- **Source links** and notes or evidence attached to each case
- **Video playback** to back up a verdict (the source file has a `VideolLink` number that is
  not loaded; whether it leads to a playable video is unchecked)

Excluded from the first version on November 26; revisit only by choice:
AI semantic search, automated decision-making, authentication and video analysis.
Login was added back to the plan on November 30.

## Why it matters to you

CS 348, relational database skills, and a strong project for NBA internship applications.

## Suggested schedule

| Dates | Work |
|---|---|
| Nov 30 | Test, explain and record Stage 2 |
| Dec 1-2 | Define "comparable"; sketch the comparison screen |
| Dec 3-5 | Build and test comparison |
| Dec 6-7 | Indexes, transactions, SQL injection |
| Dec 8-9 | Cloud deployment |
| Dec 10-11 | Record and submit |

Sections 4 and 5 are not in this schedule.

## Limits to remember

- L2M reports cover only qualifying close-game situations.
- The app presents evidence; it does not decide whether a call was right.
