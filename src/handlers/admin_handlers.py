import logging
import os
from telegram import Update, InputFile
from telegram.ext import ContextTypes
from src.database.db import Database
from src.utils.keyboards import get_admin_keyboard, get_moderation_navigation_keyboard, get_edit_field_keyboard

logger = logging.getLogger(__name__)

class AdminHandlers:
    def __init__(self, db: Database):
        self.db = db
        self.admin_states = {}
    
    async def admin_menu(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        await update.message.reply_text(
            "Админ меню:",
            reply_markup=get_admin_keyboard()
        )
    
    async def moderation_start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user_id = update.effective_user.id
        cards = self.db.get_all_cards("pending")
        
        if not cards:
            await update.message.reply_text("Нет карточек на модерации.")
            return
        
        self.admin_states[user_id] = {
            'cards': cards,
            'current_index': 0
        }
        
        await self.show_moderation_card(update, context, user_id)
    
    async def show_moderation_card(self, update: Update, context: ContextTypes.DEFAULT_TYPE, user_id: int = None):
        if user_id is None:
            user_id = update.effective_user.id
        
        if user_id not in self.admin_states:
            return
        
        state = self.admin_states[user_id]
        cards = state['cards']
        current_index = state['current_index']
        
        if current_index >= len(cards):
            return
        
        card = cards[current_index]
        
        text = f"🔍 МОДЕРАЦИЯ\n\n"
        text += f"📦 {card['name']}\n\n"
        text += f"📝 {card['description']}\n\n"
        text += f"💰 Цена: {card['price']} руб.\n"
        text += f"👤 Пользователь: {card['user_id']}\n"
        text += f"📅 Создано: {card['created_at']}"
        
        keyboard = get_moderation_navigation_keyboard(card['id'], len(cards), current_index)
        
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
    
    async def navigate_moderation(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        await query.answer()
        
        user_id = query.from_user.id
        data = query.data
        
        if user_id not in self.admin_states:
            return
        
        state = self.admin_states[user_id]
        
        if data.startswith("mod_prev_"):
            if state['current_index'] > 0:
                state['current_index'] -= 1
        elif data.startswith("mod_next_"):
            if state['current_index'] < len(state['cards']) - 1:
                state['current_index'] += 1
        
        await self.show_moderation_card(update, context, user_id)
    
    async def approve_card(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        await query.answer()
        
        card_id = int(query.data.split("_")[1])
        self.db.update_card_status(card_id, "approved")
        
        await query.edit_message_text("Карточка одобрена!")
        logger.info(f"Card {card_id} approved by admin {query.from_user.id}")
    
    async def reject_card(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        await query.answer()
        
        card_id = int(query.data.split("_")[1])
        self.db.update_card_status(card_id, "rejected")
        
        await query.edit_message_text("Карточка отклонена!")
        logger.info(f"Card {card_id} rejected by admin {query.from_user.id}")
    
    async def start_edit_card(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        await query.answer()
        
        card_id = int(query.data.split("_")[1])
        user_id = query.from_user.id
        
        if user_id not in self.admin_states:
            self.admin_states[user_id] = {}
        
        self.admin_states[user_id]['editing_card'] = card_id
        
        await query.edit_message_text(
            "Выберите поле для изменения:",
            reply_markup=get_edit_field_keyboard()
        )
    
    async def edit_card_field(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user_id = update.effective_user.id
        
        if user_id not in self.admin_states or 'editing_card' not in self.admin_states[user_id]:
            await update.message.reply_text("Сессия истекла.")
            return
        
        card_id = self.admin_states[user_id]['editing_card']
        field = update.message.text.lower()
        
        if field == "название":
            self.admin_states[user_id]['editing_field'] = 'name'
            await update.message.reply_text("Введите новое название:")
        elif field == "описание":
            self.admin_states[user_id]['editing_field'] = 'description'
            await update.message.reply_text("Введите новое описание:")
        elif field == "цена":
            self.admin_states[user_id]['editing_field'] = 'price'
            await update.message.reply_text("Введите новую цену:")
        elif field == "фото":
            self.admin_states[user_id]['editing_field'] = 'photo'
            await update.message.reply_text("Отправьте новое фото:")
        elif field == "отмена":
            del self.admin_states[user_id]['editing_card']
            await update.message.reply_text("Редактирование отменено.")
        else:
            await update.message.reply_text("Неверное поле. Попробуйте еще раз.")
    
    async def save_card_edit(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user_id = update.effective_user.id
        
        if user_id not in self.admin_states or 'editing_card' not in self.admin_states[user_id]:
            return
        
        card_id = self.admin_states[user_id]['editing_card']
        field = self.admin_states[user_id].get('editing_field')
        
        if field == 'photo':
            if update.message.photo:
                photo = update.message.photo[-1]
                file = await context.bot.get_file(photo.file_id)
                
                os.makedirs("photos", exist_ok=True)
                photo_path = f"photos/{card_id}_{photo.file_id}.jpg"
                await file.download_to_drive(photo_path)
                
                self.db.update_card_field(card_id, 'photo_path', photo_path)
                await update.message.reply_text("Фото обновлено!")
            else:
                await update.message.reply_text("Отправьте фото.")
                return
        else:
            value = update.message.text
            if field == 'price':
                try:
                    value = float(value)
                except ValueError:
                    await update.message.reply_text("Неверный формат цены.")
                    return
            
            self.db.update_card_field(card_id, field, value)
            await update.message.reply_text(f"Поле {field} обновлено!")
        
        del self.admin_states[user_id]['editing_card']
        if 'editing_field' in self.admin_states[user_id]:
            del self.admin_states[user_id]['editing_field']
    
    async def show_statistics(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        stats = self.db.get_user_stats()
        
        if not stats:
            await update.message.reply_text("Нет данных для статистики.")
            return
        
        text = "📊 СТАТИСТИКА ПОЛЬЗОВАТЕЛЕЙ\n\n"
        
        for stat in stats:
            username = stat['username'] or f"ID{stat['telegram_id']}"
            text += f"👤 {username}\n"
            text += f"   Всего карточек: {stat['total_cards']}\n"
            text += f"   Одобрено: {stat['approved_cards']}\n"
            text += f"   Отклонено: {stat['rejected_cards']}\n\n"
        
        await update.message.reply_text(text)
    
    async def back_to_main(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        from src.utils.keyboards import get_main_keyboard
        await update.message.reply_text(
            "Главное меню:",
            reply_markup=get_main_keyboard(update.effective_user.id)
        )
