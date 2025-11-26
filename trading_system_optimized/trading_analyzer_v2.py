"""
Оптимизированная торговая система анализа
Версия 2.0 - Профессиональный подход
Автор: Аналитик данных
Дата: 2024
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from datetime import datetime, timedelta
import warnings
warnings.filterwarnings('ignore')

class OptimizedTradingAnalyzer:
    """Оптимизированная торговая система с фокусом на качество сигналов"""
    
    def __init__(self):
        """Инициализация системы"""
        self.data = None
        self.signals = []
        self.major_pairs = ['BTCUSDT', 'ETHUSDT', 'SOLUSDT', 'BNBUSDT', 'AVAXUSDT', 'XRPUSDT', 'DOGEUSDT']
        self.timeframes = ['1h', '4h', '1d']
        self.signal_levels = {
            'strict': {'min_win_rate': 0.70, 'min_ev': 1.5, 'min_r': 2.0, 'liquidity': 'major'},
            'medium': {'min_win_rate': 0.65, 'min_ev': 1.0, 'min_r': 1.5, 'liquidity': 'mid'},
            'loose': {'min_win_rate': 0.55, 'min_ev': 0.5, 'min_r': 1.0, 'liquidity': 'any'}
        }
        
    def generate_sample_data(self, days=30):
        """Генерация примерных данных для анализа"""
        np.random.seed(42)
        
        # Создание данных для разных таймфреймов
        data = {}
        
        for pair in self.major_pairs:
            pair_data = {}
            
            for tf in self.timeframes:
                # Определение количества свечей в зависимости от таймфрейма
                if tf == '1h':
                    periods = days * 24
                elif tf == '4h':
                    periods = days * 6
                else:  # 1d
                    periods = days
                
                # Генерация OHLCV данных
                base_price = np.random.uniform(20000, 70000) if 'BTC' in pair else np.random.uniform(1000, 4000)
                
                # Создание реалистичного ценового движения
                returns = np.random.normal(0, 0.02, periods)
                prices = [base_price]
                
                for ret in returns[1:]:
                    new_price = prices[-1] * (1 + ret)
                    prices.append(max(new_price, 1))  # Минимальная цена 1
                
                # Создание OHLCV
                ohlcv_data = []
                for i, price in enumerate(prices):
                    high = price * np.random.uniform(1.001, 1.02)
                    low = price * np.random.uniform(0.98, 0.999)
                    open_price = price * np.random.uniform(0.995, 1.005)
                    close_price = price
                    volume = np.random.uniform(1000, 10000)
                    
                    ohlcv_data.append({
                        'timestamp': datetime.now() - timedelta(hours=periods-i) if tf == '1h' else 
                                   datetime.now() - timedelta(hours=(periods-i)*4) if tf == '4h' else
                                   datetime.now() - timedelta(days=periods-i),
                        'open': open_price,
                        'high': high,
                        'low': low,
                        'close': close_price,
                        'volume': volume
                    })
                
                pair_data[tf] = pd.DataFrame(ohlcv_data)
            
            data[pair] = pair_data
        
        self.data = data
        return data
    
    def calculate_technical_indicators(self, df):
        """Расчет технических индикаторов"""
        df = df.copy()
        
        # VWAP
        df['vwap'] = (df['close'] * df['volume']).cumsum() / df['volume'].cumsum()
        
        # EMA
        df['ema_20'] = df['close'].ewm(span=20).mean()
        df['ema_50'] = df['close'].ewm(span=50).mean()
        df['ema_200'] = df['close'].ewm(span=200).mean()
        
        # RSI
        delta = df['close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / loss
        df['rsi'] = 100 - (100 / (1 + rs))
        
        # MACD
        exp1 = df['close'].ewm(span=12).mean()
        exp2 = df['close'].ewm(span=26).mean()
        df['macd'] = exp1 - exp2
        df['macd_signal'] = df['macd'].ewm(span=9).mean()
        df['macd_histogram'] = df['macd'] - df['macd_signal']
        
        # Bollinger Bands
        df['bb_middle'] = df['close'].rolling(window=20).mean()
        bb_std = df['close'].rolling(window=20).std()
        df['bb_upper'] = df['bb_middle'] + (bb_std * 2)
        df['bb_lower'] = df['bb_middle'] - (bb_std * 2)
        
        # ATR
        high_low = df['high'] - df['low']
        high_close = np.abs(df['high'] - df['close'].shift())
        low_close = np.abs(df['low'] - df['close'].shift())
        ranges = pd.concat([high_low, high_close, low_close], axis=1)
        true_range = np.max(ranges, axis=1)
        df['atr'] = true_range.rolling(14).mean()
        
        return df
    
    def determine_trend_bias(self, pair_data):
        """Определение трендового направления (Bias)"""
        h4_data = pair_data['4h']
        d1_data = pair_data['1d']
        
        # Анализ H4 тренда
        h4_vwap_trend = 'up' if h4_data['vwap'].iloc[-1] > h4_data['vwap'].iloc[-5] else 'down'
        h4_ema_trend = 'up' if h4_data['ema_20'].iloc[-1] > h4_data['ema_50'].iloc[-1] else 'down'
        
        # Анализ D1 тренда
        d1_vwap_trend = 'up' if d1_data['vwap'].iloc[-1] > d1_data['vwap'].iloc[-3] else 'down'
        d1_ema_trend = 'up' if d1_data['ema_20'].iloc[-1] > d1_data['ema_50'].iloc[-1] else 'down'
        
        # Общий bias
        h4_score = 1 if h4_vwap_trend == 'up' and h4_ema_trend == 'up' else -1
        d1_score = 1 if d1_vwap_trend == 'up' and d1_ema_trend == 'up' else -1
        
        total_score = h4_score + d1_score
        
        if total_score >= 1:
            return 'bullish'
        elif total_score <= -1:
            return 'bearish'
        else:
            return 'neutral'
    
    def analyze_signal_quality(self, pair, signal_type, entry_price, stop_loss, take_profit):
        """Анализ качества сигнала"""
        pair_data = self.data[pair]
        h1_data = pair_data['1h']
        
        # Расчет метрик
        risk = abs(entry_price - stop_loss)
        reward = abs(take_profit - entry_price)
        risk_reward_ratio = reward / risk if risk > 0 else 0
        
        # Анализ ликвидности
        avg_volume = h1_data['volume'].rolling(24).mean().iloc[-1]
        liquidity = 'major' if avg_volume > 50000 else 'mid' if avg_volume > 10000 else 'thin'
        
        # Анализ волатильности
        atr = h1_data['atr'].iloc[-1]
        volatility_score = min(atr / entry_price, 0.05)  # Нормализация
        
        # Технические условия
        rsi = h1_data['rsi'].iloc[-1]
        macd_signal = 1 if h1_data['macd'].iloc[-1] > h1_data['macd_signal'].iloc[-1] else -1
        
        # Расчет вероятности успеха (упрощенная модель)
        base_prob = 0.5
        rsi_factor = 0.1 if (signal_type == 'LONG' and rsi < 70) or (signal_type == 'SHORT' and rsi > 30) else -0.1
        macd_factor = 0.1 if macd_signal == (1 if signal_type == 'LONG' else -1) else -0.1
        rr_factor = min(risk_reward_ratio * 0.1, 0.2)
        
        win_probability = base_prob + rsi_factor + macd_factor + rr_factor
        win_probability = max(0.1, min(0.9, win_probability))
        
        # Ожидаемая доходность
        expected_value = win_probability * reward - (1 - win_probability) * risk
        
        return {
            'risk_reward_ratio': risk_reward_ratio,
            'liquidity': liquidity,
            'volatility_score': volatility_score,
            'win_probability': win_probability,
            'expected_value': expected_value,
            'rsi': rsi,
            'macd_signal': macd_signal
        }
    
    def generate_signals(self):
        """Генерация торговых сигналов"""
        signals = []
        
        for pair in self.major_pairs:
            pair_data = self.data[pair]
            h1_data = pair_data['1h']
            
            # Определение трендового bias
            bias = self.determine_trend_bias(pair_data)
            
            # Анализ последних свечей
            current_price = h1_data['close'].iloc[-1]
            atr = h1_data['atr'].iloc[-1]
            
            # Генерация LONG сигналов
            if bias in ['bullish', 'neutral']:
                # Условия для LONG
                rsi_oversold = h1_data['rsi'].iloc[-1] < 35
                macd_bullish = h1_data['macd'].iloc[-1] > h1_data['macd_signal'].iloc[-1]
                price_above_vwap = current_price > h1_data['vwap'].iloc[-1]
                
                if rsi_oversold and macd_bullish and price_above_vwap:
                    entry_price = current_price
                    stop_loss = entry_price - (atr * 2)
                    take_profit = entry_price + (atr * 4)
                    
                    signal_quality = self.analyze_signal_quality(pair, 'LONG', entry_price, stop_loss, take_profit)
                    
                    # Определение уровня сигнала
                    signal_level = self.classify_signal_level(signal_quality, 'LONG')
                    
                    signals.append({
                        'pair': pair,
                        'signal_type': 'LONG',
                        'entry_price': entry_price,
                        'stop_loss': stop_loss,
                        'take_profit': take_profit,
                        'bias': bias,
                        'signal_level': signal_level,
                        'quality_metrics': signal_quality,
                        'timestamp': datetime.now()
                    })
            
            # Генерация SHORT сигналов
            if bias in ['bearish', 'neutral']:
                # Условия для SHORT
                rsi_overbought = h1_data['rsi'].iloc[-1] > 65
                macd_bearish = h1_data['macd'].iloc[-1] < h1_data['macd_signal'].iloc[-1]
                price_below_vwap = current_price < h1_data['vwap'].iloc[-1]
                
                if rsi_overbought and macd_bearish and price_below_vwap:
                    entry_price = current_price
                    stop_loss = entry_price + (atr * 2)
                    take_profit = entry_price - (atr * 4)
                    
                    signal_quality = self.analyze_signal_quality(pair, 'SHORT', entry_price, stop_loss, take_profit)
                    
                    # Определение уровня сигнала
                    signal_level = self.classify_signal_level(signal_quality, 'SHORT')
                    
                    signals.append({
                        'pair': pair,
                        'signal_type': 'SHORT',
                        'entry_price': entry_price,
                        'stop_loss': stop_loss,
                        'take_profit': take_profit,
                        'bias': bias,
                        'signal_level': signal_level,
                        'quality_metrics': signal_quality,
                        'timestamp': datetime.now()
                    })
        
        self.signals = signals
        return signals
    
    def classify_signal_level(self, quality_metrics, signal_type):
        """Классификация уровня сигнала"""
        win_prob = quality_metrics['win_probability']
        ev = quality_metrics['expected_value']
        rr = quality_metrics['risk_reward_ratio']
        liquidity = quality_metrics['liquidity']
        
        # Проверка strict условий
        if (win_prob >= self.signal_levels['strict']['min_win_rate'] and
            ev >= self.signal_levels['strict']['min_ev'] and
            rr >= self.signal_levels['strict']['min_r'] and
            liquidity in ['major', 'mid']):
            return 'strict'
        
        # Проверка medium условий
        elif (win_prob >= self.signal_levels['medium']['min_win_rate'] and
              ev >= self.signal_levels['medium']['min_ev'] and
              rr >= self.signal_levels['medium']['min_r']):
            return 'medium'
        
        # Остальное - loose
        else:
            return 'loose'
    
    def create_decision_card(self, signal):
        """Создание карточки принятия решений"""
        quality = signal['quality_metrics']
        
        card = f"""
