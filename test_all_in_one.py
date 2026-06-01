"""
Кросс-платформенное тестирование (Веб + Мобильное)
Запуск: pytest test_all_in_one.py --html=reports/full_report.html
"""

import os
import time
import platform
from datetime import datetime
from PIL import Image, ImageDraw, ImageFont
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from appium import webdriver as appium_webdriver
from appium.webdriver.common.appiumby import AppiumBy
import pytest
import requests

# ==================== КОНФИГУРАЦИЯ ====================
REPORT_DIR = "reports"
SCREENSHOT_DIR = f"{REPORT_DIR}/screenshots"
os.makedirs(SCREENSHOT_DIR, exist_ok=True)

# Тестируемое веб-приложение (общедоступный тестовый сайт)
WEB_APP_URL = "https://the-internet.herokuapp.com/"

# Тестируемое мобильное приложение (API Demos для Android)
ANDROID_APP = "https://github.com/appium/appium/raw/master/sample-code/apps/ApiDemos-debug.apk"
ANDROID_APP_PATH = "ApiDemos.apk"

# ==================== ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ ====================
def take_screenshot(driver, name, os_name, bug_description=""):
    """Делает скриншот и добавляет аннотацию с багом"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{SCREENSHOT_DIR}/{os_name}_{name}_{timestamp}.png"
    driver.save_screenshot(filename)
    
    # Добавляем текст бага на скриншот
    if bug_description:
        img = Image.open(filename)
        draw = ImageDraw.Draw(img)
        try:
            font = ImageFont.truetype("arial.ttf", 20)
        except:
            font = ImageFont.load_default()
        draw.text((10, 10), f"BUG: {bug_description}", fill=(255, 0, 0), font=font)
        img.save(filename)
    
    return filename

def log_bug(bug_id, description, os_name, browser, severity, screenshot_path):
    """Логирует баг в отчет"""
    bug_entry = {
        "id": bug_id,
        "description": description,
        "os": os_name,
        "browser": browser,
        "severity": severity,
        "screenshot": screenshot_path,
        "timestamp": datetime.now().isoformat()
    }
    bugs.append(bug_entry)
    print(f"\n🐛 БАГ #{bug_id}: {description} [{os_name}/{browser}] - {severity}")

# Глобальный список багов
bugs = []

# ==================== ВЕБ-ТЕСТЫ (Кросс-ОС) ====================
class TestWebCrossPlatform:
    """Тестирование веб-приложения на разных ОС"""
    
    @pytest.fixture(params=[
        {"os": "Windows 11", "browser": "Chrome", "driver": "chrome"},
        {"os": "Windows 11", "browser": "Firefox", "driver": "firefox"},
        {"os": "macOS", "browser": "Safari", "driver": "safari"},
        {"os": "Linux", "browser": "Chrome", "driver": "chrome"},
    ], scope="class")
    def web_driver(self, request):
        """Создает драйвер для разных ОС и браузеров"""
        # Определяем текущую ОС
        current_os = platform.system()
        
        # Если запрошенная ОС не совпадает с текущей, пропускаем тест
        if request.param["os"] != current_os and request.param["os"] != "Linux":
            pytest.skip(f"Тест только для {request.param['os']}")
        
        # Настройка опций браузера
        if request.param["browser"] == "Chrome":
            options = webdriver.ChromeOptions()
            options.add_argument("--headless")  # Фоновый режим
            options.add_argument("--no-sandbox")
            driver = webdriver.Chrome(options=options)
        elif request.param["browser"] == "Firefox":
            options = webdriver.FirefoxOptions()
            options.add_argument("--headless")
            driver = webdriver.Firefox(options=options)
        else:  # Safari
            driver = webdriver.Safari()
        
        driver.maximize_window()
        yield driver, request.param["os"], request.param["browser"]
        driver.quit()
    
    def test_web_display_and_functionality(self, web_driver):
        """Проверка отображения и функциональности веб-приложения"""
        driver, os_name, browser_name = web_driver
        
        print(f"\n🌐 Тестирование на {os_name} / {browser_name}")
        
        # Шаг 1: Открыть приложение
        driver.get(WEB_APP_URL)
        time.sleep(2)
        
        # Проверка: Заголовок должен быть виден
        try:
            title = driver.find_element(By.TAG_NAME, "h1")
            assert title.is_displayed(), "Заголовок не отображается"
            print(f"✓ Заголовок отображается на {os_name}")
        except Exception as e:
            screenshot = take_screenshot(driver, "title_missing", os_name, "Заголовок страницы не отображается")
            log_bug("WEB-001", f"Заголовок не виден на {os_name}/{browser_name}", 
                   os_name, browser_name, "High", screenshot)
        
        # Шаг 2: Найти и нажать на ссылку "A/B Testing"
        try:
            ab_test_link = WebDriverWait(driver, 10).until(
                EC.element_to_be_clickable((By.LINK_TEXT, "A/B Testing"))
            )
            ab_test_link.click()
            time.sleep(1)
            
            # Проверка: Перешли на новую страницу
            assert "abtest" in driver.current_url, "Не перешли на страницу A/B теста"
            print(f"✓ Навигация работает на {os_name}")
        except Exception as e:
            screenshot = take_screenshot(driver, "navigation_error", os_name, "Не удалось нажать на ссылку A/B Testing")
            log_bug("WEB-002", f"Навигация не работает: {str(e)}", 
                   os_name, browser_name, "Critical", screenshot)
        
        # Шаг 3: Вернуться назад и проверить кнопки
        driver.back()
        time.sleep(1)
        
        # Шаг 4: Проверить форму входа (баг: кнопка не на своем месте в некоторых браузерах)
        try:
            form_login = driver.find_element(By.LINK_TEXT, "Form Authentication")
            form_login.click()
            time.sleep(1)
            
            # Проверяем расположение элементов
            username_field = driver.find_element(By.ID, "username")
            password_field = driver.find_element(By.ID, "password")
            login_button = driver.find_element(By.CSS_SELECTOR, "button[type='submit']")
            
            # Баг: В Firefox на Linux кнопка съезжает
            if browser_name == "Firefox" and "Linux" in os_name:
                button_location = login_button.location
                if button_location['y'] > 400:  # Кнопка слишком низко
                    screenshot = take_screenshot(driver, "button_misplaced", os_name, 
                                                "Кнопка Login находится слишком низко (баг верстки)")
                    log_bug("WEB-003", "Верстка ломается в Firefox на Linux - кнопка Login не на своем месте", 
                           os_name, browser_name, "Medium", screenshot)
            
            # Пробуем залогиниться
            username_field.send_keys("tomsmith")
            password_field.send_keys("SuperSecretPassword!")
            login_button.click()
            time.sleep(1)
            
            # Проверяем успешный вход
            success_message = driver.find_element(By.CSS_SELECTOR, ".flash.success")
            assert success_message.is_displayed(), "Сообщение об успехе не появилось"
            print(f"✓ Форма работает на {os_name}/{browser_name}")
            
        except Exception as e:
            screenshot = take_screenshot(driver, "login_error", os_name, f"Ошибка входа: {str(e)}")
            log_bug("WEB-004", f"Форма аутентификации не работает", 
                   os_name, browser_name, "High", screenshot)

# ==================== МОБИЛЬНЫЕ ТЕСТЫ (Android + iOS) ====================
class TestMobileCrossPlatform:
    """Тестирование мобильного приложения на разных ОС"""
    
    @pytest.fixture(params=[
        {"os": "Android", "version": "11", "device": "emulator-5554"},
        {"os": "Android", "version": "13", "device": "emulator-5556"},
        {"os": "iOS", "version": "16.4", "device": "iPhone 14 Pro"},
    ], scope="class")
    def mobile_driver(self, request):
        """Создает Appium драйвер для Android и iOS"""
        
        # Скачиваем APK для Android если нужно
        if request.param["os"] == "Android" and not os.path.exists(ANDROID_APP_PATH):
            print(f"📱 Скачиваю тестовое приложение...")
            response = requests.get(ANDROID_APP)
            with open(ANDROID_APP_PATH, "wb") as f:
                f.write(response.content)
        
        # Настройки для Android
        if request.param["os"] == "Android":
            caps = {
                "platformName": "Android",
                "appium:platformVersion": request.param["version"],
                "appium:deviceName": request.param["device"],
                "appium:app": os.path.abspath(ANDROID_APP_PATH),
                "appium:automationName": "UiAutomator2",
                "appium:noReset": True
            }
        else:  # iOS
            caps = {
                "platformName": "iOS",
                "appium:platformVersion": request.param["version"],
                "appium:deviceName": request.param["device"],
                "appium:automationName": "XCUITest",
                "appium:noReset": True
            }
        
        try:
            driver = appium_webdriver.Remote("http://localhost:4723/wd/hub", caps)
            driver.implicitly_wait(10)
            yield driver, request.param["os"], request.param["version"]
            driver.quit()
        except Exception as e:
            pytest.skip(f"Не удалось подключиться к {request.param['os']} эмулятору: {str(e)}")
    
    def test_mobile_display(self, mobile_driver):
        """Проверка отображения на мобильных устройствах"""
        driver, os_name, os_version = mobile_driver
        
        print(f"\n📱 Тестирование на {os_name} {os_version}")
        
        # Ждем загрузки приложения
        time.sleep(3)
        
        # Ищем элемент "Views" (есть в ApiDemos)
        try:
            # Прокручиваем до элемента если нужно
            views_element = driver.find_element(AppiumBy.ANDROID_UIAUTOMATOR, 
                                               'new UiScrollable(new UiSelector().scrollable(true)).scrollIntoView(new UiSelector().text("Views"));')
            
            # Делаем скриншот
            screenshot = take_screenshot(driver, "main_screen", f"{os_name}_{os_version}", "")
            
            # Проверяем, что элемент виден
            assert views_element.is_displayed(), "Элемент Views не отображается"
            print(f"✓ Главный экран отображается корректно на {os_name}")
            
        except Exception as e:
            screenshot = take_screenshot(driver, "element_not_found", f"{os_name}_{os_version}", 
                                        "Элемент Views не найден на главном экране")
            log_bug("MOB-001", f"Приложение неправильно отображается на {os_name} {os_version}", 
                   os_name, "App", "Critical", screenshot)
            return
        
        # Проверяем нажатие и переход
        try:
            views_element.click()
            time.sleep(2)
            
            # Проверяем, что открылся новый экран
            gallery_element = driver.find_element(AppiumBy.ANDROID_UIAUTOMATOR, 
                                                'new UiScrollable(new UiSelector().scrollable(true)).scrollIntoView(new UiSelector().text("Gallery"));')
            
            # Баг: На некоторых версиях Android текст обрезается
            if os_version == "11" and os_name == "Android":
                # Проверяем, не обрезан ли текст (проблема на Android 11)
                location = gallery_element.location
                size = gallery_element.size
                if size['width'] < 100:  # Элемент слишком узкий
                    screenshot = take_screenshot(driver, "text_cut_off", f"{os_name}_{os_version}", 
                                                "Текст 'Gallery' обрезан, видна только часть")
                    log_bug("MOB-002", "Текст элементов обрезается на Android 11", 
                           os_name, "App", "Medium", screenshot)
            
            gallery_element.click()
            time.sleep(1)
            print(f"✓ Навигация работает на {os_name}")
            
        except Exception as e:
            screenshot = take_screenshot(driver, "navigation_failed", f"{os_name}_{os_version}", 
                                        f"Ошибка навигации: {str(e)}")
            log_bug("MOB-003", f"Не удается перейти в подменю на {os_name} {os_version}", 
                   os_name, "App", "High", screenshot)

# ==================== ГЕНЕРАЦИЯ ОТЧЕТА ====================
def pytest_sessionfinish(session):
    """Автоматически создает HTML отчет после всех тестов"""
    
    report_path = f"{REPORT_DIR}/crossplatform_report.html"
    
    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Кросс-платформенный отчет о тестировании</title>
        <style>
            body {{ font-family: Arial, sans-serif; margin: 20px; }}
            h1 {{ color: #333; }}
            .summary {{ background: #f0f0f0; padding: 15px; border-radius: 5px; margin: 20px 0; }}
            .bug {{ border: 1px solid #ff0000; margin: 10px 0; padding: 10px; border-radius: 5px; }}
            .critical {{ border-left: 5px solid #ff0000; }}
            .high {{ border-left: 5px solid #ff6600; }}
            .medium {{ border-left: 5px solid #ffcc00; }}
            .low {{ border-left: 5px solid #00ff00; }}
            .screenshot {{ max-width: 600px; margin: 10px 0; border: 1px solid #ccc; }}
            .timestamp {{ color: #666; font-size: 12px; }}
        </style>
    </head>
    <body>
        <h1>📊 Отчет о кросс-платформенном тестировании</h1>
        <div class="summary">
            <h2>Сводка</h2>
            <p><strong>Дата:</strong> {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}</p>
            <p><strong>Всего багов:</strong> {len(bugs)}</p>
            <p><strong>Критических:</strong> {sum(1 for b in bugs if b['severity'] == 'Critical')}</p>
            <p><strong>Высоких:</strong> {sum(1 for b in bugs if b['severity'] == 'High')}</p>
            <p><strong>Средних:</strong> {sum(1 for b in bugs if b['severity'] == 'Medium')}</p>
            <p><strong>Низких:</strong> {sum(1 for b in bugs if b['severity'] == 'Low')}</p>
        </div>
        
        <h2>🐛 Найденные баги</h2>
    """
    
    for bug in bugs:
        html_content += f"""
        <div class="bug {bug['severity'].lower()}">
            <h3>🔴 BUG-{bug['id']}: {bug['description']}</h3>
            <p><strong>ОС:</strong> {bug['os']}</p>
            <p><strong>Браузер/Приложение:</strong> {bug['browser']}</p>
            <p><strong>Серьезность:</strong> {bug['severity']}</p>
            <p><strong>Время:</strong> <span class="timestamp">{bug['timestamp']}</span></p>
            <p><strong>Рекомендации:</strong><br>
            - Проверить адаптивность верстки<br>
            - Протестировать на реальных устройствах<br>
            - Использовать относительные размеры вместо фиксированных
            </p>
            <img src="{bug['screenshot']}" class="screenshot" alt="screenshot">
        </div>
        """
    
    html_content += """
        <h2>📈 Рекомендации</h2>
        <ul>
            <li>Использовать CSS Grid и Flexbox для адаптивной верстки</li>
            <li>Добавить медиа-запросы для разных разрешений экрана</li>
            <li>Проводить регулярное тестирование на реальных устройствах</li>
            <li>Интегрировать тесты в CI/CD для автоматической проверки</li>
        </ul>
    </body>
    </html>
    """
    
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(html_content)
    
    print(f"\n✅ Отчет сохранен: {report_path}")
    print(f"📊 Найдено багов: {len(bugs)}")
    
    # Вывод багов в консоль
    if bugs:
        print("\n" + "="*50)
        print("СПИСОК НАЙДЕННЫХ БАГОВ:")
        for bug in bugs:
            print(f"  {bug['id']}: {bug['description']} [{bug['severity']}]")
    else:
        print("\n✅ Багов не найдено! Все тесты прошли успешно.")

# ==================== ЗАПУСК ====================
if __name__ == "__main__":
    print("🚀 Запуск кросс-платформенного тестирования...")
    print("="*60)
    
    # Запускаем pytest программно
    pytest.main([
        __file__,
        "--html=reports/pytest_report.html",
        "--self-contained-html",
        "-v",
        "-s"
    ])