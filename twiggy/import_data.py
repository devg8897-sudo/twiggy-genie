"""Creates the tables and loads the dataset. Run: python -m twiggy.import_data"""
from .catalog import load
from .db import Base, Dish, Restaurant, Session, engine

Base.metadata.create_all(engine)
restaurants, dishes = load()
with Session.begin() as session:
    if session.query(Dish).count():
        print("Data is already imported")
    else:
        session.add_all(Restaurant(**r) for r in restaurants.values())
        session.flush()  # restaurants must exist before their dishes
        session.add_all(Dish(**d) for d in dishes)
        print(f"Imported {len(restaurants)} restaurants and {len(dishes)} dishes")
