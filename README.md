# Marketing Budget Split

Сервис для загрузки CSV с историей маркетинговых кампаний и получения рекомендации по распределению бюджета на следующий период.

## Формат CSV

| Колонка   | Описание                    |
|-----------|-----------------------------|
| date      | Дата (YYYY-MM-DD)           |
| channel   | Канал привлечения           |
| audience  | Объём привлечённой аудитории|
| spend     | Потраченный бюджет          |

## Локальный запуск

```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python scripts/train.py
uvicorn app.main:app --reload --port 8000
```

Откройте http://localhost:8000

## Деплой на Render

1. Создайте репозиторий на GitHub и запушьте проект.
2. На [render.com](https://render.com) → **New** → **Blueprint** (или **Web Service**).
3. Подключите репозиторий.
4. Если через Blueprint — Render подхватит `render.yaml`.
5. Если вручную:
   - **Environment**: Docker
   - **Dockerfile Path**: `./Dockerfile`
   - **Health Check Path**: `/health`
6. После деплоя URL будет вида `https://marketing-budget-split-xxxx.onrender.com`.

> Free tier: сервис «засыпает» после простоя, первый запрос может занять 30–60 сек.

## API

- `GET /` — веб-интерфейс
- `GET /health` — проверка работоспособности
- `GET /api/sample-csv` — скачать пример данных
- `POST /api/predict` — загрузить CSV (multipart `file`), получить JSON со сплитом
