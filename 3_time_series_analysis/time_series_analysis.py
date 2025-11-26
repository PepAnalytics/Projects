"""
Анализ временных рядов и прогнозирование
Автор: Аналитик данных
Дата: 2024
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from prophet import Prophet
from statsmodels.tsa.seasonal import seasonal_decompose
from statsmodels.tsa.stattools import adfuller
from statsmodels.tsa.arima.model import ARIMA
from statsmodels.graphics.tsaplots import plot_acf, plot_pacf
from sklearn.metrics import mean_absolute_error, mean_squared_error
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import warnings
warnings.filterwarnings('ignore')

class TimeSeriesAnalyzer:
    """Класс для анализа временных рядов"""
    
    def __init__(self):
        """Инициализация класса"""
        self.data = None
        self.prophet_model = None
        self.arima_model = None
        
    def generate_sample_data(self, periods=1095):  # 3 года данных
        """Генерация примерных данных временного ряда"""
        np.random.seed(42)
        
        # Создание временного ряда с трендом, сезонностью и шумом
        dates = pd.date_range('2021-01-01', periods=periods, freq='D')
        
        # Базовый тренд (растущий)
        trend = np.linspace(100, 200, periods)
        
        # Сезонность (годовая)
        seasonal = 20 * np.sin(2 * np.pi * np.arange(periods) / 365.25)
        
        # Недельная сезонность
        weekly = 10 * np.sin(2 * np.pi * np.arange(periods) / 7)
        
        # Случайный шум
        noise = np.random.normal(0, 5, periods)
        
        # Создание аномалий (5% данных)
        anomaly_indices = np.random.choice(periods, size=int(periods * 0.05), replace=False)
        anomalies = np.zeros(periods)
        anomalies[anomaly_indices] = np.random.normal(0, 30, len(anomaly_indices))
        
        # Итоговый временной ряд
        values = trend + seasonal + weekly + noise + anomalies
        values = np.maximum(values, 0)  # Отрицательные значения невозможны
        
        # Создание DataFrame
        self.data = pd.DataFrame({
            'ds': dates,
            'y': values
        })
        
        # Добавление дополнительных признаков
        self.data['year'] = self.data['ds'].dt.year
        self.data['month'] = self.data['ds'].dt.month
        self.data['day_of_week'] = self.data['ds'].dt.dayofweek
        self.data['is_weekend'] = self.data['ds'].dt.dayofweek.isin([5, 6]).astype(int)
        self.data['quarter'] = self.data['ds'].dt.quarter
        
        return self.data
    
    def explore_data(self):
        """Исследовательский анализ временного ряда"""
        print("=== ИССЛЕДОВАТЕЛЬСКИЙ АНАЛИЗ ===")
        print(f"Период данных: {self.data['ds'].min()} - {self.data['ds'].max()}")
        print(f"Количество наблюдений: {len(self.data)}")
        print(f"Среднее значение: {self.data['y'].mean():.2f}")
        print(f"Стандартное отклонение: {self.data['y'].std():.2f}")
        print(f"Минимум: {self.data['y'].min():.2f}")
        print(f"Максимум: {self.data['y'].max():.2f}")
        
        # Проверка на пропуски
        missing_values = self.data['y'].isnull().sum()
        print(f"Пропущенные значения: {missing_values}")
        
        return self.data.describe()
    
    def visualize_time_series(self):
        """Визуализация временного ряда"""
        fig, axes = plt.subplots(2, 2, figsize=(16, 12))
        
        # Основной график временного ряда
        axes[0, 0].plot(self.data['ds'], self.data['y'], linewidth=1, alpha=0.8)
        axes[0, 0].set_title('Временной ряд', fontsize=14, fontweight='bold')
        axes[0, 0].set_xlabel('Дата')
        axes[0, 0].set_ylabel('Значение')
        axes[0, 0].grid(True, alpha=0.3)
        
        # Распределение значений
        axes[0, 1].hist(self.data['y'], bins=50, alpha=0.7, color='skyblue', edgecolor='black')
        axes[0, 1].set_title('Распределение значений', fontsize=14, fontweight='bold')
        axes[0, 1].set_xlabel('Значение')
        axes[0, 1].set_ylabel('Частота')
        axes[0, 1].grid(True, alpha=0.3)
        
        # Скользящие средние
        window_7 = self.data['y'].rolling(window=7).mean()
        window_30 = self.data['y'].rolling(window=30).mean()
        
        axes[1, 0].plot(self.data['ds'], self.data['y'], alpha=0.3, label='Исходные данные')
        axes[1, 0].plot(self.data['ds'], window_7, label='7-дневное скользящее среднее', linewidth=2)
        axes[1, 0].plot(self.data['ds'], window_30, label='30-дневное скользящее среднее', linewidth=2)
        axes[1, 0].set_title('Скользящие средние', fontsize=14, fontweight='bold')
        axes[1, 0].set_xlabel('Дата')
        axes[1, 0].set_ylabel('Значение')
        axes[1, 0].legend()
        axes[1, 0].grid(True, alpha=0.3)
        
        # Box plot по месяцам
        monthly_data = []
        months = []
        for month in range(1, 13):
            month_data = self.data[self.data['month'] == month]['y']
            if len(month_data) > 0:
                monthly_data.append(month_data)
                months.append(f'{month:02d}')
        
        axes[1, 1].boxplot(monthly_data, labels=months)
        axes[1, 1].set_title('Распределение по месяцам', fontsize=14, fontweight='bold')
        axes[1, 1].set_xlabel('Месяц')
        axes[1, 1].set_ylabel('Значение')
        axes[1, 1].grid(True, alpha=0.3)
        
        plt.tight_layout()
        plt.savefig('time_series_exploration.png', dpi=300, bbox_inches='tight')
        plt.show()
    
    def seasonal_decomposition(self):
        """Декомпозиция временного ряда"""
        # Установка даты как индекс
        ts_data = self.data.set_index('ds')['y']
        
        # Декомпозиция
        decomposition = seasonal_decompose(ts_data, model='additive', period=365)
        
        # Визуализация декомпозиции
        fig, axes = plt.subplots(4, 1, figsize=(15, 12))
        
        decomposition.observed.plot(ax=axes[0], title='Исходный ряд')
        decomposition.trend.plot(ax=axes[1], title='Тренд')
        decomposition.seasonal.plot(ax=axes[2], title='Сезонность')
        decomposition.resid.plot(ax=axes[3], title='Остатки')
        
        for ax in axes:
            ax.grid(True, alpha=0.3)
        
        plt.tight_layout()
        plt.savefig('seasonal_decomposition.png', dpi=300, bbox_inches='tight')
        plt.show()
        
        return decomposition
    
    def test_stationarity(self):
        """Тест стационарности (ADF тест)"""
        result = adfuller(self.data['y'])
        
        print("=== ТЕСТ СТАЦИОНАРНОСТИ (ADF) ===")
        print(f"ADF Statistic: {result[0]:.6f}")
        print(f"p-value: {result[1]:.6f}")
        print(f"Critical Values:")
        for key, value in result[4].items():
            print(f"\t{key}: {value:.6f}")
        
        if result[1] <= 0.05:
            print("Ряд стационарен (p-value <= 0.05)")
        else:
            print("Ряд нестационарен (p-value > 0.05)")
        
        return result
    
    def plot_acf_pacf(self):
        """Графики ACF и PACF"""
        fig, axes = plt.subplots(1, 2, figsize=(15, 6))
        
        plot_acf(self.data['y'], ax=axes[0], lags=40)
        axes[0].set_title('Автокорреляционная функция (ACF)')
        
        plot_pacf(self.data['y'], ax=axes[1], lags=40)
        axes[1].set_title('Частичная автокорреляционная функция (PACF)')
        
        plt.tight_layout()
        plt.savefig('acf_pacf.png', dpi=300, bbox_inches='tight')
        plt.show()
    
    def fit_prophet_model(self, periods=365):
        """Обучение модели Prophet"""
        print("=== ОБУЧЕНИЕ МОДЕЛИ PROPHET ===")
        
        # Создание модели Prophet
        self.prophet_model = Prophet(
            yearly_seasonality=True,
            weekly_seasonality=True,
            daily_seasonality=False,
            seasonality_mode='additive'
        )
        
        # Обучение модели
        self.prophet_model.fit(self.data)
        
        # Создание будущих дат для прогноза
        future = self.prophet_model.make_future_dataframe(periods=periods)
        
        # Прогнозирование
        forecast = self.prophet_model.predict(future)
        
        # Визуализация результатов
        fig = self.prophet_model.plot(forecast, figsize=(15, 8))
        plt.title('Прогноз Prophet', fontsize=16, fontweight='bold')
        plt.xlabel('Дата')
        plt.ylabel('Значение')
        plt.grid(True, alpha=0.3)
        plt.savefig('prophet_forecast.png', dpi=300, bbox_inches='tight')
        plt.show()
        
        # Компоненты прогноза
        fig2 = self.prophet_model.plot_components(forecast, figsize=(15, 10))
        plt.savefig('prophet_components.png', dpi=300, bbox_inches='tight')
        plt.show()
        
        return forecast
    
    def fit_arima_model(self, order=(1, 1, 1)):
        """Обучение модели ARIMA"""
        print("=== ОБУЧЕНИЕ МОДЕЛИ ARIMA ===")
        
        # Разделение на train/test
        train_size = int(len(self.data) * 0.8)
        train_data = self.data['y'][:train_size]
        test_data = self.data['y'][train_size:]
        
        # Обучение ARIMA модели
        self.arima_model = ARIMA(train_data, order=order)
        fitted_model = self.arima_model.fit()
        
        # Прогнозирование
        forecast_steps = len(test_data)
        forecast = fitted_model.forecast(steps=forecast_steps)
        
        # Оценка качества
        mae = mean_absolute_error(test_data, forecast)
        mse = mean_squared_error(test_data, forecast)
        rmse = np.sqrt(mse)
        
        print(f"MAE: {mae:.2f}")
        print(f"MSE: {mse:.2f}")
        print(f"RMSE: {rmse:.2f}")
        
        # Визуализация прогноза
        plt.figure(figsize=(15, 8))
        
        # Обучающие данные
        train_dates = self.data['ds'][:train_size]
        plt.plot(train_dates, train_data, label='Обучающие данные', color='blue', alpha=0.7)
        
        # Тестовые данные
        test_dates = self.data['ds'][train_size:]
        plt.plot(test_dates, test_data, label='Фактические значения', color='green', linewidth=2)
        
        # Прогноз
        plt.plot(test_dates, forecast, label='Прогноз ARIMA', color='red', linewidth=2, linestyle='--')
        
        plt.title('Прогноз ARIMA', fontsize=16, fontweight='bold')
        plt.xlabel('Дата')
        plt.ylabel('Значение')
        plt.legend()
        plt.grid(True, alpha=0.3)
        plt.savefig('arima_forecast.png', dpi=300, bbox_inches='tight')
        plt.show()
        
        return {
            'model': fitted_model,
            'forecast': forecast,
            'mae': mae,
            'mse': mse,
            'rmse': rmse
        }
    
    def detect_anomalies(self, threshold=2):
        """Обнаружение аномалий"""
        # Использование z-score для обнаружения аномалий
        z_scores = np.abs((self.data['y'] - self.data['y'].mean()) / self.data['y'].std())
        anomalies = z_scores > threshold
        
        # Визуализация аномалий
        plt.figure(figsize=(15, 8))
        
        # Обычные точки
        normal_data = self.data[~anomalies]
        plt.scatter(normal_data['ds'], normal_data['y'], alpha=0.6, color='blue', label='Нормальные данные')
        
        # Аномалии
        anomaly_data = self.data[anomalies]
        plt.scatter(anomaly_data['ds'], anomaly_data['y'], color='red', s=50, label='Аномалии', zorder=5)
        
        plt.title('Обнаружение аномалий', fontsize=16, fontweight='bold')
        plt.xlabel('Дата')
        plt.ylabel('Значение')
        plt.legend()
        plt.grid(True, alpha=0.3)
        plt.savefig('anomaly_detection.png', dpi=300, bbox_inches='tight')
        plt.show()
        
        print(f"Обнаружено аномалий: {anomalies.sum()}")
        print(f"Процент аномалий: {anomalies.mean() * 100:.2f}%")
        
        return anomalies
    
    def generate_insights(self):
        """Генерация инсайтов из анализа"""
        insights = []
        
        # Анализ тренда
        first_half = self.data['y'][:len(self.data)//2].mean()
        second_half = self.data['y'][len(self.data)//2:].mean()
        trend_direction = "растущий" if second_half > first_half else "падающий"
        trend_strength = abs(second_half - first_half) / first_half * 100
        
        insights.append(f"Общий тренд: {trend_direction} ({trend_strength:.1f}% изменение)")
        
        # Сезонность
        monthly_means = self.data.groupby('month')['y'].mean()
        best_month = monthly_means.idxmax()
        worst_month = monthly_means.idxmin()
        seasonal_amplitude = (monthly_means.max() - monthly_means.min()) / monthly_means.mean() * 100
        
        insights.append(f"Сезонная амплитуда: {seasonal_amplitude:.1f}%")
        insights.append(f"Лучший месяц: {best_month} ({monthly_means[best_month]:.1f})")
        insights.append(f"Худший месяц: {worst_month} ({monthly_means[worst_month]:.1f})")
        
        # Волатильность
        volatility = self.data['y'].std() / self.data['y'].mean() * 100
        insights.append(f"Волатильность: {volatility:.1f}%")
        
        # Аномалии
        z_scores = np.abs((self.data['y'] - self.data['y'].mean()) / self.data['y'].std())
        anomaly_rate = (z_scores > 2).mean() * 100
        insights.append(f"Уровень аномалий: {anomaly_rate:.1f}%")
        
        print("=== КЛЮЧЕВЫЕ ИНСАЙТЫ ===")
        for i, insight in enumerate(insights, 1):
            print(f"{i}. {insight}")
        
        return insights

def main():
    """Основная функция для запуска анализа"""
    print("🚀 ЗАПУСК АНАЛИЗА ВРЕМЕННЫХ РЯДОВ")
    print("=" * 50)
    
    # Создание анализатора
    analyzer = TimeSeriesAnalyzer()
    
    # Генерация данных
    print("📊 Генерация примерных данных...")
    data = analyzer.generate_sample_data(1095)  # 3 года
    
    # Исследовательский анализ
    print("\n🔍 Исследовательский анализ...")
    analyzer.explore_data()
    
    # Визуализация
    print("\n📈 Создание визуализаций...")
    analyzer.visualize_time_series()
    
    # Декомпозиция
    print("\n🔧 Декомпозиция временного ряда...")
    decomposition = analyzer.seasonal_decomposition()
    
    # Тест стационарности
    print("\n📊 Тест стационарности...")
    stationarity_result = analyzer.test_stationarity()
    
    # ACF/PACF
    print("\n📈 Анализ автокорреляции...")
    analyzer.plot_acf_pacf()
    
    # Модель Prophet
    print("\n🤖 Обучение модели Prophet...")
    prophet_forecast = analyzer.fit_prophet_model()
    
    # Модель ARIMA
    print("\n🎯 Обучение модели ARIMA...")
    arima_results = analyzer.fit_arima_model()
    
    # Обнаружение аномалий
    print("\n🚨 Обнаружение аномалий...")
    anomalies = analyzer.detect_anomalies()
    
    # Генерация инсайтов
    print("\n💡 Генерация инсайтов...")
    insights = analyzer.generate_insights()
    
    print("\n✅ Анализ временных рядов завершен!")

if __name__ == "__main__":
    main()
