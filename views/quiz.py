import streamlit as st

from core.data import QUIZ

st.title("Тест: провери се")
st.markdown(f"{len(QUIZ)} въпроса, по един за всяка ключова идея. След всеки отговор има обяснение.")

score = 0
for i, (q, opts, ok, ex) in enumerate(QUIZ):
    with st.container(border=True):
        ans = st.radio(f"**{i + 1}. {q}**", opts, index=None, key=f"q{i}")
        if ans is not None:
            if opts.index(ans) == ok:
                score += 1
                st.success(f"Вярно. {ex}")
            else:
                st.error(f"Не точно. Верният отговор е „{opts[ok]}“. {ex}")
st.metric("Резултат", f"{score} / {len(QUIZ)}")
if st.button("Започни отначало"):
    for i in range(len(QUIZ)):
        st.session_state.pop(f"q{i}", None)
    st.rerun()
