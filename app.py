import sqlite3
from typing import Final, Optional, Union
import unicodedata

from flask import Flask, g, redirect,session,  render_template, request, url_for, flash
from werkzeug import Response
from werkzeug.security import check_password_hash, generate_password_hash
import re
# データベースのファイル名
DATABASE: Final[str] = 'resample.db'


# Flask クラスのインスタンス
app = Flask(__name__)


# 処理結果コードとメッセージ
RESULT_MESSAGES: Final[dict[str, str]] = {
    'dairport-not-found':
    '入力された離陸の空港コードがまだ登録されていません',
    'aairport-not-found':
    '入力された着陸の空港コードがまだ登録されていません',
    'price-invalid':
    'priceが空欄、または使えない文字が含まれています',
    'login_failure':
    'ユーザー名またはパスワードが間違っています',
    'pass_add_error':
    'パスワードに制御文字が含まれています',
    'user_add_id':
    'ユーザー名に制御文字が含まれています',
    'id-does-not-exists':
    'IDが見つかりません',
    'aircraft_model_not_found':
    '飛行機機種IDが見つかりません',
    'airline_id_not_found':
    '航空会社コードが見つかりません',
    'airplane_id_not_found':
    '飛行機IDが見つかりません',
    'ticket_add_execute_flight_id':
    '便IDが空欄または数字でない文字が含まれています',
    'ticket_add_execute_passenger_id':
    '乗客IDが空欄または数字でない文字が含まれています',
    'seat-number-has-control-charactor':
    '席番号に使えない文字があります',
    'ticket-del-already':
    'チケットは既に削除されています',
    'flight-first-del':
    '先に便を削除してください',
    'airplane-first-del':
    '先に飛行機を削除してください',
    'price_id_invalid':
    'idとpriceは数字で入力してください',
    'ticket_have':
    'その便のチケットは既に取得しています',
    'id-has-invalid-charactor':
    '指定されたIDには使えない文字があります - '
    '数字のみで指定してください',
    'airport-id-does-not-exist': '指定された空港IDは存在しません',
    'id-already-exists':
    '指定されたIDは既に存在します - '
    '存在しないIDを指定してください',
    'user_data_added':
    '登録が完了しました',
    'airplane_add_results':
    '飛行機結果完了',
    'username_len':
    'ユーザー名は3-30文字の英数字とアンダースコアのみ使用できます',
    'password_len':
    'パスワードは8文字以上で入力してください',
    'user_id':
    'このユーザー名は既に使われています',
    'id-does-not-exist':
    '指定されたIDは存在しません',
    'id-is-manager':
    '指定されたODの社員には部下がいます - '
    '部下に登録された上司を変更してから削除してください',
    'manager-id-has-invalid-charactor':
    '指定された上司の社員番号には使えない文字があります - '
    '数字のみで指定してください',
    'passenger_reg_error' :
    '乗客IDがすでに登録されています',
    'manager-id-does-not-exist':
    '指定された上司の社員番号が存在しません - '
    '既に存在する社員番号か追加する社員の社員番号と同じものを指定してください',
    'model-id-does-not-exist':
    '指定された機種IDが存在しません',
    'airline-id-does-not-exist':
    '指定された航空会社IDが存在しません',
    'flight-id-does-not-exist': '指定された便IDは存在しません',
    'passenger-id-does-not-exist': '指定された乗客IDは存在しません',
    'birth-year-has-invalid-charactor':
    '指定された生年には使えない文字があります - '
    '数字のみで指定してください',
    'start-year-has-invalid-charactor':
    '指定された入社年には使えない文字があります - '
    '数字のみで指定してください',
    'name-has-control-charactor':
    '指定された名前には制御文字があります - '
    '制御文字は指定しないでください',
    'email-has-control-charactor':
    '指定されたemailには制御文字があります - '
    '制御文字は指定しないでください',
    'phone-number-has-control-charactor':
    '指定された電話番号には制御文字があります - '
    '制御文字は指定しないでください',
    'passport-number-has-control-charactor':
    '指定されたパスポート番号には制御文字があります - '
    '制御文字は指定しないでください',
    'nationality-has-control-charactor':
    '指定された国名には制御文字があります - '
    '制御文字は指定しないでください',
    'database-error':
    'データベースエラー',
    'added':
    '追加しました',
    'deleted':
    '削除しました',
    'updated':
    '更新しました'
}

def get_db() -> sqlite3.Connection:
    """
    データベース接続を得る.

    リクエスト処理中にデータベース接続が必要になったら呼ぶ関数。

    Flask の g にデータベース接続が保存されていたらその接続を返す。
    そうでなければデータベース接続して g に保存しつつ接続を返す。
    その際に、カラム名でフィールドにアクセスできるように設定変更する。

    https://flask.palletsprojects.com/en/3.0.x/patterns/sqlite3/
    のサンプルにある関数を流用し設定変更を追加。

    Returns:
      sqlite3.connect: データベース接続
    """
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(DATABASE)
        db.row_factory = sqlite3.Row  # カラム名でアクセスできるよう設定変更
    return db


@app.teardown_appcontext
def close_connection(exception: Optional[BaseException]) -> None:
    """
    データベース接続を閉じる.

    リクエスト処理の終了時に Flask が自動的に呼ぶ関数。

    Flask の g にデータベース接続が保存されていたら閉じる。

    https://flask.palletsprojects.com/en/3.0.x/patterns/sqlite3/
    のサンプルにある関数をそのまま流用。

    Args:
      exception (Optional[BaseException]): 未処理の例外
    """
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()


def has_control_character(s: str) -> bool:
    """
    文字列に制御文字が含まれているか否か判定する.

    Args:
      s (str): 判定対象文字列
    Returns:
      bool: 含まれていれば True 含まれていなければ False
    """
    return any(map(lambda c: unicodedata.category(c) == 'Cc', s))

@app.route('/')
def index() -> str:
    return render_template('index.html')
  
  
@app.route('/customer')
def customer() -> str:
  return render_template('customer.html')


@app.route('/developer')
def developer() -> str:
  return render_template('developer.html')

developer_password = "123456789"
@app.route('/developer_login', methods=['GET', 'POST'])
def developer_login():
  if request.method == 'POST':
    password = request.form['password']
    if (developer_password == password):
      return redirect(url_for('developer'))
    return render_template('developer_failure.html')
  return render_template('developer_login.html')

@app.route('/developer_failure')
def developer_failure():
  return render_template('developer_failure.html')

    

@app.route('/passengers')
def passengers() -> str:
    cur = get_db().cursor()
    e_list = cur.execute('SELECT * FROM passenger').fetchall()
    return render_template('passengers.html', e_list=e_list)
  
