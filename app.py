from flask import Flask, render_template, request, jsonify, session
import json
import os
import datetime

app = Flask(__name__)
app.secret_key = 'zonelight-dev-key'

# Product catalog
PRODUCTS = {
    "rs-zone3-bulb": {
        "id": "rs-zone3-bulb",
        "name": "Reptile Systems Zone 3 T5 UVB Bulb",
        "brand": "Reptile Systems",
        "zone": 3,
        "uvb_pct": 12,
        "uvi": 4.1,
        "size": '24"',
        "wattage": 24,
        "price": 36.99,
        "compare_price": 44.99,
        "type": "bulb",
        "lifespan_months": 12,
        "best_for": ["Bearded Dragon", "Blue Tongue Skink", "Water Dragon"],
        "stock": 15,
        "description": "The go-to UVB bulb for Zone 3 desert species. Delivers 4.1 UVI — exactly what bearded dragons need for healthy D3 synthesis and calcium metabolism."
    },
    "rs-zone4-bulb": {
        "id": "rs-zone4-bulb",
        "name": "Reptile Systems Zone 4 T5 UVB Bulb",
        "brand": "Reptile Systems",
        "zone": 4,
        "uvb_pct": 15,
        "uvi": 6.0,
        "size": '24"',
        "wattage": 24,
        "price": 36.99,
        "compare_price": 44.99,
        "type": "bulb",
        "lifespan_months": 12,
        "best_for": ["Uromastyx", "Monitor Lizard", "Agama"],
        "stock": 15,
        "description": "Maximum UVB for extreme desert species. 15% output and 6.0 UVI matches the intense solar exposure of uromastyx and monitor natural habitats."
    },
    "rs-zone3-kit": {
        "id": "rs-zone3-kit",
        "name": "Reptile Systems EcoT5 Kit 12% UVB",
        "brand": "Reptile Systems",
        "zone": 3,
        "uvb_pct": 12,
        "uvi": 4.1,
        "size": '24"',
        "wattage": 24,
        "price": 97.99,
        "compare_price": 119.99,
        "type": "kit",
        "lifespan_months": 12,
        "best_for": ["Bearded Dragon", "Blue Tongue Skink", "Water Dragon"],
        "stock": 15,
        "description": "Complete setup — fixture, reflector, and 12% UVB bulb included. Plug in and go. Everything your Zone 3 reptile needs, zero guesswork."
    },
    "rs-zone4-kit": {
        "id": "rs-zone4-kit",
        "name": "Reptile Systems EcoT5 Kit 15% UVB",
        "brand": "Reptile Systems",
        "zone": 4,
        "uvb_pct": 15,
        "uvi": 6.0,
        "size": '24"',
        "wattage": 24,
        "price": 109.99,
        "compare_price": 129.99,
        "type": "kit",
        "lifespan_months": 12,
        "best_for": ["Uromastyx", "Monitor Lizard", "Agama"],
        "stock": 15,
        "description": "Complete high-intensity setup for extreme desert species. Fixture, reflector, and 15% UVB bulb. Maximum output, ready out of the box."
    }
}

# Buy 3 get 1 free — applies to bulbs only
B3G1_PRODUCTS = ["rs-zone3-bulb", "rs-zone4-bulb"]

# Species → Ferguson Zone mapping
SPECIES_ZONES = {
    "bearded dragon": {"zone": 3, "product": "rs-zone3-24", "tip": "Bearded dragons are Zone 3 open sun baskers. They need 4.0–6.0 UVI at the basking spot — the 12% bulb nails it."},
    "blue tongue skink": {"zone": 3, "product": "rs-zone3-24", "tip": "Blue tongue skinks are Zone 3 animals. The 12% UVB gives them the D3 synthesis they need for long-term health."},
    "water dragon": {"zone": 3, "product": "rs-zone3-24", "tip": "Water dragons are active Zone 3 baskers. The 12% bulb provides appropriate UVI for their needs."},
    "uromastyx": {"zone": 4, "product": "rs-zone4-24", "tip": "Uromastyx are extreme desert sun worshippers — Zone 4 with 15% UVB matches their intense natural environment."},
    "monitor": {"zone": 4, "product": "rs-zone4-24", "tip": "Monitor lizards need high UVB exposure. The 15% Zone 4 bulb delivers the intense UVI they require."},
    "agama": {"zone": 4, "product": "rs-zone4-24", "tip": "Agamas are intense sun baskers. Zone 4 at 15% UVB is the right match for their desert habitat."},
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
    # B3G1 calculation — count total bulbs across both bulb SKUs
    total_bulbs = sum(cart.get(pid, 0) for pid in B3G1_PRODUCTS)
    free_bulbs = total_bulbs // 4  # every 4th bulb is free
    b3g1_discount = round(free_bulbs * 36.99, 2) if free_bulbs > 0 else 0

    for pid, qty in cart.items():
        if pid in PRODUCTS:
            p = PRODUCTS[pid].copy()
            p['qty'] = qty
            p['subtotal'] = round(p['price'] * qty, 2)
            total += p['subtotal']
            items.append(p)

    total_after_discount = round(total - b3g1_discount, 2)
    return render_template('cart.html', items=items, total=round(total, 2),
                           b3g1_discount=b3g1_discount, free_bulbs=free_bulbs,
                           total_after_discount=total_after_discount,
                           cart_count=sum(cart.values()))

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
