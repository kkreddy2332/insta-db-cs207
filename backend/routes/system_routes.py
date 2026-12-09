from flask import Blueprint, jsonify, request
import os
from backend.config import Config
from backend.db import test_db_connection, init_database_all, get_connection
import mysql.connector

system_bp = Blueprint('system', __name__, url_prefix='/api/system')

@system_bp.route('/status', methods=['GET'])
def get_system_status():
    status = test_db_connection()
    tables = []
    triggers = []
    views = []
    procedures = []

    if status['connected'] and status['database_exists']:
        try:
            conn = get_connection(include_db=True)
            cur = conn.cursor(dictionary=True)
            
            # List tables
            cur.execute("""
            SELECT TABLE_NAME, TABLE_ROWS, DATA_LENGTH
              FROM information_schema.TABLES
             WHERE TABLE_SCHEMA = %s AND TABLE_TYPE = 'BASE TABLE';
            """, (Config.MYSQL_DATABASE,))
            tables = cur.fetchall()

            # List triggers
            cur.execute("""
            SELECT TRIGGER_NAME, EVENT_MANIPULATION, EVENT_OBJECT_TABLE, ACTION_TIMING
              FROM information_schema.TRIGGERS
             WHERE TRIGGER_SCHEMA = %s;
            """, (Config.MYSQL_DATABASE,))
            triggers = cur.fetchall()

            # List views
            cur.execute("""
            SELECT TABLE_NAME FROM information_schema.VIEWS
             WHERE TABLE_SCHEMA = %s;
            """, (Config.MYSQL_DATABASE,))
            views = cur.fetchall()

            # List routines
            cur.execute("""
            SELECT ROUTINE_NAME, ROUTINE_TYPE
              FROM information_schema.ROUTINES
             WHERE ROUTINE_SCHEMA = %s;
            """, (Config.MYSQL_DATABASE,))
            procedures = cur.fetchall()

            cur.close()
            conn.close()
        except mysql.connector.Error as e:
            status['db_error'] = e.msg

    return jsonify({
        'success': True,
        'connection': status,
        'tables': tables,
        'table_count': len(tables),
        'triggers': triggers,
        'trigger_count': len(triggers),
        'views': views,
        'procedures': procedures
    })

@system_bp.route('/config', methods=['POST'])
def update_db_config():
    data = request.get_json() or {}
    host = data.get('host')
    port = data.get('port')
    user = data.get('user')
    password = data.get('password')
    database = data.get('database')

    Config.update_credentials(host, port, user, password, database)

    # Save to .env file for persistence
    env_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '.env'))
    env_content = f"""MYSQL_HOST={Config.MYSQL_HOST}
MYSQL_PORT={Config.MYSQL_PORT}
MYSQL_USER={Config.MYSQL_USER}
MYSQL_PASSWORD={Config.MYSQL_PASSWORD}
MYSQL_DATABASE={Config.MYSQL_DATABASE}
SECRET_KEY={Config.SECRET_KEY}
"""
    with open(env_path, 'w', encoding='utf-8') as f:
        f.write(env_content)

    new_status = test_db_connection()
    return jsonify({
        'success': True,
        'message': 'Configuration updated and tested',
        'connection': new_status
    })

