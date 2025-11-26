"""
Скрипт для запуска всех проектов портфолио
Автор: Аналитик данных
Дата: 2024
"""

import os
import sys
import subprocess
import time
from pathlib import Path

def run_project(project_path, script_name, description):
    """Запуск отдельного проекта"""
    print(f"\n{'='*60}")
    print(f"🚀 ЗАПУСК: {description}")
    print(f"{'='*60}")
    
    try:
        # Переход в директорию проекта
        os.chdir(project_path)
        
        # Установка зависимостей
        if os.path.exists('requirements.txt'):
            print("📦 Установка зависимостей...")
            subprocess.run([sys.executable, '-m', 'pip', 'install', '-r', 'requirements.txt'], 
                         check=True, capture_output=True)
        
        # Запуск скрипта
        print(f"▶️ Запуск {script_name}...")
        result = subprocess.run([sys.executable, script_name], 
                              capture_output=True, text=True, timeout=300)
        
        if result.returncode == 0:
            print("✅ Проект выполнен успешно!")
        else:
            print(f"❌ Ошибка выполнения: {result.stderr}")
            
    except subprocess.TimeoutExpired:
        print("⏰ Превышено время ожидания (5 минут)")
    except Exception as e:
        print(f"❌ Ошибка: {e}")
    finally:
        # Возврат в корневую директорию
        os.chdir(Path(__file__).parent)

def main():
    """Основная функция для запуска всех проектов"""
    print("🎯 ЗАПУСК ВСЕХ ПРОЕКТОВ ПОРТФОЛИО")
    print("=" * 60)
    
    # Определение корневой директории
    root_dir = Path(__file__).parent
    
    # Список проектов для запуска
    projects = [
        {
            'path': root_dir / '1_sales_analysis',
            'script': 'sales_analysis.py',
            'description': 'Анализ продаж и прогнозирование'
        },
        {
            'path': root_dir / '2_customer_segmentation',
            'script': 'customer_segmentation.py',
            'description': 'Сегментация клиентов и RFM анализ'
        },
        {
            'path': root_dir / '3_time_series_analysis',
            'script': 'time_series_analysis.py',
            'description': 'Анализ временных рядов и трендов'
        },
        {
            'path': root_dir / '4_ab_testing',
            'script': 'ab_testing.py',
            'description': 'A/B тестирование и статистический анализ'
        },
        {
            'path': root_dir / '6_web_scraping_analysis',
            'script': 'web_scraping.py',
            'description': 'Веб-скрапинг и анализ конкурентов'
        },
        {
            'path': root_dir / '7_sql_analytics',
            'script': 'sql_analytics.py',
            'description': 'SQL аналитика и оптимизация запросов'
        },
        {
            'path': root_dir / '8_websocket',
            'script': 'websocket_unified.py',
            'description': 'WebSocket для Binance и Bybit'
        }
    ]
    
    # Запуск проектов
    successful_projects = 0
    total_projects = len(projects)
    
    for i, project in enumerate(projects, 1):
        print(f"\n📊 Проект {i}/{total_projects}")
        
        if project['path'].exists():
            run_project(project['path'], project['script'], project['description'])
            successful_projects += 1
        else:
            print(f"❌ Директория {project['path']} не найдена")
        
        # Пауза между проектами
        if i < total_projects:
            print("\n⏳ Пауза 3 секунды...")
            time.sleep(3)
    
    # Итоговая статистика
    print(f"\n{'='*60}")
    print("📊 ИТОГОВАЯ СТАТИСТИКА")
    print(f"{'='*60}")
    print(f"✅ Успешно выполнено: {successful_projects}/{total_projects}")
    print(f"❌ Ошибок: {total_projects - successful_projects}")
    
    if successful_projects == total_projects:
        print("🎉 Все проекты выполнены успешно!")
    else:
        print("⚠️ Некоторые проекты завершились с ошибками")
    
    print("\n💡 Для запуска интерактивной дашборды выполните:")
    print("   python 5_interactive_dashboard/dashboard.py")

if __name__ == "__main__":
    main()
