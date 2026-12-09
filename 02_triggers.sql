-- =====================================================================
-- FILE 2 of the project:  02_triggers.sql (Optimized)
-- Instagram-style Backend — CS207 DBMS Project, IIT Indore
-- Target: MySQL 8.0.   Run AFTER 01_schema.sql and BEFORE 03_sample_data.sql.
-- =====================================================================

USE insta_db;
DELIMITER $$

-- =====================================================================
-- A. VALIDATION TRIGGERS
-- =====================================================================

-- A1. User: date of birth must be in the past and the user at least 13 ----
DROP TRIGGER IF EXISTS trg_user_bi$$
CREATE TRIGGER trg_user_bi BEFORE INSERT ON User FOR EACH ROW
BEGIN
    IF NEW.date_of_birth IS NOT NULL THEN
        IF NEW.date_of_birth > CURDATE() THEN
            SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'date_of_birth cannot be in the future';
        END IF;
        IF DATE_ADD(NEW.date_of_birth, INTERVAL 13 YEAR) > CURDATE() THEN
            SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'user must be at least 13 years old';
        END IF;
    END IF;
END$$

DROP TRIGGER IF EXISTS trg_user_bu$$
CREATE TRIGGER trg_user_bu BEFORE UPDATE ON User FOR EACH ROW
BEGIN
    IF NEW.date_of_birth IS NOT NULL AND NOT (NEW.date_of_birth <=> OLD.date_of_birth) THEN
        IF NEW.date_of_birth > CURDATE() THEN
            SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'date_of_birth cannot be in the future';
        END IF;
        IF DATE_ADD(NEW.date_of_birth, INTERVAL 13 YEAR) > CURDATE() THEN
            SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'user must be at least 13 years old';
        END IF;
    END IF;
END$$

-- A2. Follow: no self-follow; private accounts force 'pending' -------------
DROP TRIGGER IF EXISTS trg_follow_bi$$
CREATE TRIGGER trg_follow_bi BEFORE INSERT ON Follow FOR EACH ROW
BEGIN
    DECLARE v_private BOOLEAN;
    IF NEW.follower_id = NEW.followee_id THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'a user cannot follow themselves';
    END IF;
    SELECT is_private INTO v_private FROM User WHERE user_id = NEW.followee_id;
    IF v_private THEN
        SET NEW.status = 'pending';
    ELSE
        SET NEW.status = 'accepted';
    END IF;
END$$

-- A3. Follow: an edge cannot be re-pointed, and cannot go back to pending ---
DROP TRIGGER IF EXISTS trg_follow_bu$$
CREATE TRIGGER trg_follow_bu BEFORE UPDATE ON Follow FOR EACH ROW
BEGIN
    IF NEW.follower_id <> OLD.follower_id OR NEW.followee_id <> OLD.followee_id THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'a follow cannot be re-pointed; delete and insert instead';
    END IF;
    IF OLD.status = 'accepted' AND NEW.status = 'pending' THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'an accepted follow cannot go back to pending';
    END IF;
END$$

-- A4. Close_Friends: cannot add yourself ------------------------------------
DROP TRIGGER IF EXISTS trg_close_friends_bi$$
CREATE TRIGGER trg_close_friends_bi BEFORE INSERT ON Close_Friends FOR EACH ROW
BEGIN
    IF NEW.user_id = NEW.friend_id THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'a user cannot add themselves to their own Close Friends';
    END IF;
END$$

-- A5. Audio: the original source must be a reel ------------------------------
DROP TRIGGER IF EXISTS trg_audio_bi$$
CREATE TRIGGER trg_audio_bi BEFORE INSERT ON Audio FOR EACH ROW
BEGIN
    DECLARE v_type VARCHAR(20);
    IF NEW.source_post_id IS NOT NULL THEN
        SELECT post_type INTO v_type FROM Post WHERE post_id = NEW.source_post_id;
        IF v_type IS NOT NULL AND v_type <> 'reel' THEN
            SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'audio source_post_id must be a reel';
        END IF;
    END IF;
