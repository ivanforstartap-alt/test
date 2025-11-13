from telegram import InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup, KeyboardButton
from src.config.settings import ADMIN_IDS

def get_main_keyboard(user_id: int):
    keyboard = [
        [KeyboardButton("Добавить карточку"), KeyboardButton("Посмотреть карточки")]
    ]
    
    if user_id in ADMIN_IDS:
        keyboard.append([KeyboardButton("Админ меню")])
    
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)

def get_admin_keyboard():
    keyboard = [
        [KeyboardButton("Модерация"), KeyboardButton("Статистика")],
        [KeyboardButton("Назад")]
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)

def get_card_navigation_keyboard(card_id: int, total_cards: int, current_index: int):
    keyboard = []
    
    if total_cards > 1:
        nav_buttons = []
        if current_index > 0:
            nav_buttons.append(InlineKeyboardButton("«", callback_data=f"prev_card_{card_id}"))
        if current_index < total_cards - 1:
            nav_buttons.append(InlineKeyboardButton("»", callback_data=f"next_card_{card_id}"))
        
        if nav_buttons:
            keyboard.append(nav_buttons)
    
    return InlineKeyboardMarkup(keyboard)

def get_moderation_keyboard(card_id: int):
    keyboard = [
        [
            InlineKeyboardButton("Одобрить", callback_data=f"approve_{card_id}"),
            InlineKeyboardButton("Отклонить", callback_data=f"reject_{card_id}")
        ],
        [InlineKeyboardButton("Изменить", callback_data=f"edit_{card_id}")]
    ]
    return InlineKeyboardMarkup(keyboard)

def get_moderation_navigation_keyboard(card_id: int, total_cards: int, current_index: int):
    keyboard = []
    
    nav_buttons = []
    if current_index > 0:
        nav_buttons.append(InlineKeyboardButton("«", callback_data=f"mod_prev_{card_id}"))
    if current_index < total_cards - 1:
        nav_buttons.append(InlineKeyboardButton("»", callback_data=f"mod_next_{card_id}"))
    
    if nav_buttons:
        keyboard.append(nav_buttons)
    
    keyboard.append([
        InlineKeyboardButton("Одобрить", callback_data=f"approve_{card_id}"),
        InlineKeyboardButton("Отклонить", callback_data=f"reject_{card_id}")
    ])
    keyboard.append([InlineKeyboardButton("Изменить", callback_data=f"edit_{card_id}")])
    
    return InlineKeyboardMarkup(keyboard)

def get_edit_field_keyboard():
    keyboard = [
        [KeyboardButton("Название"), KeyboardButton("Описание")],
        [KeyboardButton("Цена"), KeyboardButton("Фото")],
        [KeyboardButton("Отмена")]
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)
