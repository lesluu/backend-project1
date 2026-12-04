# Служба поддержки

Тема №26: Служба поддержки. Одна фраза: сервис для регистрации и отслеживания обращений клиентов.

| | |
|---|---|
| Главная сущность | Обращение (Ticket) — тема, описание, статус |
| Связанная сущность (1:N) | Ответ (Reply) — будет в лабе 2 |
| Фишка | Фильтрация по статусу и пагинация |
| Стек | Python, Django, Django REST Framework, память |

## Как запустить

```bash

git clone https://github.com/user_name/backend-project1.git
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_admin
python manage.py runserver
```
## Эндпоинты 

| Метод | Путь | Что делает | Ответ |
|---|---|---|---|
| GET | `/health` | Проверка, что сервис жив | 200 `{"status":"ok"}` |
| POST | `/api/tickets` | Создать | 201 и объект с `id`; 400 при ошибке |
| GET | `/api/tickets` | Список | 200 |
| GET | `/api/tickets/{id}` | Получить одну запись | 200; 404 |
| PATCH | `/api/tickets/{id}` | Изменить | 200; 400; 404 |
| DELETE | `/api/tickets/{id}` | Удалить | 204; 404 |
| GET | `/api/tickets/{id}/replies` | Список ответов | 200 |
| POST | `/api/tickets/{id}/replies` | Создать ответ | 201; 409 если обращение закрыто |
| GET | `/api/tickets/stats` | Статистика по ответам | 200 |

## ER-диаграмма

```mermaid
erDiagram
    tickets ||--o{ replies : "имеет"
    tickets {
        int id PK
        varchar subject
        varchar description
        varchar status
    }
    replies {
        int id PK
        int ticket_id FK
        varchar author
        text text
        datetime created_at
    }
```

## Индекс и EXPLAIN

Индекс создан на поле `status` (часто используемый фильтр):

```sql
CREATE INDEX idx_ticket_status ON tickets_ticket (status);
```
Проверка через EXPLAIN:

```sql
EXPLAIN QUERY PLAN SELECT * FROM tickets_ticket WHERE status = 'open';
```
Вывод:

text
(3, 0, 0, 'SEARCH tickets_ticket USING INDEX idx_ticket_status (status=?)')

## Лаба 4 — фронтенд

![Интерфейс](frontend/screenshot.png)

Запуск:
1. Бэкенд: `py manage.py runserver`
2. Фронтенд: `cd frontend && python -m http.server 5500`
3. Открыть http://localhost:5500
