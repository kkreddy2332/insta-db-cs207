from flask import Blueprint, jsonify, request, session
from backend.db import get_connection, test_db_connection, mock_db
import mysql.connector

feed_bp = Blueprint('feed', __name__, url_prefix='/api/feed')

@feed_bp.route('', methods=['GET'])
def get_feed():
    viewer_id = session.get('user_id', 1)
    status = test_db_connection()
    if status['connected']:
        try:
            conn = get_connection(include_db=True)
            cur = conn.cursor(dictionary=True)
            
            # Fetch posts from followed users + own posts
            query = """
            SELECT p.post_id, p.user_id, p.caption, p.post_type, p.like_count, p.comment_count,
                   p.created_at, u.username, u.full_name, u.is_verified,
                   EXISTS(SELECT 1 FROM Likes l WHERE l.post_id = p.post_id AND l.user_id = %s) AS has_liked,
                   EXISTS(SELECT 1 FROM Saved_Post s WHERE s.post_id = p.post_id AND s.user_id = %s) AS has_saved
              FROM Post p
              JOIN User u ON u.user_id = p.user_id
             WHERE p.user_id = %s
                OR p.user_id IN (
                    SELECT followee_id FROM Follow WHERE follower_id = %s AND status = 'accepted'
                )
             ORDER BY p.created_at DESC
             LIMIT 30;
            """
            cur.execute(query, (viewer_id, viewer_id, viewer_id, viewer_id))
            posts = cur.fetchall()

            for post in posts:
                # Fetch media items
                cur.execute("""SELECT media_id, media_url, media_type, order_index, audio_id
                                 FROM Post_Media WHERE post_id = %s ORDER BY order_index""", (post['post_id'],))
                post['media'] = cur.fetchall()

                # Fetch hashtags
                cur.execute("""SELECT h.tag_name FROM Hashtag h
                                 JOIN Post_Hashtag ph ON ph.hashtag_id = h.hashtag_id
                                WHERE ph.post_id = %s""", (post['post_id'],))
                post['hashtags'] = [r['tag_name'] for r in cur.fetchall()]

                # Fetch audio if reel
                if post['post_type'] == 'reel' and post['media'] and post['media'][0].get('audio_id'):
                    cur.execute("SELECT audio_id, title, artist FROM Audio WHERE audio_id = %s", (post['media'][0]['audio_id'],))
                    post['audio'] = cur.fetchone()

            cur.close()
            conn.close()
            return jsonify({'success': True, 'posts': posts, 'source': 'mysql'})
        except mysql.connector.Error as e:
            pass

    # Mock fallback
    posts = []
    for p in reversed(mock_db.posts):
        user = next((u for u in mock_db.users if u['user_id'] == p['user_id']), None)
        has_liked = any(l['user_id'] == viewer_id and l['post_id'] == p['post_id'] for l in mock_db.likes)
        has_saved = any(s['user_id'] == viewer_id and s['post_id'] == p['post_id'] for s in mock_db.saved_posts)
        post_copy = dict(p)
        post_copy['username'] = user['username'] if user else 'user'
        post_copy['full_name'] = user['full_name'] if user else ''
        post_copy['is_verified'] = user['is_verified'] if user else False
        post_copy['has_liked'] = has_liked
        post_copy['has_saved'] = has_saved
        posts.append(post_copy)

    return jsonify({'success': True, 'posts': posts, 'source': 'mock'})

