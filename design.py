from base64 import b64encode
from pathlib import Path
from html import escape
import streamlit as st


def intro(data, banner=True):
    # Иллюстрация и стили хранятся локально и работают без интернета.
    css = Path(__file__).with_name("design.css").read_text("utf-8-sig")
    st.html(f"<style>{css}</style>")
    st.html(f"""<div class="brand"><b><i>✦</i> Орбита</b>
        <span>Самарская область</span></div>""")
    if not banner:
        return
    rings = "".join(f'<ellipse cx="273" cy="149" rx="{k}" ry="110" />'
                    for k in range(10, 111, 10))
    svg = f"""<svg viewBox="0 0 530 300" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
      <defs><radialGradient id="planet" cx="30%" cy="20%" r="80%">
      <stop stop-color="#b2ffef"/><stop offset=".46" stop-color="#8f8cff"/>
      <stop offset="1" stop-color="#38226e"/></radialGradient></defs>
      <g transform="rotate(-20 273 149)" fill="none" stroke="#dedaff">
      <ellipse cx="273" cy="149" rx="252" ry="73" opacity=".48"/>
      <ellipse cx="273" cy="149" rx="210" ry="53" opacity=".8"/>
      <circle cx="273" cy="149" r="110" fill="url(#planet)" stroke="none"/>
      <g opacity=".28">{rings}</g>
      <path d="M21 149a252 73 0 0 0 504 0M63 149a210 53 0 0 0 420 0"/>
      <circle cx="88" cy="174" r="10" fill="#94f9da"/>
      <circle cx="440" cy="94" r="6" fill="#ffcc90" stroke="none"/>
      </g>
      <path fill="#fff" d="M98 49q0 21 21 21-21 0-21 21 0-21-21-21 21 0 21-21M433 184q0 14 14 14-14 0-14 14 0-14-14-14 14 0 14-14"/>
    </svg>"""
    image = b64encode(svg.encode()).decode()
    st.html(f"""<style>.sky:before{{background-image:url(data:image/svg+xml;base64,{image}) !important}}</style>
    <section class="sky">
    <h1>Куда поступить<br><em>после школы?</em></h1>
    <p>В каталоге {len(data)} программ из {data['Вуз'].nunique()} вузов. Для подбора нужны данные о предметах и местах.</p>
    </section>""")


def step(number, title):
    st.html(f'<div class="step"><span>{number}/5</span>{title}</div>')


def card_title(place, title):
    st.html(f'<div class="rank">{place} МЕСТО</div><div class="program">{escape(title)}</div>')


