import telebot
from telebot import types
import random
import json
import sqlite3
from datetime import datetime, timedelta
import time
import threading

# Токен бота (получите у @BotFather)
TOKEN = '8693245518:AAGN6OY9b9zoy7kRD1zMlB-f499WYUju968'
bot = telebot.TeleBot(TOKEN)

# Создание базы данных
def init_db():
    conn = sqlite3.connect('english_learning.db')
    c = conn.cursor()
    
    # Таблица пользователей
    c.execute('''CREATE TABLE IF NOT EXISTS users
                 (user_id INTEGER PRIMARY KEY,
                  username TEXT,
                  first_name TEXT,
                  level TEXT DEFAULT 'beginner',
                  daily_goal INTEGER DEFAULT 10,
                  streak INTEGER DEFAULT 0,
                  last_active DATE,
                  total_words INTEGER DEFAULT 0)''')
    
    # Таблица слов
    c.execute('''CREATE TABLE IF NOT EXISTS words
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  word TEXT UNIQUE,
                  translation TEXT,
                  example TEXT,
                  level TEXT,
                  category TEXT)''')
    
    # Таблица изученных слов пользователя
    c.execute('''CREATE TABLE IF NOT EXISTS user_words
                 (user_id INTEGER,
                  word_id INTEGER,
                  learned_date DATE,
                  repetitions INTEGER DEFAULT 0,
                  next_review DATE,
                  FOREIGN KEY (user_id) REFERENCES users (user_id),
                  FOREIGN KEY (word_id) REFERENCES words (id))''')
    
    # Таблица тестов
    c.execute('''CREATE TABLE IF NOT EXISTS test_results
                 (user_id INTEGER,
                  test_date DATE,
                  score INTEGER,
                  total_questions INTEGER,
                  FOREIGN KEY (user_id) REFERENCES users (user_id))''')
    
    conn.commit()
    conn.close()

# Добавление начальных слов
def add_initial_words():
    words = [
        # Уровень Beginner (A1)
        ('hello', 'привет', 'Hello, how are you?', 'beginner', 'greetings'),
        ('goodbye', 'до свидания', 'Goodbye, see you tomorrow!', 'beginner', 'greetings'),
        ('cat', 'кот', 'The cat is sleeping', 'beginner', 'animals'),
        ('dog', 'собака', 'My dog is friendly', 'beginner', 'animals'),
        ('house', 'дом', 'I live in a big house', 'beginner', 'objects'),
        ('car', 'машина', 'The car is red', 'beginner', 'objects'),
        ('water', 'вода', 'I drink water', 'beginner', 'food'),
        ('food', 'еда', 'The food is delicious', 'beginner', 'food'),
        ('happy', 'счастливый', 'I am happy today', 'beginner', 'emotions'),
        ('sad', 'грустный', 'She looks sad', 'beginner', 'emotions'),
        
        # Уровень Elementary (A2)
        ('beautiful', 'красивый', 'What a beautiful day!', 'elementary', 'adjectives'),
        ('expensive', 'дорогой', 'This car is expensive', 'elementary', 'adjectives'),
        ('restaurant', 'ресторан', 'Let\'s go to a restaurant', 'elementary', 'places'),
        ('airport', 'аэропорт', 'I need to go to the airport', 'elementary', 'places'),
        ('delicious', 'вкусный', 'This cake is delicious', 'elementary', 'food'),
        ('difficult', 'трудный', 'English is not difficult', 'elementary', 'adjectives'),
        
        # Уровень Intermediate (B1)
        ('opportunity', 'возможность', 'This is a great opportunity', 'intermediate', 'abstract'),
        ('experience', 'опыт', 'I have work experience', 'intermediate', 'abstract'),
        ('environment', 'окружающая среда', 'We must protect the environment', 'intermediate', 'nature'),
        ('government', 'правительство', 'The government makes laws', 'intermediate', 'politics'),
        ('education', 'образование', 'Education is important', 'intermediate', 'abstract'),
    ]
    
    conn = sqlite3.connect('english_learning.db')
    c = conn.cursor()
    
    for word in words:
        try:
            c.execute('''INSERT OR IGNORE INTO words (word, translation, example, level, category)
                        VALUES (?, ?, ?, ?, ?)''', word)
        except:
            pass
    
    conn.commit()
    conn.close()

