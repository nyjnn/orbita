"""Пояснения и эксперименты с ответами без изменения исходной анкеты."""
import pandas as pd
import streamlit as st
from filters import PROGRAM, EXAMS, DESCRIPTION, SUMMARY, PRICE, PAID, filter_programs
from calculations import calculate


def portrait(profile, weights, metrics, data):
    names = {"C": "запас баллов ЕГЭ", "B": "бюджетные места",
             "A": "интерес к предметам", "P": "стоимость обучения"}
    with st.container(key="portrait"):
        st.caption("ТВОЙ ПРОФИЛЬ   ✦   " + str(len(metrics)) + " ПРОГРАММ В ПОДБОРКЕ")
        if weights:
            top = [names[k] for k, v in weights.items() if v == max(weights.values())]
            st.subheader("В приоритете — " + ", ".join(top))
        if profile:
            st.text(profile)
        if "Сходство A" in metrics and metrics["Сходство A"].notna().any():
            best = metrics["Сходство A"].idxmax()
            st.write("Ближе всего к твоим интересам по описанию — **" + data.at[best, PROGRAM] + "**.")


def strongest(idx, metrics, weights):
    labels = {"C": ("Позиция C", "запас баллов"), "B": ("Места B", "бюджетные места"),
              "P": ("Цена P", "стоимость"), "A": ("Сходство A", "сходство с интересами")}
    # Знаменатель у всех вкладов в одной программе одинаковый.
    parts = {label: weights[k] * metrics.at[idx, col] for k, (col, label) in labels.items()
             if k in weights and pd.notna(metrics.at[idx, col])}
    if parts and max(parts.values()) > 0:
        return ", ".join(k for k in parts if parts[k] == max(parts.values()))
    return ""


def explain(idx, data, metrics, weights):
    reason = strongest(idx, metrics, weights)
    if reason:
        st.write("Главный вклад в рейтинг — " + reason)
    with st.expander("Что здесь изучают?"):
        description = data.at[idx, SUMMARY]
        st.write(description if pd.notna(description) else "О направлении · " + data.at[idx, DESCRIPTION])


def compare(data, result, metrics, ranking, mode):
    if len(result) < 2:
        return
    with st.expander("Сравнить программы"):
        selected = st.multiselect("Выбери две или три программы", list(ranking.index),
                                  format_func=lambda i: f"{data.at[i, PROGRAM]} · {data.at[i, 'Вуз']} · {data.at[i, 'Форма обучения']}",
                                  max_selections=3, placeholder="Выбрать программы")
        if len(selected) < 2:
            return
        for column, idx in zip(st.columns(len(selected)), selected):
            r, m = result.loc[idx], metrics.loc[idx]
            with column.container(border=True):
                st.markdown("**" + r[PROGRAM] + "**")
                st.caption(data.at[idx, "Город"] + " · " + r["Вуз"])
                st.write("ЕГЭ · " + ", ".join([data.at[idx, EXAMS[0]], data.at[idx, EXAMS[1]], m["Третий ЕГЭ"]]))
                basis = "бюджет" if mode == "бюджет" else r["Доступная основа"]
                if "бюджет" in basis:
                    st.write(f"Бюджетных мест · {m['Бюджетных мест']:.0f}")
                if "платное" in basis:
                    cost = f"{r[PRICE]:,.0f} ₽/год".replace(",", " ") if pd.notna(r[PRICE]) else "цена неизвестна"
                    st.write(f"Платных мест · {r[PAID]:.0f} · {cost}")
                if pd.notna(m["Запас"]):
                    st.write(f"Запас · {m['Запас']:+.0f} б. к ориентиру {m['Год']:.0f} г.")
                else:
                    st.caption("Нет подтверждённых данных для расчёта конкурентного запаса")
                if pd.notna(m.get("Сходство A")):
                    st.write(f"Сходство интересов · {m['Сходство A']:.1f} из 100")


def experiment(data, result, metrics, scores, subjects, mode, limit):
    with st.expander("А что, если изменить ЕГЭ?"):
        st.caption("Проверь, какие программы добавятся и как изменится запас баллов. Твоя анкета и рейтинг сохранятся.")
        subject = st.selectbox("Какой предмет меняем или добавляем?", subjects,
                               format_func=lambda s: s if s in scores else s + " · добавить")
        value = st.slider("Предполагаемый балл", 0, 100, scores.get(subject, 80))
        changed = dict(scores)
        changed[subject] = value
        after, _ = filter_programs(data, changed, mode, limit)
        updated = calculate(data.loc[after.index], changed)
        added = after.index.difference(result.index)
        st.subheader(f"Подходящих программ   {len(result)} → {len(after)}")
        for idx in added:
            st.write("✨ **" + after.at[idx, PROGRAM] + "** · " + after.at[idx, "Вуз"])
        delta = updated["Запас"].reindex(metrics.index) - metrics["Запас"]
        changes = delta.dropna()
        changes = changes[changes != 0]
        if not changes.empty:
            st.write("**Как изменится запас относительно ориентира вуза**")
            for idx in changes.index:
                st.write(f"{result.at[idx, PROGRAM]} · {metrics.at[idx, 'Запас']:+.0f} → {updated.at[idx, 'Запас']:+.0f} б.")
        elif not len(added):
            st.caption("Список программ и известные запасы баллов не меняются.")
