import pandas as pd
import streamlit as st
from interests import analyze
from filters import DESCRIPTION, PAID, PRICE, FILE, REFERENCE, YEAR, PLACES
from calculations import normalize
from calculations import calculate, rank_programs
from zipfile import BadZipFile
from filters import load_programs, filter_programs, PROGRAM

st.set_page_config(page_title="Выбор программы", layout="wide")
from design import intro, step, card_title
try:
    data = load_programs()
except (OSError, ValueError, BadZipFile) as error:
    st.error(f"Не удалось прочитать базу. Проверь файл Excel рядом с app.py и лист «База программ». {error}")
    st.stop()


# Сохраняем ответы при переходах между экранами Streamlit.
state = st.session_state
state.setdefault("page", 1)
page = state.page
subjects = ["Русский язык", "Профильная математика", "Информатика", "Физика",
                "Обществознание", "История", "Иностранный язык", "География", "Химия", "Биология", "Литература"]
# Streamlit удаляет виджеты скрытого шага. Ответы храним отдельно в сессии.
state.setdefault("answers", {})


def field(key, kind="value"):
    # При входе на шаг задаём сохранённые значения прямо в элементах формы.
    options = {"key": key}
    if key == "answer_limit" or key.removeprefix("answer_") in subjects:
        options["value"] = None
    if key in state.answers:
        saved = state.answers[key]
        options[kind] = saved
    return options


def radio_index(key, choices, fallback=None):
    value = state.answers.get(key)
    return choices.index(value) if value in choices else fallback


def go(page):
    # Запоминаем ответы только при переходе, чтобы значения по умолчанию
    # не менялись при каждом клике на текущем шаге.
    for key in list(state):
        if key.startswith("answer_"):
            state.answers[key] = state[key]
    state.page = page


def navigation(ready=True, title="Дальше →"):
    back, forward = st.columns(2)
    if page > 1:
        back.button("← Назад", on_click=go, args=(page-1,), type="tertiary")
    forward.button(title, disabled=not ready, on_click=go, args=(page+1,), type="primary")
    st.stop()


def tiles(prefix, choices):
    # Галочка и подсветка показывают, какие карточки выбраны.
    columns = st.columns(2)
    selected = []
    for i, (icon, label) in enumerate(choices):
        if columns[i % 2].checkbox(f"{icon}   **{label}**", width="stretch", **field(f"answer_{prefix}{i}")):
            selected.append(label)
    return selected


intro(data, page == 1)
if page <= 5:
    st.progress(page / 5)

if page == 1:
    step(1, "Что тебе нравится делать?")
    st.caption("Выбирай всё, что нравится. Можно и пропустить.")
    state.likes = tiles("like", [
        ("💻", "Писать код и создавать игры"), ("📊", "Искать закономерности в данных"),
        ("🎨", "Придумывать дизайн и рекламу"), ("🤝", "Собирать команду и вести проекты"),
        ("💡", "Придумывать идеи для бизнеса"), ("🔐", "Разбираться в защите данных"),
        ("🩺", "Изучать организм и помогать людям"), ("🧒", "Объяснять новое детям"),
        ("🛠️", "Собирать механизмы и модели"), ("🏙️", "Придумывать здания и города"),
        ("📚", "Изучать языки и историю"), ("🎙️", "Писать тексты и брать интервью"),
        ("🐾", "Заботиться о животных и растениях"), ("🎭", "Играть на сцене и заниматься музыкой"),
        ("⚗️", "Проводить научные опыты"), ("🏅", "Заниматься спортом")])
    navigation()

if page == 2:
    step(2, "Чем ты хочешь заниматься в будущем?")
    st.caption("Выбери всё, что хотелось бы попробовать. Если пока не знаешь, этот шаг можно пропустить.")
    plans = tiles("plan", [
        ("📱", "Разработать приложение"), ("🤖", "Обучить нейросеть"),
        ("🚀", "Запустить своё дело"), ("📈", "Составить финансовый план"),
        ("🎯", "Продвигать бренд"), ("🗓️", "Организовать работу команды"),
        ("🩺", "Лечить людей"), ("📖", "Работать учителем"),
        ("🐶", "Стать ветеринаром"), ("🌱", "Выращивать новые сорта растений"),
        ("✈️", "Проектировать самолёты и спутники"), ("🚆", "Развивать транспорт"),
        ("🏗️", "Строить дома и мосты"), ("🧪", "Исследовать вещества в лаборатории"),
        ("🌍", "Переводить книги и речь"), ("🎤", "Работать журналистом"),
        ("⚖️", "Защищать права людей"), ("💬", "Стать психологом"),
        ("🎨", "Создавать иллюстрации и костюмы"), ("🧭", "Проводить экскурсии")])
    extra = st.text_area("Что ещё тебе интересно? Можно своими словами",
                         placeholder="Например, хочу делать сайты для музыкантов", **field("answer_text"))
    # Передаём в прежнюю модель один текст без эмодзи и новых весов.
    state.profile = ". ".join(state.likes + plans + ([extra.strip()] if extra.strip() else []))
    navigation()