END$$

-- A6. Post_Media: media must be consistent with the post type ---------------
DROP TRIGGER IF EXISTS trg_post_media_bi$$
CREATE TRIGGER trg_post_media_bi BEFORE INSERT ON Post_Media FOR EACH ROW
BEGIN
    DECLARE v_type  VARCHAR(20);
    DECLARE v_items INT;
    SELECT post_type INTO v_type FROM Post WHERE post_id = NEW.post_id;
    IF v_type IS NOT NULL THEN
        IF NEW.audio_id IS NOT NULL AND v_type <> 'reel' THEN
            SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'only a reel can use an audio track';
        END IF;
        IF v_type = 'image' AND NEW.media_type <> 'image' THEN
            SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'an image post can only hold an image';
        END IF;
        IF v_type IN ('video','reel') AND NEW.media_type <> 'video' THEN
            SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'a video or reel post can only hold a video';
        END IF;
        IF v_type <> 'carousel' THEN
            SELECT COUNT(*) INTO v_items FROM Post_Media WHERE post_id = NEW.post_id;
            IF v_items >= 1 THEN
                SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'only a carousel post can hold more than one media item';
            END IF;
        END IF;
    END IF;
END$$

-- A7. Comment: the post and parent of a comment can never change ------------
DROP TRIGGER IF EXISTS trg_comment_bu$$
CREATE TRIGGER trg_comment_bu BEFORE UPDATE ON Comment FOR EACH ROW
BEGIN
    IF NEW.post_id <> OLD.post_id OR NOT (NEW.parent_comment_id <=> OLD.parent_comment_id) THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'a comment cannot be moved to another post or parent';
    END IF;
END$$

-- A8. Likes: EXACTLY ONE of post_id / comment_id must be set -----------------
DROP TRIGGER IF EXISTS trg_likes_bi$$
CREATE TRIGGER trg_likes_bi BEFORE INSERT ON Likes FOR EACH ROW
BEGIN
    IF (NEW.post_id IS NULL AND NEW.comment_id IS NULL)
       OR (NEW.post_id IS NOT NULL AND NEW.comment_id IS NOT NULL) THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'a like must target exactly one of post_id or comment_id';
    END IF;
END$$

-- A9. Story: expires_at is ALWAYS created_at + 24 hours ----------------------
DROP TRIGGER IF EXISTS trg_story_bi$$
CREATE TRIGGER trg_story_bi BEFORE INSERT ON Story FOR EACH ROW
BEGIN
    IF NEW.created_at IS NULL THEN
        SET NEW.created_at = CURRENT_TIMESTAMP;
    END IF;
    SET NEW.expires_at = NEW.created_at + INTERVAL 24 HOUR;
END$$

DROP TRIGGER IF EXISTS trg_story_bu$$
CREATE TRIGGER trg_story_bu BEFORE UPDATE ON Story FOR EACH ROW
BEGIN
    IF NEW.created_at <> OLD.created_at OR NEW.expires_at <> OLD.expires_at THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'story timestamps cannot be changed';
    END IF;
END$$

