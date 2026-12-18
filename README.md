# Практичексая работа 5

## Запуск через [demo.py](demo.py)

Выполните `python demo.py up`

| Команда | Действие |
|---|---|
| `python demo.py up` | Запускает стенд и регистрирует коннектор, если его ещё нет |
| `python demo.py run` | Выполняет `insert`, `update` и `delete` на новом наборе данных |
| `python demo.py insert` | Добавляет четырёх пользователей и пять заказов |
| `python demo.py update` | Меняет email John Doe и увеличивает количество Product A с 2 до 3 |
| `python demo.py delete` | Удаляет заказ Product E и пользователя Bob Brown |
| `python demo.py down` | Останавливает стенд|
| `python demo.py status` | Проверяет готовность сервисов |
| `python demo.py --help` | Cправка |

## Консольные клиенты


- [Java](src/Spf4.JavaConsumer/) — `cd src/Spf4.JavaConsumer; .\mvnw.cmd compile exec:java`
- [.NET](src/Spf4.NetConsumer/) — `dotnet run --project src/Spf4.NetConsumer`

## Где смотреть результат

- [DBgate](http://127.0.0.1:13001) — таблицы `users` и `orders`.
- [Kafbat UI](http://127.0.0.1:18080) — события в топиках `spf4.public.users` и `spf4.public.orders`.
- [Kafka Connect](http://127.0.0.1:18083/connectors/spf4-postgres/status) — статус коннектора и задачи.
- [Prometheus](http://127.0.0.1:19090) — метрики Kafka Connect.
- [Grafana](http://127.0.0.1:13000/d/spf4-connect/kafka-connect-e28094-spf4) — состояние коннектора и скорость передачи.

В работе над проектом использовались GPT 6.3 Astra и Kimi 3.1 Pro