@feed_bp.route('/stories', methods=['GET'])
def get_stories():
    viewer_id = session.get('user_id', 1)
    status = test_db_connection()
    if status['connected']:
        try:
            conn = get_connection(include_db=True)
            cur = conn.cursor(dictionary=True)
            
            # Using vw_active_stories view
            cur.execute("""
            SELECT s.story_id, s.user_id, s.username, s.media_url, s.visibility,
                   s.created_at, s.expires_at, s.view_count,
                   EXISTS(SELECT 1 FROM Story_View sv WHERE sv.story_id = s.story_id AND sv.viewer_id = %s) AS has_viewed,
                   EXISTS(SELECT 1 FROM Close_Friends cf WHERE cf.user_id = s.user_id AND cf.friend_id = %s) AS is_close_friend
              FROM vw_active_stories s
             WHERE s.visibility = 'public'
                OR s.user_id = %s
                OR EXISTS(SELECT 1 FROM Close_Friends cf WHERE cf.user_id = s.user_id AND cf.friend_id = %s)
             ORDER BY s.created_at DESC;
            """, (viewer_id, viewer_id, viewer_id, viewer_id))
            stories = cur.fetchall()
            cur.close()
            conn.close()
            return jsonify({'success': True, 'stories': stories, 'source': 'mysql'})
        except mysql.connector.Error:
            pass

    stories = []
    for s in mock_db.stories:
        user = next((u for u in mock_db.users if u['user_id'] == s['user_id']), None)
        has_viewed = viewer_id in s.get('views', [])
        is_cf = any(cf['user_id'] == s['user_id'] and cf['friend_id'] == viewer_id for cf in mock_db.close_friends)
        if s['visibility'] == 'public' or s['user_id'] == viewer_id or is_cf:
            stories.append({
                'story_id': s['story_id'],
                'user_id': s['user_id'],
                'username': user['username'] if user else 'user',
                'media_url': s['media_url'],
                'visibility': s['visibility'],
                'created_at': s['created_at'],
                'expires_at': s['expires_at'],
                'view_count': len(s.get('views', [])),
                'has_viewed': has_viewed,
                'is_close_friend': is_cf
            })
    return jsonify({'success': True, 'stories': stories, 'source': 'mock'})

@feed_bp.route('/stories/view/<int:story_id>', methods=['POST'])
def view_story(story_id):
    viewer_id = session.get('user_id', 1)
    status = test_db_connection()
    if status['connected']:
        try:
            conn = get_connection(include_db=True)
            cur = conn.cursor()
            cur.execute("""INSERT IGNORE INTO Story_View (story_id, viewer_id)
                           VALUES (%s, %s)""", (story_id, viewer_id))
            conn.commit()
            cur.close()
            conn.close()
            return jsonify({'success': True, 'message': 'View recorded', 'source': 'mysql'})
        except mysql.connector.Error as e:
            return jsonify({'success': False, 'error': e.msg}), 400

    for s in mock_db.stories:
        if s['story_id'] == story_id and viewer_id not in s.get('views', []):
            s['views'].append(viewer_id)
    return jsonify({'success': True, 'message': 'View recorded', 'source': 'mock'})

