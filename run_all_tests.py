#!/usr/bin/env python3
"""
Оркестратор для автоматического запуска всех тестов
Запускает эмуляторы и тесты одной командой
"""

import subprocess
import sys
import os
import time
import platform

def check_appium():
    """Проверяет, запущен ли Appium сервер"""
    try:
        result = subprocess.run(["curl", "-s", "http://localhost:4723/status"], 
                              capture_output=True, text=True)
        if "ready" in result.stdout:
            return True
    except:
        pass
    return False

def start_appium():
    """Запускает Appium сервер в фоне"""
    print("🚀 Запускаю Appium сервер...")
    if platform.system() == "Windows":
        subprocess.Popen(["start", "cmd", "/c", "appium"], shell=True)
    else:
        subprocess.Popen(["appium"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    
    # Ждем запуска
    for i in range(30):
        if check_appium():
            print("✅ Appium сервер запущен")
            return True
        time.sleep(1)
    print("❌ Не удалось запустить Appium")
    return False

def start_android_emulator():
    """Запускает Android эмулятор"""
    print("📱 Запускаю Android эмулятор...")
    try:
        # Получаем список доступных эмуляторов
        result = subprocess.run(["emulator", "-list-avds"], capture_output=True, text=True)
        emulators = result.stdout.strip().split('\n')
        
        if emulators and emulators[0]:
            subprocess.Popen(["emulator", "-avd", emulators[0], "-no-window"])
            time.sleep(10)
            print(f"✅ Эмулятор {emulators[0]} запущен")
            return True
        else:
            print("⚠️ Нет доступных эмуляторов Android")
            return False
    except Exception as e:
        print(f"⚠️ Не удалось запустить эмулятор: {e}")
        return False

def main():
    """Главная функция"""
    print("="*60)
    print("🐛 КРОСС-ПЛАТФОРМЕННЫЙ АВТОМАТИЗИРОВАННЫЙ ТЕСТ")
    print("="*60)
    
    # 1. Запускаем Appium
    if not check_appium():
        if not start_appium():
            print("⚠️ Appium не запущен, мобильные тесты будут пропущены")
    else:
        print("✅ Appium уже запущен")
    
    # 2. Запускаем Android эмулятор (опционально)
    start_android_emulator()
    
    # 3. Запускаем основные тесты
    print("\n🧪 Запуск тестов...")
    result = subprocess.run([
        sys.executable, "-m", "pytest", "test_all_in_one.py",
        "--html=reports/final_report.html",
        "--self-contained-html",
        "-v", "-s"
    ])
    
    # 4. Выводим результат
    print("\n" + "="*60)
    if result.returncode == 0:
        print("✅ ВСЕ ТЕСТЫ ПРОШЛИ УСПЕШНО!")
    else:
        print("⚠️ НЕКОТОРЫЕ ТЕСТЫ НЕ ПРОШЛИ (см. отчет)")
    
    print("📊 Отчеты сохранены в папке 'reports/'")
    print("  - final_report.html (основной отчет)")
    print("  - crossplatform_report.html (детальный отчет с багами)")
    print("="*60)

if __name__ == "__main__":
    main()