@app.route('/passengers', methods=['POST'])
def passengers_filterd() -> str:
  con = get_db()
  cur = con.cursor()
  e_list = cur.execute('SELECT * FROM passenger WHERE name LIKE ?',
                       (request.form['name_filter'], )).fetchall()
  return render_template('passengers.html', e_list = e_list)
  
@app.route('/passenger/<id>')
def passenger(id: str) -> str:
  con = get_db()
  cur = con.cursor()
  try:
    id_num = int(id)
  except ValueError:
    return render_template('id-not-found.html')
  passenger = cur.execute('SELECT * FROM passenger WHERE id = ?', (id_num,)).fetchone()
  if passenger is None:
    return render_template('id-not-found.html')
  return render_template('passenger.html', passenger=passenger)
  
@app.route('/passenger_add')
def passenger_add() -> str:
    return render_template('passenger_add.html')

@app.route('/passenger_add', methods=['POST'])
def passenger_add_execute() -> Response:
    con = get_db()
    cur = con.cursor()
    id_str = request.form['id']
    name = request.form['name']
    email = request.form['email']
    phone_number = request.form['phone_number']
    passport_number = request.form['passport_number']
    nationality = request.form['nationality']
    try:
        id = int(id_str)
    except ValueError:
        return redirect(url_for('passenger_add_results', code='id-has-invalid-charactor'))

    passenger = cur.execute('SELECT id FROM passenger WHERE id = ?', (id,)).fetchone()
    if passenger is not None:
        return redirect(url_for('passenger_add_results', code='id-already-exists'))
    
    if has_control_character(name):
        return redirect(url_for('passenger_add_results', code='name-has-control-charactor'))

    try:
        cur.execute('INSERT INTO passenger (id, name, email, phone_number, passport_number, nationality) VALUES (?, ?,?, ?, ?, ?)', (id, name, email, phone_number, passport_number, nationality))
    except sqlite3.Error:
        return redirect(url_for('passenger_add_results', code='database-error'))
    
    con.commit()
    return redirect(url_for('passenger_add_results', code='added'))

@app.route('/passenger_add_results/<code>')
def passenger_add_results(code: str) -> str:
    return render_template('passenger_add_results.html', results=RESULT_MESSAGES.get(code, 'code error'))

@app.route('/passenger_del/<id>')
def passenger_del(id: str) -> str:
    con = get_db()
    cur = con.cursor()
    try:
        id_num = int(id)
    except ValueError:
        return render_template('passenger_del_results.html', results="指定されたIDは使えない文字があります")
    #ここがエラー
    
    passenger1 = cur.execute('SELECT id FROM passenger WHERE id = ?', (id_num,)).fetchone()
    print(id_num)
    if passenger1 is None:
        return render_template('passenger_del_results.html', results='指定されたIDは存在しません')
    
    ticket = cur.execute('SELECT flight_id FROM ticket WHERE passenger_id = ?',(id_num,)).fetchone()
    if ticket is not None:
      return render_template('passenger_del_results.html', results="先にチケットを削除してください")
    print(id_num)
    userp = cur.execute('SELECT passenger_id FROM users WHERE passenger_id = ?', (id_num,)).fetchone()
    if userp is None:
      return render_template('id-not-found.html')
    print(id_num)
    return render_template('passenger_del.html', id=id_num)

@app.route('/passenger_del/<id>', methods=['POST'])
def passenger_del_execute(id: str) -> Response:
    con = get_db()
    cur = con.cursor()
    try:
        id_num = int(id)
    except ValueError:
        return render_template('passenger_del_results.html', results="指定されたIDは使えない文字があります")
    
    passenger = cur.execute('SELECT id FROM passenger WHERE id = ?', (id_num,)).fetchone()
    if passenger is None:
        return redirect(url_for('passenger_del_results', code='id-does-not-exist'))
    userp = cur.execute('SELECT passenger_id FROM users WHERE passenger_id = ?', (id,)).fetchone()
    if userp is None:
      return render_template('id-not-found.html')
      
    try:
        cur.execute('DELETE FROM passenger WHERE id = ?', (id_num,))
    except sqlite3.Error:
        return redirect(url_for('passenger_del_results', code='database-error'))
    try:
      cur.execute('DELETE FROM users WHERE passenger_id = ?', (id_num,))
    except sqlite3.Error:
      return redirect(url_for('passenger_del_results', code='database-error'))
    con.commit()
    return redirect(url_for('passenger_del_results', code='deleted'))

@app.route('/passenger_del_results/<code>')
def passenger_del_results(code: str) -> str:
    return render_template('passenger_del_results.html', results=RESULT_MESSAGES.get(code, 'code error'))

#ここから航空会社

@app.route('/airlines')
def airlines() -> str:
  cur = get_db().cursor()
  e_list = cur.execute('SELECT * FROM airline').fetchall()
  return render_template('airlines.html', e_list = e_list)

@app.route('/airlines', methods=['POST'])
def airlines_filterd() -> str:
  con = get_db()
  cur = con.cursor()
  e_list = cur.execute('SELECT * FROM airline WHERE name LIKE ?', (request.form['name_filter'],)).fetchall()
  return render_template('airlines.html', e_list = e_list)


@app.route('/add_airlines')
def add_airlines() -> str:
  return render_template('add_airlines.html')

@app.route('/add_airlines', methods=['POST'])
def airline_add_execute() -> Response:
  con = get_db()
  cur = con.cursor()
  id = request.form['id']
  name = request.form['name']
  country = request.form['country']
  airline = cur.execute('SELECT id FROM airline WHERE id = ?', (id,)).fetchone()
  if airline is not None:
    return redirect(url_for('airline_add_results',
                                code='id-already-exists'))
  if has_control_character(name):
        # 名前に制御文字が含まれる
        return redirect(url_for('airline_add_results',
                                code='name-has-control-charactor'))
  
  try:
        cur.execute('INSERT INTO airline '
                    '(id, name, country) '
                    'VALUES (?, ?, ?)',
                    (id, name, country))
  except sqlite3.Error:
        return redirect(url_for('airline_add_results',
                                code='database-error'))
  con.commit()
  return redirect(url_for('airline_add_results',
                            code='added'))
  
  
@app.route('/airline_add_results/<code>')
def airline_add_results(code: str) -> str:
  return render_template('airline_add_results.html', results=RESULT_MESSAGES.get(code, 'code error'))

@app.route('/airline-del/<id>')
def airline_del(id: str) -> str:
  con = get_db()
  cur = con.cursor()
  airline = cur.execute('SELECT id FROM airline WHERE id = ?', (id,)).fetchone()
  if airline is None:
        return render_template('airline_del_results.html',
                               results='指定されたIDは存在しません')
  airplane = cur.execute('SELECT id FROM airplane WHERE airline_id = ?',(id,)).fetchone()
  if airplane is not None:
    return render_template('airline_del_results.html', results='先に飛行機を削除してください')
  
  return render_template('airline_del.html', id=id)

