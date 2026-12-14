-- CourtReview core tables (MySQL).
-- Parent tables come first, because a foreign key needs its target to exist.

CREATE TABLE game (
    game_id     CHAR(10)  PRIMARY KEY,          -- NBA game ID, kept as text for leading zeros
    game_date   DATE      NOT NULL,
    home_team   CHAR(3)   NOT NULL,
    away_team   CHAR(3)   NOT NULL,
    home_score  SMALLINT  NOT NULL,
    away_score  SMALLINT  NOT NULL,
    season      SMALLINT  NOT NULL,             -- 2025 means 2024-25
    is_playoff  BOOLEAN   NOT NULL
);

-- Supports two features:
-- 1. The case report's date-range filter (game_date >= / <=): a range scan
--    reads only the chosen dates instead of every game.
-- 2. The game drop-down on the add/edit form
--    (ORDER BY game_date DESC, game_id): the index is stored in that exact
--    order and holds every column the drop-down shows, so MySQL reads it
--    straight through with no sort and no table lookups.
CREATE INDEX idx_game_date ON game (game_date DESC, game_id, away_team, home_team);

CREATE TABLE incident_type (
    type_id    INT          AUTO_INCREMENT PRIMARY KEY,
    call_name  VARCHAR(40)  NOT NULL,           -- e.g. FOUL
    type_name  VARCHAR(60)  NOT NULL,           -- e.g. SHOOTING
    UNIQUE (call_name, type_name)               -- each pair is listed once
);

CREATE TABLE incident_case (
    case_id             INT         AUTO_INCREMENT PRIMARY KEY,
    game_id             CHAR(10)    NOT NULL,
    type_id             INT         NOT NULL,
    period              VARCHAR(3)  NOT NULL,   -- Q4, or Q5 and up for overtime
    time_remaining      VARCHAR(8)  NOT NULL,   -- mm:ss.t
    committing          VARCHAR(80),
    committing_team     CHAR(3),
    disadvantaged       VARCHAR(80),
    disadvantaged_team  CHAR(3),
    original_call       ENUM('Whistle', 'No whistle'),  -- NULL means unknown
    version             INT         NOT NULL DEFAULT 0,  -- +1 on every edit; stops lost updates
    FOREIGN KEY (game_id) REFERENCES game (game_id),
    FOREIGN KEY (type_id) REFERENCES incident_type (type_id)
);

CREATE TABLE review (
    review_id  INT          AUTO_INCREMENT PRIMARY KEY,
    case_id    INT          NOT NULL,
    reviewer   VARCHAR(80)  NOT NULL,
    verdict    ENUM('Correct', 'Incorrect') NOT NULL,
    reason     TEXT,
    CHECK (TRIM(reviewer) <> ''),
    -- deleting a case also deletes its reviews
    FOREIGN KEY (case_id) REFERENCES incident_case (case_id) ON DELETE CASCADE
);

-- Supports the verdict drop-down on the case report, which runs on every
-- visit (SELECT DISTINCT verdict FROM review). Without it MySQL reads all
-- reviews and builds a temporary table; with it, MySQL skips from one
-- verdict value to the next and reads only a few index entries.
CREATE INDEX idx_review_verdict ON review (verdict);

-- One-time login codes emailed to Purdue addresses. Only a hash is stored,
-- so a leaked table does not reveal working codes.
CREATE TABLE login_code (
    code_id     INT          AUTO_INCREMENT PRIMARY KEY,
    email       VARCHAR(254) NOT NULL,
    code_hash   CHAR(64)     NOT NULL,          -- HMAC-SHA256 of the code, in hex
    created_at  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    expires_at  DATETIME     NOT NULL,
    attempts    TINYINT      NOT NULL DEFAULT 0, -- wrong or right guesses so far
    used_at     DATETIME,                        -- NULL until the code logs someone in
    -- Supports login: finding an address's newest code, and counting its
    -- codes in the last hour for the resend limit.
    INDEX idx_login_email_time (email, created_at)
);
