"""
Конфигурация оптимизированной торговой системы
"""

# Основные настройки
MAJOR_PAIRS = ['BTCUSDT', 'ETHUSDT', 'SOLUSDT', 'BNBUSDT', 'AVAXUSDT', 'XRPUSDT', 'DOGEUSDT']
TIMEFRAMES = ['1h', '4h', '1d']

# Настройки сигналов
SIGNAL_LEVELS = {
    'strict': {
        'min_win_rate': 0.70,
        'min_ev': 1.5,
        'min_r': 2.0,
        'liquidity': 'major',
        'description': 'Высокое качество - рекомендуется к торговле'
    },
    'medium': {
        'min_win_rate': 0.65,
        'min_ev': 1.0,
        'min_r': 1.5,
        'liquidity': 'mid',
        'description': 'Среднее качество - торговать с осторожностью'
    },
    'loose': {
        'min_win_rate': 0.55,
        'min_ev': 0.5,
        'min_r': 1.0,
        'liquidity': 'any',
        'description': 'Низкое качество - только для наблюдения'
    }
}

# Настройки управления позицией
POSITION_MANAGEMENT = {
    'entry_allocation': 0.5,  # 50% на вход
    'tp1_allocation': 0.25,   # 25% на первый TP
    'tp2_allocation': 0.25,   # 25% на второй TP
    'tp_levels': [1.0, 2.0, 3.0],  # Уровни TP (в R)
    'max_hold_hours': 12,     # Максимальное время удержания
    'min_hold_hours': 4       # Минимальное время удержания
}

# Настройки фильтров
FILTERS = {
    'only_major_pairs': True,     # Только major пары
    'min_volume_24h': 10000000,   # Минимальный объем за 24ч
    'max_spread_pct': 0.1,        # Максимальный спред в %
    'min_liquidity_score': 0.7    # Минимальный score ликвидности
}

# Настройки комиссий
COMMISSION_SETTINGS = {
    'taker_fee': 0.001,      # 0.1% тейкерская комиссия
    'maker_fee': 0.0005,     # 0.05% мейкерская комиссия
    'prefer_limit_orders': True,  # Предпочитать лимитные ордера
    'min_profit_after_fees': 0.002  # Минимальная прибыль после комиссий
}

# Настройки риск-менеджмента
RISK_MANAGEMENT = {
    'max_risk_per_trade': 0.02,    # Максимальный риск на сделку (2%)
    'max_daily_risk': 0.06,        # Максимальный дневной риск (6%)
    'max_concurrent_trades': 3,    # Максимальное количество одновременных сделок
    'correlation_limit': 0.7       # Лимит корреляции между позициями
}

# Настройки уведомлений
NOTIFICATIONS = {
    'enable_alerts': True,
    'strict_signals_only': True,   # Уведомления только для strict сигналов
    'telegram_enabled': False,
    'email_enabled': False,
    'webhook_url': None
}

# Настройки бэктестинга
BACKTEST_SETTINGS = {
    'start_date': '2024-01-01',
    'end_date': '2024-12-31',
    'initial_capital': 10000,
    'slippage': 0.0005,           # 0.05% проскальзывание
    'commission': 0.001           # 0.1% комиссия
}

# Настройки визуализации
VISUALIZATION = {
    'show_decision_cards': True,
    'show_bias_analysis': True,
    'show_quality_metrics': True,
    'save_charts': True,
    'chart_style': 'seaborn-v0_8'
}
