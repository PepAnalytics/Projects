# 🚀 Оптимизированная торговая система v2.0

Профессиональная торговая система с фокусом на качество сигналов и управление рисками.

## 🎯 Ключевые особенности

### ⏰ Оптимизированные таймфреймы
- **Базовый анализ**: 1h и 4h (вместо 1m)
- **Фильтр тренда**: 1d
- **Горизонт удержания**: 4-12 часов
- **Решение проблемы задержек**: больше времени на выставление ордеров

### 🏆 Фокус на ликвидные пары
- **Major пары**: BTC, ETH, SOL, BNB, AVAX, XRP, DOGE
- **Фильтр ликвидности**: только пары с высоким объемом
- **Лучшее исполнение**: стопы и TP срабатывают чище

### 📊 Трехуровневая система сигналов
- **STRICT** (P(win) ≥ 70%, EV > 1.5, R ≥ 2.0) - рекомендуется к торговле
- **MEDIUM** (P(win) ≥ 65%, EV > 1.0, R ≥ 1.5) - торговать с осторожностью  
- **LOOSE** (остальное) - только для наблюдения

### 🧭 Трендовый bias
- **H4/D1 анализ**: определение среднесрочного направления
- **Приоритет сигналов**: LONG при восходящем тренде, SHORT при нисходящем
- **Избегание торговли против тренда**

## 🛠️ Установка и запуск

### Предварительные требования
```bash
pip install pandas numpy matplotlib seaborn plotly scikit-learn scipy
```

### Быстрый старт
```bash
# Анализ рынка
python main.py --mode analysis

# Бэктестинг
python main.py --mode backtest --capital 10000

# Симуляция живой торговли
python main.py --mode live --capital 10000
```

### Расширенные опции
```bash
# Анализ конкретных пар
python main.py --mode analysis --pairs BTCUSDT ETHUSDT SOLUSDT

# Бэктестинг с большим капиталом
python main.py --mode backtest --capital 50000 --days 90
```

## 📁 Структура проекта

```
trading_system_optimized/
├── main.py                    # Главный файл системы
├── trading_analyzer_v2.py     # Анализатор сигналов
├── position_manager.py        # Управление позициями
├── backtester.py             # Модуль бэктестинга
├── config.py                 # Конфигурация системы
└── README.md                 # Документация
```

## ⚙️ Конфигурация

### Основные настройки
```python
# В config.py
MAJOR_PAIRS = ['BTCUSDT', 'ETHUSDT', 'SOLUSDT', 'BNBUSDT', 'AVAXUSDT', 'XRPUSDT', 'DOGEUSDT']
TIMEFRAMES = ['1h', '4h', '1d']

# Уровни сигналов
SIGNAL_LEVELS = {
    'strict': {'min_win_rate': 0.70, 'min_ev': 1.5, 'min_r': 2.0},
    'medium': {'min_win_rate': 0.65, 'min_ev': 1.0, 'min_r': 1.5},
    'loose': {'min_win_rate': 0.55, 'min_ev': 0.5, 'min_r': 1.0}
}
```

### Управление рисками
```python
RISK_MANAGEMENT = {
    'max_risk_per_trade': 0.02,    # 2% на сделку
    'max_daily_risk': 0.06,        # 6% дневной риск
    'max_concurrent_trades': 3,    # Максимум 3 позиции
    'correlation_limit': 0.7       # Лимит корреляции
}
```

## 📊 Примеры использования

### 1. Анализ рынка
```python
from trading_analyzer_v2 import OptimizedTradingAnalyzer

analyzer = OptimizedTradingAnalyzer()
data = analyzer.generate_sample_data(days=30)

# Расчет индикаторов
for pair in analyzer.major_pairs:
    for tf in ['1h', '4h', '1d']:
        analyzer.data[pair][tf] = analyzer.calculate_technical_indicators(analyzer.data[pair][tf])

# Генерация сигналов
signals = analyzer.generate_signals()

# Отображение результатов
for signal in signals:
    if signal['signal_level'] == 'strict':
        print(f"STRICT: {signal['pair']} - {signal['signal_type']}")
        print(f"Entry: ${signal['entry_price']:.2f}")
        print(f"R/R: {signal['quality_metrics']['risk_reward_ratio']:.2f}")
```

