import logging
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, ConversationHandler, filters
from telegram import Update
from telegram.ext import ContextTypes

from src.config.settings import BOT_TOKEN, ADMIN_IDS
from src.database.db import Database
from src.utils.filters import admin_filter, user_filter
from src.utils.keyboards import get_main_keyboard
from src.handlers.card_handlers import CardHandlers, CardViewHandlers
from src.handlers.admin_handlers import AdminHandlers
from src.utils.logger import setup_logging

logger = setup_logging()

class Bot:
    def __init__(self):
        self.db = Database('bot_database.db')
        self.card_handlers = CardHandlers(self.db)
        self.card_view_handlers = CardViewHandlers(self.db)
        self.admin_handlers = AdminHandlers(self.db)
        
        self.application = Application.builder().token(BOT_TOKEN).build()
        self.setup_handlers()
    
    def setup_handlers(self):
        conv_handler = ConversationHandler(
            entry_points=[MessageHandler(filters.Regex("^Добавить карточку$"), self.card_handlers.add_card_start)],
            states={
                "name": [MessageHandler(filters.TEXT & ~filters.COMMAND, self.card_handlers.add_card_name)],
                "description": [MessageHandler(filters.TEXT & ~filters.COMMAND, self.card_handlers.add_card_description)],
                "price": [MessageHandler(filters.TEXT & ~filters.COMMAND, self.card_handlers.add_card_price)],
                "photo": [
                    MessageHandler(filters.PHOTO, self.card_handlers.add_card_photo),
                    CommandHandler("skip", self.card_handlers.skip_photo)
                ]
            },
            fallbacks=[CommandHandler("cancel", self.card_handlers.cancel_card_creation)]
        )
        
        self.application.add_handler(CommandHandler("start", self.card_handlers.start))
        self.application.add_handler(conv_handler)
        
        self.application.add_handler(MessageHandler(filters.Regex("^Посмотреть карточки$"), self.card_view_handlers.view_cards_start))
        
        self.application.add_handler(CallbackQueryHandler(self.card_view_handlers.navigate_cards, pattern="^(prev_card_|next_card_)"))
        
        self.application.add_handler(MessageHandler(filters.Regex("^Админ меню$") & admin_filter, self.admin_handlers.admin_menu))
        self.application.add_handler(MessageHandler(filters.Regex("^Модерация$") & admin_filter, self.admin_handlers.moderation_start))
        self.application.add_handler(MessageHandler(filters.Regex("^Статистика$") & admin_filter, self.admin_handlers.show_statistics))
        self.application.add_handler(MessageHandler(filters.Regex("^Назад$") & admin_filter, self.admin_handlers.back_to_main))
        
        self.application.add_handler(CallbackQueryHandler(self.admin_handlers.navigate_moderation, pattern="^(mod_prev_|mod_next_)"))
        self.application.add_handler(CallbackQueryHandler(self.admin_handlers.approve_card, pattern="^approve_"))
        self.application.add_handler(CallbackQueryHandler(self.admin_handlers.reject_card, pattern="^reject_"))
        self.application.add_handler(CallbackQueryHandler(self.admin_handlers.start_edit_card, pattern="^edit_"))
        
        self.application.add_handler(MessageHandler(filters.Regex("^(Название|Описание|Цена|Фото|Отмена)$") & admin_filter, self.admin_handlers.edit_card_field))
        self.application.add_handler(MessageHandler((filters.TEXT | filters.PHOTO) & admin_filter, self.admin_handlers.save_card_edit))
        
        self.application.add_error_handler(self.error_handler)
    
    async def error_handler(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        logger.error(f"Update {update} caused error {context.error}")
    
    def run(self):
        logger.info("Starting bot...")
        self.application.run_polling()
