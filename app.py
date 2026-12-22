
from flask import Flask, jsonify, request
from database import get_all_foods, filter_foods, get_connection
from recommendations import recommend_foods, chat_recommend, understand_message
from comparison import compare_food_prices
import hashlib
import secrets
import re


app = Flask(__name__)
from init_db import initialize_database
initialize_database()
@app.after_request
def add_cors_headers(response):
    origin = request.headers.get("Origin")

    allowed_origins = [
        "http://127.0.0.1:5500",
        "http://localhost:5500"
        "https://campusbite-frontend-kceq.onrender.com"
    ]

    if origin in allowed_origins:
        response.headers["Access-Control-Allow-Origin"] = origin
        response.headers["Access-Control-Allow-Headers"] = (
            "Content-Type, Authorization"
        )
        response.headers["Access-Control-Allow-Methods"] = (
            "GET, POST, PUT, DELETE, OPTIONS"
        )
        response.headers["Vary"] = "Origin"

    return response

def hash_password(password):
    return hashlib.pbkdf2_hmac(
        "sha256",
        password.encode(),
        b"campusbite_secure_salt",
        260000
    ).hex()


def hash_token(token):
    return hashlib.sha256(token.encode()).hexdigest()


def get_authenticated_student():
    auth_header = request.headers.get("Authorization", "")

    if not auth_header.startswith("Bearer "):
        return None

    token = auth_header.split(" ", 1)[1].strip()

    if not token:
        return None

    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("""
            SELECT students.*
            FROM students
            JOIN auth_tokens
            ON students.id = auth_tokens.student_id
            WHERE auth_tokens.token_hash = ?
        """, (hash_token(token),))

        student = cursor.fetchone()

        return dict(student) if student else None

    finally:
        connection.close()



# Test API
@app.route("/api/health", methods=["GET"])
def health_check():
    return jsonify({
        "success": True,
        "message": "CampusBite backend is running!"
    })


# Get all food items


@app.route("/api/foods", methods=["GET"])
def get_foods():

    try:
        budget = request.args.get("budget", type=float)
        min_rating = request.args.get("min_rating", type=float)

        if request.args.get("budget") is not None:
            if budget is None or budget <= 0:
                return jsonify({
                    "success": False,
                    "message": "Please enter a valid budget greater than zero."
                }), 400

        if request.args.get("min_rating") is not None:
            if min_rating is None or not 0 <= min_rating <= 5:
                return jsonify({
                    "success": False,
                    "message": "Rating must be between 0 and 5."
                }), 400

    except (ValueError, TypeError):
        return jsonify({
            "success": False,
            "message": "Invalid filter values."
        }), 400

    category = request.args.get("category")
    search = request.args.get("search")

    if category and category not in ["Veg", "Non-veg"]:
        return jsonify({
            "success": False,
            "message": "Invalid food category."
        }), 400

    foods = filter_foods(
        budget=budget,
        category=category,
        search=search,
        min_rating=min_rating
    )

    return jsonify({
        "success": True,
        "count": len(foods),
        "foods": foods
    })


@app.route("/api/recommend", methods=["POST"])
def get_recommendations():

    data = request.get_json(silent=True) or {}

    budget = data.get("budget")
    category = data.get("category")
    min_rating = data.get("min_rating")

    try:
        if budget is not None:
            budget = float(budget)

            if budget <= 0:
                return jsonify({
                    "success": False,
                    "message": "Budget must be greater than zero."
                }), 400

    except (ValueError, TypeError):
        return jsonify({
            "success": False,
            "message": "Please enter a valid budget."
        }), 400

    if category and category not in ["Veg", "Non-veg"]:
        return jsonify({
            "success": False,
            "message": "Invalid food category."
        }), 400
    try:
        if min_rating is not None:
            min_rating = float(min_rating)

            if not 0 <= min_rating <= 5:
                return jsonify({
                    "success": False,
                    "message": "Rating must be between 0 and 5."
                }), 400

    except (ValueError, TypeError):
        return jsonify({
            "success": False,
            "message": "Please enter a valid rating."
        }), 400

    foods = recommend_foods(
        budget=budget,
        category=category,
        min_rating=min_rating
    )

    return jsonify({
        "success": True,
        "count": len(foods),
        "recommendations": foods
    })


