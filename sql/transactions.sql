-- =====================================================================
-- CS207 / CS257 Database and Information Systems Lab
-- TUTORIAL: TRANSACTIONS (QUESTIONS, SOLUTIONS & VIVA EXPLANATIONS)
-- Database: insta_db (Instagram-Style Social Network Backend)
-- Engine: InnoDB (MySQL 8.0) | Strict Two-Phase Locking (Strict 2PL) & MVCC
--
-- NOTE FOR VIVA EVALUATOR / PROFESSOR:
-- This file is strictly segregated from Python/application code.
-- All transactions demonstrate ACID properties, isolation levels,
-- savepoints, locking mechanisms, and deadlock resolution in pure SQL.
-- =====================================================================

USE insta_db;

-- #####################################################################
-- PART A: SINGLE-SESSION TRANSACTIONS (ACID, SAVEPOINTS, DDL TRAP)
-- #####################################################################

-- =====================================================================
-- Q1. (Atomicity & Rollback)
-- Check whether autocommit is enabled. In a single transaction, update
-- the bio of user 2 ('ananya_sharma') to a draft message and view it inside
-- the transaction. Then execute ROLLBACK and display the bio again.
-- What do you observe?
-- =====================================================================

-- Step 1: Check autocommit status
SELECT @@autocommit;

-- Step 2: View current committed value before transaction
SELECT user_id, username, bio FROM User WHERE user_id = 2;

-- Step 3: Begin transaction, perform modification
START TRANSACTION;
UPDATE User
   SET bio = 'Draft bio: testing uncommitted state...'
 WHERE user_id = 2;

-- Step 4: Inspect value inside transaction (current session sees its own uncommitted write)
SELECT user_id, username, bio FROM User WHERE user_id = 2;

-- Step 5: Roll back all changes made in this transaction
ROLLBACK;

-- Step 6: Verify value after rollback (original value is completely restored)
SELECT user_id, username, bio FROM User WHERE user_id = 2;

/*
EXPLANATION:
- In MySQL, autocommit is 1 (ON) by default, meaning every single SQL
  statement is immediately committed to disk.
- Executing START TRANSACTION temporarily suspends autocommit for this session.
- The UPDATE modifies the in-memory InnoDB buffer pool and holds an exclusive (X) lock.
- The session itself reads its own uncommitted changes.
- ROLLBACK uses the InnoDB Undo Log to reverse every modification back to the
  last consistent state, guaranteeing ATOMICITY (all-or-nothing execution).
*/


-- =====================================================================
-- Q2. (Atomicity & Consistency with Multi-Table COMMIT)
-- Publish a complete Carousel post for user 1 ('koushik_reddy') having
-- 2 image slides and 2 hashtags ('iitindore', 'simrol') in ONE transaction.
-- Verify that all tables (Post, Post_Media, Hashtag, Post_Hashtag) are
-- updated consistently and user.post_count was incremented by trigger.
-- =====================================================================

-- Step 1: Inspect post count before publishing
SELECT user_id, username, post_count FROM User WHERE user_id = 1;

-- Step 2: Atomic multi-table insertion
START TRANSACTION;

INSERT INTO Post (user_id, caption, post_type)
VALUES (1, 'Sunset at IIT Indore campus! #iitindore #simrol', 'carousel');

SET @new_post_id = LAST_INSERT_ID();

INSERT INTO Post_Media (post_id, media_url, media_type, order_index, audio_id)
VALUES
    (@new_post_id, 'https://cdn.insta.iiti.ac.in/media/campus1.jpg', 'image', 0, NULL),
    (@new_post_id, 'https://cdn.insta.iiti.ac.in/media/campus2.jpg', 'image', 1, NULL);

INSERT IGNORE INTO Hashtag (tag_name)
VALUES ('iitindore'), ('simrol');

INSERT INTO Post_Hashtag (post_id, hashtag_id)
SELECT @new_post_id, hashtag_id
  FROM Hashtag
 WHERE tag_name IN ('iitindore', 'simrol');

COMMIT;

-- Step 3: Verify parent post, child media slides, hashtags, and user counter
SELECT p.post_id, p.caption, p.post_type, u.username, u.post_count,
       (SELECT COUNT(*) FROM Post_Media pm WHERE pm.post_id = p.post_id) AS slide_count,
       (SELECT COUNT(*) FROM Post_Hashtag ph WHERE ph.post_id = p.post_id) AS hashtag_count
  FROM Post p
  JOIN User u ON u.user_id = p.user_id
 WHERE p.post_id = @new_post_id;

