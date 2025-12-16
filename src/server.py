from flask import Flask, send_from_directory
import os
import socket
import json

app = Flask(__name__)
DATA_DIR = os.path.abspath("data/users")

def get_html_page(title, content):
    return f"""<!DOCTYPE html>
<html>
<head>
    <title>{title}</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <style>
        * {{ box-sizing: border-box; }}
        body {{ 
            font-family: 'Segoe UI', sans-serif; 
            padding: 20px; 
            background: linear-gradient(135deg, #1a1a2e, #16213e); 
            color: #eee; 
            min-height: 100vh;
            margin: 0;
        }}
        .container {{ max-width: 900px; margin: 0 auto; }}
        h1 {{ color: #00d4ff; text-align: center; }}
        h2 {{ color: #00d4ff; border-bottom: 2px solid rgba(0,212,255,0.3); padding-bottom: 10px; }}
        a {{ color: #00d4ff; }}
        .section {{ 
            background: rgba(255,255,255,0.05); 
            padding: 25px; 
            border-radius: 16px; 
            margin-bottom: 25px; 
        }}
        .stats {{ 
            display: grid; 
            grid-template-columns: repeat(auto-fit, minmax(120px, 1fr)); 
            gap: 15px; 
            margin-bottom: 30px; 
        }}
        .stat {{ 
            background: rgba(102,126,234,0.2); 
            padding: 20px; 
            border-radius: 12px; 
            text-align: center; 
        }}
        .stat-value {{ font-size: 2em; color: #00d4ff; font-weight: bold; }}
        .stat-label {{ font-size: 0.8em; color: #888; }}
        .gestures {{ 
            display: grid; 
            grid-template-columns: repeat(auto-fit, minmax(140px, 1fr)); 
            gap: 15px; 
        }}
        .gesture {{ 
            background: rgba(255,255,255,0.05); 
            border-radius: 10px; 
            overflow: hidden; 
            text-align: center;
        }}
        .gesture img {{ width: 100%; height: 100px; object-fit: cover; background: #333; }}
        .gesture-name {{ 
            padding: 10px; 
            background: linear-gradient(135deg, #667eea, #764ba2); 
            font-weight: bold; 
        }}
        .order {{ 
            background: rgba(255,255,255,0.03); 
            padding: 15px; 
            border-radius: 10px; 
            margin-bottom: 15px; 
        }}
        .order-header {{ 
            display: flex; 
            justify-content: space-between; 
            border-bottom: 1px solid rgba(255,255,255,0.1); 
            padding-bottom: 10px; 
            margin-bottom: 10px; 
        }}
        .order-total {{ color: #00ff88; font-weight: bold; font-size: 1.2em; }}
        .order-item {{ padding: 5px 0; }}
        .gesture-tag {{ 
            display: inline-block; 
            background: #667eea; 
            padding: 3px 10px; 
            border-radius: 15px; 
            font-size: 0.8em; 
            margin: 3px; 
        }}
        .profile-link {{
            display: block;
            background: rgba(255,255,255,0.05);
            padding: 20px;
            margin: 15px 0;
            border-radius: 12px;
            text-decoration: none;
        }}
        .profile-link:hover {{ background: rgba(255,255,255,0.1); }}
    </style>
</head>
<body>
    <div class="container">
        {content}
    </div>
</body>
</html>"""

def list_profiles():
    if not os.path.exists(DATA_DIR):
        return []
    profiles = []
    for user_id in os.listdir(DATA_DIR):
        profile_path = os.path.join(DATA_DIR, user_id, "profile.json")
        if os.path.isfile(profile_path):
            try:
                with open(profile_path, "r") as f:
                    data = json.load(f)
                profiles.append({
                    "id": user_id,
                    "name": data.get("name", "Unknown"),
                    "gestures": data.get("gestures", [])
                })
            except:
                pass
    return profiles

def load_orders(user_id):
    orders_path = os.path.join(DATA_DIR, user_id, "orders.json")
    if os.path.exists(orders_path):
        try:
            with open(orders_path, "r") as f:
                return json.load(f)
        except:
            pass
    return []

