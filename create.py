import sqlite3

DATABASE = 'resample.db'

def get_db():
    return sqlite3.connect(DATABASE)

def create_tables():
    db = get_db()
    cursor = db.cursor()

    # Passenger テーブル
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS passenger (
            id INTEGER PRIMARY KEY ,
            name TEXT,
            email TEXT ,
            phone_number TEXT,
            passport_number TEXT,
            nationality TEXT
        )
    ''')

    # Users テーブル
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            passenger_id INTEGER PRIMARY KEY,
            username TEXT UNIQUE,
            password TEXT,
            FOREIGN KEY(passenger_id) REFERENCES passenger(id)
        )
    ''')

    # Airport テーブル
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS airport (
            code TEXT PRIMARY KEY,
            name TEXT,
            country TEXT
        )
    ''')

    # Airline テーブル
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS airline (
            id TEXT PRIMARY KEY,
            name TEXT,
            country TEXT
        )
    ''')

    # Aircraft_Model テーブル
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS aircraft_model (
            id TEXT PRIMARY KEY,
            name TEXT
        )
    ''')

    # Airplane テーブル
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS airplane (
            id Text PRIMARY KEY,
            year_of_manufacture INTEGER,
            model_id INTEGER,
            airline_id INTEGER,
            FOREIGN KEY(model_id) REFERENCES aircraft_model(id),
            FOREIGN KEY(airline_id) REFERENCES airline(id)
        )
    ''')

    # Flight テーブル
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS flight (
            id INTEGER PRIMARY KEY,
            airplane_id INTEGER,
            departure_airport_code TEXT,
            departure_date TEXT,
            departure_time TEXT,
            arrival_airport_code TEXT,
            arrival_date TEXT,
            arrival_time TEXT,
            price INTEGER,
            FOREIGN KEY(airplane_id) REFERENCES airplane(id),
            FOREIGN KEY(departure_airport_code) REFERENCES airport(code),
            FOREIGN KEY(arrival_airport_code) REFERENCES airport(code)
        )
    ''')

    # Ticket テーブル
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS ticket (
            flight_id INTEGER,
            passenger_id INTEGER,
            seat_number TEXT,
            PRIMARY KEY (flight_id, passenger_id),
            FOREIGN KEY(flight_id) REFERENCES flight(id),
            FOREIGN KEY(passenger_id) REFERENCES passenger(id)
        )
    ''')

    db.commit()
    db.close()
    print("すべてのテーブルが作成されました。")

if __name__ == '__main__':
    create_tables()
