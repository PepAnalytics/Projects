"""
SQL аналитика и оптимизация запросов
Автор: Аналитик данных
Дата: 2024
"""

import pandas as pd
import numpy as np
import sqlite3
import matplotlib.pyplot as plt
import seaborn as sns
from datetime import datetime, timedelta
import warnings
warnings.filterwarnings('ignore')

class SQLAnalytics:
    """Класс для SQL аналитики"""
    
    def __init__(self, db_path='ecommerce.db'):
        """Инициализация класса"""
        self.db_path = db_path
        self.conn = None
        self.setup_database()
        
    def setup_database(self):
        """Создание и настройка базы данных"""
        self.conn = sqlite3.connect(self.db_path)
        self.create_tables()
        self.populate_sample_data()
        
    def create_tables(self):
        """Создание таблиц в базе данных"""
        cursor = self.conn.cursor()
        
        # Таблица клиентов
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS customers (
            customer_id INTEGER PRIMARY KEY,
            first_name TEXT NOT NULL,
            last_name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            phone TEXT,
            city TEXT,
            state TEXT,
            registration_date DATE,
            age INTEGER,
            income REAL,
            gender TEXT
        )
        ''')
        
        # Таблица продуктов
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS products (
            product_id INTEGER PRIMARY KEY,
            product_name TEXT NOT NULL,
            category TEXT,
            subcategory TEXT,
            price REAL NOT NULL,
            cost REAL,
            brand TEXT,
            created_date DATE
        )
        ''')
        
        # Таблица заказов
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS orders (
            order_id INTEGER PRIMARY KEY,
            customer_id INTEGER,
            order_date DATE,
            total_amount REAL,
            status TEXT,
            payment_method TEXT,
            shipping_address TEXT,
            FOREIGN KEY (customer_id) REFERENCES customers (customer_id)
        )
        ''')
        
        # Таблица позиций заказов
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS order_items (
            order_item_id INTEGER PRIMARY KEY,
            order_id INTEGER,
            product_id INTEGER,
            quantity INTEGER,
            unit_price REAL,
            total_price REAL,
            FOREIGN KEY (order_id) REFERENCES orders (order_id),
            FOREIGN KEY (product_id) REFERENCES products (product_id)
        )
        ''')
        
        # Создание индексов для оптимизации
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_orders_customer_id ON orders(customer_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_orders_date ON orders(order_date)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_order_items_order_id ON order_items(order_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_order_items_product_id ON order_items(product_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_customers_city ON customers(city)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_products_category ON products(category)')
        
        self.conn.commit()
        print("✅ База данных и таблицы созданы")
    
    def populate_sample_data(self):
        """Заполнение базы данных тестовыми данными"""
        np.random.seed(42)
        
        # Проверка, есть ли уже данные
        cursor = self.conn.cursor()
        cursor.execute('SELECT COUNT(*) FROM customers')
        if cursor.fetchone()[0] > 0:
            print("📊 Данные уже существуют в базе")
            return
        
        print("📊 Генерация тестовых данных...")
        
        # Генерация клиентов
        n_customers = 1000
        cities = ['Moscow', 'SPb', 'Kazan', 'Novosibirsk', 'Yekaterinburg', 'Nizhny Novgorod']
        states = ['Moscow Oblast', 'Leningrad Oblast', 'Tatarstan', 'Novosibirsk Oblast', 'Sverdlovsk Oblast']
        
        customers_data = []
        for i in range(1, n_customers + 1):
            customers_data.append((
                i,
                f'Customer_{i}',
                f'LastName_{i}',
                f'customer{i}@email.com',
                f'+7{np.random.randint(9000000000, 9999999999)}',
                np.random.choice(cities),
                np.random.choice(states),
                datetime.now() - timedelta(days=np.random.randint(0, 365*2)),
                np.random.randint(18, 80),
                np.random.normal(60000, 20000),
                np.random.choice(['M', 'F'])
            ))
        
        cursor.executemany('''
        INSERT INTO customers VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', customers_data)
        
        # Генерация продуктов
        n_products = 200
        categories = ['Electronics', 'Clothing', 'Books', 'Home', 'Sports', 'Beauty']
        subcategories = {
            'Electronics': ['Laptops', 'Phones', 'Tablets', 'Accessories'],
            'Clothing': ['Men', 'Women', 'Kids', 'Accessories'],
            'Books': ['Fiction', 'Non-fiction', 'Educational', 'Children'],
            'Home': ['Furniture', 'Decor', 'Kitchen', 'Garden'],
            'Sports': ['Fitness', 'Outdoor', 'Team Sports', 'Equipment'],
            'Beauty': ['Skincare', 'Makeup', 'Hair', 'Fragrance']
        }
        brands = ['BrandA', 'BrandB', 'BrandC', 'BrandD', 'BrandE']
        
        products_data = []
        for i in range(1, n_products + 1):
            category = np.random.choice(categories)
            subcategory = np.random.choice(subcategories[category])
            base_price = np.random.exponential(100)
            cost = base_price * np.random.uniform(0.4, 0.7)
            
            products_data.append((
                i,
                f'Product_{i}',
                category,
                subcategory,
                base_price,
                cost,
                np.random.choice(brands),
                datetime.now() - timedelta(days=np.random.randint(0, 365))
            ))
        
        cursor.executemany('''
        INSERT INTO products VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', products_data)
        
        # Генерация заказов
        n_orders = 5000
        statuses = ['Completed', 'Pending', 'Cancelled', 'Shipped', 'Delivered']
        payment_methods = ['Credit Card', 'Debit Card', 'PayPal', 'Bank Transfer', 'Cash']
        
        orders_data = []
        for i in range(1, n_orders + 1):
            customer_id = np.random.randint(1, n_customers + 1)
            order_date = datetime.now() - timedelta(days=np.random.randint(0, 365))
            total_amount = np.random.exponential(150)
            
            orders_data.append((
                i,
                customer_id,
                order_date,
                total_amount,
                np.random.choice(statuses, p=[0.7, 0.1, 0.05, 0.1, 0.05]),
                np.random.choice(payment_methods),
                f'Address_{i}'
            ))
        
        cursor.executemany('''
        INSERT INTO orders VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', orders_data)
        
        # Генерация позиций заказов
        order_items_data = []
        item_id = 1
        
        for order_id in range(1, n_orders + 1):
            n_items = np.random.poisson(2.5) + 1  # 1-6 товаров в заказе
            
            for _ in range(n_items):
                product_id = np.random.randint(1, n_products + 1)
                quantity = np.random.randint(1, 5)
                
                # Получение цены продукта
                cursor.execute('SELECT price FROM products WHERE product_id = ?', (product_id,))
                unit_price = cursor.fetchone()[0]
                total_price = unit_price * quantity
                
                order_items_data.append((
                    item_id,
                    order_id,
                    product_id,
                    quantity,
                    unit_price,
                    total_price
                ))
                item_id += 1
        
        cursor.executemany('''
        INSERT INTO order_items VALUES (?, ?, ?, ?, ?, ?)
        ''', order_items_data)
        
        self.conn.commit()
        print(f"✅ Создано {n_customers} клиентов, {n_products} продуктов, {n_orders} заказов")
    
    def execute_query(self, query, description=""):
        """Выполнение SQL запроса с измерением времени"""
        if description:
            print(f"\n🔍 {description}")
        
        start_time = datetime.now()
        
        try:
            result = pd.read_sql_query(query, self.conn)
            execution_time = (datetime.now() - start_time).total_seconds()
            
            print(f"⏱️ Время выполнения: {execution_time:.3f} сек")
            print(f"📊 Результатов: {len(result)} строк")
            
            return result, execution_time
            
        except Exception as e:
            print(f"❌ Ошибка выполнения запроса: {e}")
            return None, 0
    
    def analyze_sales_trends(self):
        """Анализ трендов продаж"""
        print("\n" + "="*50)
        print("📈 АНАЛИЗ ТРЕНДОВ ПРОДАЖ")
        print("="*50)
        
        # 1. Продажи по месяцам
        monthly_sales_query = '''
        SELECT 
            strftime('%Y-%m', order_date) as month,
            COUNT(*) as orders_count,
            SUM(total_amount) as total_revenue,
            AVG(total_amount) as avg_order_value
        FROM orders 
        WHERE status = 'Completed'
        GROUP BY strftime('%Y-%m', order_date)
        ORDER BY month
        '''
        
        monthly_data, _ = self.execute_query(monthly_sales_query, "Продажи по месяцам")
        print(monthly_data.head(10))
        
        # 2. Топ продукты
        top_products_query = '''
        SELECT 
            p.product_name,
            p.category,
            SUM(oi.quantity) as total_quantity,
            SUM(oi.total_price) as total_revenue,
            COUNT(DISTINCT oi.order_id) as orders_count
        FROM order_items oi
        JOIN products p ON oi.product_id = p.product_id
        JOIN orders o ON oi.order_id = o.order_id
        WHERE o.status = 'Completed'
        GROUP BY p.product_id, p.product_name, p.category
        ORDER BY total_revenue DESC
        LIMIT 10
        '''
        
        top_products, _ = self.execute_query(top_products_query, "Топ 10 продуктов")
        print(top_products)
        
        return monthly_data, top_products
    
    def customer_analysis(self):
        """Анализ клиентов"""
        print("\n" + "="*50)
        print("👥 АНАЛИЗ КЛИЕНТОВ")
        print("="*50)
        
        # 1. RFM анализ
        rfm_query = '''
        WITH customer_metrics AS (
            SELECT 
                c.customer_id,
                c.first_name,
                c.last_name,
                c.city,
                MAX(o.order_date) as last_order_date,
                COUNT(o.order_id) as frequency,
                SUM(o.total_amount) as monetary,
                (julianday('now') - julianday(MAX(o.order_date))) as recency_days
            FROM customers c
            LEFT JOIN orders o ON c.customer_id = o.customer_id AND o.status = 'Completed'
            GROUP BY c.customer_id, c.first_name, c.last_name, c.city
        )
        SELECT 
            customer_id,
            first_name,
            last_name,
            city,
            recency_days,
            frequency,
            monetary,
            CASE 
                WHEN recency_days <= 30 THEN 'Recent'
                WHEN recency_days <= 90 THEN 'Moderate'
                ELSE 'Old'
            END as recency_segment,
            CASE 
                WHEN frequency >= 10 THEN 'High'
                WHEN frequency >= 5 THEN 'Medium'
                WHEN frequency >= 1 THEN 'Low'
                ELSE 'None'
            END as frequency_segment,
            CASE 
                WHEN monetary >= 1000 THEN 'High'
                WHEN monetary >= 500 THEN 'Medium'
                WHEN monetary >= 100 THEN 'Low'
                ELSE 'None'
            END as monetary_segment
        FROM customer_metrics
        ORDER BY monetary DESC
        LIMIT 20
        '''
        
        rfm_data, _ = self.execute_query(rfm_query, "RFM анализ клиентов")
        print(rfm_data)
        
        # 2. Клиенты по городам
        city_analysis_query = '''
        SELECT 
            c.city,
            COUNT(DISTINCT c.customer_id) as total_customers,
            COUNT(DISTINCT o.order_id) as total_orders,
            SUM(o.total_amount) as total_revenue,
            AVG(o.total_amount) as avg_order_value
        FROM customers c
        LEFT JOIN orders o ON c.customer_id = o.customer_id AND o.status = 'Completed'
        GROUP BY c.city
        ORDER BY total_revenue DESC
        '''
        
        city_data, _ = self.execute_query(city_analysis_query, "Анализ по городам")
        print(city_data)
        
        return rfm_data, city_data
    
    def product_performance(self):
        """Анализ производительности продуктов"""
        print("\n" + "="*50)
        print("📦 АНАЛИЗ ПРОДУКТОВ")
        print("="*50)
        
        # 1. Продукты по категориям
        category_analysis_query = '''
        SELECT 
            p.category,
            COUNT(DISTINCT p.product_id) as products_count,
            SUM(oi.quantity) as total_quantity_sold,
            SUM(oi.total_price) as total_revenue,
            AVG(oi.unit_price) as avg_price,
            SUM(oi.total_price) / COUNT(DISTINCT p.product_id) as revenue_per_product
        FROM products p
        LEFT JOIN order_items oi ON p.product_id = oi.product_id
        LEFT JOIN orders o ON oi.order_id = o.order_id AND o.status = 'Completed'
        GROUP BY p.category
        ORDER BY total_revenue DESC
        '''
        
        category_data, _ = self.execute_query(category_analysis_query, "Анализ по категориям")
        print(category_data)
        
        # 2. Маржинальность продуктов
        profitability_query = '''
        SELECT 
            p.product_name,
            p.category,
            p.price,
            p.cost,
            (p.price - p.cost) as profit_margin,
            ROUND((p.price - p.cost) / p.price * 100, 2) as profit_margin_pct,
            SUM(oi.quantity) as total_quantity_sold,
            SUM(oi.total_price) as total_revenue,
            SUM(oi.total_price) - SUM(oi.quantity * p.cost) as total_profit
        FROM products p
        LEFT JOIN order_items oi ON p.product_id = oi.product_id
        LEFT JOIN orders o ON oi.order_id = o.order_id AND o.status = 'Completed'
        WHERE p.cost IS NOT NULL
        GROUP BY p.product_id, p.product_name, p.category, p.price, p.cost
        HAVING total_quantity_sold > 0
        ORDER BY total_profit DESC
        LIMIT 15
        '''
        
        profitability_data, _ = self.execute_query(profitability_query, "Маржинальность продуктов")
        print(profitability_data)
        
        return category_data, profitability_data
    
    def advanced_analytics(self):
        """Продвинутая аналитика"""
        print("\n" + "="*50)
        print("🔬 ПРОДВИНУТАЯ АНАЛИТИКА")
        print("="*50)
        
        # 1. Когортный анализ
        cohort_query = '''
        WITH first_orders AS (
            SELECT 
                customer_id,
                MIN(order_date) as first_order_date
            FROM orders
            WHERE status = 'Completed'
            GROUP BY customer_id
        ),
        cohort_data AS (
            SELECT 
                strftime('%Y-%m', fo.first_order_date) as cohort_month,
                COUNT(DISTINCT fo.customer_id) as cohort_size,
                COUNT(DISTINCT o.customer_id) as retained_customers
            FROM first_orders fo
            LEFT JOIN orders o ON fo.customer_id = o.customer_id 
                AND o.status = 'Completed'
                AND o.order_date >= fo.first_order_date
            GROUP BY strftime('%Y-%m', fo.first_order_date)
        )
        SELECT 
            cohort_month,
            cohort_size,
            retained_customers,
            ROUND(retained_customers * 100.0 / cohort_size, 2) as retention_rate
        FROM cohort_data
        ORDER BY cohort_month
        '''
        
        cohort_data, _ = self.execute_query(cohort_query, "Когортный анализ")
        print(cohort_data)
        
        # 2. Анализ воронки продаж
        funnel_query = '''
        WITH funnel_steps AS (
            SELECT 
                'Visitors' as step,
                COUNT(DISTINCT c.customer_id) as count
            FROM customers c
            UNION ALL
            SELECT 
                'Registered' as step,
                COUNT(DISTINCT c.customer_id) as count
            FROM customers c
            WHERE c.registration_date IS NOT NULL
            UNION ALL
            SELECT 
                'First Order' as step,
                COUNT(DISTINCT o.customer_id) as count
            FROM orders o
            WHERE o.status = 'Completed'
            UNION ALL
            SELECT 
                'Repeat Orders' as step,
                COUNT(DISTINCT o.customer_id) as count
            FROM orders o
            WHERE o.status = 'Completed'
            AND o.customer_id IN (
                SELECT customer_id 
                FROM orders 
                WHERE status = 'Completed'
                GROUP BY customer_id 
                HAVING COUNT(*) > 1
            )
        )
        SELECT 
            step,
            count,
            LAG(count) OVER (ORDER BY 
                CASE step 
                    WHEN 'Visitors' THEN 1
                    WHEN 'Registered' THEN 2
                    WHEN 'First Order' THEN 3
                    WHEN 'Repeat Orders' THEN 4
                END
            ) as previous_count,
            ROUND(count * 100.0 / LAG(count) OVER (ORDER BY 
                CASE step 
                    WHEN 'Visitors' THEN 1
                    WHEN 'Registered' THEN 2
                    WHEN 'First Order' THEN 3
                    WHEN 'Repeat Orders' THEN 4
                END
            ), 2) as conversion_rate
        FROM funnel_steps
        ORDER BY 
            CASE step 
                WHEN 'Visitors' THEN 1
                WHEN 'Registered' THEN 2
                WHEN 'First Order' THEN 3
                WHEN 'Repeat Orders' THEN 4
            END
        '''
        
        funnel_data, _ = self.execute_query(funnel_query, "Анализ воронки продаж")
        print(funnel_data)
        
        return cohort_data, funnel_data
    
    def query_optimization_tips(self):
        """Советы по оптимизации запросов"""
        print("\n" + "="*50)
        print("⚡ СОВЕТЫ ПО ОПТИМИЗАЦИИ ЗАПРОСОВ")
        print("="*50)
        
        tips = [
            "1. Используйте индексы для часто используемых колонок в WHERE и JOIN",
            "2. Избегайте SELECT * - выбирайте только нужные колонки",
            "3. Используйте LIMIT для ограничения результатов",
            "4. Группируйте условия WHERE по селективности (самые селективные первыми)",
            "5. Используйте EXISTS вместо IN для подзапросов",
            "6. Создавайте составные индексы для многоколоночных условий",
            "7. Используйте EXPLAIN QUERY PLAN для анализа производительности",
            "8. Избегайте функций в WHERE (например, strftime в условиях)",
            "9. Используйте UNION ALL вместо UNION когда возможно",
            "10. Кэшируйте результаты сложных запросов"
        ]
        
        for tip in tips:
            print(tip)
    
    def generate_insights(self):
        """Генерация инсайтов из анализа"""
        print("\n" + "="*50)
        print("💡 КЛЮЧЕВЫЕ ИНСАЙТЫ")
        print("="*50)
        
        # Получение базовой статистики
        basic_stats_query = '''
        SELECT 
            COUNT(DISTINCT c.customer_id) as total_customers,
            COUNT(DISTINCT o.order_id) as total_orders,
            SUM(o.total_amount) as total_revenue,
            AVG(o.total_amount) as avg_order_value,
            COUNT(DISTINCT p.product_id) as total_products
        FROM customers c
        LEFT JOIN orders o ON c.customer_id = o.customer_id AND o.status = 'Completed'
        LEFT JOIN order_items oi ON o.order_id = oi.order_id
        LEFT JOIN products p ON oi.product_id = p.product_id
        '''
        
        stats, _ = self.execute_query(basic_stats_query, "Базовая статистика")
        
        if not stats.empty:
            row = stats.iloc[0]
            print(f"👥 Всего клиентов: {row['total_customers']:,}")
            print(f"📦 Всего заказов: {row['total_orders']:,}")
            print(f"💰 Общая выручка: ${row['total_revenue']:,.2f}")
            print(f"💳 Средний чек: ${row['avg_order_value']:,.2f}")
            print(f"🛍️ Всего продуктов: {row['total_products']:,}")
        
        print("\n📊 Рекомендации:")
        print("• Сфокусироваться на топ-категориях продуктов")
        print("• Разработать программы лояльности для VIP клиентов")
        print("• Оптимизировать ценообразование на основе маржинальности")
        print("• Улучшить retention rate через email-маркетинг")

def main():
    """Основная функция для запуска анализа"""
    print("🚀 ЗАПУСК SQL АНАЛИТИКИ")
    print("=" * 50)
    
    # Создание анализатора
    analyzer = SQLAnalytics()
    
    # Анализ трендов продаж
    print("\n📈 Анализ трендов продаж...")
    monthly_data, top_products = analyzer.analyze_sales_trends()
    
    # Анализ клиентов
    print("\n👥 Анализ клиентов...")
    rfm_data, city_data = analyzer.customer_analysis()
    
    # Анализ продуктов
    print("\n📦 Анализ продуктов...")
    category_data, profitability_data = analyzer.product_performance()
    
    # Продвинутая аналитика
    print("\n🔬 Продвинутая аналитика...")
    cohort_data, funnel_data = analyzer.advanced_analytics()
    
    # Советы по оптимизации
    print("\n⚡ Советы по оптимизации...")
    analyzer.query_optimization_tips()
    
    # Генерация инсайтов
    print("\n💡 Генерация инсайтов...")
    analyzer.generate_insights()
    
    print("\n✅ SQL аналитика завершена!")

if __name__ == "__main__":
    main()
