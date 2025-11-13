#!/usr/bin/env python3

import os
import sys

if __name__ == "__main__":
    from src.config.settings import BOT_TOKEN
    
    if BOT_TOKEN == 'YOUR_BOT_TOKEN_HERE':
        print("Ошибка: Не установлен BOT_TOKEN")
        print("Установите переменную окружения BOT_TOKEN или измените src/config/settings.py")
        sys.exit(1)
    
    from src.bot.bot import Bot
    bot = Bot()
    bot.run()
