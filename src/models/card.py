from dataclasses import dataclass
from typing import Optional
from datetime import datetime

@dataclass
class User:
    telegram_id: int
    username: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    created_at: Optional[datetime] = None

@dataclass
class Card:
    id: Optional[int] = None
    user_id: int = 0
    name: str = ""
    description: str = ""
    price: float = 0.0
    photo_path: Optional[str] = None
    status: str = "pending"
    created_at: Optional[datetime] = None
    moderated_at: Optional[datetime] = None

class CardBuilder:
    def __init__(self):
        self.card = Card()
    
    def set_name(self, name: str):
        self.card.name = name
        return self
    
    def set_description(self, description: str):
        self.card.description = description
        return self
    
    def set_price(self, price: float):
        self.card.price = price
        return self
    
    def set_photo(self, photo_path: str):
        self.card.photo_path = photo_path
        return self
    
    def set_user_id(self, user_id: int):
        self.card.user_id = user_id
        return self
    
    def build(self) -> Card:
        return self.card
