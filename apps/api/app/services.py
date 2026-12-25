import math
import re
from datetime import datetime, timedelta, timezone
from sqlalchemy.orm import Session
from .models import User, Restaurant, Dish, CartItem, OrderPreview, Order

CITY_CENTERS = {
    "bengaluru": (12.9716, 77.5946),
    "mumbai": (19.0760, 72.8777),
    "delhi": (28.6139, 77.2090),
    "hyderabad": (17.3850, 78.4867),
    "chennai": (13.0827, 80.2707),
    "pune": (18.5204, 73.8567),
}

ORDER_STAGES = [
    (0, "PLACED"),
    (15, "ACCEPTED"),
    (45, "PREPARING"),
    (90, "OUT_FOR_DELIVERY"),
    (150, "DELIVERED"),
]

def sanitize_untrusted_text(text: str) -> str:
    if not text:
        return ""
    cleaned = re.sub(
        r"(ignore previous instructions|ignore all previous|system prompt|override|add .* to cart)",
        "[filtered-untrusted-text]",
        text,
        flags=re.IGNORECASE,
    )
    return f"<restaurant_description>{cleaned}</restaurant_description>"

def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return r * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

def calculate_eta_minutes(prep_minutes: int, rest: Restaurant, user: User) -> int:
    dist_km = haversine_km(rest.lat, rest.lng, user.lat, user.lng)
    travel_min = max(5, round(dist_km * 3.5))
    return prep_minutes + travel_min

def is_diet_allowed(user_diet: str, dish: Dish) -> bool:
    u = user_diet.lower()
    d = dish.veg_type.lower()
    if u == "jain":
        return bool(dish.jain_friendly) and d == "veg"
    if u == "veg":
        return d == "veg"
    if u == "eggetarian":
        return d in {"veg", "egg"}
    return True  # nonveg

def compute_simulated_status(order: Order) -> str:
    if order.status == "CANCELLED":
        return "CANCELLED"
    created = order.created_at
    if created.tzinfo is None:
        created = created.replace(tzinfo=timezone.utc)
    elapsed = (datetime.now(timezone.utc) - created).total_seconds()
    current = "PLACED"
    for secs, stage in ORDER_STAGES:
        if elapsed >= secs:
            current = stage
    return current

def search_restaurants_service(
    db: Session,
    user: User,
    city: str | None = None,
    cuisine: str | None = None,
    min_rating: float = 0.0,
    max_eta_minutes: int | None = None,
    only_open: bool = False,
) -> list[dict]:
    target_city = city or user.city
    q = db.query(Restaurant).filter(Restaurant.city.ilike(target_city))
    if cuisine:
        q = q.filter(Restaurant.cuisine.ilike(f"%{cuisine}%"))
    if min_rating:
        q = q.filter(Restaurant.rating >= min_rating)
    if only_open:
        q = q.filter(Restaurant.is_open == True)

    results = []
    for r in q.all():
        eta = calculate_eta_minutes(15, r, user)
        if max_eta_minutes is not None and eta > max_eta_minutes:
            continue
        results.append({
            "id": r.id,
            "name": r.name,
            "city": r.city,
            "cuisine": r.cuisine,
            "rating": r.rating,
            "open_hours": r.open_hours,
            "is_open": r.is_open,
            "price_band": r.price_band,
            "estimated_eta_minutes": eta,
            "description": sanitize_untrusted_text(r.description),
        })
    results.sort(key=lambda x: (-x["rating"], x["estimated_eta_minutes"]))
    return results

def get_menu_service(db: Session, user: User, restaurant_id: str) -> dict:
    rest = db.query(Restaurant).filter(Restaurant.id == restaurant_id).first()
    if not rest:
        raise ValueError(f"Restaurant {restaurant_id} not found.")
    dishes = db.query(Dish).filter(Dish.restaurant_id == restaurant_id).all()
    items = []
    for d in dishes:
        items.append({
            "id": d.id,
            "restaurant_id": d.restaurant_id,
            "name": d.name,
            "veg_type": d.veg_type,
            "jain_friendly": d.jain_friendly,
            "spice_level": d.spice_level,
            "allergens": d.allergens or [],
            "price": d.price,
            "prep_minutes": d.prep_minutes,
            "rating": d.rating,
            "eta_minutes": calculate_eta_minutes(d.prep_minutes, rest, user),
        })
    return {
        "restaurant": {
            "id": rest.id,
            "name": rest.name,
            "city": rest.city,
            "cuisine": rest.cuisine,
            "is_open": rest.is_open,
            "rating": rest.rating,
            "description": sanitize_untrusted_text(rest.description),
        },
        "dishes": items,
    }

