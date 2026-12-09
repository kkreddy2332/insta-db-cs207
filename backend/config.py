import os
import secrets

_LOCAL_SESSION_KEY = secrets.token_hex(32)

def load_env_file():
    env_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '.env'))
    if os.path.exists(env_path):
        with open(env_path, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    k, v = line.split('=', 1)
                    k = k.strip()
                    v = v.strip()
                    os.environ[k] = v

load_env_file()

class Config:
    @classmethod
    def reload(cls):
        load_env_file()
        cls.MYSQL_HOST = os.getenv('MYSQL_HOST', '127.0.0.1')
        cls.MYSQL_PORT = int(os.getenv('MYSQL_PORT', 3306))
        cls.MYSQL_USER = os.getenv('MYSQL_USER', 'root')
        cls.MYSQL_PASSWORD = os.getenv('MYSQL_PASSWORD', '')
        cls.MYSQL_DATABASE = os.getenv('MYSQL_DATABASE', 'insta_db')
        cls.SECRET_KEY = (os.getenv('SECRET_KEY') or _LOCAL_SESSION_KEY)

    MYSQL_HOST = os.getenv('MYSQL_HOST', '127.0.0.1')
    MYSQL_PORT = int(os.getenv('MYSQL_PORT', 3306))
    MYSQL_USER = os.getenv('MYSQL_USER', 'root')
    MYSQL_PASSWORD = os.getenv('MYSQL_PASSWORD', '')
    MYSQL_DATABASE = os.getenv('MYSQL_DATABASE', 'insta_db')
    SECRET_KEY = (os.getenv('SECRET_KEY') or _LOCAL_SESSION_KEY)

    @classmethod
    def get_db_params(cls, include_db=True):
        cls.reload()
        params = {
            'host': cls.MYSQL_HOST,
            'port': cls.MYSQL_PORT,
            'user': cls.MYSQL_USER,
            'password': cls.MYSQL_PASSWORD,
        }
        if include_db:
            params['database'] = cls.MYSQL_DATABASE
        return params

    @classmethod
    def update_credentials(cls, host=None, port=None, user=None, password=None, database=None):
        if host is not None:
            os.environ['MYSQL_HOST'] = host
        if port is not None:
            os.environ['MYSQL_PORT'] = str(port)
        if user is not None:
            os.environ['MYSQL_USER'] = user
        if password is not None:
            os.environ['MYSQL_PASSWORD'] = password
        if database is not None:
            os.environ['MYSQL_DATABASE'] = database

        env_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '.env'))
        with open(env_path, 'w', encoding='utf-8') as f:
            f.write(f"MYSQL_HOST={os.getenv('MYSQL_HOST', '127.0.0.1')}\n")
            f.write(f"MYSQL_PORT={os.getenv('MYSQL_PORT', '3306')}\n")
            f.write(f"MYSQL_USER={os.getenv('MYSQL_USER', 'root')}\n")
            f.write(f"MYSQL_PASSWORD={os.getenv('MYSQL_PASSWORD', '')}\n")
            f.write(f"MYSQL_DATABASE={os.getenv('MYSQL_DATABASE', 'insta_db')}\n")
            f.write(f"SECRET_KEY={cls.SECRET_KEY}\n")

        cls.reload()