@app.route("/api/chat-recommend", methods=["POST"])
def chat_recommendations():

    data = request.get_json(silent=True) or {}
    message = data.get("message", "")

    # Check whether message is valid
    if not isinstance(message, str) or not message.strip():
        return jsonify({
            "success": False,
            "message": "Please enter your food preferences."
        }), 400

    # Extract preferences
    budget, category, min_rating = understand_message(message)

    # Validate budget
    if budget is not None and budget <= 0:
        return jsonify({
            "success": False,
            "message": "Budget must be greater than zero."
        }), 400

    # Validate rating
    if min_rating is not None and not 0 <= min_rating <= 5:
        return jsonify({
            "success": False,
            "message": "Rating must be between 0 and 5."
        }), 400

    # Generate recommendations
    result = chat_recommend(message)

    return jsonify(result)


@app.route("/api/compare/<food_name>", methods=["GET"])
def compare_prices(food_name):

    result = compare_food_prices(food_name)

    if result is None:
        return jsonify({
            "success": False,
            "message": "No matching food found."
        }), 404

    return jsonify({
        "success": True,
        "comparison": result
    })

@app.route("/api/register", methods=["POST"])
def register_student():
    data = request.get_json(silent=True) or {}

    name = data.get("name", "").strip()
    email = data.get("email", "").strip().lower()
    password = data.get("password", "")

    if not name or not email or not password:
        return jsonify({
            "success": False,
            "message": "All fields are required."
        }), 400

    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        return jsonify({
            "success": False,
            "message": "Please enter a valid email."
        }), 400

    if len(password) < 8:
        return jsonify({
            "success": False,
            "message": "Password must contain at least 8 characters."
        }), 400

    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("""
            INSERT INTO students (name, email, password_hash)
            VALUES (?, ?, ?)
        """, (name, email, hash_password(password)))

        connection.commit()
        student_id = cursor.lastrowid

        return jsonify({
            "success": True,
            "message": "Registration successful!",
            "student": {
                "id": student_id,
                "name": name,
                "email": email
            }
        }), 201

    except Exception as error:
        if "UNIQUE constraint failed" in str(error):
            return jsonify({
                "success": False,
                "message": "This email is already registered."
            }), 409
        raise

    finally:
        connection.close()

@app.route("/api/login", methods=["POST"])
def login_student():
    data = request.get_json(silent=True) or {}

    email = data.get("email", "").strip().lower()
    password = data.get("password", "")

    if not email or not password:
        return jsonify({
            "success": False,
            "message": "Email and password are required."
        }), 400

    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(
            "SELECT * FROM students WHERE email = ?",
            (email,)
        )

        student = cursor.fetchone()

        if not student or hash_password(password) != student["password_hash"]:
            return jsonify({
                "success": False,
                "message": "Invalid email or password."
            }), 401

        token = secrets.token_urlsafe(32)

        cursor.execute("""
            INSERT INTO auth_tokens (student_id, token_hash)
            VALUES (?, ?)
        """, (student["id"], hash_token(token)))

        connection.commit()

        return jsonify({
            "success": True,
            "message": "Login successful!",
            "token": token,
            "student": {
                "id": student["id"],
                "name": student["name"],
                "email": student["email"]
            }
        }), 200

    finally:
        connection.close()

@app.route("/api/logout", methods=["POST"])
def logout_student():
    student = get_authenticated_student()

    if not student:
        return jsonify({
            "success": False,
            "message": "Please login first."
        }), 401

    auth_header = request.headers.get("Authorization", "")
    token = auth_header.split(" ", 1)[1].strip()

    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("""
            DELETE FROM auth_tokens
            WHERE token_hash = ?
        """, (hash_token(token),))

        connection.commit()

        return jsonify({
            "success": True,
            "message": "Logout successful!"
        })

    finally:
        connection.close()

