"""
Модуль управления позициями для оптимизированной торговой системы
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import json

class PositionManager:
    """Класс для управления торговыми позициями"""
    
    def __init__(self, config: Dict):
        """Инициализация менеджера позиций"""
        self.config = config
        self.positions = {}
        self.closed_positions = []
        self.daily_pnl = 0
        self.max_daily_risk = config['RISK_MANAGEMENT']['max_daily_risk']
        self.max_risk_per_trade = config['RISK_MANAGEMENT']['max_risk_per_trade']
        self.max_concurrent_trades = config['RISK_MANAGEMENT']['max_concurrent_trades']
        
    def can_open_position(self, signal: Dict, account_balance: float) -> bool:
        """Проверка возможности открытия позиции"""
        # Проверка максимального количества позиций
        if len(self.positions) >= self.max_concurrent_trades:
            return False
        
        # Проверка дневного риска
        if self.daily_pnl < -self.max_daily_risk * account_balance:
            return False
        
        # Проверка уровня сигнала
        if signal['signal_level'] not in ['strict', 'medium']:
            return False
        
        # Проверка корреляции с существующими позициями
        if self._check_correlation(signal):
            return False
        
        return True
    
    def _check_correlation(self, signal: Dict) -> bool:
        """Проверка корреляции с существующими позициями"""
        correlation_limit = self.config['RISK_MANAGEMENT']['correlation_limit']
        
        for pos_id, position in self.positions.items():
            # Простая проверка на основе пары (в реальности нужна корреляция цен)
            if position['pair'] == signal['pair']:
                return True  # Нельзя открывать две позиции по одной паре
        
        return False
    
    def calculate_position_size(self, signal: Dict, account_balance: float) -> float:
        """Расчет размера позиции"""
        risk_amount = account_balance * self.max_risk_per_trade
        
        # Расчет риска на сделку
        entry_price = signal['entry_price']
        stop_loss = signal['stop_loss']
        risk_per_unit = abs(entry_price - stop_loss)
        
        if risk_per_unit == 0:
            return 0
        
        # Базовый размер позиции
        position_size = risk_amount / risk_per_unit
        
        # Корректировка на основе уровня сигнала
        if signal['signal_level'] == 'strict':
            position_size *= 1.0  # Полный размер
        elif signal['signal_level'] == 'medium':
            position_size *= 0.7  # 70% от полного размера
        
        # Корректировка на основе ликвидности
        liquidity = signal['quality_metrics']['liquidity']
        if liquidity == 'major':
            position_size *= 1.0
        elif liquidity == 'mid':
            position_size *= 0.8
        else:
            position_size *= 0.5
        
        return min(position_size, account_balance * 0.1)  # Максимум 10% от баланса
    
    def open_position(self, signal: Dict, account_balance: float) -> Optional[str]:
        """Открытие позиции"""
        if not self.can_open_position(signal, account_balance):
            return None
        
        position_size = self.calculate_position_size(signal, account_balance)
        if position_size <= 0:
            return None
        
        position_id = f"{signal['pair']}_{signal['signal_type']}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        position = {
            'id': position_id,
            'pair': signal['pair'],
            'signal_type': signal['signal_type'],
            'entry_price': signal['entry_price'],
            'stop_loss': signal['stop_loss'],
            'take_profit': signal['take_profit'],
            'size': position_size,
            'signal_level': signal['signal_level'],
            'bias': signal['bias'],
            'open_time': datetime.now(),
            'status': 'open',
            'tp1_hit': False,
            'tp2_hit': False,
            'tp3_hit': False,
            'max_profit': 0,
            'max_drawdown': 0
        }
        
        self.positions[position_id] = position
        return position_id
    
    def update_position(self, position_id: str, current_price: float) -> Dict:
        """Обновление позиции"""
        if position_id not in self.positions:
            return {}
        
        position = self.positions[position_id]
        
        # Расчет текущей прибыли/убытка
        if position['signal_type'] == 'LONG':
            pnl = (current_price - position['entry_price']) * position['size']
        else:
            pnl = (position['entry_price'] - current_price) * position['size']
        
        # Обновление максимальной прибыли и просадки
        position['max_profit'] = max(position['max_profit'], pnl)
        position['max_drawdown'] = min(position['max_drawdown'], pnl)
        
        # Проверка уровней TP
        tp_levels = self.config['POSITION_MANAGEMENT']['tp_levels']
        risk = abs(position['entry_price'] - position['stop_loss'])
        
        for i, tp_level in enumerate(tp_levels, 1):
            tp_price = position['entry_price'] + (risk * tp_level * (1 if position['signal_type'] == 'LONG' else -1))
            
            if not position[f'tp{i}_hit']:
                if position['signal_type'] == 'LONG' and current_price >= tp_price:
                    position[f'tp{i}_hit'] = True
                    self._partial_close(position_id, tp_level)
                elif position['signal_type'] == 'SHORT' and current_price <= tp_price:
                    position[f'tp{i}_hit'] = True
                    self._partial_close(position_id, tp_level)
        
        # Проверка стоп-лосса
        if self._check_stop_loss(position, current_price):
            self.close_position(position_id, current_price, 'stop_loss')
        
        # Проверка максимального времени удержания
        max_hold_hours = self.config['POSITION_MANAGEMENT']['max_hold_hours']
        if (datetime.now() - position['open_time']).total_seconds() / 3600 > max_hold_hours:
            self.close_position(position_id, current_price, 'timeout')
        
        return {
            'position_id': position_id,
            'current_pnl': pnl,
            'max_profit': position['max_profit'],
            'max_drawdown': position['max_drawdown'],
            'status': position['status']
        }
    
    def _partial_close(self, position_id: str, tp_level: float):
        """Частичное закрытие позиции"""
        position = self.positions[position_id]
        
        if tp_level == 1.0:
            close_ratio = self.config['POSITION_MANAGEMENT']['tp1_allocation']
        elif tp_level == 2.0:
            close_ratio = self.config['POSITION_MANAGEMENT']['tp2_allocation']
        else:
            close_ratio = self.config['POSITION_MANAGEMENT']['tp2_allocation']  # Остаток
        
        # Уменьшение размера позиции
        position['size'] *= (1 - close_ratio)
        
        print(f"📊 Частичное закрытие {position_id} на уровне TP{tp_level}: {close_ratio:.1%}")
    
    def _check_stop_loss(self, position: Dict, current_price: float) -> bool:
        """Проверка срабатывания стоп-лосса"""
        if position['signal_type'] == 'LONG':
            return current_price <= position['stop_loss']
        else:
            return current_price >= position['stop_loss']
    
    def close_position(self, position_id: str, current_price: float, reason: str):
        """Закрытие позиции"""
        if position_id not in self.positions:
            return
        
        position = self.positions[position_id]
        
        # Расчет финальной прибыли/убытка
        if position['signal_type'] == 'LONG':
            final_pnl = (current_price - position['entry_price']) * position['size']
        else:
            final_pnl = (position['entry_price'] - current_price) * position['size']
        
        # Обновление дневного P&L
        self.daily_pnl += final_pnl
        
        # Создание записи о закрытой позиции
        closed_position = position.copy()
        closed_position['close_price'] = current_price
        closed_position['close_time'] = datetime.now()
        closed_position['final_pnl'] = final_pnl
        closed_position['close_reason'] = reason
        closed_position['status'] = 'closed'
        closed_position['hold_duration'] = (closed_position['close_time'] - closed_position['open_time']).total_seconds() / 3600
        
        self.closed_positions.append(closed_position)
        del self.positions[position_id]
        
        print(f"🔒 Позиция {position_id} закрыта: {reason}, P&L: {final_pnl:.2f}")
    
    def get_positions_summary(self) -> Dict:
        """Получение сводки по позициям"""
        open_positions = len(self.positions)
        total_open_pnl = sum(
            (pos['max_profit'] if 'max_profit' in pos else 0) 
            for pos in self.positions.values()
        )
        
        closed_today = len([
            pos for pos in self.closed_positions 
            if pos['close_time'].date() == datetime.now().date()
        ])
        
        return {
            'open_positions': open_positions,
            'total_open_pnl': total_open_pnl,
            'daily_pnl': self.daily_pnl,
            'closed_today': closed_today,
            'max_concurrent_reached': open_positions >= self.max_concurrent_trades
        }
    
    def get_performance_metrics(self) -> Dict:
        """Получение метрик производительности"""
        if not self.closed_positions:
            return {}
        
        total_trades = len(self.closed_positions)
        winning_trades = len([pos for pos in self.closed_positions if pos['final_pnl'] > 0])
        losing_trades = len([pos for pos in self.closed_positions if pos['final_pnl'] < 0])
        
        win_rate = winning_trades / total_trades if total_trades > 0 else 0
        
        total_pnl = sum(pos['final_pnl'] for pos in self.closed_positions)
        avg_win = np.mean([pos['final_pnl'] for pos in self.closed_positions if pos['final_pnl'] > 0]) if winning_trades > 0 else 0
        avg_loss = np.mean([pos['final_pnl'] for pos in self.closed_positions if pos['final_pnl'] < 0]) if losing_trades > 0 else 0
        
        profit_factor = abs(avg_win * winning_trades / (avg_loss * losing_trades)) if losing_trades > 0 and avg_loss != 0 else float('inf')
        
        return {
            'total_trades': total_trades,
            'winning_trades': winning_trades,
            'losing_trades': losing_trades,
            'win_rate': win_rate,
            'total_pnl': total_pnl,
            'avg_win': avg_win,
            'avg_loss': avg_loss,
            'profit_factor': profit_factor
        }
    
    def reset_daily_metrics(self):
        """Сброс дневных метрик"""
        self.daily_pnl = 0
        print("🔄 Дневные метрики сброшены")
    
    def export_positions(self, filename: str = None):
        """Экспорт позиций в файл"""
        if filename is None:
            filename = f"positions_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        
        data = {
            'open_positions': self.positions,
            'closed_positions': self.closed_positions,
            'daily_pnl': self.daily_pnl,
            'export_time': datetime.now().isoformat()
        }
        
        with open(filename, 'w') as f:
            json.dump(data, f, indent=2, default=str)
        
        print(f"💾 Позиции экспортированы в {filename}")