### 2. Управление позициями
```python
from position_manager import PositionManager
from config import *

position_manager = PositionManager(globals())

# Проверка возможности открытия позиции
if position_manager.can_open_position(signal, account_balance=10000):
    position_id = position_manager.open_position(signal, 10000)
    print(f"Позиция открыта: {position_id}")

# Обновление позиции
position_manager.update_position(position_id, current_price=51000)
```

### 3. Бэктестинг
```python
from backtester import Backtester
from config import *

backtester = Backtester(globals())

# Генерация исторических данных
historical_data = {}
for pair in ['BTCUSDT', 'ETHUSDT']:
    historical_data[pair] = backtester.generate_historical_data(
        pair, '2024-01-01', '2024-12-31'
    )

# Запуск бэктестинга
results = backtester.run_backtest(signals, historical_data, 10000)

# Визуализация результатов
backtester.visualize_results()
print(backtester.generate_report())
```

## 📈 Ключевые метрики

### Качество сигналов
- **Win Rate**: Процент прибыльных сделок
- **Expected Value (EV)**: Ожидаемая доходность
- **Risk/Reward Ratio**: Соотношение риска к прибыли
- **Liquidity Score**: Оценка ликвидности пары

### Управление рисками
- **Maximum Drawdown**: Максимальная просадка
- **Sharpe Ratio**: Коэффициент Шарпа
- **Profit Factor**: Фактор прибыли
- **Correlation Analysis**: Анализ корреляции позиций

## 🎯 Рекомендации по использованию

### ✅ Что делать
1. **Фокусируйтесь на STRICT сигналах** - они имеют наивысшее качество
2. **Используйте H4/D1 bias** для определения направления торговли
3. **Торгуйте только major пары** для лучшей ликвидности
4. **Используйте лимитные ордера** для снижения комиссий
5. **Удерживайте позиции 4-12 часов** для лучшего R/R

### ❌ Чего избегать
1. **Не торгуйте против тренда** - проверяйте bias
2. **Не открывайте слишком много позиций** - максимум 3 одновременно
3. **Не игнорируйте стоп-лоссы** - они защищают капитал
4. **Не торгуйте на тонких рынках** - избегайте low liquidity пар
5. **Не превышайте дневной лимит риска** - 6% максимум

## 🔧 Настройка под ваши нужды

### Изменение таймфреймов
```python
# В config.py
TIMEFRAMES = ['30m', '1h', '4h']  # Добавить 30m
```

### Добавление новых пар
```python
MAJOR_PAIRS = ['BTCUSDT', 'ETHUSDT', 'SOLUSDT', 'ADAUSDT', 'MATICUSDT']
```

### Настройка уровней сигналов
```python
SIGNAL_LEVELS = {
    'strict': {'min_win_rate': 0.75, 'min_ev': 2.0, 'min_r': 2.5},  # Более строгие
    'medium': {'min_win_rate': 0.70, 'min_ev': 1.5, 'min_r': 2.0},
    'loose': {'min_win_rate': 0.60, 'min_ev': 1.0, 'min_r': 1.5}
}
```

## 📞 Поддержка

При возникновении вопросов или проблем:
1. Проверьте конфигурацию в `config.py`
2. Убедитесь, что все зависимости установлены
3. Проверьте логи выполнения

## ⚠️ Отказ от ответственности

Эта система предназначена для образовательных целей. Торговля на финансовых рынках связана с высоким риском потери средств. Всегда тестируйте стратегии на исторических данных перед использованием реальных средств.

---

*Версия: 2.0 | Последнее обновление: Декабрь 2024*
