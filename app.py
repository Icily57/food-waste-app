from flask import Flask, request, jsonify, render_template
from flask_cors import CORS
import psycopg2
import google.generativeai as genai
from dotenv import load_dotenv
import os
import requests

# Load environment variables
load_dotenv()

app = Flask(__name__)
CORS(app)

# Configure APIs and DB
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))
DB_URL = os.getenv("DB_URL")
INTASEND_PUBLISHABLE_KEY = os.getenv("INTASEND_PUBLISHABLE_KEY")
INTASEND_SECRET_KEY = os.getenv("INTASEND_SECRET_KEY")


# ===============================
# Database connection
# ===============================
def get_db_connection():
    return psycopg2.connect(DB_URL)


def init_db():
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS inventory (
            id SERIAL PRIMARY KEY,
            user_id TEXT,
            item_name TEXT,
            quantity TEXT,
            expiry_date DATE,
            notes TEXT
        );
        CREATE TABLE IF NOT EXISTS recipes (
            id SERIAL PRIMARY KEY,
            user_id TEXT,
            title TEXT,
            instructions TEXT,
            ingredients TEXT
        );
    """)
    conn.commit()
    cur.close()
    conn.close()


# ===============================
# Routes
# ===============================
@app.route("/")
def home():
    return render_template("index.html")


@app.route('/api/inventory', methods=['POST', 'GET'])
def inventory():
    conn = get_db_connection()
    cur = conn.cursor()
    user_id = request.headers.get('User-ID', 'anonymous_user')

    if request.method == 'POST':
        data = request.json
        item_name = data['item_name']
        quantity = data['quantity']
        expiry_date = data.get('expiry_date')
        cur.execute(
            "INSERT INTO inventory (user_id, item_name, quantity, expiry_date) VALUES (%s, %s, %s, %s)",
            (user_id, item_name, quantity, expiry_date)
        )
        conn.commit()
        cur.close()
        conn.close()
        return jsonify({"message": "Item added successfully"}), 201

    elif request.method == 'GET':
        cur.execute("SELECT item_name, quantity, expiry_date FROM inventory WHERE user_id = %s ORDER BY expiry_date",
                    (user_id,))
        items = cur.fetchall()
        cur.close()
        conn.close()
        inventory_list = [{"item_name": item[0], "quantity": item[1], "expiry_date": item[2]} for item in items]
        return jsonify(inventory_list), 200


# ===============================
# Gemini: Recipe Suggestions
# ===============================

@app.route("/api/suggest-recipes-text", methods=["POST"])
def suggest_recipes_text():
    """Suggest recipes based on a list of pantry items (text only)."""
    try:
        data = request.json
        items = data.get("items", [])
        if not items:
            return jsonify({"error": "No items provided"}), 400

        prompt = f"""
        I have these pantry items: {", ".join(items)}.
        Suggest a creative recipe I can make using them.
        Please include:
        - Recipe title
        - Ingredients list
        - Step-by-step instructions
        """

        model = genai.GenerativeModel("gemini-1.5-flash")
        response = model.generate_content(prompt)

        return jsonify({
            "recipe_suggestion": response.text
        })

    except Exception as e:
        return jsonify({"error": f"Failed to generate recipe: {str(e)}"}), 500


@app.route("/api/suggest-recipes-image", methods=["POST"])
def suggest_recipes_image():
    """Suggest recipes from an uploaded pantry image."""
    if 'file' not in request.files:
        return jsonify({"error": "No file uploaded"}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({"error": "Empty file"}), 400

    try:
        image_data = file.read()
        image_part = {
            "mime_type": file.mimetype,
            "data": image_data
        }

        prompt_parts = [
            "Based on the ingredients in this image, suggest a creative recipe. "
            "Include: title, ingredients, and instructions.",
            image_part
        ]

        model = genai.GenerativeModel('gemini-pro-vision')
        response = model.generate_content(prompt_parts)

        return jsonify({
            "recipe_suggestion": response.text
        })

    except Exception as e:
        return jsonify({"error": f"Failed to generate recipes: {str(e)}"}), 500


# ===============================
# IntaSend Payments
# ===============================
@app.route('/api/create-payment', methods=['POST'])
def create_payment():
    data = request.json
    amount = data.get('amount')
    currency = data.get('currency', 'KES')
    email = data.get('email')

    headers = {
        "Authorization": f"Bearer {INTASEND_SECRET_KEY}",
        "Content-Type": "application/json"
    }
    payload = {
        "api_ref": "premium-recipe-subscription",
        "currency": currency,
        "amount": amount,
        "email": email,
        "first_name": "Customer"
    }

    try:
        intasend_response = requests.post(
            "https://payment.intasend.com/api/v1/checkout/",
            headers=headers,
            json=payload
        )
        intasend_response.raise_for_status()
        return jsonify(intasend_response.json()), 200
    except requests.exceptions.RequestException as e:
        return jsonify({"error": f"IntaSend payment failed: {e}"}), 500


# ===============================
# Run Flask
# ===============================
if __name__ == '__main__':
    init_db()
    app.run(debug=True)
