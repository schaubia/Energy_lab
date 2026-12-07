# ⚡ Енергийна лаборатория (Streamlit)

Интерактивен учебник по енергетика на български и калкулатори за рентабилност: отопление (всички видове термопомпи, газ, дърва, пелети, парно), слънчеви панели с батерия, топла вода, електромобил, всякаква инвестиция и отделен уред.

## Структура

```
app.py                 # входна точка, навигация (st.navigation)
core/
  data.py              # източници, цени по подразбиране, тест, системи за калкулаторите
  finance.py           # паричен поток, срок на изплащане, NPV, IRR
  models.py            # вятър/слънце/ВЕЦ/Карно, диспечер, загуби, честота, merit order
  ui.py                # форматиране, графики, общи цени
views/                 # по един файл на страница
tests/                 # pytest: логика + всяка страница през streamlit AppTest
.streamlit/config.toml # тема (мед + графит)
```

## Стартиране локално

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

Тестове: `pip install pytest && pytest -q`

## Деплой в Streamlit Community Cloud (безплатно)

1. Създай нов GitHub репозиторий и качи съдържанието на тази папка:
   ```bash
   git init && git add . && git commit -m "Energy lab"
   git branch -M main
   git remote add origin https://github.com/<потребител>/energy-lab.git
   git push -u origin main
   ```
2. Влез в <https://share.streamlit.io> с GitHub акаунта си → **Create app** → избери репото, клон `main`, файл `app.py`.
3. В **Advanced settings** избери Python 3.11 или по-нова → **Deploy**. След около минута получаваш публичен адрес `https://<име>.streamlit.app`.

Всеки `git push` обновява приложението автоматично.

### Други варианти
- **Azure App Service / Container Apps**: стартова команда
  `streamlit run app.py --server.port $PORT --server.address 0.0.0.0`.
- **Hugging Face Spaces**: нов Space от тип Streamlit, качваш същите файлове.

## Важно
- Стойностите, които въвеждаш, се пазят само до затваряне на сесията (`st.session_state`). За запазване между посещенията трябва база данни или `st.query_params`.
- Цените на тока (Енерго-Про от 1.07.2026), парното (Топлофикация София) и газа на едро (Булгаргаз, дек. 2026) са реални. Останалите са отбелязани като примерни. Обновяват се в `core/data.py` → `DEFAULT_PRICES`.
- Моделите в учебните страници са опростени нарочно. Сметките са ориентировъчни, не са енергиен одит или финансов съвет.