@app.route('/airline_del/<id>', methods=['POST'])
def airline_del_execute(id: str) -> Response:
  con = get_db()
  cur = con.cursor()
  airline = cur.execute('SELECT id FROM airline WHERE id = ?', (id,)).fetchone()
  if airline is  None:
    return redirect(url_for('airline_del_results',
                                code='airline_id_not_found'))
  airplane = cur.execute('SELECT id FROM airplane WHERE airline_id = ?',(id,)).fetchone()
  if airplane is not None:
    return render_template('airline_del_results.html', results='先に飛行機を削除してください')
  
  try:
    cur.execute('DELETE FROM airline WHERE id = ?', (id,))
  except sqlite3.Error:
    return redirect(url_for('airline_del_results',code='database-error'))
  con.commit()
  return redirect(url_for('airline_del_results', code='deleted'))


@app.route('/airline_del_results/<code>')
def airline_del_results(code: str) -> str:
    return render_template('airline_del_results.html', results=RESULT_MESSAGES.get(code, 'code error'))


#ここから飛行機機種


@app.route('/aircraft_models')
def aircraft_models() -> str:
  cur = get_db().cursor()
  e_list = cur.execute('SELECT * FROM aircraft_model').fetchall()
  return render_template('aircraft_models.html', e_list = e_list)

@app.route('/aircraft_models', methods=['POST'])
def aircraft_models_filterd() -> str:
  con = get_db()
  cur = con.cursor()
  e_list = cur.execute('SELECT * FROM aircraft_model WHERE name LIKE ?', (request.form['name_filter'],)).fetchall()
  return render_template('aircraft_models.html', e_list = e_list)

@app.route('/aircraft_models_add')
def aircraft_models_add() -> str:
  return render_template('aircraft_models_add.html')

@app.route('/aircraft_models_add', methods=['POST'])
def aircraft_models_add_execute() -> Response:
  con = get_db()
  cur = con.cursor()
  id = request.form['id']
  name = request.form['name']
  aircraft_model = cur.execute('SELECT id FROM aircraft_model WHERE id = ?', (id,)).fetchone()
  if aircraft_model is not None:
    return redirect(url_for('aircraft_models_add_results',
                                code='id-already-exists'))
  if has_control_character(name):
        # 名前に制御文字が含まれる
        return redirect(url_for('aircraft_models_add_results',
                                code='name-has-control-charactor'))
  
  try:
        cur.execute('INSERT INTO aircraft_model '
                    '(id, name) '
                    'VALUES (?, ?)',
                    (id, name))
  except sqlite3.Error:
        return redirect(url_for('aircraft_models_add_results',
                                code='database-error'))
  con.commit()
  return redirect(url_for('aircraft_models_add_results',
                            code='added'))
  
  
  
@app.route('/aircraft_models_add_results/<code>')
def aircraft_models_add_results(code: str) -> str:
  return render_template('aircraft_models_add_results.html', results=RESULT_MESSAGES.get(code, 'code error'))

@app.route('/aircraft_models_del/<id>')
def aircraft_models_del(id: str) -> str:
  con = get_db()
  cur = con.cursor()
  aircraft_model = cur.execute('SELECT id FROM aircraft_model WHERE id = ?', (id,)).fetchone()
  if aircraft_model is None:
        return render_template('aircraft_models_del_results.html',
                               results='指定されたIDは存在しません')
  airplane = cur.execute('SELECT id FROM airplane WHERE model_id = ?', (id,)).fetchone()
  if airplane is not None:
    return redirect(url_for('aircraft_models_del_results',
                                code='airplane-first-del'))
  return render_template('aircraft_models_del.html', id=id)

@app.route('/aircraft_modles_del/<id>', methods=['POST'])
def aircraft_models_del_execute(id: str) -> Response:
  con = get_db()
  cur = con.cursor()
  aircraft_model = cur.execute('SELECT id FROM aircraft_model WHERE id = ?', (id,)).fetchone()
  if aircraft_model is  None:
    return redirect(url_for('aircraft_models_del_results',
                                code='aircraft_model_not_found'))
  airplane = cur.execute('SELECT id FROM airplane WHERE model_id = ?', (id,)).fetchone()
  if airplane is not None:
    return redirect(url_for('aircraft_models_del_results',
                                code='airplane-first-del'))
  try:
    cur.execute('DELETE FROM aircraft_model WHERE id = ?', (id,))
  except sqlite3.Error:
    return redirect(url_for('aircraft_models_del_results',code='database-error'))
  con.commit()
  return redirect(url_for('aircraft_models_del_results', code='deleted'))

@app.route('/aircraft_models_del_results/<code>')
def aircraft_models_del_results(code: str) -> str:
    return render_template('aircraft_models_del_results.html', results=RESULT_MESSAGES.get(code, 'code error'))


"""
便
   
"""

@app.route('/flights')
def flights() -> str:
    cur = get_db().cursor()
    e_list = cur.execute('SELECT * FROM flight').fetchall()
    return render_template('flights.html', e_list=e_list)

@app.route('/flights', methods=['POST'])
def flights_filtered() -> str:
    con = get_db()
    cur = con.cursor()
    e_list = cur.execute('SELECT * FROM flight WHERE flight.departure_airport_code LIKE ?', (request.form['name_filter'],)).fetchall()
    return render_template('flights.html', e_list=e_list)

@app.route('/flight_add')
def flight_add() -> str:
    return render_template('flight_add.html')

@app.route('/flight_add', methods=['POST'])
def flight_add_execute() -> Response:
    con = get_db()
    cur = con.cursor()
    id_str = request.form['id']
    airplane_id = request.form['airplane_id']
    departure_airport_code = request.form['departure_airport_code']
    arrival_airport_code = request.form['arrival_airport_code']
    departure_date = request.form['departure_date']
    departure_time = request.form['departure_time']
    arrival_date = request.form['arrival_date']
    arrival_time = request.form['arrival_time']
    price_str = request.form['price']
    try:
        id = int(id_str)
        price = int(price_str)
    except ValueError:
        return redirect(url_for('flight_add_results',
                                code='price_id_invalid'))
    flight = cur.execute('SELECT id FROM flight WHERE id = ?', (id,)).fetchone()
    if flight is not None:
        return redirect(url_for('flight_add_results',
                                code='id-already-exists'))
    dairport = cur.execute('SELECT code FROM airport WHERE airport.code = ?', (departure_airport_code,)).fetchone()
    if dairport is  None:
      return redirect(url_for('flight_add_results', code='dairport-not-found'))
    aairport = cur.execute('SELECT code FROM airport WHERE airport.code = ?', (arrival_airport_code,)).fetchone()
    if aairport is  None:
      return redirect(url_for('flight_add_results', code='aairport-not-found'))
    try:
        cur.execute('INSERT INTO flight '
                    '(id, airplane_id, departure_airport_code, arrival_airport_code, departure_date, departure_time, arrival_date, arrival_time, price) '
                    'VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)',
                    (id, airplane_id, departure_airport_code, arrival_airport_code, departure_date, departure_time, arrival_date, arrival_time, price))
    except sqlite3.Error:
        return redirect(url_for('flight_add_results',
                                code='database-error'))
    con.commit()
    return redirect(url_for('flight_add_results',
                            code='added'))

