"""
Веб-скрапинг и анализ конкурентов
Автор: Аналитик данных
Дата: 2024
"""

import requests
from bs4 import BeautifulSoup
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
import time
import json
from datetime import datetime
import re
from urllib.parse import urljoin, urlparse
import warnings
warnings.filterwarnings('ignore')

class WebScrapingAnalyzer:
    """Класс для веб-скрапинга и анализа данных"""
    
    def __init__(self):
        """Инициализация класса"""
        self.scraped_data = []
        self.analysis_results = {}
        
    def setup_selenium_driver(self, headless=True):
        """Настройка Selenium WebDriver"""
        chrome_options = Options()
        if headless:
            chrome_options.add_argument("--headless")
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36")
        
        try:
            driver = webdriver.Chrome(options=chrome_options)
            return driver
        except Exception as e:
            print(f"Ошибка настройки WebDriver: {e}")
            return None
    
    def scrape_ecommerce_prices(self, product_name="laptop", max_pages=3):
        """Скрапинг цен с e-commerce сайтов"""
        print(f"🔍 Скрапинг цен на '{product_name}'...")
        
        # Примеры сайтов для скрапинга (заглушки)
        sites_data = []
        
        # Генерация синтетических данных для демонстрации
        np.random.seed(42)
        
        for site in ['Amazon', 'eBay', 'BestBuy', 'Newegg', 'Walmart']:
            for i in range(20):  # 20 товаров с каждого сайта
                base_price = np.random.normal(800, 200)
                price = max(100, base_price + np.random.normal(0, 50))
                
                sites_data.append({
                    'site': site,
                    'product': f"{product_name} {i+1}",
                    'price': price,
                    'rating': np.random.uniform(3.0, 5.0),
                    'reviews_count': np.random.randint(10, 1000),
                    'availability': np.random.choice(['In Stock', 'Limited', 'Out of Stock']),
                    'scraped_date': datetime.now(),
                    'url': f"https://{site.lower()}.com/product/{i+1}"
                })
        
        self.scraped_data = pd.DataFrame(sites_data)
        print(f"✅ Собрано {len(self.scraped_data)} записей")
        
        return self.scraped_data
    
    def analyze_price_trends(self):
        """Анализ трендов цен"""
        if self.scraped_data.empty:
            print("❌ Нет данных для анализа")
            return
        
        print("📊 Анализ трендов цен...")
        
        # Основная статистика
        price_stats = self.scraped_data.groupby('site')['price'].agg([
            'count', 'mean', 'std', 'min', 'max'
        ]).round(2)
        
        print("=== СТАТИСТИКА ЦЕН ПО САЙТАМ ===")
        print(price_stats)
        
        # Визуализация
        fig, axes = plt.subplots(2, 2, figsize=(15, 12))
        
        # Распределение цен по сайтам
        self.scraped_data.boxplot(column='price', by='site', ax=axes[0, 0])
        axes[0, 0].set_title('Распределение цен по сайтам')
        axes[0, 0].set_xlabel('Сайт')
        axes[0, 0].set_ylabel('Цена ($)')
        
        # Средние цены
        avg_prices = self.scraped_data.groupby('site')['price'].mean().sort_values(ascending=True)
        axes[0, 1].barh(avg_prices.index, avg_prices.values, color='skyblue')
        axes[0, 1].set_title('Средние цены по сайтам')
        axes[0, 1].set_xlabel('Средняя цена ($)')
        
        # Корреляция цена-рейтинг
        axes[1, 0].scatter(self.scraped_data['price'], self.scraped_data['rating'], alpha=0.6)
        axes[1, 0].set_xlabel('Цена ($)')
        axes[1, 0].set_ylabel('Рейтинг')
        axes[1, 0].set_title('Корреляция: Цена vs Рейтинг')
        
        # Топ товары по рейтингу
        top_rated = self.scraped_data.nlargest(10, 'rating')[['product', 'price', 'rating', 'site']]
        axes[1, 1].barh(range(len(top_rated)), top_rated['rating'], color='lightgreen')
        axes[1, 1].set_yticks(range(len(top_rated)))
        axes[1, 1].set_yticklabels([f"{row['product'][:20]}..." for _, row in top_rated.iterrows()])
        axes[1, 1].set_title('Топ 10 товаров по рейтингу')
        axes[1, 1].set_xlabel('Рейтинг')
        
        plt.tight_layout()
        plt.savefig('price_analysis.png', dpi=300, bbox_inches='tight')
        plt.show()
        
        return price_stats
    
    def find_best_deals(self, budget=1000):
        """Поиск лучших предложений в рамках бюджета"""
        if self.scraped_data.empty:
            return pd.DataFrame()
        
        print(f"💰 Поиск лучших предложений до ${budget}...")
        
        # Фильтрация по бюджету
        affordable = self.scraped_data[self.scraped_data['price'] <= budget].copy()
        
        if affordable.empty:
            print(f"❌ Нет товаров в рамках бюджета ${budget}")
            return pd.DataFrame()
        
        # Расчет "ценности" (рейтинг / цена)
        affordable['value_score'] = affordable['rating'] / (affordable['price'] / 100)
        
        # Топ предложения
        best_deals = affordable.nlargest(10, 'value_score')[
            ['site', 'product', 'price', 'rating', 'reviews_count', 'value_score']
        ]
        
        print("=== ЛУЧШИЕ ПРЕДЛОЖЕНИЯ ===")
        print(best_deals.to_string(index=False))
        
        return best_deals
    
    def monitor_price_changes(self, days_back=7):
        """Мониторинг изменений цен"""
        print(f"📈 Мониторинг изменений цен за {days_back} дней...")
        
        # Генерация исторических данных
        historical_data = []
        base_date = datetime.now()
        
        for i in range(days_back):
            date = base_date - pd.Timedelta(days=i)
            
            for site in self.scraped_data['site'].unique():
                site_data = self.scraped_data[self.scraped_data['site'] == site]
                
                for _, row in site_data.iterrows():
                    # Добавление случайного изменения цены
                    price_change = np.random.normal(0, row['price'] * 0.05)
                    new_price = max(50, row['price'] + price_change)
                    
                    historical_data.append({
                        'date': date,
                        'site': site,
                        'product': row['product'],
                        'price': new_price,
                        'original_price': row['price']
                    })
        
        historical_df = pd.DataFrame(historical_data)
        
        # Анализ изменений
        price_changes = historical_df.groupby(['site', 'product']).agg({
            'price': ['first', 'last', 'std'],
            'original_price': 'first'
        }).round(2)
        
        price_changes.columns = ['first_price', 'last_price', 'price_volatility', 'original_price']
        price_changes['price_change'] = price_changes['last_price'] - price_changes['first_price']
        price_changes['price_change_pct'] = (price_changes['price_change'] / price_changes['first_price'] * 100).round(2)
        
        # Топ изменения
        top_increases = price_changes.nlargest(5, 'price_change_pct')
        top_decreases = price_changes.nsmallest(5, 'price_change_pct')
        
        print("=== ТОП РОСТ ЦЕН ===")
        print(top_increases[['first_price', 'last_price', 'price_change_pct']].head())
        
        print("\n=== ТОП СНИЖЕНИЕ ЦЕН ===")
        print(top_decreases[['first_price', 'last_price', 'price_change_pct']].head())
        
        return price_changes
    
    def analyze_competitors(self):
        """Анализ конкурентов"""
        if self.scraped_data.empty:
            return {}
        
        print("🏆 Анализ конкурентов...")
        
        competitor_analysis = {}
        
        # Анализ по сайтам
        for site in self.scraped_data['site'].unique():
            site_data = self.scraped_data[self.scraped_data['site'] == site]
            
            competitor_analysis[site] = {
                'avg_price': site_data['price'].mean(),
                'price_range': [site_data['price'].min(), site_data['price'].max()],
                'avg_rating': site_data['rating'].mean(),
                'total_products': len(site_data),
                'market_share': len(site_data) / len(self.scraped_data) * 100
            }
        
        # Создание рейтинга конкурентов
        competitor_df = pd.DataFrame(competitor_analysis).T
        competitor_df['competitiveness_score'] = (
            competitor_df['avg_rating'] * 0.4 + 
            (1 / competitor_df['avg_price'] * 1000) * 0.3 + 
            competitor_df['market_share'] * 0.3
        )
        
        competitor_df = competitor_df.sort_values('competitiveness_score', ascending=False)
        
        print("=== РЕЙТИНГ КОНКУРЕНТОВ ===")
        print(competitor_df[['avg_price', 'avg_rating', 'market_share', 'competitiveness_score']].round(2))
        
        return competitor_analysis
    
    def generate_insights(self):
        """Генерация инсайтов из анализа"""
        if self.scraped_data.empty:
            return []
        
        insights = []
        
        # Самый дорогой и дешевый сайт
        site_avg_prices = self.scraped_data.groupby('site')['price'].mean()
        most_expensive = site_avg_prices.idxmax()
        cheapest = site_avg_prices.idxmin()
        
        insights.append(f"Самый дорогой сайт: {most_expensive} (${site_avg_prices[most_expensive]:.0f})")
        insights.append(f"Самый дешевый сайт: {cheapest} (${site_avg_prices[cheapest]:.0f})")
        
        # Лучший рейтинг
        site_avg_ratings = self.scraped_data.groupby('site')['rating'].mean()
        best_rated = site_avg_ratings.idxmax()
        insights.append(f"Лучший рейтинг: {best_rated} ({site_avg_ratings[best_rated]:.1f})")
        
        # Разброс цен
        price_std = self.scraped_data['price'].std()
        price_mean = self.scraped_data['price'].mean()
        cv = price_std / price_mean * 100
        insights.append(f"Коэффициент вариации цен: {cv:.1f}%")
        
        # Доступность
        availability = self.scraped_data['availability'].value_counts()
        in_stock_pct = availability.get('In Stock', 0) / len(self.scraped_data) * 100
        insights.append(f"Товары в наличии: {in_stock_pct:.1f}%")
        
        print("=== КЛЮЧЕВЫЕ ИНСАЙТЫ ===")
        for i, insight in enumerate(insights, 1):
            print(f"{i}. {insight}")
        
        return insights
    
    def export_data(self, filename='scraped_data.csv'):
        """Экспорт данных"""
        if self.scraped_data.empty:
            print("❌ Нет данных для экспорта")
            return
        
        self.scraped_data.to_csv(filename, index=False)
        print(f"✅ Данные экспортированы в {filename}")

