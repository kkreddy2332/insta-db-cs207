from flask import Blueprint, jsonify, request, session
from backend.db import get_connection, test_db_connection, mock_db
import mysql.connector

chat_bp = Blueprint('chat', __name__, url_prefix='/api/chat')

@chat_bp.route('/conversations', methods=['GET'])
def get_conversations():
    viewer_id = session.get('user_id', 1)
    status = test_db_connection()
    if status['connected']:
        try:
            conn = get_connection(include_db=True)
            cur = conn.cursor(dictionary=True)
            cur.execute("""
            SELECT c.conversation_id, c.is_group, c.created_at,
                   (SELECT message_text FROM Message m WHERE m.conversation_id = c.conversation_id ORDER BY m.sent_at DESC LIMIT 1) AS last_message,
                   (SELECT sent_at FROM Message m WHERE m.conversation_id = c.conversation_id ORDER BY m.sent_at DESC LIMIT 1) AS last_sent_at
              FROM Conversation c
              JOIN Conversation_Participant cp ON cp.conversation_id = c.conversation_id
             WHERE cp.user_id = %s
             ORDER BY last_sent_at DESC, c.created_at DESC;
            """, (viewer_id,))
            convs = cur.fetchall()

            for conv in convs:
                cur.execute("""
                SELECT u.user_id, u.username, u.full_name, u.is_verified
                  FROM User u
                  JOIN Conversation_Participant cp ON cp.user_id = u.user_id
                 WHERE cp.conversation_id = %s;
                """, (conv['conversation_id'],))
                conv['participants'] = cur.fetchall()

            cur.close()
            conn.close()
            return jsonify({'success': True, 'conversations': convs, 'source': 'mysql'})
        except mysql.connector.Error:
            pass

    # Mock
    convs = []
    for c in mock_db.conversations:
        if viewer_id in c['participants']:
            parts = [u for u in mock_db.users if u['user_id'] in c['participants']]
            msgs = [m for m in mock_db.messages if m['conversation_id'] == c['conversation_id']]
            last_msg = msgs[-1] if msgs else None
            convs.append({
                'conversation_id': c['conversation_id'],
                'is_group': c['is_group'],
                'created_at': c['created_at'],
                'last_message': last_msg['message_text'] if last_msg else 'Started a conversation',
                'last_sent_at': last_msg['sent_at'] if last_msg else c['created_at'],
                'participants': parts
            })
    return jsonify({'success': True, 'conversations': convs, 'source': 'mock'})

@chat_bp.route('/messages/<int:conv_id>', methods=['GET'])
def get_messages(conv_id):
    viewer_id = session.get('user_id', 1)
    status = test_db_connection()
    if status['connected']:
        try:
            conn = get_connection(include_db=True)
            cur = conn.cursor(dictionary=True)
            cur.execute("""
            SELECT m.message_id, m.conversation_id, m.sender_id, m.message_text, m.sent_at,
                   u.username AS sender_username, u.full_name AS sender_name
              FROM Message m
              JOIN User u ON u.user_id = m.sender_id
             WHERE m.conversation_id = %s
             ORDER BY m.sent_at ASC;
            """, (conv_id,))
            msgs = cur.fetchall()

            # Mark read
            cur.execute("""INSERT IGNORE INTO Message_Read (message_id, user_id)
                           SELECT message_id, %s FROM Message WHERE conversation_id = %s""", (viewer_id, conv_id))
            conn.commit()

            cur.close()
            conn.close()
            return jsonify({'success': True, 'messages': msgs, 'source': 'mysql'})
        except mysql.connector.Error as e:
            return jsonify({'success': False, 'error': e.msg}), 400

    msgs = []
    for m in mock_db.messages:
        if m['conversation_id'] == conv_id:
            sender = next((u for u in mock_db.users if u['user_id'] == m['sender_id']), None)
            mc = dict(m)
            mc['sender_username'] = sender['username'] if sender else 'user'
            mc['sender_name'] = sender['full_name'] if sender else ''
            msgs.append(mc)
    return jsonify({'success': True, 'messages': msgs, 'source': 'mock'})

@chat_bp.route('/send', methods=['POST'])
def send_message():
    viewer_id = session.get('user_id', 1)
    data = request.get_json() or {}
    conv_id = data.get('conversation_id')
    text = data.get('message_text', '').strip()

    if not text:
        return jsonify({'success': False, 'error': 'message_text cannot be empty'}), 400

    status = test_db_connection()
    if status['connected']:
        try:
            conn = get_connection(include_db=True)
            cur = conn.cursor(dictionary=True)
            # Trigger trg_message_bi checks sender is a participant!
            cur.execute("""INSERT INTO Message (conversation_id, sender_id, message_text)
                           VALUES (%s, %s, %s)""", (conv_id, viewer_id, text))
            conn.commit()
            new_mid = cur.lastrowid
            cur.close()
            conn.close()
            return jsonify({'success': True, 'message_id': new_mid, 'source': 'mysql'})
        except mysql.connector.Error as e:
            return jsonify({'success': False, 'error': f"[{e.errno}] {e.msg}"}), 400

    new_mid = len(mock_db.messages) + 1
    mock_db.messages.append({
        'message_id': new_mid,
        'conversation_id': conv_id,
        'sender_id': viewer_id,
        'message_text': text,
        'sent_at': 'Just now',
        'reads': [viewer_id]
    })
    return jsonify({'success': True, 'message_id': new_mid, 'source': 'mock'})

@chat_bp.route('/create', methods=['POST'])
def create_conversation():
    viewer_id = session.get('user_id', 1)
    data = request.get_json() or {}
    participant_ids = data.get('participant_ids', [])
    initial_message = data.get('initial_message', '').strip()

    all_participants = list(set([viewer_id] + participant_ids))
    is_group = len(all_participants) > 2

    status = test_db_connection()
    if status['connected']:
        conn = get_connection(include_db=True)
        cur = conn.cursor(dictionary=True)
        try:
            # Transaction (TX3 style)
            cur.execute("START TRANSACTION")
            cur.execute("INSERT INTO Conversation (is_group) VALUES (%s)", (is_group,))
            conv_id = cur.lastrowid

            for uid in all_participants:
                cur.execute("INSERT INTO Conversation_Participant (conversation_id, user_id) VALUES (%s, %s)",
                            (conv_id, uid))

            if initial_message:
                cur.execute("INSERT INTO Message (conversation_id, sender_id, message_text) VALUES (%s, %s, %s)",
                            (conv_id, viewer_id, initial_message))

            conn.commit()
            cur.close()
            conn.close()
            return jsonify({'success': True, 'conversation_id': conv_id, 'source': 'mysql'})
        except mysql.connector.Error as e:
            conn.rollback()
            cur.close()
            conn.close()
            return jsonify({'success': False, 'error': f"[{e.errno}] {e.msg}"}), 400

    new_cid = len(mock_db.conversations) + 1
    mock_db.conversations.append({
        'conversation_id': new_cid,
        'is_group': is_group,
        'participants': all_participants,
        'created_at': 'Just now'
    })
    if initial_message:
        mock_db.messages.append({
            'message_id': len(mock_db.messages) + 1,
            'conversation_id': new_cid,
            'sender_id': viewer_id,
            'message_text': initial_message,
            'sent_at': 'Just now',
            'reads': [viewer_id]
        })
    return jsonify({'success': True, 'conversation_id': new_cid, 'source': 'mock'})
