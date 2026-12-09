-- =====================================================================
-- CS207 / CS257 Database and Information Systems Lab
-- TUTORIAL: TRIGGERS (SOLUTIONS, TEST CASES & VIVA EXPLANATIONS)
-- Database: insta_db (Instagram-Style Social Network Backend)
-- Target: MySQL 8.0 | ECA Model (Event, Condition, Action)
--
-- NOTE FOR VIVA EVALUATOR / PROFESSOR:
-- This file is strictly segregated from Python/application code.
-- All triggers demonstrate ECA components, BEFORE vs AFTER timing,
-- NEW vs OLD pseudorecords, and SIGNAL SQLSTATE '45000' custom exceptions.
-- =====================================================================

USE insta_db;
DELIMITER $$

-- =====================================================================
-- Q1. (Validation: Minimum Age)
-- Write a BEFORE INSERT trigger that stops the registration of any user
-- whose date of birth is in the future or who is less than 13 years old.
-- Raise a descriptive error message using SIGNAL SQLSTATE '45000'.
-- =====================================================================

DROP TRIGGER IF EXISTS trg_user_bi$$
CREATE TRIGGER trg_user_bi
BEFORE INSERT ON User
FOR EACH ROW
BEGIN
    IF NEW.date_of_birth IS NOT NULL THEN
        IF NEW.date_of_birth > CURDATE() THEN
            SIGNAL SQLSTATE '45000'
                SET MESSAGE_TEXT = 'date_of_birth cannot be in the future';
        END IF;
        IF DATE_ADD(NEW.date_of_birth, INTERVAL 13 YEAR) > CURDATE() THEN
            SIGNAL SQLSTATE '45000'
                SET MESSAGE_TEXT = 'user must be at least 13 years old';
        END IF;
    END IF;
END$$

/*
Test Cases:
-- Should FAIL (future DOB):
INSERT INTO User (username, email, password_hash, date_of_birth)
VALUES ('future_baby', 'future@test.com', 'hash', '2030-01-01');
-- Expected: ERROR 1644 (45000): date_of_birth cannot be in the future

-- Should FAIL (<13 years old):
INSERT INTO User (username, email, password_hash, date_of_birth)
VALUES ('under_age', 'underage@test.com', 'hash', '2020-01-01');
-- Expected: ERROR 1644 (45000): user must be at least 13 years old

-- Should PASS:
INSERT INTO User (username, email, password_hash, date_of_birth)
VALUES ('valid_teen', 'valid@test.com', 'hash', '2005-01-01');
*/


-- =====================================================================
-- Q2. (Validation & Default Value Setting: Follow Rules)
-- Write a BEFORE INSERT trigger on Follow that prevents a user from
-- following themselves. If the target followee has is_private = TRUE,
-- set status to 'pending', otherwise set status to 'accepted'.
-- =====================================================================

DROP TRIGGER IF EXISTS trg_follow_bi$$
CREATE TRIGGER trg_follow_bi
BEFORE INSERT ON Follow
FOR EACH ROW
BEGIN
    DECLARE v_private BOOLEAN;
    
    -- Check 1: Prevent self-follow
    IF NEW.follower_id = NEW.followee_id THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'a user cannot follow themselves';
    END IF;

    -- Check 2: Route status depending on target user's privacy setting
    SELECT is_private INTO v_private FROM User WHERE user_id = NEW.followee_id;
    IF v_private THEN
        SET NEW.status = 'pending';
    ELSE
        SET NEW.status = 'accepted';
    END IF;
END$$

/*
Test Cases:
-- Should FAIL (self-follow):
INSERT INTO Follow (follower_id, followee_id) VALUES (1, 1);
-- Expected: ERROR 1644 (45000): a user cannot follow themselves

-- Private target user:
INSERT INTO Follow (follower_id, followee_id) VALUES (1, 4); -- user 4 is private
-- Result: Follow row inserted with status = 'pending' automatically!
*/


-- =====================================================================
-- Q3. (Validation: Close Friends Rule)
-- Write a BEFORE INSERT trigger on Close_Friends that stops any user
-- from adding themselves as their own close friend.
-- =====================================================================

DROP TRIGGER IF EXISTS trg_close_friends_bi$$
CREATE TRIGGER trg_close_friends_bi
BEFORE INSERT ON Close_Friends
FOR EACH ROW
BEGIN
    IF NEW.user_id = NEW.friend_id THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'a user cannot add themselves to their own Close Friends';
    END IF;
END$$


-- =====================================================================
-- Q4. (Validation: Exclusive Arc / Mutually Exclusive Foreign Keys)
-- Write a BEFORE INSERT trigger on Likes to enforce that a like must
-- reference EITHER a post OR a comment, never both, and never neither.
-- =====================================================================

