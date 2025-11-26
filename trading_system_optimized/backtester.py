"""
Модуль бэктестинга для оптимизированной торговой системы
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from datetime import datetime, timedelta
from typing import Dict, List, Tuple
import json

class Backtester:
    """Класс для бэктестинга торговой системы"""
    
    def __init__(self, config: Dict):
        """Инициализация бэктестера"""
        self.config = config
        self.results = {}
        self.trades = []
        self.equity_curve = []
        self.drawdowns = []
        
    def generate_historical_data(self, pair: str, start_date: str, end_date: str) -> Dict:
        """Генерация исторических данных для бэктестинга"""
        start = pd.to_datetime(start_date)
        end = pd.to_datetime(end_date)
        
        # Создание временных рядов для разных таймфреймов
        data = {}
        
        for tf in ['1h', '4h', '1d']:
            if tf == '1h':
                periods = int((end - start).total_seconds() / 3600)
                freq = '1H'
            elif tf == '4h':
                periods = int((end - start).total_seconds() / (4 * 3600))
                freq = '4H'
            else:  # 1d
                periods = int((end - start).days)
                freq = '1D'
            
            # Генерация реалистичных ценовых данных
            np.random.seed(hash(pair + tf) % 2**32)
            
            # Базовые параметры
            base_price = 50000 if 'BTC' in pair else 3000 if 'ETH' in pair else 100
            volatility = 0.02 if tf == '1h' else 0.03 if tf == '4h' else 0.04
            
            # Создание тренда
            trend = np.linspace(0, 0.1, periods)  # 10% общий рост
            noise = np.random.normal(0, volatility, periods)
            
            # Генерация цен
            log_returns = trend + noise
            prices = [base_price]
            
            for ret in log_returns[1:]:
                new_price = prices[-1] * np.exp(ret)
                prices.append(max(new_price, 1))
            
            # Создание OHLCV данных
            ohlcv_data = []
            timestamps = pd.date_range(start, periods=periods, freq=freq)
            
            for i, (timestamp, price) in enumerate(zip(timestamps, prices)):
                # Создание реалистичных OHLC
                high_factor = np.random.uniform(1.001, 1.02)
                low_factor = np.random.uniform(0.98, 0.999)
                
                high = price * high_factor
                low = price * low_factor
                open_price = prices[i-1] if i > 0 else price
                close_price = price
                
                # Объем (зависит от волатильности)
                base_volume = 10000
                volume = base_volume * (1 + abs(noise[i]) * 10)
                
                ohlcv_data.append({
                    'timestamp': timestamp,
                    'open': open_price,
                    'high': high,
                    'low': low,
                    'close': close_price,
                    'volume': volume
                })
            
            data[tf] = pd.DataFrame(ohlcv_data)
        
        return data
    
    def run_backtest(self, signals: List[Dict], historical_data: Dict, 
                    initial_capital: float = 10000) -> Dict:
        """Запуск бэктестинга"""
        print("🔄 Запуск бэктестинга...")
        
        capital = initial_capital
        max_capital = initial_capital
        max_drawdown = 0
        
        self.equity_curve = [{'timestamp': None, 'capital': initial_capital, 'drawdown': 0}]
        
        # Симуляция торговли
        for signal in signals:
            pair = signal['pair']
            if pair not in historical_data:
                continue
            
            # Получение исторических данных для пары
            h1_data = historical_data[pair]['1h']
            
            # Найти время входа
            entry_time = signal['timestamp']
            entry_idx = h1_data[h1_data['timestamp'] <= entry_time].index[-1]
            
            # Симуляция удержания позиции
            hold_hours = np.random.randint(4, 13)  # 4-12 часов
            exit_idx = min(entry_idx + hold_hours, len(h1_data) - 1)
            
            if exit_idx <= entry_idx:
                continue
            
            # Получение цен
            entry_price = signal['entry_price']
            exit_price = h1_data.iloc[exit_idx]['close']
            
            # Расчет P&L
            if signal['signal_type'] == 'LONG':
                pnl = (exit_price - entry_price) / entry_price
            else:
                pnl = (entry_price - exit_price) / entry_price
            
            # Применение комиссий
            commission = self.config['COMMISSION_SETTINGS']['taker_fee'] * 2  # Вход и выход
            pnl_after_fees = pnl - commission
            
            # Обновление капитала
            position_size = capital * 0.1  # 10% от капитала на сделку
            capital_change = position_size * pnl_after_fees
            capital += capital_change
            
            # Обновление максимального капитала и просадки
            if capital > max_capital:
                max_capital = capital
            
            current_drawdown = (max_capital - capital) / max_capital
            max_drawdown = max(max_drawdown, current_drawdown)
            
            # Запись сделки
            trade = {
                'pair': pair,
                'signal_type': signal['signal_type'],
                'entry_price': entry_price,
                'exit_price': exit_price,
                'entry_time': h1_data.iloc[entry_idx]['timestamp'],
                'exit_time': h1_data.iloc[exit_idx]['timestamp'],
                'pnl_pct': pnl_after_fees,
                'pnl_abs': capital_change,
                'capital_after': capital,
                'signal_level': signal['signal_level'],
                'hold_hours': hold_hours
            }
            
            self.trades.append(trade)
            
            # Обновление кривой капитала
            self.equity_curve.append({
                'timestamp': h1_data.iloc[exit_idx]['timestamp'],
                'capital': capital,
                'drawdown': current_drawdown
            })
        
        # Расчет итоговых метрик
        self.results = self._calculate_metrics(initial_capital, capital, max_drawdown)
        
        return self.results
    
    def _calculate_metrics(self, initial_capital: float, final_capital: float, 
                          max_drawdown: float) -> Dict:
        """Расчет метрик производительности"""
        if not self.trades:
            return {}
        
        total_return = (final_capital - initial_capital) / initial_capital
        
        # Базовые метрики
        total_trades = len(self.trades)
        winning_trades = len([t for t in self.trades if t['pnl_pct'] > 0])
        losing_trades = len([t for t in self.trades if t['pnl_pct'] < 0])
        
        win_rate = winning_trades / total_trades if total_trades > 0 else 0
        
        # P&L метрики
        pnls = [t['pnl_pct'] for t in self.trades]
        avg_win = np.mean([t['pnl_pct'] for t in self.trades if t['pnl_pct'] > 0]) if winning_trades > 0 else 0
        avg_loss = np.mean([t['pnl_pct'] for t in self.trades if t['pnl_pct'] < 0]) if losing_trades > 0 else 0
        
        # Profit Factor
        gross_profit = sum([t['pnl_abs'] for t in self.trades if t['pnl_abs'] > 0])
        gross_loss = abs(sum([t['pnl_abs'] for t in self.trades if t['pnl_abs'] < 0]))
        profit_factor = gross_profit / gross_loss if gross_loss > 0 else float('inf')
        
        # Sharpe Ratio (упрощенный)
        if len(pnls) > 1:
            sharpe_ratio = np.mean(pnls) / np.std(pnls) * np.sqrt(252) if np.std(pnls) > 0 else 0
        else:
            sharpe_ratio = 0
        
        # Анализ по уровням сигналов
        signal_analysis = {}
        for level in ['strict', 'medium', 'loose']:
            level_trades = [t for t in self.trades if t['signal_level'] == level]
            if level_trades:
                level_pnls = [t['pnl_pct'] for t in level_trades]
                signal_analysis[level] = {
                    'count': len(level_trades),
                    'win_rate': len([t for t in level_trades if t['pnl_pct'] > 0]) / len(level_trades),
                    'avg_pnl': np.mean(level_pnls),
                    'total_pnl': sum([t['pnl_abs'] for t in level_trades])
                }
        
        return {
            'initial_capital': initial_capital,
            'final_capital': final_capital,
            'total_return': total_return,
            'total_trades': total_trades,
            'winning_trades': winning_trades,
            'losing_trades': losing_trades,
            'win_rate': win_rate,
            'avg_win': avg_win,
            'avg_loss': avg_loss,
            'profit_factor': profit_factor,
            'max_drawdown': max_drawdown,
            'sharpe_ratio': sharpe_ratio,
            'signal_analysis': signal_analysis
        }
    
    def visualize_results(self):
        """Визуализация результатов бэктестинга"""
        if not self.trades:
            print("❌ Нет данных для визуализации")
            return
        
        fig, axes = plt.subplots(2, 2, figsize=(16, 12))
        
        # 1. Кривая капитала
        equity_df = pd.DataFrame(self.equity_curve)
        if not equity_df.empty:
            axes[0, 0].plot(equity_df['timestamp'], equity_df['capital'], linewidth=2)
            axes[0, 0].set_title('Кривая капитала')
            axes[0, 0].set_ylabel('Капитал ($)')
            axes[0, 0].grid(True, alpha=0.3)
        
        # 2. Распределение P&L
        pnls = [t['pnl_pct'] for t in self.trades]
        axes[0, 1].hist(pnls, bins=30, alpha=0.7, edgecolor='black')
        axes[0, 1].axvline(x=0, color='red', linestyle='--')
        axes[0, 1].set_title('Распределение P&L')
        axes[0, 1].set_xlabel('P&L (%)')
        axes[0, 1].set_ylabel('Частота')
        axes[0, 1].grid(True, alpha=0.3)
        
        # 3. Анализ по уровням сигналов
        signal_data = []
        for level in ['strict', 'medium', 'loose']:
            level_trades = [t for t in self.trades if t['signal_level'] == level]
            if level_trades:
                win_rate = len([t for t in level_trades if t['pnl_pct'] > 0]) / len(level_trades)
                avg_pnl = np.mean([t['pnl_pct'] for t in level_trades])
                signal_data.append({'level': level, 'win_rate': win_rate, 'avg_pnl': avg_pnl})
        
        if signal_data:
            signal_df = pd.DataFrame(signal_data)
            x = range(len(signal_df))
            axes[1, 0].bar(x, signal_df['win_rate'], alpha=0.7, label='Win Rate')
            axes[1, 0].set_xticks(x)
            axes[1, 0].set_xticklabels(signal_df['level'])
            axes[1, 0].set_title('Win Rate по уровням сигналов')
            axes[1, 0].set_ylabel('Win Rate')
            axes[1, 0].grid(True, alpha=0.3)
        
        # 4. Кумулятивная прибыль
        cumulative_pnl = np.cumsum([t['pnl_abs'] for t in self.trades])
        axes[1, 1].plot(cumulative_pnl, linewidth=2)
        axes[1, 1].set_title('Кумулятивная прибыль')
        axes[1, 1].set_xlabel('Номер сделки')
        axes[1, 1].set_ylabel('Кумулятивный P&L ($)')
        axes[1, 1].grid(True, alpha=0.3)
        
        plt.tight_layout()
        plt.savefig('backtest_results.png', dpi=300, bbox_inches='tight')
        plt.show()
    
    def generate_report(self) -> str:
        """Генерация отчета о бэктестинге"""
        if not self.results:
            return "❌ Нет результатов для отчета"
        
        report = f"""
