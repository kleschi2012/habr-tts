import requests
import re
import asyncio
import edge_tts
import sys
import os
from bs4 import BeautifulSoup

def get_article_text(url):
    """
    Загружает статью с Хабра и извлекает из неё чистый текст.
    """
    try:
        # Заголовки чтоб не блокнули
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        
        print(f"Загружаю статью: {url}")
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()  # Проверяем, что страница загрузилась
        
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # Ищем тело статьи на Хабре 
        article_body = soup.find('div', class_='article-formatted-body')
        
        if not article_body:
            # Пробуем альтернативный класс (на всякий случай)
            article_body = soup.find('div', class_='content html_format')
        
        if not article_body:
            print("Не удалось найти текст статьи на странице")
            return None
        
        # Получаем текст
        text = article_body.get_text(separator='\n', strip=True)
        
        # Очищаем текст от мусора
        text = clean_text(text)
        
        return text
        
    except requests.exceptions.RequestException as e:
        print(f"Ошибка загрузки страницы: {e}")
        return None
    except Exception as e:
        print(f"Неожиданная ошибка: {e}")
        return None

def clean_text(text):
    """
    Очищает текст от лишних символов, кода, ссылок и т.д.
    """
    # Убираем markdown ссылки [текст](url) оставляем только текст
    text = re.sub(r'\[([^\]]+)\]\([^\)]+\)', r'\1', text)
    
    # Убираем голые URL
    text = re.sub(r'https?://\S+', '', text)
    
    # Убираем markdown-заголовки (# Заголовок)
    text = re.sub(r'^#+\s+', '', text, flags=re.MULTILINE)
    
    # Убираем markdown-жирный текст **жирный** -> жирный
    text = re.sub(r'\*\*([^*]+)\*\*', r'\1', text)
    
    # Убираем markdown-курсив *курсив* -> курсив
    text = re.sub(r'\*([^*]+)\*', r'\1', text)
    
    # Убираем блоки кода между ``` и ```
    text = re.sub(r'```[\s\S]*?```', ' [блок кода пропущен] ', text)
    
    # Убираем строчки кода, начинающиеся с пробелов или табуляции (4+ пробелов)
    text = re.sub(r'^\s{4,}[^\n]*\n?', '', text, flags=re.MULTILINE)
    
    # Убираем множественные переносы строк
    text = re.sub(r'\n\s*\n', '\n\n', text)
    
    # лишние пробелы
    text = re.sub(r' +', ' ', text)
    
    return text.strip()

async def text_to_speech(text, output_filename="article.mp3"):
    """
    Превращает текст в речь через Edge TTS (нейросетевые голоса)
    """
    # Голоса для русского языка (можно менять):
    # ru-RU-SvetlanaNeural — женский, тёплый
    # ru-RU-DariyaNeural — женский, энергичный  
    # ru-RU-DmitryNeural — мужской
    VOICE = "ru-RU-DmitryNeural"
    
    # Настройки 
    rate = "+0%"     # Скорость: "-10%" медленнее, "+10%" быстрее
    volume = "+0%"   # Громкость: "-20%" тише, "+20%" громче
    
    try:
        communicate = edge_tts.Communicate(text, VOICE, rate=rate, volume=volume)
        
        print("Генерирую аудио (нейросетевой голос)...")
        await communicate.save(output_filename)
        
        # показываем полный путь к файлу
        full_path = os.path.abspath(output_filename)
        print(f"Готово! Файл: {full_path}")
        
        return True
        
    except Exception as e:
        print(f"Ошибка при создании аудио: {e}")
        return False

def main():
    """
    Главная функция получает URL, парсит, озвучивает.
    """
    print("=" * 50)
    print("Habr TTS — озвучивание статей с Хабра")
    print("=" * 50)
    
    # Получаем URL из аргументов командной строки или запрашиваем
    if len(sys.argv) > 1:
        url = sys.argv[1]
    else:
        url = input("Введите URL статьи с Хабра: ").strip()
    
    if not url:
        print("URL не может быть пустым")
        return
    
    # получаем текст статьи
    article_text = get_article_text(url)
    
    if not article_text:
        print("Не удалось получить текст статьи. Проверьте URL.")
        return
    
    print(f"Текст загружен. Длина: {len(article_text)} символов")
    
    # для проверки небольшой отрывок
    preview = article_text[:200] + "..." if len(article_text) > 200 else article_text
    print(f"\nОтрывок текста:\n{preview}\n")
    
    # Начинаем озвучивание (асинхронная функция)
    print("Начинаю озвучивание...")
    success = asyncio.run(text_to_speech(article_text))
    
    if success:
        print("\n✅ Всё готово! Можно слушать article.mp3")
    else:
        print("\n❌ Что-то пошло не так при создании аудио")

if __name__ == "__main__":
    main()
