"""
WebSocket клиент для Binance
Получение данных в реальном времени с биржи Binance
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

class BinanceWebSocketClient:
    """WebSocket клиент для Binance"""
    
    def __init__(self, db_path: str = "binance_data.db"):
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
                logging.FileHandler('binance_websocket.log'),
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
                    volume REAL,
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
                    trade_id INTEGER,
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
            if 'stream' in data:
                stream = data['stream']
                stream_data = data['data']
                
                if '@ticker' in stream:
                    self.handle_ticker(stream_data)
                elif '@depth' in stream:
                    self.handle_orderbook(stream_data)
                elif '@trade' in stream:
                    self.handle_trade(stream_data)
                elif '@kline' in stream:
                    self.handle_kline(stream_data)
                
                # Вызов пользовательских колбэков
                if stream in self.callbacks:
                    self.callbacks[stream](stream_data)
                    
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
            self.subscribe_to_stream(subscription)
    
    def handle_ticker(self, data):
        """Обработка данных тикера"""
        try:
            symbol = data['s']
            price = float(data['c'])
            volume = float(data['v'])
            
            # Сохранение в базу данных
            self.save_ticker_data(symbol, price, volume, data)
            
            # Вывод в консоль
            print(f"📊 {symbol}: ${price:,.2f} (Vol: {volume:,.0f})")
            
        except Exception as e:
            self.logger.error(f"Ошибка обработки тикера: {e}")
    
    def handle_orderbook(self, data):
        """Обработка данных ордербука"""
        try:
            symbol = data['s']
            
            # Обработка bids (покупки)
            for bid in data['b'][:5]:  # Топ 5
                price = float(bid[0])
                quantity = float(bid[1])
                self.save_orderbook_data(symbol, 'bid', price, quantity)
            
            # Обработка asks (продажи)
            for ask in data['a'][:5]:  # Топ 5
                price = float(ask[0])
                quantity = float(ask[1])
                self.save_orderbook_data(symbol, 'ask', price, quantity)
            
            # Вывод в консоль
            print(f"📖 {symbol} OrderBook: Bids={len(data['b'])}, Asks={len(data['a'])}")
            
        except Exception as e:
            self.logger.error(f"Ошибка обработки ордербука: {e}")
    
    def handle_trade(self, data):
        """Обработка данных сделок"""
        try:
            symbol = data['s']
            price = float(data['p'])
            quantity = float(data['q'])
            side = 'BUY' if data['m'] else 'SELL'
            trade_id = data['t']
            
            # Сохранение в базу данных
            self.save_trade_data(symbol, price, quantity, side, trade_id)
            
            # Вывод в консоль
            print(f"💱 {symbol} Trade: {side} ${price:,.2f} x {quantity:,.4f}")
            
        except Exception as e:
            self.logger.error(f"Ошибка обработки сделки: {e}")
    
    def handle_kline(self, data):
        """Обработка данных свечей"""
        try:
            symbol = data['s']
            kline = data['k']
            
            open_price = float(kline['o'])
            high_price = float(kline['h'])
            low_price = float(kline['l'])
            close_price = float(kline['c'])
            volume = float(kline['v'])
            
            # Вывод в консоль
            print(f"🕯️ {symbol} Kline: O={open_price:.2f} H={high_price:.2f} L={low_price:.2f} C={close_price:.2f}")
            
        except Exception as e:
            self.logger.error(f"Ошибка обработки свечи: {e}")
    
    def save_ticker_data(self, symbol: str, price: float, volume: float, raw_data: dict):
        """Сохранение данных тикера в БД"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO tickers (symbol, price, volume, raw_data)
                VALUES (?, ?, ?, ?)
            ''', (symbol, price, volume, json.dumps(raw_data)))
            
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
    
    def save_trade_data(self, symbol: str, price: float, quantity: float, side: str, trade_id: int):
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
    
    def subscribe_to_stream(self, stream: str):
        """Подписка на поток данных"""
        if self.ws and self.ws.sock and self.ws.sock.connected:
            subscribe_message = {
                "method": "SUBSCRIBE",
                "params": [stream],
                "id": len(self.subscriptions) + 1
            }
            self.ws.send(json.dumps(subscribe_message))
            self.logger.info(f"Подписка на поток: {stream}")
    
    def add_subscription(self, stream: str, callback: Callable = None):
        """Добавление подписки"""
        self.subscriptions.add(stream)
        if callback:
            self.callbacks[stream] = callback
    
    def remove_subscription(self, stream: str):
        """Удаление подписки"""
        if stream in self.subscriptions:
            self.subscriptions.remove(stream)
        if stream in self.callbacks:
            del self.callbacks[stream]
    
    def connect(self):
        """Подключение к WebSocket"""
        try:
            ws_url = "wss://stream.binance.com:9443/ws"
            
            self.ws = websocket.WebSocketApp(
                ws_url,
                on_open=self.on_open,
                on_message=self.on_message,
                on_error=self.on_error,
                on_close=self.on_close
            )
            
            self.logger.info("Подключение к Binance WebSocket...")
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
            
            conn.close()
            
            return {
                'ticker_records': ticker_count,
                'unique_symbols': unique_symbols,
                'trade_records': trade_count,
                'orderbook_records': orderbook_count
            }
            
        except Exception as e:
            self.logger.error(f"Ошибка получения сводки: {e}")
            return {}

def main():
    """Основная функция"""
    print("🚀 ЗАПУСК BINANCE WEBSOCKET КЛИЕНТА")
    print("=" * 50)
    
    # Создание клиента
    client = BinanceWebSocketClient()
    
    # Добавление подписок
    print("📡 Настройка подписок...")
    
    # Популярные пары для мониторинга
    symbols = ['BTCUSDT', 'ETHUSDT', 'BNBUSDT', 'ADAUSDT', 'SOLUSDT']
    
    for symbol in symbols:
        # Тикеры
        client.add_subscription(f"{symbol.lower()}@ticker")
        # Ордербуки
        client.add_subscription(f"{symbol.lower()}@depth5@100ms")
        # Сделки
        client.add_subscription(f"{symbol.lower()}@trade")
        # Свечи (1 минута)
        client.add_subscription(f"{symbol.lower()}@kline_1m")
    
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
        
        print("✅ Клиент остановлен")

if __name__ == "__main__":
    main()
