import sqlite3
#sqlite3 -column -header resample.db
DATABASE = 'sample.db'

def get_db():
    return sqlite3.connect(DATABASE)

def create_tables():
    db = get_db()
    cursor = db.cursor()

    # Passenger テーブル
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS passenger (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            phone_number TEXT,
            passport_number TEXT UNIQUE NOT NULL,
            nationality TEXT NOT NULL
        )
    ''')

    # Users テーブル
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            passenger_id INTEGER,
            FOREIGN KEY(passenger_id) REFERENCES passenger(id)
        )
    ''')

    # Airport テーブル
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS airport (
            code TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            country TEXT NOT NULL
        )
    ''')

    # Airline テーブル
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS airline (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            country TEXT NOT NULL
        )
    ''')

    # Aircraft_Model テーブル
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS aircraft_model (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL
        )
    ''')

    # Airplane テーブル
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS airplane (
            id INTEGER PRIMARY KEY,
            year_of_manufacture INTEGER NOT NULL,
            model_id TEXT,
            airline_id TEXT,
            FOREIGN KEY(model_id) REFERENCES aircraft_model(id),
            FOREIGN KEY(airline_id) REFERENCES airline(id)
        )
    ''')

    # Flight テーブル
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS flight (
            airplane_id INTEGER,
            departure_airport_code TEXT,
            departure_date TEXT NOT NULL,
            departure_time TEXT NOT NULL,
            arrival_airport_code TEXT,
            arrival_date TEXT NOT NULL,
            arrival_time TEXT NOT NULL,
            PRIMARY KEY (airplane_id, departure_airport_code, departure_date, departure_time),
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
            price REAL NOT NULL,
            seat_number TEXT NOT NULL,
            PRIMARY KEY (flight_id, passenger_id),
            FOREIGN KEY(flight_id) REFERENCES flight(airplane_id),
            FOREIGN KEY(passenger_id) REFERENCES passenger(id)
        )
    ''')

    db.commit()
    db.close()
    print("すべてのテーブルが作成されました。")

if __name__ == '__main__':
    create_tables()
