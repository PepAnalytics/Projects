"""
Главный файл оптимизированной торговой системы
Версия 2.0 - Профессиональный подход
"""

import sys
import os
from datetime import datetime
import argparse

# Добавление текущей директории в путь
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from trading_analyzer_v2 import OptimizedTradingAnalyzer
from position_manager import PositionManager
from backtester import Backtester
from config import *

def main():
    """Главная функция системы"""
    parser = argparse.ArgumentParser(description='Оптимизированная торговая система v2.0')
    parser.add_argument('--mode', choices=['live', 'backtest', 'analysis'], 
                       default='analysis', help='Режим работы системы')
    parser.add_argument('--pairs', nargs='+', default=MAJOR_PAIRS, 
                       help='Торговые пары')
    parser.add_argument('--capital', type=float, default=10000, 
                       help='Начальный капитал')
    parser.add_argument('--days', type=int, default=30, 
                       help='Количество дней для анализа')
    
    args = parser.parse_args()
    
    print("🚀 ОПТИМИЗИРОВАННАЯ ТОРГОВАЯ СИСТЕМА V2.0")
    print("=" * 60)
    print(f"Режим: {args.mode.upper()}")
    print(f"Пары: {', '.join(args.pairs)}")
    print(f"Капитал: ${args.capital:,.2f}")
    print("=" * 60)
    
    if args.mode == 'analysis':
        run_analysis_mode(args)
    elif args.mode == 'backtest':
        run_backtest_mode(args)
    elif args.mode == 'live':
        run_live_mode(args)

def run_analysis_mode(args):
    """Режим анализа рынка"""
    print("\n📊 ЗАПУСК РЕЖИМА АНАЛИЗА")
    print("-" * 40)
    
    # Создание анализатора
    analyzer = OptimizedTradingAnalyzer()
    
    # Генерация данных
    print("📈 Генерация данных...")
    data = analyzer.generate_sample_data(days=args.days)
    
    # Расчет индикаторов
    print("🔧 Расчет технических индикаторов...")
    for pair in args.pairs:
        if pair in analyzer.data:
            for tf in TIMEFRAMES:
                analyzer.data[pair][tf] = analyzer.calculate_technical_indicators(analyzer.data[pair][tf])
    
    # Генерация сигналов
    print("🎯 Генерация сигналов...")
    signals = analyzer.generate_signals()
    
    # Фильтрация по выбранным парам
    filtered_signals = [s for s in signals if s['pair'] in args.pairs]
    
    # Отображение результатов
    display_signals(filtered_signals)
    
    # Визуализация
    if filtered_signals:
        print("\n📊 Создание визуализации...")
        analyzer.visualize_market_analysis()
    
    # Генерация отчета
    print("\n📋 Генерация отчета...")
    report = analyzer.generate_trading_report()
    
    print("\n✅ Анализ завершен!")

def run_backtest_mode(args):
    """Режим бэктестинга"""
    print("\n🔄 ЗАПУСК РЕЖИМА БЭКТЕСТИНГА")
    print("-" * 40)
    
    # Создание бэктестера
    backtester = Backtester(globals())
    
    # Генерация исторических данных
    print("📊 Генерация исторических данных...")
    historical_data = {}
    for pair in args.pairs:
        historical_data[pair] = backtester.generate_historical_data(
            pair, '2024-01-01', '2024-12-31'
        )
    
    # Генерация сигналов для бэктестинга
    print("📈 Генерация сигналов для бэктестинга...")
    analyzer = OptimizedTradingAnalyzer()
    analyzer.data = historical_data
    
    # Расчет индикаторов
    for pair in args.pairs:
        for tf in TIMEFRAMES:
            analyzer.data[pair][tf] = analyzer.calculate_technical_indicators(analyzer.data[pair][tf])
    
    # Генерация сигналов
    signals = analyzer.generate_signals()
    
    # Запуск бэктестинга
    print("🔄 Запуск бэктестинга...")
    results = backtester.run_backtest(signals, historical_data, args.capital)
    
    # Визуализация результатов
    print("📊 Создание визуализации...")
    backtester.visualize_results()
    
    # Отчет
    print(backtester.generate_report())
    
    # Экспорт результатов
    backtester.export_results()
    
    print("\n✅ Бэктестинг завершен!")

