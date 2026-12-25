import uuid
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import User
from ..auth import create_access_token
from ..services import CITY_CENTERS

router = APIRouter(prefix="/api/eval", tags=["eval"])

class EvalTokenRequest(BaseModel):
    diet: str = "veg"
    allergens: list[str] = []
    city: str = "Bengaluru"
    budget: int = 500

@router.post("/token")
def create_eval_token(body: EvalTokenRequest, db: Session = Depends(get_db)):
    lat, lng = CITY_CENTERS.get(body.city.lower(), (12.9716, 77.5946))
    user = User(
        email=f"eval-{uuid.uuid4().hex[:10]}@twiggy.local",
        diet=body.diet.lower(),
        allergens=[a.lower() for a in body.allergens],
        city=body.city,
        lat=lat,
        lng=lng,
        budget=body.budget,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    token = create_access_token(user.id)
    return {"token": token, "user_id": user.id}