if page == 3:
    step(3, "Какие ЕГЭ ты сдаёшь?")
    basic = "Базовая математика"
    st.caption("Выбери русский язык и ещё хотя бы два экзамена. Базовую математику тоже можно выбрать.")
    chosen = st.multiselect("Предметы ЕГЭ", subjects[:2] + [basic] + subjects[2:], placeholder="Выбери предметы",
                            label_visibility="collapsed", **field("answer_subjects", "default"))
    conflict = basic in chosen and "Профильная математика" in chosen
    if conflict:
        st.warning("Выбери один уровень математики — базовый или профильный.")
    elif basic in chosen:
        st.info("За базовую математику балл вводить не нужно. Она не входит в конкурсную сумму.")
    admission = [subject for subject in chosen if subject != basic]
    if basic in chosen and not conflict and len(admission) < 3:
        st.caption("С русским и ещё одним предметом можно продолжить. Покажем, какой экзамен потребуется дополнительно.")
    if admission:
        st.caption("Укажи баллы от 0 до 100. Если экзамены впереди, введи ожидаемые результаты.")
    columns = st.columns(3)
    scores = {}
    for i, subject in enumerate(admission):
        scores[subject] = columns[i % 3].number_input(subject, 0, 100, step=1,
                                                      **field("answer_" + subject))
    if any(v is not None and not 0 <= v <= 100 for v in scores.values()):
        st.error("Баллы ЕГЭ должны быть от 0 до 100.")
        st.button("← Назад", on_click=go, args=(2,))
        st.stop()
    state.scores = scores
    preview = basic in chosen and len(admission) == 2
    ready = not conflict and "Русский язык" in scores and len(chosen) >= 3
    if ready and not preview and None in scores.values():
        st.caption("Чтобы продолжить, заполни баллы по каждому предмету.")
    navigation(ready and (preview or None not in scores.values()))

scores = state.scores
if page == 5 and len(scores) == 2:
    step(5, "Какой ещё экзамен пригодится?")
    st.write("Твои предметы · " + " и ".join(scores))
    st.caption("Это предварительная подборка. Для каждой программы ниже нужен ещё один экзамен. Рейтинг и запас баллов пока не рассчитываем.")
    if not state.paths:
        st.info("С такими условиями в базе нет программ, где достаточно добавить один экзамен. Попробуй изменить фильтры.")
    for exam, rows in state.paths:
        with st.expander(f"{exam} · {len(rows)}"):
            for _, row in rows.iterrows():
                st.write("**" + row[PROGRAM] + "**")
                st.caption(row["Вуз"] + " · " + row.get("Доступная основа", "бюджет"))
    st.button("← Назад", on_click=go, args=(4,))
    st.button("Изменить предметы ЕГЭ", on_click=go, args=(3,), type="primary")
    st.stop()
