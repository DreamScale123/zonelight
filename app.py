from flask import Flask, render_template, request, jsonify, session
import json
import os
import datetime

app = Flask(__name__)
app.secret_key = 'zonelight-dev-key'

# Product catalog
PRODUCTS = {
    "rs-zone3-22": {
        "id": "rs-zone3-22",
        "name": "Reptile Systems Zone 3 T5 UVB Bulb",
        "brand": "Reptile Systems",
        "zone": 3,
        "uvb_pct": 12,
        "uvi": 4.1,
        "size": '22"',
        "wattage": 24,
        "price": 24.99,
        "compare_price": 32.99,
        "lifespan_months": 12,
        "best_for": ["Bearded Dragon", "Uromastyx", "Blue Tongue Skink"],
        "stock": 47
    },
    "rs-zone3-34": {
        "id": "rs-zone3-34",
        "name": "Reptile Systems Zone 3 T5 UVB Bulb",
        "brand": "Reptile Systems",
        "zone": 3,
        "uvb_pct": 12,
        "uvi": 4.1,
        "size": '34"',
        "wattage": 39,
        "price": 29.99,
        "compare_price": 38.99,
        "lifespan_months": 12,
        "best_for": ["Bearded Dragon", "Uromastyx", "Blue Tongue Skink"],
        "stock": 23
    },
    "rs-zone2-22": {
        "id": "rs-zone2-22",
        "name": "Reptile Systems Zone 2 T5 UVB Bulb",
        "brand": "Reptile Systems",
        "zone": 2,
        "uvb_pct": 6,
        "uvi": 2.0,
        "size": '22"',
        "wattage": 24,
        "price": 22.99,
        "compare_price": 29.99,
        "lifespan_months": 12,
        "best_for": ["Leopard Gecko", "Corn Snake", "Ball Python"],
        "stock": 31
    },
    "rs-zone1-22": {
        "id": "rs-zone1-22",
        "name": "Reptile Systems Zone 1 T5 UVB Bulb",
        "brand": "Reptile Systems",
        "zone": 1,
        "uvb_pct": 2.4,
        "uvi": 1.0,
        "size": '22"',
        "wattage": 24,
        "price": 19.99,
        "compare_price": 27.99,
        "lifespan_months": 12,
        "best_for": ["Crested Gecko", "Day Gecko", "Chameleon"],
        "stock": 18
    }
}

# Species → Ferguson Zone mapping
SPECIES_ZONES = {
    "bearded dragon": {"zone": 3, "product": "rs-zone3-22", "tip": "Bearded dragons are Zone 3 open sun baskers. They need 4.0–6.0 UVI at the basking spot."},
    "uromastyx": {"zone": 3, "product": "rs-zone3-34", "tip": "Uromastyx are extreme desert baskers — go with the larger 34\" for full enclosure coverage."},
    "blue tongue skink": {"zone": 3, "product": "rs-zone3-22", "tip": "Blue tongue skinks are Zone 3 animals that benefit greatly from quality UVB."},
    "leopard gecko": {"zone": 2, "product": "rs-zone2-22", "tip": "Leopard geckos are crepuscular but benefit from low UVB exposure. Zone 2 is ideal."},
    "crested gecko": {"zone": 1, "product": "rs-zone1-22", "tip": "Crested geckos live in shaded forest environments. Zone 1 provides gentle UVB without overdoing it."},
    "corn snake": {"zone": 2, "product": "rs-zone2-22", "tip": "Corn snakes benefit from low-level UVB. Zone 2 is a safe, enriching choice."},
    "ball python": {"zone": 2, "product": "rs-zone2-22", "tip": "Ball pythons are secretive and don't need high UVB, but Zone 2 supports natural behavior."},
    "chameleon": {"zone": 1, "product": "rs-zone1-22", "tip": "Chameleons need diffused UVB. Zone 1 with proper shade gradients mimics their forest canopy home."},
}

# Simple file-based storage for leads/orders
DATA_FILE = os.path.join(os.path.dirname(__file__), 'data.json')

def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE) as f:
            return json.load(f)
    return {"leads": [], "orders": [], "reminders": []}

def save_data(data):
    with open(DATA_FILE, 'w') as f:
        json.dump(data, f, indent=2)

# ─── ROUTES ───────────────────────────────────────────────

