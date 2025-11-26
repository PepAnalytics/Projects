"""
Анализатор рыночных данных WebSocket
Анализ и визуализация данных в реальном времени
Автор: Аналитик данных
Дата: 2024
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import sqlite3
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import plotly.express as px
import warnings
warnings.filterwarnings('ignore')

class MarketDataAnalyzer:
    """Анализатор рыночных данных"""
    
    def __init__(self, db_path: str = "unified_market_data.db"):
        """Инициализация анализатора"""
        self.db_path = db_path
        self.setup_plotting()
    
    def setup_plotting(self):
        """Настройка стилей графиков"""
        plt.style.use('seaborn-v0_8')
        sns.set_palette("husl")
    
    def get_latest_prices(self, symbol: str = None) -> pd.DataFrame:
        """Получение последних цен"""
        try:
            conn = sqlite3.connect(self.db_path)
            
            if symbol:
                query = '''
                    SELECT symbol, price, volume, change_24h, exchange, timestamp
                    FROM market_data 
                    WHERE symbol = ? AND data_type = 'ticker'
                    ORDER BY timestamp DESC
                    LIMIT 100
                '''
                df = pd.read_sql_query(query, conn, params=(symbol,))
            else:
                query = '''
                    SELECT symbol, price, volume, change_24h, exchange, timestamp
                    FROM market_data 
                    WHERE data_type = 'ticker'
                    AND timestamp > datetime('now', '-1 hour')
                    ORDER BY timestamp DESC
                '''
                df = pd.read_sql_query(query, conn)
            
            conn.close()
            return df
            
        except Exception as e:
            print(f"Ошибка получения данных: {e}")
            return pd.DataFrame()
    
    def calculate_price_correlation(self, symbol1: str, symbol2: str) -> float:
        """Расчет корреляции между двумя символами"""
        try:
            conn = sqlite3.connect(self.db_path)
            
            # Получение данных для первого символа
            query1 = '''
                SELECT price, timestamp
                FROM market_data 
                WHERE symbol = ? AND data_type = 'ticker'
                AND timestamp > datetime('now', '-24 hours')
                ORDER BY timestamp
            '''
            df1 = pd.read_sql_query(query1, conn, params=(symbol1,))
            
            # Получение данных для второго символа
            query2 = '''
                SELECT price, timestamp
                FROM market_data 
                WHERE symbol = ? AND data_type = 'ticker'
                AND timestamp > datetime('now', '-24 hours')
                ORDER BY timestamp
            '''
            df2 = pd.read_sql_query(query2, conn, params=(symbol2,))
            
            conn.close()
            
            if len(df1) > 10 and len(df2) > 10:
                # Интерполяция для выравнивания временных рядов
                df1['timestamp'] = pd.to_datetime(df1['timestamp'])
                df2['timestamp'] = pd.to_datetime(df2['timestamp'])
                
                df1 = df1.set_index('timestamp').resample('1min').mean().interpolate()
                df2 = df2.set_index('timestamp').resample('1min').mean().interpolate()
                
                # Нахождение общего временного окна
                common_index = df1.index.intersection(df2.index)
                
                if len(common_index) > 10:
                    correlation = df1.loc[common_index, 'price'].corr(df2.loc[common_index, 'price'])
                    return correlation
            
            return 0.0
            
        except Exception as e:
            print(f"Ошибка расчета корреляции: {e}")
            return 0.0
    
    def detect_arbitrage_opportunities(self, threshold: float = 0.1) -> List[Dict]:
        """Обнаружение арбитражных возможностей"""
        try:
            conn = sqlite3.connect(self.db_path)
            
            # Получение последних цен с разных бирж
            query = '''
                SELECT symbol, exchange, price, timestamp
                FROM market_data 
                WHERE data_type = 'ticker'
                AND timestamp > datetime('now', '-5 minutes')
                ORDER BY symbol, timestamp DESC
            '''
            
            df = pd.read_sql_query(query, conn)
            conn.close()
            
            # Группировка по символам
            arbitrage_opportunities = []
            
            for symbol in df['symbol'].unique():
                symbol_data = df[df['symbol'] == symbol]
                
                # Получение последних цен с каждой биржи
                latest_prices = {}
                for exchange in symbol_data['exchange'].unique():
                    exchange_data = symbol_data[symbol_data['exchange'] == exchange]
                    if not exchange_data.empty:
                        latest_prices[exchange] = exchange_data.iloc[0]['price']
                
                # Поиск арбитражных возможностей
                if len(latest_prices) >= 2:
                    exchanges = list(latest_prices.keys())
                    prices = list(latest_prices.values())
                    
                    max_price = max(prices)
                    min_price = min(prices)
                    price_diff_pct = (max_price - min_price) / min_price * 100
                    
                    if price_diff_pct > threshold:
                        arbitrage_opportunities.append({
                            'symbol': symbol,
                            'exchanges': exchanges,
                            'prices': latest_prices,
                            'price_difference_pct': price_diff_pct,
                            'arbitrage_profit': max_price - min_price
                        })
            
            # Сортировка по размеру арбитража
            arbitrage_opportunities.sort(key=lambda x: x['price_difference_pct'], reverse=True)
            
            return arbitrage_opportunities
            
        except Exception as e:
            print(f"Ошибка обнаружения арбитража: {e}")
            return []
    
    def analyze_volume_patterns(self, symbol: str) -> Dict:
        """Анализ паттернов объема"""
        try:
            conn = sqlite3.connect(self.db_path)
            
            query = '''
                SELECT volume, timestamp, exchange
                FROM market_data 
                WHERE symbol = ? AND data_type = 'ticker'
                AND timestamp > datetime('now', '-24 hours')
                ORDER BY timestamp
            '''
            
            df = pd.read_sql_query(query, conn, params=(symbol,))
            conn.close()
            
            if df.empty:
                return {}
            
            df['timestamp'] = pd.to_datetime(df['timestamp'])
            df['hour'] = df['timestamp'].dt.hour
            
            # Анализ по часам
            hourly_volume = df.groupby('hour')['volume'].mean()
            
            # Анализ по биржам
            exchange_volume = df.groupby('exchange')['volume'].mean()
            
            # Статистики объема
            volume_stats = {
                'mean_volume': df['volume'].mean(),
                'std_volume': df['volume'].std(),
                'max_volume': df['volume'].max(),
                'min_volume': df['volume'].min(),
                'hourly_pattern': hourly_volume.to_dict(),
                'exchange_distribution': exchange_volume.to_dict()
            }
            
            return volume_stats
            
        except Exception as e:
            print(f"Ошибка анализа объема: {e}")
            return {}
    
    def create_price_chart(self, symbol: str, hours: int = 24):
        """Создание графика цен"""
        try:
            conn = sqlite3.connect(self.db_path)
            
            query = '''
                SELECT price, timestamp, exchange
                FROM market_data 
                WHERE symbol = ? AND data_type = 'ticker'
                AND timestamp > datetime('now', '-{} hours')
                ORDER BY timestamp
            '''.format(hours)
            
            df = pd.read_sql_query(query, conn, params=(symbol,))
            conn.close()
            
            if df.empty:
                print(f"Нет данных для {symbol}")
                return
            
            df['timestamp'] = pd.to_datetime(df['timestamp'])
            
            # Создание графика
            fig, axes = plt.subplots(2, 1, figsize=(15, 10))
            
            # График цен по биржам
            for exchange in df['exchange'].unique():
                exchange_data = df[df['exchange'] == exchange]
                axes[0].plot(exchange_data['timestamp'], exchange_data['price'], 
                           label=f'{exchange.upper()}', linewidth=2)
            
            axes[0].set_title(f'Цены {symbol} за последние {hours} часов', fontsize=16, fontweight='bold')
            axes[0].set_xlabel('Время')
            axes[0].set_ylabel('Цена ($)')
            axes[0].legend()
            axes[0].grid(True, alpha=0.3)
            
            # График объемов
            for exchange in df['exchange'].unique():
                exchange_data = df[df['exchange'] == exchange]
                axes[1].plot(exchange_data['timestamp'], exchange_data['volume'], 
                           label=f'{exchange.upper()}', alpha=0.7)
            
            axes[1].set_title(f'Объемы {symbol} за последние {hours} часов', fontsize=16, fontweight='bold')
            axes[1].set_xlabel('Время')
            axes[1].set_ylabel('Объем')
            axes[1].legend()
            axes[1].grid(True, alpha=0.3)
            
            plt.tight_layout()
            plt.savefig(f'{symbol}_price_chart.png', dpi=300, bbox_inches='tight')
            plt.show()
            
        except Exception as e:
            print(f"Ошибка создания графика: {e}")
    
    def create_correlation_matrix(self, symbols: List[str]):
        """Создание матрицы корреляций"""
        try:
            # Получение данных для всех символов
            all_data = {}
            
            for symbol in symbols:
                df = self.get_latest_prices(symbol)
                if not df.empty:
                    df['timestamp'] = pd.to_datetime(df['timestamp'])
                    df = df.set_index('timestamp').resample('1min')['price'].mean().interpolate()
                    all_data[symbol] = df
            
            if len(all_data) < 2:
                print("Недостаточно данных для корреляционного анализа")
                return
            
            # Создание DataFrame с ценами
            prices_df = pd.DataFrame(all_data)
            
            # Расчет корреляций
            correlation_matrix = prices_df.corr()
            
            # Создание тепловой карты
            plt.figure(figsize=(12, 10))
            sns.heatmap(correlation_matrix, annot=True, cmap='coolwarm', center=0,
                       square=True, fmt='.2f', cbar_kws={'shrink': 0.8})
            plt.title('Матрица корреляций цен', fontsize=16, fontweight='bold')
            plt.tight_layout()
            plt.savefig('correlation_matrix.png', dpi=300, bbox_inches='tight')
            plt.show()
            
        except Exception as e:
            print(f"Ошибка создания матрицы корреляций: {e}")
    
    def create_interactive_dashboard(self, symbols: List[str]):
        """Создание интерактивной дашборды"""
        try:
            # Получение данных
            all_data = []
            for symbol in symbols:
                df = self.get_latest_prices(symbol)
                if not df.empty:
                    all_data.append(df)
            
            if not all_data:
                print("Нет данных для дашборды")
                return
            
            combined_df = pd.concat(all_data, ignore_index=True)
            combined_df['timestamp'] = pd.to_datetime(combined_df['timestamp'])
            
            # Создание интерактивной дашборды
            fig = make_subplots(
                rows=2, cols=2,
                subplot_titles=('Цены по времени', 'Объемы по времени', 
                              'Распределение изменений', 'Топ пар по объему'),
                specs=[[{"secondary_y": False}, {"secondary_y": False}],
                       [{"secondary_y": False}, {"secondary_y": False}]]
            )
            
            # График цен
            for exchange in combined_df['exchange'].unique():
                exchange_data = combined_df[combined_df['exchange'] == exchange]
                fig.add_trace(
                    go.Scatter(x=exchange_data['timestamp'], y=exchange_data['price'],
                             mode='lines', name=f'Цены {exchange.upper()}'),
                    row=1, col=1
                )
            
            # График объемов
            for exchange in combined_df['exchange'].unique():
                exchange_data = combined_df[combined_df['exchange'] == exchange]
                fig.add_trace(
                    go.Scatter(x=exchange_data['timestamp'], y=exchange_data['volume'],
                             mode='lines', name=f'Объемы {exchange.upper()}'),
                    row=1, col=2
                )
            
            # Распределение изменений
            fig.add_trace(
                go.Histogram(x=combined_df['change_24h'], name='Изменения 24h'),
                row=2, col=1
            )
            
            # Топ пар по объему
            volume_by_symbol = combined_df.groupby('symbol')['volume'].mean().sort_values(ascending=True)
            fig.add_trace(
                go.Bar(y=volume_by_symbol.index, x=volume_by_symbol.values, 
                      orientation='h', name='Средний объем'),
                row=2, col=2
            )
            
            fig.update_layout(
                title_text="Интерактивная дашборда рыночных данных",
                showlegend=True,
                height=800
            )
            
            fig.show()
            
        except Exception as e:
            print(f"Ошибка создания дашборды: {e}")
    
    def generate_market_summary(self) -> str:
        """Генерация сводки по рынку"""
        try:
            # Получение последних данных
            df = self.get_latest_prices()
            
            if df.empty:
                return "Нет данных для анализа"
            
            # Группировка по символам
            latest_data = df.groupby('symbol').first().reset_index()
            
            # Статистики
            total_symbols = len(latest_data)
            total_exchanges = df['exchange'].nunique()
            
            # Топ по изменению цены
            top_gainers = latest_data.nlargest(5, 'change_24h')
            top_losers = latest_data.nsmallest(5, 'change_24h')
            
            # Топ по объему
            top_volume = latest_data.nlargest(5, 'volume')
            
            # Арбитражные возможности
            arbitrage_ops = self.detect_arbitrage_opportunities()
            
            summary = f"""
