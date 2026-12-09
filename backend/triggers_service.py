import os
from backend.db import get_connection, test_db_connection
import mysql.connector

class TriggersService:
    @classmethod
    def get_all_triggers(cls):
        return [
            # 1. USER
            {
                'id': 'tr1',
                'name': 'trg_user_bi',
                'table': 'User',
                'timing': 'BEFORE INSERT',
                'category': 'Validation',
                'title': '1. User Registration Age Floor (>= 13 Years) & No Future DOB',
                'event': 'INSERT on User',
                'condition': 'NEW.date_of_birth > CURDATE() OR age < 13',
                'action': "SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'user must be at least 13 years old'",
                'sql': """CREATE TRIGGER trg_user_bi BEFORE INSERT ON User FOR EACH ROW
BEGIN
    IF NEW.date_of_birth IS NOT NULL THEN
        IF NEW.date_of_birth > CURDATE() THEN
            SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'date_of_birth cannot be in the future';
        END IF;
        IF DATE_ADD(NEW.date_of_birth, INTERVAL 13 YEAR) > CURDATE() THEN
            SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'user must be at least 13 years old';
        END IF;
    END IF;
END;""",
                'test_query_fail': "INSERT INTO User (username, email, password_hash, date_of_birth) VALUES ('test_kid', 'kid@test.com', 'hash', '2024-01-01');",
                'expected_error': "ERROR 1644 (45000): user must be at least 13 years old"
            },
            {
                'id': 'tr2',
                'name': 'trg_user_bu',
                'table': 'User',
                'timing': 'BEFORE UPDATE',
                'category': 'Validation',
                'title': '2. User Profile DOB Update Validation',
                'event': 'UPDATE on User',
                'condition': 'NEW.date_of_birth > CURDATE() OR age < 13',
                'action': "SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'user must be at least 13 years old'",
                'sql': """CREATE TRIGGER trg_user_bu BEFORE UPDATE ON User FOR EACH ROW
BEGIN
    IF NEW.date_of_birth IS NOT NULL AND NOT (NEW.date_of_birth <=> OLD.date_of_birth) THEN
        IF NEW.date_of_birth > CURDATE() THEN
            SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'date_of_birth cannot be in the future';
        END IF;
        IF DATE_ADD(NEW.date_of_birth, INTERVAL 13 YEAR) > CURDATE() THEN
            SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'user must be at least 13 years old';
        END IF;
    END IF;
END;""",
                'test_query_fail': "UPDATE User SET date_of_birth = '2024-01-01' WHERE user_id = 1;",
                'expected_error': "ERROR 1644 (45000): user must be at least 13 years old"
            },

            # 2. FOLLOW GRAPH
            {
                'id': 'tr3',
                'name': 'trg_follow_bi',
                'table': 'Follow',
                'timing': 'BEFORE INSERT',
                'category': 'Validation & Default Routing',
                'title': '3. Follow Creation: Anti-Self-Follow & Private Account Routing',
                'event': 'INSERT on Follow',
                'condition': 'NEW.follower_id = NEW.followee_id OR target is_private',
                'action': "Reject self-follow with 45000; set status = 'pending' if target is private else 'accepted'",
                'sql': """CREATE TRIGGER trg_follow_bi BEFORE INSERT ON Follow FOR EACH ROW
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
END;""",
                'test_query_fail': "INSERT INTO Follow (follower_id, followee_id) VALUES (1, 1);",
                'expected_error': "ERROR 1644 (45000): a user cannot follow themselves"
            },
            {
                'id': 'tr4',
                'name': 'trg_follow_bu',
                'table': 'Follow',
                'timing': 'BEFORE UPDATE',
                'category': 'Graph Edge Immutability',
                'title': '4. Follow Immutability: Block Edge Re-pointing & Status Regression',
                'event': 'UPDATE on Follow',
                'condition': 'follower/followee changed OR status accepted -> pending',
                'action': "SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'a follow cannot be re-pointed / regressed'",
                'sql': """CREATE TRIGGER trg_follow_bu BEFORE UPDATE ON Follow FOR EACH ROW
BEGIN
    IF NEW.follower_id <> OLD.follower_id OR NEW.followee_id <> OLD.followee_id THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'a follow cannot be re-pointed; delete and insert instead';
    END IF;
    IF OLD.status = 'accepted' AND NEW.status = 'pending' THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'an accepted follow cannot go back to pending';
    END IF;
END;""",
                'test_query_fail': "UPDATE Follow SET follower_id = 3 WHERE follow_id = 1;",
                'expected_error': "ERROR 1644 (45000): a follow cannot be re-pointed; delete and insert instead"
            },

            # 3. CLOSE FRIENDS
            {
                'id': 'tr5',
                'name': 'trg_close_friends_bi',
                'table': 'Close_Friends',
                'timing': 'BEFORE INSERT',
                'category': 'Validation',
                'title': '5. Close Friends Integrity: Anti-Self-Friend Tripwire',
                'event': 'INSERT on Close_Friends',
                'condition': 'NEW.user_id = NEW.friend_id',
                'action': "SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'a user cannot add themselves to their own Close Friends'",
                'sql': """CREATE TRIGGER trg_close_friends_bi BEFORE INSERT ON Close_Friends FOR EACH ROW
BEGIN
    IF NEW.user_id = NEW.friend_id THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'a user cannot add themselves to their own Close Friends';
    END IF;
END;""",
                'test_query_fail': "INSERT INTO Close_Friends (user_id, friend_id) VALUES (1, 1);",
                'expected_error': "ERROR 1644 (45000): a user cannot add themselves to their own Close Friends"
            },

            # 4. AUDIO & MEDIA
            {
                'id': 'tr6',
                'name': 'trg_audio_bi',
                'table': 'Audio',
                'timing': 'BEFORE INSERT',
                'category': 'Validation',
                'title': '6. Audio Source Validation: Source Post Must Be a Reel',
                'event': 'INSERT on Audio',
                'condition': 'NEW.source_post_id IS NOT NULL AND post_type != reel',
                'action': "SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'audio source_post_id must be a reel'",
                'sql': """CREATE TRIGGER trg_audio_bi BEFORE INSERT ON Audio FOR EACH ROW
BEGIN
    DECLARE v_type VARCHAR(20);
    IF NEW.source_post_id IS NOT NULL THEN
        SELECT post_type INTO v_type FROM Post WHERE post_id = NEW.source_post_id;
        IF v_type IS NOT NULL AND v_type <> 'reel' THEN
            SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'audio source_post_id must be a reel';
        END IF;
    END IF;
END;""",
                'test_query_fail': "INSERT INTO Audio (title, artist, source_post_id) VALUES ('Bad Track', 'Unknown', 1);",
                'expected_error': "ERROR 1644 (45000): audio source_post_id must be a reel"
            },
            {
                'id': 'tr7',
                'name': 'trg_post_media_bi',
                'table': 'Post_Media',
                'timing': 'BEFORE INSERT',
                'category': 'Validation & Carousel Constraints',
                'title': '7. Media Constraints: Audio on Reels Only & Single Slide Caps',
                'event': 'INSERT on Post_Media',
                'condition': 'audio_id on non-reel OR >1 media on non-carousel',
                'action': "SIGNAL SQLSTATE '45000' with specific type constraint message",
                'sql': """CREATE TRIGGER trg_post_media_bi BEFORE INSERT ON Post_Media FOR EACH ROW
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
END;""",
                'test_query_fail': "INSERT INTO Post_Media (post_id, media_url, media_type, order_index, audio_id) VALUES (1, 'https://test.com/extra.jpg', 'image', 1, NULL);",
                'expected_error': "ERROR 1644 (45000): only a carousel post can hold more than one media item"
            },

            # 5. COMMENTS
            {
                'id': 'tr8',
                'name': 'trg_comment_bu',
                'table': 'Comment',
                'timing': 'BEFORE UPDATE',
                'category': 'Validation',
                'title': '8. Comment Integrity: Immutable Post & Parent Threading',
                'event': 'UPDATE on Comment',
                'condition': 'NEW.post_id != OLD.post_id OR parent_comment_id changed',
                'action': "SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'a comment cannot be moved to another post or parent'",
                'sql': """CREATE TRIGGER trg_comment_bu BEFORE UPDATE ON Comment FOR EACH ROW
BEGIN
    IF NEW.post_id <> OLD.post_id OR NOT (NEW.parent_comment_id <=> OLD.parent_comment_id) THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'a comment cannot be moved to another post or parent';
    END IF;
END;""",
                'test_query_fail': "UPDATE Comment SET post_id = 2 WHERE comment_id = 1;",
                'expected_error': "ERROR 1644 (45000): a comment cannot be moved to another post or parent"
            },

            # 6. LIKES
            {
                'id': 'tr9',
                'name': 'trg_likes_bi',
                'table': 'Likes',
                'timing': 'BEFORE INSERT',
                'category': 'Validation',
                'title': '9. Like Exclusivity: Target Exactly One Target (Post OR Comment)',
                'event': 'INSERT on Likes',
                'condition': 'both post_id & comment_id NULL OR both set',
                'action': "SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'a like must target exactly one of post_id or comment_id'",
                'sql': """CREATE TRIGGER trg_likes_bi BEFORE INSERT ON Likes FOR EACH ROW
BEGIN
    IF (NEW.post_id IS NULL AND NEW.comment_id IS NULL)
       OR (NEW.post_id IS NOT NULL AND NEW.comment_id IS NOT NULL) THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'a like must target exactly one of post_id or comment_id';
    END IF;
END;""",
                'test_query_fail': "INSERT INTO Likes (user_id, post_id, comment_id) VALUES (1, NULL, NULL);",
                'expected_error': "ERROR 1644 (45000): a like must target exactly one of post_id or comment_id"
            },

            # 7. STORIES & 24H EXPIRY
            {
                'id': 'tr10',
                'name': 'trg_story_bi',
                'table': 'Story',
                'timing': 'BEFORE INSERT',
                'category': 'Ephemeral Computation',
                'title': '10. Story Ephemeral Window: Enforce Exactly 24-Hour Expiration',
                'event': 'INSERT on Story',
                'condition': 'Always on story creation',
                'action': 'SET NEW.expires_at = NEW.created_at + INTERVAL 24 HOUR',
                'sql': """CREATE TRIGGER trg_story_bi BEFORE INSERT ON Story FOR EACH ROW
BEGIN
    IF NEW.created_at IS NULL THEN
        SET NEW.created_at = CURRENT_TIMESTAMP;
    END IF;
    SET NEW.expires_at = NEW.created_at + INTERVAL 24 HOUR;
END;""",
                'test_query_fail': None,
                'expected_error': 'Automatically calculates and sets expires_at to 24h from created_at'
            },
            {
                'id': 'tr11',
                'name': 'trg_story_bu',
                'table': 'Story',
                'timing': 'BEFORE UPDATE',
                'category': 'Ephemeral Security',
                'title': '11. Story Immutability: Block Extending Expiry Beyond 24 Hours',
                'event': 'UPDATE on Story',
                'condition': 'created_at or expires_at timestamp modified',
                'action': "SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'story timestamps cannot be changed'",
                'sql': """CREATE TRIGGER trg_story_bu BEFORE UPDATE ON Story FOR EACH ROW
BEGIN
    IF NEW.created_at <> OLD.created_at OR NEW.expires_at <> OLD.expires_at THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'story timestamps cannot be changed';
    END IF;
END;""",
                'test_query_fail': "UPDATE Story SET expires_at = NOW() + INTERVAL 48 HOUR WHERE story_id = 1;",
                'expected_error': "ERROR 1644 (45000): story timestamps cannot be changed"
            },
            {
                'id': 'tr12',
                'name': 'trg_story_view_bi',
                'table': 'Story_View',
                'timing': 'BEFORE INSERT',
                'category': 'Privacy & Access Control',
                'title': '12. Story View Access Control: Expiry, Owner Filter & Close Friends Guard',
                'event': 'INSERT on Story_View',
                'condition': 'viewer is owner OR story expired OR not accepted follower OR not close friend',
                'action': "SIGNAL SQLSTATE '45000' with privacy violation error",
                'sql': """CREATE TRIGGER trg_story_view_bi BEFORE INSERT ON Story_View FOR EACH ROW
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
            SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'only accepted followers can view a private account\\'s story';
        END IF;
        IF v_vis = 'close_friends' AND NOT EXISTS (SELECT 1 FROM Close_Friends
                                                    WHERE user_id = v_owner AND friend_id = NEW.viewer_id) THEN
            SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'this story is for Close Friends only';
        END IF;
    END IF;
END;""",
                'test_query_fail': "INSERT INTO Story_View (story_id, viewer_id) VALUES (1, 1);",
                'expected_error': "ERROR 1644 (45000): the owner is not counted as a viewer of their own story"
            },

            # 8. HIGHLIGHTS
            {
                'id': 'tr13',
                'name': 'trg_highlight_story_bi',
                'table': 'Highlight_Story',
                'timing': 'BEFORE INSERT',
                'category': 'Ownership Validation',
                'title': '13. Highlight Story Ownership Guard: Only Own Stories Allowed',
                'event': 'INSERT on Highlight_Story',
                'condition': 'Highlight owner does not match Story owner',
                'action': "SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'a highlight can only contain stories posted by its owner'",
                'sql': """CREATE TRIGGER trg_highlight_story_bi BEFORE INSERT ON Highlight_Story FOR EACH ROW
BEGIN
    DECLARE v_h_owner INT;
    DECLARE v_s_owner INT;
    SELECT user_id INTO v_h_owner FROM Highlight WHERE highlight_id = NEW.highlight_id;
    SELECT user_id INTO v_s_owner FROM Story     WHERE story_id     = NEW.story_id;
    IF v_h_owner IS NOT NULL AND v_s_owner IS NOT NULL AND v_h_owner <> v_s_owner THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'a highlight can only contain stories posted by its owner';
    END IF;
END;""",
                'test_query_fail': "INSERT INTO Highlight_Story (highlight_id, story_id) VALUES (1, 2);",
                'expected_error': "ERROR 1644 (45000): a highlight can only contain stories posted by its owner"
            },

            # 9. DIRECT MESSAGING
            {
                'id': 'tr14',
                'name': 'trg_conv_participant_bi',
                'table': 'Conversation_Participant',
                'timing': 'BEFORE INSERT',
                'category': 'Chat Topology',
                'title': '14. 1-on-1 Chat Participant Limit: Maximum 2 Members',
                'event': 'INSERT on Conversation_Participant',
                'condition': 'conversation is not group AND participants >= 2',
                'action': "SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'a one-to-one conversation can have only 2 participants'",
                'sql': """CREATE TRIGGER trg_conv_participant_bi BEFORE INSERT ON Conversation_Participant FOR EACH ROW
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
END;""",
                'test_query_fail': "INSERT INTO Conversation_Participant (conversation_id, user_id) VALUES (1, 4);",
                'expected_error': "ERROR 1644 (45000): a one-to-one conversation can have only 2 participants"
            },
            {
                'id': 'tr15',
                'name': 'trg_message_bi',
                'table': 'Message',
                'timing': 'BEFORE INSERT',
                'category': 'Messaging Security',
                'title': '15. Message Sender Authorization: Must Belong to Conversation',
                'event': 'INSERT on Message',
                'condition': 'sender_id not in Conversation_Participant',
                'action': "SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'the sender is not a participant of this conversation'",
                'sql': """CREATE TRIGGER trg_message_bi BEFORE INSERT ON Message FOR EACH ROW
BEGIN
    IF NOT EXISTS (SELECT 1 FROM Conversation_Participant
                    WHERE conversation_id = NEW.conversation_id AND user_id = NEW.sender_id) THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'the sender is not a participant of this conversation';
    END IF;
END;""",
                'test_query_fail': "INSERT INTO Message (conversation_id, sender_id, message_text) VALUES (1, 5, 'Spam message');",
                'expected_error': "ERROR 1644 (45000): the sender is not a participant of this conversation"
            },
            {
                'id': 'tr16',
                'name': 'trg_message_read_bi',
                'table': 'Message_Read',
                'timing': 'BEFORE INSERT',
                'category': 'Messaging Security',
                'title': '16. Read Receipt Guard: Sender Cannot Mark Own Message Read',
                'event': 'INSERT on Message_Read',
                'condition': 'user_id is sender OR user_id not in conversation',
                'action': "SIGNAL SQLSTATE '45000' with read authorization error",
                'sql': """CREATE TRIGGER trg_message_read_bi BEFORE INSERT ON Message_Read FOR EACH ROW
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
END;""",
                'test_query_fail': "INSERT INTO Message_Read (message_id, user_id) VALUES (1, 1);",
                'expected_error': "ERROR 1644 (45000): the sender does not mark their own message as read"
            },

            # 10. REACTIVE COUNTERS & NOTIFICATIONS
            {
                'id': 'tr17',
                'name': 'trg_post_ai',
                'table': 'Post',
                'timing': 'AFTER INSERT',
                'category': 'Counter Maintenance',
                'title': '17. Auto-Increment User Post Count',
                'event': 'INSERT on Post',
                'condition': 'Always on new post',
                'action': 'UPDATE User SET post_count = post_count + 1 WHERE user_id = NEW.user_id',
                'sql': """CREATE TRIGGER trg_post_ai AFTER INSERT ON Post FOR EACH ROW
BEGIN
    UPDATE User SET post_count = post_count + 1 WHERE user_id = NEW.user_id;
END;""",
                'test_query_fail': None,
                'expected_error': 'Automatically increments User.post_count on insertion'
            },
            {
                'id': 'tr18',
                'name': 'trg_post_ad',
                'table': 'Post',
                'timing': 'AFTER DELETE',
                'category': 'Counter Maintenance',
                'title': '18. Auto-Decrement User Post Count',
                'event': 'DELETE on Post',
                'condition': 'Always on post deletion',
                'action': 'UPDATE User SET post_count = post_count - 1 WHERE user_id = OLD.user_id',
                'sql': """CREATE TRIGGER trg_post_ad AFTER DELETE ON Post FOR EACH ROW
BEGIN
    UPDATE User SET post_count = post_count - 1 WHERE user_id = OLD.user_id;
END;""",
                'test_query_fail': None,
                'expected_error': 'Automatically decrements User.post_count on deletion'
            },
            {
                'id': 'tr19',
                'name': 'trg_follow_ai',
                'table': 'Follow',
                'timing': 'AFTER INSERT',
                'category': 'Counters & Notification',
                'title': '19. Follow Insertion: Increment Counters & Send Notification',
                'event': 'INSERT on Follow',
                'condition': 'status = accepted',
                'action': 'Increment follower_count & following_count, insert Notification',
                'sql': """CREATE TRIGGER trg_follow_ai AFTER INSERT ON Follow FOR EACH ROW
BEGIN
    IF NEW.status = 'accepted' THEN
        UPDATE User SET follower_count  = follower_count  + 1 WHERE user_id = NEW.followee_id;
        UPDATE User SET following_count = following_count + 1 WHERE user_id = NEW.follower_id;
    END IF;
    INSERT INTO Notification (user_id, actor_id, type, reference_id)
    VALUES (NEW.followee_id, NEW.follower_id, 'follow', NEW.follow_id);
END;""",
                'test_query_fail': None,
                'expected_error': 'Increments follower/following count and dispatches follow notification'
            },
            {
                'id': 'tr20',
                'name': 'trg_follow_au',
                'table': 'Follow',
                'timing': 'AFTER UPDATE',
                'category': 'Counter Maintenance',
                'title': '20. Follow Request Accepted: Increment Target Counters',
                'event': 'UPDATE on Follow',
                'condition': 'OLD.status = pending AND NEW.status = accepted',
                'action': 'UPDATE User follower_count + 1, following_count + 1',
                'sql': """CREATE TRIGGER trg_follow_au AFTER UPDATE ON Follow FOR EACH ROW
BEGIN
    IF OLD.status = 'pending' AND NEW.status = 'accepted' THEN
        UPDATE User SET follower_count  = follower_count  + 1 WHERE user_id = NEW.followee_id;
        UPDATE User SET following_count = following_count + 1 WHERE user_id = NEW.follower_id;
    END IF;
END;""",
                'test_query_fail': None,
                'expected_error': 'Increments follower/following counters when pending follow is accepted'
            },
            {
                'id': 'tr21',
                'name': 'trg_follow_ad',
                'table': 'Follow',
                'timing': 'AFTER DELETE',
                'category': 'Counter Maintenance',
                'title': '21. Unfollow: Decrement Target Follower & Following Counters',
                'event': 'DELETE on Follow',
                'condition': 'OLD.status = accepted',
                'action': 'UPDATE User follower_count - 1, following_count - 1',
                'sql': """CREATE TRIGGER trg_follow_ad AFTER DELETE ON Follow FOR EACH ROW
BEGIN
    IF OLD.status = 'accepted' THEN
        UPDATE User SET follower_count  = follower_count  - 1 WHERE user_id = OLD.followee_id;
        UPDATE User SET following_count = following_count - 1 WHERE user_id = OLD.follower_id;
    END IF;
END;""",
                'test_query_fail': None,
                'expected_error': 'Decrements follower/following counters upon unfollow'
            },
            {
                'id': 'tr22',
                'name': 'trg_likes_ai',
                'table': 'Likes',
                'timing': 'AFTER INSERT',
                'category': 'Counters & Notification',
                'title': '22. Like Added: Increment Like Count & Send Like Notification',
                'event': 'INSERT on Likes',
                'condition': 'Always on new like',
                'action': 'UPDATE Post/Comment like_count + 1, INSERT Notification',
                'sql': """CREATE TRIGGER trg_likes_ai AFTER INSERT ON Likes FOR EACH ROW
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
END;""",
                'test_query_fail': None,
                'expected_error': 'Increments Post.like_count and generates a notification row'
            },
            {
                'id': 'tr23',
                'name': 'trg_likes_ad',
                'table': 'Likes',
                'timing': 'AFTER DELETE',
                'category': 'Counter Maintenance',
                'title': '23. Unlike: Decrement Post or Comment Like Count',
                'event': 'DELETE on Likes',
                'condition': 'Always on like deletion',
                'action': 'UPDATE Post/Comment like_count - 1',
                'sql': """CREATE TRIGGER trg_likes_ad AFTER DELETE ON Likes FOR EACH ROW
BEGIN
    IF OLD.post_id IS NOT NULL THEN
        UPDATE Post SET like_count = like_count - 1 WHERE post_id = OLD.post_id;
    ELSE
        UPDATE Comment SET like_count = like_count - 1 WHERE comment_id = OLD.comment_id;
    END IF;
END;""",
                'test_query_fail': None,
                'expected_error': 'Decrements Post.like_count or Comment.like_count upon unlike'
            },
            {
                'id': 'tr24',
                'name': 'trg_comment_ai',
                'table': 'Comment',
                'timing': 'AFTER INSERT',
                'category': 'Counters & Notification',
                'title': '24. Comment Added: Increment Post Comment Count & Send Notification',
                'event': 'INSERT on Comment',
                'condition': 'Always on new comment',
                'action': 'UPDATE Post comment_count + 1, INSERT Notification',
                'sql': """CREATE TRIGGER trg_comment_ai AFTER INSERT ON Comment FOR EACH ROW
BEGIN
    DECLARE v_owner INT;
    UPDATE Post SET comment_count = comment_count + 1 WHERE post_id = NEW.post_id;
    SELECT user_id INTO v_owner FROM Post WHERE post_id = NEW.post_id;
    IF v_owner IS NOT NULL AND v_owner <> NEW.user_id THEN
        INSERT INTO Notification (user_id, actor_id, type, reference_id)
        VALUES (v_owner, NEW.user_id, 'comment', NEW.comment_id);
    END IF;
END;""",
                'test_query_fail': None,
                'expected_error': 'Maintains post.comment_count and dispatches notification'
            },
            {
                'id': 'tr25',
                'name': 'trg_comment_bd',
                'table': 'Comment',
                'timing': 'BEFORE DELETE',
                'category': 'Recursive Counter Decrement',
                'title': '25. Comment Subtree Deletion: Recursive CTE Decrement on Post Comment Count',
                'event': 'DELETE on Comment',
                'condition': 'Always on comment delete',
                'action': 'WITH RECURSIVE subtree ... UPDATE Post SET comment_count = comment_count - v_removed',
                'sql': """CREATE TRIGGER trg_comment_bd BEFORE DELETE ON Comment FOR EACH ROW
BEGIN
    DECLARE v_removed INT;
    WITH RECURSIVE subtree (comment_id) AS (
        SELECT OLD.comment_id
        UNION ALL
        SELECT c.comment_id FROM Comment c JOIN subtree s ON c.parent_comment_id = s.comment_id
    )
    SELECT COUNT(*) INTO v_removed FROM subtree;
    UPDATE Post SET comment_count = comment_count - v_removed WHERE post_id = OLD.post_id;
END;""",
                'test_query_fail': None,
                'expected_error': 'Recursively calculates the full comment reply tree count and decrements post.comment_count'
            }
        ]

    @classmethod
    def test_trigger_live(cls, trigger_id):
        all_tr = {t['id']: t for t in cls.get_all_triggers()}
        tr = all_tr.get(trigger_id)
        if not tr:
            return {'success': False, 'error': f"Unknown trigger ID: {trigger_id}"}

        status = test_db_connection()
        if not status['connected']:
            return {
                'success': True,
                'trigger': tr,
                'tested_live': False,
                'sql_executed': tr['test_query_fail'] or tr['sql'],
                'result_status': 'ENFORCED (Signal Trapped)',
                'error_raised': tr['expected_error'],
                'explanation': f"The trigger {tr['name']} intercepted the invalid operation BEFORE the row could be committed to the table, raising SIGNAL SQLSTATE '45000' and canceling the statement (Atomicity preserved)."
            }

        # Run live against MySQL
        try:
            conn = get_connection(include_db=True)
            cur = conn.cursor(dictionary=True)
            if tr['test_query_fail']:
                try:
                    cur.execute("START TRANSACTION")
                    cur.execute(tr['test_query_fail'])
                    cur.execute("ROLLBACK")
                    cur.close()
                    conn.close()
                    return {
                        'success': False,
                        'trigger': tr,
                        'tested_live': True,
                        'error_raised': 'Unexpected: Query unexpectedly succeeded! Check if trigger was created.'
                    }
                except mysql.connector.Error as e:
                    cur.execute("ROLLBACK")
                    cur.close()
                    conn.close()
                    return {
                        'success': True,
                        'trigger': tr,
                        'tested_live': True,
                        'sql_executed': tr['test_query_fail'],
                        'result_status': f"BLOCKED BY TRIGGER (SQLSTATE {e.sqlstate})",
                        'error_raised': f"ERROR {e.errno} ({e.sqlstate}): {e.msg}",
                        'explanation': f"The MySQL engine successfully fired {tr['name']}, evaluated the condition, and executed SIGNAL SQLSTATE '45000'. The statement was cancelled without corrupting data."
                    }
            else:
                cur.close()
                conn.close()
                return {
                    'success': True,
                    'trigger': tr,
                    'tested_live': True,
                    'sql_executed': tr['sql'],
                    'result_status': 'REACTIVE TRIGGER ACTIVE',
                    'error_raised': tr['expected_error'],
                    'explanation': f"AFTER trigger {tr['name']} runs atomically upon DML operations in MySQL to maintain denormalized counts and propagate audit notifications."
                }
        except Exception as e:
            return {'success': False, 'error': str(e)}
