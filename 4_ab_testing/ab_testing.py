"""
A/B тестирование и статистический анализ
Автор: Аналитик данных
Дата: 2024
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from scipy import stats
from scipy.stats import chi2_contingency, mannwhitneyu, ttest_ind
import statsmodels.api as sm
from statsmodels.stats.proportion import proportions_ztest, proportion_confint
from statsmodels.stats.power import ttest_power, ttest_solve_power
from statsmodels.stats.contingency_tables import mcnemar
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import warnings
warnings.filterwarnings('ignore')

class ABTestAnalyzer:
    """Класс для анализа A/B тестов"""
    
    def __init__(self):
        """Инициализация класса"""
        self.test_data = None
        self.results = {}
        
    def generate_sample_data(self, n_control=5000, n_treatment=5000):
        """Генерация примерных данных A/B теста"""
        np.random.seed(42)
        
        # Параметры для контрольной группы
        control_conversion_rate = 0.12
        control_avg_order_value = 85.0
        
        # Параметры для тестовой группы (улучшение на 15%)
        treatment_conversion_rate = 0.12 * 1.15
        treatment_avg_order_value = 85.0 * 1.08
        
        # Генерация данных контрольной группы
        control_data = []
        for i in range(n_control):
            user_id = f"control_{i+1}"
            converted = np.random.binomial(1, control_conversion_rate)
            order_value = np.random.exponential(control_avg_order_value) if converted else 0
            session_duration = np.random.exponential(180)  # секунды
            pages_viewed = np.random.poisson(3.5)
            
            control_data.append({
                'user_id': user_id,
                'group': 'control',
                'converted': converted,
                'order_value': order_value,
                'session_duration': session_duration,
                'pages_viewed': pages_viewed,
                'device': np.random.choice(['desktop', 'mobile', 'tablet'], p=[0.6, 0.35, 0.05]),
                'traffic_source': np.random.choice(['organic', 'paid', 'direct', 'social'], p=[0.4, 0.3, 0.2, 0.1])
            })
        
        # Генерация данных тестовой группы
        treatment_data = []
        for i in range(n_treatment):
            user_id = f"treatment_{i+1}"
            converted = np.random.binomial(1, treatment_conversion_rate)
            order_value = np.random.exponential(treatment_avg_order_value) if converted else 0
            session_duration = np.random.exponential(200)  # немного больше времени на сайте
            pages_viewed = np.random.poisson(4.2)  # больше страниц просмотрено
            
            treatment_data.append({
                'user_id': user_id,
                'group': 'treatment',
                'converted': converted,
                'order_value': order_value,
                'session_duration': session_duration,
                'pages_viewed': pages_viewed,
                'device': np.random.choice(['desktop', 'mobile', 'tablet'], p=[0.6, 0.35, 0.05]),
                'traffic_source': np.random.choice(['organic', 'paid', 'direct', 'social'], p=[0.4, 0.3, 0.2, 0.1])
            })
        
        # Объединение данных
        self.test_data = pd.DataFrame(control_data + treatment_data)
        
        return self.test_data
    
    def calculate_sample_size(self, baseline_rate, mde, alpha=0.05, power=0.8):
        """Расчет необходимого размера выборки"""
        effect_size = mde / baseline_rate
        
        # Расчет для пропорций
        n_required = ttest_solve_power(
            effect_size=effect_size,
            alpha=alpha,
            power=power,
            alternative='two-sided'
        )
        
        print(f"=== РАСЧЕТ РАЗМЕРА ВЫБОРКИ ===")
        print(f"Базовый уровень конверсии: {baseline_rate:.1%}")
        print(f"Минимальный детектируемый эффект: {mde:.1%}")
        print(f"Уровень значимости (α): {alpha}")
        print(f"Мощность теста (1-β): {power}")
        print(f"Необходимый размер выборки на группу: {int(n_required)}")
        print(f"Общий размер выборки: {int(n_required * 2)}")
        
        return int(n_required)
    
    def explore_data(self):
        """Исследовательский анализ данных"""
        print("=== ИССЛЕДОВАТЕЛЬСКИЙ АНАЛИЗ ===")
        print(f"Общий размер выборки: {len(self.test_data)}")
        print(f"Контрольная группа: {len(self.test_data[self.test_data['group'] == 'control'])}")
        print(f"Тестовая группа: {len(self.test_data[self.test_data['group'] == 'treatment'])}")
        
        # Основные метрики
        control_metrics = self.test_data[self.test_data['group'] == 'control']
        treatment_metrics = self.test_data[self.test_data['group'] == 'treatment']
        
        print(f"\n=== КОНВЕРСИЯ ===")
        control_conversion = control_metrics['converted'].mean()
        treatment_conversion = treatment_metrics['converted'].mean()
        print(f"Контроль: {control_conversion:.3f} ({control_conversion:.1%})")
        print(f"Тест: {treatment_conversion:.3f} ({treatment_conversion:.1%})")
        print(f"Разница: {treatment_conversion - control_conversion:.3f} ({(treatment_conversion - control_conversion)/control_conversion:.1%})")
        
        print(f"\n=== СРЕДНИЙ ЧЕК ===")
        control_avg_order = control_metrics[control_metrics['converted'] == 1]['order_value'].mean()
        treatment_avg_order = treatment_metrics[treatment_metrics['converted'] == 1]['order_value'].mean()
        print(f"Контроль: {control_avg_order:.2f}")
        print(f"Тест: {treatment_avg_order:.2f}")
        print(f"Разница: {treatment_avg_order - control_avg_order:.2f} ({(treatment_avg_order - control_avg_order)/control_avg_order:.1%})")
        
        return {
            'control_conversion': control_conversion,
            'treatment_conversion': treatment_conversion,
            'control_avg_order': control_avg_order,
            'treatment_avg_order': treatment_avg_order
        }
    
    def visualize_results(self):
        """Визуализация результатов A/B теста"""
        fig, axes = plt.subplots(2, 3, figsize=(18, 12))
        
        # Конверсия по группам
        conversion_data = self.test_data.groupby('group')['converted'].agg(['mean', 'count'])
        bars = axes[0, 0].bar(conversion_data.index, conversion_data['mean'], 
                             color=['skyblue', 'lightcoral'], alpha=0.8)
        axes[0, 0].set_title('Конверсия по группам')
        axes[0, 0].set_ylabel('Конверсия')
        
        # Добавление значений на столбцы
        for bar, value in zip(bars, conversion_data['mean']):
            axes[0, 0].text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.001,
                           f'{value:.3f}', ha='center', va='bottom')
        
        # Распределение заказов
        control_orders = self.test_data[(self.test_data['group'] == 'control') & 
                                      (self.test_data['converted'] == 1)]['order_value']
        treatment_orders = self.test_data[(self.test_data['group'] == 'treatment') & 
                                        (self.test_data['converted'] == 1)]['order_value']
        
        axes[0, 1].hist(control_orders, bins=30, alpha=0.7, label='Контроль', color='skyblue')
        axes[0, 1].hist(treatment_orders, bins=30, alpha=0.7, label='Тест', color='lightcoral')
        axes[0, 1].set_title('Распределение сумм заказов')
        axes[0, 1].set_xlabel('Сумма заказа')
        axes[0, 1].set_ylabel('Частота')
        axes[0, 1].legend()
        
        # Конверсия по устройствам
        device_conversion = self.test_data.groupby(['group', 'device'])['converted'].mean().unstack()
        device_conversion.plot(kind='bar', ax=axes[0, 2], color=['skyblue', 'lightcoral', 'lightgreen'])
        axes[0, 2].set_title('Конверсия по устройствам')
        axes[0, 2].set_ylabel('Конверсия')
        axes[0, 2].tick_params(axis='x', rotation=45)
        
        # Конверсия по источникам трафика
        source_conversion = self.test_data.groupby(['group', 'traffic_source'])['converted'].mean().unstack()
        source_conversion.plot(kind='bar', ax=axes[1, 0], color=['skyblue', 'lightcoral', 'lightgreen', 'gold'])
        axes[1, 0].set_title('Конверсия по источникам трафика')
        axes[1, 0].set_ylabel('Конверсия')
        axes[1, 0].tick_params(axis='x', rotation=45)
        
        # Время на сайте
        control_duration = self.test_data[self.test_data['group'] == 'control']['session_duration']
        treatment_duration = self.test_data[self.test_data['group'] == 'treatment']['session_duration']
        
        axes[1, 1].boxplot([control_duration, treatment_duration], 
                          labels=['Контроль', 'Тест'])
        axes[1, 1].set_title('Время на сайте')
        axes[1, 1].set_ylabel('Секунды')
        
        # Количество просмотренных страниц
        control_pages = self.test_data[self.test_data['group'] == 'control']['pages_viewed']
        treatment_pages = self.test_data[self.test_data['group'] == 'treatment']['pages_viewed']
        
        axes[1, 2].boxplot([control_pages, treatment_pages], 
                          labels=['Контроль', 'Тест'])
        axes[1, 2].set_title('Количество просмотренных страниц')
        axes[1, 2].set_ylabel('Страницы')
        
        plt.tight_layout()
        plt.savefig('ab_test_results.png', dpi=300, bbox_inches='tight')
        plt.show()
    
    def test_conversion_rate(self):
        """Тест конверсии (Z-test для пропорций)"""
        control_converted = self.test_data[self.test_data['group'] == 'control']['converted'].sum()
        control_total = len(self.test_data[self.test_data['group'] == 'control'])
        
        treatment_converted = self.test_data[self.test_data['group'] == 'treatment']['converted'].sum()
        treatment_total = len(self.test_data[self.test_data['group'] == 'treatment'])
        
        # Z-test для пропорций
        z_stat, p_value = proportions_ztest(
            [treatment_converted, control_converted],
            [treatment_total, control_total]
        )
        
        # Доверительные интервалы
        control_ci = proportion_confint(control_converted, control_total, alpha=0.05)
        treatment_ci = proportion_confint(treatment_converted, treatment_total, alpha=0.05)
        
        # Расчет эффекта
        control_rate = control_converted / control_total
        treatment_rate = treatment_converted / treatment_total
        lift = (treatment_rate - control_rate) / control_rate
        
        print("=== ТЕСТ КОНВЕРСИИ ===")
        print(f"Контроль: {control_converted}/{control_total} = {control_rate:.3f} ({control_rate:.1%})")
        print(f"Тест: {treatment_converted}/{treatment_total} = {treatment_rate:.3f} ({treatment_rate:.1%})")
        print(f"Z-статистика: {z_stat:.3f}")
        print(f"p-value: {p_value:.6f}")
        print(f"Lift: {lift:.1%}")
        
        if p_value < 0.05:
            print("✅ Результат статистически значим (p < 0.05)")
        else:
            print("❌ Результат не статистически значим (p >= 0.05)")
        
        print(f"\n95% доверительные интервалы:")
        print(f"Контроль: [{control_ci[0]:.3f}, {control_ci[1]:.3f}]")
        print(f"Тест: [{treatment_ci[0]:.3f}, {treatment_ci[1]:.3f}]")
        
        self.results['conversion'] = {
            'z_stat': z_stat,
            'p_value': p_value,
            'lift': lift,
            'control_rate': control_rate,
            'treatment_rate': treatment_rate,
            'control_ci': control_ci,
            'treatment_ci': treatment_ci
        }
        
        return {
            'z_stat': z_stat,
            'p_value': p_value,
            'lift': lift,
            'control_rate': control_rate,
            'treatment_rate': treatment_rate
        }
    
    def test_order_value(self):
        """Тест среднего чека (t-test)"""
        control_orders = self.test_data[
            (self.test_data['group'] == 'control') & 
            (self.test_data['converted'] == 1)
        ]['order_value']
        
        treatment_orders = self.test_data[
            (self.test_data['group'] == 'treatment') & 
            (self.test_data['converted'] == 1)
        ]['order_value']
        
        # t-test
        t_stat, p_value = ttest_ind(treatment_orders, control_orders)
        
        # Описательная статистика
        control_mean = control_orders.mean()
        treatment_mean = treatment_orders.mean()
        lift = (treatment_mean - control_mean) / control_mean
        
        print("=== ТЕСТ СРЕДНЕГО ЧЕКА ===")
        print(f"Контроль: {control_mean:.2f} (n={len(control_orders)})")
        print(f"Тест: {treatment_mean:.2f} (n={len(treatment_orders)})")
        print(f"t-статистика: {t_stat:.3f}")
        print(f"p-value: {p_value:.6f}")
        print(f"Lift: {lift:.1%}")
        
        if p_value < 0.05:
            print("✅ Результат статистически значим (p < 0.05)")
        else:
            print("❌ Результат не статистически значим (p >= 0.05)")
        
        self.results['order_value'] = {
            't_stat': t_stat,
            'p_value': p_value,
            'lift': lift,
            'control_mean': control_mean,
            'treatment_mean': treatment_mean
        }
        
        return {
            't_stat': t_stat,
            'p_value': p_value,
            'lift': lift,
            'control_mean': control_mean,
            'treatment_mean': treatment_mean
        }
    
    def test_session_metrics(self):
        """Тест метрик сессий"""
        control_duration = self.test_data[self.test_data['group'] == 'control']['session_duration']
        treatment_duration = self.test_data[self.test_data['group'] == 'treatment']['session_duration']
        
        control_pages = self.test_data[self.test_data['group'] == 'control']['pages_viewed']
        treatment_pages = self.test_data[self.test_data['group'] == 'treatment']['pages_viewed']
        
        # Тест времени на сайте (Mann-Whitney U, так как данные могут быть не нормально распределены)
        duration_stat, duration_p = mannwhitneyu(treatment_duration, control_duration, alternative='two-sided')
        
        # Тест количества страниц
        pages_stat, pages_p = mannwhitneyu(treatment_pages, control_pages, alternative='two-sided')
        
        print("=== ТЕСТ МЕТРИК СЕССИЙ ===")
        print(f"Время на сайте:")
        print(f"  Контроль: {control_duration.mean():.1f} сек")
        print(f"  Тест: {treatment_duration.mean():.1f} сек")
        print(f"  U-статистика: {duration_stat:.3f}, p-value: {duration_p:.6f}")
        
        print(f"Количество страниц:")
        print(f"  Контроль: {control_pages.mean():.1f}")
        print(f"  Тест: {treatment_pages.mean():.1f}")
        print(f"  U-статистика: {pages_stat:.3f}, p-value: {pages_p:.6f}")
        
        self.results['session_metrics'] = {
            'duration': {'stat': duration_stat, 'p_value': duration_p},
            'pages': {'stat': pages_stat, 'p_value': pages_p}
        }
        
        return {
            'duration': {'stat': duration_stat, 'p_value': duration_p},
            'pages': {'stat': pages_stat, 'p_value': pages_p}
        }
    
    def calculate_power_analysis(self):
        """Анализ мощности теста"""
        control_conversion = self.results['conversion']['control_rate']
        treatment_conversion = self.results['conversion']['treatment_rate']
        effect_size = (treatment_conversion - control_conversion) / control_conversion
        
        # Расчет мощности для текущего размера выборки
        n_per_group = len(self.test_data[self.test_data['group'] == 'control'])
        power = ttest_power(effect_size, nobs1=n_per_group, alpha=0.05)
        
        print("=== АНАЛИЗ МОЩНОСТИ ===")
        print(f"Размер выборки на группу: {n_per_group}")
        print(f"Размер эффекта: {effect_size:.3f}")
        print(f"Мощность теста: {power:.3f} ({power:.1%})")
        
        if power < 0.8:
            print("⚠️  Мощность теста ниже рекомендуемой (80%)")
        else:
            print("✅ Мощность теста достаточная")
        
        return power
    
    def generate_recommendations(self):
        """Генерация рекомендаций на основе результатов"""
        recommendations = []
        
        # Анализ конверсии
        conv_p_value = self.results['conversion']['p_value']
        conv_lift = self.results['conversion']['lift']
        
        if conv_p_value < 0.05 and conv_lift > 0:
            recommendations.append(f"✅ Внедрить изменения: конверсия выросла на {conv_lift:.1%}")
        elif conv_p_value < 0.05 and conv_lift < 0:
            recommendations.append(f"❌ Отклонить изменения: конверсия упала на {abs(conv_lift):.1%}")
        else:
            recommendations.append("⏳ Продолжить тест: результат не статистически значим")
        
        # Анализ среднего чека
        if 'order_value' in self.results:
            order_p_value = self.results['order_value']['p_value']
            order_lift = self.results['order_value']['lift']
            
            if order_p_value < 0.05 and order_lift > 0:
                recommendations.append(f"💰 Положительный эффект на средний чек: +{order_lift:.1%}")
            elif order_p_value < 0.05 and order_lift < 0:
                recommendations.append(f"📉 Отрицательный эффект на средний чек: {order_lift:.1%}")
        
        # Анализ метрик сессий
        if 'session_metrics' in self.results:
            duration_p = self.results['session_metrics']['duration']['p_value']
            pages_p = self.results['session_metrics']['pages']['p_value']
            
            if duration_p < 0.05:
                recommendations.append("⏱️  Значимое изменение времени на сайте")
            if pages_p < 0.05:
                recommendations.append("📄 Значимое изменение количества просмотренных страниц")
        
        print("=== РЕКОМЕНДАЦИИ ===")
        for i, rec in enumerate(recommendations, 1):
            print(f"{i}. {rec}")
        
        return recommendations

def main():
    """Основная функция для запуска анализа"""
    print("🚀 ЗАПУСК A/B ТЕСТИРОВАНИЯ")
    print("=" * 50)
    
    # Создание анализатора
    analyzer = ABTestAnalyzer()
    
    # Расчет размера выборки
    print("📊 Расчет размера выборки...")
    sample_size = analyzer.calculate_sample_size(baseline_rate=0.12, mde=0.02)
    
    # Генерация данных
    print("\n📈 Генерация данных теста...")
    data = analyzer.generate_sample_data(n_control=sample_size, n_treatment=sample_size)
    
    # Исследовательский анализ
    print("\n🔍 Исследовательский анализ...")
    metrics = analyzer.explore_data()
    
    # Визуализация
    print("\n📊 Создание визуализаций...")
    analyzer.visualize_results()
    
    # Статистические тесты
    print("\n🧮 Выполнение статистических тестов...")
    conversion_results = analyzer.test_conversion_rate()
    order_results = analyzer.test_order_value()
    session_results = analyzer.test_session_metrics()
    
    # Анализ мощности
    print("\n⚡ Анализ мощности теста...")
    power = analyzer.calculate_power_analysis()
    
    # Рекомендации
    print("\n💡 Генерация рекомендаций...")
    recommendations = analyzer.generate_recommendations()
    
    print("\n✅ A/B тест завершен!")

if __name__ == "__main__":
    main()