╔══════════════════════════════════════════════════════════════╗
║                    ОТЧЕТ О БЭКТЕСТИНГЕ                      ║
╠══════════════════════════════════════════════════════════════╣
║ ОБЩИЕ РЕЗУЛЬТАТЫ:                                           ║
║ Начальный капитал: ${self.results['initial_capital']:,.2f}                    ║
║ Финальный капитал: ${self.results['final_capital']:,.2f}                    ║
║ Общая доходность: {self.results['total_return']:.2%}                        ║
║ Максимальная просадка: {self.results['max_drawdown']:.2%}                    ║
╠══════════════════════════════════════════════════════════════╣
║ ТОРГОВЫЕ МЕТРИКИ:                                           ║
║ Всего сделок: {self.results['total_trades']}                                ║
║ Прибыльных: {self.results['winning_trades']} ({self.results['win_rate']:.1%})                    ║
║ Убыточных: {self.results['losing_trades']} ({1-self.results['win_rate']:.1%})                    ║
║ Средний выигрыш: {self.results['avg_win']:.2%}                            ║
║ Средний проигрыш: {self.results['avg_loss']:.2%}                          ║
║ Profit Factor: {self.results['profit_factor']:.2f}                        ║
║ Sharpe Ratio: {self.results['sharpe_ratio']:.2f}                          ║
╠══════════════════════════════════════════════════════════════╣
║ АНАЛИЗ ПО УРОВНЯМ СИГНАЛОВ:                                 ║
        """
        
        for level, analysis in self.results['signal_analysis'].items():
            report += f"║ {level.upper()}: {analysis['count']} сделок, "
            report += f"WR: {analysis['win_rate']:.1%}, "
            report += f"P&L: {analysis['avg_pnl']:.2%}                    ║\n"
        
        report += "╚══════════════════════════════════════════════════════════════╝"
        
        return report
    
    def export_results(self, filename: str = None):
        """Экспорт результатов"""
        if filename is None:
            filename = f"backtest_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        
        data = {
            'results': self.results,
            'trades': self.trades,
            'equity_curve': self.equity_curve,
            'export_time': datetime.now().isoformat()
        }
        
        with open(filename, 'w') as f:
            json.dump(data, f, indent=2, default=str)
        
        print(f"💾 Результаты экспортированы в {filename}")

def main():
    """Демонстрация бэктестера"""
    from config import *
    
    # Создание бэктестера
    backtester = Backtester(globals())
    
    # Генерация тестовых данных
    print("📊 Генерация исторических данных...")
    historical_data = {}
    for pair in MAJOR_PAIRS[:3]:  # Тестируем только первые 3 пары
        historical_data[pair] = backtester.generate_historical_data(
            pair, '2024-01-01', '2024-12-31'
        )
    
    # Генерация тестовых сигналов
    print("📈 Генерация тестовых сигналов...")
    test_signals = []
    for pair in MAJOR_PAIRS[:3]:
        for i in range(10):  # 10 сигналов на пару
            test_signals.append({
                'pair': pair,
                'signal_type': 'LONG' if i % 2 == 0 else 'SHORT',
                'entry_price': 50000 + np.random.normal(0, 1000),
                'stop_loss': 49000 + np.random.normal(0, 1000),
                'take_profit': 52000 + np.random.normal(0, 1000),
                'signal_level': np.random.choice(['strict', 'medium', 'loose']),
                'timestamp': datetime.now() - timedelta(days=np.random.randint(1, 30))
            })
    
    # Запуск бэктестинга
    results = backtester.run_backtest(test_signals, historical_data, 10000)
    
    # Визуализация и отчет
    backtester.visualize_results()
    print(backtester.generate_report())
    
    # Экспорт результатов
    backtester.export_results()

if __name__ == "__main__":
    main()
