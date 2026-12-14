import sqlite3
conn = sqlite3.connect("data/olist.db")
print(conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall())
print(conn.execute("SELECT order_status, COUNT(*) FROM orders GROUP BY 1").fetchall())