╔══════════════════════════════════════════════════════════════╗
║                    СВОДКА ПО РЫНКУ                          ║
╠══════════════════════════════════════════════════════════════╣
║ ОБЩАЯ СТАТИСТИКА:                                           ║
║ Отслеживаемых пар: {total_symbols}                                    ║
║ Бирж: {total_exchanges}                                            ║
║ Арбитражных возможностей: {len(arbitrage_ops)}                                ║
╠══════════════════════════════════════════════════════════════╣
║ ТОП РОСТА:                                                  ║
            """
            
            for i, (_, row) in enumerate(top_gainers.iterrows(), 1):
                summary += f"║ {i}. {row['symbol']}: +{row['change_24h']:.2f}% ({row['exchange']})                    ║\n"
            
            summary += "╠══════════════════════════════════════════════════════════════╣\n"
            summary += "║ ТОП ПАДЕНИЯ:                                                ║\n"
            
            for i, (_, row) in enumerate(top_losers.iterrows(), 1):
                summary += f"║ {i}. {row['symbol']}: {row['change_24h']:.2f}% ({row['exchange']})                    ║\n"
            
            summary += "╠══════════════════════════════════════════════════════════════╣\n"
            summary += "║ ТОП ПО ОБЪЕМУ:                                              ║\n"
            
            for i, (_, row) in enumerate(top_volume.iterrows(), 1):
                summary += f"║ {i}. {row['symbol']}: {row['volume']:,.0f} ({row['exchange']})                    ║\n"
            
            if arbitrage_ops:
                summary += "╠══════════════════════════════════════════════════════════════╣\n"
                summary += "║ АРБИТРАЖНЫЕ ВОЗМОЖНОСТИ:                                  ║\n"
                
                for i, op in enumerate(arbitrage_ops[:3], 1):
                    summary += f"║ {i}. {op['symbol']}: {op['price_difference_pct']:.2f}% разница                    ║\n"
            
            summary += "╚══════════════════════════════════════════════════════════════╝"
            
            return summary
            
        except Exception as e:
            return f"Ошибка генерации сводки: {e}"

def main():
    """Демонстрация анализатора"""
    print("🔍 ЗАПУСК АНАЛИЗАТОРА РЫНОЧНЫХ ДАННЫХ")
    print("=" * 50)
    
    # Создание анализатора
    analyzer = MarketDataAnalyzer()
    
    # Получение сводки
    print("📊 Генерация сводки по рынку...")
    summary = analyzer.generate_market_summary()
    print(summary)
    
    # Анализ арбитражных возможностей
    print("\n🔍 Поиск арбитражных возможностей...")
    arbitrage_ops = analyzer.detect_arbitrage_opportunities()
    
    if arbitrage_ops:
        print(f"Найдено {len(arbitrage_ops)} арбитражных возможностей:")
        for op in arbitrage_ops[:5]:
            print(f"  {op['symbol']}: {op['price_difference_pct']:.2f}% разница между биржами")
    else:
        print("Арбитражные возможности не найдены")
    
    # Создание графиков
    symbols = ['BTCUSDT', 'ETHUSDT', 'BNBUSDT']
    print(f"\n📈 Создание графиков для {', '.join(symbols)}...")
    
    for symbol in symbols:
        analyzer.create_price_chart(symbol, hours=6)
    
    # Матрица корреляций
    print("\n🔗 Создание матрицы корреляций...")
    analyzer.create_correlation_matrix(symbols)
    
    # Интерактивная дашборда
    print("\n📱 Создание интерактивной дашборды...")
    analyzer.create_interactive_dashboard(symbols)
    
    print("\n✅ Анализ завершен!")

if __name__ == "__main__":
    main()
