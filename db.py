import logging
import os

import mysql.connector
from dotenv import load_dotenv
from mysql.connector import Error

load_dotenv()

logger = logging.getLogger(__name__)


class DatabaseUnavailable(RuntimeError):
    """Raised when the configured TiDB/MySQL database cannot be reached."""


def get_db_connection():
    required = ("DB_HOST", "DB_USER", "DB_PASSWORD", "DB_NAME", "DB_SSL_CA")
    missing = [key for key in required if not os.getenv(key)]
    if missing:
        raise DatabaseUnavailable(
            "Database configuration is incomplete. Set " + ", ".join(missing) + "."
        )

    try:
        connection_options = {
            "host": os.environ["DB_HOST"],
            "port": int(os.getenv("DB_PORT", "4000")),
            "user": os.environ["DB_USER"],
            "password": os.environ["DB_PASSWORD"],
            "database": os.environ["DB_NAME"],
            "connection_timeout": int(os.getenv("DB_CONNECT_TIMEOUT", "10")),
            "autocommit": False,
        }

        connection_options.update(
            ssl_ca=os.environ["DB_SSL_CA"],
            ssl_verify_cert=True,
            ssl_verify_identity=True,
        )

        return mysql.connector.connect(**connection_options)
    except (Error, ValueError) as exc:
        logger.exception("Could not connect to the configured database")
        raise DatabaseUnavailable(
            "The database is unavailable. Check the TiDB connection settings and try again."
        ) from exc
