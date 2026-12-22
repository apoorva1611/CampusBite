
from database import get_connection


def compare_food_prices(food_name):

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT * FROM foods
        WHERE LOWER(name) = LOWER(?)
        ORDER BY price ASC
    """, (food_name,))

    foods = cursor.fetchall()
    connection.close()

    foods = [dict(food) for food in foods]

    if not foods:
        return None

    cheapest = foods[0]

    return {
        "food_name": food_name,
        "total_options": len(foods),
        "cheapest_restaurant": cheapest["restaurant"],
        "lowest_price": cheapest["price"],
        "options": foods
    }
