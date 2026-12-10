
import mysql.connector
from config import DATABASE_CONFIG


def get_db_connection():
    return mysql.connector.connect(**DATABASE_CONFIG)


def test_db_connection():
    connection = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()
        cursor.execute("SELECT DATABASE()")

        database = cursor.fetchone()[0]

        cursor.close()

        return {
            "success": True,
            "database": database
        }

    except mysql.connector.Error as error:
        print("Database connection error:", error)

        return {
            "success": False,
            "message": "Database connection failed."
        }

    finally:
        if connection and connection.is_connected():
            connection.close()