/*
EXPLANATION:
- A real-world social media post spans multiple relational tables:
  Post (master), Post_Media (slides), Hashtag (lookup), and Post_Hashtag (association).
- If any insert fails (e.g., duplicate order_index or media constraint violation),
  the entire batch must fail together to prevent orphaned records.
- In addition, the trigger trg_post_ai executes automatically inside the transaction,
  incrementing user.post_count.
- Upon COMMIT, the changes are written to the Redo Log, guaranteeing DURABILITY.
*/


-- =====================================================================
-- Q3. (Partial Rollback using SAVEPOINTS)
-- Start a transaction to create a group chat. Insert users 1 and 2,
-- set savepoint s1, insert user 4, set savepoint s2, and insert user 5.
-- Then execute ROLLBACK TO SAVEPOINT s1, add the initial message, and COMMIT.
-- Which participants are retained?
-- =====================================================================

START TRANSACTION;

INSERT INTO Conversation (is_group) VALUES (TRUE);
SET @new_conv_id = LAST_INSERT_ID();

-- Add initial required participants
INSERT INTO Conversation_Participant (conversation_id, user_id)
VALUES (@new_conv_id, 1), (@new_conv_id, 2);

SAVEPOINT s1;

-- Tentatively invite user 4
INSERT INTO Conversation_Participant (conversation_id, user_id)
VALUES (@new_conv_id, 4);

SAVEPOINT s2;

-- Tentatively invite user 5
INSERT INTO Conversation_Participant (conversation_id, user_id)
VALUES (@new_conv_id, 5);

-- Inspect members inside transaction before rollback
SELECT cp.conversation_id, cp.user_id, u.username
  FROM Conversation_Participant cp
  JOIN User u ON u.user_id = cp.user_id
 WHERE cp.conversation_id = @new_conv_id;

-- Undo users 4 and 5 (reverts to s1; savepoint s2 is destroyed)
ROLLBACK TO SAVEPOINT s1;

-- Post first message in conversation
INSERT INTO Message (conversation_id, sender_id, message_text)
VALUES (@new_conv_id, 1, 'Welcome to the CS207 DBMS Project Group!');

COMMIT;

-- Verify final participants after COMMIT
SELECT cp.conversation_id, cp.user_id, u.username
  FROM Conversation_Participant cp
  JOIN User u ON u.user_id = cp.user_id
 WHERE cp.conversation_id = @new_conv_id;

/*
EXPLANATION:
- SAVEPOINT establishes a named marker within an active transaction.
- ROLLBACK TO SAVEPOINT s1 undoes all operations executed after s1.
- All subsequent savepoints (s2) are automatically erased.
- Crucially, the transaction remains OPEN: earlier statements (participants 1 and 2)
  and subsequent statements (the welcome Message) are successfully saved by COMMIT.
- A savepoint provides fine-grained partial rollback without aborting the entire work.
*/


-- =====================================================================
-- Q4. (Manual Transaction Management with SET autocommit = 0)
-- Turn autocommit OFF with SET autocommit = 0. Change the bio of user 5
-- to a draft and execute ROLLBACK. Then update the bio again and execute COMMIT.
-- Display the bio after each step, and finally restore SET autocommit = 1.
-- =====================================================================

-- Step 1: Turn off autocommit mode
SET autocommit = 0;

-- Step 2: First modification (transaction begins implicitly)
UPDATE User
   SET bio = 'Exploring the world (Draft - will rollback)'
 WHERE user_id = 5;

-- Undo change
ROLLBACK;

-- Inspect: shows original value
SELECT user_id, username, bio FROM User WHERE user_id = 5;

-- Step 3: Second modification
UPDATE User
   SET bio = 'Exploring India one city at a time 🌴 (Committed)'
 WHERE user_id = 5;

-- Make permanent
COMMIT;

-- Inspect: shows updated value
SELECT user_id, username, bio FROM User WHERE user_id = 5;

-- Step 4: Always restore autocommit to 1
SET autocommit = 1;

/*
EXPLANATION:
- When autocommit = 0, a transaction starts automatically on the very first
  DML statement and remains active until an explicit COMMIT or ROLLBACK.
- No START TRANSACTION is required.
- If a client disconnects without committing in this mode, InnoDB automatically
  rolls back all uncommitted changes and releases all locks.
*/


-- =====================================================================
-- Q5. (Implicit COMMIT Trap caused by DDL)
-- Start a transaction, update the bio of user 4, then execute a DDL
-- statement (CREATE TABLE Temp_Test). Then execute ROLLBACK.
-- Is the bio update undone? Why or why not?
-- =====================================================================

SELECT user_id, username, bio AS bio_before FROM User WHERE user_id = 4;

START TRANSACTION;

UPDATE User
   SET bio = 'Bio updated before DDL statement'
 WHERE user_id = 4;