@app.route('/flight_add_results/<code>')
def flight_add_results(code: str) -> str:
    return render_template('flight_add_results.html', results=RESULT_MESSAGES.get(code, 'code error'))

@app.route('/flight-del/<id>')
def flight_del(id: str) -> str:
    con = get_db()
    cur = con.cursor()
    try:
        id_num = int(id)
    except ValueError:
        return render_template('flight_del_results.html', results="指定されたIDは使えない文字があります")
    flight = cur.execute('SELECT id FROM flight WHERE id = ?', (id_num,)).fetchone()
    if flight is None:
        return render_template('flight_del_results.html', results='指定されたIDは存在しません')
    ticket = cur.execute('SELECT flight_id FROM ticket WHERE flight_id = ?',(id_num,)).fetchone()
    if ticket is not None:
      return render_template('flight_del_results.html', results="先にチケットを削除してください")
    
    return render_template('flight_del.html', id=id_num)

@app.route('/flight_del/<id>', methods=['POST'])
def flight_del_execute(id: str) -> Response:
    con = get_db()
    cur = con.cursor()
    try:
        id_num = int(id)
    except ValueError:
        return render_template('flight_del_results.html', results="指定されたIDは使えない文字があります")
    flight = cur.execute('SELECT id FROM flight WHERE id = ?', (id_num,)).fetchone()
    if flight is None:
        return redirect(url_for('flight_del_results',
                                code='id-does-not-exist'))
    try:
        cur.execute('DELETE FROM flight WHERE id = ?', (id_num,))
    except sqlite3.Error:
        return redirect(url_for('flight_del_results', code='database-error'))
    con.commit()
    return redirect(url_for('flight_del_results', code='deleted'))

@app.route('/flight_del_results/<code>')
def flight_del_results(code: str) -> str:
    return render_template('flight_del_results.html', results=RESULT_MESSAGES.get(code, 'code error'))

@app.route('/flight/<id>')
def flight(id: str) -> str:
  con = get_db()
  cur = con.cursor()
  try:
    id_num = int(id)
  except ValueError:
    return render_template('id-not-found.html')
  flight = cur.execute('SELECT * FROM flight WHERE id = ?', (id_num, )).fetchone()
  if flight is None:
    return render_template('id-not-found.html')
  print(flight)
  return render_template('flight.html', flight=flight)


# 便編集フォーム表示
@app.route('/flight_edit/<int:id>')
def flight_edit(id: int) -> str:
    con = get_db()
    cur = con.cursor()
    flight = cur.execute('SELECT * FROM flight WHERE id = ?', (id,)).fetchone()
    if flight is None:
        return render_template('id-not-found.html', id=id)
    return render_template('flight_edit.html', flight=flight)

# 便編集処理
@app.route('/flight_edit_execute/<int:id>', methods=['POST'])
def flight_edit_execute(id: int) -> Response:
    con = get_db()
    cur = con.cursor()
    airplane_id = request.form['airplane_id']
    departure_airport_code = request.form['departure_airport_code']
    arrival_airport_code = request.form['arrival_airport_code']
    departure_date = request.form['departure_date']
    departure_time = request.form['departure_time']
    arrival_date = request.form['arrival_date']
    arrival_time = request.form['arrival_time']
    price = request.form['price']
    
    dairport = cur.execute('SELECT code FROM airport WHERE airport.code = ?', (departure_airport_code,)).fetchone()
    if dairport is  None:
      return redirect(url_for('flight_edit_results', code='dairport-not-found'))
    aairport = cur.execute('SELECT code FROM airport WHERE airport.code = ?', (arrival_airport_code,)).fetchone()
    if aairport is  None:
      return redirect(url_for('flight_edit_results', code='aairport-not-found'))
    try:
        price_num = int(price)
    except:
        return redirect(url_for('flight_edit_results', code='price-invalid'))
    try:
      cur.execute('UPDATE flight SET airplane_id = ?, departure_airport_code = ?, arrival_airport_code = ?, departure_date = ?, departure_time = ?, arrival_date = ?, arrival_time = ?, price = ? WHERE id = ?', 
                (airplane_id, departure_airport_code, arrival_airport_code, departure_date, departure_time, arrival_date, arrival_time, price_num, id))
    except sqlite3.Error:
        return redirect(url_for('flight_edit_results', code='database-error'))
    con.commit()
    return redirect(url_for('flight_edit_results', code='updated'))

@app.route('/flight_edit_results/<code>')
def flight_edit_results(code: str) -> str:
    return render_template('flight_edit_results.html', results=RESULT_MESSAGES.get(code, 'code error'))


"""
ここから飛行機
"""
@app.route('/airplanes')
def airplanes() -> str:
  cur = get_db().cursor()
  e_list = cur.execute('''
  SELECT am.name AS model_name, a.id AS airplane_id, a.year_of_manufacture, ai.name AS airline_name, a.id
  FROM airplane a
  JOIN airline ai ON a.airline_id = ai.id
  JOIN aircraft_model am ON am.id = a.model_id;
  ''').fetchall()

  return render_template('airplanes.html', e_list=e_list)

@app.route('/airplanes', methods=['POST'])
def airplanes_filtered() -> str:
  con = get_db()
  cur = con.cursor()
  e_list = cur.execute('''
  SELECT am.name AS model_name, a.id AS airplane_id, a.year_of_manufacture, ai.name AS airline_name, ai.id 
  FROM airplane a
  JOIN airline ai ON a.airline_id = ai.id
  JOIN aircraft_model am ON am.id = a.model_id
  WHERE ai.id LIKE ?
  ''', (request.form['name_filter'],)).fetchall()

  return render_template('airplanes.html', e_list=e_list)

@app.route('/airplane_add')
def airplane_add() -> str:
  return render_template('airplane_add.html')

