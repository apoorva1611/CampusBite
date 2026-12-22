
from database import filter_foods
import re



def recommend_foods(budget=None, category=None, min_rating=None):
    foods = filter_foods(
        budget=budget,
        category=category,
        min_rating=min_rating
    )

    foods.sort(
        key=lambda food: (
            -(food["rating"] or 0),
            food["price"]
        )
    )

    return foods



def understand_message(message):

    message = message.lower()

    budget = None
    category = None
    min_rating = None

    # Extract budget
    budget_match = re.search(
        r'(?:under|below|within|less than|budget(?:\s+of|\s+is)?|₹)\s*₹?\s*(\d+(?:\.\d+)?)',
        message
    )

    if budget_match:
        budget = float(budget_match.group(1))

    # Identify food preference
    if any(word in message for word in [
        "non-veg", "non veg", "nonvegetarian", "chicken", "egg"
    ]):
        category = "Non-veg"

    elif any(word in message for word in [
        "vegetarian", "veg"
    ]):
        category = "Veg"

    # Extract minimum rating
    rating_match = re.search(
        r'(?:minimum\s+rating|rating|rated)\s*(?:of\s*)?(?:above|over|at least)?\s*[:=]?\s*(\d+(?:\.\d+)?)',
        message
    )

    if rating_match:
        min_rating = float(rating_match.group(1))

    return budget, category, min_rating

def is_food_request(message):
    message = message.lower()

    food_keywords = [
        "food", "eat", "hungry", "restaurant",
        "recommend", "suggest", "find",
        "veg", "vegetarian", "non-veg",
        "nonvegetarian", "chicken",
        "biryani", "burger", "dosa", "paneer",
        "rice", "roll", "egg", "meal",
        "budget", "price", "cheap", "under",
        "rating", "rated"
    ]

    for word in food_keywords:
        pattern = r"\b" + re.escape(word) + r"\b"

        if re.search(pattern, message):
            return True

    return False

def chat_recommend(message):

    message = message.strip().lower()

    # Handle greetings
    if re.fullmatch(r"(hi|hello|hey|hii|good morning|good evening)[!. ]*", message):
        return {
            "success": True,
            "count": 0,
            "fallback_used": False,
            "message": "Hello! Welcome to CampusBite. Tell me what food you are looking for, and I'll help you find affordable options!",
            "understood": {
                "budget": None,
                "category": None,
                "min_rating": None
            },
            "recommendations": []
        }

    # Handle unclear or unrelated messages
    if not is_food_request(message):
        return {
            "success": True,
            "count": 0,
            "fallback_used": False,
            "message": "I can help you discover affordable food! Try asking something like 'Suggest vegetarian food under 100'.",
            "understood": {
                "budget": None,
                "category": None,
                "min_rating": None
            },
            "recommendations": []
        }

    # Extract food preferences
    budget, category, min_rating = understand_message(message)

    foods = recommend_foods(
        budget=budget,
        category=category,
        min_rating=min_rating
    )

    fallback_used = False
    response_message = "Here are your food recommendations!"

    if not foods and min_rating is not None:
        foods = recommend_foods(
            budget=budget,
            category=category,
            min_rating=None
        )

        if foods:
            fallback_used = True
            response_message = (
                f"No food matched your minimum rating of "
                f"{min_rating}. Here are some alternatives "
                f"within your budget and food preference."
            )
        else:
            response_message = (
                "Sorry, no matching food options were found. "
                "Try increasing your budget or changing your preferences."
            )

    elif not foods:
        response_message = (
            "Sorry, no matching food options were found. "
            "Try changing your preferences."
        )

    return {
        "success": True,
        "understood": {
            "budget": budget,
            "category": category,
            "min_rating": min_rating
        },
        "count": len(foods),
        "fallback_used": fallback_used,
        "message": response_message,
        "recommendations": foods
    }