# 🔌 WebSocket для Binance и Bybit

Проект для получения данных в реальном времени с криптовалютных бирж Binance и Bybit через WebSocket соединения.

## 🎯 Возможности

### 📊 Сбор данных в реальном времени
- **Тикеры** - цены, объемы, изменения за 24ч
- **Ордербуки** - стакан заявок (bids/asks)
- **Сделки** - информация о торговых операциях
- **Свечи** - OHLCV данные для технического анализа

### 🏦 Поддерживаемые биржи
- **Binance** - крупнейшая криптобиржа
- **Bybit** - популярная фьючерсная биржа
- **Универсальный клиент** - одновременная работа с обеими биржами

### 📈 Анализ данных
- **Корреляционный анализ** между парами
- **Обнаружение арбитража** между биржами
- **Анализ паттернов объема**
- **Интерактивные дашборды**

## 🚀 Быстрый старт

### Установка зависимостей
```bash
pip install -r requirements.txt
```

### Запуск отдельных клиентов
```bash
# Binance WebSocket
python websocket_binance.py

# Bybit WebSocket
python websocket_bybit.py

# Универсальный клиент (обе биржи)
python websocket_unified.py
```

### Анализ данных
```bash
# Анализ собранных данных
python market_analyzer.py
```

## 📁 Структура проекта

```
8_websocket/
├── websocket_binance.py      # Клиент для Binance
├── websocket_bybit.py        # Клиент для Bybit
├── websocket_unified.py      # Универсальный клиент
├── market_analyzer.py        # Анализатор данных
├── requirements.txt          # Зависимости
└── README.md                # Документация
```

## 🔧 Использование

### 1. Базовое подключение к Binance

```python
from websocket_binance import BinanceWebSocketClient

# Создание клиента
client = BinanceWebSocketClient()

# Добавление подписок
client.add_subscription("btcusdt@ticker")
client.add_subscription("btcusdt@depth5@100ms")
client.add_subscription("btcusdt@trade")

# Запуск
client.connect()
```

### 2. Базовое подключение к Bybit

```python
from websocket_bybit import BybitWebSocketClient

# Создание клиента
client = BybitWebSocketClient()

# Добавление подписок
client.add_subscription("tickers.BTCUSDT")
client.add_subscription("orderbook.25.BTCUSDT")
client.add_subscription("publicTrade.BTCUSDT")

# Запуск
client.connect()
```

### 3. Универсальный клиент

```python
from websocket_unified import UnifiedWebSocketClient, Exchange

# Создание универсального клиента
client = UnifiedWebSocketClient()

# Добавление бирж
symbols = ['BTCUSDT', 'ETHUSDT', 'BNBUSDT']
client.add_exchange(Exchange.BINANCE, symbols)
client.add_exchange(Exchange.BYBIT, symbols)

# Запуск всех бирж
client.start_all_exchanges()
```

### 4. Анализ данных

```python
from market_analyzer import MarketDataAnalyzer

# Создание анализатора
analyzer = MarketDataAnalyzer()

# Получение последних цен
prices = analyzer.get_latest_prices('BTCUSDT')

# Поиск арбитража
arbitrage = analyzer.detect_arbitrage_opportunities()

# Создание графиков
analyzer.create_price_chart('BTCUSDT', hours=24)

# Интерактивная дашборда
analyzer.create_interactive_dashboard(['BTCUSDT', 'ETHUSDT'])
```

## 📊 Типы данных

### Тикеры
```json
{
  "symbol": "BTCUSDT",
  "price": 43250.50,
  "volume": 1234567.89,
  "change_24h": 2.45,
  "timestamp": "2024-12-19T10:30:00Z"
}
```

### Ордербук
```json
{
  "symbol": "BTCUSDT",
  "bids": [["43200.00", "1.5"], ["43199.50", "2.1"]],
  "asks": [["43250.00", "1.2"], ["43251.00", "0.8"]]
}
```

### Сделки
```json
{
  "symbol": "BTCUSDT",
  "price": 43225.00,
  "quantity": 0.05,
  "side": "BUY",
  "trade_id": 123456789
}
```

## 🗄️ База данных

Все данные сохраняются в SQLite базу данных:

### Таблицы
- **market_data** - основные рыночные данные
- **orderbook_data** - данные ордербуков
- **trades** - информация о сделках
- **klines** - данные свечей

### Запросы
```sql
-- Последние цены BTC
SELECT * FROM market_data 
WHERE symbol = 'BTCUSDT' AND data_type = 'ticker'
ORDER BY timestamp DESC LIMIT 10;

-- Арбитражные возможности
SELECT symbol, exchange, price, timestamp
FROM market_data 
WHERE data_type = 'ticker' 
AND timestamp > datetime('now', '-5 minutes')
ORDER BY symbol, timestamp DESC;
```

## 📈 Аналитические возможности

