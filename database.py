
import sqlite3
import os

# Create the database folder if it doesn't exist
os.makedirs("data", exist_ok=True)

# Connect to our database
def get_connection():
    connection = sqlite3.connect("data/campusbite.db")
    connection.row_factory = sqlite3.Row
    return connection


# Create the food table
def create_table():
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS foods (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            restaurant TEXT NOT NULL,
            price REAL NOT NULL,
            category TEXT NOT NULL,
            rating REAL
        )
    """)

    connection.commit()
    connection.close()

    print("CampusBite database created successfully!")


if __name__ == "__main__":
    create_table()

# Retrieve all food items from the database
def get_all_foods():
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("SELECT * FROM foods")

    foods = cursor.fetchall()

    connection.close()

    return [dict(food) for food in foods]


def filter_foods(budget=None, category=None, search=None, min_rating=None):
    connection = get_connection()
    cursor = connection.cursor()

    query = "SELECT * FROM foods WHERE 1=1"
    values = []

    if budget is not None:
        query += " AND price <= ?"
        values.append(budget)

    if category:
        query += " AND category = ?"
        values.append(category)

    if search:
        query += " AND name LIKE ?"
        values.append(f"%{search}%")

    if min_rating is not None:
        query += " AND rating >= ?"
        values.append(min_rating)

    query += " ORDER BY rating DESC, price ASC"

    cursor.execute(query, values)
    foods = cursor.fetchall()
    connection.close()

    return [dict(food) for food in foods]

def create_auth_tables():
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS auth_tokens (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            token_hash TEXT NOT NULL UNIQUE,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (student_id) REFERENCES students(id)
        )
    """)

    connection.commit()
    connection.close()

    print("Student authentication tables created successfully!")


def create_order_tables():
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS cart_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            food_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL DEFAULT 1,
            UNIQUE(student_id, food_id),
            FOREIGN KEY (student_id) REFERENCES students(id),
            FOREIGN KEY (food_id) REFERENCES foods(id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            total_amount REAL NOT NULL,
            status TEXT DEFAULT 'Placed',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (student_id) REFERENCES students(id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS order_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER NOT NULL,
            food_id INTEGER NOT NULL,
            food_name TEXT NOT NULL,
            restaurant TEXT NOT NULL,
            price REAL NOT NULL,
            quantity INTEGER NOT NULL,
            FOREIGN KEY (order_id) REFERENCES orders(id)
        )
    """)

    connection.commit()
    connection.close()

    print("Cart and order tables created successfully!")

def create_budget_table():
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS student_budgets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL UNIQUE,
            budget_amount REAL NOT NULL,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (student_id) REFERENCES students(id)
        )
    """)

    connection.commit()
    connection.close()

    print("Student budget table created successfully!")

def create_group_tables():
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS order_groups (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            group_code TEXT NOT NULL UNIQUE,
            created_by INTEGER NOT NULL,
            status TEXT DEFAULT 'Open',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (created_by) REFERENCES students(id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS group_members (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            group_id INTEGER NOT NULL,
            student_id INTEGER NOT NULL,
            UNIQUE(group_id, student_id),
            FOREIGN KEY (group_id) REFERENCES order_groups(id),
            FOREIGN KEY (student_id) REFERENCES students(id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS group_order_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            group_id INTEGER NOT NULL,
            student_id INTEGER NOT NULL,
            food_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL DEFAULT 1,
            FOREIGN KEY (group_id) REFERENCES order_groups(id),
            FOREIGN KEY (student_id) REFERENCES students(id),
            FOREIGN KEY (food_id) REFERENCES foods(id)
        )
    """)

    connection.commit()
    connection.close()

    print("Group ordering tables created successfully!")

def create_rewards_table():
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS reward_transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            points INTEGER NOT NULL,
            reason TEXT NOT NULL,
            order_id INTEGER,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (student_id) REFERENCES students(id),
            FOREIGN KEY (order_id) REFERENCES orders(id)
        )
    """)

    connection.commit()
    connection.close()

    print("Campus Rewards table created successfully!")