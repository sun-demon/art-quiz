# app.py
from flask import Flask, render_template, request, jsonify
import os

from database import init_db, get_questions_and_options, save_response, get_all_responses
from config import ALL_STUDENTS, ALIAS_MAP
from utils.name_matcher import get_participants_with_names
from utils.analyzer import analyze_results, generate_charts

app = Flask(__name__)

os.makedirs('database', exist_ok=True)
os.makedirs('static/charts', exist_ok=True)

# ========== HELPER FUNCTIONS ==========
def calculate_feedback_for_user(form_data, questions_options):
    """Подсчитывает результат для отображения пользователю"""
    
    # Создаём маппинг текст -> правильность
    text_to_is_correct = {}
    for q in questions_options:
        for opt in q['options']:
            # Получаем правильность из БД через временное соединение
            from database import get_db_connection
            conn = get_db_connection()
            cursor = conn.execute('SELECT is_correct FROM options WHERE option_text = ?', (opt['text'],))
            row = cursor.fetchone()
            is_correct = row['is_correct'] if row else 0
            conn.close()
            text_to_is_correct[opt['text']] = is_correct
    
    # Вопрос 1 (checkbox)
    q1_user = form_data.getlist('q1_phrases')
    q1_correct = all(text_to_is_correct.get(t, 0) for t in q1_user) and len(q1_user) == 2
    
    # Вопросы 2-6 (radio)
    q2_user = form_data.get('q2_cartoon', '')
    q2_correct = text_to_is_correct.get(q2_user, 0) == 1
    
    q3_user = form_data.get('q3_country', '')
    q3_correct = text_to_is_correct.get(q3_user, 0) == 1
    
    q4_user = form_data.get('q4_style', '')
    q4_correct = text_to_is_correct.get(q4_user, 0) == 1
    
    q5_user = form_data.get('q5_sunset', '')
    q5_correct = text_to_is_correct.get(q5_user, 0) == 1
    
    q6_user = form_data.get('q6_fate', '')
    q6_correct = text_to_is_correct.get(q6_user, 0) == 1
    
    correct_list = [q1_correct, q2_correct, q3_correct, q4_correct, q5_correct, q6_correct]
    score_correct = sum(correct_list)
    score_percent = round((score_correct / 6) * 100)
    
    return {
        'score_correct': score_correct,
        'score_percent': score_percent,
        'q1_correct': q1_correct,
        'q1_user_answer': ', '.join(q1_user) if q1_user else '(не выбран ни один)',
        'q2_correct': q2_correct,
        'q2_user_answer': q2_user or '(не выбран)',
        'q3_correct': q3_correct,
        'q3_user_answer': q3_user or '(не выбран)',
        'q4_correct': q4_correct,
        'q4_user_answer': q4_user or '(не выбран)',
        'q5_correct': q5_correct,
        'q5_user_answer': q5_user or '(не выбран)',
        'q6_correct': q6_correct,
        'q6_user_answer': q6_user or '(не выбран)',
        'total_questions': 6
    }

# ========== ROUTES ==========
@app.route('/')
def index():
    questions_options = get_questions_and_options()
    return render_template('index.html', questions=questions_options)

@app.route('/submit', methods=['POST'])
def submit():
    full_name = request.form.get('full_name')
    rating = int(request.form.get('rating', 3))
    
    questions_options = get_questions_and_options()
    
    # Создаём маппинг текст ответа -> ID опции
    text_to_id = {}
    for q in questions_options:
        for opt in q['options']:
            text_to_id[opt['text']] = opt['id']
    
    # Собираем ответы в виде ID
    answers = {}
    
    # Вопрос 1 (checkbox)
    q1_answers = request.form.getlist('q1_phrases')
    answers[1] = [text_to_id[t] for t in q1_answers if t in text_to_id]
    
    # Вопросы 2-6 (radio)
    q2_answer = request.form.get('q2_cartoon')
    answers[2] = text_to_id.get(q2_answer)
    
    q3_answer = request.form.get('q3_country')
    answers[3] = text_to_id.get(q3_answer)
    
    q4_answer = request.form.get('q4_style')
    answers[4] = text_to_id.get(q4_answer)
    
    q5_answer = request.form.get('q5_sunset')
    answers[5] = text_to_id.get(q5_answer)
    
    q6_answer = request.form.get('q6_fate')
    answers[6] = text_to_id.get(q6_answer)
    
    # Проверяем, был ли у пользователя уже ответ
    from database import get_db_connection
    conn = get_db_connection()
    existing = conn.execute('SELECT id FROM survey_responses WHERE full_name = ?', (full_name,)).fetchone()
    is_update = existing is not None
    conn.close()
    
    # Сохраняем в БД (функция сама удалит старый ответ, если был)
    save_response(full_name, answers, rating)
    
    # Подсчитываем результат для отображения
    feedback = calculate_feedback_for_user(request.form, questions_options)
    feedback['full_name'] = full_name
    feedback['is_update'] = is_update  # Добавляем флаг обновления
    
    return render_template('thank_you.html', **feedback)

@app.route('/admin')
def admin():
    responses = get_all_responses()
    
    participants_set, name_mapping, unknown = get_participants_with_names(
        responses, ALL_STUDENTS, ALIAS_MAP
    )
    
    stats = analyze_results(responses, ALL_STUDENTS, participants_set)
    charts = generate_charts(stats, 'static/charts')
    
    return render_template('admin.html', 
                         stats=stats, 
                         charts=charts,
                         unknown=unknown,
                         responses_count=len(responses))

@app.route('/api/stats')
def api_stats():
    responses = get_all_responses()
    participants_set, _, _ = get_participants_with_names(responses, ALL_STUDENTS, ALIAS_MAP)
    stats = analyze_results(responses, ALL_STUDENTS, participants_set)
    return jsonify(stats)

# ========== LAUNCH ==========
if __name__ == '__main__':
    init_db()
    print("🎨 Art Quiz запущен на http://localhost:5000")
    app.run(debug=True, host='0.0.0.0', port=5000)
