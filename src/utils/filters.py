from telegram.ext import filters
from src.config.settings import ADMIN_IDS

class AdminFilter(filters.BaseFilter):
    def filter(self, message):
        return message.from_user.id in ADMIN_IDS

class UserFilter(filters.BaseFilter):
    def filter(self, message):
        return message.from_user.id not in ADMIN_IDS

admin_filter = AdminFilter()
user_filter = UserFilter()