@app.route('/airplane_add', methods=['POST'])
def airplane_add_execute() -> Response:
  con = get_db()
  cur = con.cursor()
  id = request.form['id']
  year_str = request.form['year_of_manufacture']
  model_id_str = request.form['model_id']
  airline_id_str = request.form['airline_id']
  try:
        year_of_manufacture = int(year_str)
        model_id = model_id_str
        airline_id = airline_id_str
  except ValueError:
        return redirect(url_for('airplane_add_results', code='id-has-invalid-character'))
  airplane = cur.execute('SELECT id FROM airplane WHERE id = ?', (id,)).fetchone()
  if airplane is not None:
    return redirect(url_for('airplane_add_results', code='id-already-exists'))
  model = cur.execute('SELECT id FROM aircraft_model WHERE id = ?', (model_id,)).fetchone()
  if model is None:
    return redirect(url_for('airplane_add_results', code='model-id-does-not-exist'))
  airline = cur.execute('SELECT id FROM airline WHERE id = ?', (airline_id,)).fetchone()
  if airline is None:
    return redirect(url_for('airplane_add_results', code='airline-id-does-not-exist'))
  try:
    cur.execute('INSERT INTO airplane '
                '(id, year_of_manufacture, model_id, airline_id)'
                'VALUES(?,?,?, ?)',
                (id, year_of_manufacture, model_id, airline_id))
  except sqlite3.Error:
    return redirect(url_for('airplane_add_results',code='database-error'))

  con.commit()
  con.close()

  return redirect(url_for('airplane_add_results', code='added'))

@app.route('/aiplane_add_results/<code>')
def airplane_add_results(code: str) -> str:
  return render_template('airplane_add_results.html', results=RESULT_MESSAGES.get(code, 'airplane_add_results'))


@app.route('/airplane_del/<id>')
def airplane_del(id: str) -> str:
  con = get_db()
  cur = con.cursor()
  airplane = cur.execute('SELECT id FROM airplane WHERE id = ?',
                           (id,)).fetchone()
  
  if airplane is  None:
    return redirect(url_for('airplane_del_results', code="airplane_id_not_found"))
  
  flight = cur.execute('SELECT id FROM flight WHERE airplane_id = ?', (id,) ).fetchone()
  if flight is not None:
    return redirect(url_for('airplane_del_results', code='flight-first-del'))
  
  return render_template('airplane_del.html', id=id)

@app.route('/airplane_del/<id>', methods=['POST'])
def airplane_del_execute(id: str) -> Response:
  con = get_db()
  cur = con.cursor()
  print("fafa1")
  airplane = cur.execute('SELECT id FROM airplane WHERE id = ?',
                           (id,)).fetchone()
  if airplane is None:
    return redirect(url_for('airplane_del_results', code="airplane_id_not_found"))
  flight = cur.execute('SELECT id FROM flight WHERE airplane_id = ?', (id,) ).fetchone()
  if flight is not None:
    return redirect(url_for('airplane_del_results', code='flight-first-del'))
  print("fafa2")
  try:
    cur.execute('DELETE FROM airplane WHERE id = ?', (id,))
  except sqlite3.Error:
    return redirect(url_for('airplane_del_results', code='database-error'))
  con.commit()
  return redirect(url_for('airplane_del_results', code='deleted'))

@app.route('/airplane_del_results/<code>')
def airplane_del_results(code: str) -> str:
  return render_template('airplane_del_results.html', results=RESULT_MESSAGES.get(code, 'code error'))

"""
tickets
"""


@app.route('/tickets')
def tickets() -> str:
    cur = get_db().cursor()
    t_list = cur.execute('SELECT * FROM ticket').fetchall()
    return render_template('tickets.html', e_list=t_list)

@app.route('/tickets', methods=['POST'])
def tickets_filtered() -> str:
    con = get_db()
    cur = con.cursor()
    t_list = cur.execute('SELECT * FROM ticket WHERE ticket.passenger_id LIKE ?', (request.form['name_filter'],)).fetchall()
    return render_template('tickets.html', e_list=t_list)

@app.route('/ticket_add')
def ticket_add() -> str:
    return render_template('ticket_add.html')

@app.route('/ticket_add', methods=['POST'])
def ticket_add_execute() -> Response:
    con = get_db()
    cur = con.cursor()
    flight_id_str = request.form['flight_id']
    passenger_id_str = request.form['passenger_id']
    seat_number = request.form['seat_number']
    
    try:
        flight_id = int(flight_id_str)
    except ValueError:
        return redirect(url_for('ticket_add_results', code='ticket_add_execute_flight_id'))
    try:
        passenger_id = int(passenger_id_str)
    except ValueError:
        return redirect(url_for('ticket_add_results', code='ticket_add_execute_passenger_id'))
    flight = cur.execute('SELECT id FROM flight WHERE id = ?', (flight_id,)).fetchone()
    if flight is None:
        return redirect(url_for('ticket_add_results', code='flight-id-does-not-exist'))
    
    passenger = cur.execute('SELECT id FROM passenger WHERE id = ?', (passenger_id,)).fetchone()
    if passenger is None:
        return redirect(url_for('ticket_add_results', code='passenger-id-does-not-exist'))
    ticket = cur.execute('SELECT flight_id FROM ticket WHERE flight_id = ? AND passenger_id = ? ', (flight_id,passenger_id)).fetchone()
    if ticket is not None:
        return redirect(url_for('ticket_add_results', code='id-already-exists'))

    try:
        cur.execute('INSERT INTO ticket (flight_id, passenger_id,  seat_number) VALUES (?, ?, ?)',
                    (flight_id, passenger_id,  seat_number))
    except sqlite3.Error:
        return redirect(url_for('ticket_add_results', code='database-error'))
    
    con.commit()
    con.close()
    
    return redirect(url_for('ticket_add_results', code='added'))

@app.route('/ticket_add_results/<code>')
def ticket_add_results(code: str) -> str:
    return render_template('ticket_add_results.html', results=RESULT_MESSAGES.get(code, 'code error'))

@app.route('/ticket_del/<flight_id>/<passenger_id>')
def ticket_del(flight_id: str, passenger_id: str) -> str:
    con = get_db()
    cur = con.cursor()
    print("ticket_del1")
    try:
        flight_id_num = int(flight_id)
        passenger_id_num = int(passenger_id)
    except ValueError:
        return render_template('ticket_del_results.html', results='指定されたIDには使えない文字があります')
    flight = cur.execute('SELECT id FROM flight WHERE id = ?', (flight_id,)).fetchone()
    if flight is None:
        return redirect(url_for('ticket_add_results', code='flight-id-does-not-exist'))
    
    passenger = cur.execute('SELECT id FROM passenger WHERE id = ?', (passenger_id,)).fetchone()
    if passenger is None:
        return redirect(url_for('ticket_add_results', code='passenger-id-does-not-exist'))
    ticket = cur.execute('SELECT flight_id, passenger_id FROM ticket WHERE flight_id = ? AND passenger_id = ?', (flight_id_num, passenger_id_num)).fetchone()
    if ticket is None:
        return redirect(url_for('ticket_del_results', code='id-does-not-exist'))
    print("ticket_del12")
    return render_template('ticket_del.html', flight_id=flight_id_num, passenger_id=passenger_id_num)