@app.route("/")
def index():
    profiles = list_profiles()
    if not profiles:
        content = "<h1>🖐️ Gesture Profiles</h1><p>No profiles found. Run onboarding first.</p>"
    else:
        content = "<h1>🖐️ Gesture Profiles</h1>"
        for p in profiles:
            content += f'''<a href="/profile/{p["id"]}" class="profile-link">
                <strong>{p["name"]}</strong><br>
                <small style="color:#888">{len(p["gestures"])} gestures</small>
            </a>'''
    return get_html_page("Gesture Profiles", content)

@app.route('/profile/<user_id>')
def profile(user_id):
    user_dir = os.path.join(DATA_DIR, user_id)
    if not os.path.exists(user_dir):
        return get_html_page("Not Found", "<h1>User not found</h1><a href='/'>Back</a>")
    
    # Load profile
    try:
        with open(os.path.join(user_dir, "profile.json"), "r") as f:
            profile_data = json.load(f)
    except Exception as e:
        return get_html_page("Error", f"<h1>Error</h1><p>{str(e)}</p>")
    
    name = profile_data.get("name", "Unknown")
    gestures = profile_data.get("gestures", [])
    orders = load_orders(user_id)
    
    # Calculate stats
    total_spent = sum(o.get("total", 0) for o in orders)
    total_gestures_used = sum(len(o.get("gestures_used", [])) for o in orders)
    
    # Build HTML
    content = f'''
    <a href="/">← Back to all profiles</a>
    <h1>👋 Hello, {name}!</h1>
    <p style="text-align:center; color:#888; font-size:0.9em;">{user_id}</p>
    
    <div class="stats">
        <div class="stat">
            <div class="stat-value">{len(gestures)}</div>
            <div class="stat-label">Gestures</div>
        </div>
        <div class="stat">
            <div class="stat-value">{len(orders)}</div>
            <div class="stat-label">Orders</div>
        </div>
        <div class="stat">
            <div class="stat-value">${total_spent:.2f}</div>
            <div class="stat-label">Spent</div>
        </div>
        <div class="stat">
            <div class="stat-value">{total_gestures_used}</div>
            <div class="stat-label">Gestures Used</div>
        </div>
    </div>
    
    <div class="section">
        <h2>🖐️ Recorded Gestures</h2>
        <div class="gestures">
    '''
    
    for g in gestures:
        content += f'''
            <div class="gesture">
                <img src="/image/{user_id}/{g}.jpg" onerror="this.style.background='#333'">
                <div class="gesture-name">{g}</div>
            </div>
        '''
    
    content += '</div></div>'
    
    # Orders section
    content += '<div class="section"><h2>🛒 Order History</h2>'
    
    if orders:
        for order in orders:
            timestamp = order.get("timestamp", "Unknown")
            total = order.get("total", 0)
            items = order.get("items", [])
            gestures_used = order.get("gestures_used", [])
            
            content += f'''
            <div class="order">
                <div class="order-header">
                    <span>{timestamp}</span>
                    <span class="order-total">${total:.2f}</span>
                </div>
            '''
            
            for item in items:
                item_name = item.get("name", "Unknown")
                item_price = item.get("price", 0)
                content += f'<div class="order-item">• {item_name} - ${item_price:.2f}</div>'
            
            if gestures_used:
                content += '<div style="margin-top:10px; padding-top:10px; border-top:1px solid rgba(255,255,255,0.1)"><small>Gestures: </small>'
                for g in gestures_used:
                    gesture_name = g.get("gesture", "?")
                    content += f'<span class="gesture-tag">{gesture_name}</span>'
                content += '</div>'
            
            content += '</div>'
    else:
        content += '<p style="color:#888; text-align:center; padding:20px;">No orders yet. Use the kiosk to place an order!</p>'
    
    content += '</div>'
    
    return get_html_page(f"{name}'s Profile", content)

@app.route('/image/<user_id>/<filename>')
def serve_image(user_id, filename):
    return send_from_directory(os.path.join(DATA_DIR, user_id), filename)

def get_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(('10.255.255.255', 1))
        IP = s.getsockname()[0]
    except:
        IP = '127.0.0.1'
    finally:
        s.close()
    return IP

def run_server():
    ip = get_ip()
    port = 5000
    print(f"\n=== PROFILE SERVER ===")
    print(f"Open: http://{ip}:{port}")
    print(f"Or: http://localhost:{port}")
    app.run(host='0.0.0.0', port=port, debug=False)

if __name__ == "__main__":
    run_server()
