# models.py
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin
from flask import current_app
import MySQLdb.cursors

class User(UserMixin):
    def __init__(self, id, username, email, phone=None):
        self.id = id
        self.username = username
        self.email = email
        self.phone = phone

    @staticmethod
    def create(conn, username, email, password, phone, emergency_name, emergency_phone):
        pw_hash = generate_password_hash(password)
        cursor = conn.cursor()
        cursor.execute("""INSERT INTO users (username, email, password_hash, phone, emergency_contact_name, emergency_contact_phone)
                          VALUES (%s,%s,%s,%s,%s,%s)""",
                       (username, email, pw_hash, phone, emergency_name, emergency_phone))
        conn.commit()
        return cursor.lastrowid

    @staticmethod
    def find_by_email(conn, email):
        cursor = conn.cursor(MySQLdb.cursors.DictCursor)
        cursor.execute("SELECT * FROM users WHERE email=%s", (email,))
        row = cursor.fetchone()
        if row:
            return User(row['id'], row['username'], row['email'], row.get('phone'))
        return None

    @staticmethod
    def verify_login(conn, email, password):
        cursor = conn.cursor(MySQLdb.cursors.DictCursor)
        cursor.execute("SELECT * FROM users WHERE email=%s", (email,))
        row = cursor.fetchone()
        if row and check_password_hash(row['password_hash'], password):
            return User(row['id'], row['username'], row['email'], row.get('phone'))
        return None

    @staticmethod
    def save_location(conn, user_id, lat, lng):
        cursor = conn.cursor()
        cursor.execute("UPDATE users SET latitude=%s, longitude=%s WHERE id=%s", (lat, lng, user_id))
        conn.commit()
