"""
WebSocket клиент для Bybit
Получение данных в реальном времени с биржи Bybit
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
from typing import Dict, List, Callable
import signal
import sys

class BybitWebSocketClient:
    """WebSocket клиент для Bybit"""
    
    def __init__(self, db_path: str = "bybit_data.db"):
        """Инициализация клиента"""
        self.ws = None
        self.is_running = False
        self.db_path = db_path
        self.subscriptions = set()
        self.callbacks = {}
        
        # Настройка логирования
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('bybit_websocket.log'),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)
        
        # Инициализация базы данных
        self.init_database()
        
        # Обработка сигналов для корректного завершения
        signal.signal(signal.SIGINT, self.signal_handler)
        signal.signal(signal.SIGTERM, self.signal_handler)
    
    def init_database(self):
        """Инициализация базы данных SQLite"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Таблица для тикеров
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS tickers (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    symbol TEXT NOT NULL,
                    price REAL,
                    volume_24h REAL,
                    change_24h REAL,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    raw_data TEXT
                )
            ''')
            
            # Таблица для ордербуков
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS orderbooks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    symbol TEXT NOT NULL,
                    side TEXT NOT NULL,
                    price REAL,
                    quantity REAL,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Таблица для сделок
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS trades (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    symbol TEXT NOT NULL,
                    price REAL,
                    quantity REAL,
                    side TEXT,
                    trade_id TEXT,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Таблица для свечей
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS klines (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    symbol TEXT NOT NULL,
                    open_price REAL,
                    high_price REAL,
                    low_price REAL,
                    close_price REAL,
                    volume REAL,
                    interval TEXT,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            conn.commit()
            conn.close()
            self.logger.info("База данных инициализирована")
            
        except Exception as e:
            self.logger.error(f"Ошибка инициализации БД: {e}")
    
    def on_message(self, ws, message):
        """Обработка входящих сообщений"""
        try:
            data = json.loads(message)
            
            # Обработка разных типов данных
            if 'topic' in data:
                topic = data['topic']
                topic_data = data['data']
                
                if 'tickers' in topic:
                    self.handle_ticker(topic_data)
                elif 'orderbook' in topic:
                    self.handle_orderbook(topic_data)
                elif 'publicTrade' in topic:
                    self.handle_trade(topic_data)
                elif 'kline' in topic:
                    self.handle_kline(topic_data)
                
                # Вызов пользовательских колбэков
                if topic in self.callbacks:
                    self.callbacks[topic](topic_data)
                    
        except json.JSONDecodeError as e:
            self.logger.error(f"Ошибка парсинга JSON: {e}")
        except Exception as e:
            self.logger.error(f"Ошибка обработки сообщения: {e}")
    
    def on_error(self, ws, error):
        """Обработка ошибок"""
        self.logger.error(f"WebSocket ошибка: {error}")
    
    def on_close(self, ws, close_status_code, close_msg):
        """Обработка закрытия соединения"""
        self.logger.info(f"Соединение закрыто: {close_status_code} - {close_msg}")
        self.is_running = False
    
    def on_open(self, ws):
        """Обработка открытия соединения"""
        self.logger.info("WebSocket соединение установлено")
        self.is_running = True
        
        # Подписка на каналы
        for subscription in self.subscriptions:
            self.subscribe_to_topic(subscription)
    
    def handle_ticker(self, data):
        """Обработка данных тикера"""
        try:
            if isinstance(data, list):
                for ticker in data:
                    symbol = ticker['symbol']
                    price = float(ticker['lastPrice'])
                    volume_24h = float(ticker['volume24h'])
                    change_24h = float(ticker['price24hPcnt']) * 100
                    
                    # Сохранение в базу данных
                    self.save_ticker_data(symbol, price, volume_24h, change_24h, ticker)
                    
                    # Вывод в консоль
                    change_str = f"+{change_24h:.2f}%" if change_24h >= 0 else f"{change_24h:.2f}%"
                    print(f"📊 {symbol}: ${price:,.2f} (Vol: {volume_24h:,.0f}) [{change_str}]")
            
        except Exception as e:
            self.logger.error(f"Ошибка обработки тикера: {e}")
    
    def handle_orderbook(self, data):
        """Обработка данных ордербука"""
        try:
            if isinstance(data, list):
                for orderbook in data:
                    symbol = orderbook['s']
                    
                    # Обработка bids (покупки)
                    if 'b' in orderbook:
                        for bid in orderbook['b'][:5]:  # Топ 5
                            price = float(bid[0])
                            quantity = float(bid[1])
                            self.save_orderbook_data(symbol, 'buy', price, quantity)
                    
                    # Обработка asks (продажи)
                    if 'a' in orderbook:
                        for ask in orderbook['a'][:5]:  # Топ 5
                            price = float(ask[0])
                            quantity = float(ask[1])
                            self.save_orderbook_data(symbol, 'sell', price, quantity)
                    
                    # Вывод в консоль
                    bids_count = len(orderbook.get('b', []))
                    asks_count = len(orderbook.get('a', []))
                    print(f"📖 {symbol} OrderBook: Bids={bids_count}, Asks={asks_count}")
            
        except Exception as e:
            self.logger.error(f"Ошибка обработки ордербука: {e}")
    
    def handle_trade(self, data):
        """Обработка данных сделок"""
        try:
            if isinstance(data, list):
                for trade in data:
                    symbol = trade['s']
                    price = float(trade['p'])
                    quantity = float(trade['v'])
                    side = trade['S']  # 'Buy' или 'Sell'
                    trade_id = trade['i']
                    
                    # Сохранение в базу данных
                    self.save_trade_data(symbol, price, quantity, side, trade_id)
                    
                    # Вывод в консоль
                    side_emoji = "🟢" if side == "Buy" else "🔴"
                    print(f"💱 {symbol} Trade: {side_emoji} {side} ${price:,.2f} x {quantity:,.4f}")
            
        except Exception as e:
            self.logger.error(f"Ошибка обработки сделки: {e}")
    
    def handle_kline(self, data):
        """Обработка данных свечей"""
        try:
            if isinstance(data, list):
                for kline in data:
                    symbol = kline['symbol']
                    interval = kline['interval']
                    
                    open_price = float(kline['open'])
                    high_price = float(kline['high'])
                    low_price = float(kline['low'])
                    close_price = float(kline['close'])
                    volume = float(kline['volume'])
                    
                    # Сохранение в базу данных
                    self.save_kline_data(symbol, open_price, high_price, low_price, close_price, volume, interval)
                    
                    # Вывод в консоль
                    print(f"🕯️ {symbol} {interval}: O={open_price:.2f} H={high_price:.2f} L={low_price:.2f} C={close_price:.2f}")
            
        except Exception as e:
            self.logger.error(f"Ошибка обработки свечи: {e}")
    
    def save_ticker_data(self, symbol: str, price: float, volume_24h: float, change_24h: float, raw_data: dict):
        """Сохранение данных тикера в БД"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO tickers (symbol, price, volume_24h, change_24h, raw_data)
                VALUES (?, ?, ?, ?, ?)
            ''', (symbol, price, volume_24h, change_24h, json.dumps(raw_data)))
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            self.logger.error(f"Ошибка сохранения тикера: {e}")
    
    def save_orderbook_data(self, symbol: str, side: str, price: float, quantity: float):
        """Сохранение данных ордербука в БД"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO orderbooks (symbol, side, price, quantity)
                VALUES (?, ?, ?, ?)
            ''', (symbol, side, price, quantity))
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            self.logger.error(f"Ошибка сохранения ордербука: {e}")
    
    def save_trade_data(self, symbol: str, price: float, quantity: float, side: str, trade_id: str):
        """Сохранение данных сделок в БД"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO trades (symbol, price, quantity, side, trade_id)
                VALUES (?, ?, ?, ?, ?)
            ''', (symbol, price, quantity, side, trade_id))
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            self.logger.error(f"Ошибка сохранения сделки: {e}")
    
    def save_kline_data(self, symbol: str, open_price: float, high_price: float, 
                       low_price: float, close_price: float, volume: float, interval: str):
        """Сохранение данных свечей в БД"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO klines (symbol, open_price, high_price, low_price, close_price, volume, interval)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (symbol, open_price, high_price, low_price, close_price, volume, interval))
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            self.logger.error(f"Ошибка сохранения свечи: {e}")
    
    def subscribe_to_topic(self, topic: str):
        """Подписка на топик"""
        if self.ws and self.ws.sock and self.ws.sock.connected:
            subscribe_message = {
                "op": "subscribe",
                "args": [topic]
            }
            self.ws.send(json.dumps(subscribe_message))
            self.logger.info(f"Подписка на топик: {topic}")
    
    def add_subscription(self, topic: str, callback: Callable = None):
        """Добавление подписки"""
        self.subscriptions.add(topic)
        if callback:
            self.callbacks[topic] = callback
    
    def remove_subscription(self, topic: str):
        """Удаление подписки"""
        if topic in self.subscriptions:
            self.subscriptions.remove(topic)
        if topic in self.callbacks:
            del self.callbacks[topic]
    
    def connect(self):
        """Подключение к WebSocket"""
        try:
            ws_url = "wss://stream.bybit.com/v5/public/linear"
            
            self.ws = websocket.WebSocketApp(
                ws_url,
                on_open=self.on_open,
                on_message=self.on_message,
                on_error=self.on_error,
                on_close=self.on_close
            )
            
            self.logger.info("Подключение к Bybit WebSocket...")
            self.ws.run_forever()
            
        except Exception as e:
            self.logger.error(f"Ошибка подключения: {e}")
    
    def disconnect(self):
        """Отключение от WebSocket"""
        if self.ws:
            self.ws.close()
        self.is_running = False
        self.logger.info("Отключение от WebSocket")
    
    def signal_handler(self, signum, frame):
        """Обработка сигналов завершения"""
        self.logger.info("Получен сигнал завершения...")
        self.disconnect()
        sys.exit(0)
    
    def get_data_summary(self) -> Dict:
        """Получение сводки по данным"""
        try:
            conn = sqlite3.connect(self.db_path)
            
            # Статистика по тикерам
            ticker_count = conn.execute("SELECT COUNT(*) FROM tickers").fetchone()[0]
            unique_symbols = conn.execute("SELECT COUNT(DISTINCT symbol) FROM tickers").fetchone()[0]
            
            # Статистика по сделкам
            trade_count = conn.execute("SELECT COUNT(*) FROM trades").fetchone()[0]
            
            # Статистика по ордербукам
            orderbook_count = conn.execute("SELECT COUNT(*) FROM orderbooks").fetchone()[0]
            
            # Статистика по свечам
            kline_count = conn.execute("SELECT COUNT(*) FROM klines").fetchone()[0]
            
            conn.close()
            
            return {
                'ticker_records': ticker_count,
                'unique_symbols': unique_symbols,
                'trade_records': trade_count,
                'orderbook_records': orderbook_count,
                'kline_records': kline_count
            }
            
        except Exception as e:
            self.logger.error(f"Ошибка получения сводки: {e}")
            return {}
    
    def get_market_analysis(self) -> Dict:
        """Получение анализа рынка"""
        try:
            conn = sqlite3.connect(self.db_path)
            
            # Топ пар по объему
            top_volume = conn.execute('''
                SELECT symbol, AVG(volume_24h) as avg_volume
                FROM tickers 
                WHERE timestamp > datetime('now', '-1 hour')
                GROUP BY symbol 
                ORDER BY avg_volume DESC 
                LIMIT 10
            ''').fetchall()
            
            # Топ пар по изменению цены
            top_changes = conn.execute('''
                SELECT symbol, AVG(change_24h) as avg_change
                FROM tickers 
                WHERE timestamp > datetime('now', '-1 hour')
                GROUP BY symbol 
                ORDER BY avg_change DESC 
                LIMIT 10
            ''').fetchall()
            
            conn.close()
            
            return {
                'top_volume': top_volume,
                'top_changes': top_changes
            }
            
        except Exception as e:
            self.logger.error(f"Ошибка анализа рынка: {e}")
            return {}

def main():
    """Основная функция"""
    print("🚀 ЗАПУСК BYBIT WEBSOCKET КЛИЕНТА")
    print("=" * 50)
    
    # Создание клиента
    client = BybitWebSocketClient()
    
    # Добавление подписок
    print("📡 Настройка подписок...")
    
    # Популярные пары для мониторинга
    symbols = ['BTCUSDT', 'ETHUSDT', 'BNBUSDT', 'ADAUSDT', 'SOLUSDT']
    
    for symbol in symbols:
        # Тикеры
        client.add_subscription(f"tickers.{symbol}")
        # Ордербуки
        client.add_subscription(f"orderbook.25.{symbol}")
        # Сделки
        client.add_subscription(f"publicTrade.{symbol}")
        # Свечи (1 минута)
        client.add_subscription(f"kline.1.{symbol}")
    
    print(f"✅ Подписка на {len(symbols)} пар настроена")
    print("📊 Начинаем получение данных...")
    print("💡 Нажмите Ctrl+C для остановки")
    print("-" * 50)
    
    try:
        # Подключение и запуск
        client.connect()
    except KeyboardInterrupt:
        print("\n🛑 Остановка клиента...")
        client.disconnect()
        
        # Показ статистики
        summary = client.get_data_summary()
        if summary:
            print("\n📊 СТАТИСТИКА СБОРА ДАННЫХ:")
            print(f"Записей тикеров: {summary['ticker_records']:,}")
            print(f"Уникальных пар: {summary['unique_symbols']}")
            print(f"Записей сделок: {summary['trade_records']:,}")
            print(f"Записей ордербуков: {summary['orderbook_records']:,}")
            print(f"Записей свечей: {summary['kline_records']:,}")
        
        # Анализ рынка
        analysis = client.get_market_analysis()
        if analysis:
            print("\n📈 АНАЛИЗ РЫНКА:")
            print("Топ-5 по объему:")
            for symbol, volume in analysis['top_volume'][:5]:
                print(f"  {symbol}: {volume:,.0f}")
            
            print("\nТоп-5 по изменению цены:")
            for symbol, change in analysis['top_changes'][:5]:
                print(f"  {symbol}: {change:+.2f}%")
        
        print("✅ Клиент остановлен")

if __name__ == "__main__":
    main()
