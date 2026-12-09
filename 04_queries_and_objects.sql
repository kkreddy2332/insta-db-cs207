-- =====================================================================
-- FILE 4 of the project:  04_queries_and_objects.sql
-- Instagram-style Backend — CS207 DBMS Project, IIT Indore
-- Target: MySQL 8.0.   Run AFTER 01_schema.sql, 02_triggers.sql,
--                      and 03_sample_data.sql.
--
-- WHAT THIS FILE CONTAINS
--   A. VIEWS (4)             — Security abstraction & reusable reporting
--   B. STORED FUNCTIONS (2)  — Reusable scalar business calculations
--   C. STORED PROCEDURES (3) — Parameterized app endpoints (feed, threads, DMs)
--   D. ANALYTICAL QUERIES (7)— Window functions, Recursive CTEs, Graph
--                              recommendations, Audit & EXPLAIN plans
--
-- All queries are compliant with MySQL 8.0 ONLY_FULL_GROUP_BY mode.
-- =====================================================================

USE insta_db;

-- =====================================================================
-- A. VIEWS
-- =====================================================================

-- A1. vw_public_user_profile: hides sensitive columns (password_hash, email, DOB)
CREATE OR REPLACE VIEW vw_public_user_profile AS
SELECT
    user_id,
    username,
    full_name,
    bio,
    is_private,
    is_verified,
    follower_count,
    following_count,
    post_count,
    created_at
FROM User;

-- A2. vw_active_stories: only non-expired stories with live view counts
CREATE OR REPLACE VIEW vw_active_stories AS
SELECT
    s.story_id,
    s.user_id,
    u.username,
    s.media_url,
    s.visibility,
    s.created_at,
    s.expires_at,
    COUNT(sv.id) AS view_count
FROM Story s
JOIN User u ON u.user_id = s.user_id
LEFT JOIN Story_View sv ON sv.story_id = s.story_id
WHERE s.expires_at > NOW()
GROUP BY
    s.story_id, s.user_id, u.username,
    s.media_url, s.visibility, s.created_at, s.expires_at;

-- A3. vw_post_engagement: unified post metrics (likes, comments, saves, media count)
CREATE OR REPLACE VIEW vw_post_engagement AS
SELECT
    p.post_id,
    p.user_id,
    u.username,
    p.post_type,
    p.caption,
    p.like_count,
    p.comment_count,
    COUNT(DISTINCT sp.id)      AS save_count,
    COUNT(DISTINCT pm.media_id) AS media_items,
    (p.like_count + 2 * p.comment_count + 3 * COUNT(DISTINCT sp.id)) AS engagement_score,
    p.created_at
FROM Post p
JOIN User u ON u.user_id = p.user_id
LEFT JOIN Saved_Post sp ON sp.post_id = p.post_id
LEFT JOIN Post_Media pm ON pm.post_id = p.post_id
GROUP BY
    p.post_id, p.user_id, u.username, p.post_type,
    p.caption, p.like_count, p.comment_count, p.created_at;

-- A4. vw_trending_hashtags: tags ranked by usage and total post likes
CREATE OR REPLACE VIEW vw_trending_hashtags AS
SELECT
    h.hashtag_id,
    h.tag_name,
    COUNT(ph.post_id)            AS post_usage_count,
    COALESCE(SUM(p.like_count), 0) AS total_likes_on_tag
FROM Hashtag h
LEFT JOIN Post_Hashtag ph ON ph.hashtag_id = h.hashtag_id
LEFT JOIN Post p          ON p.post_id = ph.post_id
GROUP BY h.hashtag_id, h.tag_name
ORDER BY post_usage_count DESC, total_likes_on_tag DESC;


-- =====================================================================
-- B. STORED FUNCTIONS
-- =====================================================================
DELIMITER $$

-- B1. fn_engagement_rate: average engagement % relative to follower count
DROP FUNCTION IF EXISTS fn_engagement_rate$$
CREATE FUNCTION fn_engagement_rate(p_user_id INT)
RETURNS DECIMAL(8,2)
READS SQL DATA
BEGIN
    DECLARE v_followers  INT DEFAULT 0;
    DECLARE v_engagement INT DEFAULT 0;

    SELECT follower_count INTO v_followers
      FROM User
     WHERE user_id = p_user_id;

    SELECT COALESCE(SUM(like_count + comment_count), 0) INTO v_engagement
      FROM Post
     WHERE user_id = p_user_id;

    IF v_followers IS NULL OR v_followers = 0 THEN
        RETURN 0.00;
    END IF;

    RETURN ROUND((v_engagement / v_followers) * 100, 2);
END$$

