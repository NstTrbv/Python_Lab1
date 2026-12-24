# Переговорная на двоих (вариант 2)

Сервис бронирования двух переговорных на один день. Бронь занимает интервал
`[start, end)`, поэтому после встречи 10–12 следующую можно начать в 12.

## Запуск

Нужен Python 3.12. В Windows откройте PowerShell в папке с app.py.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\ruff.exe check .
.\.venv\Scripts\python.exe -m uvicorn app:app
```

Команды для Linux и macOS

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python -m uvicorn app:app
```

Комнаты берутся из `examples/config.json`, другой файл можно указать через
переменную `APP_CONFIG`.

Проверки:

```bash
python -m pytest -q
ruff check .
```

## Пример

Выполнять по порядку на только что запущенном сервере (bash или Git Bash).
В PowerShell удобнее отправить те же данные через http://127.0.0.1:8000/docs.

```bash
URL=http://127.0.0.1:8000
JSON="Content-Type: application/json"

curl -i -X POST $URL/bookings -H "$JSON" -d '{"id":"b1","room":"A","start":10,"end":12}'
# 201 {"id":"b1"}

curl -i -X POST $URL/bookings -H "$JSON" -d '{"id":"b2","room":"A","start":11,"end":12}'
# 409 {"detail":"overlap"}

curl -i -X POST $URL/bookings -H "$JSON" -d '{"id":"b3","room":"A","start":12,"end":13}'
# 201 {"id":"b3"}

curl -i -X POST $URL/bookings -H "$JSON" -d '{"id":"b4","room":"B","start":10,"end":12}'
# 201 {"id":"b4"}

curl -i -X DELETE $URL/bookings/b1
# 204, пустое тело

curl -i -X POST $URL/bookings -H "$JSON" -d '{"id":"b5","room":"A","start":10,"end":12}'
# 201 {"id":"b5"}

curl -i $URL/state
# 200 {"active_ids":["b3","b4","b5"]}
```

## GitHub Actions

- [запуск с ошибкой](https://github.com/NstTrbv/Python_Lab1/actions/runs/51680602505)
- [запуск после исправления](https://github.com/NstTrbv/Python_Lab1/actions/runs/51681191097)
