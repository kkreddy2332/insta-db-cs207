from flask import Blueprint, jsonify, request, session
from backend.db import get_connection, test_db_connection, mock_db
import mysql.connector

user_bp = Blueprint('user', __name__, url_prefix='/api/users')

@user_bp.route('/<int:user_id>', methods=['GET'])
def get_user_profile(user_id):
    viewer_id = session.get('user_id', 1)
    status = test_db_connection()
    if status['connected']:
        try:
            conn = get_connection(include_db=True)
            cur = conn.cursor(dictionary=True)
            
            # Profile details
            cur.execute("""
            SELECT user_id, username, full_name, bio, is_private, is_verified,
                   follower_count, following_count, post_count, created_at,
                   (SELECT status FROM Follow WHERE follower_id = %s AND followee_id = %s) AS follow_status,
                   EXISTS(SELECT 1 FROM Close_Friends WHERE user_id = %s AND friend_id = %s) AS is_close_friend
              FROM User WHERE user_id = %s;
            """, (viewer_id, user_id, viewer_id, user_id, user_id))
            user = cur.fetchone()

            if not user:
                cur.close()
                conn.close()
                return jsonify({'success': False, 'error': 'User not found'}), 404

            # Fetch user posts
            cur.execute("""
            SELECT p.post_id, p.caption, p.post_type, p.like_count, p.comment_count, p.created_at,
                   pm.media_url,
                   EXISTS(SELECT 1 FROM Likes l WHERE l.post_id = p.post_id AND l.user_id = %s) AS has_liked
              FROM Post p
              JOIN Post_Media pm ON pm.post_id = p.post_id AND pm.order_index = 0
             WHERE p.user_id = %s
             ORDER BY p.created_at DESC;
            """, (viewer_id, user_id))
            posts = cur.fetchall()

            # Fetch highlights
            cur.execute("""
            SELECT h.highlight_id, h.title, h.cover_media_url,
                   (SELECT COUNT(*) FROM Highlight_Story hs WHERE hs.highlight_id = h.highlight_id) AS story_count
              FROM Highlight h
             WHERE h.user_id = %s;
            """, (user_id,))
            highlights = cur.fetchall()

            cur.close()
            conn.close()
            return jsonify({'success': True, 'user': user, 'posts': posts, 'highlights': highlights, 'source': 'mysql'})
        except mysql.connector.Error:
            pass

    # Mock
    user = next((u for u in mock_db.users if u['user_id'] == user_id), None)
    if not user:
        return jsonify({'success': False, 'error': 'User not found'}), 404

    follow = next((f for f in mock_db.follows if f['follower_id'] == viewer_id and f['followee_id'] == user_id), None)
    is_cf = any(cf['user_id'] == viewer_id and cf['friend_id'] == user_id for cf in mock_db.close_friends)

    u_copy = dict(user)
    u_copy['follow_status'] = follow['status'] if follow else None
    u_copy['is_close_friend'] = is_cf

    user_posts = []
    for p in mock_db.posts:
        if p['user_id'] == user_id:
            user_posts.append({
                'post_id': p['post_id'],
                'caption': p['caption'],
                'post_type': p['post_type'],
                'like_count': p['like_count'],
                'comment_count': p['comment_count'],
                'created_at': p['created_at'],
                'media_url': p['media'][0]['media_url'] if p['media'] else '',
                'has_liked': any(l['user_id'] == viewer_id and l['post_id'] == p['post_id'] for l in mock_db.likes)
            })

    user_highlights = [h for h in mock_db.highlights if h['user_id'] == user_id]

    return jsonify({'success': True, 'user': u_copy, 'posts': user_posts, 'highlights': user_highlights, 'source': 'mock'})

@user_bp.route('/follow/<int:target_user_id>', methods=['POST'])
def toggle_follow(target_user_id):
    viewer_id = session.get('user_id', 1)
    status = test_db_connection()
    if status['connected']:
        try:
            conn = get_connection(include_db=True)
            cur = conn.cursor(dictionary=True)
            
            # Check existing follow
            cur.execute("SELECT follow_id, status FROM Follow WHERE follower_id = %s AND followee_id = %s",
                        (viewer_id, target_user_id))
            existing = cur.fetchone()

            if existing:
                cur.execute("DELETE FROM Follow WHERE follow_id = %s", (existing['follow_id'],))
                new_status = None
            else:
                # Trigger trg_follow_bi will check self-follow and determine 'pending' or 'accepted'
                # Trigger trg_follow_ai will update counters and insert notification if accepted
                cur.execute("INSERT INTO Follow (follower_id, followee_id) VALUES (%s, %s)",
                            (viewer_id, target_user_id))
                new_status = 'pending' if True else 'accepted'

            conn.commit()

            # Read back state
            cur.execute("SELECT status FROM Follow WHERE follower_id = %s AND followee_id = %s", (viewer_id, target_user_id))
            row = cur.fetchone()
            follow_status = row['status'] if row else None

            cur.close()
            conn.close()
            return jsonify({'success': True, 'follow_status': follow_status, 'source': 'mysql'})
        except mysql.connector.Error as e:
            return jsonify({'success': False, 'error': f"[{e.errno}] {e.msg}"}), 400

    # Mock
    existing = next((f for f in mock_db.follows if f['follower_id'] == viewer_id and f['followee_id'] == target_user_id), None)
    target = next((u for u in mock_db.users if u['user_id'] == target_user_id), None)
    viewer = next((u for u in mock_db.users if u['user_id'] == viewer_id), None)

    if existing:
        mock_db.follows.remove(existing)
        if target:
            target['follower_count'] = max(0, target['follower_count'] - 1)
        if viewer:
            viewer['following_count'] = max(0, viewer['following_count'] - 1)
        follow_status = None
    else:
        new_status = 'pending' if (target and target.get('is_private')) else 'accepted'
        mock_db.follows.append({
            'follow_id': len(mock_db.follows) + 1,
            'follower_id': viewer_id,
            'followee_id': target_user_id,
            'status': new_status,
            'created_at': 'Just now'
        })
        if new_status == 'accepted':
            if target:
                target['follower_count'] += 1
            if viewer:
                viewer['following_count'] += 1
            mock_db.notifications.append({
                'notification_id': len(mock_db.notifications) + 1,
                'user_id': target_user_id,
                'actor_id': viewer_id,
                'type': 'follow',
                'reference_id': len(mock_db.follows),
                'is_read': False,
                'created_at': 'Just now'
            })
        follow_status = new_status

    return jsonify({'success': True, 'follow_status': follow_status, 'source': 'mock'})

