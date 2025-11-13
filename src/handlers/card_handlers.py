import logging
import os
from telegram import Update, InputFile
from telegram.ext import ContextTypes, ConversationHandler
from src.database.db import Database
from src.models.card import CardBuilder
from src.utils.keyboards import get_main_keyboard, get_card_navigation_keyboard

logger = logging.getLogger(__name__)

class CardHandlers:
    def __init__(self, db: Database):
        self.db = db
        self.user_states = {}
    
    async def start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user = update.effective_user
        self.db.add_user(user.id, user.username, user.first_name, user.last_name)
        
        await update.message.reply_text(
            "Добро пожаловать! Выберите действие:",
            reply_markup=get_main_keyboard(user.id)
        )
    
    async def add_card_start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user_id = update.effective_user.id
        self.user_states[user_id] = CardBuilder().set_user_id(user_id)
        
        await update.message.reply_text("Введите название товара:")
        return "name"
    
    async def add_card_name(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user_id = update.effective_user.id
        name = update.message.text
        
        if user_id in self.user_states:
            self.user_states[user_id].set_name(name)
        
        await update.message.reply_text("Введите описание товара:")
        return "description"
    
    async def add_card_description(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user_id = update.effective_user.id
        description = update.message.text
        
        if user_id in self.user_states:
            self.user_states[user_id].set_description(description)
        
        await update.message.reply_text("Введите цену товара:")
        return "price"
    
    async def add_card_price(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user_id = update.effective_user.id
        try:
            price = float(update.message.text)
            if price <= 0:
                await update.message.reply_text("Цена должна быть больше 0. Попробуйте еще раз:")
                return "price"
        except ValueError:
            await update.message.reply_text("Неверный формат цены. Введите число:")
            return "price"
        
        if user_id in self.user_states:
            self.user_states[user_id].set_price(price)
        
        await update.message.reply_text("Отправьте фото товара (или /skip для пропуска):")
        return "photo"
    
    async def add_card_photo(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user_id = update.effective_user.id
        
        if update.message.photo:
            photo = update.message.photo[-1]
            file = await context.bot.get_file(photo.file_id)
            
            os.makedirs("photos", exist_ok=True)
            photo_path = f"photos/{user_id}_{photo.file_id}.jpg"
            await file.download_to_drive(photo_path)
            
            if user_id in self.user_states:
                self.user_states[user_id].set_photo(photo_path)
        
        await self.finish_card_creation(update, context)
        return ConversationHandler.END
    
    async def skip_photo(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        await self.finish_card_creation(update, context)
        return ConversationHandler.END
    
    async def finish_card_creation(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user_id = update.effective_user.id
        
        if user_id in self.user_states:
            card = self.user_states[user_id].build()
            card_id = self.db.add_card(
                card.user_id, card.name, card.description, card.price, card.photo_path
            )
            
            if card_id:
                await update.message.reply_text(
                    f"Карточка создана и отправлена на модерацию! ID: {card_id}",
                    reply_markup=get_main_keyboard(user_id)
                )
                logger.info(f"Card {card_id} created by user {user_id}")
            else:
                await update.message.reply_text(
                    "Ошибка при создании карточки. Попробуйте еще раз.",
                    reply_markup=get_main_keyboard(user_id)
                )
            
            del self.user_states[user_id]
        else:
            await update.message.reply_text(
                "Сессия истекла. Начните заново.",
                reply_markup=get_main_keyboard(user_id)
            )
    
    async def cancel_card_creation(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user_id = update.effective_user.id
        if user_id in self.user_states:
            del self.user_states[user_id]
        
        await update.message.reply_text(
            "Создание карточки отменено.",
            reply_markup=get_main_keyboard(user_id)
        )
        return ConversationHandler.END

class CardViewHandlers:
    def __init__(self, db: Database):
        self.db = db
        self.user_view_states = {}
    
    async def view_cards_start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user_id = update.effective_user.id
        cards = self.db.get_user_cards(user_id, "approved")
        
        if not cards:
            await update.message.reply_text("У вас нет одобренных карточек.")
            return
        
        self.user_view_states[user_id] = {
            'cards': cards,
            'current_index': 0
        }
        
        await self.show_card(update, context, user_id)
    
    async def show_card(self, update: Update, context: ContextTypes.DEFAULT_TYPE, user_id: int = None):
        if user_id is None:
            user_id = update.effective_user.id
        
        if user_id not in self.user_view_states:
            return
        
        state = self.user_view_states[user_id]
        cards = state['cards']
        current_index = state['current_index']
        
        if current_index >= len(cards):
            return
        
        card = cards[current_index]
        
        text = f"📦 {card['name']}\n\n"
        text += f"📝 {card['description']}\n\n"
        text += f"💰 Цена: {card['price']} руб.\n"
        text += f"📅 Создано: {card['created_at']}"
        
        keyboard = get_card_navigation_keyboard(card['id'], len(cards), current_index)
        
        if card['photo_path'] and os.path.exists(card['photo_path']):
            with open(card['photo_path'], 'rb') as photo:
                await context.bot.send_photo(
                    chat_id=update.effective_chat.id,
                    photo=InputFile(photo),
                    caption=text,
                    reply_markup=keyboard
                )
        else:
            await context.bot.send_message(
                chat_id=update.effective_chat.id,
                text=text,
                reply_markup=keyboard
            )
    
    async def navigate_cards(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        await query.answer()
        
        user_id = query.from_user.id
        data = query.data
        
        if user_id not in self.user_view_states:
            return
        
        state = self.user_view_states[user_id]
        
        if data.startswith("prev_card_"):
            if state['current_index'] > 0:
                state['current_index'] -= 1
        elif data.startswith("next_card_"):
            if state['current_index'] < len(state['cards']) - 1:
                state['current_index'] += 1
        
        await self.show_card(update, context, user_id)
