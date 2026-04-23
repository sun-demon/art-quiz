# utils/analyzer.py
from datetime import datetime
from collections import Counter
import matplotlib.pyplot as plt
import os
import sqlite3

DATABASE_PATH = 'database/responses.db'

def get_time_of_day(hour: int) -> str:
    """Определяет время суток по часу"""
    if 4 <= hour < 12:
        return "Утро (4:00-11:59)"
    elif 12 <= hour < 18:
        return "День (12:00-17:59)"
    elif 18 <= hour < 22:
        return "Вечер (18:00-21:59)"
    else:
        return "Ночь (22:00-3:59)"
    
def get_latest_response_per_user(responses):
    """Возвращает только последний ответ каждого пользователя"""
    latest = {}
    for resp in responses:
        name = resp['full_name']
        timestamp = resp['timestamp']
        if name not in latest or timestamp > latest[name]['timestamp']:
            latest[name] = resp
    return list(latest.values())

def get_correct_option_ids():
    """Динамически получает ID правильных ответов из БД"""
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()
    
    # Получаем все вопросы и их правильные ответы
    questions = cursor.execute('SELECT id FROM questions ORDER BY id').fetchall()
    correct_ids = {}
    
    # Вопрос 1 (checkbox) - нужно оба правильных
    q1_correct = cursor.execute('SELECT id FROM options WHERE question_id = 1 AND is_correct = 1 ORDER BY id').fetchall()
    correct_ids[1] = [c[0] for c in q1_correct]
    
    # Вопросы 2-6 (radio) - по одному правильному
    for q_id in range(2, 7):
        correct = cursor.execute('SELECT id FROM options WHERE question_id = ? AND is_correct = 1', (q_id,)).fetchone()
        correct_ids[q_id] = correct[0] if correct else None
    
    conn.close()
    return correct_ids

def analyze_results(responses: list, all_students: list, participants_set: set):
    """
    Полный анализ результатов опроса.
    Возвращает словарь со статистикой.
    """
    if not responses:
        return {
            'total_responses': 0,
            'participants_count': 0,
            'non_participants': all_students,
            'non_participants_count': len(all_students),
            'participants': [],
            'hardest_question': None,
            'hardest_percent': 0,
            'question_stats': {},
            'average_score': 0,
            'score_distribution': {},
            'time_distribution': {},
            'preferred_time': None
        }
    
    total = len(responses)
    
    # 1. Кто проходил и не проходил
    participants = sorted(list(participants_set))
    non_participants = [s for s in all_students if s not in participants_set]
    
    # Получаем правильные ID из БД
    correct_ids = get_correct_option_ids()
    
    # 2. Подсчёт правильности по каждому вопросу
    question_stats = {
        '1. Фразы Ленина': {'correct': 0, 'wrong': 0},
        '2. Бурлаки на Волге': {'correct': 0, 'wrong': 0},
        '3. Вдохновение (USBкистан)': {'correct': 0, 'wrong': 0},
        '4. Стиль живописи': {'correct': 0, 'wrong': 0},
        '5. Картина Куинджи': {'correct': 0, 'wrong': 0},
        '6. Надпись на камне': {'correct': 0, 'wrong': 0}
    }
    
    for resp in responses:
        answers = resp.get('answers', {})
        
        # Вопрос 1 (множественный выбор)
        if 1 in answers:
            user_ids = sorted(answers[1].get('user_answer_ids', []))
            if user_ids == correct_ids[1]:
                question_stats['1. Фразы Ленина']['correct'] += 1
            else:
                question_stats['1. Фразы Ленина']['wrong'] += 1
        else:
            question_stats['1. Фразы Ленина']['wrong'] += 1
        
        # Вопрос 2
        if 2 in answers:
            user_ids = answers[2].get('user_answer_ids', [])
            if user_ids and user_ids[0] == correct_ids[2]:
                question_stats['2. Бурлаки на Волге']['correct'] += 1
            else:
                question_stats['2. Бурлаки на Волге']['wrong'] += 1
        else:
            question_stats['2. Бурлаки на Волге']['wrong'] += 1
        
        # Вопрос 3
        if 3 in answers:
            user_ids = answers[3].get('user_answer_ids', [])
            if user_ids and user_ids[0] == correct_ids[3]:
                question_stats['3. Вдохновение (USBкистан)']['correct'] += 1
            else:
                question_stats['3. Вдохновение (USBкистан)']['wrong'] += 1
        else:
            question_stats['3. Вдохновение (USBкистан)']['wrong'] += 1
        
        # Вопрос 4
        if 4 in answers:
            user_ids = answers[4].get('user_answer_ids', [])
            if user_ids and user_ids[0] == correct_ids[4]:
                question_stats['4. Стиль живописи']['correct'] += 1
            else:
                question_stats['4. Стиль живописи']['wrong'] += 1
        else:
            question_stats['4. Стиль живописи']['wrong'] += 1
        
        # Вопрос 5
        if 5 in answers:
            user_ids = answers[5].get('user_answer_ids', [])
            if user_ids and user_ids[0] == correct_ids[5]:
                question_stats['5. Картина Куинджи']['correct'] += 1
            else:
                question_stats['5. Картина Куинджи']['wrong'] += 1
        else:
            question_stats['5. Картина Куинджи']['wrong'] += 1
        
        # Вопрос 6
        if 6 in answers:
            user_ids = answers[6].get('user_answer_ids', [])
            if user_ids and user_ids[0] == correct_ids[6]:
                question_stats['6. Надпись на камне']['correct'] += 1
            else:
                question_stats['6. Надпись на камне']['wrong'] += 1
        else:
            question_stats['6. Надпись на камне']['wrong'] += 1
    
    # Добавляем проценты
    for q in question_stats:
        total_q = question_stats[q]['correct'] + question_stats[q]['wrong']
        question_stats[q]['percent_correct'] = (question_stats[q]['correct'] / total_q * 100) if total_q > 0 else 0
    
    # Находим самый сложный вопрос
    hardest_question = min(question_stats, key=lambda q: question_stats[q]['percent_correct'])
    hardest_percent = question_stats[hardest_question]['percent_correct']
    
    # 3. Средняя оценка
    scores = [r.get('rating', 3) for r in responses if r.get('rating')]
    avg_score = sum(scores) / len(scores) if scores else 0
    score_distribution = dict(Counter(scores))
    
    # 4. Время суток
    time_distribution = Counter()
    for r in responses:
        timestamp = r.get('timestamp')
        if timestamp:
            if isinstance(timestamp, str):
                try:
                    hour = datetime.strptime(timestamp, '%Y-%m-%d %H:%M:%S').hour
                except:
                    continue
            else:
                hour = timestamp.hour
            tod = get_time_of_day(hour)
            time_distribution[tod] += 1
    
    preferred_time = time_distribution.most_common(1)[0][0] if time_distribution else None
    
    return {
        'total_responses': total,
        'participants_count': len(participants_set),
        'non_participants': non_participants,
        'non_participants_count': len(non_participants),
        'participants': participants,
        'hardest_question': hardest_question,
        'hardest_percent': hardest_percent,
        'question_stats': question_stats,
        'average_score': round(avg_score, 2),
        'score_distribution': score_distribution,
        'time_distribution': dict(time_distribution),
        'preferred_time': preferred_time
    }

