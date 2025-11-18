import sqlite3

DATABASE = 'sample.db'

def get_db():
    conn = sqlite3.connect(DATABASE)
    return conn

def drop_table():
    db = get_db()
    cursor = db.cursor()
    cursor.execute('DROP TABLE IF EXISTS passenger')
    db.commit()
    db.close()
    print("テーブル 'users' を削除しました。")

if __name__ == '__main__':
    drop_table()