-- B2. fn_can_view_story: checks expiry, privacy, follow status & close friends
DROP FUNCTION IF EXISTS fn_can_view_story$$
CREATE FUNCTION fn_can_view_story(p_viewer_id INT, p_story_id INT)
RETURNS BOOLEAN
READS SQL DATA
BEGIN
    DECLARE v_owner   INT;
    DECLARE v_expires TIMESTAMP;
    DECLARE v_vis     VARCHAR(20);
    DECLARE v_private BOOLEAN;

    SELECT user_id, expires_at, visibility
      INTO v_owner, v_expires, v_vis
      FROM Story
     WHERE story_id = p_story_id;

    IF v_owner IS NULL OR v_expires <= NOW() THEN
        RETURN FALSE;
    END IF;

    -- Owner can always view their own active story
    IF p_viewer_id = v_owner THEN
        RETURN TRUE;
    END IF;

    SELECT is_private INTO v_private FROM User WHERE user_id = v_owner;

    IF v_private AND NOT EXISTS (
        SELECT 1 FROM Follow
         WHERE follower_id = p_viewer_id
           AND followee_id = v_owner
           AND status = 'accepted'
    ) THEN
        RETURN FALSE;
    END IF;

    IF v_vis = 'close_friends' AND NOT EXISTS (
        SELECT 1 FROM Close_Friends
         WHERE user_id = v_owner
           AND friend_id = p_viewer_id
    ) THEN
        RETURN FALSE;
    END IF;

    RETURN TRUE;
END$$

DELIMITER ;


-- =====================================================================
-- C. STORED PROCEDURES (Application Endpoints)
-- =====================================================================
DELIMITER $$

-- C1. sp_get_user_feed: personalized home feed (own posts + accepted followees)
DROP PROCEDURE IF EXISTS sp_get_user_feed$$
CREATE PROCEDURE sp_get_user_feed(
    IN p_user_id INT,
    IN p_limit   INT,
    IN p_offset  INT
)
BEGIN
    SELECT
        p.post_id,
        u.username,
        u.is_verified,
        p.post_type,
        p.caption,
        p.like_count,
        p.comment_count,
        EXISTS (
            SELECT 1 FROM Likes l
             WHERE l.post_id = p.post_id AND l.user_id = p_user_id
        ) AS liked_by_me,
        EXISTS (
            SELECT 1 FROM Saved_Post sp
             WHERE sp.post_id = p.post_id AND sp.user_id = p_user_id
        ) AS saved_by_me,
        p.created_at
    FROM Post p
    JOIN User u ON u.user_id = p.user_id
    WHERE p.user_id = p_user_id
       OR EXISTS (
            SELECT 1 FROM Follow f
             WHERE f.follower_id = p_user_id
               AND f.followee_id = p.user_id
               AND f.status = 'accepted'
          )
    ORDER BY p.created_at DESC, p.post_id DESC
    LIMIT p_limit OFFSET p_offset;
END$$

-- C2. sp_get_comment_thread: recursive CTE for nested replies on a post
DROP PROCEDURE IF EXISTS sp_get_comment_thread$$
CREATE PROCEDURE sp_get_comment_thread(IN p_post_id INT)
BEGIN
    WITH RECURSIVE comment_tree AS (
        -- Anchor: top-level comments
        SELECT
            c.comment_id,
            c.parent_comment_id,
            c.user_id,
            c.comment_text,
            c.like_count,
            c.created_at,
            0 AS depth,
            CAST(LPAD(c.comment_id, 6, '0') AS CHAR(500)) AS sort_path
        FROM Comment c
        WHERE c.post_id = p_post_id
          AND c.parent_comment_id IS NULL

        UNION ALL

        -- Recursive member: replies to comments in the tree
        SELECT
            c.comment_id,
            c.parent_comment_id,
            c.user_id,
            c.comment_text,
            c.like_count,
            c.created_at,
            ct.depth + 1 AS depth,
            CONCAT(ct.sort_path, '/', LPAD(c.comment_id, 6, '0')) AS sort_path
        FROM Comment c
        JOIN comment_tree ct ON c.parent_comment_id = ct.comment_id
        WHERE c.post_id = p_post_id
    )
    SELECT
        ct.comment_id,
        ct.parent_comment_id,
        ct.depth,
        u.username,
        CONCAT(REPEAT('  ', ct.depth), ct.comment_text) AS indented_comment,
        ct.like_count,
        ct.created_at
    FROM comment_tree ct
    JOIN User u ON u.user_id = ct.user_id
    ORDER BY ct.sort_path;
END$$

-- C3. sp_get_unread_messages: unread DMs for a user across all their chats
DROP PROCEDURE IF EXISTS sp_get_unread_messages$$
CREATE PROCEDURE sp_get_unread_messages(IN p_user_id INT)
BEGIN
    SELECT
        m.conversation_id,
        c.is_group,
        m.message_id,
        u.username AS sender_username,
        m.message_text,
        m.sent_at
    FROM Conversation_Participant cp
    JOIN Conversation c ON c.conversation_id = cp.conversation_id
    JOIN Message m      ON m.conversation_id = cp.conversation_id
    JOIN User u         ON u.user_id = m.sender_id
    LEFT JOIN Message_Read mr
           ON mr.message_id = m.message_id
          AND mr.user_id = p_user_id
    WHERE cp.user_id = p_user_id
      AND m.sender_id <> p_user_id
      AND mr.message_id IS NULL
    ORDER BY m.sent_at ASC;