def run_live_mode(args):
    """Режим живой торговли (симуляция)"""
    print("\n⚡ ЗАПУСК РЕЖИМА ЖИВОЙ ТОРГОВЛИ")
    print("-" * 40)
    print("⚠️  ВНИМАНИЕ: Это симуляция! Реальные деньги не используются.")
    
    # Создание компонентов системы
    analyzer = OptimizedTradingAnalyzer()
    position_manager = PositionManager(globals())
    
    # Генерация данных
    print("📊 Инициализация данных...")
    data = analyzer.generate_sample_data(days=args.days)
    
    # Расчет индикаторов
    for pair in args.pairs:
        if pair in analyzer.data:
            for tf in TIMEFRAMES:
                analyzer.data[pair][tf] = analyzer.calculate_technical_indicators(analyzer.data[pair][tf])
    
    # Симуляция торговли
    print("🔄 Симуляция торговли...")
    capital = args.capital
    
    for i in range(10):  # 10 итераций торговли
        print(f"\n--- Итерация {i+1} ---")
        
        # Генерация сигналов
        signals = analyzer.generate_signals()
        filtered_signals = [s for s in signals if s['pair'] in args.pairs]
        
        # Обработка сигналов
        for signal in filtered_signals:
            if signal['signal_level'] in ['strict', 'medium']:
                if position_manager.can_open_position(signal, capital):
                    position_id = position_manager.open_position(signal, capital)
                    if position_id:
                        print(f"✅ Открыта позиция {position_id}")
                        capital = position_manager.positions[position_id]['capital_after']
        
        # Обновление существующих позиций
        for pos_id in list(position_manager.positions.keys()):
            position = position_manager.positions[pos_id]
            # Симуляция изменения цены
            price_change = np.random.normal(0, 0.01)
            current_price = position['entry_price'] * (1 + price_change)
            
            position_manager.update_position(pos_id, current_price)
        
        # Отображение статуса
        summary = position_manager.get_positions_summary()
        print(f"Открытых позиций: {summary['open_positions']}")
        print(f"Дневной P&L: ${summary['daily_pnl']:.2f}")
        print(f"Капитал: ${capital:.2f}")
    
    # Финальный отчет
    print("\n📊 ФИНАЛЬНЫЙ ОТЧЕТ")
    print("-" * 40)
    performance = position_manager.get_performance_metrics()
    
    if performance:
        print(f"Всего сделок: {performance['total_trades']}")
        print(f"Win Rate: {performance['win_rate']:.1%}")
        print(f"Общий P&L: ${performance['total_pnl']:.2f}")
        print(f"Profit Factor: {performance['profit_factor']:.2f}")
    
    print("\n✅ Симуляция завершена!")

def display_signals(signals):
    """Отображение сигналов"""
    if not signals:
        print("❌ Сигналы не найдены")
        return
    
    print(f"\n🎯 НАЙДЕНО {len(signals)} СИГНАЛОВ:")
    print("=" * 80)
    
    # Группировка по уровням
    strict_signals = [s for s in signals if s['signal_level'] == 'strict']
    medium_signals = [s for s in signals if s['signal_level'] == 'medium']
    loose_signals = [s for s in signals if s['signal_level'] == 'loose']
    
    print(f"\n🟢 STRICT СИГНАЛЫ ({len(strict_signals)}):")
    for i, signal in enumerate(strict_signals, 1):
        print(f"{i}. {signal['pair']} - {signal['signal_type']}")
        print(f"   Entry: ${signal['entry_price']:.2f} | SL: ${signal['stop_loss']:.2f} | TP: ${signal['take_profit']:.2f}")
        print(f"   R/R: {signal['quality_metrics']['risk_reward_ratio']:.2f} | Win Rate: {signal['quality_metrics']['win_probability']:.1%}")
        print(f"   Bias: {signal['bias'].upper()} | Liquidity: {signal['quality_metrics']['liquidity'].upper()}")
        print()
    
    print(f"\n🟡 MEDIUM СИГНАЛЫ ({len(medium_signals)}):")
    for i, signal in enumerate(medium_signals, 1):
        print(f"{i}. {signal['pair']} - {signal['signal_type']}")
        print(f"   Entry: ${signal['entry_price']:.2f} | SL: ${signal['stop_loss']:.2f} | TP: ${signal['take_profit']:.2f}")
        print(f"   R/R: {signal['quality_metrics']['risk_reward_ratio']:.2f} | Win Rate: {signal['quality_metrics']['win_probability']:.1%}")
        print()
    
    print(f"\n🔴 LOOSE СИГНАЛЫ ({len(loose_signals)}):")
    for i, signal in enumerate(loose_signals, 1):
        print(f"{i}. {signal['pair']} - {signal['signal_type']}")
        print(f"   Entry: ${signal['entry_price']:.2f} | SL: ${signal['stop_loss']:.2f} | TP: ${signal['take_profit']:.2f}")
        print(f"   R/R: {signal['quality_metrics']['risk_reward_ratio']:.2f} | Win Rate: {signal['quality_metrics']['win_probability']:.1%}")
        print()

if __name__ == "__main__":
    main()
