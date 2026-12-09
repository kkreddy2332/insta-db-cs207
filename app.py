import os
from flask import Flask, render_template, send_from_directory, jsonify
from flask_cors import CORS
from backend.config import Config
from backend.routes.auth_routes import auth_bp
from backend.routes.feed_routes import feed_bp
from backend.routes.interaction_routes import interaction_bp
from backend.routes.user_routes import user_bp
from backend.routes.chat_routes import chat_bp
from backend.routes.lab_routes import lab_bp
from backend.routes.system_routes import system_bp

# Initialize Flask app
app = Flask(__name__,
            static_folder='static',
            template_folder='templates')
app.config['SECRET_KEY'] = Config.SECRET_KEY
CORS(app)

# Register Blueprints
app.register_blueprint(auth_bp)
app.register_blueprint(feed_bp)
app.register_blueprint(interaction_bp)
app.register_blueprint(user_bp)
app.register_blueprint(chat_bp)
app.register_blueprint(lab_bp)
app.register_blueprint(system_bp)

@app.route('/')
@app.route('/reels')
@app.route('/explore')
@app.route('/messages')
@app.route('/notifications')
@app.route('/profile')
@app.route('/lab')
@app.route('/schema')
def index():
    return render_template('index.html')

@app.route('/health')
def health():
    return jsonify({'status': 'online', 'framework': 'Flask + React 18', 'database': 'MySQL 8.0 (insta_db)'})

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    print(f"Starting Instagram-Style CS207/CS257 DBMS Web Application on http://127.0.0.1:{port}")
    app.run(host='127.0.0.1', port=port, debug=True)
