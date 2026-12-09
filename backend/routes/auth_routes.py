from flask import Blueprint, jsonify, request, session
from backend.db import get_connection, test_db_connection, mock_db
import mysql.connector

auth_bp = Blueprint('auth', __name__, url_prefix='/api/auth')

@auth_bp.route('/users', methods=['GET'])
def get_users():
    """
    Returns list of users for user-switching and testing.
    Uses vw_public_user_profile view when connected to MySQL.
    """
    status = test_db_connection()
    if status['connected']:
        try:
            conn = get_connection(include_db=True)
            cur = conn.cursor(dictionary=True)
            cur.execute("""SELECT user_id, username, full_name, bio, is_private,
                                  is_verified, follower_count, following_count, post_count
                             FROM vw_public_user_profile
                            ORDER BY user_id""")
            rows = cur.fetchall()
            cur.close()
            conn.close()
            return jsonify({'success': True, 'users': rows, 'source': 'mysql'})
        except mysql.connector.Error:
            pass

    # Fallback to mock_db
    return jsonify({'success': True, 'users': mock_db.users, 'source': 'mock'})

@auth_bp.route('/current', methods=['GET'])
def get_current_user():
    current_id = session.get('user_id', 1)
    status = test_db_connection()
    if status['connected']:
        try:
            conn = get_connection(include_db=True)
            cur = conn.cursor(dictionary=True)
            cur.execute("""SELECT user_id, username, email, full_name, bio, is_private,
                                  is_verified, follower_count, following_count, post_count,
                                  date_of_birth, created_at
                             FROM User WHERE user_id = %s""", (current_id,))
            user = cur.fetchone()
            cur.close()
            conn.close()
            if user:
                return jsonify({'success': True, 'user': user, 'source': 'mysql'})
        except mysql.connector.Error:
            pass

    user = next((u for u in mock_db.users if u['user_id'] == current_id), mock_db.users[0])
    return jsonify({'success': True, 'user': user, 'source': 'mock'})

@auth_bp.route('/switch/<int:user_id>', methods=['POST'])
def switch_user(user_id):
    session['user_id'] = user_id
    return jsonify({'success': True, 'active_user_id': user_id, 'message': f'Switched active user to #{user_id}'})

@auth_bp.route('/update_bio', methods=['POST'])
def update_bio():
    data = request.get_json() or {}
    new_bio = data.get('bio', '')
    user_id = session.get('user_id', 1)

    status = test_db_connection()
    if status['connected']:
        try:
            conn = get_connection(include_db=True)
            cur = conn.cursor()
            cur.execute("UPDATE User SET bio = %s WHERE user_id = %s", (new_bio, user_id))
            conn.commit()
            cur.close()
            conn.close()
            return jsonify({'success': True, 'bio': new_bio, 'source': 'mysql'})
        except mysql.connector.Error as e:
            return jsonify({'success': False, 'error': f"[{e.errno}] {e.msg}"}), 400

    for u in mock_db.users:
        if u['user_id'] == user_id:
            u['bio'] = new_bio
            break
    return jsonify({'success': True, 'bio': new_bio, 'source': 'mock'})