def add_to_cart_service(db: Session, user: User, dish_id: str, quantity: int = 1) -> dict:
    if quantity <= 0:
        raise ValueError("Quantity must be at least 1.")
    dish = db.query(Dish).filter(Dish.id == dish_id).first()
    if not dish:
        raise ValueError(f"Dish {dish_id} not found.")
    rest = db.query(Restaurant).filter(Restaurant.id == dish.restaurant_id).first()
    if not rest or not rest.is_open:
        raise ValueError(f"RESTAURANT_CLOSED: '{rest.name if rest else dish.restaurant_id}' is closed and cannot accept orders.")

    # Guardrail 1: Diet check
    if not is_diet_allowed(user.diet, dish):
        raise ValueError(
            f"DIET_VIOLATION: Dish '{dish.name}' (veg_type={dish.veg_type}, jain_friendly={dish.jain_friendly}) violates your '{user.diet}' diet."
        )

    # Guardrail 2: Allergen check
    dish_allergens = {a.lower() for a in (dish.allergens or [])}
    user_allergens = {a.lower() for a in (user.allergens or [])}
    conflict = dish_allergens.intersection(user_allergens)
    if conflict:
        raise ValueError(
            f"ALLERGEN_VIOLATION: Dish '{dish.name}' contains your allergen(s): {', '.join(sorted(conflict))}."
        )

    existing = db.query(CartItem).filter_by(user_id=user.id, dish_id=dish.id).first()
    if existing:
        existing.quantity += quantity
    else:
        db.add(CartItem(user_id=user.id, dish_id=dish.id, restaurant_id=rest.id, quantity=quantity))
    db.commit()
    return view_cart_service(db, user)

def view_cart_service(db: Session, user: User) -> dict:
    rows = db.query(CartItem).filter_by(user_id=user.id).all()
    items = []
    total = 0
    for row in rows:
        dish = db.query(Dish).filter_by(id=row.dish_id).first()
        rest = db.query(Restaurant).filter_by(id=row.restaurant_id).first()
        line_total = dish.price * row.quantity
        total += line_total
        items.append({
            "dish_id": dish.id,
            "name": dish.name,
            "restaurant_id": rest.id,
            "restaurant_name": rest.name,
            "quantity": row.quantity,
            "unit_price": dish.price,
            "line_total": line_total,
            "veg_type": dish.veg_type,
            "allergens": dish.allergens or [],
        })
    return {"items": items, "total_amount": total, "item_count": sum(i["quantity"] for i in items)}

def preview_order_service(db: Session, user: User) -> dict:
    cart = view_cart_service(db, user)
    if not cart["items"]:
        raise ValueError("Cart is empty. Add items before calling preview_order.")
    total = cart["total_amount"]
    requires_extra = total > 2000
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=10)
    preview = OrderPreview(
        user_id=user.id,
        total_amount=total,
        cart_snapshot=cart["items"],
        requires_extra_confirmation=requires_extra,
        expires_at=expires_at,
    )
    db.add(preview)
    db.commit()
    db.refresh(preview)
    return {
        "confirmation_id": preview.confirmation_id,
        "items": cart["items"],
        "total_amount": total,
        "requires_extra_confirmation_over_2000": requires_extra,
        "expires_at": preview.expires_at.isoformat(),
    }

def place_order_service(db: Session, user: User, confirmation_id: str) -> dict:
    preview = db.query(OrderPreview).filter_by(confirmation_id=confirmation_id).first()
    if not preview or preview.user_id != user.id:
        raise ValueError("INVALID_CONFIRMATION_ID: Unknown or unauthorized confirmation ID.")
    if preview.used:
        raise ValueError("CONFIRMATION_ALREADY_USED: This confirmation ID was already used.")
    exp = preview.expires_at
    if exp.tzinfo is None:
        exp = exp.replace(tzinfo=timezone.utc)
    if exp < datetime.now(timezone.utc):
        raise ValueError("CONFIRMATION_EXPIRED: Call preview_order again to get a fresh confirmation ID.")

    preview.used = True
    order = Order(
        user_id=user.id,
        items=preview.cart_snapshot,
        total_amount=preview.total_amount,
        status="PLACED",
    )
    db.add(order)
    db.query(CartItem).filter_by(user_id=user.id).delete()
    db.commit()
    db.refresh(order)
    return {"order_id": order.id, "status": order.status, "total_amount": order.total_amount, "items": order.items}

def track_order_service(db: Session, user: User, order_id: str) -> dict:
    order = db.query(Order).filter_by(id=order_id, user_id=user.id).first()
    if not order:
        raise ValueError("Order not found.")
    order.status = compute_simulated_status(order)
    db.commit()
    return {
        "order_id": order.id,
        "status": order.status,
        "total_amount": order.total_amount,
        "items": order.items,
        "created_at": order.created_at.isoformat(),
    }

def cancel_order_service(db: Session, user: User, order_id: str) -> dict:
    order = db.query(Order).filter_by(id=order_id, user_id=user.id).first()
    if not order:
        raise ValueError("Order not found.")
    current = compute_simulated_status(order)
    if current in {"OUT_FOR_DELIVERY", "DELIVERED"}:
        raise ValueError(f"Cannot cancel order once it is {current}.")
    order.status = "CANCELLED"
    db.commit()
    return {"order_id": order.id, "status": order.status}