# Функции для работы с пользователями
def get_or_create_user(user_id, username, first_name):
    conn = sqlite3.connect('english_learning.db')
    c = conn.cursor()
    
    c.execute('SELECT * FROM users WHERE user_id = ?', (user_id,))
    user = c.fetchone()
    
    if not user:
        c.execute('''INSERT INTO users (user_id, username, first_name, last_active)
                    VALUES (?, ?, ?, ?)''', 
                 (user_id, username, first_name, datetime.now().date()))
        conn.commit()
        user = (user_id, username, first_name, 'beginner', 10, 0, datetime.now().date(), 0)
    
    conn.close()
    return user

def update_streak(user_id):
    conn = sqlite3.connect('english_learning.db')
    c = conn.cursor()
    
    c.execute('SELECT last_active, streak FROM users WHERE user_id = ?', (user_id,))
    result = c.fetchone()
    
    if result:
        last_active = datetime.strptime(result[0], '%Y-%m-%d').date()
        today = datetime.now().date()
        streak = result[1]
        
        if last_active == today - timedelta(days=1):
            streak += 1
        elif last_active < today - timedelta(days=1):
            streak = 1
        elif last_active == today:
            streak = streak
        
        c.execute('''UPDATE users 
                    SET last_active = ?, streak = ?
                    WHERE user_id = ?''', 
                 (today, streak, user_id))
        conn.commit()
    
    conn.close()
    return streak

# Клавиатуры
def main_keyboard():
    keyboard = types.ReplyKeyboardMarkup(row_width=2, resize_keyboard=True)
    buttons = [
        types.KeyboardButton('📚 Новое слово'),
        types.KeyboardButton('📝 Тест'),
        types.KeyboardButton('📊 Прогресс'),
        types.KeyboardButton('⚙️ Настройки'),
        types.KeyboardButton('📖 Словарь'),
        types.KeyboardButton('📈 Статистика')
    ]
    keyboard.add(*buttons)
    return keyboard

def levels_keyboard():
    keyboard = types.ReplyKeyboardMarkup(row_width=2, resize_keyboard=True)
    buttons = [
        types.KeyboardButton('🔰 Beginner'),
        types.KeyboardButton('📘 Elementary'),
        types.KeyboardButton('📙 Intermediate'),
        types.KeyboardButton('🔙 Назад')
    ]
    keyboard.add(*buttons)
    return keyboard

def settings_keyboard():
    keyboard = types.ReplyKeyboardMarkup(row_width=2, resize_keyboard=True)
    buttons = [
        types.KeyboardButton('🎯 Цель слов в день'),
        types.KeyboardButton('📚 Уровень сложности'),
        types.KeyboardButton('🔄 Сбросить прогресс'),
        types.KeyboardButton('🔙 Назад')
    ]
    keyboard.add(*buttons)
    return keyboard

# Обработчики команд
@bot.message_handler(commands=['start'])
def start(message):
    user = get_or_create_user(
        message.from_user.id,
        message.from_user.username,
        message.from_user.first_name
    )
    
    welcome_text = f"""
🌟 Привет, {message.from_user.first_name}! Я помогу тебе выучить английский язык!

🇬🇧 Доступные функции:
📚 Изучай новые слова каждый день
📝 Проверяй знания с помощью тестов
📊 Отслеживай свой прогресс
🔥 Соревнуйся с самим собой

Твой текущий уровень: {user[3]}
Твоя streak (дней подряд): {user[5]}

Начнем обучение? Используй кнопки ниже!
    """
    
    bot.send_message(message.chat.id, welcome_text, reply_markup=main_keyboard())

@bot.message_handler(func=lambda message: message.text == '📚 Новое слово')
def new_word(message):
    user_id = message.from_user.id
    user = get_or_create_user(user_id, message.from_user.username, message.from_user.first_name)
    
    conn = sqlite3.connect('english_learning.db')
    c = conn.cursor()
    
    # Получаем слова, которые пользователь еще не изучал
    c.execute('''SELECT w.* FROM words w
                 WHERE w.level = ?
                 AND w.id NOT IN (
                     SELECT word_id FROM user_words 
                     WHERE user_id = ?
                 )
                 ORDER BY RANDOM()
                 LIMIT 1''', (user[3], user_id))
    
    word = c.fetchone()
    
    if word:
        word_info = f"""
🔤 Новое слово:
{word[1]} - {word[2]}

📝 Пример:
{word[3]}

Уровень: {word[4]}
Категория: {word[5]}
        """
        
        # Сохраняем слово как изучаемое
        c.execute('''INSERT INTO user_words (user_id, word_id, learned_date, next_review)
                    VALUES (?, ?, ?, ?)''',
                 (user_id, word[0], datetime.now().date(), 
                  datetime.now().date() + timedelta(days=1)))
        
        conn.commit()
        
        keyboard = types.InlineKeyboardMarkup()
        keyboard.add(
            types.InlineKeyboardButton('✅ Знаю это слово', callback_data=f'know_{word[0]}'),
            types.InlineKeyboardButton('❓ Еще пример', callback_data=f'example_{word[0]}')
        )
        
        bot.send_message(message.chat.id, word_info, reply_markup=keyboard)
    else:
        bot.send_message(message.chat.id, 
                        "🎉 Поздравляю! Ты выучил все слова этого уровня! Переключи уровень в настройках.")
    
    conn.close()