-- DDL statement executes inside transaction block
CREATE TABLE Temp_DDL_Trap (
    temp_id INT PRIMARY KEY,
    note VARCHAR(50)
) ENGINE=InnoDB;

-- Attempt to roll back the bio update
ROLLBACK;

-- Inspect bio
SELECT user_id, username, bio AS bio_after_rollback FROM User WHERE user_id = 4;

-- Clean up test table
DROP TABLE IF EXISTS Temp_DDL_Trap;

/*
EXPLANATION:
- In MySQL / SQL standard, Data Definition Language (DDL) statements
  (CREATE TABLE, ALTER TABLE, DROP TABLE, TRUNCATE TABLE) cannot be rolled back.
- When MySQL encounters a DDL statement, it forces an IMPLICIT COMMIT on the
  current active transaction BEFORE executing the DDL.
- As a consequence, the UPDATE statement was already made permanent!
- When ROLLBACK was reached, there was no active transaction left to undo.
- Rule: NEVER mix DDL statements inside an interactive business transaction.
*/


-- =====================================================================
-- Q6. (Safe Cascading User Deletion via Transactional Stored Procedure)
-- Demonstrate atomic deletion of a user account and cleanup of all
-- dependent likes, comments, and follower/following counters using sp_delete_user().
-- =====================================================================

-- Step 1: Create a test user with engagements
INSERT INTO User (username, email, password_hash, full_name, date_of_birth)
VALUES ('test_delete_user', 'delete_me@iiti.ac.in', '$2y$10$abcdefghijklmnopqrstuvwx', 'Test Delete', '2004-05-10');

SET @del_user_id = LAST_INSERT_ID();

-- Follow user 1 and like post 1
INSERT INTO Follow (follower_id, followee_id, status) VALUES (@del_user_id, 1, 'accepted');
INSERT INTO Likes (user_id, post_id, comment_id) VALUES (@del_user_id, 1, NULL);

-- View user 1 stats before deletion
SELECT user_id, username, follower_count FROM User WHERE user_id = 1;
SELECT post_id, like_count FROM Post WHERE post_id = 1;

-- Step 2: Call transactional procedure
CALL sp_delete_user(@del_user_id);

-- Step 3: Verify test user is gone and user 1 counters were cleanly decremented
SELECT * FROM User WHERE user_id = @del_user_id;
SELECT user_id, username, follower_count FROM User WHERE user_id = 1;
SELECT post_id, like_count FROM Post WHERE post_id = 1;

/*
EXPLANATION:
- In MySQL, cascaded foreign-key deletes (ON DELETE CASCADE) do NOT fire
  triggers on child tables. If user was deleted with raw DELETE FROM User,
  follower_count and post.like_count would drift out of sync!
- sp_delete_user() encapsulates all counter decrements and row deletions inside
  an atomic transaction with a DECLARE EXIT HANDLER FOR SQLEXCEPTION.
- If any decrement or query errors, ROLLBACK is executed and RESIGNAL propagates
  the error, preserving 100% database consistency.
*/


-- #####################################################################
-- PART B: MULTI-SESSION LOCKING & CONCURRENCY (CS257 VIVA REFERENCE)
-- (Run using two simultaneous terminal sessions: Session A and Session B)
-- #####################################################################

