from telebot import types
import datetime
import logging
import telebot
import random
import json


token = '8135771775:AAHKrr0JENHWAh-onbeSqj1EbUe6FzmKg9s'

bot = telebot.TeleBot(token)

#Дата: ДД.ММ.ГГ
today = datetime.date.today().strftime('%d.%m.%y')

# Путь к файлу для хранения пользователей
USERS_FILE_PATH = 'users.json'
MESSAGE_FILE_PATH = 'm.json'

# Настраиваем ведение журнала
logging.basicConfig(
    filename='log.log',
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

def MZ(m):
    try:
        from datetime import datetime
        with open(f'log\\{today}_logs.txt', 'a', encoding='utf-8') as file:
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            user_id = str(m.from_user.id) 
            first_name = m.from_user.first_name
            last_name = m.from_user.last_name if m.from_user.last_name else ""
            username = "@" + m.from_user.username if m.from_user.username else ""
            text = m.text.replace("\n", "\\n")  # Обрабатываем перенос строк
    	    
            log_entry = f"[{timestamp}] [{user_id}] {first_name} {last_name} ({username}) отправил: {text}\n"
            print(log_entry.strip())  # Выводим лог в консоль для удобства мониторинга
            file.write(log_entry)
    except Exception as err:
        from datetime import datetime
        with open(f'errlog\\{today}_error_logs.txt', 'a', encoding='utf-8') as file_error:
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            error = f"{timestamp}, {err}"
            file_error.write(error)
    print("Сохранено message!")


@bot.message_handler(commands=['reg'])
def reg(m):
    user_id = m.from_user.id
    first_name = m.from_user.first_name
    last_name = m.from_user.last_name or ''
    username = m.from_user.username or ''

    # Загружаем существующее состояние базы
    try:
        with open(USERS_FILE_PATH, 'r', encoding='utf-8') as f:
            db = json.load(f)
    except FileNotFoundError:
        db = {"users": []}

    # Поиск пользователя по id
    found = any(u.get('id') == user_id for u in db['users'])

    if found:
        bot.reply_to(m, f'Вы уже зарегистрированы, {first_name}.')
        MZ(m)
    else:
        new_user = {
                "id": user_id,
                "first_name": first_name,
                "last_name": last_name,
                "username": username,
                "Donate" : False,
                "":""
            }
        db['users'].append(new_user)
        
        # Сохраняем изменения
        with open(USERS_FILE_PATH, 'w', encoding='utf-8') as f:
            json.dump(db, f, ensure_ascii=False, indent=4)
            
        bot.reply_to(m, f'{first_name}, ваша регистрация прошла успешно!')
        MZ(m)

# Обработчик команд /start
@bot.message_handler(commands=['start'])
def start(m, res=False):
    #telebot.types.ReplyKeyboardRemove()
    bot.send_dice(m.chat.id, emoji='🎲')
    bot.send_message(m.chat.id, "Привет!")
    button(m)



@bot.callback_query_handler(func=lambda call: call.data == 'menu')
def callback_b(call):
    message = call.message
    chat_id = message.chat.id
    button(message)
    
# Кнопки на клавиатуре
@bot.message_handler(commands=['b'])
@bot.message_handler(func=lambda message: message.text in 'Кнопки')
def button(message):
    message
    chat_id = message.chat.id
    keyboard = telebot.types.ReplyKeyboardMarkup(resize_keyboard=True)
    button0 = telebot.types.KeyboardButton(text="Крутить рулетку.")
    button1 = telebot.types.KeyboardButton(text="Инфа")
    button2 = telebot.types.KeyboardButton(text="Что это за бот?")
    keyboard.add(button0, button1)
    keyboard.add(button2)
    bot.send_message(chat_id,
                     'Меню:',
                     reply_markup=keyboard)



@bot.message_handler(func=lambda message: message.text in 'Инфа')
@bot.message_handler(commands=['myinfo'])
def show_my_info(message):
    user_id = message.from_user.id
    
    # Чтение текущего состояния базы
    try:
        with open(USERS_FILE_PATH, 'r', encoding='utf-8') as f:
            db = json.load(f)
    except FileNotFoundError:
        print("Файл JSON не найден, создаться новый файл JSON при регистрации!")
        db = {"users": []}

    # Поиск пользователя по id
    user_info = next((u for u in db['users'] if u.get('id') == user_id), None)

    if user_info:
        response_text = json.dumps(user_info, ensure_ascii=False, indent=4)
        bot.send_message(message.chat.id, f"""Ваша информация:```json\n{response_text}\nНикому не говорите эту информацию!```""", parse_mode="MarkdownV2")
    else:
        bot.send_message(message.chat.id, "Вы пока не зарегистрированы!")


@bot.message_handler(commands=['roulette'])
@bot.message_handler(func=lambda message: message.text in 'Крутить рулетку.')
def roulette_game(message):
    keyboard = telebot.types.InlineKeyboardMarkup()
    button_save = telebot.types.InlineKeyboardButton(text="Играть!",
                                                     callback_data='roulette_yes')
    button_change = telebot.types.InlineKeyboardButton(text="Обратно в меню",
                                                     callback_data='menu')
    keyboard.add(button_save, button_change)
    bot.send_message(message.chat.id, "Добро пожаловать в рулетку!\nВыберите 'Играть!' чтобы начать.", reply_markup=keyboard)
    

@bot.callback_query_handler(func=lambda call: call.data == 'roulette_yes')
def handle_roulette(call):
    message = call.message
    chat_id = message.chat.id

    result = random.randint(0, 36)  # Случайное число от 0 до 36
        
    answer_text = f"Ваша ставка выигрывает! Выигрышное число: {result}"
    bot.send_message(chat_id, answer_text)

if __name__ == "__main__":
    print('Бот запущен!')
    bot.infinity_polling()