if page == 4:
    step(4, "Где и как хочешь учиться?")
    city = st.radio("Город", ["Любой"] + list(data["Город"].dropna().unique()),
                    horizontal=True, key="answer_city", index=radio_index("answer_city", ["Любой"] + list(data["Город"].dropna().unique()), 0))
    categories = st.multiselect("Направления", list(data["Категория"].dropna().unique()),
                                 placeholder="Все направления", **field("answer_categories", "default"))
    forms = ["Любая"] + sorted(data["Форма обучения"].dropna().unique())
    form = st.selectbox("Форма обучения", forms, key="answer_form",
                        index=radio_index("answer_form", forms, forms.index("очная") if "очная" in forms else 0))
    mode = st.radio("Как планируешь учиться?", ["бюджет", "платное", "оба варианта"],
                    horizontal=True, key="answer_mode", index=radio_index("answer_mode", ["бюджет", "платное", "оба варианта"], 0))
    limit = None
    if mode != "бюджет":
        limit = st.number_input("Какой у тебя лимит на год обучения?", min_value=0,
                                step=1000, placeholder="Без ограничения, ₽",
                                **field("answer_limit"))
    if state.get("failed"):
        state.query = None
    subset = data
    if city != "Любой":
        subset = subset[subset["Город"] == city]
    if categories:
        subset = subset[subset["Категория"].isin(categories)]
    if form != "Любая":
        subset = subset[subset["Форма обучения"] == form]
    with st.expander(f"Посмотреть каталог по городу, направлению и форме · {len(subset)}"):
        st.caption("Здесь есть и варианты с неполными данными. Для рейтинга нужны подходящие ЕГЭ и известные места. Дополнительные испытания уточни в вузе.")
        if len(subset):
            idx = st.selectbox("Программа", list(subset.index),
                               format_func=lambda j: f"{data.at[j, PROGRAM]} · {data.at[j, 'Вуз']} · {data.at[j, 'Форма обучения']}")
            st.write(data.at[idx, DESCRIPTION])
            from filters import EXAMS, PLACES
            info = data.loc[idx]
            if info[EXAMS].notna().all():
                st.write("Испытания · " + " + ".join(info[EXAMS]))
            else:
                st.caption("Требования к экзаменам нужно уточнить")
            for key, label in [(PLACES, "Бюджетных мест"), (PAID, "Платных мест"), (PRICE, "Цена за год, ₽")]:
                if pd.notna(info[key]):
                    st.write(f"{label} · {info[key]:.0f}")
            st.caption(info["Примечания"])
    if len(scores) == 2:
        from filters import EXAMS, subject_name
        # Только наличие предметов. Баллы в этом режиме не рассчитываются.
        options = {subject_name(x): x for x in subjects}
        extra = {x.strip() for col in EXAMS for value in subset[col].dropna()
                 for x in value.split("/") if x.strip() and subject_name(x) not in options}
        paths = []
        for exam in subjects[2:] + sorted(extra):
            if exam in scores or subset.empty:
                continue
            matches, _ = filter_programs(subset, dict.fromkeys([*scores, exam], True), mode, limit)
            if not matches.empty:
                paths.append((exam, matches))
        state.paths = sorted(paths, key=lambda pair: -len(pair[1]))
        st.info("На следующем шаге покажем варианты с дополнительным экзаменом. Баллы можно указать позже.")
        navigation()
    # Сравниваем только с конкурсом на выбранную основу обучения.
    subset = subset.copy()
    use_paid = (mode == "платное") | ~subset[PLACES].gt(0)
    if use_paid.any():
        thresholds = pd.read_excel(FILE, sheet_name="Платные ориентиры").set_index("№")
        ids = subset.loc[use_paid, "№"]
        subset.loc[use_paid, REFERENCE] = ids.map(thresholds["Балл"])
        subset.loc[use_paid, YEAR] = ids.map(thresholds["Год"])
    result = filter_programs(subset, scores, mode, limit)[0] if not subset.empty else subset
    if result.empty:
        st.info("Не удалось подтвердить совпадение по предметам и местам. Попробуй другой город, направление или условия оплаты. Предметы можно изменить на шаге 3.")
    else:
        st.caption(f"По предметам и условиям подходят {len(result)} вариантов. Минимальные баллы и дополнительные требования проверь в вузе.")
        state.selection = (result, mode)
        state.pool = subset
        state.cap = limit
    navigation(not result.empty)

result, mode = state.selection
if page == 5:
    # Повторно запускаем модель только при изменении запроса или отбора.
    query = (state.profile, tuple(result.index))
    if state.get("query") != query:
        state.similarity = {}
        state.failed = False
        state.query = query
        if state.profile:
            try:
                with st.spinner("Сравниваем интересы с программами…"):
                    state.similarity = analyze(state.profile, data.loc[result.index, DESCRIPTION])
            except Exception:
                state.failed = True


# Считаем показатели как прежде, без вывода промежуточных таблиц.
metrics = calculate(state.pool.loc[result.index], scores)
criteria = {}
if metrics["Позиция C"].notna().any():
    criteria["C"] = "Хочу иметь запас баллов ЕГЭ"
if mode != "платное" and metrics["Места B"].notna().any():
    criteria["B"] = "Мне важно, чтобы было больше бюджетных мест"
if mode != "бюджет":
    metrics["Цена P"] = 100 - normalize(result[PRICE])
    if metrics["Цена P"].notna().any():
        criteria["P"] = "Хочу меньше платить за обучение"