@user_bp.route('/close_friends/<int:friend_id>', methods=['POST'])
def toggle_close_friend(friend_id):
    viewer_id = session.get('user_id', 1)
    status = test_db_connection()
    if status['connected']:
        try:
            conn = get_connection(include_db=True)
            cur = conn.cursor(dictionary=True)
            cur.execute("SELECT id FROM Close_Friends WHERE user_id = %s AND friend_id = %s", (viewer_id, friend_id))
            existing = cur.fetchone()

            if existing:
                cur.execute("DELETE FROM Close_Friends WHERE id = %s", (existing['id'],))
                is_cf = False
            else:
                cur.execute("INSERT INTO Close_Friends (user_id, friend_id) VALUES (%s, %s)", (viewer_id, friend_id))
                is_cf = True

            conn.commit()
            cur.close()
            conn.close()
            return jsonify({'success': True, 'is_close_friend': is_cf, 'source': 'mysql'})
        except mysql.connector.Error as e:
            return jsonify({'success': False, 'error': f"[{e.errno}] {e.msg}"}), 400

    existing = next((cf for cf in mock_db.close_friends if cf['user_id'] == viewer_id and cf['friend_id'] == friend_id), None)
    if existing:
        mock_db.close_friends.remove(existing)
        is_cf = False
    else:
        mock_db.close_friends.append({'id': len(mock_db.close_friends) + 1, 'user_id': viewer_id, 'friend_id': friend_id})
        is_cf = True
    return jsonify({'success': True, 'is_close_friend': is_cf, 'source': 'mock'})

@user_bp.route('/saved', methods=['GET'])
def get_saved_posts():
    viewer_id = session.get('user_id', 1)
    status = test_db_connection()
    if status['connected']:
        try:
            conn = get_connection(include_db=True)
            cur = conn.cursor(dictionary=True)
            cur.execute("""
            SELECT p.post_id, p.caption, p.post_type, p.like_count, p.comment_count,
                   u.username, pm.media_url, s.saved_at
              FROM Saved_Post s
              JOIN Post p ON p.post_id = s.post_id
              JOIN User u ON u.user_id = p.user_id
              JOIN Post_Media pm ON pm.post_id = p.post_id AND pm.order_index = 0
             WHERE s.user_id = %s
             ORDER BY s.saved_at DESC;
            """, (viewer_id,))
            posts = cur.fetchall()
            cur.close()
            conn.close()
            return jsonify({'success': True, 'saved_posts': posts, 'source': 'mysql'})
        except mysql.connector.Error:
            pass

    saved = []
    for s in mock_db.saved_posts:
        if s['user_id'] == viewer_id:
            post = next((p for p in mock_db.posts if p['post_id'] == s['post_id']), None)
            if post:
                user = next((u for u in mock_db.users if u['user_id'] == post['user_id']), None)
                saved.append({
                    'post_id': post['post_id'],
                    'caption': post['caption'],
                    'post_type': post['post_type'],
                    'like_count': post['like_count'],
                    'comment_count': post['comment_count'],
                    'username': user['username'] if user else 'user',
                    'media_url': post['media'][0]['media_url'] if post['media'] else '',
                    'saved_at': 'Recently'
                })
    return jsonify({'success': True, 'saved_posts': saved, 'source': 'mock'})

@user_bp.route('/search', methods=['GET'])
def search_users():
    q = request.args.get('q', '').strip()
    if not q:
        return jsonify({'success': True, 'users': []})

    status = test_db_connection()
    if status['connected']:
        try:
            conn = get_connection(include_db=True)
            cur = conn.cursor(dictionary=True)
            cur.execute("""
            SELECT user_id, username, full_name, bio, is_verified, is_private, follower_count
              FROM User
             WHERE username LIKE %s OR full_name LIKE %s
             LIMIT 15;
            """, (f"%{q}%", f"%{q}%"))
            users = cur.fetchall()
            cur.close()
            conn.close()
            return jsonify({'success': True, 'users': users, 'source': 'mysql'})
        except mysql.connector.Error:
            pass

    q_lower = q.lower()
    matches = [u for u in mock_db.users if q_lower in u['username'].lower() or q_lower in (u['full_name'] or '').lower()]
    return jsonify({'success': True, 'users': matches, 'source': 'mock'})
