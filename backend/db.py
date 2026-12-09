import mysql.connector
from mysql.connector import errorcode
import os
import re
from backend.config import Config

def get_connection(include_db=True):
    """
    Step 1 of Tutorial: Open connection to MySQL using mysql.connector
    Autocommit is OFF by default in Python DB API.
    """
    params = Config.get_db_params(include_db=include_db)
    return mysql.connector.connect(**params)

def test_db_connection():
    """
    Tests if MySQL server is reachable with configured credentials.
    """
    try:
        conn = get_connection(include_db=False)
        server_info = conn.server_info
        cur = conn.cursor()
        cur.execute("SHOW DATABASES LIKE %s", (Config.MYSQL_DATABASE,))
        db_exists = cur.fetchone() is not None
        cur.close()
        conn.close()
        return {
            'connected': True,
            'server_info': server_info,
            'database_exists': db_exists,
            'database_name': Config.MYSQL_DATABASE,
            'user': Config.MYSQL_USER,
            'host': Config.MYSQL_HOST,
            'port': Config.MYSQL_PORT,
            'error': None
        }
    except mysql.connector.Error as err:
        return {
            'connected': False,
            'server_info': None,
            'database_exists': False,
            'database_name': Config.MYSQL_DATABASE,
            'user': Config.MYSQL_USER,
            'host': Config.MYSQL_HOST,
            'port': Config.MYSQL_PORT,
            'error': f"[{err.errno}] {err.msg}"
        }

def execute_sql_file(file_path):
    """
    Executes a multi-statement SQL script file (handling DELIMITER //, $$, etc.)
    following the transaction/commit standards from the tutorial.
    """
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"SQL file not found: {file_path}")

    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()

    conn = get_connection(include_db=False)
    cur = conn.cursor()
    
    # Process blocks taking into account DELIMITER changes
    current_delimiter = ';'
    statements = []
    current_stmt = []
    
    lines = content.split('\n')
    for line in lines:
        stripped = line.strip()
        if stripped.upper().startswith('DELIMITER'):
            # Change delimiter
            parts = stripped.split()
            if len(parts) >= 2:
                current_delimiter = parts[1]
            continue
        
        if not stripped or stripped.startswith('--'):
            continue
            
        current_stmt.append(line)
        
        # Check if statement ends with current delimiter
        if line.rstrip().endswith(current_delimiter):
            joined = '\n'.join(current_stmt)
            # Remove delimiter from end
            if current_delimiter != ';':
                joined = joined.rstrip()[:-len(current_delimiter)]
            else:
                joined = joined.rstrip()[:-1]
            joined = joined.strip()
            if joined:
                statements.append(joined)
            current_stmt = []

    if current_stmt:
        joined = '\n'.join(current_stmt).strip()
        if joined:
            statements.append(joined)

    results = []
    for stmt in statements:
        # Ignore comments or pure USE commands if handled
        if not stmt or stmt.startswith('/*'):
            continue
        try:
            cur.execute(stmt)
            # Consume any multi-results
            while cur.nextresult():
                pass
            results.append({'statement': stmt[:60] + '...', 'status': 'OK'})
        except mysql.connector.Error as e:
            results.append({'statement': stmt[:60] + '...', 'status': f'ERROR: {e.msg}'})

    conn.commit()
    cur.close()
    conn.close()
    return results

def init_database_all():
    """
    Executes 01_schema.sql, 02_triggers.sql, 03_sample_data.sql, 04_queries_and_objects.sql in order.
    Prefers native mysql CLI for perfect DELIMITER handling, with fallback to Python parser.
    """
    import subprocess
    base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
    run_all_file = os.path.join(base_dir, '00_run_all.sql')

    mysql_bin = r"C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe"
    params = Config.get_db_params(include_db=False)
    
    if os.path.exists(mysql_bin):
        cmd = [
            mysql_bin,
            f"-h{params['host']}",
            f"-P{params['port']}",
            f"-u{params['user']}",
            f"-p{params['password']}",
            "-e",
            f"SOURCE {run_all_file.replace(os.sep, '/')};"
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, cwd=base_dir)
        if result.returncode == 0:
            return {
                '00_run_all.sql': {'success': True, 'engine': 'mysql_cli', 'message': 'All tables, triggers, views, and data loaded successfully'}
            }

    # Fallback to python file parser
    files = [
        os.path.join(base_dir, '01_schema.sql'),
        os.path.join(base_dir, '02_triggers.sql'),
        os.path.join(base_dir, '03_sample_data.sql'),
        os.path.join(base_dir, '04_queries_and_objects.sql')
    ]
    summary = {}
    for f in files:
        fname = os.path.basename(f)
        try:
            res = execute_sql_file(f)
            summary[fname] = {'success': True, 'count': len(res)}
        except Exception as e:
            summary[fname] = {'success': False, 'error': str(e)}
            break
    return summary


# =====================================================================
# FALLBACK MOCK STORE (Provides zero-setup instant demo experience)
# Loaded with the identical records from 03_sample_data.sql
# =====================================================================