/*
-------------------------------------------------------------------------
DEMO 1: Shared Locks (SELECT ... FOR SHARE) & performance_schema.data_locks
-------------------------------------------------------------------------
Step 1 [Session A]:
    START TRANSACTION;
    SELECT post_id, caption, like_count FROM Post WHERE post_id = 1 FOR SHARE;
    -- Result: Granted immediately. Holds Shared (S) lock on row 1.

Step 2 [Session B]:
    START TRANSACTION;
    SELECT post_id, caption, like_count FROM Post WHERE post_id = 1 FOR SHARE;
    -- Result: Returns AT ONCE! S lock is fully compatible with S lock.

Step 3 [Session C or Workbench]: Inspect active locks
    SELECT object_name, lock_mode, lock_status, lock_data
      FROM performance_schema.data_locks
     WHERE lock_type = 'RECORD';
    -- Result: Shows TWO rows for table Post: lock_mode 'S,REC_NOT_GAP', lock_status 'GRANTED'.

Step 4 [Session A & B]:
    COMMIT; -- In both sessions to release locks.

-------------------------------------------------------------------------
DEMO 2: Shared Lock (S) Blocking Exclusive Lock (X)
-------------------------------------------------------------------------
Step 1 [Session A]:
    START TRANSACTION;
    SELECT post_id, caption FROM Post WHERE post_id = 1 FOR SHARE;
    -- Session A holds S lock on Post 1.

Step 2 [Session B]:
    START TRANSACTION;
    UPDATE Post SET caption = 'New caption by Session B' WHERE post_id = 1;
    -- Result: WAITS! UPDATE requires an Exclusive (X) lock.
    -- S and X are incompatible. Session B is placed on wait queue.

Step 3 [Session A]:
    COMMIT;
    -- Result: Session A releases S lock.
    -- Instantly Session B's UPDATE completes (1 row affected)!

Step 4 [Session B]:
    ROLLBACK;

-------------------------------------------------------------------------
DEMO 3: Plain SELECT (MVCC Non-Locking Consistent Read) vs FOR UPDATE
-------------------------------------------------------------------------
Step 1 [Session A]:
    START TRANSACTION;
    UPDATE Post SET caption = 'Uncommitted draft title' WHERE post_id = 1;
    -- Session A holds X lock on row 1.

Step 2 [Session B]:
    -- Test 3a: Plain SELECT without locks
    SELECT caption FROM Post WHERE post_id = 1;
    -- Result: Instant! Does NOT wait!
    -- InnoDB reads the last committed snapshot using Undo Log (MVCC).
    -- No dirty read occurs.

    -- Test 3b: Locking SELECT
    SELECT caption FROM Post WHERE post_id = 1 FOR UPDATE;
    -- Result: WAITS! FOR UPDATE requests an X lock, which conflicts with A's X lock.

Step 3 [Session A]:
    COMMIT;
    -- Result: Step 3b completes and returns the newly committed caption.

Step 4 [Session B]:
    COMMIT;

-------------------------------------------------------------------------
DEMO 4: Row-Level Locking Independence (Different Rows Do Not Conflict)
-------------------------------------------------------------------------
Step 1 [Session A]:
    START TRANSACTION;
    UPDATE Post SET caption = 'Edit on Post 1' WHERE post_id = 1;
    -- Holds X lock on Post row 1.

Step 2 [Session B]:
    START TRANSACTION;
    UPDATE Post SET caption = 'Edit on Post 2' WHERE post_id = 2;
    -- Result: RUNS INSTANTLY!
    -- InnoDB implements row-level locking, NOT table-level locking.
    -- Changes to different rows proceed in parallel with full concurrency.

Step 3 [Session A & B]:
    ROLLBACK;

-------------------------------------------------------------------------
DEMO 5: Lock-Upgrade Deadlock (ERROR 1213: 40001)
-------------------------------------------------------------------------
Step 1 [Session A]:
    START TRANSACTION;
    SELECT post_id, caption FROM Post WHERE post_id = 1 FOR SHARE;
    -- A holds S lock on Post 1.

Step 2 [Session B]:
    START TRANSACTION;
    SELECT post_id, caption FROM Post WHERE post_id = 1 FOR SHARE;
    -- B also holds S lock on Post 1 (S compatible with S).

Step 3 [Session A]:
    UPDATE Post SET caption = 'Modified by Session A' WHERE post_id = 1;
    -- A wants to upgrade S -> X lock. Waits for B to release its S lock.

Step 4 [Session B]:
    UPDATE Post SET caption = 'Modified by Session B' WHERE post_id = 1;
    -- B also wants to upgrade S -> X lock. Waits for A to release its S lock.
    -- DEADLOCK DETECTED!
    -- MySQL InnoDB detects the wait-for cycle:
    -- ERROR 1213 (40001): Deadlock found when trying to get lock; try restarting transaction.
    -- Session B is chosen as victim and rolled back automatically.

Step 5 [Session A]:
    -- Session A's UPDATE now completes because B's lock was released.
    ROLLBACK;

-- LESSON FOR VIVA:
-- Never read a row with FOR SHARE if you plan to update it later!
-- Use SELECT ... FOR UPDATE right from the beginning to serialize access.

-------------------------------------------------------------------------
DEMO 6: Lock Wait Timeout (ERROR 1205: HY000)
-------------------------------------------------------------------------
Step 1 [Session A]:
    START TRANSACTION;
    UPDATE User SET bio = 'Locked by Session A' WHERE user_id = 1;
    -- Holds X lock on User 1.

Step 2 [Session B]:
    SET SESSION innodb_lock_wait_timeout = 5; -- Set timeout to 5 seconds
    START TRANSACTION;
    UPDATE User SET bio = 'Session B edit on User 2' WHERE user_id = 2; -- Succeeds
    UPDATE User SET bio = 'Session B attempts User 1' WHERE user_id = 1;
    -- After 5 seconds:
    -- ERROR 1205 (HY000): Lock wait timeout exceeded; try restarting transaction.
    -- CRITICAL POINT: Only the statement that timed out is cancelled!
    -- Session B's transaction is still active, and its edit on User 2 is still held.
    ROLLBACK; -- Must explicitly commit or rollback

Step 3 [Session A]:
    ROLLBACK;
*/
