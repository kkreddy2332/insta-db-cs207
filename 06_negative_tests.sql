-- =====================================================================
-- FILE 6 of the project:  06_negative_tests.sql
-- Instagram-style Backend — CS207 DBMS Project, IIT Indore
-- Target: MySQL 8.0.   Run AFTER 01_schema.sql, 02_triggers.sql,
--                      and 03_sample_data.sql.
--
-- WHAT THIS FILE DOES
--   Runs 32 automated NEGATIVE TESTS against all CHECK constraints,
--   UNIQUE/FOREIGN KEY rules, validation triggers, and sp_delete_user().
--
--   HOW IT WORKS:
--     * Every test attempts an INVALID operation that MUST be rejected.
--     * A CONTINUE HANDLER captures the exact SQLSTATE & error message.
--     * PASS = MySQL rejected the invalid write as expected.
--     * FAIL = MySQL unexpectedly allowed the invalid write.
--     * All tests run inside a rolled-back transaction (with an
--       ENGINE=MEMORY results table), leaving insta_db 100% untouched.
-- =====================================================================

USE insta_db;

DELIMITER $$

DROP PROCEDURE IF EXISTS sp_run_negative_tests$$
CREATE PROCEDURE sp_run_negative_tests()
BEGIN
    DECLARE v_caught TINYINT DEFAULT 0;
    DECLARE v_state  VARCHAR(10)  DEFAULT NULL;
    DECLARE v_msg    VARCHAR(255) DEFAULT NULL;
    DECLARE v_exp_story_id  INT DEFAULT NULL;
    DECLARE v_priv_story_id INT DEFAULT NULL;

    DECLARE CONTINUE HANDLER FOR SQLEXCEPTION
    BEGIN
        GET DIAGNOSTICS CONDITION 1
            v_state = RETURNED_SQLSTATE,
            v_msg   = MESSAGE_TEXT;
        SET v_caught = 1;
    END;

    -- MEMORY engine is non-transactional, so results survive ROLLBACK
    DROP TEMPORARY TABLE IF EXISTS tmp_neg_test_results;
    CREATE TEMPORARY TABLE tmp_neg_test_results (
        test_no       INT          NOT NULL,
        category      VARCHAR(30)  NOT NULL,
        rule_tested   VARCHAR(80)  NOT NULL,
        status        VARCHAR(10)  NOT NULL,
        sql_state     VARCHAR(10)  NULL,
        error_message VARCHAR(255) NULL
    ) ENGINE=MEMORY;

    START TRANSACTION;

    -- =================================================================
    -- GROUP A: SCHEMA CHECK, UNIQUE & COMPOSITE FK CONSTRAINTS
    -- =================================================================

    -- T01: Username shorter than 3 characters (chk_user_username_len)
    SET v_caught = 0; SET v_state = NULL; SET v_msg = NULL;
    INSERT INTO User (username, email, password_hash) VALUES ('ab', 'ab@iiti.ac.in', 'hash');
    INSERT INTO tmp_neg_test_results VALUES (1, 'CHECK', 'User: username length < 3', IF(v_caught,'PASS','FAIL'), v_state, v_msg);

    -- T02: Invalid username characters (chk_user_username_fmt)
    SET v_caught = 0; SET v_state = NULL; SET v_msg = NULL;
    INSERT INTO User (username, email, password_hash) VALUES ('bad user!', 'bad@iiti.ac.in', 'hash');
    INSERT INTO tmp_neg_test_results VALUES (2, 'CHECK', 'User: invalid username chars', IF(v_caught,'PASS','FAIL'), v_state, v_msg);

    -- T03: Invalid email format (chk_user_email_fmt)
    SET v_caught = 0; SET v_state = NULL; SET v_msg = NULL;
    INSERT INTO User (username, email, password_hash) VALUES ('valid_user', 'not-an-email', 'hash');
    INSERT INTO tmp_neg_test_results VALUES (3, 'CHECK', 'User: invalid email format', IF(v_caught,'PASS','FAIL'), v_state, v_msg);

    -- T04: Duplicate username (uq_user_username)
    SET v_caught = 0; SET v_state = NULL; SET v_msg = NULL;
    INSERT INTO User (username, email, password_hash) VALUES ('koushik_reddy', 'dup@iiti.ac.in', 'hash');
    INSERT INTO tmp_neg_test_results VALUES (4, 'UNIQUE', 'User: duplicate username', IF(v_caught,'PASS','FAIL'), v_state, v_msg);

    -- T05: Whitespace-only comment (chk_comment_text)
    SET v_caught = 0; SET v_state = NULL; SET v_msg = NULL;
    INSERT INTO Comment (post_id, user_id, comment_text) VALUES (1, 1, '     ');
    INSERT INTO tmp_neg_test_results VALUES (5, 'CHECK', 'Comment: blank comment_text', IF(v_caught,'PASS','FAIL'), v_state, v_msg);

    -- T06: Cross-post reply (composite FK fk_comment_parent)
    -- Comment 1 belongs to Post 1; replying to Comment 1 under Post 4 must fail
    SET v_caught = 0; SET v_state = NULL; SET v_msg = NULL;
    INSERT INTO Comment (post_id, user_id, parent_comment_id, comment_text) VALUES (4, 1, 1, 'Wrong post reply');
    INSERT INTO tmp_neg_test_results VALUES (6, 'COMPOSITE FK', 'Comment: reply to parent on different post', IF(v_caught,'PASS','FAIL'), v_state, v_msg);

    -- T07: Invalid hashtag format (uppercase / # symbol -> chk_tag_fmt)
    SET v_caught = 0; SET v_state = NULL; SET v_msg = NULL;
    INSERT INTO Hashtag (tag_name) VALUES ('#IITIndore');
    INSERT INTO tmp_neg_test_results VALUES (7, 'CHECK', 'Hashtag: uppercase or # symbol', IF(v_caught,'PASS','FAIL'), v_state, v_msg);

    -- T08: Blank message text (chk_message_text)
    SET v_caught = 0; SET v_state = NULL; SET v_msg = NULL;
    INSERT INTO Message (conversation_id, sender_id, message_text) VALUES (1, 1, '   ');
    INSERT INTO tmp_neg_test_results VALUES (8, 'CHECK', 'Message: blank message_text', IF(v_caught,'PASS','FAIL'), v_state, v_msg);

    -- =================================================================
    -- GROUP B: VALIDATION TRIGGERS (02_triggers.sql)
    -- =================================================================

    -- T09: Future date of birth (trg_user_bi)
    SET v_caught = 0; SET v_state = NULL; SET v_msg = NULL;
    INSERT INTO User (username, email, password_hash, date_of_birth)
    VALUES ('future_kid', 'future@iiti.ac.in', 'hash', DATE_ADD(CURDATE(), INTERVAL 1 YEAR));
    INSERT INTO tmp_neg_test_results VALUES (9, 'TRIGGER', 'trg_user_bi: future date_of_birth', IF(v_caught,'PASS','FAIL'), v_state, v_msg);

    -- T10: User under 13 years old (trg_user_bi)
    SET v_caught = 0; SET v_state = NULL; SET v_msg = NULL;
    INSERT INTO User (username, email, password_hash, date_of_birth)
    VALUES ('young_kid', 'young@iiti.ac.in', 'hash', DATE_SUB(CURDATE(), INTERVAL 10 YEAR));
    INSERT INTO tmp_neg_test_results VALUES (10, 'TRIGGER', 'trg_user_bi: user under 13 years old', IF(v_caught,'PASS','FAIL'), v_state, v_msg);

    -- T11: Self-follow (trg_follow_bi)
    SET v_caught = 0; SET v_state = NULL; SET v_msg = NULL;
    INSERT INTO Follow (follower_id, followee_id) VALUES (1, 1);
    INSERT INTO tmp_neg_test_results VALUES (11, 'TRIGGER', 'trg_follow_bi: self-follow rejected', IF(v_caught,'PASS','FAIL'), v_state, v_msg);

    -- T12: Re-pointing an existing follow edge (trg_follow_bu)
    SET v_caught = 0; SET v_state = NULL; SET v_msg = NULL;
    UPDATE Follow SET followee_id = 5 WHERE follower_id = 1 AND followee_id = 2;
    INSERT INTO tmp_neg_test_results VALUES (12, 'TRIGGER', 'trg_follow_bu: re-pointing follow edge', IF(v_caught,'PASS','FAIL'), v_state, v_msg);

    -- T13: Reverting accepted follow back to pending (trg_follow_bu)
    SET v_caught = 0; SET v_state = NULL; SET v_msg = NULL;
    UPDATE Follow SET status = 'pending' WHERE follower_id = 1 AND followee_id = 2;
    INSERT INTO tmp_neg_test_results VALUES (13, 'TRIGGER', 'trg_follow_bu: accepted -> pending', IF(v_caught,'PASS','FAIL'), v_state, v_msg);

    -- T14: Adding yourself to Close Friends (trg_close_friends_bi)
    SET v_caught = 0; SET v_state = NULL; SET v_msg = NULL;
    INSERT INTO Close_Friends (user_id, friend_id) VALUES (1, 1);
    INSERT INTO tmp_neg_test_results VALUES (14, 'TRIGGER', 'trg_close_friends_bi: self close friend', IF(v_caught,'PASS','FAIL'), v_state, v_msg);

    -- T15: Audio source_post_id is an image post, not a reel (trg_audio_bi)
    SET v_caught = 0; SET v_state = NULL; SET v_msg = NULL;
    INSERT INTO Audio (title, artist, source_post_id) VALUES ('Bad Sound', 'None', 1);
    INSERT INTO tmp_neg_test_results VALUES (15, 'TRIGGER', 'trg_audio_bi: source_post_id not a reel', IF(v_caught,'PASS','FAIL'), v_state, v_msg);

    -- T16: Attaching audio to a non-reel post (trg_post_media_bi)
    SET v_caught = 0; SET v_state = NULL; SET v_msg = NULL;
    INSERT INTO Post_Media (post_id, media_url, media_type, order_index, audio_id)
    VALUES (2, 'https://cdn.insta.iiti.ac.in/media/bad_audio.jpg', 'image', 5, 1);
    INSERT INTO tmp_neg_test_results VALUES (16, 'TRIGGER', 'trg_post_media_bi: audio on non-reel', IF(v_caught,'PASS','FAIL'), v_state, v_msg);

    -- T17: Video media inside an image post (trg_post_media_bi)
    SET v_caught = 0; SET v_state = NULL; SET v_msg = NULL;
    INSERT INTO Post_Media (post_id, media_url, media_type, order_index)
    VALUES (1, 'https://cdn.insta.iiti.ac.in/media/bad_vid.mp4', 'video', 1);
    INSERT INTO tmp_neg_test_results VALUES (17, 'TRIGGER', 'trg_post_media_bi: video on image post', IF(v_caught,'PASS','FAIL'), v_state, v_msg);

    -- T18: Second media item on a non-carousel post (trg_post_media_bi)
    SET v_caught = 0; SET v_state = NULL; SET v_msg = NULL;
    INSERT INTO Post_Media (post_id, media_url, media_type, order_index)
    VALUES (1, 'https://cdn.insta.iiti.ac.in/media/extra.jpg', 'image', 1);
    INSERT INTO tmp_neg_test_results VALUES (18, 'TRIGGER', 'trg_post_media_bi: >1 media on image post', IF(v_caught,'PASS','FAIL'), v_state, v_msg);

    -- T19: Moving a comment to another post (trg_comment_bu)
    SET v_caught = 0; SET v_state = NULL; SET v_msg = NULL;
    UPDATE Comment SET post_id = 4 WHERE comment_id = 1;
    INSERT INTO tmp_neg_test_results VALUES (19, 'TRIGGER', 'trg_comment_bu: moving comment to another post', IF(v_caught,'PASS','FAIL'), v_state, v_msg);

    -- T20: Like with neither post_id nor comment_id (trg_likes_bi)
    SET v_caught = 0; SET v_state = NULL; SET v_msg = NULL;
    INSERT INTO Likes (user_id, post_id, comment_id) VALUES (1, NULL, NULL);
    INSERT INTO tmp_neg_test_results VALUES (20, 'TRIGGER', 'trg_likes_bi: exclusive arc (both NULL)', IF(v_caught,'PASS','FAIL'), v_state, v_msg);

    -- T21: Like with BOTH post_id and comment_id (trg_likes_bi)
    SET v_caught = 0; SET v_state = NULL; SET v_msg = NULL;
    INSERT INTO Likes (user_id, post_id, comment_id) VALUES (1, 1, 1);
    INSERT INTO tmp_neg_test_results VALUES (21, 'TRIGGER', 'trg_likes_bi: exclusive arc (both NOT NULL)', IF(v_caught,'PASS','FAIL'), v_state, v_msg);

    -- T22: Editing Story timestamps (trg_story_bu)
    SET v_caught = 0; SET v_state = NULL; SET v_msg = NULL;
    UPDATE Story SET expires_at = DATE_ADD(expires_at, INTERVAL 1 DAY) WHERE story_id = 1;
    INSERT INTO tmp_neg_test_results VALUES (22, 'TRIGGER', 'trg_story_bu: changing story expires_at', IF(v_caught,'PASS','FAIL'), v_state, v_msg);

    -- T23: Story owner viewing their own story (trg_story_view_bi)
    SET v_caught = 0; SET v_state = NULL; SET v_msg = NULL;
    INSERT INTO Story_View (story_id, viewer_id) VALUES (1, 1);
    INSERT INTO tmp_neg_test_results VALUES (23, 'TRIGGER', 'trg_story_view_bi: owner viewing own story', IF(v_caught,'PASS','FAIL'), v_state, v_msg);

    -- T24: Non-Close-Friend viewing a Close Friends story (trg_story_view_bi)
    -- Story 2 belongs to user 2 (close_friends); user 3 is not in user 2's close friends
    SET v_caught = 0; SET v_state = NULL; SET v_msg = NULL;
    INSERT INTO Story_View (story_id, viewer_id) VALUES (2, 3);
    INSERT INTO tmp_neg_test_results VALUES (24, 'TRIGGER', 'trg_story_view_bi: non-close-friend view', IF(v_caught,'PASS','FAIL'), v_state, v_msg);

    -- T25: Viewing an expired story (trg_story_view_bi)
    -- Setup: insert a backdated story (created 48h ago -> expired 24h ago)
    INSERT INTO Story (user_id, media_url, visibility, created_at)
    VALUES (1, 'https://cdn.insta.iiti.ac.in/media/old_story.jpg', 'public', NOW() - INTERVAL 48 HOUR);
    SET v_exp_story_id = LAST_INSERT_ID();

    SET v_caught = 0; SET v_state = NULL; SET v_msg = NULL;
    INSERT INTO Story_View (story_id, viewer_id) VALUES (v_exp_story_id, 2);
    INSERT INTO tmp_neg_test_results VALUES (25, 'TRIGGER', 'trg_story_view_bi: viewing expired story', IF(v_caught,'PASS','FAIL'), v_state, v_msg);

    -- T26: Non-follower viewing a private account's story (trg_story_view_bi)
    -- Setup: user 4 (tech_geek) is private; user 5 does not follow user 4
    INSERT INTO Story (user_id, media_url, visibility)
    VALUES (4, 'https://cdn.insta.iiti.ac.in/media/priv_story.jpg', 'public');
    SET v_priv_story_id = LAST_INSERT_ID();

    SET v_caught = 0; SET v_state = NULL; SET v_msg = NULL;
    INSERT INTO Story_View (story_id, viewer_id) VALUES (v_priv_story_id, 5);
    INSERT INTO tmp_neg_test_results VALUES (26, 'TRIGGER', 'trg_story_view_bi: private story non-follower', IF(v_caught,'PASS','FAIL'), v_state, v_msg);

    -- T27: Highlight containing another user's story (trg_highlight_story_bi)
    -- Highlight 1 belongs to user 1; Story 2 belongs to user 2
    SET v_caught = 0; SET v_state = NULL; SET v_msg = NULL;
    INSERT INTO Highlight_Story (highlight_id, story_id) VALUES (1, 2);
    INSERT INTO tmp_neg_test_results VALUES (27, 'TRIGGER', 'trg_highlight_story_bi: foreign story in highlight', IF(v_caught,'PASS','FAIL'), v_state, v_msg);

    -- T28: Adding a 3rd participant to a 1:1 conversation (trg_conv_participant_bi)
    SET v_caught = 0; SET v_state = NULL; SET v_msg = NULL;
    INSERT INTO Conversation_Participant (conversation_id, user_id) VALUES (1, 3);
    INSERT INTO tmp_neg_test_results VALUES (28, 'TRIGGER', 'trg_conv_participant_bi: 3rd member in 1:1 chat', IF(v_caught,'PASS','FAIL'), v_state, v_msg);

    -- T29: Non-member sending a message in a conversation (trg_message_bi)
    SET v_caught = 0; SET v_state = NULL; SET v_msg = NULL;
    INSERT INTO Message (conversation_id, sender_id, message_text) VALUES (1, 3, 'Sneaking into DM');
    INSERT INTO tmp_neg_test_results VALUES (29, 'TRIGGER', 'trg_message_bi: non-member sending message', IF(v_caught,'PASS','FAIL'), v_state, v_msg);

    -- T30: Sender marking their own message as read (trg_message_read_bi)
    SET v_caught = 0; SET v_state = NULL; SET v_msg = NULL;
    INSERT INTO Message_Read (message_id, user_id) VALUES (1, 1);
    INSERT INTO tmp_neg_test_results VALUES (30, 'TRIGGER', 'trg_message_read_bi: sender reading own msg', IF(v_caught,'PASS','FAIL'), v_state, v_msg);

    -- T31: Non-member marking a message as read (trg_message_read_bi)
    SET v_caught = 0; SET v_state = NULL; SET v_msg = NULL;
    INSERT INTO Message_Read (message_id, user_id) VALUES (1, 3);
    INSERT INTO tmp_neg_test_results VALUES (31, 'TRIGGER', 'trg_message_read_bi: non-member reading msg', IF(v_caught,'PASS','FAIL'), v_state, v_msg);

    -- Roll back all temporary setup stories and any hypothetical leaked writes
    ROLLBACK;

    -- T32: Deleting a non-existent user via sp_delete_user (run outside outer TX)
    SET v_caught = 0; SET v_state = NULL; SET v_msg = NULL;
    CALL sp_delete_user(99999);
    INSERT INTO tmp_neg_test_results VALUES (32, 'PROCEDURE', 'sp_delete_user: non-existent user_id', IF(v_caught,'PASS','FAIL'), v_state, v_msg);

    -- Print full test report + summary
    SELECT test_no, category, rule_tested, status, sql_state, error_message
      FROM tmp_neg_test_results
     ORDER BY test_no;

    SELECT
        COUNT(*)                           AS total_tests,
        SUM(status = 'PASS')               AS passed,
        SUM(status = 'FAIL')               AS failed
      FROM tmp_neg_test_results;

    DROP TEMPORARY TABLE IF EXISTS tmp_neg_test_results;
END$$

DELIMITER ;

-- Execute the complete negative test suite
CALL sp_run_negative_tests();

-- =====================================================================
-- End of 06_negative_tests.sql
-- =====================================================================
