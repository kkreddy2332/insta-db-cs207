from flask import Blueprint, jsonify, request, session
from backend.db import get_connection, test_db_connection, mock_db
import mysql.connector

interaction_bp = Blueprint('interaction', __name__, url_prefix='/api/interactions')

@interaction_bp.route('/like/post/<int:post_id>', methods=['POST'])
def toggle_like_post(post_id):
    viewer_id = session.get('user_id', 1)
    status = test_db_connection()
    if status['connected']:
        try:
            conn = get_connection(include_db=True)
            cur = conn.cursor(dictionary=True)
            
            # Check if already liked
            cur.execute("SELECT like_id FROM Likes WHERE user_id = %s AND post_id = %s", (viewer_id, post_id))
            existing = cur.fetchone()

            if existing:
                # DELETE fires trg_likes_ad (decrements Post.like_count)
                cur.execute("DELETE FROM Likes WHERE like_id = %s", (existing['like_id'],))
                liked = False
            else:
                # INSERT fires trg_likes_ai (increments Post.like_count & creates Notification)
                cur.execute("INSERT INTO Likes (user_id, post_id, comment_id) VALUES (%s, %s, NULL)",
                            (viewer_id, post_id))
                liked = True

            conn.commit()

            # Read updated count
            cur.execute("SELECT like_count FROM Post WHERE post_id = %s", (post_id,))
            new_count = cur.fetchone()['like_count']
            cur.close()
            conn.close()
            return jsonify({'success': True, 'liked': liked, 'like_count': new_count, 'source': 'mysql'})
        except mysql.connector.Error as e:
            return jsonify({'success': False, 'error': f"[{e.errno}] {e.msg}"}), 400

    # Mock DB
    existing = next((l for l in mock_db.likes if l['user_id'] == viewer_id and l['post_id'] == post_id), None)
    post = next((p for p in mock_db.posts if p['post_id'] == post_id), None)
    if existing:
        mock_db.likes.remove(existing)
        if post:
            post['like_count'] = max(0, post['like_count'] - 1)
        liked = False
    else:
        new_lid = len(mock_db.likes) + 1
        mock_db.likes.append({'like_id': new_lid, 'user_id': viewer_id, 'post_id': post_id, 'comment_id': None})
        if post:
            post['like_count'] += 1
            # Add notification
            if post['user_id'] != viewer_id:
                mock_db.notifications.append({
                    'notification_id': len(mock_db.notifications) + 1,
                    'user_id': post['user_id'],
                    'actor_id': viewer_id,
                    'type': 'like',
                    'reference_id': post_id,
                    'is_read': False,
                    'created_at': 'Just now'
                })
        liked = True

    return jsonify({'success': True, 'liked': liked, 'like_count': post['like_count'] if post else 0, 'source': 'mock'})

@interaction_bp.route('/save/post/<int:post_id>', methods=['POST'])
def toggle_save_post(post_id):
    viewer_id = session.get('user_id', 1)
    status = test_db_connection()
    if status['connected']:
        try:
            conn = get_connection(include_db=True)
            cur = conn.cursor(dictionary=True)
            cur.execute("SELECT id FROM Saved_Post WHERE user_id = %s AND post_id = %s", (viewer_id, post_id))
            existing = cur.fetchone()

            if existing:
                cur.execute("DELETE FROM Saved_Post WHERE id = %s", (existing['id'],))
                saved = False
            else:
                cur.execute("INSERT INTO Saved_Post (user_id, post_id) VALUES (%s, %s)", (viewer_id, post_id))
                saved = True

            conn.commit()
            cur.close()
            conn.close()
            return jsonify({'success': True, 'saved': saved, 'source': 'mysql'})
        except mysql.connector.Error as e:
            return jsonify({'success': False, 'error': f"[{e.errno}] {e.msg}"}), 400

    existing = next((s for s in mock_db.saved_posts if s['user_id'] == viewer_id and s['post_id'] == post_id), None)
    if existing:
        mock_db.saved_posts.remove(existing)
        saved = False
    else:
        mock_db.saved_posts.append({'id': len(mock_db.saved_posts) + 1, 'user_id': viewer_id, 'post_id': post_id})
        saved = True
    return jsonify({'success': True, 'saved': saved, 'source': 'mock'})

@interaction_bp.route('/comments/<int:post_id>', methods=['GET'])
def get_comments(post_id):
    status = test_db_connection()
    if status['connected']:
        try:
            conn = get_connection(include_db=True)
            cur = conn.cursor(dictionary=True)
            cur.execute("""
            SELECT c.comment_id, c.post_id, c.user_id, c.parent_comment_id,
                   c.comment_text, c.like_count, c.created_at,
                   u.username, u.full_name, u.is_verified
              FROM Comment c
              JOIN User u ON u.user_id = c.user_id
             WHERE c.post_id = %s
             ORDER BY c.created_at ASC;
            """, (post_id,))
            rows = cur.fetchall()
            cur.close()
            conn.close()
            return jsonify({'success': True, 'comments': rows, 'source': 'mysql'})
        except mysql.connector.Error:
            pass

    rows = []
    for c in mock_db.comments:
        if c['post_id'] == post_id:
            user = next((u for u in mock_db.users if u['user_id'] == c['user_id']), None)
            c_copy = dict(c)
            c_copy['username'] = user['username'] if user else 'user'
            c_copy['full_name'] = user['full_name'] if user else ''
            c_copy['is_verified'] = user['is_verified'] if user else False
            rows.append(c_copy)
    return jsonify({'success': True, 'comments': rows, 'source': 'mock'})

