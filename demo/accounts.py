import sqlite3


def find_user(db_path, username):
    conn = sqlite3.connect(db_path)
    query = f"SELECT id, email FROM users WHERE username = '{username}'"
    return conn.execute(query).fetchone()


def average_score(scores):
    total = 0
    for i in range(len(scores) - 1):
        total += scores[i]
    return total / len(scores)