-- A10. Story_View: who is allowed to view a story ----------------------------
DROP TRIGGER IF EXISTS trg_story_view_bi$$
CREATE TRIGGER trg_story_view_bi BEFORE INSERT ON Story_View FOR EACH ROW
BEGIN
    DECLARE v_owner   INT;
    DECLARE v_expires TIMESTAMP;
    DECLARE v_vis     VARCHAR(20);
    DECLARE v_private BOOLEAN;
    SELECT user_id, expires_at, visibility INTO v_owner, v_expires, v_vis
      FROM Story WHERE story_id = NEW.story_id;
    IF v_owner IS NOT NULL THEN
        IF NEW.viewer_id = v_owner THEN
            SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'the owner is not counted as a viewer of their own story';
        END IF;
        IF v_expires <= NOW() THEN
            SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'this story has expired';
        END IF;
        SELECT is_private INTO v_private FROM User WHERE user_id = v_owner;
        IF v_private AND NOT EXISTS (SELECT 1 FROM Follow
                                      WHERE follower_id = NEW.viewer_id AND followee_id = v_owner
                                        AND status = 'accepted') THEN
            SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'only accepted followers can view a private account''s story';
        END IF;
        IF v_vis = 'close_friends' AND NOT EXISTS (SELECT 1 FROM Close_Friends
                                                    WHERE user_id = v_owner AND friend_id = NEW.viewer_id) THEN
            SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'this story is for Close Friends only';
        END IF;
    END IF;
END$$

-- A11. Highlight_Story: a highlight may only hold its OWNER's stories ---------
DROP TRIGGER IF EXISTS trg_highlight_story_bi$$
CREATE TRIGGER trg_highlight_story_bi BEFORE INSERT ON Highlight_Story FOR EACH ROW
BEGIN
    DECLARE v_h_owner INT;
    DECLARE v_s_owner INT;
    SELECT user_id INTO v_h_owner FROM Highlight WHERE highlight_id = NEW.highlight_id;
    SELECT user_id INTO v_s_owner FROM Story     WHERE story_id     = NEW.story_id;
    IF v_h_owner IS NOT NULL AND v_s_owner IS NOT NULL AND v_h_owner <> v_s_owner THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'a highlight can only contain stories posted by its owner';
    END IF;
END$$

-- A12. Conversation_Participant: a 1:1 chat has at most 2 members --------------
DROP TRIGGER IF EXISTS trg_conv_participant_bi$$
CREATE TRIGGER trg_conv_participant_bi BEFORE INSERT ON Conversation_Participant FOR EACH ROW
BEGIN
    DECLARE v_group   BOOLEAN;
    DECLARE v_members INT;
    SELECT is_group INTO v_group FROM Conversation WHERE conversation_id = NEW.conversation_id;
    IF v_group = FALSE THEN
        SELECT COUNT(*) INTO v_members FROM Conversation_Participant
         WHERE conversation_id = NEW.conversation_id;
        IF v_members >= 2 THEN
            SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'a one-to-one conversation can have only 2 participants';
        END IF;
    END IF;
END$$

-- A13. Message: the sender must be a member of the conversation ------------------
DROP TRIGGER IF EXISTS trg_message_bi$$
CREATE TRIGGER trg_message_bi BEFORE INSERT ON Message FOR EACH ROW
BEGIN
    IF NOT EXISTS (SELECT 1 FROM Conversation_Participant
                    WHERE conversation_id = NEW.conversation_id AND user_id = NEW.sender_id) THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'the sender is not a participant of this conversation';
    END IF;
END$$

-- A14. Message_Read: only a member who is not the sender can read a message -------
DROP TRIGGER IF EXISTS trg_message_read_bi$$
CREATE TRIGGER trg_message_read_bi BEFORE INSERT ON Message_Read FOR EACH ROW
BEGIN
    DECLARE v_conv   INT;
    DECLARE v_sender INT;
    SELECT conversation_id, sender_id INTO v_conv, v_sender
      FROM Message WHERE message_id = NEW.message_id;
    IF v_conv IS NOT NULL THEN
        IF NEW.user_id = v_sender THEN
            SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'the sender does not mark their own message as read';
        END IF;
        IF NOT EXISTS (SELECT 1 FROM Conversation_Participant
                        WHERE conversation_id = v_conv AND user_id = NEW.user_id) THEN
            SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'only a participant of the conversation can read its messages';
        END IF;
    END IF;
END$$

-- =====================================================================
-- B. COUNTER TRIGGERS & C. NOTIFICATIONS
-- =====================================================================

