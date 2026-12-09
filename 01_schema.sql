-- =====================================================================
-- FILE 1 of the project:  01_schema.sql (Optimized)
-- Instagram-style Backend — CS207 DBMS Project, IIT Indore
-- Target: MySQL 8.0
-- =====================================================================

DROP DATABASE IF EXISTS insta_db;
CREATE DATABASE insta_db
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;
USE insta_db;

-- =====================================================================
-- GROUP A: IDENTITY AND SOCIAL GRAPH
-- =====================================================================

CREATE TABLE User (
    user_id          INT           NOT NULL AUTO_INCREMENT,
    username         VARCHAR(30)   NOT NULL,
    email            VARCHAR(255)  NOT NULL,
    password_hash    VARCHAR(255)  NOT NULL,
    full_name        VARCHAR(100)  NULL,
    bio              VARCHAR(150)  NULL,
    date_of_birth    DATE          NULL,
    is_private       BOOLEAN       NOT NULL DEFAULT FALSE,
    is_verified      BOOLEAN       NOT NULL DEFAULT FALSE,
    follower_count   INT           NOT NULL DEFAULT 0,
    following_count  INT           NOT NULL DEFAULT 0,
    post_count       INT           NOT NULL DEFAULT 0,
    created_at       TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (user_id),
    UNIQUE KEY uq_user_username (username),
    UNIQUE KEY uq_user_email    (email),
    CONSTRAINT chk_user_username_len CHECK (CHAR_LENGTH(username) >= 3),
    CONSTRAINT chk_user_username_fmt CHECK (username REGEXP '^[A-Za-z0-9._]+$'),
    CONSTRAINT chk_user_email_fmt    CHECK (email LIKE '%_@_%._%'),
    CONSTRAINT chk_user_dob_floor    CHECK (date_of_birth IS NULL OR date_of_birth >= '1900-01-01'),
    CONSTRAINT chk_user_counters     CHECK (follower_count >= 0 AND following_count >= 0 AND post_count >= 0)
) ENGINE=InnoDB;