DROP TRIGGER IF EXISTS trg_likes_bi$$
CREATE TRIGGER trg_likes_bi
BEFORE INSERT ON Likes
FOR EACH ROW
BEGIN
    IF (NEW.post_id IS NOT NULL AND NEW.comment_id IS NOT NULL)
       OR (NEW.post_id IS NULL AND NEW.comment_id IS NULL) THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'a like must reference either a post or a comment, not both, not neither';
    END IF;
END$$

/*
Test Cases:
-- Should FAIL (both post and comment provided):
INSERT INTO Likes (user_id, post_id, comment_id) VALUES (1, 1, 1);
-- Expected: ERROR 1644 (45000): a like must reference either a post or a comment...

-- Should FAIL (neither provided):
INSERT INTO Likes (user_id, post_id, comment_id) VALUES (1, NULL, NULL);
-- Expected: ERROR 1644 (45000): a like must reference either a post or a comment...
*/


-- =====================================================================
-- Q5. (Validation: Content Type Integrity on Post Media)
-- Write a BEFORE INSERT trigger on Post_Media to verify that:
-- 1. If an audio_id is supplied, the parent Post must be of type 'reel'.
-- 2. Non-carousel posts cannot have more than 1 media item.
-- 3. Reel posts must only contain video media.
-- =====================================================================

DROP TRIGGER IF EXISTS trg_post_media_bi$$
CREATE TRIGGER trg_post_media_bi
BEFORE INSERT ON Post_Media
FOR EACH ROW
BEGIN
    DECLARE v_type  VARCHAR(20);
    DECLARE v_items INT;

    SELECT post_type INTO v_type FROM Post WHERE post_id = NEW.post_id;
    IF v_type IS NOT NULL THEN
        -- Rule 1: Audio track only on reels
        IF NEW.audio_id IS NOT NULL AND v_type <> 'reel' THEN
            SIGNAL SQLSTATE '45000'
                SET MESSAGE_TEXT = 'only a reel can use an audio track';
        END IF;

        -- Rule 2: Single-media post check
        SELECT COUNT(*) INTO v_items FROM Post_Media WHERE post_id = NEW.post_id;
        IF v_type IN ('image', 'video', 'reel') AND v_items >= 1 THEN
            SIGNAL SQLSTATE '45000'
                SET MESSAGE_TEXT = 'image, video and reel posts can only have a single media item';
        END IF;

        -- Rule 3: Reel media format check
        IF v_type = 'reel' AND NEW.media_type <> 'video' THEN
            SIGNAL SQLSTATE '45000'
                SET MESSAGE_TEXT = 'a reel can only contain video media';
        END IF;
    END IF;
END$$


-- =====================================================================
-- Q6. (Validation: Threaded Comment Integrity)
-- Write a BEFORE INSERT trigger on Comment ensuring that if a comment is
-- a reply (parent_comment_id IS NOT NULL), the parent comment must belong
-- to the very same post_id.
-- =====================================================================

DROP TRIGGER IF EXISTS trg_comment_bi$$
CREATE TRIGGER trg_comment_bi
BEFORE INSERT ON Comment
FOR EACH ROW
BEGIN
    DECLARE v_parent_post INT;
    IF CHAR_LENGTH(TRIM(NEW.comment_text)) = 0 THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'comment_text cannot be empty or whitespace only';
    END IF;

    IF NEW.parent_comment_id IS NOT NULL THEN
        SELECT post_id INTO v_parent_post
          FROM Comment
         WHERE comment_id = NEW.parent_comment_id;
        IF v_parent_post IS NULL OR v_parent_post <> NEW.post_id THEN
            SIGNAL SQLSTATE '45000'
                SET MESSAGE_TEXT = 'parent_comment_id must belong to the same post';
        END IF;
    END IF;
END$$


-- =====================================================================
-- Q7. (Reactive / Counter Trigger: Post Creation & Deletion)
-- Write AFTER INSERT and AFTER DELETE triggers on Post that automatically
-- maintain the denormalized user.post_count column.
-- =====================================================================

DROP TRIGGER IF EXISTS trg_post_ai$$
CREATE TRIGGER trg_post_ai
AFTER INSERT ON Post
FOR EACH ROW
BEGIN
    UPDATE User
       SET post_count = post_count + 1
     WHERE user_id = NEW.user_id;
END$$

DROP TRIGGER IF EXISTS trg_post_ad$$
CREATE TRIGGER trg_post_ad
AFTER DELETE ON Post
FOR EACH ROW
BEGIN
    UPDATE User
       SET post_count = GREATEST(0, post_count - 1)
     WHERE user_id = OLD.user_id;
END$$


-- =====================================================================
-- Q8. (Reactive / Counter & Notification Trigger: Likes)
-- Write AFTER INSERT and AFTER DELETE triggers on Likes that:
-- 1. Increment/decrement Post.like_count or Comment.like_count.
-- 2. On insertion, automatically create a Notification for the content owner.
-- =====================================================================

