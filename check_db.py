import sqlite3
conn = sqlite3.connect('database.db')
cursor = conn.cursor()
cursor.execute('SELECT name FROM sqlite_master WHERE type="table"')
tables = cursor.fetchall()
print('Tables:', tables)
for t in tables:
    cursor.execute(f'PRAGMA table_info({t[0]})')
    cols = cursor.fetchall()
    print(f'{t[0]}:', [(c[1], c[2]) for c in cols])
    cursor.execute(f'SELECT * FROM {t[0]} LIMIT 5')
    rows = cursor.fetchall()
    print(f'  Sample: {rows}')