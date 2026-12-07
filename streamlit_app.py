"""Енергийна лаборатория – Streamlit версия.

Стартиране:  streamlit run app.py
"""
import streamlit as st

st.set_page_config(page_title="Енергийна лаборатория", page_icon="⚡", layout="wide")

pages = {
    "Учи": [
        st.Page("views/home.py", title="Основи и преобразувател", icon="⚡", default=True),
        st.Page("views/atlas.py", title="Атлас на източниците", icon="🗺️"),
        st.Page("views/lab.py", title="Лаборатория", icon="🧪"),
        st.Page("views/dispatch.py", title="Игра „Диспечер“", icon="🎛️"),
        st.Page("views/grid.py", title="Пренос и мрежи", icon="🔌"),
        st.Page("views/market.py", title="Цената на тока", icon="💶"),
        st.Page("views/bulgaria.py", title="България", icon="🇧🇬"),
        st.Page("views/quiz.py", title="Тест", icon="✅"),
    ],
    "Смятай": [
        st.Page("views/calculators.py", title="Твоите сметки", icon="🧮"),
    ],
}
st.navigation(pages).run()
