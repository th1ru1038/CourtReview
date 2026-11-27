# CourtReview schema (draft)

Status as of 2026-11-26: design only. No database or schema code exists yet.
This draft may change after inspecting NBA Last Two Minute (L2M) Report data.

## Confirmed

### Tables

| Table | Holds | Key |
|---|---|---|
| Team | Each team, stored once | One row per team |
| Player-team | Every team a player is recorded with, including past teams | (player, team) |
| Player | Each player, with an optional current team | One row per player |

### Rules

- A player's current team must be one of that player's player-team pairs.
- A player's current team may be blank.
- There is no separate current-team cache.

### Costs

- The order and dates of team changes are not stored.
- The current team must be updated by hand after a trade.

## Proposed, not confirmed

Original call and later reviews:

- The original call is stored on the case.
- A separate review table holds many reviews per case.
- The full review list expands under "learn more".

Suggested additions, also not confirmed:

- Every review needs a reviewer, a decision and a reason.
- A case may have zero reviews.
- Agree and disagree counts are calculated when displayed.
- There is no final ruling in the first version.

## Open

- How assessments' reasoning and evidence are stored
- How foul type and point of contact are modeled
- How cases refer to players and teams
- Whether to archive past players
