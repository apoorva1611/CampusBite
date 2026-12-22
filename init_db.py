
from database import (
    get_connection,
    create_table,
    create_auth_tables,
    create_order_tables,
    create_budget_table,
    create_group_tables,
    create_rewards_table,
)

def initialize_database():
    print("Initializing CampusBite database...")

    # Create all required tables
    create_table()
    create_auth_tables()
    create_order_tables()
    create_budget_table()
    create_group_tables()
    create_rewards_table()

    # Insert sample food only if the food table is empty
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("SELECT COUNT(*) FROM foods")
    food_count = cursor.fetchone()[0]

    if food_count == 0:
        foods = [
            ("Veg Burger", "Campus Cafe", 80, "Veg", 4.2),
            ("Chicken Biryani", "Food Corner", 140, "Non-veg", 4.5),
            ("Masala Dosa", "South Kitchen", 60, "Veg", 4.3),
            ("Paneer Roll", "Campus Cafe", 100, "Veg", 4.1),
            ("Egg Fried Rice", "Food Corner", 110, "Non-veg", 4.0),
            ("Veg Burger", "Food Corner", 95, "Veg", 4.0),
            ("Veg Burger", "South Kitchen", 70, "Veg", 4.4),
            ("Masala Dosa", "Campus Cafe", 75, "Veg", 4.1),
            ("Masala Dosa", "Food Corner", 65, "Veg", 4.2),
            ("Paneer Roll", "South Kitchen", 90, "Veg", 4.3),
        ]

        cursor.executemany("""
            INSERT INTO foods (name, restaurant, price, category, rating)
            VALUES (?, ?, ?, ?, ?)
        """, foods)

        connection.commit()
        print("10 sample food items inserted.")
    else:
        print(f"Food data already exists: {food_count} items.")

    connection.close()
    print("CampusBite database initialization complete!")


if __name__ == "__main__":
    initialize_database()
