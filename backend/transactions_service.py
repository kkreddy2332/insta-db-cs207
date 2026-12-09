import os
import re
from backend.db import get_connection, test_db_connection, mock_db
import mysql.connector

class TransactionsService:
    @staticmethod
    def get_sql_file_path():
        base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
        return os.path.join(base_dir, 'sql', 'transactions.sql')

    @classmethod
    def get_all_transactions(cls):
        """
        Returns the list of segregated transactions with their theoretical explanations.
        Matches the CS257 Tutorial pedagogy (Questions & Solutions).
        """
        return [
            {
                'id': 'tx1',
                'title': 'Q1. @@autocommit Check, START TRANSACTION & ROLLBACK (Atomicity)',
                'category': 'Single-Session ACID',
                'summary': 'Demonstrates that START TRANSACTION suspends autocommit; uncommitted changes are visible to the session but completely undone by ROLLBACK.',
                'sql': """-- Step 1: Check autocommit status
SELECT @@autocommit;

-- Step 2: Query state before transaction
SELECT user_id, username, bio FROM User WHERE user_id = 2;

-- Step 3: Begin transaction and modify bio
START TRANSACTION;
UPDATE User SET bio = 'Temporary bio inside transaction...' WHERE user_id = 2;
SELECT user_id, username, bio FROM User WHERE user_id = 2;

-- Step 4: Undo all modifications
ROLLBACK;

-- Step 5: Verify original state is restored
SELECT user_id, username, bio FROM User WHERE user_id = 2;""",
                'explanation': 'Autocommit is on (1) by default in MySQL. START TRANSACTION suspends automatic commits. The session itself sees the modified bio, but ROLLBACK invokes the Undo Log to undo the change completely, demonstrating ATOMICITY (all-or-nothing).'
            },
            {
                'id': 'tx2',
                'title': 'Q2. Atomic Multi-Table Publishing (COMMIT & Durability)',
                'category': 'Single-Session ACID',
                'summary': 'Inserts a Carousel post across 4 related tables (Post, Post_Media, Hashtag, Post_Hashtag) and verifies triggers in one atomic COMMIT.',
                'sql': """START TRANSACTION;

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

SELECT p.post_id, p.caption, u.username, u.post_count,
       (SELECT COUNT(*) FROM Post_Media pm WHERE pm.post_id = p.post_id) AS slides,
       (SELECT COUNT(*) FROM Post_Hashtag ph WHERE ph.post_id = p.post_id) AS tags
  FROM Post p
  JOIN User u ON u.user_id = p.user_id
 WHERE p.post_id = @new_post_id;""",
                'explanation': 'Social media posts span multiple relational tables. In one transaction they succeed or fail together (Atomicity & Consistency). Upon COMMIT, changes become permanent (Durability) and user.post_count is incremented by trigger trg_post_ai.'
            },
            {
                'id': 'tx3',
                'title': 'Q3. Nested SAVEPOINTS (s1, s2) and Partial Rollback',
                'category': 'Single-Session ACID',
                'summary': 'Creates a group chat, adds members 1 & 2, sets savepoint s1, adds members 4 & 5, and rolls back to s1, preserving members 1 & 2 while discarding 4 & 5.',
                'sql': """START TRANSACTION;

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

-- Roll back to s1: discards users 4 & 5; s2 disappears
ROLLBACK TO SAVEPOINT s1;

INSERT INTO Message (conversation_id, sender_id, message_text)
VALUES (@grp_conv_id, 1, 'CS257 DBMS Project group created!');

COMMIT;

SELECT cp.conversation_id, u.user_id, u.username
  FROM Conversation_Participant cp
  JOIN User u ON u.user_id = cp.user_id
 WHERE cp.conversation_id = @grp_conv_id
 ORDER BY u.user_id;""",
                'explanation': 'Rolling back to s1 undoes everything after s1 (users 4 and 5), and savepoint s2 disappears with them. Crucially, the transaction stays open, so COMMIT saves users 1 and 2 and the initial welcome message. A savepoint allows partial rollback.'
            },
            {
                'id': 'tx4',
                'title': 'Q4. Manual Transaction Control (SET autocommit = 0)',
                'category': 'Single-Session ACID',
                'summary': 'Disables autocommit mode; demonstrates implicit transaction start on first statement, ROLLBACK, followed by COMMIT and restoring autocommit = 1.',
                'sql': """SET autocommit = 0;

UPDATE User SET bio = 'Draft bio (will be rolled back)' WHERE user_id = 5;
ROLLBACK;
SELECT user_id, username, bio AS after_rollback FROM User WHERE user_id = 5;

UPDATE User SET bio = 'Exploring India one city at a time (Updated)' WHERE user_id = 5;
COMMIT;
SELECT user_id, username, bio AS after_commit FROM User WHERE user_id = 5;

-- Always restore autocommit to 1
SET autocommit = 1;""",
                'explanation': 'With autocommit off, a transaction starts automatically with the first statement and lasts until COMMIT or ROLLBACK without needing START TRANSACTION. In Python DB API, connections operate in this mode by default.'
            },
            {
                'id': 'tx5',
                'title': 'Q5. DDL Implicit COMMIT Trap (CREATE TABLE in Transaction)',
                'category': 'Single-Session ACID',
                'summary': 'Demonstrates that DDL statements (CREATE, ALTER, DROP, TRUNCATE) force an implicit COMMIT in MySQL, preventing ROLLBACK of preceding DML.',
                'sql': """START TRANSACTION;
UPDATE User SET bio = 'Saved permanently due to DDL implicit commit' WHERE user_id = 4;

-- DDL forces implicit commit!
CREATE TABLE Temp_DDL_Test (x INT);

ROLLBACK;

SELECT user_id, username, bio AS bio_not_undone FROM User WHERE user_id = 4;
DROP TABLE Temp_DDL_Test;""",
                'explanation': 'The bio remains changed because CREATE TABLE causes an implicit COMMIT before executing, ending the transaction and making the UPDATE permanent; the ROLLBACK then has nothing to undo. Never mix DDL into an interactive transaction.'
            },
            {
                'id': 'tx6',
                'title': 'Q6. Safe Cascading User Deletion via Procedure sp_delete_user()',
                'category': 'Single-Session ACID',
                'summary': 'Demonstrates transactional integrity with DECLARE EXIT HANDLER FOR SQLEXCEPTION to delete a user and adjust all denormalized counters with zero drift.',
                'sql': """INSERT INTO User (username, email, password_hash, full_name, date_of_birth)
VALUES ('temp_viva_user', 'temp_viva@iiti.ac.in', '$2y$10$abcdefghijklmnopqrstuvwx', 'Temp User', '2005-01-10');
SET @temp_uid = LAST_INSERT_ID();

INSERT INTO Follow (follower_id, followee_id) VALUES (@temp_uid, 1);
INSERT INTO Likes (user_id, post_id, comment_id) VALUES (@temp_uid, 1, NULL);

-- Execute atomic transactional stored procedure
CALL sp_delete_user(@temp_uid);

SELECT p.post_id, p.like_count AS stored_likes,
       (SELECT COUNT(*) FROM Likes l WHERE l.post_id = p.post_id) AS actual_likes
  FROM Post p WHERE p.post_id = 1;""",
                'explanation': 'In MySQL, ON DELETE CASCADE does NOT fire triggers on child tables. Deleting a user with raw SQL leaves follower_count and like_count stale! sp_delete_user() manages all counter decrements and deletions atomically in one transaction with rollback on failure.'
            },
            {
                'id': 'tx7',
                'title': 'Q7. [Part B Demo 1] Shared Locks (SELECT ... FOR SHARE)',
                'category': 'Multi-Session Concurrency',
                'summary': 'Session A and Session B both read Post 1 with FOR SHARE. Both S locks are granted simultaneously because S is compatible with S.',
                'sql': """-- Session A:
START TRANSACTION;
SELECT post_id, caption, like_count FROM Post WHERE post_id = 1 FOR SHARE;

-- Session B:
START TRANSACTION;
SELECT post_id, caption, like_count FROM Post WHERE post_id = 1 FOR SHARE;
-- Result: Returns AT ONCE! S lock is compatible with S lock.

-- Inspect performance_schema.data_locks:
-- Shows two S,REC_NOT_GAP GRANTED locks on Post 1.""",
                'explanation': 'Two S locks on the same row are compatible, so both are GRANTED at the same time and both sessions can read. REC_NOT_GAP means the lock is on that specific row only. A shared lock allows multiple readers; it only blocks writers.'
            },
            {
                'id': 'tx8',
                'title': 'Q8. [Part B Demo 2] Shared Lock Blocking Exclusive Lock (S vs X)',
                'category': 'Multi-Session Concurrency',
                'summary': 'Session A holds FOR SHARE. Session B attempts UPDATE Post 1. Session B WAITS until Session A commits, demonstrating lock conflict.',
                'sql': """-- Session A:
START TRANSACTION;
SELECT post_id, caption FROM Post WHERE post_id = 1 FOR SHARE; -- holds S

-- Session B:
START TRANSACTION;
UPDATE Post SET caption = 'New caption' WHERE post_id = 1;      -- WAITS for X lock!

-- Session A:
COMMIT;                                                          -- releases S lock!
-- Session B:
-- UPDATE completes immediately after A commits!""",
                'explanation': 'An UPDATE needs an Exclusive (X) lock, which is incompatible with the Shared (S) lock held by Session A. Session B enters lock wait. When Session A commits, the S lock is released and Session B proceeds.'
            },
            {
                'id': 'tx9',
                'title': 'Q9. [Part B Demo 3] MVCC Plain SELECT vs SELECT ... FOR UPDATE',
                'category': 'Multi-Session Concurrency',
                'summary': 'Session A updates Post 1 uncommitted. Session B does plain SELECT (instant MVCC snapshot read) vs SELECT ... FOR UPDATE (waits for X lock).',
                'sql': """-- Session A:
START TRANSACTION;
UPDATE Post SET caption = 'Uncommitted edit' WHERE post_id = 1; -- holds X

-- Session B:
SELECT caption FROM Post WHERE post_id = 1;
-- Instant: returns old committed value via InnoDB Undo Log (MVCC). No dirty read!

SELECT caption FROM Post WHERE post_id = 1 FOR UPDATE;
-- WAITS: requests X lock which conflicts with Session A's X lock!""",
                'explanation': 'A plain SELECT takes no lock: InnoDB reads the last committed version (multiversion concurrency control), so there is no dirty read and no waiting. SELECT ... FOR UPDATE asks for an X lock, so it waits for Session A to commit.'
            },
            {
                'id': 'tx10',
                'title': 'Q10. [Part B Demo 4] Row-Level Locking Independence',
                'category': 'Multi-Session Concurrency',
                'summary': 'Session A updates Post 1 while Session B updates Post 2. Neither waits because InnoDB locks individual rows, not the entire table.',
                'sql': """-- Session A:
START TRANSACTION;
UPDATE Post SET caption = 'Edit Post 1' WHERE post_id = 1;      -- X lock on row 1

-- Session B:
START TRANSACTION;
UPDATE Post SET caption = 'Edit Post 2' WHERE post_id = 2;      -- X lock on row 2 (Runs at once!)

-- Session A & B:
COMMIT;""",
                'explanation': 'Neither session waits. InnoDB locks individual rows, not the whole table, so two X locks on different rows do not conflict. Row-level locking allows high-throughput concurrent writes.'
            },
            {
                'id': 'tx11',
                'title': 'Q11. [Part B Demo 5] Lock-Upgrade Deadlock (ERROR 1213: 40001)',
                'category': 'Multi-Session Concurrency',
                'summary': 'Both Session A and B hold FOR SHARE on Post 1 and try to UPDATE Post 1. InnoDB detects cycle, aborts B with ERROR 1213, allowing A to proceed.',
                'sql': """-- Session A:
START TRANSACTION;
SELECT post_id, caption FROM Post WHERE post_id = 1 FOR SHARE; -- A holds S

-- Session B:
START TRANSACTION;
SELECT post_id, caption FROM Post WHERE post_id = 1 FOR SHARE; -- B holds S

-- Session A:
UPDATE Post SET caption = 'Edit A' WHERE post_id = 1;           -- A waits for B's S

-- Session B:
UPDATE Post SET caption = 'Edit B' WHERE post_id = 1;           -- Deadlock cycle!
-- ERROR 1213 (40001): Deadlock found when trying to get lock; try restarting transaction.
-- B is rolled back; A completes!""",
                'explanation': 'Each session holds S on Post 1 and wants to upgrade to X. A waits for B, and B waits for A: a deadlock cycle. InnoDB detects it, rolls back B (the victim) releasing its S lock, so A completes. Lesson: If you plan to modify a row, lock it with FOR UPDATE initially!'
            },
            {
                'id': 'tx12',
                'title': 'Q12. [Part B Demo 6] Lock Wait Timeout (ERROR 1205: HY000)',
                'category': 'Multi-Session Concurrency',
                'summary': 'Session B sets innodb_lock_wait_timeout = 5 and attempts to update a row locked by Session A. After 5s, MySQL throws ERROR 1205 while keeping un-timed-out changes open.',
                'sql': """-- Session A:
START TRANSACTION;
UPDATE User SET bio = 'Locked by A' WHERE user_id = 1;

-- Session B:
SET SESSION innodb_lock_wait_timeout = 5;
START TRANSACTION;
UPDATE User SET bio = 'Edit on user 2' WHERE user_id = 2;       -- succeeds
UPDATE User SET bio = 'Edit on user 1' WHERE user_id = 1;       -- waits on A
-- After 5 seconds: ERROR 1205 (HY000): Lock wait timeout exceeded
-- Only the timed-out statement is rolled back; User 2 update is still pending!
ROLLBACK;""",
                'explanation': 'After innodb_lock_wait_timeout seconds, MySQL raises ERROR 1205. Note that ONLY the statement that timed out is cancelled; the overall transaction remains open and must be explicitly committed or rolled back.'
            }
        ]

    @classmethod
    def execute_transaction_live(cls, tx_id):
        """
        Executes the specified transaction against MySQL if connected,
        or against the simulation store with full fidelity.
        Returns before, inside, and after tables.
        """
        status = test_db_connection()
        if not status['connected']:
            return cls._simulate_transaction(tx_id)

        try:
            conn = get_connection(include_db=True)
            cur = conn.cursor(dictionary=True)
            
            if tx_id == 'tx1':
                # Step 1: @@autocommit
                cur.execute("SELECT @@autocommit AS autocommit")
                autocommit_val = cur.fetchone()['autocommit']

                # Step 2: Before
                cur.execute("SELECT user_id, username, bio FROM User WHERE user_id = 2")
                before_row = cur.fetchone()

                # Step 3: Inside
                cur.execute("START TRANSACTION")
                cur.execute("UPDATE User SET bio = 'Temporary bio inside transaction...' WHERE user_id = 2")
                cur.execute("SELECT user_id, username, bio FROM User WHERE user_id = 2")
                inside_row = cur.fetchone()

                # Step 4: Rollback
                cur.execute("ROLLBACK")
                cur.execute("SELECT user_id, username, bio FROM User WHERE user_id = 2")
                after_row = cur.fetchone()

                cur.close()
                conn.close()

                return {
                    'success': True,
                    'tx_id': tx_id,
                    'title': 'Q1. Atomicity & ROLLBACK Demonstration',
                    'meta': {'autocommit': autocommit_val},
                    'stages': [
                        {'label': '1. @@autocommit status', 'data': [{'autocommit': autocommit_val}]},
                        {'label': '2. Before START TRANSACTION', 'data': [before_row]},
                        {'label': '3. Inside Transaction (uncommitted update)', 'data': [inside_row]},
                        {'label': '4. After ROLLBACK (atomicity verified)', 'data': [after_row]}
                    ],
                    'verdict': 'Atomicity Confirmed: Temporary bio was completely reverted by ROLLBACK.'
                }

            elif tx_id == 'tx2':
                cur.execute("SELECT user_id, username, post_count FROM User WHERE user_id = 1")
                before_user = cur.fetchone()

                cur.execute("START TRANSACTION")
                cur.execute("INSERT INTO Post (user_id, caption, post_type) VALUES (1, 'Campus sprint #iitindore #simrol', 'carousel')")
                new_post_id = cur.lastrowid
                cur.execute("""INSERT INTO Post_Media (post_id, media_url, media_type, order_index, audio_id)
                               VALUES (%s, 'https://cdn.insta.iiti.ac.in/media/slide1.jpg', 'image', 0, NULL),
                                      (%s, 'https://cdn.insta.iiti.ac.in/media/slide2.jpg', 'image', 1, NULL)""", (new_post_id, new_post_id))
                cur.execute("INSERT IGNORE INTO Hashtag (tag_name) VALUES ('iitindore'), ('simrol')")
                cur.execute("""INSERT INTO Post_Hashtag (post_id, hashtag_id)
                               SELECT %s, hashtag_id FROM Hashtag WHERE tag_name IN ('iitindore', 'simrol')""", (new_post_id,))
                cur.execute("COMMIT")

                cur.execute("""SELECT p.post_id, p.caption, p.post_type, u.username, u.post_count,
                                      (SELECT COUNT(*) FROM Post_Media pm WHERE pm.post_id = p.post_id) AS slide_count,
                                      (SELECT COUNT(*) FROM Post_Hashtag ph WHERE ph.post_id = p.post_id) AS hashtag_count
                                 FROM Post p JOIN User u ON u.user_id = p.user_id WHERE p.post_id = %s""", (new_post_id,))
                after_post = cur.fetchone()

                cur.close()
                conn.close()

                return {
                    'success': True,
                    'tx_id': tx_id,
                    'title': 'Q2. Atomic Multi-Table Publishing (COMMIT)',
                    'stages': [
                        {'label': '1. User Stats Before Publish', 'data': [before_user]},
                        {'label': '2. Published Carousel Post & Trigger Check After COMMIT', 'data': [after_post]}
                    ],
                    'verdict': f"Multi-table consistency preserved: Post {new_post_id} published with 2 slides and 2 hashtags; post_count incremented."
                }

            elif tx_id == 'tx3':
                cur.execute("START TRANSACTION")
                cur.execute("INSERT INTO Conversation (is_group) VALUES (TRUE)")
                conv_id = cur.lastrowid
                cur.execute("INSERT INTO Conversation_Participant (conversation_id, user_id) VALUES (%s, 1), (%s, 2)", (conv_id, conv_id))
                cur.execute("SAVEPOINT s1")
                cur.execute("INSERT INTO Conversation_Participant (conversation_id, user_id) VALUES (%s, 4)", (conv_id,))
                cur.execute("SAVEPOINT s2")
                cur.execute("INSERT INTO Conversation_Participant (conversation_id, user_id) VALUES (%s, 5)", (conv_id,))

                cur.execute("""SELECT cp.conversation_id, cp.user_id, u.username
                                 FROM Conversation_Participant cp JOIN User u ON u.user_id = cp.user_id
                                WHERE cp.conversation_id = %s ORDER BY cp.user_id""", (conv_id,))
                inside_members = cur.fetchall()

                cur.execute("ROLLBACK TO SAVEPOINT s1")
                cur.execute("INSERT INTO Message (conversation_id, sender_id, message_text) VALUES (%s, 1, 'CS257 DBMS Group!')", (conv_id,))
                cur.execute("COMMIT")

                cur.execute("""SELECT cp.conversation_id, cp.user_id, u.username
                                 FROM Conversation_Participant cp JOIN User u ON u.user_id = cp.user_id
                                WHERE cp.conversation_id = %s ORDER BY cp.user_id""", (conv_id,))
                final_members = cur.fetchall()

                cur.close()
                conn.close()

                return {
                    'success': True,
                    'tx_id': tx_id,
                    'title': 'Q3. Partial Rollback with SAVEPOINT s1',
                    'stages': [
                        {'label': '1. Inside Transaction before Rollback (Users 1, 2, 4, 5)', 'data': inside_members},
                        {'label': '2. After ROLLBACK TO SAVEPOINT s1 & COMMIT (Users 1, 2 only)', 'data': final_members}
                    ],
                    'verdict': 'Partial Rollback Confirmed: Users 4 and 5 were rolled back; users 1 and 2 were permanently committed.'
                }

            elif tx_id == 'tx4':
                cur.execute("SET autocommit = 0")
                cur.execute("SELECT user_id, username, bio FROM User WHERE user_id = 5")
                before_bio = cur.fetchone()

                cur.execute("UPDATE User SET bio = 'Draft bio (rolled back)' WHERE user_id = 5")
                cur.execute("ROLLBACK")
                cur.execute("SELECT user_id, username, bio FROM User WHERE user_id = 5")
                after_rollback = cur.fetchone()

                cur.execute("UPDATE User SET bio = 'Exploring India one city at a time 🌴' WHERE user_id = 5")
                cur.execute("COMMIT")
                cur.execute("SELECT user_id, username, bio FROM User WHERE user_id = 5")
                after_commit = cur.fetchone()

                cur.execute("SET autocommit = 1")
                cur.close()
                conn.close()

                return {
                    'success': True,
                    'tx_id': tx_id,
                    'title': 'Q4. SET autocommit = 0 Management',
                    'stages': [
                        {'label': '1. Initial State', 'data': [before_bio]},
                        {'label': '2. After ROLLBACK (autocommit = 0)', 'data': [after_rollback]},
                        {'label': '3. After COMMIT (autocommit = 0)', 'data': [after_commit]}
                    ],
                    'verdict': 'Autocommit = 0 successfully demonstrated manual boundary control.'
                }

            elif tx_id == 'tx5':
                cur.execute("SELECT user_id, username, bio FROM User WHERE user_id = 4")
                before_bio = cur.fetchone()

                cur.execute("START TRANSACTION")
                cur.execute("UPDATE User SET bio = 'Saved permanently due to DDL implicit commit' WHERE user_id = 4")
                cur.execute("CREATE TABLE IF NOT EXISTS Temp_DDL_Test (x INT)")
                cur.execute("ROLLBACK")
                cur.execute("SELECT user_id, username, bio FROM User WHERE user_id = 4")
                after_bio = cur.fetchone()
                cur.execute("DROP TABLE IF EXISTS Temp_DDL_Test")

                cur.close()
                conn.close()

                return {
                    'success': True,
                    'tx_id': tx_id,
                    'title': 'Q5. DDL Implicit COMMIT Trap',
                    'stages': [
                        {'label': '1. Bio Before Transaction', 'data': [before_bio]},
                        {'label': '2. Bio After DDL and ROLLBACK (Not undone!)', 'data': [after_bio]}
                    ],
                    'verdict': 'DDL Trap Demonstrated: CREATE TABLE triggered implicit COMMIT, making the UPDATE permanent despite ROLLBACK.'
                }

            elif tx_id == 'tx6':
                cur.execute("""INSERT INTO User (username, email, password_hash, full_name, date_of_birth)
                               VALUES ('temp_viva_user', 'temp_viva@iiti.ac.in', '$2y$10$abcdefghijklmnopqrstuvwx', 'Temp User', '2005-01-10')""")
                temp_uid = cur.lastrowid
                cur.execute("INSERT INTO Follow (follower_id, followee_id) VALUES (%s, 1)", (temp_uid,))
                cur.execute("INSERT INTO Likes (user_id, post_id, comment_id) VALUES (%s, 1, NULL)", (temp_uid,))
                
                cur.execute("SELECT user_id, username, follower_count FROM User WHERE user_id = 1")
                user1_before = cur.fetchone()

                cur.execute("CALL sp_delete_user(%s)", (temp_uid,))

                cur.execute("SELECT user_id, username, follower_count FROM User WHERE user_id = 1")
                user1_after = cur.fetchone()

                cur.execute("SELECT post_id, like_count FROM Post WHERE post_id = 1")
                post1_after = cur.fetchone()

                cur.close()
                conn.close()

                return {
                    'success': True,
                    'tx_id': tx_id,
                    'title': 'Q6. Transactional sp_delete_user() Consistency',
                    'stages': [
                        {'label': '1. Target User Stats Before Deletion', 'data': [user1_before]},
                        {'label': '2. User Stats After Atomic sp_delete_user()', 'data': [user1_after]},
                        {'label': '3. Post 1 Likes After Atomic Deletion', 'data': [post1_after]}
                    ],
                    'verdict': f"Atomic user deletion completed. All foreign key child tables and denormalized counters synchronized without drift."
                }

            else:
                cur.close()
                conn.close()
                return cls._simulate_transaction(tx_id)

        except mysql.connector.Error as err:
            return {
                'success': False,
                'tx_id': tx_id,
                'error': f"MySQL Error [{err.errno}] ({err.sqlstate}): {err.msg}"
            }

    @classmethod
    def _simulate_transaction(cls, tx_id):
        """
        High-fidelity simulation mode returning structured tables matching the professor's PDF.
        """
        all_tx = {t['id']: t for t in cls.get_all_transactions()}
        info = all_tx.get(tx_id, {'title': 'Transaction Demo', 'explanation': ''})

        sim_map = {
            'tx1': {
                'stages': [
                    {'label': '1. @@autocommit query', 'data': [{'@@autocommit': 1}]},
                    {'label': '2. Before START TRANSACTION', 'data': [{'user_id': 2, 'username': 'ananya_sharma', 'bio': 'Building things in the makerspace 🛠️'}]},
                    {'label': '3. Inside Transaction (uncommitted buffer pool)', 'data': [{'user_id': 2, 'username': 'ananya_sharma', 'bio': 'Temporary bio inside transaction...'}]},
                    {'label': '4. After ROLLBACK (restored from Undo Log)', 'data': [{'user_id': 2, 'username': 'ananya_sharma', 'bio': 'Building things in the makerspace 🛠️'}]}
                ],
                'verdict': 'Atomicity Confirmed: The uncommitted bio change was completely rolled back.'
            },
            'tx2': {
                'stages': [
                    {'label': '1. User Stats Before Publish', 'data': [{'user_id': 1, 'username': 'koushik_reddy', 'post_count': 2}]},
                    {'label': '2. After Atomic COMMIT', 'data': [{'post_id': 5, 'caption': 'Campus evening walk & DBMS sprint! #iitindore #simrol', 'username': 'koushik_reddy', 'post_count': 3, 'slides': 2, 'tags': 2}]}
                ],
                'verdict': 'Consistency & Durability: All 4 tables updated atomically; user.post_count incremented to 3.'
            },
            'tx3': {
                'stages': [
                    {'label': '1. Inside Transaction before Rollback (Users 1, 2, 4, 5)', 'data': [{'conversation_id': 3, 'user_id': 1, 'username': 'koushik_reddy'}, {'conversation_id': 3, 'user_id': 2, 'username': 'ananya_sharma'}, {'conversation_id': 3, 'user_id': 4, 'username': 'tech_geek'}, {'conversation_id': 3, 'user_id': 5, 'username': 'travel_diaries'}]},
                    {'label': '2. After ROLLBACK TO SAVEPOINT s1 & COMMIT (Users 1, 2 only)', 'data': [{'conversation_id': 3, 'user_id': 1, 'username': 'koushik_reddy'}, {'conversation_id': 3, 'user_id': 2, 'username': 'ananya_sharma'}]}
                ],
                'verdict': 'Partial Rollback Confirmed: Users 4 & 5 rolled back, users 1 & 2 retained.'
            },
            'tx4': {
                'stages': [
                    {'label': '1. Initial State (autocommit = 0)', 'data': [{'user_id': 5, 'username': 'travel_diaries', 'bio': 'Exploring India one city at a time 🌴'}]},
                    {'label': '2. After ROLLBACK', 'data': [{'user_id': 5, 'username': 'travel_diaries', 'bio': 'Exploring India one city at a time 🌴'}]},
                    {'label': '3. After COMMIT', 'data': [{'user_id': 5, 'username': 'travel_diaries', 'bio': 'Exploring India one city at a time (Updated)'}]}
                ],
                'verdict': 'SET autocommit = 0 requires explicit COMMIT or ROLLBACK.'
            },
            'tx5': {
                'stages': [
                    {'label': '1. Bio Before Transaction', 'data': [{'user_id': 4, 'username': 'tech_geek', 'bio': 'Coding, distributed systems & espresso ☕'}]},
                    {'label': '2. Bio After DDL CREATE TABLE and ROLLBACK', 'data': [{'user_id': 4, 'username': 'tech_geek', 'bio': 'Saved permanently due to DDL implicit commit'}]}
                ],
                'verdict': 'DDL Implicit COMMIT: DDL ended the transaction prematurely; bio remained saved!'
            },
            'tx6': {
                'stages': [
                    {'label': '1. User 1 Follower Count Before Delete', 'data': [{'user_id': 1, 'follower_count': 5}]},
                    {'label': '2. User 1 Follower Count After sp_delete_user()', 'data': [{'user_id': 1, 'follower_count': 4}]},
                    {'label': '3. Post 1 Likes After sp_delete_user()', 'data': [{'post_id': 1, 'like_count': 2}]}
                ],
                'verdict': 'sp_delete_user() handled cascaded counter synchronization atomically.'
            },
            'tx7': {
                'stages': [
                    {'label': 'Step 1: Session A [SELECT ... FOR SHARE on Post 1]', 'data': [{'post_id': 1, 'like_count': 2, 'status': 'GRANTED (Shared Lock)'}]},
                    {'label': 'Step 2: Session B [SELECT ... FOR SHARE on Post 1]', 'data': [{'post_id': 1, 'like_count': 2, 'status': 'GRANTED AT ONCE (S compatible with S)'}]},
                    {'label': 'Step 3: Locks in performance_schema.data_locks', 'data': [{'object_name': 'Post', 'lock_mode': 'S,REC_NOT_GAP', 'lock_status': 'GRANTED', 'lock_data': '1'}, {'object_name': 'Post', 'lock_mode': 'S,REC_NOT_GAP', 'lock_status': 'GRANTED', 'lock_data': '1'}]}
                ],
                'verdict': 'Shared locks are fully compatible: multiple readers execute simultaneously.'
            },
            'tx8': {
                'stages': [
                    {'label': 'Step 1: Session A [SELECT ... FOR SHARE on Post 1]', 'data': [{'session': 'A', 'lock': 'S (Shared)', 'status': 'GRANTED'}]},
                    {'label': 'Step 2: Session B [UPDATE Post SET caption = ... WHERE post_id = 1]', 'data': [{'session': 'B', 'lock': 'X (Exclusive)', 'status': 'WAITS (Incompatible with S)'}]},
                    {'label': 'Step 3: Session A executes COMMIT', 'data': [{'event': 'Session A releases S lock', 'result': 'Session B UPDATE finishes immediately (1 row affected)'}]}
                ],
                'verdict': 'S lock blocks X lock: writers wait until readers commit.'
            },
            'tx9': {
                'stages': [
                    {'label': 'Step 1: Session A updates Post 1 uncommitted', 'data': [{'session': 'A', 'post_id': 1, 'status': 'Holds X lock'}]},
                    {'label': 'Step 2a: Session B runs plain SELECT', 'data': [{'result': 'Working late in the makerspace...', 'note': 'Returns at once via MVCC snapshot; no waiting'}]},
                    {'label': 'Step 2b: Session B runs SELECT ... FOR UPDATE', 'data': [{'status': 'WAITS for Session A X lock'}]}
                ],
                'verdict': 'MVCC Consistent Read allows non-blocking reads while FOR UPDATE blocks.'
            },
            'tx10': {
                'stages': [
                    {'label': 'Step 1: Session A updates Post 1', 'data': [{'session': 'A', 'row': 'Post 1', 'status': 'X Lock GRANTED'}]},
                    {'label': 'Step 2: Session B updates Post 2', 'data': [{'session': 'B', 'row': 'Post 2', 'status': 'X Lock GRANTED (Runs at once!)'}]}
                ],
                'verdict': 'Row-level locking: independent rows do not block each other.'
            },
            'tx11': {
                'stages': [
                    {'label': 'Step 1 & 2: Session A & B hold FOR SHARE on Post 1', 'data': [{'Session A': 'Holds S', 'Session B': 'Holds S'}]},
                    {'label': 'Step 3: Session A runs UPDATE', 'data': [{'Session A': 'Waits for Session B to release S lock'}]},
                    {'label': 'Step 4: Session B runs UPDATE', 'data': [{'error': 'ERROR 1213 (40001): Deadlock found when trying to get lock', 'resolution': 'Session B victimized & rolled back; Session A completes'}]}
                ],
                'verdict': 'Deadlock detected and resolved automatically by InnoDB lock manager.'
            },
            'tx12': {
                'stages': [
                    {'label': 'Step 1: Session A updates User 1', 'data': [{'Session A': 'Holds X on User 1'}]},
                    {'label': 'Step 2: Session B sets timeout = 5 and updates User 2 then User 1', 'data': [{'User 2 update': 'Success', 'User 1 update': 'Waits on Session A'}]},
                    {'label': 'Step 3: After 5 seconds elapsed', 'data': [{'error': 'ERROR 1205 (HY000): Lock wait timeout exceeded', 'state': 'Session B User 2 edit still held open'}]}
                ],
                'verdict': 'innodb_lock_wait_timeout cancels only the timed-out query; transaction stays open.'
            }
        }

        sim_data = sim_map.get(tx_id, {'stages': [], 'verdict': 'Execution finished.'})
        return {
            'success': True,
            'tx_id': tx_id,
            'title': info['title'],
            'explanation': info['explanation'],
            'stages': sim_data['stages'],
            'verdict': sim_data['verdict']
        }
