"""
Интерактивная дашборд для бизнес-аналитики
Автор: Аналитик данных
Дата: 2024
"""

import dash
from dash import dcc, html, Input, Output, dash_table
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import json

class BusinessDashboard:
    """Класс для создания интерактивной дашборды"""
    
    def __init__(self):
        """Инициализация дашборды"""
        self.app = dash.Dash(__name__)
        self.data = None
        self.setup_layout()
        self.setup_callbacks()
        
    def generate_sample_data(self):
        """Генерация примерных данных для дашборды"""
        np.random.seed(42)
        
        # Параметры
        n_days = 365
        n_products = 20
        n_regions = 5
        n_customers = 1000
        
        # Создание дат
        start_date = datetime.now() - timedelta(days=n_days)
        dates = [start_date + timedelta(days=i) for i in range(n_days)]
        
        # Генерация данных о продажах
        sales_data = []
        products = [f'Product_{i+1}' for i in range(n_products)]
        regions = ['North', 'South', 'East', 'West', 'Central']
        categories = ['Electronics', 'Clothing', 'Books', 'Home', 'Sports']
        
        for date in dates:
            # Сезонность
            seasonal_factor = 1 + 0.3 * np.sin(2 * np.pi * (date.timetuple().tm_yday) / 365)
            weekend_factor = 1.2 if date.weekday() >= 5 else 1.0
            
            # Количество транзакций в день
            n_transactions = int(np.random.poisson(50) * seasonal_factor * weekend_factor)
            
            for _ in range(n_transactions):
                product = np.random.choice(products)
                region = np.random.choice(regions)
                category = np.random.choice(categories)
                customer_id = np.random.randint(1, n_customers + 1)
                
                # Сумма заказа с учетом сезонности
                base_amount = np.random.exponential(100)
                amount = base_amount * seasonal_factor * weekend_factor
                
                sales_data.append({
                    'date': date,
                    'product': product,
                    'region': region,
                    'category': category,
                    'customer_id': customer_id,
                    'amount': amount,
                    'quantity': np.random.poisson(2),
                    'year': date.year,
                    'month': date.month,
                    'quarter': (date.month - 1) // 3 + 1,
                    'day_of_week': date.weekday(),
                    'is_weekend': 1 if date.weekday() >= 5 else 0
                })
        
        self.data = pd.DataFrame(sales_data)
        
        # Добавление данных о клиентах
        customer_data = []
        for i in range(1, n_customers + 1):
            customer_data.append({
                'customer_id': i,
                'age': np.random.normal(40, 15),
                'income': np.random.normal(60000, 20000),
                'city': np.random.choice(['Moscow', 'SPb', 'Kazan', 'Novosibirsk', 'Yekaterinburg']),
                'gender': np.random.choice(['M', 'F']),
                'registration_date': start_date + timedelta(days=np.random.randint(0, n_days))
            })
        
        self.customer_data = pd.DataFrame(customer_data)
        
        return self.data, self.customer_data
    
    def setup_layout(self):
        """Настройка макета дашборды"""
        self.app.layout = html.Div([
            # Заголовок
            html.Div([
                html.H1("📊 Бизнес-аналитика Dashboard", 
                       style={'textAlign': 'center', 'color': '#2c3e50', 'marginBottom': '30px'}),
                html.Hr()
            ]),
            
            # Фильтры
            html.Div([
                html.Div([
                    html.Label("📅 Период:", style={'fontWeight': 'bold'}),
                    dcc.DatePickerRange(
                        id='date-picker',
                        start_date=self.data['date'].min() if self.data is not None else datetime.now() - timedelta(days=30),
                        end_date=self.data['date'].max() if self.data is not None else datetime.now(),
                        display_format='DD/MM/YYYY'
                    )
                ], style={'width': '30%', 'display': 'inline-block', 'marginRight': '20px'}),
                
                html.Div([
                    html.Label("🌍 Регион:", style={'fontWeight': 'bold'}),
                    dcc.Dropdown(
                        id='region-filter',
                        options=[{'label': 'Все регионы', 'value': 'all'}] + 
                               [{'label': region, 'value': region} for region in 
                                (self.data['region'].unique() if self.data is not None else [])],
                        value='all',
                        clearable=False
                    )
                ], style={'width': '20%', 'display': 'inline-block', 'marginRight': '20px'}),
                
                html.Div([
                    html.Label("📦 Категория:", style={'fontWeight': 'bold'}),
                    dcc.Dropdown(
                        id='category-filter',
                        options=[{'label': 'Все категории', 'value': 'all'}] + 
                               [{'label': category, 'value': category} for category in 
                                (self.data['category'].unique() if self.data is not None else [])],
                        value='all',
                        clearable=False
                    )
                ], style={'width': '20%', 'display': 'inline-block', 'marginRight': '20px'}),
                
                html.Div([
                    html.Label("📊 Метрика:", style={'fontWeight': 'bold'}),
                    dcc.Dropdown(
                        id='metric-filter',
                        options=[
                            {'label': 'Выручка', 'value': 'revenue'},
                            {'label': 'Количество заказов', 'value': 'orders'},
                            {'label': 'Средний чек', 'value': 'avg_order'},
                            {'label': 'Количество клиентов', 'value': 'customers'}
                        ],
                        value='revenue',
                        clearable=False
                    )
                ], style={'width': '20%', 'display': 'inline-block'})
            ], style={'marginBottom': '30px', 'padding': '20px', 'backgroundColor': '#f8f9fa', 'borderRadius': '10px'}),
            
            # KPI карточки
            html.Div([
                html.Div([
                    html.H3("💰 Общая выручка", style={'textAlign': 'center', 'color': '#27ae60'}),
                    html.H2(id='total-revenue', style={'textAlign': 'center', 'color': '#27ae60'})
                ], className='kpi-card', style={'width': '24%', 'display': 'inline-block', 'margin': '1%', 
                                               'padding': '20px', 'backgroundColor': 'white', 'borderRadius': '10px',
                                               'boxShadow': '0 2px 4px rgba(0,0,0,0.1)'}),
                
                html.Div([
                    html.H3("📦 Заказы", style={'textAlign': 'center', 'color': '#3498db'}),
                    html.H2(id='total-orders', style={'textAlign': 'center', 'color': '#3498db'})
                ], className='kpi-card', style={'width': '24%', 'display': 'inline-block', 'margin': '1%',
                                               'padding': '20px', 'backgroundColor': 'white', 'borderRadius': '10px',
                                               'boxShadow': '0 2px 4px rgba(0,0,0,0.1)'}),
                
                html.Div([
                    html.H3("👥 Клиенты", style={'textAlign': 'center', 'color': '#e74c3c'}),
                    html.H2(id='total-customers', style={'textAlign': 'center', 'color': '#e74c3c'})
                ], className='kpi-card', style={'width': '24%', 'display': 'inline-block', 'margin': '1%',
                                               'padding': '20px', 'backgroundColor': 'white', 'borderRadius': '10px',
                                               'boxShadow': '0 2px 4px rgba(0,0,0,0.1)'}),
                
                html.Div([
                    html.H3("💳 Средний чек", style={'textAlign': 'center', 'color': '#f39c12'}),
                    html.H2(id='avg-order-value', style={'textAlign': 'center', 'color': '#f39c12'})
                ], className='kpi-card', style={'width': '24%', 'display': 'inline-block', 'margin': '1%',
                                               'padding': '20px', 'backgroundColor': 'white', 'borderRadius': '10px',
                                               'boxShadow': '0 2px 4px rgba(0,0,0,0.1)'})
            ], style={'marginBottom': '30px'}),
            
            # Основные графики
            html.Div([
                # График трендов
                html.Div([
                    dcc.Graph(id='trend-chart')
                ], style={'width': '70%', 'display': 'inline-block'}),
                
                # Топ продукты
                html.Div([
                    dcc.Graph(id='top-products-chart')
                ], style={'width': '28%', 'display': 'inline-block', 'marginLeft': '2%'})
            ], style={'marginBottom': '30px'}),
            
            # Дополнительные графики
            html.Div([
                # Продажи по регионам
                html.Div([
                    dcc.Graph(id='region-chart')
                ], style={'width': '48%', 'display': 'inline-block'}),
                
                # Продажи по категориям
                html.Div([
                    dcc.Graph(id='category-chart')
                ], style={'width': '48%', 'display': 'inline-block', 'marginLeft': '4%'})
            ], style={'marginBottom': '30px'}),
            
            # Таблица с данными
            html.Div([
                html.H3("📋 Детальные данные", style={'marginBottom': '20px'}),
                dash_table.DataTable(
                    id='data-table',
                    columns=[
                        {'name': 'Дата', 'id': 'date', 'type': 'datetime'},
                        {'name': 'Продукт', 'id': 'product'},
                        {'name': 'Регион', 'id': 'region'},
                        {'name': 'Категория', 'id': 'category'},
                        {'name': 'Сумма', 'id': 'amount', 'type': 'numeric', 'format': {'specifier': '.2f'}},
                        {'name': 'Количество', 'id': 'quantity', 'type': 'numeric'}
                    ],
                    style_cell={'textAlign': 'left', 'fontFamily': 'Arial, sans-serif'},
                    style_header={'backgroundColor': '#34495e', 'color': 'white', 'fontWeight': 'bold'},
                    style_data_conditional=[
                        {
                            'if': {'row_index': 'odd'},
                            'backgroundColor': '#f8f9fa'
                        }
                    ],
                    page_size=10,
                    sort_action='native',
                    filter_action='native'
                )
            ], style={'marginBottom': '30px'})
        ], style={'padding': '20px', 'backgroundColor': '#ecf0f1'})
    
    def setup_callbacks(self):
        """Настройка обратных вызовов (callbacks)"""
        
        @self.app.callback(
            [Output('total-revenue', 'children'),
             Output('total-orders', 'children'),
             Output('total-customers', 'children'),
             Output('avg-order-value', 'children')],
            [Input('date-picker', 'start_date'),
             Input('date-picker', 'end_date'),
             Input('region-filter', 'value'),
             Input('category-filter', 'value')]
        )
        def update_kpis(start_date, end_date, region, category):
            """Обновление KPI карточек"""
            if self.data is None:
                return 'N/A', 'N/A', 'N/A', 'N/A'
            
            # Фильтрация данных
            filtered_data = self.data.copy()
            
            if start_date and end_date:
                filtered_data = filtered_data[
                    (filtered_data['date'] >= start_date) & 
                    (filtered_data['date'] <= end_date)
                ]
            
            if region != 'all':
                filtered_data = filtered_data[filtered_data['region'] == region]
            
            if category != 'all':
                filtered_data = filtered_data[filtered_data['category'] == category]
            
            # Расчет метрик
            total_revenue = filtered_data['amount'].sum()
            total_orders = len(filtered_data)
            total_customers = filtered_data['customer_id'].nunique()
            avg_order_value = filtered_data['amount'].mean() if total_orders > 0 else 0
            
            return (f"₽{total_revenue:,.0f}",
                    f"{total_orders:,}",
                    f"{total_customers:,}",
                    f"₽{avg_order_value:,.0f}")
        
        @self.app.callback(
            Output('trend-chart', 'figure'),
            [Input('date-picker', 'start_date'),
             Input('date-picker', 'end_date'),
             Input('region-filter', 'value'),
             Input('category-filter', 'value'),
             Input('metric-filter', 'value')]
        )
        def update_trend_chart(start_date, end_date, region, category, metric):
            """Обновление графика трендов"""
            if self.data is None:
                return go.Figure()
            
            # Фильтрация данных
            filtered_data = self.data.copy()
            
            if start_date and end_date:
                filtered_data = filtered_data[
                    (filtered_data['date'] >= start_date) & 
                    (filtered_data['date'] <= end_date)
                ]
            
            if region != 'all':
                filtered_data = filtered_data[filtered_data['region'] == region]
            
            if category != 'all':
                filtered_data = filtered_data[filtered_data['category'] == category]
            
            # Группировка по дням
            daily_data = filtered_data.groupby('date').agg({
                'amount': 'sum',
                'customer_id': 'count',
                'customer_id': 'nunique'
            }).reset_index()
            
            daily_data.columns = ['date', 'revenue', 'orders', 'customers']
            daily_data['avg_order'] = daily_data['revenue'] / daily_data['orders']
            
            # Выбор метрики
            metric_labels = {
                'revenue': 'Выручка (₽)',
                'orders': 'Количество заказов',
                'avg_order': 'Средний чек (₽)',
                'customers': 'Количество клиентов'
            }
            
            y_values = daily_data[metric]
            y_label = metric_labels[metric]
            
            fig = go.Figure()
            fig.add_trace(go.Scatter(
                x=daily_data['date'],
                y=y_values,
                mode='lines+markers',
                name=y_label,
                line=dict(color='#3498db', width=3),
                marker=dict(size=6)
            ))
            
            fig.update_layout(
                title=f'Тренд: {y_label}',
                xaxis_title='Дата',
                yaxis_title=y_label,
                hovermode='x unified',
                template='plotly_white',
                height=400
            )
            
            return fig
        
        @self.app.callback(
            Output('top-products-chart', 'figure'),
            [Input('date-picker', 'start_date'),
             Input('date-picker', 'end_date'),
             Input('region-filter', 'value'),
             Input('category-filter', 'value')]
        )
        def update_top_products_chart(start_date, end_date, region, category):
            """Обновление графика топ продуктов"""
            if self.data is None:
                return go.Figure()
            
            # Фильтрация данных
            filtered_data = self.data.copy()
            
            if start_date and end_date:
                filtered_data = filtered_data[
                    (filtered_data['date'] >= start_date) & 
                    (filtered_data['date'] <= end_date)
                ]
            
            if region != 'all':
                filtered_data = filtered_data[filtered_data['region'] == region]
            
            if category != 'all':
                filtered_data = filtered_data[filtered_data['category'] == category]
            
            # Топ 10 продуктов
            top_products = filtered_data.groupby('product')['amount'].sum().nlargest(10)
            
            fig = go.Figure(go.Bar(
                x=top_products.values,
                y=top_products.index,
                orientation='h',
                marker_color='#e74c3c'
            ))
            
            fig.update_layout(
                title='Топ 10 продуктов',
                xaxis_title='Выручка (₽)',
                yaxis_title='Продукт',
                template='plotly_white',
                height=400
            )
            
            return fig
        
        @self.app.callback(
            Output('region-chart', 'figure'),
            [Input('date-picker', 'start_date'),
             Input('date-picker', 'end_date'),
             Input('category-filter', 'value')]
        )
        def update_region_chart(start_date, end_date, category):
            """Обновление графика по регионам"""
            if self.data is None:
                return go.Figure()
            
            # Фильтрация данных
            filtered_data = self.data.copy()
            
            if start_date and end_date:
                filtered_data = filtered_data[
                    (filtered_data['date'] >= start_date) & 
                    (filtered_data['date'] <= end_date)
                ]
            
            if category != 'all':
                filtered_data = filtered_data[filtered_data['category'] == category]
            
            # Данные по регионам
            region_data = filtered_data.groupby('region')['amount'].sum()
            
            fig = go.Figure(go.Pie(
                labels=region_data.index,
                values=region_data.values,
                hole=0.4
            ))
            
            fig.update_layout(
                title='Распределение по регионам',
                template='plotly_white',
                height=400
            )
            
            return fig
        
        @self.app.callback(
            Output('category-chart', 'figure'),
            [Input('date-picker', 'start_date'),
             Input('date-picker', 'end_date'),
             Input('region-filter', 'value')]
        )
        def update_category_chart(start_date, end_date, region):
            """Обновление графика по категориям"""
            if self.data is None:
                return go.Figure()
            
            # Фильтрация данных
            filtered_data = self.data.copy()
            
            if start_date and end_date:
                filtered_data = filtered_data[
                    (filtered_data['date'] >= start_date) & 
                    (filtered_data['date'] <= end_date)
                ]
            
            if region != 'all':
                filtered_data = filtered_data[filtered_data['region'] == region]
            
            # Данные по категориям
            category_data = filtered_data.groupby('category')['amount'].sum()
            
            fig = go.Figure(go.Bar(
                x=category_data.index,
                y=category_data.values,
                marker_color='#27ae60'
            ))
            
            fig.update_layout(
                title='Продажи по категориям',
                xaxis_title='Категория',
                yaxis_title='Выручка (₽)',
                template='plotly_white',
                height=400
            )
            
            return fig
        
        @self.app.callback(
            Output('data-table', 'data'),
            [Input('date-picker', 'start_date'),
             Input('date-picker', 'end_date'),
             Input('region-filter', 'value'),
             Input('category-filter', 'value')]
        )
        def update_data_table(start_date, end_date, region, category):
            """Обновление таблицы данных"""
            if self.data is None:
                return []
            
            # Фильтрация данных
            filtered_data = self.data.copy()
            
            if start_date and end_date:
                filtered_data = filtered_data[
                    (filtered_data['date'] >= start_date) & 
                    (filtered_data['date'] <= end_date)
                ]
            
            if region != 'all':
                filtered_data = filtered_data[filtered_data['region'] == region]
            
            if category != 'all':
                filtered_data = filtered_data[filtered_data['category'] == category]
            
            # Подготовка данных для таблицы
            table_data = filtered_data[['date', 'product', 'region', 'category', 'amount', 'quantity']].copy()
            table_data['date'] = table_data['date'].dt.strftime('%Y-%m-%d')
            
            return table_data.to_dict('records')
    
    def run(self, debug=True, port=8050):
        """Запуск дашборды"""
        if self.data is None:
            print("Генерация данных...")
            self.generate_sample_data()
            self.setup_layout()  # Пересоздание макета с данными
            self.setup_callbacks()  # Пересоздание callbacks
        
        print(f"🚀 Запуск дашборды на http://localhost:{port}")
        self.app.run_server(debug=debug, port=port)

def main():
    """Основная функция для запуска дашборды"""
    print("🚀 СОЗДАНИЕ ИНТЕРАКТИВНОЙ ДАШБОРДЫ")
    print("=" * 50)
    
    # Создание дашборды
    dashboard = BusinessDashboard()
    
    # Генерация данных
    print("📊 Генерация данных...")
    sales_data, customer_data = dashboard.generate_sample_data()
    
    print(f"Создано {len(sales_data)} записей о продажах")
    print(f"Создано {len(customer_data)} записей о клиентах")
    
    # Запуск дашборды
    print("\n🌐 Запуск веб-сервера...")
    dashboard.run(debug=True, port=8050)

if __name__ == "__main__":
    main()