@bot.message_handler(func=lambda message: message.text == '📝 Тест')
def start_test(message):
    user_id = message.from_user.id
    user = get_or_create_user(user_id, message.from_user.username, message.from_user.first_name)
    
    conn = sqlite3.connect('english_learning.db')
    c = conn.cursor()
    
    # Получаем изученные слова для теста
    c.execute('''SELECT w.* FROM words w
                 INNER JOIN user_words uw ON w.id = uw.word_id
                 WHERE uw.user_id = ?
                 ORDER BY RANDOM()
                 LIMIT 5''', (user_id,))
    
    words = c.fetchall()
    conn.close()
    
    if len(words) < 5:
        bot.send_message(message.chat.id, 
                        "📚 Тебе нужно выучить больше слов перед тестом! Используй команду 'Новое слово'.")
        return
    
    # Сохраняем тест в памяти
    if not hasattr(bot, 'active_tests'):
        bot.active_tests = {}
    
    test_data = {
        'words': words,
        'current': 0,
        'correct': 0
    }
    bot.active_tests[user_id] = test_data
    
    ask_question(message.chat.id, user_id)

def ask_question(chat_id, user_id):
    test_data = bot.active_tests[user_id]
    current_word = test_data['words'][test_data['current']]
    
    # Создаем варианты ответов
    conn = sqlite3.connect('english_learning.db')
    c = conn.cursor()
    c.execute('''SELECT translation FROM words 
                 WHERE id != ? 
                 ORDER BY RANDOM() 
                 LIMIT 3''', (current_word[0],))
    wrong_answers = [row[0] for row in c.fetchall()]
    conn.close()
    
    options = wrong_answers + [current_word[2]]
    random.shuffle(options)
    
    keyboard = types.InlineKeyboardMarkup(row_width=2)
    for i, option in enumerate(options):
        keyboard.add(types.InlineKeyboardButton(
            option, 
            callback_data=f'test_{test_data["current"]}_{option}'
        ))
    
    question = f"Вопрос {test_data['current'] + 1} из {len(test_data['words'])}\n\n"
    question += f"Как переводится слово: {current_word[1]}?"
    
    bot.send_message(chat_id, question, reply_markup=keyboard)

@bot.message_handler(func=lambda message: message.text == '📊 Прогресс')
def show_progress(message):
    user_id = message.from_user.id
    update_streak(user_id)
    
    conn = sqlite3.connect('english_learning.db')
    c = conn.cursor()
    
    # Статистика пользователя
    c.execute('SELECT * FROM users WHERE user_id = ?', (user_id,))
    user = c.fetchone()
    
    # Количество изученных слов
    c.execute('SELECT COUNT(DISTINCT word_id) FROM user_words WHERE user_id = ?', (user_id,))
    learned_words = c.fetchone()[0]
    
    # Количество слов для повторения сегодня
    c.execute('''SELECT COUNT(*) FROM user_words 
                 WHERE user_id = ? AND next_review <= ?''',
              (user_id, datetime.now().date()))
    review_words = c.fetchone()[0]
    
    # Результаты тестов
    c.execute('''SELECT AVG(score * 100.0 / total_questions) 
                 FROM test_results WHERE user_id = ?''', (user_id,))
    avg_score = c.fetchone()[0] or 0
    
    progress_text = f"""
📊 ТВОЙ ПРОГРЕСС

👤 Уровень: {user[3]}
📚 Изучено слов: {learned_words}
🎯 Цель в день: {user[4]}
🔥 Дней подряд: {user[5]}
📝 Слов для повторения: {review_words}
📈 Средний результат тестов: {avg_score:.1f}%

💪 Продолжай в том же духе!
    """
    
    bot.send_message(message.chat.id, progress_text, reply_markup=main_keyboard())
    conn.close()

@bot.message_handler(func=lambda message: message.text == '⚙️ Настройки')
def settings(message):
    bot.send_message(message.chat.id, 
                    "⚙️ Настройки\nВыбери, что хочешь изменить:",
                    reply_markup=settings_keyboard())