@app.route('/')
def index():
    featured = [PRODUCTS["rs-zone3-22"], PRODUCTS["rs-zone3-34"], PRODUCTS["rs-zone2-22"], PRODUCTS["rs-zone1-22"]]
    cart = session.get('cart', {})
    cart_count = sum(cart.values())
    return render_template('index.html', products=featured, cart_count=cart_count)

@app.route('/product/<product_id>')
def product(product_id):
    p = PRODUCTS.get(product_id)
    if not p:
        return "Product not found", 404
    cart = session.get('cart', {})
    cart_count = sum(cart.values())
    # Related products (same zone, different size)
    related = [v for k, v in PRODUCTS.items() if v['zone'] == p['zone'] and k != product_id]
    return render_template('product.html', p=p, cart_count=cart_count, related=related)

@app.route('/quiz')
def quiz():
    cart = session.get('cart', {})
    cart_count = sum(cart.values())
    return render_template('quiz.html', cart_count=cart_count)

@app.route('/cart')
def cart_page():
    cart = session.get('cart', {})
    items = []
    total = 0
    for pid, qty in cart.items():
        if pid in PRODUCTS:
            p = PRODUCTS[pid].copy()
            p['qty'] = qty
            p['subtotal'] = round(p['price'] * qty, 2)
            total += p['subtotal']
            items.append(p)
    return render_template('cart.html', items=items, total=round(total, 2), cart_count=sum(cart.values()))

# ─── API ENDPOINTS ─────────────────────────────────────────

@app.route('/api/cart/add', methods=['POST'])
def cart_add():
    data = request.json
    pid = data.get('product_id')
    qty = int(data.get('qty', 1))
    if pid not in PRODUCTS:
        return jsonify({"error": "Product not found"}), 404
    cart = session.get('cart', {})
    cart[pid] = cart.get(pid, 0) + qty
    session['cart'] = cart
    return jsonify({"success": True, "cart_count": sum(cart.values()), "message": f"Added {PRODUCTS[pid]['name']} to cart!"})

@app.route('/api/cart/remove', methods=['POST'])
def cart_remove():
    data = request.json
    pid = data.get('product_id')
    cart = session.get('cart', {})
    if pid in cart:
        del cart[pid]
    session['cart'] = cart
    return jsonify({"success": True, "cart_count": sum(cart.values())})

@app.route('/api/cart/count')
def cart_count():
    cart = session.get('cart', {})
    return jsonify({"count": sum(cart.values())})

@app.route('/api/quiz/result', methods=['POST'])
def quiz_result():
    data = request.json
    species = data.get('species', '').lower().strip()
    match = SPECIES_ZONES.get(species)
    if match:
        product = PRODUCTS[match['product']]
        return jsonify({
            "found": True,
            "zone": match['zone'],
            "tip": match['tip'],
            "product": product
        })
    # Fuzzy match
    for key, val in SPECIES_ZONES.items():
        if key in species or species in key:
            product = PRODUCTS[val['product']]
            return jsonify({"found": True, "zone": val['zone'], "tip": val['tip'], "product": product})
    return jsonify({"found": False, "message": "We don't have a preset for that species yet — email us and we'll help you dial it in."})

@app.route('/api/reminder/signup', methods=['POST'])
def reminder_signup():
    data = request.json
    email = data.get('email', '').strip()
    product_id = data.get('product_id')
    name = data.get('name', '')
    if not email or not product_id:
        return jsonify({"error": "Email and product required"}), 400
    db = load_data()
    reminder_date = (datetime.date.today() + datetime.timedelta(days=335)).isoformat()
    entry = {
        "email": email,
        "name": name,
        "product_id": product_id,
        "product_name": PRODUCTS.get(product_id, {}).get('name', ''),
        "signup_date": datetime.date.today().isoformat(),
        "reminder_date": reminder_date,
        "sent": False
    }
    db['reminders'].append(entry)
    save_data(db)
    return jsonify({"success": True, "reminder_date": reminder_date, "message": f"Got it! We'll remind you on {reminder_date} when it's time to replace your bulb."})

@app.route('/api/leads', methods=['POST'])
def capture_lead():
    data = request.json
    db = load_data()
    db['leads'].append({
        "email": data.get('email'),
        "source": data.get('source', 'unknown'),
        "date": datetime.date.today().isoformat()
    })
    save_data(db)
    return jsonify({"success": True})

@app.route('/admin/data')
def admin_data():
    """Quick admin view of all captured data"""
    db = load_data()
    return jsonify(db)

if __name__ == '__main__':
    app.run(debug=True, port=5002)
