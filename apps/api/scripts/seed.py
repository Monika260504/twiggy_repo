import json
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from app.database import Base, engine, SessionLocal
from app.models import Restaurant, Dish

def seed():
    Base.metadata.create_all(bind=engine)
    data_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../data"))
    with open(os.path.join(data_dir, "restaurants.json"), "r", encoding="utf-8") as f:
        restaurants = json.load(f)
    with open(os.path.join(data_dir, "dishes.json"), "r", encoding="utf-8") as f:
        dishes = json.load(f)

    db = SessionLocal()
    try:
        for r in restaurants:
            db.merge(Restaurant(
                id=r["id"],
                name=r["name"],
                city=r["city"],
                cuisine=r["cuisine"],
                description=r.get("description", ""),
                lat=r["lat"],
                lng=r["lng"],
                rating=r.get("rating", 4.0),
                open_hours=r.get("open_hours", "10:00-23:00"),
                is_open=bool(r.get("is_open", True)),
                price_band=r.get("price_band", 2),
            ))
        db.commit()

        for d in dishes:
            db.merge(Dish(
                id=d["id"],
                restaurant_id=d["restaurant_id"],
                name=d["name"],
                veg_type=d["veg_type"],
                jain_friendly=bool(d.get("jain_friendly", False)),
                spice_level=d.get("spice_level", 2),
                allergens=d.get("allergens", []),
                price=d["price"],
                prep_minutes=d.get("prep_minutes", 15),
                rating=d.get("rating", 4.0),
            ))
        db.commit()
        print(f"Seeded {len(restaurants)} restaurants and {len(dishes)} dishes successfully.")
    finally:
        db.close()

if __name__ == "__main__":
    seed()
