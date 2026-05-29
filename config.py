import os
import urllib.parse
from pathlib import Path

try:
    from dotenv import load_dotenv
except ImportError:
    load_dotenv = None


BASE_DIR = Path(__file__).resolve().parent


def load_env_file():
    env_path = BASE_DIR / ".env"
    if not env_path.exists():
        return

    with env_path.open("r", encoding="utf-8") as env_file:
        for line in env_file:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip())


if load_dotenv:
    load_dotenv(BASE_DIR / ".env")
else:
    load_env_file()


def mysql_config():
    mysql_url = os.getenv("MYSQL_URL")
    if mysql_url:
        parsed = urllib.parse.urlparse(mysql_url)
        return {
            "host": parsed.hostname or "127.0.0.1",
            "port": parsed.port or 3306,
            "user": urllib.parse.unquote(parsed.username or "root"),
            "password": urllib.parse.unquote(parsed.password or ""),
            "database": parsed.path.lstrip("/") or os.getenv("MYSQL_DATABASE", "navera_hotels"),
        }

    return {
        "host": os.getenv("MYSQL_HOST") or os.getenv("MYSQLHOST", "127.0.0.1"),
        "port": int(os.getenv("MYSQL_PORT") or os.getenv("MYSQLPORT", "3306")),
        "user": os.getenv("MYSQL_USER") or os.getenv("MYSQLUSER", "root"),
        "password": os.getenv("MYSQL_PASSWORD") or os.getenv("MYSQLPASSWORD", ""),
        "database": os.getenv("MYSQL_DATABASE") or os.getenv("MYSQLDATABASE", "navera_hotels"),
    }


class Config:
    SECRET_KEY = os.getenv("FLASK_SECRET_KEY", "dev-secret-change-me")
    DEBUG = os.getenv("FLASK_DEBUG", "true").lower() == "true"
    MAX_CONTENT_LENGTH = 8 * 1024 * 1024
    MYSQL = mysql_config()
