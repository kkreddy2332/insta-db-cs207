-- =====================================================================
-- FILE 5 of the project:  05_transactions.sql
-- Instagram-style Backend — CS207/CS257 DBMS Project, IIT Indore
-- Target: MySQL 8.0.   Run AFTER 01_schema.sql, 02_triggers.sql,
--                      and 03_sample_data.sql.
--
-- ALIGNED WITH CS257 TRANSACTIONS TUTORIAL:
--   PART A (Single-Session — runs end-to-end automatically):
--     TX1. @@autocommit check + START TRANSACTION + ROLLBACK (Atomicity)
--     TX2. Multi-table COMMIT: Carousel post + media + hashtags (ACD)
--     TX3. Nested SAVEPOINTs (s1, s2) + ROLLBACK TO SAVEPOINT s1
--     TX4. SET autocommit = 0 -> ROLLBACK -> COMMIT -> SET autocommit = 1
--     TX5. Implicit COMMIT trap with DDL (CREATE TABLE inside a transaction)
--     TX6. Transactional procedure sp_delete_user() (zero counter drift)
--
--   PART B (Two-Session Locking & Concurrency — Viva Demo Reference):
--     DEMO 1. Shared locks (SELECT ... FOR SHARE) + performance_schema.data_locks
--     DEMO 2. S lock blocking X lock (FOR SHARE vs UPDATE)
--     DEMO 3. Plain SELECT (MVCC, no dirty read) vs SELECT ... FOR UPDATE
--     DEMO 4. Row-level locking (two different rows: no waiting)
--     DEMO 5. Deadlock (ERROR 1213): cross-row & FOR SHARE upgrade deadlock
--     DEMO 6. Lock wait timeout (innodb_lock_wait_timeout = 5 -> ERROR 1205)
-- =====================================================================

USE insta_db;

-- =====================================================================
-- PART A: SINGLE-SESSION TRANSACTIONS (RUNNABLE)
-- =====================================================================

-- TX1. Check @@autocommit, modify inside a transaction, then ROLLBACK ---
SELECT @@autocommit;

SELECT user_id, username, bio AS bio_before FROM User WHERE user_id = 2;

START TRANSACTION;
UPDATE User SET bio = 'Temporary bio inside transaction' WHERE user_id = 2;
SELECT user_id, username, bio AS bio_inside_tx FROM User WHERE user_id = 2;
ROLLBACK;

SELECT user_id, username, bio AS bio_after_rollback FROM User WHERE user_id = 2;


-- TX2. Atomicity & Consistency (COMMIT): Publish a Complete Carousel ----
START TRANSACTION;

INSERT INTO Post (user_id, caption, post_type)
VALUES (1, 'Campus evening walk & DBMS sprint! #iitindore #simrol', 'carousel');

SET @new_post_id = LAST_INSERT_ID();

INSERT INTO Post_Media (post_id, media_url, media_type, order_index, audio_id)
VALUES
    (@new_post_id, 'https://cdn.insta.iiti.ac.in/media/tx2_slide1.jpg', 'image', 0, NULL),
    (@new_post_id, 'https://cdn.insta.iiti.ac.in/media/tx2_slide2.jpg', 'image', 1, NULL);

INSERT IGNORE INTO Hashtag (tag_name) VALUES ('iitindore'), ('simrol');

INSERT INTO Post_Hashtag (post_id, hashtag_id)
SELECT @new_post_id, hashtag_id
  FROM Hashtag
 WHERE tag_name IN ('iitindore', 'simrol');

COMMIT;

SELECT p.post_id, p.post_type, u.username, u.post_count,
       (SELECT COUNT(*) FROM Post_Media pm WHERE pm.post_id = p.post_id) AS slides,
       (SELECT COUNT(*) FROM Post_Hashtag ph WHERE ph.post_id = p.post_id) AS tags
  FROM Post p
  JOIN User u ON u.user_id = p.user_id
 WHERE p.post_id = @new_post_id;


-- TX3. Nested SAVEPOINTs (s1, s2): Partial Rollback ---------------------
-- Rolling back to s1 undoes everything after s1 (and s2 disappears too).
START TRANSACTION;

INSERT INTO Conversation (is_group) VALUES (TRUE);
SET @grp_conv_id = LAST_INSERT_ID();

INSERT INTO Conversation_Participant (conversation_id, user_id)
VALUES (@grp_conv_id, 1), (@grp_conv_id, 2);
SAVEPOINT s1;

INSERT INTO Conversation_Participant (conversation_id, user_id)
VALUES (@grp_conv_id, 4);
SAVEPOINT s2;

INSERT INTO Conversation_Participant (conversation_id, user_id)
VALUES (@grp_conv_id, 5);

-- Undo users 4 and 5 (s2 is discarded), keeping users 1 and 2
ROLLBACK TO SAVEPOINT s1;

INSERT INTO Message (conversation_id, sender_id, message_text)
VALUES (@grp_conv_id, 1, 'CS257 DBMS Project group created!');

COMMIT;

SELECT cp.conversation_id, u.user_id, u.username
  FROM Conversation_Participant cp
  JOIN User u ON u.user_id = cp.user_id
 WHERE cp.conversation_id = @grp_conv_id
 ORDER BY u.user_id;


-- TX4. Turning autocommit OFF (SET autocommit = 0) ----------------------
-- With autocommit = 0, a transaction begins automatically on the first
-- statement without needing START TRANSACTION.
SET autocommit = 0;

UPDATE User SET bio = 'Draft bio (will be rolled back)' WHERE user_id = 5;
ROLLBACK;
SELECT user_id, username, bio AS after_rollback FROM User WHERE user_id = 5;