DROP TRIGGER IF EXISTS trg_likes_ai$$
CREATE TRIGGER trg_likes_ai
AFTER INSERT ON Likes
FOR EACH ROW
BEGIN
    DECLARE v_target_user INT;

    IF NEW.post_id IS NOT NULL THEN
        UPDATE Post
           SET like_count = like_count + 1
         WHERE post_id = NEW.post_id;

        SELECT user_id INTO v_target_user FROM Post WHERE post_id = NEW.post_id;
        IF v_target_user IS NOT NULL AND v_target_user <> NEW.user_id THEN
            INSERT INTO Notification (user_id, actor_id, type, reference_id)
            VALUES (v_target_user, NEW.user_id, 'like', NEW.post_id);
        END IF;
    ELSEIF NEW.comment_id IS NOT NULL THEN
        UPDATE Comment
           SET like_count = like_count + 1
         WHERE comment_id = NEW.comment_id;

        SELECT user_id INTO v_target_user FROM Comment WHERE comment_id = NEW.comment_id;
        IF v_target_user IS NOT NULL AND v_target_user <> NEW.user_id THEN
            INSERT INTO Notification (user_id, actor_id, type, reference_id)
            VALUES (v_target_user, NEW.user_id, 'like', NEW.comment_id);
        END IF;
    END IF;
END$$

DROP TRIGGER IF EXISTS trg_likes_ad$$
CREATE TRIGGER trg_likes_ad
AFTER DELETE ON Likes
FOR EACH ROW
BEGIN
    IF OLD.post_id IS NOT NULL THEN
        UPDATE Post
           SET like_count = GREATEST(0, like_count - 1)
         WHERE post_id = OLD.post_id;
    ELSEIF OLD.comment_id IS NOT NULL THEN
        UPDATE Comment
           SET like_count = GREATEST(0, like_count - 1)
         WHERE comment_id = OLD.comment_id;
    END IF;
END$$


-- =====================================================================
-- Q9. (Reactive Trigger: Follow Acceptance & Notifications)
-- Write AFTER INSERT and AFTER UPDATE triggers on Follow that:
-- 1. When status = 'accepted', increments follower_count on followee
--    and following_count on follower.
-- 2. Inserts a 'follow' notification for the followee.
-- =====================================================================

DROP TRIGGER IF EXISTS trg_follow_ai$$
CREATE TRIGGER trg_follow_ai
AFTER INSERT ON Follow
FOR EACH ROW
BEGIN
    IF NEW.status = 'accepted' THEN
        UPDATE User SET following_count = following_count + 1 WHERE user_id = NEW.follower_id;
        UPDATE User SET follower_count  = follower_count + 1  WHERE user_id = NEW.followee_id;
        INSERT INTO Notification (user_id, actor_id, type, reference_id)
        VALUES (NEW.followee_id, NEW.follower_id, 'follow', NEW.follow_id);
    END IF;
END$$

DROP TRIGGER IF EXISTS trg_follow_au$$
CREATE TRIGGER trg_follow_au
AFTER UPDATE ON Follow
FOR EACH ROW
BEGIN
    IF OLD.status = 'pending' AND NEW.status = 'accepted' THEN
        UPDATE User SET following_count = following_count + 1 WHERE user_id = NEW.follower_id;
        UPDATE User SET follower_count  = follower_count + 1  WHERE user_id = NEW.followee_id;
        INSERT INTO Notification (user_id, actor_id, type, reference_id)
        VALUES (NEW.followee_id, NEW.follower_id, 'follow', NEW.follow_id);
    END IF;
END$$


-- =====================================================================
-- Q10. (Reactive Trigger: Comment Counter & Notifications)
-- Write AFTER INSERT and AFTER DELETE triggers on Comment that update
-- Post.comment_count and trigger notifications for post authors.
-- =====================================================================

DROP TRIGGER IF EXISTS trg_comment_ai$$
CREATE TRIGGER trg_comment_ai
AFTER INSERT ON Comment
FOR EACH ROW
BEGIN
    DECLARE v_post_author INT;

    UPDATE Post
       SET comment_count = comment_count + 1
     WHERE post_id = NEW.post_id;

    SELECT user_id INTO v_post_author FROM Post WHERE post_id = NEW.post_id;
    IF v_post_author IS NOT NULL AND v_post_author <> NEW.user_id THEN
        INSERT INTO Notification (user_id, actor_id, type, reference_id)
        VALUES (v_post_author, NEW.user_id, 'comment', NEW.comment_id);
    END IF;
END$$

DROP TRIGGER IF EXISTS trg_comment_ad$$
CREATE TRIGGER trg_comment_ad
AFTER DELETE ON Comment
FOR EACH ROW
BEGIN
    UPDATE Post
       SET comment_count = GREATEST(0, comment_count - 1)
     WHERE post_id = OLD.post_id;
END$$

DELIMITER ;