### 1. Корреляционный анализ
```python
# Корреляция между BTC и ETH
correlation = analyzer.calculate_price_correlation('BTCUSDT', 'ETHUSDT')
print(f"Корреляция BTC-ETH: {correlation:.3f}")
```

### 2. Обнаружение арбитража
```python
# Поиск арбитражных возможностей
arbitrage_ops = analyzer.detect_arbitrage_opportunities(threshold=0.1)
for op in arbitrage_ops:
    print(f"{op['symbol']}: {op['price_difference_pct']:.2f}% разница")
```

### 3. Анализ объема
```python
# Паттерны объема для BTC
volume_stats = analyzer.analyze_volume_patterns('BTCUSDT')
print(f"Средний объем: {volume_stats['mean_volume']:,.0f}")
```

## 🎨 Визуализация

### Статические графики
- Графики цен по времени
- Анализ объемов
- Матрицы корреляций
- Распределения изменений

### Интерактивные дашборды
- Plotly графики с зумом и фильтрами
- Сравнение бирж в реальном времени
- Топ движущихся пар
- Арбитражные возможности

## ⚙️ Конфигурация

### Настройка подписок
```python
# Binance подписки
binance_streams = [
    "btcusdt@ticker",           # Тикер
    "btcusdt@depth5@100ms",     # Ордербук (5 уровней, 100мс)
    "btcusdt@trade",            # Сделки
    "btcusdt@kline_1m"          # Свечи 1 минута
]

# Bybit подписки
bybit_topics = [
    "tickers.BTCUSDT",          # Тикер
    "orderbook.25.BTCUSDT",     # Ордербук (25 уровней)
    "publicTrade.BTCUSDT",      # Сделки
    "kline.1.BTCUSDT"           # Свечи 1 минута
]
```

### Фильтрация данных
```python
# Только major пары
major_pairs = ['BTCUSDT', 'ETHUSDT', 'BNBUSDT', 'ADAUSDT', 'SOLUSDT']

# Только тикеры (без сделок и ордербуков)
client.add_subscription("btcusdt@ticker")
```

## 🔍 Мониторинг и логирование

### Логи
- Все события записываются в файлы логов
- Уровни: INFO, WARNING, ERROR
- Ротация логов по дням

### Мониторинг соединения
- Автоматическое переподключение
- Обработка ошибок сети
- Статистика сбора данных

## 📊 Примеры использования

### 1. Мониторинг цен в реальном времени
```python
def price_callback(data):
    print(f"BTC: ${data['c']} (Vol: {data['v']})")

client = BinanceWebSocketClient()
client.add_subscription("btcusdt@ticker", price_callback)
client.connect()
```

### 2. Поиск арбитража
```python
# Запуск универсального клиента
client = UnifiedWebSocketClient()
client.add_exchange(Exchange.BINANCE, ['BTCUSDT'])
client.add_exchange(Exchange.BYBIT, ['BTCUSDT'])

# Анализ арбитража
analyzer = MarketDataAnalyzer()
arbitrage = analyzer.detect_arbitrage_opportunities()
```

### 3. Создание торговых сигналов
```python
def trading_signal_callback(data):
    price = float(data['c'])
    volume = float(data['v'])
    
    # Простая логика сигнала
    if volume > 1000000 and price > 43000:
        print(f"🚀 Покупка BTC: ${price}")

client.add_subscription("btcusdt@ticker", trading_signal_callback)
```

## 🚨 Обработка ошибок

### Автоматическое переподключение
- При разрыве соединения клиент автоматически переподключается
- Экспоненциальная задержка между попытками
- Максимум 5 попыток подряд

### Обработка ошибок данных
- Валидация JSON сообщений
- Проверка структуры данных
- Логирование некорректных сообщений

## 📈 Производительность

### Оптимизация
- Асинхронная обработка сообщений
- Батчевая запись в БД
- Индексы для быстрых запросов

### Мониторинг
- Счетчики обработанных сообщений
- Время отклика WebSocket
- Использование памяти

## 🔒 Безопасность

### API ключи
- Для приватных данных требуется API ключ
- Ключи хранятся в переменных окружения
- Никогда не коммитятся в репозиторий

### Ограничения
- Соблюдение лимитов API бирж
- Rate limiting для запросов
- Мониторинг использования

## 📞 Поддержка

При возникновении проблем:
1. Проверьте логи в файлах `*_websocket.log`
2. Убедитесь в стабильности интернет-соединения
3. Проверьте доступность API бирж
4. Обратитесь к документации бирж

## ⚠️ Отказ от ответственности

Этот проект предназначен для образовательных целей. Торговля криптовалютами связана с высоким риском потери средств. Всегда тестируйте код на тестовых данных перед использованием в продакшене.

---

*Версия: 1.0 | Последнее обновление: Декабрь 2024*
