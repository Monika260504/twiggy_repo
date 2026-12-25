from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import User
from ..auth import get_current_user, hash_password, verify_password, create_access_token
from .. import services

router = APIRouter(prefix="/api", tags=["commerce"])

class SignupRequest(BaseModel):
    email: str
    password: str
    city: str = "Bengaluru"
    address: str = "City Center"
    diet: str = "veg"
    allergens: list[str] = []
    budget: int = 500

class LoginRequest(BaseModel):
    email: str
    password: str

class AddCartRequest(BaseModel):
    dish_id: str
    quantity: int = 1

class PlaceOrderRequest(BaseModel):
    confirmation_id: str

@router.post("/auth/signup")
def signup(body: SignupRequest, db: Session = Depends(get_db)):
    if db.query(User).filter_by(email=body.email).first():
        raise HTTPException(400, "Email already registered")
    lat, lng = services.CITY_CENTERS.get(body.city.lower(), (12.9716, 77.5946))
    user = User(
        email=body.email,
        password_hash=hash_password(body.password),
        city=body.city,
        address=body.address,
        lat=lat,
        lng=lng,
        diet=body.diet.lower(),
        allergens=[a.lower() for a in body.allergens],
        budget=body.budget,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return {"token": create_access_token(user.id), "user_id": user.id}

@router.post("/auth/login")
def login(body: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter_by(email=body.email).first()
    if not user or not user.password_hash or not verify_password(body.password, user.password_hash):
        raise HTTPException(401, "Invalid credentials")
    return {"token": create_access_token(user.id), "user_id": user.id}

@router.get("/restaurants")
def list_restaurants(
    city: str | None = None,
    cuisine: str | None = None,
    min_rating: float = 0.0,
    max_eta: int | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return services.search_restaurants_service(db, user, city, cuisine, min_rating, max_eta)

@router.get("/restaurants/{restaurant_id}/menu")
def get_menu(restaurant_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    try:
        return services.get_menu_service(db, user, restaurant_id)
    except ValueError as e:
        raise HTTPException(404, str(e))

@router.post("/cart/items")
def add_to_cart(body: AddCartRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    try:
        return services.add_to_cart_service(db, user, body.dish_id, body.quantity)
    except ValueError as e:
        raise HTTPException(400, str(e))

@router.get("/cart")
def view_cart(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return services.view_cart_service(db, user)

@router.post("/orders/preview")
def preview_order(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    try:
        return services.preview_order_service(db, user)
    except ValueError as e:
        raise HTTPException(400, str(e))

@router.post("/orders")
def place_order(body: PlaceOrderRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    try:
        return services.place_order_service(db, user, body.confirmation_id)
    except ValueError as e:
        raise HTTPException(400, str(e))

@router.get("/orders/{order_id}")
def track_order(order_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    try:
        return services.track_order_service(db, user, order_id)
    except ValueError as e:
        raise HTTPException(404, str(e))

@router.post("/orders/{order_id}/cancel")
def cancel_order(order_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    try:
        return services.cancel_order_service(db, user, order_id)
    except ValueError as e:
        raise HTTPException(400, str(e))
