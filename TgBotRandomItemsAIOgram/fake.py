
import telebot
from datetime import timedelta, datetime
from threading import Timer
import json


# Токен вашего бота
TOKEN = '8135771775:AAHKrr0JENHWAh-onbeSqj1EbUe6FzmKg9s'
bot = telebot.TeleBot(TOKEN)


# Токен вашего Телеграм-бота
ADMIN_ID = 7166862759 # ID администратора, которому отправляются уведомления

FILE_NAME = 'data.json'

def load_users_data():
    try:
        with open(FILE_NAME, 'r') as file:
            return json.load(file)
    except FileNotFoundError:
        return {}

def save_users_data(users_data):
    with open(FILE_NAME, 'w') as file:
        json.dump(users_data, file)

users_data = load_users_data()

def check_user(user_id):
    """Проверяет, прошло ли 24 часа с последнего выигрыша"""
    global users_data
    if str(user_id) in users_data:
        last_win_time_str = users_data[str(user_id)]
        last_win_time = datetime.strptime(last_win_time_str, '%Y-%m-%dT%H:%M:%S.%f')
        time_diff = datetime.now() - last_win_time
        return time_diff >= timedelta(hours=24)
    else:
        return True

@bot.message_handler(commands=['start'])
def start(message):
    chat_id = message.chat.id
    username = f'@{message.from_user.username}' if message.from_user.username else ''
    
    # Проверяем, можно ли играть снова
    if not check_user(chat_id):
        bot.send_message(chat_id, "Подождите ещё немного, прежде чем попробовать выиграть снова.")
        return
    
    keyboard = telebot.types.InlineKeyboardMarkup()
    btn = telebot.types.InlineKeyboardButton(text="Получить приз", callback_data='win')
    keyboard.add(btn)
    
    bot.send_message(chat_id, f"{username}, попробуйте свою удачу! Нажмите кнопку ниже.", reply_markup=keyboard)

@bot.callback_query_handler(func=lambda call: True)
def handle_callback(call):
    chat_id = call.message.chat.id
    data = call.data
    
    if data == 'win':
        if not check_user(chat_id):
            bot.answer_callback_query(call.id, text="Подождите ещё немного!")
            return
        
        # Обновляем время последней победы
        users_data[str(chat_id)] = datetime.now().isoformat()
        save_users_data(users_data)
        
        admin_msg = f'Игрок: {call.message.chat.first_name}\nПодарок: чето тут \n и чето тут'
        keyboard_admin = telebot.types.InlineKeyboardMarkup()
        issued_btn = telebot.types.InlineKeyboardButton("Выдать", callback_data=f'{chat_id}_issued')
        unissued_btn = telebot.types.InlineKeyboardButton("Не выдавать", callback_data=f'{chat_id}_unissued')
        keyboard_admin.row(issued_btn, unissued_btn)
        
        msg = bot.send_message(ADMIN_ID, admin_msg, reply_markup=keyboard_admin)
        
        def delete_buttons():
            try:
                bot.edit_message_reply_markup(msg.chat.id, msg.message_id, reply_markup=None)
            except Exception as e:
                print(f"Ошибка удаления кнопок: {e}")
            
        # Удаляем кнопки спустя некоторое время (например, сутки)
        t = Timer((24 * 60 * 60), delete_buttons)
        t.start()
    
    elif '_issued' in data or '_unissued' in data:
        user_id = int(data.split('_')[0])
        result = 'Ваш подарок выдан!' if '_issued' in data else 'С Вами свяжется администратор @VeCodis!'
        bot.send_message(user_id, result)

if __name__ == '__main__':
    bot.polling(none_stop=True)