@feed_bp.route('/posts/create', methods=['POST'])
def create_post():
    viewer_id = session.get('user_id', 1)
    data = request.get_json() or {}
    
    caption = data.get('caption', '')
    post_type = data.get('post_type', 'image') # image, video, carousel, reel
    media_urls = data.get('media_urls', []) # list of URLs
    hashtags = data.get('hashtags', []) # list of strings without #
    audio_title = data.get('audio_title', '')
    audio_artist = data.get('audio_artist', '')

    if not media_urls:
        return jsonify({'success': False, 'error': 'At least one media URL is required'}), 400

    status = test_db_connection()
    if status['connected']:
        conn = get_connection(include_db=True)
        cur = conn.cursor(dictionary=True)
        try:
            # Multi-table atomic transaction (CS257 Tutorial TX2 pattern)
            cur.execute("START TRANSACTION")
            
            cur.execute("INSERT INTO Post (user_id, caption, post_type) VALUES (%s, %s, %s)",
                        (viewer_id, caption, post_type))
            post_id = cur.lastrowid

            audio_id = None
            if post_type == 'reel' and audio_title:
                cur.execute("INSERT INTO Audio (title, artist, source_post_id) VALUES (%s, %s, %s)",
                            (audio_title, audio_artist or 'Original Audio', post_id))
                audio_id = cur.lastrowid

            for idx, m_url in enumerate(media_urls):
                m_type = 'video' if (post_type in ('video', 'reel') or m_url.endswith(('.mp4', '.mov', '.webm'))) else 'image'
                cur.execute("""INSERT INTO Post_Media (post_id, media_url, media_type, order_index, audio_id)
                               VALUES (%s, %s, %s, %s, %s)""",
                            (post_id, m_url, m_type, idx, audio_id if idx == 0 else None))

            for tag in hashtags:
                clean_tag = tag.strip().lower().replace('#', '')
                if clean_tag:
                    cur.execute("INSERT IGNORE INTO Hashtag (tag_name) VALUES (%s)", (clean_tag,))
                    cur.execute("""INSERT INTO Post_Hashtag (post_id, hashtag_id)
                                   SELECT %s, hashtag_id FROM Hashtag WHERE tag_name = %s""",
                                (post_id, clean_tag))

            conn.commit()
            cur.close()
            conn.close()
            return jsonify({'success': True, 'post_id': post_id, 'message': 'Post created atomically in one transaction', 'source': 'mysql'})
        except mysql.connector.Error as e:
            conn.rollback()
            cur.close()
            conn.close()
            return jsonify({'success': False, 'error': f"[{e.errno}] {e.msg}"}), 400

    # Mock store
    new_pid = len(mock_db.posts) + 1
    media_items = []
    audio_obj = None
    if post_type == 'reel' and audio_title:
        audio_obj = {'audio_id': 100 + new_pid, 'title': audio_title, 'artist': audio_artist or 'Original Audio'}

    for idx, m_url in enumerate(media_urls):
        m_type = 'video' if (post_type in ('video', 'reel') or m_url.endswith(('.mp4', '.mov', '.webm'))) else 'image'
        media_items.append({'media_id': 100 + idx, 'media_url': m_url, 'media_type': m_type, 'order_index': idx})

    clean_tags = [t.strip().lower().replace('#', '') for t in hashtags if t.strip()]

    new_post = {
        'post_id': new_pid,
        'user_id': viewer_id,
        'caption': caption,
        'post_type': post_type,
        'like_count': 0,
        'comment_count': 0,
        'created_at': 'Just now',
        'media': media_items,
        'hashtags': clean_tags
    }
    if audio_obj:
        new_post['audio'] = audio_obj

    mock_db.posts.append(new_post)
    # Increment user post_count
    for u in mock_db.users:
        if u['user_id'] == viewer_id:
            u['post_count'] += 1
            break

    return jsonify({'success': True, 'post_id': new_pid, 'message': 'Post created', 'source': 'mock'})

@feed_bp.route('/stories/create', methods=['POST'])
def create_story():
    viewer_id = session.get('user_id', 1)
    data = request.get_json() or {}
    media_url = data.get('media_url', '')
    visibility = data.get('visibility', 'public')

    if not media_url:
        return jsonify({'success': False, 'error': 'Media URL is required'}), 400

    status = test_db_connection()
    if status['connected']:
        try:
            conn = get_connection(include_db=True)
            cur = conn.cursor()
            cur.execute("""INSERT INTO Story (user_id, media_url, visibility, expires_at)
                           VALUES (%s, %s, %s, DATE_ADD(NOW(), INTERVAL 24 HOUR))""",
                        (viewer_id, media_url, visibility))
            conn.commit()
            story_id = cur.lastrowid
            cur.close()
            conn.close()
            return jsonify({'success': True, 'story_id': story_id, 'source': 'mysql'})
        except mysql.connector.Error as e:
            return jsonify({'success': False, 'error': f"[{e.errno}] {e.msg}"}), 400

    new_sid = len(mock_db.stories) + 1
    mock_db.stories.append({
        'story_id': new_sid,
        'user_id': viewer_id,
        'media_url': media_url,
        'visibility': visibility,
        'created_at': 'Just now',
        'expires_at': '24 hours from now',
        'views': []
    })
    return jsonify({'success': True, 'story_id': new_sid, 'source': 'mock'})