DROP TRIGGER IF EXISTS trg_post_ai$$
CREATE TRIGGER trg_post_ai AFTER INSERT ON Post FOR EACH ROW
BEGIN
    UPDATE User SET post_count = post_count + 1 WHERE user_id = NEW.user_id;
END$$

DROP TRIGGER IF EXISTS trg_post_ad$$
CREATE TRIGGER trg_post_ad AFTER DELETE ON Post FOR EACH ROW
BEGIN
    UPDATE User SET post_count = post_count - 1 WHERE user_id = OLD.user_id;
END$$

DROP TRIGGER IF EXISTS trg_follow_ai$$
CREATE TRIGGER trg_follow_ai AFTER INSERT ON Follow FOR EACH ROW
BEGIN
    IF NEW.status = 'accepted' THEN
        UPDATE User SET follower_count  = follower_count  + 1 WHERE user_id = NEW.followee_id;
        UPDATE User SET following_count = following_count + 1 WHERE user_id = NEW.follower_id;
    END IF;
    INSERT INTO Notification (user_id, actor_id, type, reference_id)
    VALUES (NEW.followee_id, NEW.follower_id, 'follow', NEW.follow_id);
END$$

DROP TRIGGER IF EXISTS trg_follow_au$$
CREATE TRIGGER trg_follow_au AFTER UPDATE ON Follow FOR EACH ROW
BEGIN
    IF OLD.status = 'pending' AND NEW.status = 'accepted' THEN
        UPDATE User SET follower_count  = follower_count  + 1 WHERE user_id = NEW.followee_id;
        UPDATE User SET following_count = following_count + 1 WHERE user_id = NEW.follower_id;
    END IF;
END$$

DROP TRIGGER IF EXISTS trg_follow_ad$$
CREATE TRIGGER trg_follow_ad AFTER DELETE ON Follow FOR EACH ROW
BEGIN
    IF OLD.status = 'accepted' THEN
        UPDATE User SET follower_count  = follower_count  - 1 WHERE user_id = OLD.followee_id;
        UPDATE User SET following_count = following_count - 1 WHERE user_id = OLD.follower_id;
    END IF;
END$$

DROP TRIGGER IF EXISTS trg_likes_ai$$
CREATE TRIGGER trg_likes_ai AFTER INSERT ON Likes FOR EACH ROW
BEGIN
    DECLARE v_owner INT;
    IF NEW.post_id IS NOT NULL THEN
        UPDATE Post SET like_count = like_count + 1 WHERE post_id = NEW.post_id;
        SELECT user_id INTO v_owner FROM Post WHERE post_id = NEW.post_id;
    ELSE
        UPDATE Comment SET like_count = like_count + 1 WHERE comment_id = NEW.comment_id;
        SELECT user_id INTO v_owner FROM Comment WHERE comment_id = NEW.comment_id;
    END IF;
    IF v_owner IS NOT NULL AND v_owner <> NEW.user_id THEN
        INSERT INTO Notification (user_id, actor_id, type, reference_id)
        VALUES (v_owner, NEW.user_id, 'like', NEW.like_id);
    END IF;
END$$

DROP TRIGGER IF EXISTS trg_likes_ad$$
CREATE TRIGGER trg_likes_ad AFTER DELETE ON Likes FOR EACH ROW
BEGIN
    IF OLD.post_id IS NOT NULL THEN
        UPDATE Post SET like_count = like_count - 1 WHERE post_id = OLD.post_id;
    ELSE
        UPDATE Comment SET like_count = like_count - 1 WHERE comment_id = OLD.comment_id;
    END IF;
END$$

