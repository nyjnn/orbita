"""Личный маршрут создаётся в памяти, без сохранения анкеты на диск."""
from io import BytesIO
from pathlib import Path
import pandas as pd
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from filters import PROGRAM, PRICE
from explore import strongest


def profile_lines(text):
    """Переносим по ширине шрифта, включая длинные слова без пробелов."""
    row = ""
    for word in text.split():
        candidate = (row + " " + word).strip()
        if pdfmetrics.stringWidth(candidate, "Body", 10) <= 514:
            row = candidate
            continue
        if row:
            yield row
        row = ""
        for char in word:
            if pdfmetrics.stringWidth(row + char, "Body", 10) > 514:
                yield row
                row = ""
            row += char
    if row:
        yield row


def make_route(result, metrics, ranking, scores, mode, weights, profile):
    # Встраиваем шрифты с кириллицей, чтобы документ открывался и на телефоне.
    for face, filename, linux in [("Body", "arial", "DejaVuSans"),
                                  ("Bold", "arialbd", "DejaVuSans-Bold")]:
        path = Path("C:/Windows/Fonts", filename + ".ttf")
        if not path.exists():
            path = Path("/usr/share/fonts/truetype/dejavu", linux + ".ttf")
        if not path.exists():
            raise FileNotFoundError(path)
        if face not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(TTFont(face, str(path)))
    output = BytesIO()
    c = Canvas(output, pagesize=A4)
    c.setTitle("Орбита — мой маршрут поступления")
    ink, violet, muted = "#191A38", "#5640A7", "#47546B"

    def line(x, y, text, size=11, color=ink, face="Body", width=515):
        text = " ".join(str(text).split())
        while size > 9 and pdfmetrics.stringWidth(text, face, size) > width:
            size -= .5
        if pdfmetrics.stringWidth(text, face, size) > width:
            while pdfmetrics.stringWidth(text, face, size) > width - 12:
                text = text[:-1]
            text += "…"
        c.setFillColor(color)
        c.setFont(face, size)
        c.drawString(x, y, text)

    c.setFillColor(ink)
    c.rect(0, 724, 596, 120, fill=1, stroke=0)
    c.setStrokeColor("#ADA0FF")
    c.saveState()
    c.translate(499, 780)
    c.rotate(22)
    for radius in (16, 24, 33):
        c.ellipse(-71, -radius, 71, radius)
    c.setFillColor("#94F3DC")
    c.circle(0, 0, 19, fill=1, stroke=0)
    c.restoreState()
    line(38, 806, "ОРБИТА    /    САМАРСКАЯ ОБЛАСТЬ", 10, "#94F3DC", "Bold")
    line(38, 760, "Мой маршрут поступления", 26, "#FFFFFF", "Bold")
    line(38, 697, f"ЕГЭ    /    {mode.capitalize()}    /    Подходит программ: {len(result)}", 13, violet, "Bold")
    exams = [f"{k}  {v}" for k, v in scores.items()]
    for i in (0, 4):
        line(38, 675-i*4, "   ·   ".join(exams[i:i+4]))
    rows = list(profile_lines(profile.strip() or "Интересы не указаны"))
    top = 642 if len(exams) > 4 else 656
    capacity = 2 if len(exams) > 4 else 3
    if len(rows) > capacity:
        capacity -= 1
        line(38, top - capacity*13, "Продолжение интересов на следующей странице →", 10, violet)
    for i, row in enumerate(rows[:capacity]):
        line(38, top - i*13, row, 10, muted)
    names = {"C": "Запас ЕГЭ", "B": "Бюджетные места", "P": "Цена", "A": "Интересы"}
    line(38, 617, "   ·   ".join(f"{names[k]}  {v}/5" for k, v in weights.items()), 10, violet, "Bold")

    # Берём тот же порядок и те же значения, что и на экране.
    for pos, idx in enumerate(ranking.head(3).index):
        y = 597 - pos*157
        row, m = result.loc[idx], metrics.loc[idx]
        c.setFillColor("#E3F7F1" if not pos else "#F1EFFB")
        c.roundRect(32, y-146, 531, 146, 13, fill=1, stroke=0)
        rating = ranking.at[idx, "Рейтинг"]
        line(48, y-23, f"0{pos+1}    /    {row['Код направления']}", 10, violet, "Bold")
        line(434, y-24, "Нет оценки" if pd.isna(rating) else f"{rating:.2f} / 100", 14, violet, "Bold", 110)
        line(48, y-46, row[PROGRAM], 14, ink, "Bold", 497)
        line(48, y-65, row["Форма обучения"].capitalize() + " · " + row["Вуз"], 10, muted, width=497)
        basis = "бюджет" if mode == "бюджет" else row["Доступная основа"]
        options = []
        if "бюджет" in basis:
            options.append(f"Бюджетных мест: {m['Бюджетных мест']:.0f}")
        if "платное" in basis:
            options.append(f"Платное: {row[PRICE]:,.0f} руб. в год".replace(",", " ")
                           if pd.notna(row[PRICE]) else "Платное обучение, цена неизвестна")
        line(48, y-87, "    ·    ".join(options))
        gap = "Нет подтверждённых данных для расчёта конкурентного запаса"
        if pd.notna(m["Запас"]):
            gap = f"разница с ориентиром {m['Год']:.0f} г. ({m['Ориентир']:.0f}): {m['Запас']:+.0f} б."
        line(48, y-106, f"Сумма ЕГЭ: {m['Сумма ЕГЭ']:.0f}    ·    {gap}", 10, muted, width=497)
        reason = strongest(idx, metrics, weights)
        if reason:
            line(48, y-128, "Главный вклад в рейтинг — " + reason, 11, violet, "Bold", 497)
    line(38, 95, "Перед подачей документов", 14, ink, "Bold")
    line(38, 73, "Проверь на сайтах вузов сроки приёма, требования к ЕГЭ и стоимость обучения.", 10)
    line(38, 44, "Рейтинг отражает твои приоритеты. Он не гарантирует поступление.", 10, muted)
    # При длинном ответе все три рекомендации остаются на первом листе.
    for start in range(capacity, len(rows), 44):
        c.showPage()
        line(38, 790, "ОРБИТА    /    МОИ ИНТЕРЕСЫ", 12, violet, "Bold")
        line(38, 756, "Продолжение анкеты", 20, ink, "Bold")
        for i, row in enumerate(rows[start:start+44]):
            line(38, 724 - i*15, row, 10, ink)
    c.save()
    return output.getvalue()