@interaction_bp.route('/comments/create', methods=['POST'])
def add_comment():
    viewer_id = session.get('user_id', 1)
    data = request.get_json() or {}
    post_id = data.get('post_id')
    parent_comment_id = data.get('parent_comment_id') # Can be None
    comment_text = data.get('comment_text', '').strip()

    if not comment_text:
        return jsonify({'success': False, 'error': 'comment_text cannot be empty'}), 400

    status = test_db_connection()
    if status['connected']:
        try:
            conn = get_connection(include_db=True)
            cur = conn.cursor(dictionary=True)
            # Triggers trg_comment_bi checks parent_comment_id belongs to same post_id
            # Triggers trg_comment_ai automatically updates Post.comment_count & inserts Notification!
            cur.execute("""INSERT INTO Comment (post_id, user_id, parent_comment_id, comment_text)
                           VALUES (%s, %s, %s, %s)""",
                        (post_id, viewer_id, parent_comment_id if parent_comment_id else None, comment_text))
            conn.commit()
            new_cid = cur.lastrowid

            cur.execute("SELECT comment_count FROM Post WHERE post_id = %s", (post_id,))
            new_total = cur.fetchone()['comment_count']

            cur.close()
            conn.close()
            return jsonify({'success': True, 'comment_id': new_cid, 'comment_count': new_total, 'source': 'mysql'})
        except mysql.connector.Error as e:
            return jsonify({'success': False, 'error': f"[{e.errno}] {e.msg}"}), 400

    # Mock
    new_cid = len(mock_db.comments) + 1
    mock_db.comments.append({
        'comment_id': new_cid,
        'post_id': post_id,
        'user_id': viewer_id,
        'parent_comment_id': parent_comment_id,
        'comment_text': comment_text,
        'like_count': 0,
        'created_at': 'Just now'
    })
    post = next((p for p in mock_db.posts if p['post_id'] == post_id), None)
    if post:
        post['comment_count'] += 1
        if post['user_id'] != viewer_id:
            mock_db.notifications.append({
                'notification_id': len(mock_db.notifications) + 1,
                'user_id': post['user_id'],
                'actor_id': viewer_id,
                'type': 'comment',
                'reference_id': new_cid,
                'is_read': False,
                'created_at': 'Just now'
            })

    return jsonify({'success': True, 'comment_id': new_cid, 'comment_count': post['comment_count'] if post else 1, 'source': 'mock'})

@interaction_bp.route('/notifications', methods=['GET'])
def get_notifications():
    viewer_id = session.get('user_id', 1)
    status = test_db_connection()
    if status['connected']:
        try:
            conn = get_connection(include_db=True)
            cur = conn.cursor(dictionary=True)
            cur.execute("""
            SELECT n.notification_id, n.user_id, n.actor_id, n.type, n.reference_id,
                   n.is_read, n.created_at, u.username AS actor_username, u.full_name AS actor_name
              FROM Notification n
              LEFT JOIN User u ON u.user_id = n.actor_id
             WHERE n.user_id = %s
             ORDER BY n.created_at DESC
             LIMIT 50;
            """, (viewer_id,))
            notifs = cur.fetchall()
            cur.close()
            conn.close()
            return jsonify({'success': True, 'notifications': notifs, 'source': 'mysql'})
        except mysql.connector.Error:
            pass

    notifs = []
    for n in reversed(mock_db.notifications):
        if n['user_id'] == viewer_id:
            actor = next((u for u in mock_db.users if u['user_id'] == n['actor_id']), None)
            nc = dict(n)
            nc['actor_username'] = actor['username'] if actor else 'someone'
            nc['actor_name'] = actor['full_name'] if actor else ''
            notifs.append(nc)
    return jsonify({'success': True, 'notifications': notifs, 'source': 'mock'})

@interaction_bp.route('/notifications/read/<int:notification_id>', methods=['POST'])
def mark_read(notification_id):
    status = test_db_connection()
    if status['connected']:
        try:
            conn = get_connection(include_db=True)
            cur = conn.cursor()
            cur.execute("UPDATE Notification SET is_read = TRUE WHERE notification_id = %s", (notification_id,))
            conn.commit()
            cur.close()
            conn.close()
            return jsonify({'success': True, 'source': 'mysql'})
        except mysql.connector.Error as e:
            return jsonify({'success': False, 'error': e.msg}), 400

    for n in mock_db.notifications:
        if n['notification_id'] == notification_id:
            n['is_read'] = True
    return jsonify({'success': True, 'source': 'mock'})
