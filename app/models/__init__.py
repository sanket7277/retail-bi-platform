"""
Just re-exporting everything from here so the rest of the app can do
`from app.models import Order, Customer, Product` etc. instead of
digging into individual files.
"""

from app.models.store import Store, Category
from app.models.product import Product
from app.models.customer import Customer, Segment
from app.models.order import Order, OrderItem
from app.models.misc import Inventory, Forecast, Recommendation, User

__all__ = [
    "Store", "Category", "Product", "Customer", "Segment",
    "Order", "OrderItem", "Inventory", "Forecast", "Recommendation", "User",
]
