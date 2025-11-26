"""
Универсальный WebSocket клиент для Binance и Bybit
Объединенный интерфейс для работы с обеими биржами
Автор: Аналитик данных
Дата: 2024
"""

import websocket
import json
import threading
import time
import logging
from datetime import datetime
import pandas as pd
import sqlite3
from typing import Dict, List, Callable, Optional
import signal
import sys
from dataclasses import dataclass
from enum import Enum

class Exchange(Enum):
    """Перечисление бирж"""
    BINANCE = "binance"
    BYBIT = "bybit"

@dataclass
class MarketData:
    """Структура данных о рынке"""
    symbol: str
    price: float
    volume: float
    change_24h: float
    timestamp: datetime
    exchange: Exchange
    data_type: str  # 'ticker', 'trade', 'orderbook', 'kline'

class UnifiedWebSocketClient:
    """Универсальный WebSocket клиент для Binance и Bybit"""
    
    def __init__(self, db_path: str = "unified_market_data.db"):
        """Инициализация клиента"""
        self.clients = {}
        self.is_running = False
        self.db_path = db_path
        self.subscriptions = {}
        self.callbacks = {}
        
        # Настройка логирования
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('unified_websocket.log'),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)
        
        # Инициализация базы данных
        self.init_database()
        
        # Обработка сигналов
        signal.signal(signal.SIGINT, self.signal_handler)
        signal.signal(signal.SIGTERM, self.signal_handler)
    
    def init_database(self):
        """Инициализация базы данных"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Универсальная таблица для всех данных
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS market_data (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    symbol TEXT NOT NULL,
                    price REAL,
                    volume REAL,
                    change_24h REAL,
                    data_type TEXT NOT NULL,
                    exchange TEXT NOT NULL,
                    raw_data TEXT,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Таблица для ордербуков
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS orderbook_data (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    symbol TEXT NOT NULL,
                    side TEXT NOT NULL,
                    price REAL,
                    quantity REAL,
                    exchange TEXT NOT NULL,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Индексы для оптимизации
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_symbol ON market_data(symbol)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_exchange ON market_data(exchange)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_timestamp ON market_data(timestamp)')
            
            conn.commit()
            conn.close()
            self.logger.info("Универсальная база данных инициализирована")
            
        except Exception as e:
            self.logger.error(f"Ошибка инициализации БД: {e}")
    
    def add_exchange(self, exchange: Exchange, symbols: List[str]):
        """Добавление биржи для мониторинга"""
        if exchange == Exchange.BINANCE:
            self.clients[exchange] = BinanceWebSocketClient(self.db_path)
        elif exchange == Exchange.BYBIT:
            self.clients[exchange] = BybitWebSocketClient(self.db_path)
        
        # Настройка подписок для биржи
        self.subscriptions[exchange] = symbols
        self.logger.info(f"Добавлена биржа {exchange.value} с {len(symbols)} парами")
    
    def start_all_exchanges(self):
        """Запуск всех бирж"""
        threads = []
        
        for exchange, client in self.clients.items():
            # Настройка подписок
            symbols = self.subscriptions.get(exchange, [])
            self.setup_subscriptions(client, exchange, symbols)
            
            # Запуск в отдельном потоке
            thread = threading.Thread(target=self.run_client, args=(client, exchange))
            thread.daemon = True
            thread.start()
            threads.append(thread)
            
            self.logger.info(f"Запущена биржа {exchange.value}")
        
        self.is_running = True
        
        # Ожидание завершения
        try:
            for thread in threads:
                thread.join()
        except KeyboardInterrupt:
            self.stop_all_exchanges()
    
    def setup_subscriptions(self, client, exchange: Exchange, symbols: List[str]):
        """Настройка подписок для биржи"""
        for symbol in symbols:
            if exchange == Exchange.BINANCE:
                client.add_subscription(f"{symbol.lower()}@ticker")
                client.add_subscription(f"{symbol.lower()}@depth5@100ms")
                client.add_subscription(f"{symbol.lower()}@trade")
                client.add_subscription(f"{symbol.lower()}@kline_1m")
            elif exchange == Exchange.BYBIT:
                client.add_subscription(f"tickers.{symbol}")
                client.add_subscription(f"orderbook.25.{symbol}")
                client.add_subscription(f"publicTrade.{symbol}")
                client.add_subscription(f"kline.1.{symbol}")
    
    def run_client(self, client, exchange: Exchange):
        """Запуск клиента биржи"""
        try:
            client.connect()
        except Exception as e:
            self.logger.error(f"Ошибка запуска {exchange.value}: {e}")
    
    def stop_all_exchanges(self):
        """Остановка всех бирж"""
        self.is_running = False
        for client in self.clients.values():
            client.disconnect()
        self.logger.info("Все биржи остановлены")
    
    def get_unified_data(self, symbol: str, hours: int = 1) -> pd.DataFrame:
        """Получение объединенных данных по символу"""
        try:
            conn = sqlite3.connect(self.db_path)
            
            query = '''
                SELECT symbol, price, volume, change_24h, data_type, exchange, timestamp
                FROM market_data 
                WHERE symbol = ? AND timestamp > datetime('now', '-{} hours')
                ORDER BY timestamp DESC
            '''.format(hours)
            
            df = pd.read_sql_query(query, conn, params=(symbol,))
            conn.close()
            
            return df
            
        except Exception as e:
            self.logger.error(f"Ошибка получения данных: {e}")
            return pd.DataFrame()
    
    def get_market_comparison(self, symbol: str) -> Dict:
        """Сравнение данных между биржами"""
        try:
            conn = sqlite3.connect(self.db_path)
            
            # Получение последних данных с каждой биржи
            query = '''
                SELECT exchange, price, volume, change_24h, timestamp
                FROM market_data 
                WHERE symbol = ? AND data_type = 'ticker'
                AND timestamp > datetime('now', '-5 minutes')
                ORDER BY timestamp DESC
            '''
            
            cursor = conn.cursor()
            cursor.execute(query, (symbol,))
            results = cursor.fetchall()
            
            # Группировка по биржам
            exchange_data = {}
            for row in results:
                exchange = row[0]
                if exchange not in exchange_data:
                    exchange_data[exchange] = {
                        'price': row[1],
                        'volume': row[2],
                        'change_24h': row[3],
                        'timestamp': row[4]
                    }
            
            conn.close()
            
            # Анализ различий
            if len(exchange_data) >= 2:
                exchanges = list(exchange_data.keys())
                price1 = exchange_data[exchanges[0]]['price']
                price2 = exchange_data[exchanges[1]]['price']
                price_diff = abs(price1 - price2) / min(price1, price2) * 100
                
                return {
                    'exchanges': exchange_data,
                    'price_difference_pct': price_diff,
                    'arbitrage_opportunity': price_diff > 0.1  # 0.1% разница
                }
            
            return {'exchanges': exchange_data}
            
        except Exception as e:
            self.logger.error(f"Ошибка сравнения рынков: {e}")
            return {}
    
    def get_top_movers(self, limit: int = 10) -> List[Dict]:
        """Получение топ движущихся пар"""
        try:
            conn = sqlite3.connect(self.db_path)
            
            query = '''
                SELECT symbol, exchange, AVG(change_24h) as avg_change, COUNT(*) as data_points
                FROM market_data 
                WHERE data_type = 'ticker' 
                AND timestamp > datetime('now', '-1 hour')
                GROUP BY symbol, exchange
                HAVING data_points > 5
                ORDER BY ABS(avg_change) DESC
                LIMIT ?
            '''
            
            cursor = conn.cursor()
            cursor.execute(query, (limit,))
            results = cursor.fetchall()
            
            conn.close()
            
            return [
                {
                    'symbol': row[0],
                    'exchange': row[1],
                    'change_24h': row[2],
                    'data_points': row[3]
                }
                for row in results
            ]
            
        except Exception as e:
            self.logger.error(f"Ошибка получения топ движущихся: {e}")
            return []
    
    def get_volume_leaders(self, limit: int = 10) -> List[Dict]:
        """Получение лидеров по объему"""
        try:
            conn = sqlite3.connect(self.db_path)
            
            query = '''
                SELECT symbol, exchange, AVG(volume) as avg_volume, COUNT(*) as data_points
                FROM market_data 
                WHERE data_type = 'ticker' 
                AND timestamp > datetime('now', '-1 hour')
                GROUP BY symbol, exchange
                HAVING data_points > 5
                ORDER BY avg_volume DESC
                LIMIT ?
            '''
            
            cursor = conn.cursor()
            cursor.execute(query, (limit,))
            results = cursor.fetchall()
            
            conn.close()
            
            return [
                {
                    'symbol': row[0],
                    'exchange': row[1],
                    'volume': row[2],
                    'data_points': row[3]
                }
                for row in results
            ]
            
        except Exception as e:
            self.logger.error(f"Ошибка получения лидеров объема: {e}")
            return []
    
    def generate_market_report(self) -> str:
        """Генерация отчета о рынке"""
        try:
            # Получение статистики
            conn = sqlite3.connect(self.db_path)
            
            # Общая статистика
            total_records = conn.execute("SELECT COUNT(*) FROM market_data").fetchone()[0]
            unique_symbols = conn.execute("SELECT COUNT(DISTINCT symbol) FROM market_data").fetchone()[0]
            exchanges_count = conn.execute("SELECT COUNT(DISTINCT exchange) FROM market_data").fetchone()[0]
            
            # Топ движущиеся пары
            top_movers = self.get_top_movers(5)
            volume_leaders = self.get_volume_leaders(5)
            
            conn.close()
            
            # Формирование отчета
            report = f"""