if state.similarity:
    metrics["Сходство A"] = metrics.index.map(state.similarity)
    criteria["A"] = "Хочу изучать то, что мне интересно"

if page == 5:
    step(5, "Что для тебя важно?")
    if state.failed:
        st.warning("Не удалось сравнить интересы. Можно продолжить без них или вернуться и попробовать снова.")
    if not criteria:
        st.info("Данных для расчёта рейтинга пока нет. Можно посмотреть подходящие программы без баллов.")
    else:
        st.caption("1 — почти не важно, 5 — очень важно")
    priorities = {}
    for code, label in criteria.items():
        priorities[code] = st.radio(label, [1, 2, 3, 4, 5], index=radio_index("answer_weight_" + code, [1, 2, 3, 4, 5]),
                                     horizontal=True, key="answer_weight_" + code)
        if code == "C":
            st.caption("Запас — насколько твои баллы выше проходного балла из базы. Например, 258 против 231 дают запас в 27 баллов.")
    state.priorities = priorities
    navigation(None not in priorities.values(), "Показать подборку →")

weights = state.priorities
ranking = rank_programs(metrics, weights.get("C"), weights.get("B"), weights.get("A"), weights.get("P"))
from explore import portrait, explain, compare, experiment
st.title("Твоя подборка")
portrait(state.profile, weights, metrics, data)
st.caption("Оценка из 100 показывает, насколько программа отвечает твоим приоритетам. Она не гарантирует поступление.")


def show_cards(rows, offset):
    columns = st.columns(len(rows))
    for pos, (idx, row) in enumerate(rows.iterrows()):
        place = offset + pos + 1
        with columns[pos].container(border=True, key=f"pick{place}"):
            card_title(place, result.at[idx, PROGRAM])
            st.caption(result.at[idx, "Вуз"])
            st.caption(data.at[idx, "Категория"] + " · " + data.at[idx, "Форма обучения"])
            notes = data.at[idx, "Примечания"]
            if "суммировать" in notes:
                st.caption("Места общие для конкурсной группы")
            if "английский" in notes:
                st.caption("Уточни допустимый иностранный язык в вузе")
            rating = row["Рейтинг"]
            st.metric("По твоим приоритетам", "Нет данных" if pd.isna(rating) else f"{rating:.2f}")
            basis = "бюджет" if mode == "бюджет" else result.at[idx, "Доступная основа"]
            if "бюджет" in basis:
                st.write(f"Бюджетных мест · {metrics.at[idx, 'Бюджетных мест']:.0f}")
            if "платное" in basis:
                price = result.at[idx, PRICE]
                cost = "цена не указана" if pd.isna(price) else f"{price:,.0f} ₽ в год".replace(",", " ")
                st.write("Платное · " + cost)
            reserve = metrics.at[idx, "Запас"]
            if pd.notna(reserve):
                year = metrics.at[idx, "Год"]
                if reserve == 0:
                    st.write(f"ЕГЭ на уровне ориентира {year:.0f} года")
                else:
                    direction = "выше" if reserve > 0 else "ниже"
                    st.write(f"ЕГЭ {direction} ориентира {year:.0f} года на {abs(reserve):.0f} б.")
            else:
                st.caption("Нет подтверждённых данных для расчёта конкурентного запаса")
            explain(idx, data, metrics, weights)
            if any(pd.isna(row["Вес " + k]) for k in weights):
                st.caption("Оценка по доступным данным")


show_cards(ranking.head(3), 0)
try:
    from route_pdf import make_route
    document = make_route(result, metrics, ranking, scores, mode, weights, state.profile)
    st.download_button("Скачать мой маршрут · PDF", document, "Orbita.pdf",
                       mime="application/pdf", on_click="ignore")
except (ImportError, OSError):
    st.caption("PDF недоступен. Проверь установку ReportLab и системных шрифтов.")
st.button("← Изменить приоритеты", on_click=go, args=(5,), type="tertiary")
if len(ranking) > 3:
    with st.expander(f"Другие варианты ({len(ranking)-3})"):
        pages = list(range(3, len(ranking), 9))
        first = st.selectbox("Места в подборке", pages, format_func=lambda x: f"{x+1}–{min(x+9, len(ranking))}")
        for start in range(first, min(first+9, len(ranking)), 3):
            show_cards(ranking.iloc[start:start+3], start)


experiment(state.pool, result, metrics, scores, subjects, mode, state.cap)
compare(data, result, metrics, ranking, mode)