@feed_bp.route('/reels', methods=['GET'])
def get_reels():
    viewer_id = session.get('user_id', 1)
    status = test_db_connection()
    if status['connected']:
        try:
            conn = get_connection(include_db=True)
            cur = conn.cursor(dictionary=True)
            cur.execute("""
            SELECT p.post_id, p.user_id, p.caption, p.like_count, p.comment_count,
                   p.created_at, u.username, u.full_name, u.is_verified,
                   pm.media_url, a.title AS audio_title, a.artist AS audio_artist,
                   EXISTS(SELECT 1 FROM Likes l WHERE l.post_id = p.post_id AND l.user_id = %s) AS has_liked,
                   EXISTS(SELECT 1 FROM Saved_Post s WHERE s.post_id = p.post_id AND s.user_id = %s) AS has_saved
              FROM Post p
              JOIN User u ON u.user_id = p.user_id
              JOIN Post_Media pm ON pm.post_id = p.post_id
              LEFT JOIN Audio a ON a.audio_id = pm.audio_id
             WHERE p.post_type = 'reel'
             ORDER BY p.created_at DESC;
            """, (viewer_id, viewer_id))
            reels = cur.fetchall()
            cur.close()
            conn.close()
            return jsonify({'success': True, 'reels': reels, 'source': 'mysql'})
        except mysql.connector.Error:
            pass

    reels = []
    for p in mock_db.posts:
        if p['post_type'] == 'reel':
            user = next((u for u in mock_db.users if u['user_id'] == p['user_id']), None)
            has_liked = any(l['user_id'] == viewer_id and l['post_id'] == p['post_id'] for l in mock_db.likes)
            has_saved = any(s['user_id'] == viewer_id and s['post_id'] == p['post_id'] for s in mock_db.saved_posts)
            r = dict(p)
            r['username'] = user['username'] if user else 'user'
            r['is_verified'] = user['is_verified'] if user else False
            r['media_url'] = p['media'][0]['media_url'] if p['media'] else ''
            r['audio_title'] = p.get('audio', {}).get('title', 'Original Audio')
            r['audio_artist'] = p.get('audio', {}).get('artist', '')
            r['has_liked'] = has_liked
            r['has_saved'] = has_saved
            reels.append(r)
    return jsonify({'success': True, 'reels': reels, 'source': 'mock'})

@feed_bp.route('/explore', methods=['GET'])
def get_explore():
    status = test_db_connection()
    if status['connected']:
        try:
            conn = get_connection(include_db=True)
            cur = conn.cursor(dictionary=True)
            cur.execute("""
            SELECT p.post_id, p.caption, p.post_type, p.like_count, p.comment_count,
                   u.username, pm.media_url
              FROM Post p
              JOIN User u ON u.user_id = p.user_id
              JOIN Post_Media pm ON pm.post_id = p.post_id AND pm.order_index = 0
             WHERE u.is_private = FALSE
             ORDER BY p.like_count DESC, p.created_at DESC
             LIMIT 24;
            """)
            posts = cur.fetchall()

            cur.execute("""
            SELECT h.tag_name, COUNT(ph.post_id) AS post_count
              FROM Hashtag h
              JOIN Post_Hashtag ph ON ph.hashtag_id = h.hashtag_id
             GROUP BY h.hashtag_id, h.tag_name
             ORDER BY post_count DESC
             LIMIT 10;
            """)
            tags = cur.fetchall()

            cur.close()
            conn.close()
            return jsonify({'success': True, 'posts': posts, 'trending_tags': tags, 'source': 'mysql'})
        except mysql.connector.Error:
            pass

    posts = []
    for p in mock_db.posts:
        user = next((u for u in mock_db.users if u['user_id'] == p['user_id']), None)
        posts.append({
            'post_id': p['post_id'],
            'caption': p['caption'],
            'post_type': p['post_type'],
            'like_count': p['like_count'],
            'comment_count': p['comment_count'],
            'username': user['username'] if user else 'user',
            'media_url': p['media'][0]['media_url'] if p['media'] else ''
        })
    tags = [{'tag_name': 'iitindore', 'post_count': 12}, {'tag_name': 'coding', 'post_count': 8}, {'tag_name': 'fitness', 'post_count': 5}]
    return jsonify({'success': True, 'posts': posts, 'trending_tags': tags, 'source': 'mock'})