╔══════════════════════════════════════════════════════════════╗
║                    DECISION CARD                             ║
╠══════════════════════════════════════════════════════════════╣
║ Пара: {signal['pair']:<15} Тип: {signal['signal_type']:<6} Уровень: {signal['signal_level'].upper():<6} ║
║ Bias: {signal['bias'].upper():<10} Время: {signal['timestamp'].strftime('%H:%M:%S'):<8} ║
╠══════════════════════════════════════════════════════════════╣
║ ЦЕНЫ:                                                       ║
║ Entry:  ${signal['entry_price']:<10.2f} Stop: ${signal['stop_loss']:<10.2f} ║
║ Target: ${signal['take_profit']:<10.2f} R/R:  {quality['risk_reward_ratio']:<10.2f} ║
╠══════════════════════════════════════════════════════════════╣
║ МЕТРИКИ КАЧЕСТВА:                                           ║
║ Win Rate: {quality['win_probability']:<8.1%} EV: {quality['expected_value']:<10.2f} ║
║ RSI: {quality['rsi']:<8.1f} Ликвидность: {quality['liquidity'].upper():<8} ║
╠══════════════════════════════════════════════════════════════╣
║ РЕКОМЕНДАЦИИ:                                               ║
║ {self.get_trading_recommendations(signal):<50} ║
╚══════════════════════════════════════════════════════════════╝
        """
        return card
    
    def get_trading_recommendations(self, signal):
        """Получение торговых рекомендаций"""
        level = signal['signal_level']
        quality = signal['quality_metrics']
        
        if level == 'strict':
            return "ВХОД РЕКОМЕНДУЕТСЯ - Высокое качество"
        elif level == 'medium':
            return "ВХОД УСЛОВНО - Проверить bias"
        else:
            return "ТОЛЬКО НАБЛЮДЕНИЕ - Низкое качество"
    
    def visualize_market_analysis(self):
        """Визуализация анализа рынка"""
        fig, axes = plt.subplots(2, 2, figsize=(16, 12))
        
        # 1. Распределение сигналов по уровням
        signal_levels = [s['signal_level'] for s in self.signals]
        level_counts = pd.Series(signal_levels).value_counts()
        
        axes[0, 0].pie(level_counts.values, labels=level_counts.index, autopct='%1.1f%%')
        axes[0, 0].set_title('Распределение сигналов по уровням')
        
        # 2. Качество сигналов
        win_rates = [s['quality_metrics']['win_probability'] for s in self.signals]
        expected_values = [s['quality_metrics']['expected_value'] for s in self.signals]
        
        scatter = axes[0, 1].scatter(win_rates, expected_values, 
                                   c=[hash(s['signal_level']) for s in self.signals], 
                                   cmap='viridis', alpha=0.7)
        axes[0, 1].set_xlabel('Вероятность успеха')
        axes[0, 1].set_ylabel('Ожидаемая доходность')
        axes[0, 1].set_title('Качество сигналов')
        axes[0, 1].grid(True, alpha=0.3)
        
        # 3. Bias анализ
        bias_counts = pd.Series([s['bias'] for s in self.signals]).value_counts()
        axes[1, 0].bar(bias_counts.index, bias_counts.values, color=['green', 'red', 'gray'])
        axes[1, 0].set_title('Распределение по трендовому bias')
        axes[1, 0].set_ylabel('Количество сигналов')
        
        # 4. Risk/Reward анализ
        rr_ratios = [s['quality_metrics']['risk_reward_ratio'] for s in self.signals]
        axes[1, 1].hist(rr_ratios, bins=20, alpha=0.7, edgecolor='black')
        axes[1, 1].axvline(x=2.0, color='red', linestyle='--', label='Минимум для Strict')
        axes[1, 1].axvline(x=1.5, color='orange', linestyle='--', label='Минимум для Medium')
        axes[1, 1].set_xlabel('Risk/Reward Ratio')
        axes[1, 1].set_ylabel('Частота')
        axes[1, 1].set_title('Распределение R/R')
        axes[1, 1].legend()
        axes[1, 1].grid(True, alpha=0.3)
        
        plt.tight_layout()
        plt.savefig('trading_analysis_v2.png', dpi=300, bbox_inches='tight')
        plt.show()
    
    def generate_trading_report(self):
        """Генерация торгового отчета"""
        print("\n" + "="*80)
        print("📊 ОТЧЕТ ОПТИМИЗИРОВАННОЙ ТОРГОВОЙ СИСТЕМЫ")
        print("="*80)
        
        # Статистика сигналов
        total_signals = len(self.signals)
        strict_signals = len([s for s in self.signals if s['signal_level'] == 'strict'])
        medium_signals = len([s for s in self.signals if s['signal_level'] == 'medium'])
        loose_signals = len([s for s in self.signals if s['signal_level'] == 'loose'])
        
        print(f"\n📈 ОБЩАЯ СТАТИСТИКА:")
        print(f"Всего сигналов: {total_signals}")
        print(f"Strict (рекомендуемые): {strict_signals} ({strict_signals/total_signals*100:.1f}%)")
        print(f"Medium (условные): {medium_signals} ({medium_signals/total_signals*100:.1f}%)")
        print(f"Loose (наблюдение): {loose_signals} ({loose_signals/total_signals*100:.1f}%)")
        
        # Анализ по парам
        pair_analysis = {}
        for signal in self.signals:
            pair = signal['pair']
            if pair not in pair_analysis:
                pair_analysis[pair] = {'total': 0, 'strict': 0, 'avg_quality': 0}
            
            pair_analysis[pair]['total'] += 1
            if signal['signal_level'] == 'strict':
                pair_analysis[pair]['strict'] += 1
            pair_analysis[pair]['avg_quality'] += signal['quality_metrics']['win_probability']
        
        print(f"\n🏆 ТОП ПАРЫ ПО КАЧЕСТВУ:")
        for pair, stats in sorted(pair_analysis.items(), 
                                key=lambda x: x[1]['strict']/x[1]['total'], reverse=True):
            strict_rate = stats['strict'] / stats['total'] * 100
            avg_quality = stats['avg_quality'] / stats['total'] * 100
            print(f"{pair}: {stats['strict']}/{stats['total']} strict ({strict_rate:.1f}%), "
                  f"качество {avg_quality:.1f}%")
        
        # Рекомендации
        print(f"\n💡 КЛЮЧЕВЫЕ РЕКОМЕНДАЦИИ:")
        print("1. Фокусируйтесь только на STRICT сигналах")
        print("2. Используйте H4/D1 bias для фильтрации направления")
        print("3. Торгуйте только major пары для лучшей ликвидности")
        print("4. Используйте лимитные ордера для снижения комиссий")
        print("5. Удерживайте позиции 4-12 часов для лучшего R/R")
        
        return {
            'total_signals': total_signals,
            'strict_signals': strict_signals,
            'medium_signals': medium_signals,
            'loose_signals': loose_signals,
            'pair_analysis': pair_analysis
        }

def main():
    """Основная функция для запуска оптимизированной системы"""
    print("🚀 ЗАПУСК ОПТИМИЗИРОВАННОЙ ТОРГОВОЙ СИСТЕМЫ V2.0")
    print("="*60)
    
    # Создание анализатора
    analyzer = OptimizedTradingAnalyzer()
    
    # Генерация данных
    print("📊 Генерация данных для анализа...")
    data = analyzer.generate_sample_data(days=30)
    
    # Расчет индикаторов
    print("🔧 Расчет технических индикаторов...")
    for pair in analyzer.major_pairs:
        for tf in analyzer.timeframes:
            analyzer.data[pair][tf] = analyzer.calculate_technical_indicators(analyzer.data[pair][tf])
    
    # Генерация сигналов
    print("📈 Генерация торговых сигналов...")
    signals = analyzer.generate_signals()
    
    # Отображение сигналов
    print(f"\n🎯 НАЙДЕНО {len(signals)} СИГНАЛОВ:")
    print("="*60)
    
    for i, signal in enumerate(signals, 1):
        print(f"\n{i}. {signal['pair']} - {signal['signal_type']} ({signal['signal_level'].upper()})")
        print(f"   Entry: ${signal['entry_price']:.2f} | SL: ${signal['stop_loss']:.2f} | TP: ${signal['take_profit']:.2f}")
        print(f"   R/R: {signal['quality_metrics']['risk_reward_ratio']:.2f} | Win Rate: {signal['quality_metrics']['win_probability']:.1%}")
        print(f"   Bias: {signal['bias'].upper()} | Liquidity: {signal['quality_metrics']['liquidity'].upper()}")
    
    # Показ Decision Card для лучшего сигнала
    if signals:
        best_signal = max(signals, key=lambda x: x['quality_metrics']['expected_value'])
        print(f"\n🏆 ЛУЧШИЙ СИГНАЛ:")
        print(analyzer.create_decision_card(best_signal))
    
    # Визуализация
    print("\n📊 Создание визуализации...")
    analyzer.visualize_market_analysis()
    
    # Генерация отчета
    print("\n📋 Генерация отчета...")
    report = analyzer.generate_trading_report()
    
    print("\n✅ Анализ завершен!")

if __name__ == "__main__":
    main()
