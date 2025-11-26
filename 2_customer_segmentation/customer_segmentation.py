"""
Анализ клиентской базы и сегментация
Автор: Аналитик данных
Дата: 2024
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import silhouette_score
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report, confusion_matrix
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import warnings
warnings.filterwarnings('ignore')

class CustomerSegmentation:
    """Класс для анализа и сегментации клиентов"""
    
    def __init__(self):
        """Инициализация класса"""
        self.data = None
        self.rfm_data = None
        self.scaler = StandardScaler()
        self.kmeans_model = None
        self.churn_model = None
        
    def generate_sample_data(self, n_customers=1000):
        """Генерация примерных данных о клиентах"""
        np.random.seed(42)
        
        # Создание базовых данных клиентов
        customer_ids = range(1, n_customers + 1)
        
        # Генерация данных с различными паттернами поведения
        # Сегмент 1: VIP клиенты (5%)
        vip_size = int(n_customers * 0.05)
        vip_customers = np.random.choice(customer_ids, vip_size, replace=False)
        
        # Сегмент 2: Лояльные клиенты (20%)
        loyal_size = int(n_customers * 0.20)
        loyal_customers = np.random.choice(
            [cid for cid in customer_ids if cid not in vip_customers], 
            loyal_size, replace=False
        )
        
        # Сегмент 3: Потенциальные лоялисты (30%)
        potential_size = int(n_customers * 0.30)
        potential_customers = np.random.choice(
            [cid for cid in customer_ids if cid not in vip_customers + loyal_customers.tolist()], 
            potential_size, replace=False
        )
        
        # Сегмент 4: Новые клиенты (25%)
        new_size = int(n_customers * 0.25)
        new_customers = np.random.choice(
            [cid for cid in customer_ids if cid not in vip_customers + loyal_customers.tolist() + potential_customers.tolist()], 
            new_size, replace=False
        )
        
        # Сегмент 5: Клиенты в группе риска (20%)
        at_risk_customers = [cid for cid in customer_ids if cid not in 
                           vip_customers + loyal_customers.tolist() + 
                           potential_customers.tolist() + new_customers.tolist()]
        
        # Создание данных о транзакциях
        transactions = []
        
        for customer_id in customer_ids:
            if customer_id in vip_customers:
                # VIP клиенты: много покупок, высокие суммы, недавние
                n_transactions = np.random.poisson(50)
                days_since_last = np.random.exponential(7)
                avg_amount = np.random.normal(500, 100)
            elif customer_id in loyal_customers:
                # Лояльные клиенты: регулярные покупки, средние суммы
                n_transactions = np.random.poisson(25)
                days_since_last = np.random.exponential(15)
                avg_amount = np.random.normal(200, 50)
            elif customer_id in potential_customers:
                # Потенциальные лоялисты: немного покупок, растут суммы
                n_transactions = np.random.poisson(10)
                days_since_last = np.random.exponential(30)
                avg_amount = np.random.normal(150, 40)
            elif customer_id in new_customers:
                # Новые клиенты: мало покупок, низкие суммы, недавние
                n_transactions = np.random.poisson(3)
                days_since_last = np.random.exponential(5)
                avg_amount = np.random.normal(100, 30)
            else:
                # Клиенты в группе риска: много покупок в прошлом, давно не покупали
                n_transactions = np.random.poisson(15)
                days_since_last = np.random.exponential(60)
                avg_amount = np.random.normal(120, 30)
            
            # Генерация транзакций
            for _ in range(n_transactions):
                transaction_date = pd.Timestamp.now() - pd.Timedelta(days=np.random.exponential(days_since_last))
                amount = max(0, np.random.normal(avg_amount, avg_amount * 0.3))
                
                transactions.append({
                    'customer_id': customer_id,
                    'transaction_date': transaction_date,
                    'amount': amount,
                    'product_category': np.random.choice(['Electronics', 'Clothing', 'Books', 'Home', 'Sports'])
                })
        
        # Создание DataFrame
        self.data = pd.DataFrame(transactions)
        
        # Добавление дополнительной информации о клиентах
        customer_info = []
        for customer_id in customer_ids:
            if customer_id in vip_customers:
                segment = 'VIP'
                age = np.random.normal(45, 10)
                income = np.random.normal(80000, 20000)
            elif customer_id in loyal_customers:
                segment = 'Loyal'
                age = np.random.normal(40, 12)
                income = np.random.normal(60000, 15000)
            elif customer_id in potential_customers:
                segment = 'Potential'
                age = np.random.normal(35, 10)
                income = np.random.normal(50000, 12000)
            elif customer_id in new_customers:
                segment = 'New'
                age = np.random.normal(30, 8)
                income = np.random.normal(45000, 10000)
            else:
                segment = 'At Risk'
                age = np.random.normal(50, 15)
                income = np.random.normal(40000, 15000)
            
            customer_info.append({
                'customer_id': customer_id,
                'age': max(18, min(80, age)),
                'income': max(20000, income),
                'true_segment': segment,
                'city': np.random.choice(['Moscow', 'SPb', 'Kazan', 'Novosibirsk', 'Yekaterinburg']),
                'gender': np.random.choice(['M', 'F'])
            })
        
        self.customer_info = pd.DataFrame(customer_info)
        
        return self.data, self.customer_info
    
    def calculate_rfm(self):
        """Расчет RFM метрик"""
        # Объединение данных
        df = self.data.merge(self.customer_info, on='customer_id')
        
        # Расчет RFM
        rfm = df.groupby('customer_id').agg({
            'transaction_date': lambda x: (df['transaction_date'].max() - x.max()).days,  # Recency
            'customer_id': 'count',  # Frequency
            'amount': 'sum'  # Monetary
        }).rename(columns={
            'transaction_date': 'Recency',
            'customer_id': 'Frequency',
            'amount': 'Monetary'
        })
        
        # Создание RFM скоров (1-5, где 5 - лучший)
        rfm['R_Score'] = pd.qcut(rfm['Recency'], 5, labels=[5,4,3,2,1])
        rfm['F_Score'] = pd.qcut(rfm['Frequency'].rank(method='first'), 5, labels=[1,2,3,4,5])
        rfm['M_Score'] = pd.qcut(rfm['Monetary'], 5, labels=[1,2,3,4,5])
        
        # Комбинированный RFM скор
        rfm['RFM_Score'] = rfm['R_Score'].astype(str) + rfm['F_Score'].astype(str) + rfm['M_Score'].astype(str)
        
        # RFM сегментация
        def rfm_segment(row):
            if row['R_Score'] >= 4 and row['F_Score'] >= 4 and row['M_Score'] >= 4:
                return 'Champions'
            elif row['R_Score'] >= 3 and row['F_Score'] >= 3 and row['M_Score'] >= 3:
                return 'Loyal Customers'
            elif row['R_Score'] >= 3 and row['F_Score'] >= 2 and row['M_Score'] >= 2:
                return 'Potential Loyalists'
            elif row['R_Score'] >= 4 and row['F_Score'] <= 2 and row['M_Score'] <= 2:
                return 'New Customers'
            elif row['R_Score'] <= 2 and row['F_Score'] >= 3 and row['M_Score'] >= 3:
                return 'At Risk'
            elif row['R_Score'] <= 2 and row['F_Score'] >= 2 and row['M_Score'] >= 2:
                return 'Cannot Lose Them'
            else:
                return 'Lost'
        
        rfm['Segment'] = rfm.apply(rfm_segment, axis=1)
        
        self.rfm_data = rfm
        return rfm
    
    def visualize_rfm(self):
        """Визуализация RFM анализа"""
        fig, axes = plt.subplots(2, 2, figsize=(16, 12))
        
        # Распределение сегментов
        segment_counts = self.rfm_data['Segment'].value_counts()
        axes[0, 0].pie(segment_counts.values, labels=segment_counts.index, autopct='%1.1f%%')
        axes[0, 0].set_title('Распределение клиентов по сегментам')
        
        # RFM heatmap
        rfm_pivot = self.rfm_data.groupby(['R_Score', 'F_Score'])['Monetary'].mean().unstack()
        sns.heatmap(rfm_pivot, annot=True, fmt='.0f', cmap='YlOrRd', ax=axes[0, 1])
        axes[0, 1].set_title('RFM Heatmap (Monetary Value)')
        
        # Распределение по Recency
        axes[1, 0].hist(self.rfm_data['Recency'], bins=20, alpha=0.7, color='skyblue')
        axes[1, 0].set_title('Распределение Recency')
        axes[1, 0].set_xlabel('Дни с последней покупки')
        axes[1, 0].set_ylabel('Количество клиентов')
        
        # Распределение по Frequency
        axes[1, 1].hist(self.rfm_data['Frequency'], bins=20, alpha=0.7, color='lightgreen')
        axes[1, 1].set_title('Распределение Frequency')
        axes[1, 1].set_xlabel('Количество покупок')
        axes[1, 1].set_ylabel('Количество клиентов')
        
        plt.tight_layout()
        plt.savefig('rfm_analysis.png', dpi=300, bbox_inches='tight')
        plt.show()
    
    def perform_clustering(self, n_clusters=5):
        """Выполнение кластеризации K-means"""
        # Подготовка данных для кластеризации
        X = self.rfm_data[['Recency', 'Frequency', 'Monetary']].copy()
        X_scaled = self.scaler.fit_transform(X)
        
        # Поиск оптимального количества кластеров
        silhouette_scores = []
        K_range = range(2, 11)
        
        for k in K_range:
            kmeans = KMeans(n_clusters=k, random_state=42)
            cluster_labels = kmeans.fit_predict(X_scaled)
            silhouette_avg = silhouette_score(X_scaled, cluster_labels)
            silhouette_scores.append(silhouette_avg)
        
        # Визуализация выбора количества кластеров
        plt.figure(figsize=(10, 6))
        plt.plot(K_range, silhouette_scores, 'bo-')
        plt.xlabel('Количество кластеров')
        plt.ylabel('Silhouette Score')
        plt.title('Выбор оптимального количества кластеров')
        plt.grid(True, alpha=0.3)
        plt.show()
        
        # Обучение финальной модели
        self.kmeans_model = KMeans(n_clusters=n_clusters, random_state=42)
        cluster_labels = self.kmeans_model.fit_predict(X_scaled)
        
        self.rfm_data['Cluster'] = cluster_labels
        
        # Анализ кластеров
        cluster_analysis = self.rfm_data.groupby('Cluster').agg({
            'Recency': 'mean',
            'Frequency': 'mean',
            'Monetary': 'mean',
            'customer_id': 'count'
        }).round(2)
        
        print("=== АНАЛИЗ КЛАСТЕРОВ ===")
        print(cluster_analysis)
        
        return cluster_analysis
    
    def visualize_clusters(self):
        """Визуализация кластеров"""
        fig = plt.figure(figsize=(15, 5))
        
        # 3D визуализация кластеров
        ax1 = fig.add_subplot(131, projection='3d')
        scatter = ax1.scatter(self.rfm_data['Recency'], 
                            self.rfm_data['Frequency'], 
                            self.rfm_data['Monetary'],
                            c=self.rfm_data['Cluster'], 
                            cmap='viridis', alpha=0.6)
        ax1.set_xlabel('Recency')
        ax1.set_ylabel('Frequency')
        ax1.set_zlabel('Monetary')
        ax1.set_title('3D Кластеризация RFM')
        
        # 2D проекции
        ax2 = fig.add_subplot(132)
        scatter2 = ax2.scatter(self.rfm_data['Recency'], 
                             self.rfm_data['Frequency'],
                             c=self.rfm_data['Cluster'], 
                             cmap='viridis', alpha=0.6)
        ax2.set_xlabel('Recency')
        ax2.set_ylabel('Frequency')
        ax2.set_title('Recency vs Frequency')
        
        ax3 = fig.add_subplot(133)
        scatter3 = ax3.scatter(self.rfm_data['Frequency'], 
                             self.rfm_data['Monetary'],
                             c=self.rfm_data['Cluster'], 
                             cmap='viridis', alpha=0.6)
        ax3.set_xlabel('Frequency')
        ax3.set_ylabel('Monetary')
        ax3.set_title('Frequency vs Monetary')
        
        plt.tight_layout()
        plt.savefig('clustering_visualization.png', dpi=300, bbox_inches='tight')
        plt.show()
    
    def build_churn_model(self):
        """Построение модели предсказания оттока клиентов"""
        # Создание целевой переменной (клиенты не покупали более 60 дней)
        self.rfm_data['is_churn'] = (self.rfm_data['Recency'] > 60).astype(int)
        
        # Подготовка признаков
        features = ['Recency', 'Frequency', 'Monetary', 'R_Score', 'F_Score', 'M_Score']
        X = self.rfm_data[features]
        y = self.rfm_data['is_churn']
        
        # Разделение на train/test
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42, stratify=y
        )
        
        # Обучение модели
        self.churn_model = RandomForestClassifier(n_estimators=100, random_state=42)
        self.churn_model.fit(X_train, y_train)
        
        # Предсказания
        y_pred = self.churn_model.predict(X_test)
        y_pred_proba = self.churn_model.predict_proba(X_test)[:, 1]
        
        # Оценка модели
        print("=== МОДЕЛЬ ПРЕДСКАЗАНИЯ ОТТОКА ===")
        print(classification_report(y_test, y_pred))
        
        # Важность признаков
        feature_importance = pd.DataFrame({
            'feature': features,
            'importance': self.churn_model.feature_importances_
        }).sort_values('importance', ascending=False)
        
        print("\n=== ВАЖНОСТЬ ПРИЗНАКОВ ===")
        print(feature_importance)
        
        return {
            'classification_report': classification_report(y_test, y_pred),
            'feature_importance': feature_importance
        }
    
    def generate_insights(self):
        """Генерация бизнес-инсайтов"""
        insights = []
        
        # Анализ сегментов
        segment_analysis = self.rfm_data.groupby('Segment').agg({
            'customer_id': 'count',
            'Monetary': 'mean',
            'Frequency': 'mean',
            'Recency': 'mean'
        }).round(2)
        
        # Топ сегмент по количеству клиентов
        top_segment = segment_analysis['customer_id'].idxmax()
        insights.append(f"Самый многочисленный сегмент: {top_segment} ({segment_analysis.loc[top_segment, 'customer_id']} клиентов)")
        
        # Топ сегмент по средней выручке
        top_revenue_segment = segment_analysis['Monetary'].idxmax()
        insights.append(f"Самый прибыльный сегмент: {top_revenue_segment} (средний чек: {segment_analysis.loc[top_revenue_segment, 'Monetary']:.0f})")
        
        # Анализ оттока
        churn_rate = self.rfm_data['is_churn'].mean() * 100
        insights.append(f"Уровень оттока клиентов: {churn_rate:.1f}%")
        
        # Рекомендации по сегментам
        if 'Champions' in segment_analysis.index:
            champions_count = segment_analysis.loc['Champions', 'customer_id']
            insights.append(f"VIP клиенты (Champions): {champions_count} - требуют особого внимания")
        
        if 'At Risk' in segment_analysis.index:
            at_risk_count = segment_analysis.loc['At Risk', 'customer_id']
            insights.append(f"Клиенты в группе риска: {at_risk_count} - нужны программы удержания")
        
        print("=== КЛЮЧЕВЫЕ ИНСАЙТЫ ===")
        for i, insight in enumerate(insights, 1):
            print(f"{i}. {insight}")
        
        print("\n=== ДЕТАЛЬНАЯ СТАТИСТИКА ПО СЕГМЕНТАМ ===")
        print(segment_analysis)
        
        return insights

def main():
    """Основная функция для запуска анализа"""
    print("🚀 ЗАПУСК АНАЛИЗА КЛИЕНТСКОЙ БАЗЫ")
    print("=" * 50)
    
    # Создание анализатора
    analyzer = CustomerSegmentation()
    
    # Генерация данных
    print("📊 Генерация примерных данных...")
    transactions, customer_info = analyzer.generate_sample_data(1000)
    
    print(f"Создано {len(transactions)} транзакций для {len(customer_info)} клиентов")
    
    # RFM анализ
    print("\n🔍 Выполнение RFM анализа...")
    rfm_data = analyzer.calculate_rfm()
    
    # Визуализация RFM
    print("\n📈 Создание визуализаций RFM...")
    analyzer.visualize_rfm()
    
    # Кластеризация
    print("\n🤖 Выполнение кластеризации...")
    cluster_analysis = analyzer.perform_clustering()
    
    # Визуализация кластеров
    print("\n📊 Визуализация кластеров...")
    analyzer.visualize_clusters()
    
    # Модель оттока
    print("\n🎯 Построение модели предсказания оттока...")
    churn_results = analyzer.build_churn_model()
    
    # Генерация инсайтов
    print("\n💡 Генерация бизнес-инсайтов...")
    insights = analyzer.generate_insights()
    
    print("\n✅ Анализ завершен!")

if __name__ == "__main__":
    main()
