# harness-integrations

Коннекторы внешних сервисов FAH (P4.2). Сейчас лист содержит Telegram-коннектор `connectors/telegram/send.py` и workflow `integrations / telegram`.

## Telegram

### Контракт события

Workflow запускается событием `repository_dispatch` с типом `harness-event`. Данные события передаются в JSON-объекте `client_payload`:

- `type` — тип события, например `daily_digest` или `publish_dispatched`;
- `title` — короткий заголовок уведомления;
- `detail` — необязательное подробное описание;
- `url` — необязательная ссылка на запуск, задачу или публикацию.

Пример тела API-запроса для ручной отправки:

```json
{
  "event_type": "harness-event",
  "client_payload": {
    "type": "daily_digest",
    "title": "FAH daily",
    "detail": "Цикл завершён",
    "url": "https://example.com/run/1"
  }
}
```

Коннектор формирует текст в порядке `type`/`title`, `detail`, `url` и обрезает его до 3900 символов. Пустые `detail` и `url` в сообщение не попадают; пустой `type` заменяется на `event`. Полный `client_payload` попадает в коннектор через переменную окружения `EVENT_JSON`.

События отправляют workflow `work / notify` и `core / daily`. Тот же контракт используется для ручной проверки доставки.

### Секреты и fail-soft

`TELEGRAM_BOT_TOKEN` и `TELEGRAM_CHAT_ID` читаются только из окружения, которое workflow заполняет из GitHub Secrets. Токен помещается в URL Bot API, но не выводится в stdout или stderr; сетевые ошибки логируются без текста исключения и URL запроса.

При отсутствии секретов или `EVENT_JSON`, а также при некорректном JSON коннектор пропускает отправку и завершается с кодом 0. HTTP 429, любые HTTP 5xx и сетевые ошибки повторяются с backoff (для 429 учитывается `retry_after`, не более 30 секунд). После исчерпания попыток или неretryable HTTP-ответа коннектор также завершается с кодом 0.

Telegram — отдельный downstream-шаг: он не участвует в формировании событий в `work / notify` и `core / daily`, а его результат не используется основным циклом. Поэтому недоступность Telegram приводит только к пропущенному уведомлению и не отменяет уже запущенную работу, не блокирует следующий цикл и не роняет харнес.

### Живая проверка владельцем

После добавления `TELEGRAM_BOT_TOKEN` и `TELEGRAM_CHAT_ID` в secrets репозитория `free-autonomy-harness/harness-integrations` владелец вручную отправляет `repository_dispatch` типа `harness-event` с тестовым `client_payload` и проверяет сообщение в Telegram. До этого шага живая доставка не считается подтверждённой; работа без секретов остаётся fail-soft.

### Локальная проверка

```bash
python3 -m unittest connectors/telegram/test_send.py -q
```

Тесты используют mock для HTTP и sleep, поэтому не требуют секретов и сетевого доступа.
