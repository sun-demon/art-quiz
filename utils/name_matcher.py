# utils/name_matcher.py
import re
from difflib import SequenceMatcher

def normalize_name(name: str) -> str:
    """
    Нормализует имя: убирает лишние пробелы, заменяет Ё на Е,
    приводит к нижнему регистру.
    """
    if not name:
        return ""
    name = name.strip().lower()
    name = name.replace('ё', 'е')
    # Убираем всё, кроме букв и пробелов
    name = re.sub(r'[^\w\s]', '', name)
    # Убираем лишние пробелы
    name = ' '.join(name.split())
    return name

def parse_name_parts(name: str) -> tuple:
    """Разбивает имя на части (фамилия, имя)"""
    parts = name.split()
    if len(parts) == 2:
        return parts[0], parts[1]
    elif len(parts) == 1:
        return parts[0], ""
    return "", ""

def similarity(a: str, b: str) -> float:
    """Коэффициент схожести двух строк (0-1)"""
    return SequenceMatcher(None, a, b).ratio()

def match_name(submitted: str, candidates: list, threshold: float = 0.85) -> tuple:
    """
    Сопоставляет поданное имя с кандидатом из списка.
    Возвращает (найденное_имя, уверенность)
    """
    if not submitted:
        return None, 0
    
    submitted_norm = normalize_name(submitted)
    submitted_fam, submitted_name = parse_name_parts(submitted_norm)
    
    best_match = None
    best_score = 0
    
    for candidate in candidates:
        cand_norm = normalize_name(candidate)
        cand_fam, cand_name = parse_name_parts(cand_norm)
        
        # Проверяем разные комбинации
        scores = []
        
        # Полное совпадение
        if submitted_norm == cand_norm:
            return candidate, 1.0
        
        # Совпадение по фамилии
        if submitted_fam and cand_fam:
            fam_score = similarity(submitted_fam, cand_fam)
            scores.append(fam_score)
        
        # Совпадение по имени
        if submitted_name and cand_name:
            name_score = similarity(submitted_name, cand_name)
            scores.append(name_score)
        
        if scores:
            avg_score = sum(scores) / len(scores)
            if avg_score > best_score:
                best_score = avg_score
                best_match = candidate
    
    if best_score >= threshold:
        return best_match, best_score
    return None, best_score

def get_participants_with_names(responses: list, students: list, alias_map: dict = None) -> tuple:
    """
    Определяет, кто из студентов прошёл опрос.
    Возвращает (set_участников, dict_соответствий, list_неопознанных)
    """
    if alias_map is None:
        alias_map = {}
    
    participants = set()
    name_mapping = {}
    unknown = []
    
    # Нормализуем список студентов один раз
    normalized_students = {s: normalize_name(s) for s in students}
    
    for response in responses:
        raw_name = response.get('full_name', '')
        
        # Проверяем псевдонимы
        if raw_name in alias_map:
            matched = alias_map[raw_name]
            participants.add(matched)
            name_mapping[raw_name] = matched
            continue
        
        # Ищем совпадение среди студентов
        matched, score = match_name(raw_name, students)
        
        if matched:
            participants.add(matched)
            name_mapping[raw_name] = matched
        else:
            unknown.append({
                'submitted': raw_name,
                'best_score': score
            })
    
    return participants, name_mapping, unknown