DROP TRIGGER IF EXISTS trg_comment_ai$$
CREATE TRIGGER trg_comment_ai AFTER INSERT ON Comment FOR EACH ROW
BEGIN
    DECLARE v_owner INT;
    UPDATE Post SET comment_count = comment_count + 1 WHERE post_id = NEW.post_id;
    SELECT user_id INTO v_owner FROM Post WHERE post_id = NEW.post_id;
    IF v_owner IS NOT NULL AND v_owner <> NEW.user_id THEN
        INSERT INTO Notification (user_id, actor_id, type, reference_id)
        VALUES (v_owner, NEW.user_id, 'comment', NEW.comment_id);
    END IF;
END$$

DROP TRIGGER IF EXISTS trg_comment_bd$$
CREATE TRIGGER trg_comment_bd BEFORE DELETE ON Comment FOR EACH ROW
BEGIN
    DECLARE v_removed INT;
    WITH RECURSIVE subtree (comment_id) AS (
        SELECT OLD.comment_id
        UNION ALL
        SELECT c.comment_id FROM Comment c JOIN subtree s ON c.parent_comment_id = s.comment_id
    )
    SELECT COUNT(*) INTO v_removed FROM subtree;
    UPDATE Post SET comment_count = comment_count - v_removed WHERE post_id = OLD.post_id;
END$$

DELIMITER ;

-- =====================================================================
-- D. COMPANION ROUTINES
-- =====================================================================
DELIMITER $$

DROP PROCEDURE IF EXISTS sp_delete_user$$
CREATE PROCEDURE sp_delete_user(IN p_user_id INT)
BEGIN
    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        ROLLBACK;
        RESIGNAL;
    END;

    IF NOT EXISTS (SELECT 1 FROM User WHERE user_id = p_user_id) THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'sp_delete_user: user does not exist';
    END IF;

    START TRANSACTION;

    UPDATE User u JOIN Follow f ON f.followee_id = u.user_id
       SET u.follower_count = u.follower_count - 1
     WHERE f.follower_id = p_user_id AND f.status = 'accepted';

    UPDATE User u JOIN Follow f ON f.follower_id = u.user_id
       SET u.following_count = u.following_count - 1
     WHERE f.followee_id = p_user_id AND f.status = 'accepted';

    UPDATE Post p JOIN Likes l ON l.post_id = p.post_id
       SET p.like_count = p.like_count - 1
     WHERE l.user_id = p_user_id;

    UPDATE Comment c JOIN Likes l ON l.comment_id = c.comment_id
       SET c.like_count = c.like_count - 1
     WHERE l.user_id = p_user_id;

    UPDATE Post p
      JOIN (WITH RECURSIVE sub (comment_id, post_id) AS (
                SELECT comment_id, post_id FROM Comment WHERE user_id = p_user_id
                UNION
                SELECT c.comment_id, c.post_id FROM Comment c JOIN sub s ON c.parent_comment_id = s.comment_id
            )
            SELECT post_id, COUNT(*) AS n FROM sub GROUP BY post_id) x ON x.post_id = p.post_id
       SET p.comment_count = p.comment_count - x.n;

    DELETE FROM User WHERE user_id = p_user_id;

    COMMIT;
END$$

DROP PROCEDURE IF EXISTS sp_recalculate_counters$$
CREATE PROCEDURE sp_recalculate_counters()
BEGIN
    UPDATE User u SET
        u.follower_count  = (SELECT COUNT(*) FROM Follow f WHERE f.followee_id = u.user_id AND f.status = 'accepted'),
        u.following_count = (SELECT COUNT(*) FROM Follow f WHERE f.follower_id = u.user_id AND f.status = 'accepted'),
        u.post_count      = (SELECT COUNT(*) FROM Post p   WHERE p.user_id = u.user_id);
    UPDATE Post p SET
        p.like_count    = (SELECT COUNT(*) FROM Likes l   WHERE l.post_id = p.post_id),
        p.comment_count = (SELECT COUNT(*) FROM Comment c WHERE c.post_id = p.post_id);
    UPDATE Comment c SET
        c.like_count = (SELECT COUNT(*) FROM Likes l WHERE l.comment_id = c.comment_id);
END$$

DELIMITER ;
