-- Historical case search: shooting fouls the NBA judged incorrect, newest first.
SELECT c.case_id,
       g.game_date,
       CONCAT(g.away_team, ' @ ', g.home_team) AS matchup,
       c.period,
       c.time_remaining,
       c.committing,
       c.disadvantaged,
       c.original_call,
       r.verdict,
       r.reason
FROM incident_case AS c
JOIN game          AS g ON g.game_id = c.game_id
JOIN incident_type AS t ON t.type_id = c.type_id
JOIN review        AS r ON r.case_id = c.case_id
WHERE t.call_name = 'FOUL'
  AND t.type_name = 'SHOOTING'
  AND r.reviewer  = 'NBA L2M'
  AND r.verdict   = 'Incorrect'
ORDER BY g.game_date DESC, c.case_id
LIMIT 10;