@app.route('/ticket_del_execute/<flight_id>/<passenger_id>', methods=['POST'])
def ticket_del_execute(flight_id: str, passenger_id: str) -> Response:
    con = get_db()
    print("ticket, del exe")
    cur = con.cursor()
    try:
        flight_id = int(flight_id)
        passenger_id = int(passenger_id)
    except ValueError:
        return render_template('ticket_del_results.html', results='指定されたIDには使えない文字があります')
    flight = cur.execute('SELECT id FROM flight WHERE id = ?', (flight_id,)).fetchone()
    if flight is None:
        return redirect(url_for('ticket_del_results', code='flight-id-does-not-exist'))
    
    passenger = cur.execute('SELECT id FROM passenger WHERE id = ?', (passenger_id,)).fetchone()
    if passenger is None:
        return redirect(url_for('ticket_del_results', code='passenger-id-does-not-exist'))
    try:
        cur.execute('DELETE FROM ticket WHERE flight_id = ? AND passenger_id = ?', (flight_id, passenger_id))
    except sqlite3.Error:
        return redirect(url_for('ticket_del_results', code='database-error'))
    
    con.commit()
    return redirect(url_for('ticket_del_results', code='deleted'))


@app.route('/ticket_del_results/<code>')
def ticket_del_results(code: str) -> str:
    return render_template('ticket_del_results.html', results=RESULT_MESSAGES.get(code, 'code error'))

# チケット編集処理
# チケット編集フォーム表示
@app.route('/ticket_edit/<int:flight_id>/<int:passenger_id>')
def ticket_edit(flight_id: int, passenger_id: int) -> str:
    con = get_db()
    cur = con.cursor()
    ticket = cur.execute('SELECT * FROM ticket WHERE flight_id = ? AND passenger_id = ?', (flight_id, passenger_id)).fetchone()
    if ticket is None:
        return render_template('ticket_not_found.html')
    return render_template('ticket_edit.html', ticket=ticket)

@app.route('/ticket_edit_execute/<int:flight_id>/<int:passenger_id>', methods=['POST'])
def ticket_edit_execute(flight_id: int, passenger_id: int) -> Response:
    con = get_db()
    cur = con.cursor()
    seat_number = request.form['seat_number']
    if has_control_character(seat_number):
        return redirect(url_for('user_edit_results', code='seat-number-has-control-charactor'))
    try:
        cur.execute('UPDATE ticket SET seat_number = ? WHERE flight_id = ? AND passenger_id = ?', 
                    (seat_number, flight_id, passenger_id))
        con.commit()
    except sqlite3.Error:
        return redirect(url_for('ticket_edit_results', code='database-error'))
    
    return redirect(url_for('ticket_edit_results', code='updated'))

@app.route('/ticket_edit_results/<code>')
def ticket_edit_results(code: str)-> str:
  return render_template('ticket_edit_results.html',results=RESULT_MESSAGES.get(code, 'code error'))
"""
ここから空港
"""



@app.route('/airports')
def airports() -> str:
    cur = get_db().cursor()
    a_list = cur.execute('SELECT * FROM airport').fetchall()
    return render_template('airports.html', e_list=a_list)

@app.route('/airports', methods=['POST'])
def airports_filtered() -> str:
    con = get_db()
    cur = con.cursor()
    a_list = cur.execute('SELECT * FROM airport WHERE name LIKE ?', ('%' + request.form['name_filter'] + '%',)).fetchall()
    return render_template('airports.html', e_list=a_list)

@app.route('/airport_add')
def airport_add() -> str:
    return render_template('airport_add.html')

@app.route('/airport_add', methods=['POST'])
def airport_add_execute() -> Response:
    con = get_db()
    cur = con.cursor()
    code = request.form['code']
    name = request.form['name']
    country = request.form['country']

    airport = cur.execute('SELECT code FROM airport WHERE code = ?', (code,)).fetchone()
    if airport is not None:
        return redirect(url_for('airport_add_results', code='id-already-exists'))

    try:
        cur.execute('INSERT INTO airport (code, name, country) VALUES (?, ?, ?)', (code, name, country))
    except sqlite3.Error:
        return redirect(url_for('airport_add_results', code='database-error'))
    
    con.commit()
    con.close()
    return redirect(url_for('airport_add_results', code='added'))

@app.route('/airport_add_results/<code>')
def airport_add_results(code: str) -> str:
    return render_template('airport_add_results.html', results=RESULT_MESSAGES.get(code, 'code error'))

@app.route('/airport_del/<code>')
def airport_del(code: str) -> str:
    con = get_db()
    cur = con.cursor()
    airport = cur.execute('SELECT code FROM airport WHERE code = ?', (code,)).fetchone()
    if airport is None:
        return render_template('airport_del_results.html', results='指定されたIDは存在しません')
    flight = cur.execute('SELECT id FROM flight WHERE departure_airport_code = ?', (code,)).fetchone()
    if flight is not None:
      return render_template('airport_del_results.html', results='便の離陸空港に含まれています。先に便を削除してください')
    flight2 = cur.execute('SELECT id FROM flight WHERE arrival_airport_code = ?', (code,)).fetchone()
    if flight2 is not None:
      return render_template('airport_del_results.html', results='便の着陸空港に含まれています。先に便を削除してください') 
    return render_template('airport_del.html', code=code)

@app.route('/airport_del/<code>', methods=['POST'])
def airport_del_execute(code: str) -> Response:
    con = get_db()
    cur = con.cursor()
    airport = cur.execute('SELECT code FROM airport WHERE code = ?', (code,)).fetchone()
    if airport is None:
        return render_template('airport_del_results.html', results='指定された空港コードは存在しません')
    flight = cur.execute('SELECT id FROM flight WHERE departure_airport_code = ?', (code,)).fetchone()
    if flight is not None:
      return render_template('airport_del_results.html', results='便の離陸空港に含まれています。先に便を削除してください')
    flight2 = cur.execute('SELECT id FROM flight WHERE arrival_airport_code = ?', (code,)).fetchone()
    if flight2 is not None:
      return render_template('airport_del_results.html', results='便の着陸空港に含まれています。先に便を削除してください') 
    try:
        cur.execute('DELETE FROM airport WHERE code = ?', (code,))
    except sqlite3.Error:
        return redirect(url_for('airport_del_results', code='database-error'))
    
    con.commit()
    return redirect(url_for('airport_del_results', code='deleted'))

@app.route('/airport_del_results/<code>')
def airport_del_results(code: str) -> str:
    return render_template('airport_del_results.html', results=RESULT_MESSAGES.get(code, 'code error'))


