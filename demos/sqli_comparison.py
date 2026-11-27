"""SQL injection: vulnerable vs. parameterised query, side by side.

Run:  python demos/sqli_comparison.py

This file is a TEACHING DEMO only. The vulnerable function is never used by the
web application; it exists to show exactly what the project defends against.
"""
import sqlite3

conn = sqlite3.connect(":memory:")
conn.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, username TEXT, password TEXT, role TEXT)")
conn.executemany("INSERT INTO users (username, password, role) VALUES (?, ?, ?)", [
    ("admin", "S3cret!Admin", "admin"),
    ("asha", "Str0ng!Passw0rd", "student"),
])


def vulnerable_login(username, password):
    # DO NOT DO THIS - user input is pasted straight into the SQL text.
    query = ("SELECT * FROM users WHERE username = '" + username +
             "' AND password = '" + password + "'")
    print(f"    SQL sent to DB : {query}")
    return conn.execute(query).fetchone()  # nosec B608 - deliberately vulnerable demo


def secure_login(username, password):
    query = "SELECT * FROM users WHERE username = ? AND password = ?"
    print(f"    SQL sent to DB : {query}    params={(username, password)!r}")
    return conn.execute(query, (username, password)).fetchone()


ATTACKS = [
    ("Classic tautology", "' OR '1'='1", "' OR '1'='1"),
    ("Comment out password check", "admin'--", "anything"),
    ("UNION-based extraction", "' UNION SELECT 1,'x','x','admin' --", "x"),
]

for title, user, pw in ATTACKS:
    print(f"\n=== {title}: username={user!r} password={pw!r}")
    print("  [VULNERABLE]")
    try:
        row = vulnerable_login(user, pw)
        print(f"    RESULT         : {'LOGGED IN as ' + repr(row[1]) + ' role=' + row[3] if row else 'login failed'}")
    except sqlite3.Error as e:
        print(f"    RESULT         : database error ({e})")
    print("  [SECURE - parameterised]")
    row = secure_login(user, pw)
    print(f"    RESULT         : {'LOGGED IN' if row else 'login failed (payload treated as plain text)'}")