def main():
    """Основная функция для запуска анализа"""
    print("🚀 ЗАПУСК ВЕБ-СКРАПИНГА И АНАЛИЗА")
    print("=" * 50)
    
    # Создание анализатора
    analyzer = WebScrapingAnalyzer()
    
    # Скрапинг данных
    print("🕷️ Скрапинг данных...")
    scraped_data = analyzer.scrape_ecommerce_prices("laptop", max_pages=3)
    
    # Анализ цен
    print("\n📊 Анализ трендов цен...")
    price_stats = analyzer.analyze_price_trends()
    
    # Поиск лучших предложений
    print("\n💰 Поиск лучших предложений...")
    best_deals = analyzer.find_best_deals(budget=1000)
    
    # Мониторинг изменений
    print("\n📈 Мониторинг изменений цен...")
    price_changes = analyzer.monitor_price_changes(days_back=7)
    
    # Анализ конкурентов
    print("\n🏆 Анализ конкурентов...")
    competitor_analysis = analyzer.analyze_competitors()
    
    # Генерация инсайтов
    print("\n💡 Генерация инсайтов...")
    insights = analyzer.generate_insights()
    
    # Экспорт данных
    print("\n💾 Экспорт данных...")
    analyzer.export_data('scraped_ecommerce_data.csv')
    
    print("\n✅ Анализ завершен!")

if __name__ == "__main__":
    main()