UPDATE User SET bio = 'Exploring India one city at a time (Updated)' WHERE user_id = 5;
COMMIT;
SELECT user_id, username, bio AS after_commit FROM User WHERE user_id = 5;

-- Always restore autocommit = 1 at the end
SET autocommit = 1;


-- TX5. DDL Implicit COMMIT Trap -----------------------------------------
-- CREATE TABLE / ALTER / DROP / TRUNCATE trigger an IMPLICIT COMMIT.
-- The UPDATE before CREATE TABLE becomes permanent and ROLLBACK cannot undo it.
START TRANSACTION;
UPDATE User SET bio = 'Saved permanently due to DDL implicit commit' WHERE user_id = 4;
CREATE TABLE Temp_DDL_Test (x INT);
ROLLBACK;

SELECT user_id, username, bio AS bio_not_undone FROM User WHERE user_id = 4;
DROP TABLE Temp_DDL_Test;


-- TX6. Safe User Deletion via Transactional Procedure -------------------
INSERT INTO User (username, email, password_hash, full_name, date_of_birth)
VALUES ('temp_viva_user', 'temp_viva@iiti.ac.in', '$2y$10$tempHashValue1234567890', 'Temp User', '2005-01-10');

SET @temp_uid = LAST_INSERT_ID();
INSERT INTO Follow (follower_id, followee_id) VALUES (@temp_uid, 1);
INSERT INTO Likes (user_id, post_id, comment_id) VALUES (@temp_uid, 1, NULL);

CALL sp_delete_user(@temp_uid);

SELECT p.post_id, p.like_count AS stored_likes,
       (SELECT COUNT(*) FROM Likes l WHERE l.post_id = p.post_id) AS actual_likes
  FROM Post p WHERE p.post_id = 1;


-- =====================================================================
-- PART B: TWO-SESSION LOCKING & CONCURRENCY DEMOS (CS257 VIVA GUIDE)
-- Open TWO MySQL terminals (Session A and Session B), run USE insta_db;
-- =====================================================================

/*
-- DEMO 1: Shared Locks (S + S = compatible) & Inspecting data_locks
-- [Session A]
--   START TRANSACTION;
--   SELECT post_id, like_count FROM Post WHERE post_id = 1 FOR SHARE;
-- [Session B]
--   START TRANSACTION;
--   SELECT post_id, like_count FROM Post WHERE post_id = 1 FOR SHARE;  -- returns at once!
-- [Session C - inspect locks]
--   SELECT object_name, lock_mode, lock_status, lock_data
--     FROM performance_schema.data_locks WHERE lock_type = 'RECORD';
--   (Shows two S,REC_NOT_GAP GRANTED locks on Post row 1)
-- [Session A & B]
--   COMMIT;

-- DEMO 2: Shared Lock vs Exclusive Lock (S + X = waits)
-- [Session A]
--   START TRANSACTION;
--   SELECT post_id, caption FROM Post WHERE post_id = 1 FOR SHARE;     -- holds S
-- [Session B]
--   START TRANSACTION;
--   UPDATE Post SET caption = 'Updated caption' WHERE post_id = 1;     -- WAITS for X
-- [Session A]
--   COMMIT;                                                            -- B completes at once!
-- [Session B]
--   ROLLBACK;

-- DEMO 3: Plain SELECT (MVCC, no dirty read) vs SELECT ... FOR UPDATE
-- [Session A]
--   START TRANSACTION;
--   UPDATE Post SET caption = 'Uncommitted edit' WHERE post_id = 1;    -- holds X
-- [Session B]
--   SELECT caption FROM Post WHERE post_id = 1;                        -- instant: old committed value
--   SELECT caption FROM Post WHERE post_id = 1 FOR UPDATE;             -- WAITS until A commits!
-- [Session A]
--   COMMIT;

-- DEMO 4: Row-Level Locking (Two different rows do NOT block each other)
-- [Session A]
--   START TRANSACTION;
--   UPDATE Post SET caption = 'Edit A' WHERE post_id = 1;              -- X lock on row 1
-- [Session B]
--   START TRANSACTION;
--   UPDATE Post SET caption = 'Edit B' WHERE post_id = 2;              -- runs at once! (X lock on row 2)
-- [Session A & B]
--   ROLLBACK;

-- DEMO 5: Deadlock (ERROR 1213) — Lock-Upgrade Deadlock with FOR SHARE
-- [Session A]
--   START TRANSACTION;
--   SELECT post_id, caption FROM Post WHERE post_id = 1 FOR SHARE;     -- A holds S
-- [Session B]
--   START TRANSACTION;
--   SELECT post_id, caption FROM Post WHERE post_id = 1 FOR SHARE;     -- B holds S
-- [Session A]
--   UPDATE Post SET caption = 'From A' WHERE post_id = 1;              -- waits for B's S
-- [Session B]
--   UPDATE Post SET caption = 'From B' WHERE post_id = 1;              -- ERROR 1213 Deadlock! B rolled back.
-- [Session A]
--   ROLLBACK;
-- (Lesson: if you read a row to update it, use FOR UPDATE, not FOR SHARE!)

-- DEMO 6: Lock Wait Timeout (ERROR 1205)
-- [Session A]
--   START TRANSACTION;
--   UPDATE User SET bio = 'Locked by A' WHERE user_id = 1;
-- [Session B]
--   SET SESSION innodb_lock_wait_timeout = 5;
--   START TRANSACTION;
--   UPDATE User SET bio = 'B edits user 2' WHERE user_id = 2;          -- succeeds
--   UPDATE User SET bio = 'B tries user 1' WHERE user_id = 1;          -- after 5s: ERROR 1205!
--   -- Only the timed-out statement is cancelled; B's edit to user 2 is still open!
--   ROLLBACK;
-- [Session A]
--   ROLLBACK;
*/