@bot.message_handler(func=lambda message: message.text == '🎯 Цель слов в день')
def set_goal(message):
    msg = bot.send_message(message.chat.id, 
                          "📝 Введи новую цель (количество слов в день, от 1 до 50):")
    bot.register_next_step_handler(msg, process_goal_step)

def process_goal_step(message):
    try:
        goal = int(message.text)
        if 1 <= goal <= 50:
            conn = sqlite3.connect('english_learning.db')
            c = conn.cursor()
            c.execute('UPDATE users SET daily_goal = ? WHERE user_id = ?',
                     (goal, message.from_user.id))
            conn.commit()
            conn.close()
            bot.send_message(message.chat.id, 
                            f"✅ Цель изменена на {goal} слов в день!",
                            reply_markup=main_keyboard())
        else:
            bot.send_message(message.chat.id, 
                            "❌ Число должно быть от 1 до 50. Попробуй снова.",
                            reply_markup=settings_keyboard())
    except ValueError:
        bot.send_message(message.chat.id, 
                        "❌ Пожалуйста, введи число.",
                        reply_markup=settings_keyboard())

@bot.message_handler(func=lambda message: message.text == '📚 Уровень сложности')
def set_level(message):
    bot.send_message(message.chat.id, 
                    "📚 Выбери свой уровень:",
                    reply_markup=levels_keyboard())

@bot.message_handler(func=lambda message: message.text in ['🔰 Beginner', '📘 Elementary', '📙 Intermediate'])
def change_level(message):
    level_map = {
        '🔰 Beginner': 'beginner',
        '📘 Elementary': 'elementary',
        '📙 Intermediate': 'intermediate'
    }
    
    new_level = level_map[message.text]
    
    conn = sqlite3.connect('english_learning.db')
    c = conn.cursor()
    c.execute('UPDATE users SET level = ? WHERE user_id = ?',
             (new_level, message.from_user.id))
    conn.commit()
    conn.close()
    
    bot.send_message(message.chat.id, 
                    f"✅ Уровень изменен на {message.text}!",
                    reply_markup=main_keyboard())

@bot.message_handler(func=lambda message: message.text == '📖 Словарь')
def show_dictionary(message):
    user_id = message.from_user.id
    
    conn = sqlite3.connect('english_learning.db')
    c = conn.cursor()
    
    c.execute('''SELECT w.word, w.translation, w.example 
                 FROM words w
                 INNER JOIN user_words uw ON w.id = uw.word_id
                 WHERE uw.user_id = ?
                 ORDER BY w.word''', (user_id,))
    
    words = c.fetchall()
    conn.close()
    
    if words:
        dict_text = "📖 ТВОЙ СЛОВАРЬ\n\n"
        for i, word in enumerate(words[:10]):  # Показываем первые 10 слов
            dict_text += f"{i+1}. {word[0]} - {word[1]}\n"
        
        if len(words) > 10:
            dict_text += f"\n...и еще {len(words) - 10} слов"
        
        bot.send_message(message.chat.id, dict_text)
    else:
        bot.send_message(message.chat.id, 
                        "📚 Твой словарь пока пуст. Начни учить слова!")

@bot.message_handler(func=lambda message: message.text == '📈 Статистика')
def show_stats(message):
    user_id = message.from_user.id
    
    conn = sqlite3.connect('english_learning.db')
    c = conn.cursor()
    
    # Статистика по дням
    c.execute('''SELECT DATE(learned_date), COUNT(*) 
                 FROM user_words 
                 WHERE user_id = ?
                 GROUP BY DATE(learned_date)
                 ORDER BY learned_date DESC
                 LIMIT 7''', (user_id,))
    
    daily_stats = c.fetchall()
    
    # Результаты тестов
    c.execute('''SELECT test_date, score, total_questions 
                 FROM test_results 
                 WHERE user_id = ?
                 ORDER BY test_date DESC
                 LIMIT 5''', (user_id,))
    
    test_stats = c.fetchall()
    conn.close()
    
    stats_text = "📈 ПОДРОБНАЯ СТАТИСТИКА\n\n"
    
    if daily_stats:
        stats_text += "📊 Активность по дням:\n"
        for date, count in daily_stats:
            stats_text += f"{date}: {count} слов\n"
    
    if test_stats:
        stats_text += "\n📝 Последние тесты:\n"
        for date, score, total in test_stats:
            percent = (score * 100) // total
            stats_text += f"{date}: {score}/{total} ({percent}%)\n"
    
    bot.send_message(message.chat.id, stats_text)