@app.route("/api/cart/add", methods=["POST"])
def add_to_cart():
    student = get_authenticated_student()

    if not student:
        return jsonify({
            "success": False,
            "message": "Please login first."
        }), 401

    data = request.get_json(silent=True) or {}

    try:
        food_id = int(data.get("food_id"))
        quantity = int(data.get("quantity", 1))

        if food_id <= 0 or quantity <= 0:
            raise ValueError

    except (ValueError, TypeError):
        return jsonify({
            "success": False,
            "message": "Enter a valid food ID and quantity."
        }), 400

    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(
            "SELECT id FROM foods WHERE id = ?",
            (food_id,)
        )

        if not cursor.fetchone():
            return jsonify({
                "success": False,
                "message": "Food item not found."
            }), 404

        cursor.execute("""
            INSERT INTO cart_items (student_id, food_id, quantity)
            VALUES (?, ?, ?)
            ON CONFLICT(student_id, food_id)
            DO UPDATE SET quantity = quantity + excluded.quantity
        """, (student["id"], food_id, quantity))

        connection.commit()

        return jsonify({
            "success": True,
            "message": "Food added to cart successfully!"
        }), 201

    finally:
        connection.close()


@app.route("/api/cart", methods=["GET"])
def view_cart():
    student = get_authenticated_student()

    if not student:
        return jsonify({
            "success": False,
            "message": "Please login first."
        }), 401

    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("""
            SELECT
                cart_items.id AS cart_item_id,
                foods.id AS food_id,
                foods.name,
                foods.restaurant,
                foods.price,
                cart_items.quantity,
                foods.price * cart_items.quantity AS subtotal
            FROM cart_items
            JOIN foods ON cart_items.food_id = foods.id
            WHERE cart_items.student_id = ?
            ORDER BY cart_items.id DESC
        """, (student["id"],))

        items = [dict(item) for item in cursor.fetchall()]

        total = sum(item["subtotal"] for item in items)

        return jsonify({
            "success": True,
            "count": len(items),
            "items": items,
            "total_amount": round(total, 2)
        })

    finally:
        connection.close()


@app.route("/api/cart/<int:item_id>", methods=["PUT"])
def update_cart_item(item_id):
    student = get_authenticated_student()

    if not student:
        return jsonify({
            "success": False,
            "message": "Please login first."
        }), 401

    data = request.get_json(silent=True) or {}

    try:
        quantity = int(data.get("quantity"))

        if quantity <= 0:
            raise ValueError

    except (ValueError, TypeError):
        return jsonify({
            "success": False,
            "message": "Quantity must be greater than zero."
        }), 400

    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("""
            UPDATE cart_items
            SET quantity = ?
            WHERE id = ? AND student_id = ?
        """, (quantity, item_id, student["id"]))

        if cursor.rowcount == 0:
            return jsonify({
                "success": False,
                "message": "Cart item not found."
            }), 404

        connection.commit()

        return jsonify({
            "success": True,
            "message": "Cart quantity updated!"
        })

    finally:
        connection.close()

@app.route("/api/cart/<int:item_id>", methods=["DELETE"])
def remove_cart_item(item_id):
    student = get_authenticated_student()

    if not student:
        return jsonify({
            "success": False,
            "message": "Please login first."
        }), 401

    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("""
            DELETE FROM cart_items
            WHERE id = ? AND student_id = ?
        """, (item_id, student["id"]))

        if cursor.rowcount == 0:
            return jsonify({
                "success": False,
                "message": "Cart item not found."
            }), 404

        connection.commit()

        return jsonify({
            "success": True,
            "message": "Food removed from cart!"
        })

    finally:
        connection.close()