╔══════════════════════════════════════════════════════════════╗
║                    ОТЧЕТ О РЫНКЕ                            ║
╠══════════════════════════════════════════════════════════════╣
║ ОБЩАЯ СТАТИСТИКА:                                           ║
║ Всего записей: {total_records:,}                                    ║
║ Уникальных пар: {unique_symbols}                                    ║
║ Бирж: {exchanges_count}                                            ║
╠══════════════════════════════════════════════════════════════╣
║ ТОП ДВИЖУЩИЕСЯ ПАРЫ:                                       ║
            """
            
            for i, mover in enumerate(top_movers, 1):
                change_str = f"+{mover['change_24h']:.2f}%" if mover['change_24h'] >= 0 else f"{mover['change_24h']:.2f}%"
                report += f"║ {i}. {mover['symbol']} ({mover['exchange']}): {change_str}                    ║\n"
            
            report += "╠══════════════════════════════════════════════════════════════╣\n"
            report += "║ ЛИДЕРЫ ПО ОБЪЕМУ:                                          ║\n"
            
            for i, leader in enumerate(volume_leaders, 1):
                report += f"║ {i}. {leader['symbol']} ({leader['exchange']}): {leader['volume']:,.0f}                    ║\n"
            
            report += "╚══════════════════════════════════════════════════════════════╝"
            
            return report
            
        except Exception as e:
            self.logger.error(f"Ошибка генерации отчета: {e}")
            return "Ошибка генерации отчета"
    
    def signal_handler(self, signum, frame):
        """Обработка сигналов завершения"""
        self.logger.info("Получен сигнал завершения...")
        self.stop_all_exchanges()
        sys.exit(0)

def main():
    """Основная функция"""
    print("🚀 ЗАПУСК УНИВЕРСАЛЬНОГО WEBSOCKET КЛИЕНТА")
    print("=" * 60)
    
    # Создание универсального клиента
    client = UnifiedWebSocketClient()
    
    # Настройка бирж
    print("📡 Настройка бирж...")
    
    # Популярные пары для мониторинга
    symbols = ['BTCUSDT', 'ETHUSDT', 'BNBUSDT', 'ADAUSDT', 'SOLUSDT']
    
    # Добавление Binance
    client.add_exchange(Exchange.BINANCE, symbols)
    
    # Добавление Bybit
    client.add_exchange(Exchange.BYBIT, symbols)
    
    print(f"✅ Настроено {len(client.clients)} бирж")
    print("📊 Начинаем получение данных...")
    print("💡 Нажмите Ctrl+C для остановки")
    print("-" * 60)
    
    try:
        # Запуск всех бирж
        client.start_all_exchanges()
    except KeyboardInterrupt:
        print("\n🛑 Остановка всех клиентов...")
        client.stop_all_exchanges()
        
        # Показ отчета
        print("\n" + client.generate_market_report())
        
        print("✅ Все клиенты остановлены")

if __name__ == "__main__":
    main()
