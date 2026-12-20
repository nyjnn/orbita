from pathlib import Path
import pandas as pd

FILE = Path(__file__).with_name("orbita_2026.xlsx")
PROGRAM = "Образовательная программа / профиль"
PLACES = "Бюджетных мест, 2026"
PAID = "Платных мест, 2026"
PRICE = "Стоимость обучения, руб./год (2026 или последняя доступная)"
DISPLAY = ["№", "Вуз", "Код направления", PROGRAM, PLACES]
EXAMS = ["ЕГЭ 1", "ЕГЭ 2", "Варианты ЕГЭ 3"]
REFERENCE = "Ориентир приёма / проходной балл, баллы"
YEAR = "Год ориентира"
DESCRIPTION = "Описание для анализа ИИ"


SUMMARY = "Краткое содержание программы (по официальному источнику)"
SOURCE = "Ссылка на официальный источник"


def load_programs():
    data = pd.read_excel(FILE, sheet_name="База программ", usecols=[SOURCE, SUMMARY, "Форма обучения", "Направление подготовки", "Примечания", "Город", "Категория"] + DISPLAY + EXAMS + [REFERENCE, YEAR, DESCRIPTION, PAID, PRICE])
    # Текстовые пометки вместо числа оставляем пропусками.
    for column in (PLACES, REFERENCE, YEAR, PAID, PRICE):
        data[column] = pd.to_numeric(data[column], errors="coerce")
    if data.empty:
        raise ValueError("Лист не содержит программ.")
    return data


def subject_name(value):
    # В форме математика названа профильной, в таблице — просто математикой.
    name = " ".join(str(value).casefold().split())
    if name in ("английский язык", "немецкий язык"):
        return "иностранный язык"
    return "математика" if name == "профильная математика" else name


def best_third(row, taken):
    # Если подходят несколько экзаменов, берём лучший результат.
    options = row[EXAMS[2]].split("/")
    return max((x.strip() for x in options if subject_name(x) in taken),
               key=lambda x: taken[subject_name(x)], default=None)


def check_exams(row, taken):
    if any(not isinstance(row[key], str) or not row[key].strip() for key in EXAMS):
        return False, "Не указаны все требования ЕГЭ"
    # Первые два предмета обязательны, из третьей группы достаточно одного.
    missing = [row[key] for key in EXAMS[:2] if subject_name(row[key]) not in taken]
    match = best_third(row, taken)
    reasons = []
    if missing:
        reasons.append("Нет обязательных ЕГЭ: " + ", ".join(missing))
    if not match:
        reasons.append("Нужен один из вариантов: " + row[EXAMS[2]])
    if reasons:
        return False, ". ".join(reasons)
    return True, "Оба обязательных есть. Третий ЕГЭ: " + match


def check_budget(places):
    # Неизвестное число мест и подтверждённый ноль объясняем отдельно.
    if pd.isna(places):
        return False, "Нет данных о бюджетных местах"
    if places <= 0:
        return False, "Бюджетных мест нет"
    return True, f"Бюджетных мест: {places:g}"


def check_paid(places, price, limit):
    if pd.isna(places):
        return False, "Нет данных о платных местах"
    if places <= 0:
        return False, "Платных мест нет"
    if pd.isna(price):
        return limit is None, "Стоимость неизвестна" if limit is None else "Нельзя проверить лимит стоимости"
    if limit is not None and price > limit:
        return False, f"Стоимость {price:g} ₽ выше лимита"
    return True, f"Платных мест: {places:g}. Стоимость: {price:g} ₽ в год"


def filter_programs(data, scores, mode="бюджет", limit=None):
    # Нулевой балл — введённый результат. Пропущенный предмет не учитываем.
    taken = {subject_name(k): v for k, v in scores.items() if pd.notna(v)}
    diagnostics = []
    selected = []
    options = {}
    for index, row in data.iterrows():
        exams, explanation = check_exams(row, taken)
        budget, detail = check_budget(row[PLACES])
        # Ограничение цены действует только на платный вариант.
        variants = []
        if mode != "платное" and budget:
            variants.append("бюджет")
        if mode != "бюджет":
            paid, reason = check_paid(row[PAID], row[PRICE], limit)
            detail = reason if mode == "платное" else detail + ". " + reason
            if paid:
                variants.append("платное")
        options[index] = " / ".join(variants)
        keep = exams and bool(variants)
        if keep:
            selected.append(index)
        diagnostics.append({
            "№": row["№"], "Программа": row[PROGRAM],
            "ЕГЭ": "Да" if exams else "Нет",
            "Бюджет": "Нет данных" if pd.isna(row[PLACES]) else ("Да" if budget else "Нет"),
            "Итог": "Оставить" if keep else "Исключить",
            "Причина": explanation + ". " + detail,
        })
    result = data.loc[selected, DISPLAY + ["Форма обучения", "Категория"]].copy()
    if mode != "бюджет":
        result["Доступная основа"] = [options[i] for i in selected]
        eligible = result["Доступная основа"].str.contains("платное") if selected else pd.Series(False, index=result.index)
        for field in [PAID, PRICE]:
            result[field] = data.loc[selected, field].where(eligible)
        if mode == "платное":
            result = result.drop(columns=PLACES)
    log = pd.DataFrame(diagnostics, columns=["№", "Программа", "ЕГЭ", "Бюджет", "Итог", "Причина"])
    if mode == "платное":
        log = log.drop(columns="Бюджет")
    return result, log