@system_bp.route('/init-db', methods=['POST'])
def init_db():
    status = test_db_connection()
    if not status['connected']:
        return jsonify({
            'success': False,
            'error': f"Cannot initialize: Cannot connect to MySQL server. {status['error']}"
        }), 400

    try:
        summary = init_database_all()
        return jsonify({
            'success': True,
            'message': 'Database scripts executed successfully',
            'summary': summary
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@system_bp.route('/schema-diagram', methods=['GET'])
def get_schema_diagram():
    """
    Returns visual ER and schema metadata for the 20 tables.
    """
    schema_tables = [
        {'name': 'User', 'group': 'Identity', 'pk': 'user_id', 'cols': ['user_id', 'username', 'email', 'full_name', 'bio', 'date_of_birth', 'is_private', 'is_verified', 'follower_count', 'following_count', 'post_count', 'created_at']},
        {'name': 'Follow', 'group': 'Social Graph', 'pk': 'follow_id', 'cols': ['follow_id', 'follower_id (FK)', 'followee_id (FK)', 'status', 'created_at']},
        {'name': 'Close_Friends', 'group': 'Social Graph', 'pk': 'id', 'cols': ['id', 'user_id (FK)', 'friend_id (FK)', 'created_at']},
        {'name': 'Post', 'group': 'Content', 'pk': 'post_id', 'cols': ['post_id', 'user_id (FK)', 'caption', 'post_type', 'like_count', 'comment_count', 'created_at']},
        {'name': 'Audio', 'group': 'Content', 'pk': 'audio_id', 'cols': ['audio_id', 'title', 'artist', 'source_post_id (FK)']},
        {'name': 'Post_Media', 'group': 'Content', 'pk': 'media_id', 'cols': ['media_id', 'post_id (FK)', 'media_url', 'media_type', 'order_index', 'audio_id (FK)']},
        {'name': 'Comment', 'group': 'Content', 'pk': 'comment_id', 'cols': ['comment_id', 'post_id (FK)', 'user_id (FK)', 'parent_comment_id (FK)', 'comment_text', 'like_count', 'created_at']},
        {'name': 'Story', 'group': 'Content', 'pk': 'story_id', 'cols': ['story_id', 'user_id (FK)', 'media_url', 'visibility', 'created_at', 'expires_at']},
        {'name': 'Story_View', 'group': 'Content', 'pk': 'id', 'cols': ['id', 'story_id (FK)', 'viewer_id (FK)', 'viewed_at']},
        {'name': 'Highlight', 'group': 'Content', 'pk': 'highlight_id', 'cols': ['highlight_id', 'user_id (FK)', 'title', 'cover_media_url']},
        {'name': 'Highlight_Story', 'group': 'Content', 'pk': '(highlight_id, story_id)', 'cols': ['highlight_id (FK)', 'story_id (FK)']},
        {'name': 'Likes', 'group': 'Engagement', 'pk': 'like_id', 'cols': ['like_id', 'user_id (FK)', 'post_id (FK)', 'comment_id (FK)', 'created_at']},
        {'name': 'Saved_Post', 'group': 'Engagement', 'pk': 'id', 'cols': ['id', 'user_id (FK)', 'post_id (FK)', 'saved_at']},
        {'name': 'Hashtag', 'group': 'Discovery', 'pk': 'hashtag_id', 'cols': ['hashtag_id', 'tag_name']},
        {'name': 'Post_Hashtag', 'group': 'Discovery', 'pk': '(post_id, hashtag_id)', 'cols': ['post_id (FK)', 'hashtag_id (FK)']},
        {'name': 'Conversation', 'group': 'Messaging', 'pk': 'conversation_id', 'cols': ['conversation_id', 'is_group', 'created_at']},
        {'name': 'Conversation_Participant', 'group': 'Messaging', 'pk': '(conversation_id, user_id)', 'cols': ['conversation_id (FK)', 'user_id (FK)', 'joined_at']},
        {'name': 'Message', 'group': 'Messaging', 'pk': 'message_id', 'cols': ['message_id', 'conversation_id (FK)', 'sender_id (FK)', 'message_text', 'sent_at']},
        {'name': 'Message_Read', 'group': 'Messaging', 'pk': '(message_id, user_id)', 'cols': ['message_id (FK)', 'user_id (FK)', 'read_at']},
        {'name': 'Notification', 'group': 'Notifications', 'pk': 'notification_id', 'cols': ['notification_id', 'user_id (FK)', 'actor_id (FK)', 'type', 'reference_id', 'is_read', 'created_at']}
    ]

    relationships = [
        {'from': 'Follow', 'to': 'User', 'type': 'M:1 (follower_id, followee_id)'},
        {'from': 'Close_Friends', 'to': 'User', 'type': 'M:1 (user_id, friend_id)'},
        {'from': 'Post', 'to': 'User', 'type': 'M:1 (user_id)'},
        {'from': 'Post_Media', 'to': 'Post', 'type': 'M:1 (post_id)'},
        {'from': 'Post_Media', 'to': 'Audio', 'type': 'M:1 (audio_id)'},
        {'from': 'Audio', 'to': 'Post', 'type': 'M:1 (source_post_id)'},
        {'from': 'Comment', 'to': 'Post', 'type': 'M:1 (post_id)'},
        {'from': 'Comment', 'to': 'User', 'type': 'M:1 (user_id)'},
        {'from': 'Comment', 'to': 'Comment', 'type': 'M:1 Composite FK (parent_comment_id, post_id)'},
        {'from': 'Story', 'to': 'User', 'type': 'M:1 (user_id)'},
        {'from': 'Story_View', 'to': 'Story', 'type': 'M:1 (story_id)'},
        {'from': 'Story_View', 'to': 'User', 'type': 'M:1 (viewer_id)'},
        {'from': 'Highlight', 'to': 'User', 'type': 'M:1 (user_id)'},
        {'from': 'Highlight_Story', 'to': 'Highlight', 'type': 'M:M (highlight_id)'},
        {'from': 'Highlight_Story', 'to': 'Story', 'type': 'M:M (story_id)'},
        {'from': 'Likes', 'to': 'User', 'type': 'M:1 (user_id)'},
        {'from': 'Likes', 'to': 'Post', 'type': 'Exclusive Arc (post_id XOR comment_id)'},
        {'from': 'Likes', 'to': 'Comment', 'type': 'Exclusive Arc (post_id XOR comment_id)'},
        {'from': 'Saved_Post', 'to': 'User', 'type': 'M:1 (user_id)'},
        {'from': 'Saved_Post', 'to': 'Post', 'type': 'M:1 (post_id)'},
        {'from': 'Post_Hashtag', 'to': 'Post', 'type': 'M:M (post_id)'},
        {'from': 'Post_Hashtag', 'to': 'Hashtag', 'type': 'M:M (hashtag_id)'},
        {'from': 'Conversation_Participant', 'to': 'Conversation', 'type': 'M:M (conversation_id)'},
        {'from': 'Conversation_Participant', 'to': 'User', 'type': 'M:M (user_id)'},
        {'from': 'Message', 'to': 'Conversation', 'type': 'M:1 (conversation_id)'},
        {'from': 'Message', 'to': 'User', 'type': 'M:1 (sender_id)'},
        {'from': 'Message_Read', 'to': 'Message', 'type': 'M:M (message_id)'},
        {'from': 'Notification', 'to': 'User', 'type': 'M:1 (user_id, actor_id)'}
    ]

    return jsonify({
        'success': True,
        'tables': schema_tables,
        'relationships': relationships
    })
