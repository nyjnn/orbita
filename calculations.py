import pandas as pd
from filters import EXAMS, PLACES, REFERENCE, YEAR, best_third, subject_name


def normalize(values):
    # Минимум и максимум считаем только среди известных значений.
    low, high = values.min(), values.max()
    if pd.isna(low):
        return values.copy()
    if low == high:
        return values.where(values.isna(), 50)
    return (values - low) / (high - low) * 100


def calculate(programs, scores):
    """На вход поступают только программы, прошедшие фильтр."""
    taken = {subject_name(k): v for k, v in scores.items() if pd.notna(v)}
    table = programs[["№"]].copy()
    table["Третий ЕГЭ"] = [best_third(row, taken) for _, row in programs.iterrows()]
    table["Сумма ЕГЭ"] = 0
    for column in (programs[EXAMS[0]], programs[EXAMS[1]], table["Третий ЕГЭ"]):
        table["Сумма ЕГЭ"] += column.map(subject_name).map(taken)

    # Контрольный лист требует и ориентир, и подтверждённый год.
    table["Год"] = programs[YEAR]
    table["Ориентир"] = programs[REFERENCE]
    table["Запас"] = (table["Сумма ЕГЭ"] - table["Ориентир"]).where(table["Год"].notna())
    table["Бюджетных мест"] = programs[PLACES]
    table["Позиция C"] = normalize(table["Запас"])
    table["Места B"] = normalize(table["Бюджетных мест"])
    return table


def rank_programs(metrics, importance_c, importance_b, importance_a=None, importance_p=None):
    """Делим на сумму важностей доступных критериев каждой программы."""
    choices = {"Позиция C": importance_c, "Места B": importance_b,
               "Сходство A": importance_a, "Цена P": importance_p}
    importance = pd.Series({k: v for k, v in choices.items() if v is not None})
    scores = metrics[importance.index]
    available = scores.notna() * importance
    totals = available.sum(axis=1)
    weights = available.div(totals.where(totals > 0), axis=0)
    ranking = metrics[["№"]].copy()
    for field in scores:
        ranking["Вес " + field[-1]] = weights[field].where(scores[field].notna())
    ranking["Рейтинг"] = (scores * weights).sum(axis=1, min_count=1)
    return ranking.sort_values("Рейтинг", ascending=False, kind="stable")