@app.route("/api/orders/place", methods=["POST"])
def place_order():
    student = get_authenticated_student()

    if not student:
        return jsonify({
            "success": False,
            "message": "Please login first."
        }), 401

    connection = get_connection()
    cursor = connection.cursor()

    try:

        cursor.execute("""
            SELECT
                foods.id AS food_id,
                foods.name,
                foods.restaurant,
                foods.price,
                cart_items.quantity
            FROM cart_items
            JOIN foods ON cart_items.food_id = foods.id
            WHERE cart_items.student_id = ?
        """, (student["id"],))

        items = [dict(item) for item in cursor.fetchall()]

        if not items:
            return jsonify({
                "success": False,
                "message": "Your cart is empty."
            }), 400

        total = sum(
            item["price"] * item["quantity"]
            for item in items
        )

        cursor.execute("""
            INSERT INTO orders (student_id, total_amount, status)
            VALUES (?, ?, 'Placed')
        """, (student["id"], total))

        order_id = cursor.lastrowid

        for item in items:
            cursor.execute("""
                INSERT INTO order_items (
                    order_id, food_id, food_name,
                    restaurant, price, quantity
                )
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                order_id,
                item["food_id"],
                item["name"],
                item["restaurant"],
                item["price"],
                item["quantity"]
            ))

        points_earned = int(total // 10)

        if points_earned > 0:
            cursor.execute("""
                INSERT INTO reward_transactions (
                    student_id, points, reason, order_id
                )
                VALUES (?, ?, ?, ?)
            """, (
                student["id"],
                points_earned,
                "Points earned from food order",
                order_id
            ))

        cursor.execute("""
            DELETE FROM cart_items
            WHERE student_id = ?
        """, (student["id"],))

        connection.commit()

        return jsonify({
            "success": True,
            "message": "Order placed successfully!",
            "order": {
                "order_id": order_id,
                "total_amount": round(total, 2),
                "status": "Placed",
                "items": items
            }
        }), 201

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()

@app.route("/api/orders", methods=["GET"])
def order_history():
    student = get_authenticated_student()

    if not student:
        return jsonify({
            "success": False,
            "message": "Please login first."
        }), 401

    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("""
            SELECT *
            FROM orders
            WHERE student_id = ?
            ORDER BY id DESC
        """, (student["id"],))

        orders = [dict(order) for order in cursor.fetchall()]

        for order in orders:
            cursor.execute("""
                SELECT *
                FROM order_items
                WHERE order_id = ?
            """, (order["id"],))

            order["items"] = [
                dict(item) for item in cursor.fetchall()
            ]

        return jsonify({
            "success": True,
            "count": len(orders),
            "orders": orders
        })

    finally:
        connection.close()

@app.route("/api/budget", methods=["POST"])
def set_budget():
    student = get_authenticated_student()

    if not student:
        return jsonify({
            "success": False,
            "message": "Please login first."
        }), 401

    data = request.get_json(silent=True) or {}
    amount = data.get("budget_amount")

    try:
        amount = float(amount)
        if amount <= 0:
            raise ValueError
    except (TypeError, ValueError):
        return jsonify({
            "success": False,
            "message": "Enter a valid budget greater than zero."
        }), 400

    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("""
            INSERT INTO student_budgets (student_id, budget_amount)
            VALUES (?, ?)
            ON CONFLICT(student_id)
            DO UPDATE SET
                budget_amount = excluded.budget_amount,
                updated_at = CURRENT_TIMESTAMP
        """, (student["id"], amount))

        connection.commit()

        return jsonify({
            "success": True,
            "message": "Daily budget saved successfully!",
            "budget_amount": amount
        })

    finally:
        connection.close()

@app.route("/api/budget", methods=["GET"])
def get_budget():
    student = get_authenticated_student()

    if not student:
        return jsonify({
            "success": False,
            "message": "Please login first."
        }), 401

    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("""
            SELECT budget_amount
            FROM student_budgets
            WHERE student_id = ?
        """, (student["id"],))

        budget = cursor.fetchone()

        if not budget:
            return jsonify({
                "success": False,
                "message": "Please set your daily budget first."
            }), 404

        cursor.execute("""
            SELECT COALESCE(SUM(total_amount), 0) AS spent
            FROM orders
            WHERE student_id = ?
            AND date(created_at) = date('now')
        """, (student["id"],))

        spent = cursor.fetchone()["spent"]
        budget_amount = budget["budget_amount"]
        remaining = budget_amount - spent

        return jsonify({
            "success": True,
            "daily_budget": budget_amount,
            "spent_today": round(spent, 2),
            "remaining_budget": round(remaining, 2),
            "budget_exceeded": remaining < 0
        })

    finally:
        connection.close()

@app.route("/api/groups", methods=["POST"])
def create_group():
    student = get_authenticated_student()

    if not student:
        return jsonify({
            "success": False,
            "message": "Please login first."
        }), 401

    connection = get_connection()
    cursor = connection.cursor()

    try:
        group_code = secrets.token_hex(3).upper()

        cursor.execute("""
            INSERT INTO order_groups (group_code, created_by)
            VALUES (?, ?)
        """, (group_code, student["id"]))

        group_id = cursor.lastrowid

        cursor.execute("""
            INSERT INTO group_members (group_id, student_id)
            VALUES (?, ?)
        """, (group_id, student["id"]))

        connection.commit()

        return jsonify({
            "success": True,
            "message": "Group order created successfully!",
            "group": {
                "group_id": group_id,
                "group_code": group_code,
                "created_by": student["name"],
                "status": "Open"
            }
        }), 201

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()

@app.route("/api/groups/join", methods=["POST"])
def join_group():
    student = get_authenticated_student()

    if not student:
        return jsonify({
            "success": False,
            "message": "Please login first."
        }), 401

    data = request.get_json(silent=True) or {}
    group_code = data.get("group_code", "").strip().upper()

    if not group_code:
        return jsonify({
            "success": False,
            "message": "Group code is required."
        }), 400

    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("""
            SELECT * FROM order_groups
            WHERE group_code = ?
        """, (group_code,))

        group = cursor.fetchone()

        if not group:
            return jsonify({
                "success": False,
                "message": "Invalid group code."
            }), 404

        if group["status"] != "Open":
            return jsonify({
                "success": False,
                "message": "This group is no longer open."
            }), 400

        cursor.execute("""
            SELECT id FROM group_members
            WHERE group_id = ? AND student_id = ?
        """, (group["id"], student["id"]))

        if cursor.fetchone():
            return jsonify({
                "success": True,
                "message": "You are already a member of this group."
            })

        cursor.execute("""
            INSERT INTO group_members (group_id, student_id)
            VALUES (?, ?)
        """, (group["id"], student["id"]))

        connection.commit()

        return jsonify({
            "success": True,
            "message": "Joined group successfully!",
            "group_code": group_code
        }), 200

    finally:
        connection.close()

@app.route("/api/groups/<group_code>/items", methods=["POST"])
def add_group_item(group_code):
    student = get_authenticated_student()

    if not student:
        return jsonify({
            "success": False,
            "message": "Please login first."
        }), 401

    data = request.get_json(silent=True) or {}

    food_id = data.get("food_id")
    quantity = data.get("quantity", 1)

    try:
        food_id = int(food_id)
        quantity = int(quantity)

        if food_id <= 0 or quantity <= 0:
            raise ValueError
    except (TypeError, ValueError):
        return jsonify({
            "success": False,
            "message": "Enter a valid food ID and quantity."
        }), 400

    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("""
            SELECT * FROM order_groups
            WHERE group_code = ?
        """, (group_code.upper(),))

        group = cursor.fetchone()

        if not group:
            return jsonify({
                "success": False,
                "message": "Group not found."
            }), 404

        if group["status"] != "Open":
            return jsonify({
                "success": False,
                "message": "This group is closed."
            }), 400

        cursor.execute("""
            SELECT id FROM group_members
            WHERE group_id = ? AND student_id = ?
        """, (group["id"], student["id"]))

        if not cursor.fetchone():
            return jsonify({
                "success": False,
                "message": "Join the group before adding food."
            }), 403

        cursor.execute("""
            SELECT id, name, restaurant, price
            FROM foods
            WHERE id = ?
        """, (food_id,))

        food = cursor.fetchone()

        if not food:
            return jsonify({
                "success": False,
                "message": "Food item not found."
            }), 404

        cursor.execute("""
            SELECT id, quantity
            FROM group_order_items
            WHERE group_id = ?
            AND student_id = ?
            AND food_id = ?
        """, (group["id"], student["id"], food_id))

        existing_item = cursor.fetchone()

        if existing_item:
            cursor.execute("""
                UPDATE group_order_items
                SET quantity = quantity + ?
                WHERE id = ?
            """, (quantity, existing_item["id"]))
        else:
            cursor.execute("""
                INSERT INTO group_order_items (
                    group_id, student_id, food_id, quantity
                )
                VALUES (?, ?, ?, ?)
            """, (group["id"], student["id"], food_id, quantity))

        connection.commit()

        return jsonify({
            "success": True,
            "message": "Food added to group order!",
            "food": {
                "name": food["name"],
                "restaurant": food["restaurant"],
                "price": food["price"],
                "quantity_added": quantity
            }
        }), 201

    finally:
        connection.close()

@app.route("/api/groups/<group_code>", methods=["GET"])
def get_group_summary(group_code):
    student = get_authenticated_student()

    if not student:
        return jsonify({
            "success": False,
            "message": "Please login first."
        }), 401

    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("""
            SELECT *
            FROM order_groups
            WHERE group_code = ?
        """, (group_code.upper(),))

        group = cursor.fetchone()

        if not group:
            return jsonify({
                "success": False,
                "message": "Group not found."
            }), 404

        cursor.execute("""
            SELECT id FROM group_members
            WHERE group_id = ? AND student_id = ?
        """, (group["id"], student["id"]))

        if not cursor.fetchone():
            return jsonify({
                "success": False,
                "message": "You are not a member of this group."
            }), 403

        cursor.execute("""
            SELECT
                students.id AS student_id,
                students.name AS student_name
            FROM group_members
            JOIN students
            ON group_members.student_id = students.id
            WHERE group_members.group_id = ?
        """, (group["id"],))

        members = [
            {
                "student_id": member["student_id"],
                "student_name": member["student_name"],
                "contribution": 0
            }
            for member in cursor.fetchall()
        ]

        cursor.execute("""
            SELECT
                group_order_items.student_id,
                students.name AS student_name,
                foods.name AS food_name,
                foods.restaurant,
                foods.price,
                group_order_items.quantity
            FROM group_order_items
            JOIN students
                ON group_order_items.student_id = students.id
            JOIN foods
                ON group_order_items.food_id = foods.id
            WHERE group_order_items.group_id = ?
        """, (group["id"],))

        items = []
        total_amount = 0

        contributions = {
            member["student_id"]: member
            for member in members
        }

        for item in cursor.fetchall():
            subtotal = item["price"] * item["quantity"]
            total_amount += subtotal

            contributions[item["student_id"]]["contribution"] += subtotal

            items.append({
                "student_name": item["student_name"],
                "food_name": item["food_name"],
                "restaurant": item["restaurant"],
                "price": item["price"],
                "quantity": item["quantity"],
                "subtotal": round(subtotal, 2)
            })

        member_count = len(members)
        equal_share = (
            round(total_amount / member_count, 2)
            if member_count else 0
        )

        return jsonify({
            "success": True,
            "group_code": group["group_code"],
            "status": group["status"],
            "member_count": member_count,
            "members": members,
            "items": items,
            "total_amount": round(total_amount, 2),
            "equal_share_per_member": equal_share
        })

    finally:
        connection.close()

@app.route("/api/groups/<group_code>/place", methods=["POST"])
def place_group_order(group_code):
    student = get_authenticated_student()

    if not student:
        return jsonify({
            "success": False,
            "message": "Please login first."
        }), 401

    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("""
            SELECT *
            FROM order_groups
            WHERE group_code = ?
        """, (group_code.upper(),))

        group = cursor.fetchone()

        if not group:
            return jsonify({
                "success": False,
                "message": "Group not found."
            }), 404

        cursor.execute("""
            SELECT id FROM group_members
            WHERE group_id = ? AND student_id = ?
        """, (group["id"], student["id"]))

        if not cursor.fetchone():
            return jsonify({
                "success": False,
                "message": "You are not a member of this group."
            }), 403

        if group["status"] != "Open":
            return jsonify({
                "success": False,
                "message": "This group order has already been placed."
            }), 400

        cursor.execute("""
            SELECT
                group_order_items.student_id,
                group_order_items.food_id,
                group_order_items.quantity,
                foods.name,
                foods.restaurant,
                foods.price
            FROM group_order_items
            JOIN foods
                ON group_order_items.food_id = foods.id
            WHERE group_order_items.group_id = ?
        """, (group["id"],))

        items = [dict(item) for item in cursor.fetchall()]

        if not items:
            return jsonify({
                "success": False,
                "message": "The group cart is empty."
            }), 400

        # Group items by the student who selected them.
        member_items = {}

        for item in items:
            member_id = item["student_id"]
            member_items.setdefault(member_id, []).append(item)

        placed_orders = []

        # Create one order for each contributing member.
        for member_id, student_items in member_items.items():
            total = sum(
                item["price"] * item["quantity"]
                for item in student_items
            )

            cursor.execute("""
                INSERT INTO orders (
                    student_id, total_amount, status
                )
                VALUES (?, ?, 'Placed')
            """, (member_id, total))

            order_id = cursor.lastrowid

            for item in student_items:
                cursor.execute("""
                    INSERT INTO order_items (
                        order_id, food_id, food_name,
                        restaurant, price, quantity
                    )
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    order_id,
                    item["food_id"],
                    item["name"],
                    item["restaurant"],
                    item["price"],
                    item["quantity"]
                ))

            points = int(total // 10)

            if points > 0:
                cursor.execute("""
                    INSERT INTO reward_transactions (
                        student_id, points, reason, order_id
                    )
                    VALUES (?, ?, ?, ?)
                """, (
                    member_id,
                    points,
                    "Points earned from group food order",
                    order_id
                ))

            placed_orders.append({
                "order_id": order_id,
                "student_id": member_id,
                "total_amount": round(total, 2),
                "status": "Placed"
            })

        # Mark the group as completed.
        cursor.execute("""
            UPDATE order_groups
            SET status = 'Placed'
            WHERE id = ?
        """, (group["id"],))

        # Clear the shared group cart.
        cursor.execute("""
            DELETE FROM group_order_items
            WHERE group_id = ?
        """, (group["id"],))

        connection.commit()

        return jsonify({
            "success": True,
            "message": "Group order placed successfully!",
            "group_code": group["group_code"],
            "orders": placed_orders
        }), 201

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


@app.route("/api/rewards", methods=["GET"])
def get_rewards():
    student = get_authenticated_student()

    if not student:
        return jsonify({
            "success": False,
            "message": "Please login first."
        }), 401

    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("""
            SELECT COALESCE(SUM(points), 0) AS total_points
            FROM reward_transactions
            WHERE student_id = ?
        """, (student["id"],))

        total_points = cursor.fetchone()["total_points"]

        cursor.execute("""
            SELECT
                points,
                reason,
                order_id,
                created_at
            FROM reward_transactions
            WHERE student_id = ?
            ORDER BY id DESC
        """, (student["id"],))

        transactions = [
            dict(transaction)
            for transaction in cursor.fetchall()
        ]

        return jsonify({
            "success": True,
            "student_name": student["name"],
            "total_points": total_points,
            "transactions": transactions
        })

    finally:
        connection.close()

if __name__ == "__main__":
    app.run(debug=True)