CREATE TABLE Follow (
    follow_id    INT         NOT NULL AUTO_INCREMENT,
    follower_id  INT         NOT NULL,
    followee_id  INT         NOT NULL,
    status       ENUM('pending','accepted') NOT NULL DEFAULT 'accepted',
    created_at   TIMESTAMP   NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (follow_id),
    UNIQUE KEY uq_follow_pair (follower_id, followee_id),
    KEY idx_follow_followee (followee_id, status),
    KEY idx_follow_follower (follower_id, status),
    CONSTRAINT fk_follow_follower FOREIGN KEY (follower_id) REFERENCES User(user_id) ON DELETE CASCADE,
    CONSTRAINT fk_follow_followee FOREIGN KEY (followee_id) REFERENCES User(user_id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE Close_Friends (
    id          INT        NOT NULL AUTO_INCREMENT,
    user_id     INT        NOT NULL,
    friend_id   INT        NOT NULL,
    created_at  TIMESTAMP  NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uq_close_pair (user_id, friend_id),
    KEY idx_close_friend (friend_id),
    CONSTRAINT fk_close_user   FOREIGN KEY (user_id)   REFERENCES User(user_id) ON DELETE CASCADE,
    CONSTRAINT fk_close_friend FOREIGN KEY (friend_id) REFERENCES User(user_id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- =====================================================================
-- GROUP B: CONTENT (posts, reels, comments, stories, highlights)
-- =====================================================================

CREATE TABLE Post (
    post_id        INT           NOT NULL AUTO_INCREMENT,
    user_id        INT           NOT NULL,
    caption        VARCHAR(2200) NULL,
    post_type      ENUM('image','video','carousel','reel') NOT NULL,
    like_count     INT           NOT NULL DEFAULT 0,
    comment_count  INT           NOT NULL DEFAULT 0,
    created_at     TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (post_id),
    KEY idx_post_user_time (user_id, created_at),
    KEY idx_post_created   (created_at),
    CONSTRAINT fk_post_user FOREIGN KEY (user_id) REFERENCES User(user_id) ON DELETE CASCADE,
    CONSTRAINT chk_post_counters CHECK (like_count >= 0 AND comment_count >= 0)
) ENGINE=InnoDB;

CREATE TABLE Audio (
    audio_id        INT           NOT NULL AUTO_INCREMENT,
    title           VARCHAR(200)  NOT NULL,
    artist          VARCHAR(200)  NULL,
    source_post_id  INT           NULL,
    PRIMARY KEY (audio_id),
    CONSTRAINT fk_audio_post FOREIGN KEY (source_post_id) REFERENCES Post(post_id) ON DELETE SET NULL
) ENGINE=InnoDB;

CREATE TABLE Post_Media (
    media_id     INT           NOT NULL AUTO_INCREMENT,
    post_id      INT           NOT NULL,
    media_url    VARCHAR(500)  NOT NULL,
    media_type   ENUM('image','video') NOT NULL,
    order_index  INT           NOT NULL DEFAULT 0,
    audio_id     INT           NULL,
    PRIMARY KEY (media_id),
    UNIQUE KEY uq_media_order (post_id, order_index),
    KEY idx_media_audio (audio_id),
    CONSTRAINT fk_media_post  FOREIGN KEY (post_id)  REFERENCES Post(post_id)   ON DELETE CASCADE,
    CONSTRAINT fk_media_audio FOREIGN KEY (audio_id) REFERENCES Audio(audio_id) ON DELETE SET NULL,
    CONSTRAINT chk_media_order CHECK (order_index >= 0 AND order_index <= 19)
) ENGINE=InnoDB;

CREATE TABLE Comment (
    comment_id         INT           NOT NULL AUTO_INCREMENT,
    post_id            INT           NOT NULL,
    user_id            INT           NOT NULL,
    parent_comment_id  INT           NULL,
    comment_text       VARCHAR(2200) NOT NULL,
    like_count         INT           NOT NULL DEFAULT 0,
    created_at         TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (comment_id),
    KEY idx_comment_post_time (post_id, created_at),
    KEY idx_comment_parent (parent_comment_id),
    KEY idx_comment_user (user_id),
    UNIQUE KEY uq_comment_id_post (comment_id, post_id),
    CONSTRAINT fk_comment_post   FOREIGN KEY (post_id) REFERENCES Post(post_id)       ON DELETE CASCADE,
    CONSTRAINT fk_comment_user   FOREIGN KEY (user_id) REFERENCES User(user_id)       ON DELETE CASCADE,
    CONSTRAINT fk_comment_parent FOREIGN KEY (parent_comment_id, post_id)
        REFERENCES Comment(comment_id, post_id) ON DELETE CASCADE,
    CONSTRAINT chk_comment_text  CHECK (CHAR_LENGTH(TRIM(comment_text)) > 0)
) ENGINE=InnoDB;

CREATE TABLE Story (
    story_id    INT           NOT NULL AUTO_INCREMENT,
    user_id     INT           NOT NULL,
    media_url   VARCHAR(500)  NOT NULL,
    visibility  ENUM('public','close_friends') NOT NULL DEFAULT 'public',
    created_at  TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    expires_at  TIMESTAMP     NOT NULL,
    PRIMARY KEY (story_id),
    KEY idx_story_expiry (expires_at),
    KEY idx_story_user (user_id, created_at),
    CONSTRAINT fk_story_user FOREIGN KEY (user_id) REFERENCES User(user_id) ON DELETE CASCADE,
    CONSTRAINT chk_story_expiry CHECK (expires_at >= created_at)
) ENGINE=InnoDB;

CREATE TABLE Story_View (
    id         INT        NOT NULL AUTO_INCREMENT,
    story_id   INT        NOT NULL,
    viewer_id  INT        NOT NULL,
    viewed_at  TIMESTAMP  NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uq_story_viewer (story_id, viewer_id),
    KEY idx_view_viewer (viewer_id),
    CONSTRAINT fk_view_story  FOREIGN KEY (story_id)  REFERENCES Story(story_id) ON DELETE CASCADE,
    CONSTRAINT fk_view_viewer FOREIGN KEY (viewer_id) REFERENCES User(user_id)   ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE Highlight (
    highlight_id     INT           NOT NULL AUTO_INCREMENT,
    user_id          INT           NOT NULL,
    title            VARCHAR(50)   NOT NULL,
    cover_media_url  VARCHAR(500)  NULL,
    PRIMARY KEY (highlight_id),
    UNIQUE KEY uq_highlight_title (user_id, title),
    CONSTRAINT fk_highlight_user FOREIGN KEY (user_id) REFERENCES User(user_id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE Highlight_Story (
    highlight_id  INT  NOT NULL,
    story_id      INT  NOT NULL,
    PRIMARY KEY (highlight_id, story_id),
    KEY idx_hs_story (story_id),
    CONSTRAINT fk_hs_highlight FOREIGN KEY (highlight_id) REFERENCES Highlight(highlight_id) ON DELETE CASCADE,
    CONSTRAINT fk_hs_story     FOREIGN KEY (story_id)     REFERENCES Story(story_id)         ON DELETE CASCADE
) ENGINE=InnoDB;

-- =====================================================================
-- GROUP C: ENGAGEMENT
-- =====================================================================

CREATE TABLE Likes (
    like_id     INT        NOT NULL AUTO_INCREMENT,
    user_id     INT        NOT NULL,
    post_id     INT        NULL,
    comment_id  INT        NULL,
    created_at  TIMESTAMP  NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (like_id),
    UNIQUE KEY uq_like_post    (user_id, post_id),
    UNIQUE KEY uq_like_comment (user_id, comment_id),
    KEY idx_like_post    (post_id),
    KEY idx_like_comment (comment_id),
    CONSTRAINT fk_like_user    FOREIGN KEY (user_id)    REFERENCES User(user_id)       ON DELETE CASCADE,
    CONSTRAINT fk_like_post    FOREIGN KEY (post_id)    REFERENCES Post(post_id)       ON DELETE CASCADE,
    CONSTRAINT fk_like_comment FOREIGN KEY (comment_id) REFERENCES Comment(comment_id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE Saved_Post (
    id        INT        NOT NULL AUTO_INCREMENT,
    user_id   INT        NOT NULL,
    post_id   INT        NOT NULL,
    saved_at  TIMESTAMP  NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uq_saved (user_id, post_id),
    KEY idx_saved_post (post_id),
    CONSTRAINT fk_saved_user FOREIGN KEY (user_id) REFERENCES User(user_id) ON DELETE CASCADE,
    CONSTRAINT fk_saved_post FOREIGN KEY (post_id) REFERENCES Post(post_id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE Hashtag (
    hashtag_id  INT           NOT NULL AUTO_INCREMENT,
    tag_name    VARCHAR(100)  NOT NULL,
    PRIMARY KEY (hashtag_id),
    UNIQUE KEY uq_tag_name (tag_name),
    CONSTRAINT chk_tag_fmt CHECK (tag_name REGEXP '^[a-z0-9_]+$')
) ENGINE=InnoDB;

CREATE TABLE Post_Hashtag (
    post_id     INT  NOT NULL,
    hashtag_id  INT  NOT NULL,
    PRIMARY KEY (post_id, hashtag_id),
    KEY idx_ph_hashtag (hashtag_id),
    CONSTRAINT fk_ph_post    FOREIGN KEY (post_id)    REFERENCES Post(post_id)       ON DELETE CASCADE,
    CONSTRAINT fk_ph_hashtag FOREIGN KEY (hashtag_id) REFERENCES Hashtag(hashtag_id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- =====================================================================
-- GROUP D: MESSAGING AND NOTIFICATIONS
-- =====================================================================

CREATE TABLE Conversation (
    conversation_id  INT        NOT NULL AUTO_INCREMENT,
    is_group         BOOLEAN    NOT NULL DEFAULT FALSE,
    created_at       TIMESTAMP  NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (conversation_id)
) ENGINE=InnoDB;

CREATE TABLE Conversation_Participant (
    conversation_id  INT        NOT NULL,
    user_id          INT        NOT NULL,
    joined_at        TIMESTAMP  NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (conversation_id, user_id),
    KEY idx_cp_user (user_id),
    CONSTRAINT fk_cp_conv FOREIGN KEY (conversation_id) REFERENCES Conversation(conversation_id) ON DELETE CASCADE,
    CONSTRAINT fk_cp_user FOREIGN KEY (user_id)         REFERENCES User(user_id)                 ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE Message (
    message_id       INT           NOT NULL AUTO_INCREMENT,
    conversation_id  INT           NOT NULL,
    sender_id        INT           NOT NULL,
    message_text     VARCHAR(1000) NOT NULL,
    sent_at          TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (message_id),
    KEY idx_message_conv_time (conversation_id, sent_at),
    KEY idx_message_sender (sender_id),
    CONSTRAINT fk_message_conv   FOREIGN KEY (conversation_id) REFERENCES Conversation(conversation_id) ON DELETE CASCADE,
    CONSTRAINT fk_message_sender FOREIGN KEY (sender_id)       REFERENCES User(user_id)                 ON DELETE CASCADE,
    CONSTRAINT chk_message_text  CHECK (CHAR_LENGTH(TRIM(message_text)) > 0)
) ENGINE=InnoDB;

CREATE TABLE Message_Read (
    message_id  INT        NOT NULL,
    user_id     INT        NOT NULL,
    read_at     TIMESTAMP  NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (message_id, user_id),
    KEY idx_mr_user (user_id),
    CONSTRAINT fk_mr_message FOREIGN KEY (message_id) REFERENCES Message(message_id) ON DELETE CASCADE,
    CONSTRAINT fk_mr_user    FOREIGN KEY (user_id)    REFERENCES User(user_id)       ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE Notification (
    notification_id  INT        NOT NULL AUTO_INCREMENT,
    user_id          INT        NOT NULL,
    actor_id         INT        NULL,
    type             ENUM('like','comment','follow','mention','story_reply') NOT NULL,
    reference_id     INT        NOT NULL,
    is_read          BOOLEAN    NOT NULL DEFAULT FALSE,
    created_at       TIMESTAMP  NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (notification_id),
    KEY idx_notif_user (user_id, is_read, created_at),
    KEY idx_notif_actor (actor_id),
    CONSTRAINT fk_notif_user  FOREIGN KEY (user_id)  REFERENCES User(user_id) ON DELETE CASCADE,
    CONSTRAINT fk_notif_actor FOREIGN KEY (actor_id) REFERENCES User(user_id) ON DELETE SET NULL
) ENGINE=InnoDB;
