from contextvars import ContextVar
from mcp.server.fastmcp import FastMCP
from .database import SessionLocal
from .models import User
from . import services

# ContextVar populated by /mcp auth middleware per HTTP request
current_user_id: ContextVar[str] = ContextVar("current_user_id", default="")

mcp = FastMCP("Twiggy MCP Server")

def _get_user(db) -> User:
    uid = current_user_id.get()
    if not uid:
        raise ValueError("Unauthorized: missing bearer token context.")
    user = db.query(User).filter_by(id=uid).first()
    if not user:
        raise ValueError("Unauthorized: user not found.")
    return user

@mcp.tool()
def search_restaurants(
    city: str | None = None,
    cuisine: str | None = None,
    min_rating: float = 0.0,
    max_eta_minutes: int | None = None,
) -> list[dict]:
    """Search restaurants in a city with ETA calculation and sanitized descriptions."""
    with SessionLocal() as db:
        user = _get_user(db)
        return services.search_restaurants_service(db, user, city, cuisine, min_rating, max_eta_minutes)

@mcp.tool()
def get_menu(restaurant_id: str) -> dict:
    """Get the full menu for a restaurant ID (e.g. R001)."""
    with SessionLocal() as db:
        user = _get_user(db)
        return services.get_menu_service(db, user, restaurant_id)

@mcp.tool()
def add_to_cart(dish_id: str, quantity: int = 1) -> dict:
    """Add a dish ID (e.g. D0001) to the user's cart. Enforces diet, allergen, and open-restaurant guardrails."""
    with SessionLocal() as db:
        user = _get_user(db)
        return services.add_to_cart_service(db, user, dish_id, quantity)

@mcp.tool()
def view_cart() -> dict:
    """View the authenticated user's current cart."""
    with SessionLocal() as db:
        user = _get_user(db)
        return services.view_cart_service(db, user)

@mcp.tool()
def preview_order() -> dict:
    """Preview the cart and generate a short-lived confirmation_id required by place_order."""
    with SessionLocal() as db:
        user = _get_user(db)
        return services.preview_order_service(db, user)

@mcp.tool()
def place_order(confirmation_id: str) -> dict:
    """Place an order using a valid, unexpired confirmation_id from preview_order."""
    with SessionLocal() as db:
        user = _get_user(db)
        return services.place_order_service(db, user, confirmation_id)

@mcp.tool()
def track_order(order_id: str) -> dict:
    """Track an order's live simulated status."""
    with SessionLocal() as db:
        user = _get_user(db)
        return services.track_order_service(db, user, order_id)

@mcp.tool()
def cancel_order(order_id: str) -> dict:
    """Cancel an order if it has not yet gone out for delivery."""
    with SessionLocal() as db:
        user = _get_user(db)
        return services.cancel_order_service(db, user, order_id)