@bot.message_handler(func=lambda message: message.text == '🔄 Сбросить прогресс')
def reset_progress(message):
    keyboard = types.InlineKeyboardMarkup()
    keyboard.add(
        types.InlineKeyboardButton('✅ Да, сбросить', callback_data='reset_confirm'),
        types.InlineKeyboardButton('❌ Нет, отмена', callback_data='reset_cancel')
    )
    
    bot.send_message(message.chat.id,
                    "⚠️ Ты уверен, что хочешь сбросить весь прогресс?\n"
                    "Все изученные слова будут удалены!",
                    reply_markup=keyboard)

@bot.message_handler(func=lambda message: message.text == '🔙 Назад')
def back_to_main(message):
    bot.send_message(message.chat.id, "Главное меню:", reply_markup=main_keyboard())

# Обработчики callback'ов
@bot.callback_query_handler(func=lambda call: True)
def callback_handler(call):
    user_id = call.from_user.id
    
    if call.data.startswith('know_'):
        word_id = call.data.split('_')[1]
        bot.answer_callback_query(call.id, "Отлично! Слово добавлено в словарь!")
        
    elif call.data.startswith('example_'):
        word_id = call.data.split('_')[1]
        conn = sqlite3.connect('english_learning.db')
        c = conn.cursor()
        c.execute('SELECT example FROM words WHERE id = ?', (word_id,))
        example = c.fetchone()[0]
        conn.close()
        
        bot.send_message(call.message.chat.id, f"📝 Пример: {example}")
        
    elif call.data.startswith('test_'):
        parts = call.data.split('_')
        question_num = int(parts[1])
        answer = parts[2]
        
        test_data = bot.active_tests.get(user_id)
        if test_data and test_data['current'] == question_num:
            current_word = test_data['words'][question_num]
            
            if answer == current_word[2]:
                test_data['correct'] += 1
                bot.answer_callback_query(call.id, "✅ Правильно!")
            else:
                bot.answer_callback_query(call.id, 
                                         f"❌ Неправильно. Правильный ответ: {current_word[2]}")
            
            test_data['current'] += 1
            
            if test_data['current'] < len(test_data['words']):
                ask_question(call.message.chat.id, user_id)
            else:
                # Тест окончен
                score = test_data['correct']
                total = len(test_data['words'])
                percent = (score * 100) // total
                
                # Сохраняем результат
                conn = sqlite3.connect('english_learning.db')
                c = conn.cursor()
                c.execute('''INSERT INTO test_results (user_id, test_date, score, total_questions)
                           VALUES (?, ?, ?, ?)''',
                         (user_id, datetime.now().date(), score, total))
                conn.commit()
                conn.close()
                
                bot.send_message(call.message.chat.id,
                               f"📝 Тест завершен!\n\n"
                               f"✅ Правильных ответов: {score}/{total}\n"
                               f"📊 Результат: {percent}%")
                
                del bot.active_tests[user_id]
    
    elif call.data == 'reset_confirm':
        conn = sqlite3.connect('english_learning.db')
        c = conn.cursor()
        c.execute('DELETE FROM user_words WHERE user_id = ?', (user_id,))
        c.execute('DELETE FROM test_results WHERE user_id = ?', (user_id,))
        c.execute('''UPDATE users SET total_words = 0, streak = 0 
                    WHERE user_id = ?''', (user_id,))
        conn.commit()
        conn.close()
        
        bot.edit_message_text("✅ Прогресс сброшен! Начни учиться заново!",
                            call.message.chat.id, call.message.message_id)
        
    elif call.data == 'reset_cancel':
        bot.edit_message_text("❌ Сброс отменен",
                            call.message.chat.id, call.message.message_id)

# Функция для напоминаний
def send_reminders():
    while True:
        now = datetime.now()
        # Отправляем напоминания в 20:00 каждый день
        if now.hour == 20 and now.minute == 0:
            conn = sqlite3.connect('english_learning.db')
            c = conn.cursor()
            
            c.execute('SELECT user_id FROM users')
            users = c.fetchall()
            conn.close()
            
            for user in users:
                try:
                    bot.send_message(user[0], 
                                   "📚 Не забудь позаниматься английским сегодня!\n"
                                   "Используй /start для начала.")
                except:
                    pass
            
            time.sleep(60)  # Чтобы не отправить несколько раз
        time.sleep(30)

# Запуск бота
if __name__ == '__main__':
    init_db()
    add_initial_words()
    
    # Запуск потока с напоминаниями
    reminder_thread = threading.Thread(target=send_reminders, daemon=True)
    reminder_thread.start()
    
    print("Бот запущен...")
    bot.infinity_polling()