END$$

DELIMITER ;


-- =====================================================================
-- D. ANALYTICAL & CORE QUERIES (Demo Calls + MySQL 8.0 Features)
-- =====================================================================

-- Q1. Window Functions: Rank each user's posts by engagement + running likes
SELECT
    username,
    post_id,
    post_type,
    like_count,
    engagement_score,
    DENSE_RANK() OVER (
        PARTITION BY user_id
        ORDER BY engagement_score DESC
    ) AS user_post_rank,
    SUM(like_count) OVER (
        PARTITION BY user_id
        ORDER BY created_at, post_id
        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
    ) AS cumulative_user_likes
FROM vw_post_engagement
ORDER BY username, user_post_rank;

-- Q2. User Engagement Leaderboard (using stored function fn_engagement_rate)
SELECT
    user_id,
    username,
    follower_count,
    post_count,
    fn_engagement_rate(user_id) AS engagement_rate_pct
FROM vw_public_user_profile
ORDER BY engagement_rate_pct DESC, follower_count DESC;

-- Q3. "People You May Know" (2-Hop Social Graph Recommendation for User 1)
--     Finds users followed by people that User 1 already follows,
--     excluding User 1 and anyone User 1 already follows.
SELECT
    u.user_id,
    u.username,
    u.full_name,
    COUNT(DISTINCT f1.followee_id) AS mutual_connections
FROM Follow f1
JOIN Follow f2
  ON f2.follower_id = f1.followee_id
 AND f2.status = 'accepted'
JOIN User u
  ON u.user_id = f2.followee_id
WHERE f1.follower_id = 1
  AND f1.status = 'accepted'
  AND f2.followee_id <> 1
  AND NOT EXISTS (
      SELECT 1 FROM Follow f3
       WHERE f3.follower_id = 1
         AND f3.followee_id = f2.followee_id
  )
GROUP BY u.user_id, u.username, u.full_name
ORDER BY mutual_connections DESC, u.follower_count DESC;

-- Q4. Unseen Active Stories for User 2 (respecting privacy & close friends)
SELECT
    s.story_id,
    u.username AS owner_username,
    s.visibility,
    s.media_url,
    s.expires_at
FROM Story s
JOIN User u ON u.user_id = s.user_id
WHERE s.user_id <> 2
  AND fn_can_view_story(2, s.story_id) = TRUE
  AND NOT EXISTS (
      SELECT 1 FROM Story_View sv
       WHERE sv.story_id = s.story_id
         AND sv.viewer_id = 2
  )
ORDER BY s.created_at DESC;

-- Q5. Audio & Reel Analytics: Most-used audio tracks with total reel likes
SELECT
    a.audio_id,
    a.title,
    a.artist,
    COUNT(pm.media_id)             AS reels_using_audio,
    COALESCE(SUM(p.like_count), 0) AS total_reel_likes
FROM Audio a
LEFT JOIN Post_Media pm ON pm.audio_id = a.audio_id
LEFT JOIN Post p        ON p.post_id = pm.post_id
GROUP BY a.audio_id, a.title, a.artist
ORDER BY reels_using_audio DESC, total_reel_likes DESC;

-- Q6. Counter Consistency Audit (Should return 0 rows if triggers have zero drift)
SELECT 'User' AS entity, u.user_id AS id,
       u.follower_count AS stored_val,
       (SELECT COUNT(*) FROM Follow f WHERE f.followee_id = u.user_id AND f.status = 'accepted') AS actual_val
  FROM User u
 WHERE u.follower_count <> (SELECT COUNT(*) FROM Follow f WHERE f.followee_id = u.user_id AND f.status = 'accepted')
UNION ALL
SELECT 'Post_Likes', p.post_id,
       p.like_count,
       (SELECT COUNT(*) FROM Likes l WHERE l.post_id = p.post_id)
  FROM Post p
 WHERE p.like_count <> (SELECT COUNT(*) FROM Likes l WHERE l.post_id = p.post_id)
UNION ALL
SELECT 'Post_Comments', p.post_id,
       p.comment_count,
       (SELECT COUNT(*) FROM Comment c WHERE c.post_id = p.post_id)
  FROM Post p
 WHERE p.comment_count <> (SELECT COUNT(*) FROM Comment c WHERE c.post_id = p.post_id);

-- Q7. Demo Calls for Stored Procedures & Views
CALL sp_get_user_feed(1, 10, 0);
CALL sp_get_comment_thread(1);
CALL sp_get_unread_messages(1);
SELECT * FROM vw_active_stories;
SELECT * FROM vw_trending_hashtags;

-- Q8. Index Verification (Viva Demo: inspect optimizer plan)
EXPLAIN
SELECT post_id, caption, created_at
  FROM Post
 WHERE user_id = 1
 ORDER BY created_at DESC;

-- =====================================================================
-- End of 04_queries_and_objects.sql
-- =====================================================================
