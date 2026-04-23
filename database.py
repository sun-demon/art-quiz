# database.py
import sqlite3
import os

DATABASE_PATH = 'database/responses.db'

def get_db_connection():
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Инициализирует базу данных с правильной схемой"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Таблица вопросов
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS questions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            text TEXT NOT NULL,
            type TEXT NOT NULL
        )
    ''')
    
    # Таблица вариантов ответов
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS options (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            question_id INTEGER NOT NULL,
            option_text TEXT NOT NULL,
            is_correct BOOLEAN DEFAULT 0,
            FOREIGN KEY (question_id) REFERENCES questions(id)
        )
    ''')
    
    # Таблица сессий опроса
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS survey_responses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            rating INTEGER,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Таблица ответов пользователя (связь)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS user_answers (
            response_id INTEGER,
            question_id INTEGER,
            option_id INTEGER,
            FOREIGN KEY (response_id) REFERENCES survey_responses(id),
            FOREIGN KEY (question_id) REFERENCES questions(id),
            FOREIGN KEY (option_id) REFERENCES options(id),
            PRIMARY KEY (response_id, question_id, option_id)
        )
    ''')
    
    # Заполняем данными, если пусто
    cursor.execute('SELECT COUNT(*) FROM questions')
    if cursor.fetchone()[0] == 0:
        _seed_data(cursor)
    
    conn.commit()
    conn.close()
    print("✅ Database initialized with new schema")

def _seed_data(cursor):
    """Заполняет начальные данные"""
    
    # Вопрос 1 (множественный выбор)
    cursor.execute('INSERT INTO questions (text, type) VALUES (?, ?)',
                   ('Выберите знаменитые фразы Ленина', 'checkbox'))
    q1_id = cursor.lastrowid
    
    options_q1 = [
        ('Учиться, учиться и учиться', 1),
        ('Чепуху нести легче, чем бревно', 0),
        ('Любая кухарка может управлять государством', 1)
    ]
    for text, is_correct in options_q1:
        cursor.execute('INSERT INTO options (question_id, option_text, is_correct) VALUES (?, ?, ?)',
                       (q1_id, text, is_correct))
    
    # Вопрос 2 (radio)
    cursor.execute('INSERT INTO questions (text, type) VALUES (?, ?)',
                   ('Как называется эта картина Репина?', 'radio'))
    q2_id = cursor.lastrowid
    
    options_q2 = [
        ('Бурлаки на Двине', 0),
        ('Бурлаки на Оке', 0),
        ('Бурлаки на Волге', 1)
    ]
    for text, is_correct in options_q2:
        cursor.execute('INSERT INTO options (question_id, option_text, is_correct) VALUES (?, ?, ?)',
                       (q2_id, text, is_correct))
    
    # Вопрос 3 (radio)
    cursor.execute('INSERT INTO questions (text, type) VALUES (?, ?)',
                   ('Какой страной был вдохновлён автор картины?', 'radio'))
    q3_id = cursor.lastrowid
    
    options_q3 = [
        ('Израиль', 0),
        ('Страна 67', 0),
        ('Узбекистан', 1)
    ]
    for text, is_correct in options_q3:
        cursor.execute('INSERT INTO options (question_id, option_text, is_correct) VALUES (?, ?, ?)',
                       (q3_id, text, is_correct))
    
    # Вопрос 4 (radio)
    cursor.execute('INSERT INTO questions (text, type) VALUES (?, ?)',
                   ('Как называется стиль правдивого изображения жизни в живописи?', 'radio'))
    q4_id = cursor.lastrowid
    
    options_q4 = [
        ('Романтизм', 0),
        ('Реализм', 1),
        ('Абстракционизм', 0)
    ]
    for text, is_correct in options_q4:
        cursor.execute('INSERT INTO options (question_id, option_text, is_correct) VALUES (?, ?, ?)',
                       (q4_id, text, is_correct))
    
    # Вопрос 5 (radio)
    cursor.execute('INSERT INTO questions (text, type) VALUES (?, ?)',
                   ('Как называется эта картина Куинджи?', 'radio'))
    q5_id = cursor.lastrowid
    
    options_q5 = [
        ('Восход', 0),
        ('Закат', 1)
    ]
    for text, is_correct in options_q5:
        cursor.execute('INSERT INTO options (question_id, option_text, is_correct) VALUES (?, ?, ?)',
                       (q5_id, text, is_correct))
    
    # Вопрос 6 (radio)
    cursor.execute('INSERT INTO questions (text, type) VALUES (?, ?)',
                   ('Какая судьба ожидала витязя на пути НАПРАВО?', 'radio'))
    q6_id = cursor.lastrowid
    
    options_q6 = [
        ('Богатым будешь', 0),
        ('Женатым будешь', 1),
        ('Коня потеряешь', 0),
        ('Живым не будешь', 0)
    ]
    for text, is_correct in options_q6:
        cursor.execute('INSERT INTO options (question_id, option_text, is_correct) VALUES (?, ?, ?)',
                       (q6_id, text, is_correct))

def get_questions_and_options():
    """Возвращает все вопросы и варианты ответов для отображения"""
    conn = get_db_connection()
    
    questions = conn.execute('SELECT * FROM questions ORDER BY id').fetchall()
    result = []
    
    for q in questions:
        options = conn.execute('SELECT * FROM options WHERE question_id = ?', (q['id'],)).fetchall()
        result.append({
            'id': q['id'],
            'text': q['text'],
            'type': q['type'],
            'options': [{'id': opt['id'], 'text': opt['option_text']} for opt in options]
        })
    
    conn.close()
    return result

def save_response(full_name, answers, rating):
    """Сохраняет ответы пользователя, удаляя предыдущие ответы того же пользователя"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Проверяем, есть ли уже ответ от этого пользователя
    existing = cursor.execute('SELECT id FROM survey_responses WHERE full_name = ?', (full_name,)).fetchone()
    
    if existing:
        # Удаляем старые ответы пользователя (каскадно)
        cursor.execute('DELETE FROM user_answers WHERE response_id = ?', (existing['id'],))
        cursor.execute('DELETE FROM survey_responses WHERE id = ?', (existing['id'],))
        print(f"🔄 Обновлены ответы для пользователя: {full_name}")
    
    # Создаём новую запись опроса
    cursor.execute('INSERT INTO survey_responses (full_name, rating) VALUES (?, ?)', (full_name, rating))
    response_id = cursor.lastrowid
    
    # Сохраняем ответы
    for question_id, option_ids in answers.items():
        if isinstance(option_ids, list):
            # Множественный выбор (checkbox)
            for opt_id in option_ids:
                cursor.execute('INSERT INTO user_answers (response_id, question_id, option_id) VALUES (?, ?, ?)',
                               (response_id, question_id, opt_id))
        else:
            # Одиночный выбор (radio)
            if option_ids:  # Проверяем, что ответ не пустой
                cursor.execute('INSERT INTO user_answers (response_id, question_id, option_id) VALUES (?, ?, ?)',
                               (response_id, question_id, option_ids))
    
    conn.commit()
    conn.close()
    return response_id

def get_all_responses():
    """Возвращает все ответы с текстами для аналитики"""
    conn = get_db_connection()
    
    responses = conn.execute('SELECT * FROM survey_responses ORDER BY timestamp DESC').fetchall()
    result = []
    
    for resp in responses:
        answers = conn.execute('''
            SELECT q.id as question_id, q.text as question_text, q.type as question_type,
                   o.id as option_id, o.option_text, o.is_correct
            FROM user_answers ua
            JOIN questions q ON ua.question_id = q.id
            JOIN options o ON ua.option_id = o.id
            WHERE ua.response_id = ?
        ''', (resp['id'],)).fetchall()
        
        # Группируем ответы по вопросам
        grouped = {}
        for a in answers:
            if a['question_id'] not in grouped:
                grouped[a['question_id']] = {
                    'question_text': a['question_text'],
                    'question_type': a['question_type'],
                    'user_answers': [],
                    'user_answer_ids': [],
                    'is_fully_correct': True
                }
            grouped[a['question_id']]['user_answers'].append(a['option_text'])
            grouped[a['question_id']]['user_answer_ids'].append(a['option_id'])
            if not a['is_correct']:
                grouped[a['question_id']]['is_fully_correct'] = False
        
        # Сортируем ответы для консистентности
        for q_id in grouped:
            grouped[q_id]['user_answers'] = sorted(grouped[q_id]['user_answers'])
        
        result.append({
            'id': resp['id'],
            'full_name': resp['full_name'],
            'rating': resp['rating'],
            'timestamp': resp['timestamp'],
            'answers': grouped
        })
    
    conn.close()
    return result

def get_correct_options_by_question():
    """Возвращает для каждого вопроса ID правильных ответов"""
    conn = get_db_connection()
    
    correct_options = {}
    questions = conn.execute('SELECT id FROM questions').fetchall()
    
    for q in questions:
        opts = conn.execute('SELECT id FROM options WHERE question_id = ? AND is_correct = 1', (q['id'],)).fetchall()
        correct_options[q['id']] = [opt['id'] for opt in opts]
    
    conn.close()
    return correct_options