app.secret_key = 'あなたに秘密の鍵'



@app.route('/login_customer', methods=['GET', 'POST'])
def login_customer():
  if request.method == 'POST':
    username = request.form['username']
    password = request.form['password']
    # ユーザー名の検証
    if has_control_character(username):
      return redirect(url_for('login_failure', code='user_add_id'))
    if not re.match(r'^[a-zA-Z0-9_]{3,30}$', username):
      return redirect(url_for('login_failure', code='username_len'))    
    # パスワードの検証
    if has_control_character(password):
      return redirect(url_for('login_failure', code='pass_add_error'))
    if len(password) < 8:
      return redirect(url_for('login_failure', code='password_len'))
    db = get_db()
    cursor = db.execute('SELECT * FROM users WHERE username = ?', (username,))
    users = cursor.fetchall()
    for user in users:
      if check_password_hash(user[2], password):
        session['username'] = username
        return redirect(url_for('customer'))
    return redirect(url_for('login_failure', code='login_failure'))
  return render_template('login_customer.html')

@app.route('/logout')
def logout():
  session.pop('username', None)
  return render_template('logout.html')

@app.route('/user_add_results/<code>')
def user_add_results(code: str) -> str:
    return render_template('user_add_results.html', results=RESULT_MESSAGES.get(code, 'code error'))

@app.route('/login_failure/<code>')
def login_failure(code: str) -> str:
  return render_template('login_failure.html', results=RESULT_MESSAGES.get(code, 'code error'))


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        passenger_num = 1
        username = request.form['username']
        password = request.form['password']
        name = request.form['name']
        email = request.form['email']
        phone_number = request.form['phone_number']
        passport_number = request.form['passport_number']
        nationality = request.form['nationality']
        # ユーザー名の検証
        if has_control_character(username):
          return redirect(url_for('user_add_results', code='user_add_id'))
        if not re.match(r'^[a-zA-Z0-9_]{3,30}$', username):
            return redirect(url_for('user_add_results', code='username_len'))
          
        
        # パスワードの検証
        if has_control_character(password):
          return redirect(url_for('user_add_results', code='pass_add_error'))
        if len(password) < 8:
            return redirect(url_for('user_add_results', code='password_len'))

       
        hashed_password = generate_password_hash(password)
        db = get_db()
        cursor = db.execute('SELECT * FROM users WHERE username = ?', (username,))
        user = cursor.fetchone()
        if user is not None:
          #ユーザー名の重複をチェック
          return redirect(url_for('user_add_results', code="user_id"))
        while True:
          passenger = db.execute('SELECT * FROM passenger WHERE id = ?',(passenger_num,)).fetchone()
          if passenger is not None:
            #乗客側でIDが存在をチェック
            passenger_num += 1
            continue
          userr = db.execute('SELECT * FROM users WHERE passenger_id = ?', (passenger_num,)).fetchone()
          if userr is not None:
              passenger_num += 1
              continue
          break
        db.execute('INSERT INTO passenger (id,name, email, phone_number, passport_number, nationality) VALUES (?,?,?,?,?,?)', (passenger_num,name, email, phone_number, passport_number, nationality))
        print(f"writed passenger_id : {passenger_num}")
        db.commit()
        
        db.execute('INSERT INTO users (passenger_id,username, password) VALUES (?, ?, ?)',
                   (passenger_num, username, hashed_password))
        db.commit()
        return redirect(url_for('user_add_results', code='user_data_added'))

    return render_template('register.html')

@app.route('/user_tickets')
def user_tickets():
  if 'username' not in session:
    return redirect(url_for('login_customer'))
  username = session['username']
     
  con = get_db()
  cur = con.cursor()
  user = cur.execute('SELECT * FROM users WHERE username= ?', (username,)).fetchone()
  if user is None:
    return redirect(url_for('logout'))
  
  t_list = cur.execute('''
  SELECT p.name AS passenger_name, t.seat_number, t.flight_id, t.passenger_id
  FROM ticket t
  JOIN passenger p ON p.id = t.passenger_id
  WHERE t.passenger_id = ?
  ''', (user['passenger_id'],)).fetchall()
  
  result = cur.execute('''
  SELECT SUM(flight.price) AS total_sum FROM flight 
  JOIN ticket ON ticket.flight_id = flight.id 
  JOIN passenger ON passenger.id = ticket.passenger_id 
  WHERE ticket.passenger_id = ?;
  ''', (user['passenger_id'],)).fetchone()
  total_price = result[0] if result[0] is not None else 0  # 結果がNoneの場合は0に設定
  return render_template('user_tickets.html', e_list = t_list,total_price=total_price)


@app.route('/user_flight_search')
def user_flight_search() -> str:
  return render_template('user_flight_search.html')



@app.route('/user_flight_search', methods=['POST'])
def user_flight_filtered() -> str:
  cur = get_db().cursor()
  f_list = cur.execute('SELECT * FROM flight WHERE departure_airport_code LIKE ? AND arrival_airport_code LIKE ?', (request.form['name_filter'], request.form['arrival_airport'])).fetchall()
  return render_template('user_search_results.html', e_list = f_list)

@app.route('/user_add_ticket/<flight_id>')
def user_add_ticket(flight_id: str) -> str:
  try:
    flight_id_num = int(flight_id)
  except ValueError:
    return render_template('user_add_ticket_results', result="指定された便のIDが数字に変換できません")
  
  if 'username' not in session:
    return redirect(url_for('login_customer'))
  username = session['username']
     
  con = get_db()
  cur = con.cursor()
  user = cur.execute('SELECT * FROM users WHERE username= ?', (username,)).fetchone()
  if user is None:
    return redirect(url_for('logout'))
  return render_template('user_add_ticket.html', flight_id = flight_id)

@app.route('/user_add_ticket/<flight_id>', methods=['POST'])
def user_add_ticket_execute(flight_id: str) -> Response:
    con = get_db()
    cur = con.cursor()
    try:
      flight_id_num = int(flight_id)
    except ValueError:
      return render_template('user_add_ticket_results', result="指定された便のIDが数字に変換できません")
  
    if 'username' not in session:
      return redirect(url_for('login_customer'))
    username = session['username']
    user = cur.execute('SELECT * FROM users WHERE username= ?', (username,)).fetchone()
    if user is None:
      return redirect(url_for('logout'))
    ticket = cur.execute('SELECT passenger_id FROM ticket WHERE passenger_id = ? AND flight_id = ?', (user['passenger_id'],flight_id_num)).fetchone()
    if ticket is not None:
        return redirect(url_for('user_add_ticket_results', code='ticket_have'))
    try:
      cur.execute('INSERT INTO ticket '
                  '(flight_id,passenger_id)'
                  'VALUES(?,?)',
                  (flight_id_num, user['passenger_id']))  
    except sqlite3.Error:
      return redirect(url_for('user_add_ticket_results', code='database-error'))
    
    con.commit()
    return redirect(url_for('user_add_ticket_results', code='added'))