class MockStore:
    def __init__(self):
        self.reset()

    def reset(self):
        self.users = [
            {'user_id': 1, 'username': 'koushik_reddy', 'email': 'koushik@iiti.ac.in', 'full_name': 'Kadapala Koushik Reddy', 'bio': 'CSE Undergraduate at IIT Indore 🚀 | Systems & Database Architect', 'is_private': False, 'is_verified': True, 'follower_count': 12, 'following_count': 6, 'post_count': 3, 'date_of_birth': '2007-08-31', 'created_at': '2026-08-01 10:00:00'},
            {'user_id': 2, 'username': 'ananya_sharma', 'email': 'ananya@iiti.ac.in', 'full_name': 'Ananya Sharma', 'bio': 'Building autonomous robots in the makerspace 🛠️ | IITI Robotics Club', 'is_private': False, 'is_verified': False, 'follower_count': 5, 'following_count': 4, 'post_count': 2, 'date_of_birth': '2007-05-15', 'created_at': '2026-08-02 11:30:00'},
            {'user_id': 3, 'username': 'iit_indore', 'email': 'admin@iiti.ac.in', 'full_name': 'IIT Indore Official', 'bio': 'Official campus updates, research breakthroughs & university events 🏛️', 'is_private': False, 'is_verified': True, 'follower_count': 15, 'following_count': 5, 'post_count': 1, 'date_of_birth': '2009-02-17', 'created_at': '2026-08-01 09:00:00'},
            {'user_id': 4, 'username': 'tech_geek', 'email': 'techgeek@gmail.com', 'full_name': 'Rahul Sharma', 'bio': 'Coding, distributed systems, Linux kernels & espresso ☕', 'is_private': True, 'is_verified': False, 'follower_count': 0, 'following_count': 3, 'post_count': 0, 'date_of_birth': '2000-11-20', 'created_at': '2026-08-05 14:20:00'},
            {'user_id': 5, 'username': 'travel_diaries', 'email': 'travel@yahoo.com', 'full_name': 'Priya Patel', 'bio': 'Exploring India one heritage city at a time 🌴📸', 'is_private': False, 'is_verified': False, 'follower_count': 2, 'following_count': 2, 'post_count': 0, 'date_of_birth': '1998-03-10', 'created_at': '2026-08-06 16:45:00'},
            {'user_id': 6, 'username': 'motilal', 'email': 'motilal@iiti.ac.in', 'full_name': 'Motilal', 'bio': 'CSE at IIT Indore | Distributed Algorithms & Database Engines 💻', 'is_private': False, 'is_verified': True, 'follower_count': 8, 'following_count': 4, 'post_count': 1, 'date_of_birth': '2005-03-20', 'created_at': '2026-08-07 10:00:00'},
            {'user_id': 7, 'username': 'sunil', 'email': 'sunil@iiti.ac.in', 'full_name': 'Sunil', 'bio': 'IIT Indore | Machine Learning & Storage Optimization ⚡', 'is_private': False, 'is_verified': False, 'follower_count': 6, 'following_count': 3, 'post_count': 2, 'date_of_birth': '2005-07-14', 'created_at': '2026-08-07 11:30:00'},
            {'user_id': 8, 'username': 'arjun_verma', 'email': 'arjun@iiti.ac.in', 'full_name': 'Arjun Verma', 'bio': 'Competitive Programming @ IITI | Candidate Master | Rustacean 🐧', 'is_private': False, 'is_verified': False, 'follower_count': 6, 'following_count': 4, 'post_count': 1, 'date_of_birth': '2005-09-12', 'created_at': '2026-08-08 12:00:00'},
            {'user_id': 9, 'username': 'sneha_reddy', 'email': 'sneha@iiti.ac.in', 'full_name': 'Sneha Reddy', 'bio': 'EE Sophomore | Embedded Systems, IoT Telemetry & FPGA Design ⚡', 'is_private': False, 'is_verified': False, 'follower_count': 4, 'following_count': 3, 'post_count': 1, 'date_of_birth': '2006-01-22', 'created_at': '2026-08-09 14:00:00'},
            {'user_id': 10, 'username': 'rohit_meena', 'email': 'rohit@iiti.ac.in', 'full_name': 'Rohit Meena', 'bio': 'Astronomy Club Secretary | Astrophotography over Simrol hills 🔭🌌', 'is_private': False, 'is_verified': False, 'follower_count': 4, 'following_count': 3, 'post_count': 1, 'date_of_birth': '2004-11-05', 'created_at': '2026-08-10 16:30:00'},
            {'user_id': 11, 'username': 'tanvi_deshmukh', 'email': 'tanvi@iiti.ac.in', 'full_name': 'Tanvi Deshmukh', 'bio': 'Mechanical Engineering | Formula Student racecar chassis lead 🏎️💨', 'is_private': False, 'is_verified': False, 'follower_count': 5, 'following_count': 3, 'post_count': 1, 'date_of_birth': '2005-06-18', 'created_at': '2026-08-11 09:15:00'},
            {'user_id': 12, 'username': 'aditya_kumar', 'email': 'aditya@iiti.ac.in', 'full_name': 'Aditya Kumar', 'bio': 'Full-stack developer, open-source maintainer & hackathon enthusiast 🌐', 'is_private': False, 'is_verified': False, 'follower_count': 5, 'following_count': 3, 'post_count': 1, 'date_of_birth': '2005-12-01', 'created_at': '2026-08-12 11:00:00'},
            {'user_id': 13, 'username': 'campus_cult', 'email': 'cult@iiti.ac.in', 'full_name': 'IITI Cultural Club', 'bio': 'Music, dance, dramatics & annual fest celebrations 🎭🎸', 'is_private': False, 'is_verified': True, 'follower_count': 8, 'following_count': 2, 'post_count': 1, 'date_of_birth': '2010-04-15', 'created_at': '2026-08-01 10:00:00'},
            {'user_id': 14, 'username': 'sports_iiti', 'email': 'sports@iiti.ac.in', 'full_name': 'IITI Sports Council', 'bio': 'Inter-IIT champions in Cricket, Football, Badminton & Athletics 🏆⚽', 'is_private': False, 'is_verified': True, 'follower_count': 7, 'following_count': 2, 'post_count': 1, 'date_of_birth': '2010-08-20', 'created_at': '2026-08-01 10:00:00'},
            {'user_id': 15, 'username': 'iiti_placement', 'email': 'placement@iiti.ac.in', 'full_name': 'IITI Placement Cell', 'bio': 'Training & Placement updates, corporate summits & career guides 💼📈', 'is_private': False, 'is_verified': True, 'follower_count': 10, 'following_count': 2, 'post_count': 1, 'date_of_birth': '2011-01-10', 'created_at': '2026-08-01 10:00:00'},
            {'user_id': 16, 'username': 'dev_club', 'email': 'devclub@iiti.ac.in', 'full_name': 'The Programming Club IITI', 'bio': 'Codeathons, systems engineering workshops & Google Summer of Code 💻🔥', 'is_private': False, 'is_verified': True, 'follower_count': 14, 'following_count': 4, 'post_count': 1, 'date_of_birth': '2012-09-05', 'created_at': '2026-08-01 10:00:00'}
        ]

        self.follows = [
            {'follow_id': 1, 'follower_id': 1, 'followee_id': 2, 'status': 'accepted', 'created_at': '2026-08-10 10:00:00'},
            {'follow_id': 2, 'follower_id': 1, 'followee_id': 3, 'status': 'accepted', 'created_at': '2026-08-10 10:05:00'},
            {'follow_id': 3, 'follower_id': 2, 'followee_id': 1, 'status': 'accepted', 'created_at': '2026-08-10 10:10:00'},
            {'follow_id': 4, 'follower_id': 3, 'followee_id': 1, 'status': 'accepted', 'created_at': '2026-08-10 10:15:00'},
            {'follow_id': 5, 'follower_id': 4, 'followee_id': 1, 'status': 'accepted', 'created_at': '2026-08-10 10:20:00'},
            {'follow_id': 6, 'follower_id': 5, 'followee_id': 1, 'status': 'accepted', 'created_at': '2026-08-10 10:25:00'},
            {'follow_id': 7, 'follower_id': 1, 'followee_id': 6, 'status': 'accepted', 'created_at': '2026-08-10 10:30:00'},
            {'follow_id': 8, 'follower_id': 6, 'followee_id': 1, 'status': 'accepted', 'created_at': '2026-08-10 10:35:00'},
            {'follow_id': 9, 'follower_id': 1, 'followee_id': 7, 'status': 'accepted', 'created_at': '2026-08-10 10:40:00'},
            {'follow_id': 10, 'follower_id': 7, 'followee_id': 1, 'status': 'accepted', 'created_at': '2026-08-10 10:45:00'},
            {'follow_id': 11, 'follower_id': 1, 'followee_id': 8, 'status': 'accepted', 'created_at': '2026-08-10 10:50:00'},
            {'follow_id': 12, 'follower_id': 8, 'followee_id': 1, 'status': 'accepted', 'created_at': '2026-08-10 10:55:00'},
            {'follow_id': 13, 'follower_id': 1, 'followee_id': 16, 'status': 'accepted', 'created_at': '2026-08-10 11:00:00'},
            {'follow_id': 14, 'follower_id': 16, 'followee_id': 1, 'status': 'accepted', 'created_at': '2026-08-10 11:05:00'}
        ]

        self.close_friends = [
            {'id': 1, 'user_id': 1, 'friend_id': 2},
            {'id': 2, 'user_id': 1, 'friend_id': 6},
            {'id': 3, 'user_id': 1, 'friend_id': 7},
            {'id': 4, 'user_id': 2, 'friend_id': 1},
            {'id': 5, 'user_id': 6, 'friend_id': 1}
        ]

        self.posts = [
            {
                'post_id': 1, 'user_id': 1, 'username': 'koushik_reddy', 'caption': 'Working late in the makerspace on our DBMS project! #iitindore #coding #dbms',
                'post_type': 'image', 'like_count': 6, 'comment_count': 3, 'created_at': '2026-08-15 20:30:00',
                'media': [{'media_id': 1, 'media_url': 'https://images.unsplash.com/photo-1517694712202-14dd9538aa97?auto=format&fit=crop&w=1000&q=80', 'media_type': 'image', 'order_index': 0}],
                'hashtags': ['iitindore', 'coding', 'dbms']
            },
            {
                'post_id': 2, 'user_id': 2, 'username': 'ananya_sharma', 'caption': 'Sunset view from the hostel terrace ✨ #sunset #hostellife #simrol',
                'post_type': 'carousel', 'like_count': 3, 'comment_count': 0, 'created_at': '2026-08-16 18:45:00',
                'media': [
                    {'media_id': 2, 'media_url': 'https://images.unsplash.com/photo-1507525428034-b723cf961d3e?auto=format&fit=crop&w=1000&q=80', 'media_type': 'image', 'order_index': 0},
                    {'media_id': 3, 'media_url': 'https://images.unsplash.com/photo-1519046904884-53103b34b206?auto=format&fit=crop&w=1000&q=80', 'media_type': 'image', 'order_index': 1}
                ],
                'hashtags': ['sunset', 'hostellife', 'simrol']
            },
            {
                'post_id': 3, 'user_id': 3, 'username': 'iit_indore', 'caption': 'Welcome freshers to IIT Indore campus tour! #campus #iit #freshers',
                'post_type': 'video', 'like_count': 3, 'comment_count': 0, 'created_at': '2026-08-17 11:00:00',
                'media': [{'media_id': 4, 'media_url': '/static/videos/campus_tour.mp4', 'media_type': 'video', 'order_index': 0}],
                'hashtags': ['campus', 'iit', 'freshers']
            },
            {
                'post_id': 4, 'user_id': 1, 'username': 'koushik_reddy', 'caption': 'Quick gym session after classes. PPL split gains! 💪 #fitness #gym',
                'post_type': 'reel', 'like_count': 3, 'comment_count': 2, 'created_at': '2026-08-18 19:15:00',
                'audio': {'audio_id': 1, 'title': 'Gym Phonk Hardstyle', 'artist': 'DJ Workout'},
                'media': [{'media_id': 5, 'media_url': '/static/videos/coding_reel.mp4', 'media_type': 'video', 'order_index': 0}],
                'hashtags': ['fitness', 'gym']
            },
            {
                'post_id': 5, 'user_id': 6, 'username': 'motilal', 'caption': 'Distributed database benchmarking session at IIT Indore! 💻🚀 #iitindore #dbms #systems',
                'post_type': 'image', 'like_count': 3, 'comment_count': 2, 'created_at': '2026-08-19 14:00:00',
                'media': [{'media_id': 6, 'media_url': 'https://images.unsplash.com/photo-1555066931-4365d14bab8c?auto=format&fit=crop&w=1000&q=80', 'media_type': 'image', 'order_index': 0}],
                'hashtags': ['iitindore', 'dbms', 'systems']
            },
            {
                'post_id': 6, 'user_id': 7, 'username': 'sunil', 'caption': 'Early morning run around the campus lake. Beautiful weather today! 🌅 #iitindore #campus #morning',
                'post_type': 'image', 'like_count': 2, 'comment_count': 2, 'created_at': '2026-08-20 07:15:00',
                'media': [{'media_id': 7, 'media_url': 'https://images.unsplash.com/photo-1470240731273-7821a6eeb6bd?auto=format&fit=crop&w=1000&q=80', 'media_type': 'image', 'order_index': 0}],
                'hashtags': ['iitindore', 'campus', 'morning']
            },
            {
                'post_id': 7, 'user_id': 7, 'username': 'sunil', 'caption': 'Drone flight over the campus research park at sunset! 🌅🚁 #iitindore #drone #campus',
                'post_type': 'reel', 'like_count': 2, 'comment_count': 0, 'created_at': '2026-08-21 18:30:00',
                'audio': {'audio_id': 2, 'title': 'Simrol Sunset Beats', 'artist': 'Campus Lo-Fi'},
                'media': [{'media_id': 8, 'media_url': '/static/videos/drone_reel.mp4', 'media_type': 'video', 'order_index': 0}],
                'hashtags': ['iitindore', 'drone', 'campus']
            },
            {
                'post_id': 8, 'user_id': 8, 'username': 'arjun_verma', 'caption': 'Solved all 6 problems in today’s Codeforces Div 2 round! Hard work pays off 🎯 #coding #algorithms #iitindore',
                'post_type': 'image', 'like_count': 4, 'comment_count': 2, 'created_at': '2026-08-22 22:45:00',
                'media': [{'media_id': 9, 'media_url': 'https://images.unsplash.com/photo-1526374965328-7f61d4dc18c5?auto=format&fit=crop&w=1000&q=80', 'media_type': 'image', 'order_index': 0}],
                'hashtags': ['coding', 'algorithms', 'iitindore']
            },
            {
                'post_id': 9, 'user_id': 9, 'username': 'sneha_reddy', 'caption': 'Testing our IoT air quality sensor telemetry board in the hardware lab! 📡⚡ #electronics #iot #iitindore',
                'post_type': 'carousel', 'like_count': 2, 'comment_count': 1, 'created_at': '2026-08-23 15:20:00',
                'media': [
                    {'media_id': 10, 'media_url': 'https://images.unsplash.com/photo-1518770660439-4636190af475?auto=format&fit=crop&w=1000&q=80', 'media_type': 'image', 'order_index': 0},
                    {'media_id': 11, 'media_url': 'https://images.unsplash.com/photo-1581092160607-ee22621dd758?auto=format&fit=crop&w=1000&q=80', 'media_type': 'image', 'order_index': 1}
                ],
                'hashtags': ['electronics', 'iot', 'iitindore']
            },
            {
                'post_id': 10, 'user_id': 10, 'username': 'rohit_meena', 'caption': 'Clear winter sky tonight over Simrol. Captured the Orion Nebula from the observatory! 🌌🔭 #astronomy #stargazing',
                'post_type': 'image', 'like_count': 2, 'comment_count': 2, 'created_at': '2026-08-24 23:10:00',
                'media': [{'media_id': 12, 'media_url': 'https://images.unsplash.com/photo-1506703719100-a0f3a48c0f86?auto=format&fit=crop&w=1000&q=80', 'media_type': 'image', 'order_index': 0}],
                'hashtags': ['astronomy', 'stargazing']
            },
            {
                'post_id': 11, 'user_id': 11, 'username': 'tanvi_deshmukh', 'caption': 'Formula Student chassis fabrication complete! Ready for engine dyno testing 🏎️🔥 #racing #mechanical #formulastudent',
                'post_type': 'carousel', 'like_count': 2, 'comment_count': 1, 'created_at': '2026-08-25 17:00:00',
                'media': [
                    {'media_id': 13, 'media_url': 'https://images.unsplash.com/photo-1568605117036-5fe5e7bab0b7?auto=format&fit=crop&w=1000&q=80', 'media_type': 'image', 'order_index': 0},
                    {'media_id': 14, 'media_url': 'https://images.unsplash.com/photo-1511919884226-fd3cad34687c?auto=format&fit=crop&w=1000&q=80', 'media_type': 'image', 'order_index': 1}
                ],
                'hashtags': ['racing', 'mechanical', 'formulastudent']
            },
            {
                'post_id': 12, 'user_id': 12, 'username': 'aditya_kumar', 'caption': 'Shipped our new open-source CLI database visualizer! Check out the GitHub repo 🚀 #opensource #developer',
                'post_type': 'image', 'like_count': 2, 'comment_count': 1, 'created_at': '2026-08-26 12:30:00',
                'media': [{'media_id': 15, 'media_url': 'https://images.unsplash.com/photo-1461749280684-dccba630e2f6?auto=format&fit=crop&w=1000&q=80', 'media_type': 'image', 'order_index': 0}],
                'hashtags': ['opensource', 'developer']
            },
            {
                'post_id': 13, 'user_id': 13, 'username': 'campus_cult', 'caption': 'Highlights from the annual musical night at the amphitheatre! What an electric crowd 🎸🎤 #cultural #music #iitindore',
                'post_type': 'reel', 'like_count': 3, 'comment_count': 1, 'created_at': '2026-08-27 21:00:00',
                'audio': {'audio_id': 3, 'title': 'Amphitheatre Rock Vibes', 'artist': 'Campus Band'},
                'media': [{'media_id': 16, 'media_url': '/static/videos/campus_tour.mp4', 'media_type': 'video', 'order_index': 0}],
                'hashtags': ['cultural', 'music', 'iitindore']
            },
            {
                'post_id': 14, 'user_id': 14, 'username': 'sports_iiti', 'caption': 'Inter-department cricket championship final match highlights! Winning six on the last ball 🏏🏆 #sports #cricket',
                'post_type': 'video', 'like_count': 2, 'comment_count': 1, 'created_at': '2026-08-28 19:40:00',
                'media': [{'media_id': 17, 'media_url': '/static/videos/drone_reel.mp4', 'media_type': 'video', 'order_index': 0}],
                'hashtags': ['sports', 'cricket']
            },
            {
                'post_id': 15, 'user_id': 15, 'username': 'iiti_placement', 'caption': 'Session on high-frequency trading systems and cloud architecture tomorrow at 5 PM! 💼📊 #placement #careers',
                'post_type': 'image', 'like_count': 0, 'comment_count': 0, 'created_at': '2026-08-29 10:00:00',
                'media': [{'media_id': 18, 'media_url': 'https://images.unsplash.com/photo-1486406146926-c627a92ad1ab?auto=format&fit=crop&w=1000&q=80', 'media_type': 'image', 'order_index': 0}],
                'hashtags': ['placement', 'careers']
            },
            {
                'post_id': 16, 'user_id': 16, 'username': 'dev_club', 'caption': 'Hackathon 2026 kick-off! 36 hours of non-stop coding, pizza, and innovation 🍕💻 #hackathon #devclub',
                'post_type': 'carousel', 'like_count': 4, 'comment_count': 2, 'created_at': '2026-08-30 09:00:00',
                'media': [
                    {'media_id': 19, 'media_url': 'https://images.unsplash.com/photo-1504384308090-c894fdcc538d?auto=format&fit=crop&w=1000&q=80', 'media_type': 'image', 'order_index': 0},
                    {'media_id': 20, 'media_url': 'https://images.unsplash.com/photo-1531482615713-2afd69097998?auto=format&fit=crop&w=1000&q=80', 'media_type': 'image', 'order_index': 1}
                ],
                'hashtags': ['hackathon', 'devclub']
            },
            {
                'post_id': 17, 'user_id': 2, 'username': 'ananya_sharma', 'caption': 'Autonomous rover path-planning test in the obstacle corridor! 🤖✨ #robotics #makerspace',
                'post_type': 'image', 'like_count': 2, 'comment_count': 1, 'created_at': '2026-08-31 16:30:00',
                'media': [{'media_id': 21, 'media_url': 'https://images.unsplash.com/photo-1485827404703-89b55fcc595e?auto=format&fit=crop&w=1000&q=80', 'media_type': 'image', 'order_index': 0}],
                'hashtags': ['robotics', 'makerspace']
            },
            {
                'post_id': 18, 'user_id': 1, 'username': 'koushik_reddy', 'caption': 'Architecture sprint: 20 tables in 3NF/BCNF with strict 2PL concurrency verification! 📐💾 #dbms #cs207 #systems',
                'post_type': 'carousel', 'like_count': 3, 'comment_count': 1, 'created_at': '2026-09-01 11:15:00',
                'media': [
                    {'media_id': 22, 'media_url': 'https://images.unsplash.com/photo-1558494949-ef010cbdcc31?auto=format&fit=crop&w=1000&q=80', 'media_type': 'image', 'order_index': 0},
                    {'media_id': 23, 'media_url': 'https://images.unsplash.com/photo-1544383835-bda2bc66a55d?auto=format&fit=crop&w=1000&q=80', 'media_type': 'image', 'order_index': 1}
                ],
                'hashtags': ['dbms', 'cs207', 'systems']
            }
        ]

        self.comments = [
            {'comment_id': 1, 'post_id': 1, 'user_id': 2, 'username': 'ananya_sharma', 'parent_comment_id': None, 'comment_text': 'Great work Koushik! The schema looks super solid.', 'like_count': 2, 'created_at': '2026-08-15 21:00:00'},
            {'comment_id': 2, 'post_id': 1, 'user_id': 1, 'username': 'koushik_reddy', 'parent_comment_id': 1, 'comment_text': 'Thanks Ananya! Took a lot of debugging with foreign keys.', 'like_count': 0, 'created_at': '2026-08-15 21:10:00'},
            {'comment_id': 3, 'post_id': 1, 'user_id': 6, 'username': 'motilal', 'parent_comment_id': 1, 'comment_text': 'The 3NF decomposition is spot on!', 'like_count': 0, 'created_at': '2026-08-15 21:20:00'},
            {'comment_id': 4, 'post_id': 4, 'user_id': 2, 'username': 'ananya_sharma', 'parent_comment_id': None, 'comment_text': 'Consistency is key! 🔥', 'like_count': 1, 'created_at': '2026-08-18 20:00:00'},
            {'comment_id': 5, 'post_id': 4, 'user_id': 8, 'username': 'arjun_verma', 'parent_comment_id': None, 'comment_text': 'PPL split hits different after labs! 💪', 'like_count': 0, 'created_at': '2026-08-18 20:15:00'},
            {'comment_id': 6, 'post_id': 5, 'user_id': 1, 'username': 'koushik_reddy', 'parent_comment_id': None, 'comment_text': 'Great benchmark results Motilal!', 'like_count': 1, 'created_at': '2026-08-19 14:30:00'},
            {'comment_id': 7, 'post_id': 5, 'user_id': 7, 'username': 'sunil', 'parent_comment_id': 6, 'comment_text': 'InnoDB buffer pool hit ratio was 99.4%!', 'like_count': 0, 'created_at': '2026-08-19 14:45:00'},
            {'comment_id': 8, 'post_id': 6, 'user_id': 1, 'username': 'koushik_reddy', 'parent_comment_id': None, 'comment_text': 'Campus looks stunning in the morning Sunil!', 'like_count': 0, 'created_at': '2026-08-20 07:30:00'},
            {'comment_id': 9, 'post_id': 6, 'user_id': 10, 'username': 'rohit_meena', 'parent_comment_id': None, 'comment_text': 'Simrol sunrises are unmatched 🌅', 'like_count': 0, 'created_at': '2026-08-20 07:45:00'},
            {'comment_id': 10, 'post_id': 8, 'user_id': 1, 'username': 'koushik_reddy', 'parent_comment_id': None, 'comment_text': 'Candidate Master in no time Arjun! 🔥', 'like_count': 1, 'created_at': '2026-08-22 23:00:00'},
            {'comment_id': 11, 'post_id': 8, 'user_id': 16, 'username': 'dev_club', 'parent_comment_id': None, 'comment_text': 'Proud moment for Dev Club IITI! 🎯', 'like_count': 0, 'created_at': '2026-08-22 23:15:00'},
            {'comment_id': 12, 'post_id': 9, 'user_id': 2, 'username': 'ananya_sharma', 'parent_comment_id': None, 'comment_text': 'Telemetry packet loss is under 0.1%!', 'like_count': 0, 'created_at': '2026-08-23 16:00:00'},
            {'comment_id': 13, 'post_id': 10, 'user_id': 5, 'username': 'travel_diaries', 'parent_comment_id': None, 'comment_text': 'Breathtaking clarity! Which telescope did you use?', 'like_count': 0, 'created_at': '2026-08-24 23:30:00'},
            {'comment_id': 14, 'post_id': 10, 'user_id': 10, 'username': 'rohit_meena', 'parent_comment_id': 13, 'comment_text': 'Used the 8-inch Dobsonian reflector at the campus observatory!', 'like_count': 0, 'created_at': '2026-08-24 23:45:00'},
            {'comment_id': 15, 'post_id': 11, 'user_id': 14, 'username': 'sports_iiti', 'parent_comment_id': None, 'comment_text': 'Speed demons! Can’t wait for the track run 🏎️', 'like_count': 0, 'created_at': '2026-08-25 17:30:00'},
            {'comment_id': 16, 'post_id': 12, 'user_id': 6, 'username': 'motilal', 'parent_comment_id': None, 'comment_text': 'Starred the repository! Clean terminal UI.', 'like_count': 0, 'created_at': '2026-08-26 13:00:00'},
            {'comment_id': 17, 'post_id': 13, 'user_id': 1, 'username': 'koushik_reddy', 'parent_comment_id': None, 'comment_text': 'The crowd was electric! Amazing performance 🎸', 'like_count': 0, 'created_at': '2026-08-27 21:30:00'},
            {'comment_id': 18, 'post_id': 14, 'user_id': 11, 'username': 'tanvi_deshmukh', 'parent_comment_id': None, 'comment_text': 'What a thriller match! Last ball six was legendary! 🏏', 'like_count': 0, 'created_at': '2026-08-28 20:00:00'},
            {'comment_id': 19, 'post_id': 16, 'user_id': 1, 'username': 'koushik_reddy', 'parent_comment_id': None, 'comment_text': 'Hackathon energy is unmatchable! Best of luck everyone 🚀', 'like_count': 1, 'created_at': '2026-08-30 09:30:00'},
            {'comment_id': 20, 'post_id': 16, 'user_id': 8, 'username': 'arjun_verma', 'parent_comment_id': 19, 'comment_text': 'See you at the 3 AM debugging sprint! ☕', 'like_count': 0, 'created_at': '2026-08-30 10:00:00'},
            {'comment_id': 21, 'post_id': 17, 'user_id': 1, 'username': 'koushik_reddy', 'parent_comment_id': None, 'comment_text': 'Rover looks robust Ananya! Great LIDAR integration.', 'like_count': 0, 'created_at': '2026-08-31 17:00:00'},
            {'comment_id': 22, 'post_id': 18, 'user_id': 6, 'username': 'motilal', 'parent_comment_id': None, 'comment_text': 'Strict 2PL prevents all dirty reads and phantoms! 💯', 'like_count': 0, 'created_at': '2026-09-01 11:45:00'}
        ]

        self.likes = [
            {'like_id': 1, 'user_id': 2, 'post_id': 1, 'comment_id': None},
            {'like_id': 2, 'user_id': 3, 'post_id': 1, 'comment_id': None},
            {'like_id': 3, 'user_id': 6, 'post_id': 1, 'comment_id': None},
            {'like_id': 4, 'user_id': 7, 'post_id': 1, 'comment_id': None},
            {'like_id': 5, 'user_id': 8, 'post_id': 1, 'comment_id': None},
            {'like_id': 6, 'user_id': 16, 'post_id': 1, 'comment_id': None},
            {'like_id': 7, 'user_id': 1, 'post_id': 4, 'comment_id': None},
            {'like_id': 8, 'user_id': 2, 'post_id': None, 'comment_id': 1},
            {'like_id': 9, 'user_id': 1, 'post_id': None, 'comment_id': 1}
        ]

        self.saved_posts = [
            {'id': 1, 'user_id': 1, 'post_id': 1},
            {'id': 2, 'user_id': 1, 'post_id': 5},
            {'id': 3, 'user_id': 1, 'post_id': 8},
            {'id': 4, 'user_id': 1, 'post_id': 18},
            {'id': 5, 'user_id': 2, 'post_id': 1}
        ]

        self.stories = [
            {'story_id': 1, 'user_id': 1, 'username': 'koushik_reddy', 'media_url': 'https://images.unsplash.com/photo-1522071820081-009f0129c71c?auto=format&fit=crop&w=800&q=80', 'visibility': 'public', 'created_at': '2026-11-15 09:00:00', 'expires_at': '2026-11-16 09:00:00', 'views': [2, 3, 6, 7, 8]},
            {'story_id': 2, 'user_id': 2, 'username': 'ananya_sharma', 'media_url': 'https://images.unsplash.com/photo-1517245386807-bb43f82c33c4?auto=format&fit=crop&w=800&q=80', 'visibility': 'close_friends', 'created_at': '2026-11-15 11:30:00', 'expires_at': '2026-11-16 11:30:00', 'views': [1, 9]},
            {'story_id': 3, 'user_id': 6, 'username': 'motilal', 'media_url': 'https://images.unsplash.com/photo-1531403009284-440f080d1e12?auto=format&fit=crop&w=800&q=80', 'visibility': 'public', 'created_at': '2026-11-15 13:00:00', 'expires_at': '2026-11-16 13:00:00', 'views': [1, 7, 8]},
            {'story_id': 4, 'user_id': 7, 'username': 'sunil', 'media_url': 'https://images.unsplash.com/photo-1506744038136-46273834b3fb?auto=format&fit=crop&w=800&q=80', 'visibility': 'public', 'created_at': '2026-11-15 14:15:00', 'expires_at': '2026-11-16 14:15:00', 'views': [1, 6]},
            {'story_id': 5, 'user_id': 8, 'username': 'arjun_verma', 'media_url': 'https://images.unsplash.com/photo-1515879218367-8466d910aaa4?auto=format&fit=crop&w=800&q=80', 'visibility': 'public', 'created_at': '2026-11-15 15:30:00', 'expires_at': '2026-11-16 15:30:00', 'views': [1, 6, 12]},
            {'story_id': 6, 'user_id': 10, 'username': 'rohit_meena', 'media_url': 'https://images.unsplash.com/photo-1519681393784-d120267933ba?auto=format&fit=crop&w=800&q=80', 'visibility': 'public', 'created_at': '2026-11-15 16:45:00', 'expires_at': '2026-11-16 16:45:00', 'views': [1, 5]},
            {'story_id': 7, 'user_id': 13, 'username': 'campus_cult', 'media_url': 'https://images.unsplash.com/photo-1470225620780-dba8ba36b745?auto=format&fit=crop&w=800&q=80', 'visibility': 'public', 'created_at': '2026-11-15 17:00:00', 'expires_at': '2026-11-16 17:00:00', 'views': [1, 2, 3]},
            {'story_id': 8, 'user_id': 16, 'username': 'dev_club', 'media_url': 'https://images.unsplash.com/photo-1504384308090-c894fdcc538d?auto=format&fit=crop&w=800&q=80', 'visibility': 'public', 'created_at': '2026-11-15 18:00:00', 'expires_at': '2026-11-16 18:00:00', 'views': [1, 6, 8]}
        ]

        self.highlights = [
            {'highlight_id': 1, 'user_id': 1, 'title': 'College Life', 'cover_media_url': 'https://images.unsplash.com/photo-1523240795612-9a054b0db644?auto=format&fit=crop&w=300&q=80', 'stories': [1]},
            {'highlight_id': 2, 'user_id': 2, 'title': 'Robotics Lab', 'cover_media_url': 'https://images.unsplash.com/photo-1485827404703-89b55fcc595e?auto=format&fit=crop&w=300&q=80', 'stories': [2]},
            {'highlight_id': 3, 'user_id': 6, 'title': 'Systems & Code', 'cover_media_url': 'https://images.unsplash.com/photo-1555066931-4365d14bab8c?auto=format&fit=crop&w=300&q=80', 'stories': [3]},
            {'highlight_id': 4, 'user_id': 10, 'title': 'Night Skies', 'cover_media_url': 'https://images.unsplash.com/photo-1506703719100-a0f3a48c0f86?auto=format&fit=crop&w=300&q=80', 'stories': [6]}
        ]

        self.conversations = [
            {'conversation_id': 1, 'is_group': False, 'participants': [1, 2], 'created_at': '2026-08-10 10:00:00'},
            {'conversation_id': 2, 'is_group': True, 'participants': [1, 2, 6, 7], 'created_at': '2026-08-12 14:00:00'},
            {'conversation_id': 3, 'is_group': False, 'participants': [1, 6], 'created_at': '2026-08-14 09:30:00'},
            {'conversation_id': 4, 'is_group': True, 'participants': [1, 8, 12, 16], 'created_at': '2026-08-15 16:00:00'},
            {'conversation_id': 5, 'is_group': False, 'participants': [2, 9], 'created_at': '2026-08-16 11:20:00'},
            {'conversation_id': 6, 'is_group': True, 'participants': [1, 5, 10], 'created_at': '2026-08-17 18:00:00'}
        ]

        self.messages = [
            {'message_id': 1, 'conversation_id': 1, 'sender_id': 1, 'message_text': 'Hey Ananya, are we meeting at the makerspace today?', 'sent_at': '2026-08-10 10:01:00', 'reads': [1, 2]},
            {'message_id': 2, 'conversation_id': 1, 'sender_id': 2, 'message_text': 'Yes! Be there in 10 minutes. I have the new rover sensor mounts.', 'sent_at': '2026-08-10 10:03:00', 'reads': [1, 2]},
            {'message_id': 3, 'conversation_id': 1, 'sender_id': 1, 'message_text': 'Awesome, see you there!', 'sent_at': '2026-08-10 10:04:00', 'reads': [1, 2]},
            {'message_id': 4, 'conversation_id': 2, 'sender_id': 1, 'message_text': 'Team, let us review the 25 triggers before submission.', 'sent_at': '2026-08-12 14:05:00', 'reads': [1, 2, 6, 7]},
            {'message_id': 5, 'conversation_id': 2, 'sender_id': 6, 'message_text': 'All 25 triggers pass negative testing! Zero recursion bugs.', 'sent_at': '2026-08-12 14:08:00', 'reads': [1, 2, 6, 7]},
            {'message_id': 6, 'conversation_id': 2, 'sender_id': 7, 'message_text': 'InnoDB deadlock simulation is also verified in the lab.', 'sent_at': '2026-08-12 14:10:00', 'reads': [1, 2, 6, 7]},
            {'message_id': 7, 'conversation_id': 2, 'sender_id': 2, 'message_text': 'Great work everyone! Ready for presentation defense.', 'sent_at': '2026-08-12 14:15:00', 'reads': [1, 2, 6, 7]}
        ]

        self.notifications = [
            {'notification_id': 1, 'user_id': 1, 'actor_id': 2, 'type': 'like', 'reference_id': 1, 'is_read': True, 'created_at': '2026-08-15 20:35:00'},
            {'notification_id': 2, 'user_id': 1, 'actor_id': 2, 'type': 'comment', 'reference_id': 1, 'is_read': False, 'created_at': '2026-08-15 21:00:00'},
            {'notification_id': 3, 'user_id': 1, 'actor_id': 3, 'type': 'follow', 'reference_id': 4, 'is_read': False, 'created_at': '2026-08-10 10:15:00'},
            {'notification_id': 4, 'user_id': 1, 'actor_id': 6, 'type': 'like', 'reference_id': 1, 'is_read': True, 'created_at': '2026-08-15 21:30:00'},
            {'notification_id': 5, 'user_id': 1, 'actor_id': 7, 'type': 'like', 'reference_id': 1, 'is_read': True, 'created_at': '2026-08-15 22:00:00'},
            {'notification_id': 6, 'user_id': 1, 'actor_id': 8, 'type': 'like', 'reference_id': 1, 'is_read': False, 'created_at': '2026-08-15 22:30:00'},
            {'notification_id': 7, 'user_id': 6, 'actor_id': 1, 'type': 'comment', 'reference_id': 5, 'is_read': True, 'created_at': '2026-08-19 14:35:00'}
        ]

mock_db = MockStore()
