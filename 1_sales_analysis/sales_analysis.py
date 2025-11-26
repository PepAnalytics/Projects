"""
Анализ продаж и прогнозирование
Автор: Аналитик данных
Дата: 2024
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.preprocessing import LabelEncoder
import warnings
warnings.filterwarnings('ignore')

class SalesAnalyzer:
    """Класс для анализа данных о продажах"""
    
    def __init__(self, data_path):
        """Инициализация с загрузкой данных"""
        self.data = pd.read_csv(data_path)
        self.model = None
        self.le_dict = {}
        
    def load_sample_data(self):
        """Создание примерных данных для демонстрации"""
        np.random.seed(42)
        n_samples = 1000
        
        # Создание синтетических данных
        dates = pd.date_range('2022-01-01', periods=n_samples, freq='D')
        categories = np.random.choice(['Electronics', 'Clothing', 'Books', 'Home'], n_samples)
        regions = np.random.choice(['North', 'South', 'East', 'West'], n_samples)
        
        # Создание данных с сезонностью
        seasonal_factor = 1 + 0.3 * np.sin(2 * np.pi * np.arange(n_samples) / 365)
        trend = np.linspace(100, 150, n_samples)
        noise = np.random.normal(0, 10, n_samples)
        
        sales = trend * seasonal_factor + noise
        sales = np.maximum(sales, 0)  # Отрицательные продажи невозможны
        
        self.data = pd.DataFrame({
            'date': dates,
            'category': categories,
            'region': regions,
            'sales_amount': sales,
            'quantity': np.random.poisson(5, n_samples),
            'customer_id': np.random.randint(1, 200, n_samples)
        })
        
        return self.data
    
    def explore_data(self):
        """Исследовательский анализ данных"""
        print("=== ОСНОВНАЯ ИНФОРМАЦИЯ О ДАННЫХ ===")
        print(f"Размер датасета: {self.data.shape}")
        print(f"Период данных: {self.data['date'].min()} - {self.data['date'].max()}")
        print("\n=== СТАТИСТИКИ ===")
        print(self.data.describe())
        
        print("\n=== ПРОПУЩЕННЫЕ ЗНАЧЕНИЯ ===")
        print(self.data.isnull().sum())
        
        return self.data.describe()
    
    def visualize_trends(self):
        """Визуализация трендов продаж"""
        fig, axes = plt.subplots(2, 2, figsize=(15, 10))
        
        # График продаж по времени
        daily_sales = self.data.groupby('date')['sales_amount'].sum()
        axes[0, 0].plot(daily_sales.index, daily_sales.values)
        axes[0, 0].set_title('Динамика продаж по дням')
        axes[0, 0].set_xlabel('Дата')
        axes[0, 0].set_ylabel('Сумма продаж')
        
        # Продажи по категориям
        category_sales = self.data.groupby('category')['sales_amount'].sum()
        axes[0, 1].bar(category_sales.index, category_sales.values)
        axes[0, 1].set_title('Продажи по категориям')
        axes[0, 1].set_xlabel('Категория')
        axes[0, 1].set_ylabel('Сумма продаж')
        
        # Продажи по регионам
        region_sales = self.data.groupby('region')['sales_amount'].sum()
        axes[1, 0].pie(region_sales.values, labels=region_sales.index, autopct='%1.1f%%')
        axes[1, 0].set_title('Распределение продаж по регионам')
        
        # Корреляционная матрица
        numeric_cols = self.data.select_dtypes(include=[np.number]).columns
        corr_matrix = self.data[numeric_cols].corr()
        sns.heatmap(corr_matrix, annot=True, cmap='coolwarm', ax=axes[1, 1])
        axes[1, 1].set_title('Корреляционная матрица')
        
        plt.tight_layout()
        plt.savefig('sales_trends.png', dpi=300, bbox_inches='tight')
        plt.show()
    
    def prepare_features(self):
        """Подготовка признаков для модели"""
        df = self.data.copy()
        
        # Извлечение временных признаков
        df['year'] = df['date'].dt.year
        df['month'] = df['date'].dt.month
        df['day_of_week'] = df['date'].dt.dayofweek
        df['is_weekend'] = df['day_of_week'].isin([5, 6]).astype(int)
        
        # Кодирование категориальных переменных
        categorical_cols = ['category', 'region']
        for col in categorical_cols:
            le = LabelEncoder()
            df[f'{col}_encoded'] = le.fit_transform(df[col])
            self.le_dict[col] = le
        
        # Создание скользящих средних
        df = df.sort_values('date')
        df['sales_ma_7'] = df['sales_amount'].rolling(window=7).mean()
        df['sales_ma_30'] = df['sales_amount'].rolling(window=30).mean()
        
        # Заполнение пропусков
        df['sales_ma_7'].fillna(df['sales_amount'].mean(), inplace=True)
        df['sales_ma_30'].fillna(df['sales_amount'].mean(), inplace=True)
        
        return df
    
    def train_model(self, test_size=0.2):
        """Обучение модели прогнозирования"""
        df = self.prepare_features()
        
        # Выбор признаков
        feature_cols = ['year', 'month', 'day_of_week', 'is_weekend', 
                       'category_encoded', 'region_encoded', 'quantity',
                       'sales_ma_7', 'sales_ma_30']
        
        X = df[feature_cols]
        y = df['sales_amount']
        
        # Разделение на train/test
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=test_size, random_state=42, shuffle=False
        )
        
        # Обучение модели
        self.model = RandomForestRegressor(n_estimators=100, random_state=42)
        self.model.fit(X_train, y_train)
        
        # Предсказания
        y_pred = self.model.predict(X_test)
        
        # Оценка качества
        mae = mean_absolute_error(y_test, y_pred)
        mse = mean_squared_error(y_test, y_pred)
        r2 = r2_score(y_test, y_pred)
        
        print("=== РЕЗУЛЬТАТЫ МОДЕЛИ ===")
        print(f"MAE: {mae:.2f}")
        print(f"MSE: {mse:.2f}")
        print(f"R²: {r2:.2f}")
        
        # Важность признаков
        feature_importance = pd.DataFrame({
            'feature': feature_cols,
            'importance': self.model.feature_importances_
        }).sort_values('importance', ascending=False)
        
        print("\n=== ВАЖНОСТЬ ПРИЗНАКОВ ===")
        print(feature_importance)
        
        return {
            'mae': mae,
            'mse': mse,
            'r2': r2,
            'feature_importance': feature_importance
        }
    
    def generate_insights(self):
        """Генерация бизнес-инсайтов"""
        insights = []
        
        # Анализ по категориям
        category_analysis = self.data.groupby('category').agg({
            'sales_amount': ['sum', 'mean', 'count'],
            'quantity': 'sum'
        }).round(2)
        
        best_category = category_analysis['sales_amount']['sum'].idxmax()
        insights.append(f"Лучшая категория по продажам: {best_category}")
        
        # Анализ по регионам
        region_analysis = self.data.groupby('region')['sales_amount'].sum()
        best_region = region_analysis.idxmax()
        insights.append(f"Лучший регион по продажам: {best_region}")
        
        # Сезонный анализ
        monthly_sales = self.data.groupby(self.data['date'].dt.month)['sales_amount'].sum()
        best_month = monthly_sales.idxmax()
        insights.append(f"Лучший месяц по продажам: {best_month}")
        
        # Тренд
        daily_sales = self.data.groupby('date')['sales_amount'].sum()
        trend = np.polyfit(range(len(daily_sales)), daily_sales.values, 1)[0]
        trend_direction = "растущий" if trend > 0 else "падающий"
        insights.append(f"Общий тренд продаж: {trend_direction}")
        
        print("=== КЛЮЧЕВЫЕ ИНСАЙТЫ ===")
        for i, insight in enumerate(insights, 1):
            print(f"{i}. {insight}")
        
        return insights

def main():
    """Основная функция для запуска анализа"""
    print("🚀 ЗАПУСК АНАЛИЗА ПРОДАЖ")
    print("=" * 50)
    
    # Создание анализатора
    analyzer = SalesAnalyzer("data/sales_data.csv")
    
    # Создание примерных данных
    print("📊 Создание примерных данных...")
    analyzer.load_sample_data()
    
    # Исследовательский анализ
    print("\n🔍 Исследовательский анализ...")
    analyzer.explore_data()
    
    # Визуализация
    print("\n📈 Создание визуализаций...")
    analyzer.visualize_trends()
    
    # Обучение модели
    print("\n🤖 Обучение модели прогнозирования...")
    model_results = analyzer.train_model()
    
    # Генерация инсайтов
    print("\n💡 Генерация бизнес-инсайтов...")
    insights = analyzer.generate_insights()
    
    print("\n✅ Анализ завершен!")
    print(f"Точность модели (R²): {model_results['r2']:.2f}")

if __name__ == "__main__":
    main()
