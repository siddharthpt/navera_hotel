from contextlib import contextmanager

import mysql.connector
from mysql.connector import Error

from config import Config


@contextmanager
def get_db(dictionary=True):
    connection = mysql.connector.connect(**Config.MYSQL)
    cursor = connection.cursor(dictionary=dictionary)
    try:
        yield connection, cursor
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        cursor.close()
        connection.close()


def fetch_all(query, params=None):
    with get_db() as (_, cursor):
        cursor.execute(query, params or ())
        return cursor.fetchall()


def fetch_one(query, params=None):
    with get_db() as (_, cursor):
        cursor.execute(query, params or ())
        return cursor.fetchone()


def execute(query, params=None):
    with get_db() as (connection, cursor):
        cursor.execute(query, params or ())
        return cursor.lastrowid


def execute_many(query, rows):
    with get_db() as (_, cursor):
        cursor.executemany(query, rows)


def database_available():
    try:
        with get_db() as (_, cursor):
            cursor.execute("SELECT 1")
            cursor.fetchone()
        return True
    except Error:
        return False