@app.route('/user_add_ticket_results/<code>')
def user_add_ticket_results(code: str) -> str:
  return render_template('user_add_ticket_results.html', results=RESULT_MESSAGES.get(code, 'code error')) 

@app.route('/user_ticket_del/<flight_id>/<passenger_id>')
def user_ticket_del(flight_id: str, passenger_id: str) -> str:
    con = get_db()
    cur = con.cursor()
    print("ticket_del1")
    try:
        flight_id_num = int(flight_id)
        passenger_id_num = int(passenger_id)
    except ValueError:
        return render_template('user_ticket_del_results.html', results='指定されたIDには使えない文字があります')
    flight = cur.execute('SELECT id FROM flight WHERE id = ?', (flight_id,)).fetchone()
    if flight is None:
        return redirect(url_for('user_ticket_del_results', code='flight-id-does-not-exist'))
    
    passenger = cur.execute('SELECT id FROM passenger WHERE id = ?', (passenger_id,)).fetchone()
    if passenger is None:
        return redirect(url_for('user_ticket_del_results', code='passenger-id-does-not-exist'))
    ticket = cur.execute('SELECT flight_id, passenger_id FROM ticket WHERE flight_id = ? AND passenger_id = ?', (flight_id_num, passenger_id_num)).fetchone()
    if ticket is None:
        return redirect(url_for('user_ticket_del_results', code='ticket-del-already'))
    
    return render_template('user_ticket_del.html', flight_id=flight_id_num, passenger_id=passenger_id_num)

@app.route('/user_ticket_del_execute/<flight_id>/<passenger_id>', methods=['POST'])
def user_ticket_del_execute(flight_id: str, passenger_id: str) -> Response:
    con = get_db()
    cur = con.cursor()
    try:
        flight_id_num = int(flight_id)
        passenger_id_num = int(passenger_id)
    except ValueError:
        return render_template('user_ticket_del_results.html', results='指定されたIDには使えない文字があります')
    flight = cur.execute('SELECT id FROM flight WHERE id = ?', (flight_id_num,)).fetchone()
    if flight is None:
        return redirect(url_for('user_ticket_del_results', code='flight-id-does-not-exist'))
    
    passenger = cur.execute('SELECT id FROM passenger WHERE id = ?', (passenger_id_num,)).fetchone()
    if passenger is None:
        return redirect(url_for('user_ticket_del_results', code='passenger-id-does-not-exist'))
      #削除先のチケットが存在するかチェック
    ticket = cur.execute('SELECT flight_id, passenger_id FROM ticket WHERE flight_id = ? AND passenger_id = ?', (flight_id_num, passenger_id_num)).fetchone()
    
    if ticket is None:
        return redirect(url_for('user_ticket_del_results', code='ticket-del-already'))
    
    try:
        cur.execute('DELETE FROM ticket WHERE flight_id = ? AND passenger_id = ?', (flight_id_num, passenger_id_num))
    except sqlite3.Error:
        return redirect(url_for('user_ticket_del_results', code='database-error'))
    
    con.commit()
    return redirect(url_for('user_ticket_del_results', code='deleted'))


@app.route('/user_ticket_del_results/<code>')
def user_ticket_del_results(code: str) -> str:
    return render_template('user_ticket_del_results.html', results=RESULT_MESSAGES.get(code, 'code error'))

@app.route('/user_flight/<id>')
def user_flight(id: str) -> str:
  con = get_db()
  cur = con.cursor()
  try:
    id_num = int(id)
  except ValueError:
    return render_template('id-not-found.html')
  flight = cur.execute('SELECT * FROM flight WHERE id = ?', (id_num, )).fetchone()
  if flight is None:
    return render_template('user_id_not_found.html')
  return render_template('user_flight.html', flight=flight)

@app.route('/user_id_not_found')
def user_id_not_found():
  return render_template('user_id_not_found.html')


@app.route('/user_edit')
def user_edit() -> str:
    con = get_db()
    cur = con.cursor()
    if 'username' not in session:
        return redirect(url_for('login_customer'))
    username = session['username']
    user = cur.execute('SELECT * FROM users WHERE username= ?', (username,)).fetchone()
    if user is None:
        return redirect(url_for('logout'))
    try:
        id_num = int(user['passenger_id'])
    except:
        return render_template('user_id_not_found.html', results='指定された乗客IDは使えない文字があります')
    passenger = cur.execute('SELECT * FROM passenger WHERE id = ?', (id_num,)).fetchone()
    if passenger is None:
        return render_template('user_edit_results.html', results='お客様IDは見つかりません')
    return render_template('user_edit.html', passenger=passenger)

@app.route('/user_edit/<id>', methods=['POST'])
def user_edit_update(id: str) -> Response:
    con = get_db()
    cur = con.cursor()
    try:
        id_num = int(id)
    except:
        return render_template('user_id_not_found.html', results='指定された乗客IDは使えない文字があります')
    passenger = cur.execute('SELECT * FROM passenger WHERE id = ?', (id_num,)).fetchone()
    if passenger is None:
        return render_template('user_edit_results.html', results='お客様IDは見つかりません')
    name = request.form['name']
    email = request.form['email']
    phone_number = request.form['phone_number']
    passport_number = request.form['passport_number']
    nationality = request.form['nationality']
    if has_control_character(name):
        return redirect(url_for('user_edit_results', code='name-has-control-charactor'))
    if has_control_character(nationality):
        return redirect(url_for('user_edit_results', code='nationality-has-control-charactor'))
    if has_control_character(email):
        return redirect(url_for('user_edit_results', code='email-has-control-charactor'))
    if has_control_character(phone_number):
        return redirect(url_for('user_edit_results', code='phone-number-has-control-charactor'))
    if has_control_character(passport_number):
        return redirect(url_for('user_edit_results', code='passport-number-has-control-charactor'))
    try:
        cur.execute('UPDATE passenger SET name = ?, email = ?, phone_number = ?, passport_number = ?, nationality = ? WHERE id = ?', 
                    (name, email, phone_number, passport_number, nationality, id_num))
    except sqlite3.Error:
        return redirect(url_for('user_edit_results', code='database-error'))
    con.commit()
    return redirect(url_for('user_edit_results', code='updated'))

@app.route('/user_edit_results/<code>')
def user_edit_results(code: str) -> str:
    return render_template('user_edit_results.html', results=RESULT_MESSAGES.get(code, 'code error'))
  




if __name__ == '__main__':
    # このスクリプトを直接実行したらデバッグ用 Web サーバで起動する
    app.run(debug=True)