def generate_charts(stats: dict, output_dir: str = 'static/charts'):
    """Генерирует диаграммы для визуализации"""
    os.makedirs(output_dir, exist_ok=True)
    
    charts = []
    
    # Используем 'Agg' backend для предотвращения проблем с потоками
    import matplotlib
    matplotlib.use('Agg')
    
    # 1. Диаграмма сложности вопросов (оптимизированная ширина)
    if stats['question_stats']:
        questions = list(stats['question_stats'].keys())
        wrong_counts = [stats['question_stats'][q]['wrong'] for q in questions]
        
        # Вычисляем максимальную длину текста для определения ширины
        from matplotlib import rcParams
        rcParams['font.size'] = 11
        
        fig, ax = plt.subplots(figsize=(10, 6))
        bars = ax.barh(range(len(questions)), wrong_counts, color='salmon', edgecolor='darkred', alpha=0.8, height=0.6)
        
        ax.set_yticks(range(len(questions)))
        ax.set_yticklabels(questions)
        ax.set_xlabel('Количество ошибок', fontsize=12)
        ax.set_title('Сложность вопросов (сколько человек ошиблось)', fontsize=14, fontweight='bold')
        ax.invert_yaxis()
        
        # Добавляем значения на бары (ближе к концам)
        total = stats['total_responses']
        max_count = max(wrong_counts) if wrong_counts else 0
        
        for i, (bar, count) in enumerate(zip(bars, wrong_counts)):
            percent = (count / total * 100) if total > 0 else 0
            # Размещаем текст справа от бара, но в пределах графика
            x_pos = count + max_count * 0.02
            ax.text(x_pos, bar.get_y() + bar.get_height()/2, 
                   f'{count} ({percent:.0f}%)', 
                   va='center', fontsize=10)
        
        # Устанавливаем лимит по x с небольшим запасом для текста
        ax.set_xlim(0, max_count + max_count * 0.15 if max_count > 0 else 10)
        
        # Убираем tight_layout, используем простой layout
        fig.tight_layout(pad=1.0)
        plt.savefig(f'{output_dir}/difficulty.png', dpi=150, bbox_inches='tight', facecolor='white')
        plt.close()
        charts.append('/static/charts/difficulty.png')
    
    # 2. Распределение оценок
    if stats['score_distribution']:
        plt.figure(figsize=(8, 6))
        scores = list(stats['score_distribution'].keys())
        counts = list(stats['score_distribution'].values())
        colors = ['#e74c3c', '#e67e22', '#f1c40f', '#2ecc71', '#27ae60']
        plt.bar(scores, counts, color=colors[:len(scores)], edgecolor='black', alpha=0.8, width=0.6)
        plt.xlabel('Оценка (звёздочки)', fontsize=12)
        plt.ylabel('Количество', fontsize=12)
        plt.title(f'Распределение оценок (средняя: {stats["average_score"]})', fontsize=14, fontweight='bold')
        plt.xticks(range(1, 6))
        for i, (score, count) in enumerate(zip(scores, counts)):
            plt.text(score, count + 0.3, str(count), ha='center', fontsize=11, fontweight='bold')
        plt.tight_layout()
        plt.savefig(f'{output_dir}/scores.png', dpi=150, facecolor='white')
        plt.close()
        charts.append('/static/charts/scores.png')
    
    # 3. Время суток
    if stats['time_distribution']:
        plt.figure(figsize=(8, 8))
        times = list(stats['time_distribution'].keys())
        counts = list(stats['time_distribution'].values())
        colors_pie = ['#3498db', '#2ecc71', '#f39c12', '#9b59b6']
        plt.pie(counts, labels=times, autopct='%1.1f%%', startangle=90, 
                colors=colors_pie[:len(times)], textprops={'fontsize': 11})
        plt.title('Время прохождения опроса', fontsize=14, fontweight='bold')
        plt.tight_layout()
        plt.savefig(f'{output_dir}/time.png', dpi=150, facecolor='white')
        plt.close()
        charts.append('/static/charts/time.png')
    
    return charts
