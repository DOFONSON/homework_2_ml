# Домашнее задание № 2. Микросервис для запросов к LLM

Сервис принимает `POST /ask` на порту `5555`, передаёт запрос как сообщение пользователя в OpenAI Chat Completions API и возвращает текст первого ответа модели.

## Сборка и запуск

Выполните команды из каталога с `Dockerfile`. Создайте `.env` на основе шаблона.

```bash
cp lesson-02/.env.example .env
```

В PowerShell используйте `Copy-Item lesson-02/.env.example .env`.

| Переменная | Значение |
|---|---|
| `API_KEY` | Ключ доступа к API. Для локального сервера без авторизации можно указать `local`. |
| `BASE_URL` | Базовый URL API, например `https://api.openai.com/v1`. Для сервера на хосте Docker Desktop можно указать `http://host.docker.internal:8000/v1`. |
| `MODEL` | Идентификатор модели на выбранном сервере, например `qwen` для конфигурации vLLM с семинара. |

```bash
docker build -t lesson-02-llm .
docker run --rm --name lesson-02-llm -p 5555:5555 --env-file .env lesson-02-llm
```

## Проверка

В другом терминале отправьте запрос.

```bash
curl -X POST http://localhost:5555/ask -H 'Content-Type: application/json' -d '{"query": "почему трава зелёная"}'
```

Команда для PowerShell

```powershell
$body = @{ query = 'почему трава зелёная' } | ConvertTo-Json -Compress
Invoke-RestMethod -Method Post -Uri http://localhost:5555/ask -ContentType 'application/json; charset=utf-8' -Body $body
```

Пример ответа `200 OK`

```json
{"answer": "Трава зелёная благодаря хлорофиллу, который отражает зелёную часть видимого света."}
```

| Код | Причина |
|---|---|
| `422` | Некорректный JSON или поле `query` отсутствует, пустое либо содержит значение другого типа. |
| `502` | Сервер модели недоступен, вернул ошибку или ответ без текста. |
| `504` | Истекло время ожидания сервера модели. |
