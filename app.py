import base64
import csv
import json
import os
import time
from pathlib import Path
import streamlit as st

from agent import agent
from knowledge_base import BASE_DIR, load_menu
from tools import update_order_status, verify_staff_password

APP_DIR = Path(__file__).resolve().parent

# Load private local .env settings when python-dotenv is installed.
# On hosted Streamlit, add KOLACHI_STAFF_PASSWORD to app Secrets instead.
try:
    from dotenv import load_dotenv
    load_dotenv(APP_DIR / ".env")
except ImportError:
    pass

# Make Streamlit Secrets available to the backend verifier without displaying them.
try:
    configured_staff_secret = st.secrets.get("KOLACHI_STAFF_PASSWORD", "")
    if configured_staff_secret:
        os.environ["KOLACHI_STAFF_PASSWORD"] = str(configured_staff_secret)
except Exception:
    pass

ORDERS_FILE = APP_DIR / "orders.csv"
LOGO_FILE = APP_DIR / "kolachi_logo.png"

ORDER_STATUSES = [
    "Order Confirmed",
    "Preparing Your Food",
    "Ready for Pickup",
    "Handed to Rider",
    "Out for Delivery",
    "Delivered",
]

st.set_page_config(
    page_title="Kolachi Restaurant | Karachi",
    page_icon="🍽️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ---------- Premium black & gold visual system ----------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Cormorant+Garamond:wght@500;600;700&family=Inter:wght@400;500;600;700;800&display=swap');
:root { --gold:#d9a93c; --gold2:#f4d27a; --ink:#080807; --panel:#141310; --muted:#b9b2a4; }
.stApp { background:radial-gradient(ellipse at 72% 0%,#3a2810 0%,#15110a 30%,#080807 72%); color:#f8f3e9; }
header[data-testid="stHeader"] { background:rgba(0,0,0,0); }
.block-container { max-width:1540px; padding-top:1.15rem; padding-bottom:3rem; }
h1,h2,h3 { font-family:'Cormorant Garamond',serif !important; color:#fff4d7 !important; }
p,label,div,span { font-family:Inter,sans-serif; }
.kolachi-nav { display:flex; align-items:center; justify-content:space-between; padding:14px 22px; border:1px solid rgba(217,169,60,.42); border-radius:20px; background:linear-gradient(110deg,rgba(24,20,13,.98),rgba(8,8,7,.96)); box-shadow:0 16px 45px #0009; margin-bottom:14px; }
.kolachi-brand { display:flex; align-items:center; gap:14px; color:#f0c66a; font-family:'Cormorant Garamond',serif; font-size:32px; font-weight:700; letter-spacing:2px; }
.kolachi-brand small { display:block; color:#c8b78e; font:9px Inter,sans-serif; letter-spacing:4px; margin-top:-5px; }
.nav-tagline { color:#b9a77f; font-size:10px; letter-spacing:2px; text-transform:uppercase; text-align:right; }
.hero { border:1px solid rgba(217,169,60,.42); border-radius:24px; overflow:hidden; min-height:390px; background:linear-gradient(90deg,rgba(0,0,0,.94) 0%,rgba(0,0,0,.72) 44%,rgba(0,0,0,.12) 100%),url('https://images.unsplash.com/photo-1567620832903-9fc6debc209f?auto=format&fit=crop&w=1800&q=88') center/cover; padding:58px 48px; box-shadow:0 22px 65px #000b; display:flex; flex-direction:column; justify-content:center; }
.hero-kicker,.section-kicker { color:#e8bd57; text-transform:uppercase; letter-spacing:3.5px; font-size:10px; font-weight:800; }
.hero h1 { font-size:clamp(44px,5.2vw,74px); line-height:.92; margin:14px 0; max-width:580px; }
.hero p { color:#e1d7c5; max-width:450px; font-size:14px; line-height:1.9; }
.gold-pill { display:inline-block; background:linear-gradient(135deg,#f4d27a,#bd8524); color:#171006; padding:12px 22px; border-radius:30px; font-size:12px; font-weight:800; margin-top:12px; }
.dish-card { background:linear-gradient(160deg,#241e13,#100f0d); border:1px solid rgba(217,169,60,.30); border-radius:17px; overflow:hidden; height:100%; box-shadow:0 10px 30px #0005; }
.dish-card img { width:100%; height:155px; object-fit:cover; display:block; }
.dish-card .dish-info { padding:14px; }
.dish-card h4 { color:#fff1d0; font:600 19px 'Cormorant Garamond',serif; margin:0 0 5px; }
.dish-card p { color:#d3bd8b; font-size:12px; margin:0; }
.panel { background:linear-gradient(160deg,#1c1913,#0c0c0b); border:1px solid rgba(217,169,60,.36); border-radius:20px; padding:19px; box-shadow:0 14px 40px #0008; }
.panel-title { color:#f0c76d; font:700 27px 'Cormorant Garamond',serif; margin-bottom:4px; }
.panel-sub { color:#aaa18e; font-size:11px; margin-bottom:14px; }
.menu-card { background:linear-gradient(160deg,#211c13,#11100d); border:1px solid rgba(217,169,60,.28); border-radius:18px; padding:12px; height:100%; box-shadow:0 10px 26px #0005; }
.menu-card-title { color:#fff0cf; font:600 21px 'Cormorant Garamond',serif; margin:8px 0 2px; }
.menu-card-meta { color:#aa9c7e; font-size:10px; letter-spacing:.5px; }
.menu-card-price { color:#f0c76d; font-size:18px; font-weight:800; margin:7px 0; }
div[data-testid="stChatMessage"] { background:#201d16; border:1px solid #514020; border-radius:14px; padding:10px 12px; }
div[data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-assistant"]) { background:#211b10; }
.stTextInput input,.stTextArea textarea,.stSelectbox div[data-baseweb="select"] { background:#11100d !important; color:#f7edda !important; border-color:#6e5727 !important; border-radius:10px !important; }
.stButton button,.stFormSubmitButton button { background:linear-gradient(135deg,#f0cc72,#b98324) !important; color:#171006 !important; border:0 !important; border-radius:30px !important; font-weight:800 !important; min-height:42px; box-shadow:0 5px 16px #0005; transition:transform .15s ease,filter .15s ease; }
.stButton button:hover,.stFormSubmitButton button:hover { filter:brightness(1.12); transform:translateY(-1px); }
.stTabs [data-baseweb="tab-list"] { gap:8px; background:#0e0d0b; border:1px solid #4d3b1a; border-radius:12px; padding:6px; }
.stTabs [data-baseweb="tab"] { color:#d8c9a8; }
.stTabs [aria-selected="true"] { background:#4b3715 !important; color:#ffe2a0 !important; border-radius:9px; }
div[data-testid="stMetric"] { background:#1b1811; border:1px solid #58451f; padding:12px; border-radius:12px; }
div[data-testid="stVerticalBlockBorderWrapper"] { border-color:rgba(217,169,60,.25) !important; }
hr { border-color:#473719 !important; }
.small-note { color:#968d7c; font-size:10px; }
.status-step { border-left:2px solid #806126; padding:4px 0 12px 14px; margin-left:6px; color:#b9b09d; font-size:12px; }
.status-step.done { border-left-color:#e2b64f; color:#f6d98f; }
@media(max-width:900px){ .hero{padding:32px 23px;min-height:330px;} .kolachi-brand{font-size:25px;} .nav-tagline{display:none;} }
</style>
""", unsafe_allow_html=True)

def read_orders():
    if not ORDERS_FILE.exists():
        return []
    with ORDERS_FILE.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

def write_orders(rows):
    if not rows:
        return
    fields = list(rows[0].keys())
    with ORDERS_FILE.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

def find_order(order_id):
    wanted = order_id.strip().upper()
    if not wanted:
        return None
    for row in read_orders():
        if row.get("order_id", "").strip().upper() == wanted:
            row["status"] = row.get("status") or "Order Confirmed"
            if row["status"].lower() == "confirmed":
                row["status"] = "Order Confirmed"
            return row
    return None

def format_rupees(value):
    try:
        return f"Rs. {float(value):,.0f}"
    except (TypeError, ValueError):
        return f"Rs. {value}"


def add_menu_item_to_cart(code, qty_key):
    """Update cart in a Streamlit callback before the next script rerun."""
    cart = dict(st.session_state.get("menu_cart", {}))
    quantity = int(st.session_state.get(qty_key, 1) or 1)
    cart[code] = int(cart.get(code, 0)) + quantity
    st.session_state.menu_cart = cart
    st.session_state.cart_chat_active = False
    st.session_state.last_added_item = code


def remove_menu_item_from_cart(code):
    cart = dict(st.session_state.get("menu_cart", {}))
    cart.pop(code, None)
    st.session_state.menu_cart = cart
    st.session_state.cart_chat_active = False

def parse_items(row):
    raw = row.get("items", "")
    try:
        data = json.loads(raw)
        if isinstance(data, list):
            return data
        if isinstance(data, dict):
            return [{"item": k, "quantity": v} for k, v in data.items()]
    except Exception:
        pass
    return []

# ---------- Header and working navigation ----------
if "active_page" not in st.session_state:
    st.session_state.active_page = "HOME"

logo_html = ""
if LOGO_FILE.exists():
    import base64
    encoded = base64.b64encode(LOGO_FILE.read_bytes()).decode("utf-8")
    logo_html = f'<img src="data:image/png;base64,{encoded}" style="width:62px;height:62px;object-fit:contain;border-radius:50%;"/>'
else:
    logo_html = '<div style="font-size:38px">♨</div>'

st.markdown(f"""
<div class="kolachi-nav">
  <div class="kolachi-brand">{logo_html}<div>KOLACHI<small>RESTAURANT &amp; GRILL</small></div></div>
  <div class="nav-tagline">Authentic flavours<br><span style="color:#f0c76d">A Karachi dining experience</span></div>
</div>
""", unsafe_allow_html=True)

nav_cols = st.columns([1, 1, 1.25, 1, 1.15, 1, 1.25])
nav_items = [("HOME", "HOME"), ("MENU", "MENU"), ("RESERVATIONS", "RESERVATIONS"),
             ("ORDERS", "ORDERS"), ("COMPLAINTS", "COMPLAINTS"), ("ABOUT US", "ABOUT US"),
             ("ORDER NOW", "ORDERS")]
for col, (label, page) in zip(nav_cols, nav_items):
    with col:
        if st.button(label, key=f"nav_{label.lower().replace(' ', '_')}", use_container_width=True):
            st.session_state.active_page = page
            st.rerun()

# ---------- Main layout ----------
main_col, chat_col = st.columns([1.85, 1], gap="large")

if "menu_cart" not in st.session_state:
    st.session_state.menu_cart = {}
elif not isinstance(st.session_state.menu_cart, dict):
    st.session_state.menu_cart = {}
if "cart_chat_active" not in st.session_state:
    st.session_state.cart_chat_active = False

with main_col:
    try:
        menu = load_menu()
    except Exception:
        menu = []

    if st.session_state.active_page == "HOME":
        st.markdown("""
        <div class="hero">
          <div class="hero-kicker">Authentic flavours • Karachi</div>
          <h1>Welcome to<br/>Kolachi Restaurant</h1>
          <p>Delicious food, great ambiance and unforgettable experiences. Discover our signature dishes and let every meal become a celebration.</p>
        </div>
        """, unsafe_allow_html=True)
        if st.button("EXPLORE OUR MENU  →", key="hero_explore_menu"):
            st.session_state.active_page = "MENU"
            st.rerun()

        st.write("")
        a, b, c, d = st.columns(4)
        for col, icon, title, sub in [
            (a,"✦","Fresh & Tasty","Quality ingredients"),
            (b,"★","Top Rated","Guest favourites"),
            (c,"➤","Fast Delivery","Across Karachi"),
            (d,"♧","Easy Booking","Table reservations"),
        ]:
            with col:
                st.markdown(f'<div style="text-align:center;padding:12px 4px;color:#e7bd5c;font-size:20px">{icon}<div style="font-size:11px;color:#f6e9cb;font-weight:700">{title}</div><div style="font-size:9px;color:#9e9584">{sub}</div></div>', unsafe_allow_html=True)

        st.markdown('<div class="section-kicker">Curated for you</div><h2 style="margin:0 0 12px">Signature favourites</h2>', unsafe_allow_html=True)
        # Use each featured dish's own local photo, matching the menu item code.
        featured_photo_files = {
            "K001": "hot_sour_white.png",
            "K002": "creamy_mushroom_chicken_soup.png",
            "K003": "chicken_corn_soup.png",
            "K004": "caesar_salad.png",
            "K005": "caesar_chicken.png",
        }
        if menu:
            chosen = menu[:4]
            dish_cols = st.columns(4, gap="small")
            for i, item in enumerate(chosen):
                name = item.get("item", "Signature Dish")
                price = item.get("price_pkr", item.get("price", ""))
                code = str(item.get("code", "")).strip().upper()
                image_data = ""
                for ext in (".jpg", ".png", ".jpeg", ".webp"):
                    local_image = BASE_DIR / "menu_images" / f"{code}{ext}"
                    if local_image.is_file():
                        import mimetypes
                        mime = mimetypes.guess_type(local_image.name)[0] or "image/png"
                        image_data = "data:" + mime + ";base64," + base64.b64encode(local_image.read_bytes()).decode("ascii")
                        break
                if not image_data and code in featured_photo_files:
                    local_image = BASE_DIR / "menu_images" / featured_photo_files[code]
                    if local_image.is_file():
                        image_data = "data:image/png;base64," + base64.b64encode(local_image.read_bytes()).decode("ascii")
                with dish_cols[i]:
                    if image_data:
                        st.markdown(f'<div class="dish-card"><img src="{image_data}"/><div class="dish-info"><h4>{name}</h4><p>{format_rupees(price)}</p></div></div>', unsafe_allow_html=True)
                    else:
                        st.warning(f"Photo missing: {name}")
        else:
            st.caption("Menu data could not be loaded. Check that menu.csv is in the project folder.")

        st.write("")
    active_page = st.session_state.active_page

    if active_page == "HOME":
        st.markdown('<div class="panel-title">Welcome to Kolachi</div><div class="panel-sub">Choose a section from the navigation above, or chat with our assistant.</div>', unsafe_allow_html=True)
        st.info("Use MENU to browse dishes, RESERVATIONS to book a table, and ORDERS to track an online order.")

    elif active_page == "MENU":
        st.markdown('<div class="panel-title">Explore the Menu</div><div class="panel-sub">Search dishes and browse available categories.</div>', unsafe_allow_html=True)
        # Keep the cart visible at the top so customers always know what they selected.
        if st.session_state.menu_cart:
            cart_lookup = {str(x.get("code", "")): x for x in menu}
            cart_qty = sum(st.session_state.menu_cart.values())
            cart_total = sum(int(cart_lookup[c].get("price_pkr", 0)) * q for c, q in st.session_state.menu_cart.items() if c in cart_lookup)
            st.info(f"🛒 Your cart: {cart_qty} item(s) • Subtotal {format_rupees(cart_total)}. Your selections are saved while you browse.")
            top_a, top_b = st.columns([2, 1])
            with top_a:
                if st.button("Review Cart & Continue to AI Assistant", key="review_cart_top", use_container_width=True):
                    st.session_state.cart_chat_active = True
                    st.session_state.pending_chat_prompt = "Please review my selected cart and help me complete the order."
                    st.rerun()
            with top_b:
                if st.button("Clear Cart", key="clear_cart_top", use_container_width=True):
                    st.session_state.menu_cart = {}
                    st.session_state.cart_chat_active = False
                    st.rerun()
        search = st.text_input("Search dishes", placeholder="Try biryani, karahi, pasta...", key="menu_search_input")
        categories = sorted({str(x.get("category", "Other")) for x in menu})
        selected_category = st.selectbox("Category", ["All categories"] + categories, key="menu_category_select")
        filtered = menu
        if search:
            filtered = [x for x in filtered if search.lower() in str(x.get("item", "")).lower() or search.lower() in str(x.get("code", "")).lower()]
        if selected_category != "All categories":
            filtered = [x for x in filtered if str(x.get("category", "")) == selected_category]
        # Every menu row is rendered as a visual card with a food photo.
        # Photos are selected by dish keywords/category; the menu name and price
        # always come from the local menu.csv file.
        # Deterministic photo matching: choose by dish name/category, never by
        # the item's position in the filtered list. Size variants share a dish photo.
        PHOTO = {
            "soup": "https://images.unsplash.com/photo-1547592180-85f173990554?auto=format&fit=crop&w=520&q=85",
            "salad": "https://images.unsplash.com/photo-1512621776951-a57141f2eefd?auto=format&fit=crop&w=520&q=85",
            "raita": "https://images.unsplash.com/photo-1574484284002-952d92456975?auto=format&fit=crop&w=520&q=85",
            "burger": "https://images.unsplash.com/photo-1568901346375-23c9450c58cd?auto=format&fit=crop&w=520&q=85",
            "sandwich": "https://images.unsplash.com/photo-1528735602780-2552fd46c7af?auto=format&fit=crop&w=520&q=85",
            "pasta": "https://images.unsplash.com/photo-1473093295043-cdd812d0e601?auto=format&fit=crop&w=520&q=85",
            "steak": "https://images.unsplash.com/photo-1546833999-b9f581a1996d?auto=format&fit=crop&w=520&q=85",
            "rice": "https://images.unsplash.com/photo-1512058564366-18510be2db19?auto=format&fit=crop&w=520&q=85",
            "chowmein": "https://images.unsplash.com/photo-1585032226651-759b368d7246?auto=format&fit=crop&w=520&q=85",
            "manchurian": "https://images.unsplash.com/photo-1603894584373-5ac82b2ae398?auto=format&fit=crop&w=520&q=85",
            "seafood": "https://images.unsplash.com/photo-1559737558-2f5a35f4523b?auto=format&fit=crop&w=520&q=85",
            "sajji": "https://images.unsplash.com/photo-1532550907401-a500c9a57435?auto=format&fit=crop&w=520&q=85",
            "handi": "https://images.unsplash.com/photo-1603894584373-5ac82b2ae398?auto=format&fit=crop&w=520&q=85",
            "katakat": "https://images.unsplash.com/photo-1604908176997-125f25cc6f3d?auto=format&fit=crop&w=520&q=85",
            "karahi_chicken": "https://images.unsplash.com/photo-1585937421612-70a008356fbe?auto=format&fit=crop&w=520&q=85",
            "karahi_mutton": "https://images.unsplash.com/photo-1603894584373-5ac82b2ae398?auto=format&fit=crop&w=520&q=85",
            "bbq_chicken": "https://images.unsplash.com/photo-1544025162-d76694265947?auto=format&fit=crop&w=520&q=85",
            "bbq_mutton": "https://images.unsplash.com/photo-1529193591184-b1d58069ecdd?auto=format&fit=crop&w=520&q=85",
            "naan": "https://images.unsplash.com/photo-1601050690597-df0568f70950?auto=format&fit=crop&w=520&q=85",
            "tea": "https://images.unsplash.com/photo-1571934811356-5cc061b6821f?auto=format&fit=crop&w=520&q=85",
            "drink": "https://images.unsplash.com/photo-1544145945-f90425340c7e?auto=format&fit=crop&w=520&q=85",
        }

        @st.cache_data(show_spinner=False)
        def menu_photo(item):
            local_photos = {'K086': 'blue_colada.png', 'K039': 'makhni_handi.png', 'K043': 'dal_makni.png', 'K002': 'creamy_mushroom_chicken_soup.png', 'K042': 'palak_paneer.png', 'K005': 'caesar_chicken.png', 'K004': 'caesar_salad.png', 'K041': 'hunzai_handi.png', 'K040': 'prawn_handi.png', 'K046': 'brain_masala.png', 'K045': 'katakat.png', 'K003': 'chicken_corn_soup.png', 'K001': 'hot_sour_white.png', 'K044': 'vegetable_handi.png', 'K087': 'white_colada.png', 'K006': 'greek_salad.png', 'K007': 'fresh_green_salad.png'}
            code = str(item.get("code", "")).strip().upper()
            if len(code) == 4 and code[0] == "K" and code[1:].isdigit():
                for ext in (".jpg", ".png", ".jpeg", ".webp"):
                    photo = BASE_DIR / "menu_images" / f"{code}{ext}"
                    if photo.is_file():
                        mime = {".jpg": "jpeg", ".jpeg": "jpeg", ".png": "png", ".webp": "webp"}[ext]
                        return f"data:image/{mime};base64," + base64.b64encode(photo.read_bytes()).decode("ascii")
            filename = local_photos.get(str(item.get("code", "")))
            if filename:
                photo = BASE_DIR / "menu_images" / filename
                if photo.is_file():
                    return "data:image/png;base64," + base64.b64encode(photo.read_bytes()).decode("ascii")
            name = str(item.get("item", "")).lower()
            category = str(item.get("category", "")).lower()

            # Specific names first so "chicken soup" still gets a soup photo.
            if "soup" in name:
                return PHOTO["soup"]
            if "salad" in name:
                return PHOTO["salad"]
            if "raita" in name:
                return PHOTO["raita"]
            if "burger" in name:
                return PHOTO["burger"]
            if "sandwich" in name or "club" in name:
                return PHOTO["sandwich"]
            if "pasta" in name or "alfredo" in name or "bolognese" in name:
                return PHOTO["pasta"]
            if "steak" in name:
                return PHOTO["steak"]
            if "chowmein" in name or "chow mein" in name:
                return PHOTO["chowmein"]
            if "manchurian" in name:
                return PHOTO["manchurian"]
            if any(word in name for word in ["snapper", "fish", "prawn", "phamplet"]):
                return PHOTO["seafood"]
            if "sajji" in name or "chargha" in name or "tandoori chicken" in name:
                return PHOTO["sajji"]
            if "katakat" in name or "brain masala" in name:
                return PHOTO["katakat"]
            if "karahi" in name:
                return PHOTO["karahi_mutton"] if "mutton" in name else PHOTO["karahi_chicken"]
            if "handi" in name or "makhni" in name or "paneer" in name or "dall" in name:
                return PHOTO["handi"]
            if any(word in name for word in ["boti", "kabab", "kebab", "tikka", "chanp", "ribs", "shashlik", "platter"]):
                return PHOTO["bbq_mutton"] if any(word in name for word in ["mutton", "beef", "ribs", "chanp"]) else PHOTO["bbq_chicken"]
            if "naan" in name or "paratha" in name or "chapati" in name:
                return PHOTO["naan"]
            if "tea" in name or "chai" in name:
                return PHOTO["tea"]
            if any(word in name for word in ["drink", "cola", "water", "red bull"]):
                return PHOTO["drink"]
            if any(word in name for word in ["rice", "pullao", "pulao", "biryani"]):
                return PHOTO["rice"]

            # Category-specific fallbacks, so a soup can never show a chicken BBQ photo.
            if "soup" in category:
                return PHOTO["soup"]
            if "salad" in category:
                return PHOTO["salad"]
            if "burger" in category or "italian" in category:
                return PHOTO["pasta"]
            if "steak" in category:
                return PHOTO["steak"]
            if "oriental" in category or "rice" in category:
                return PHOTO["rice"]
            if "seafood" in category:
                return PHOTO["seafood"]
            if "handi" in category:
                return PHOTO["handi"]
            if "katakat" in category:
                return PHOTO["katakat"]
            if "karahi" in category:
                return PHOTO["karahi_chicken"]
            if "bbq" in category:
                return PHOTO["bbq_chicken"]
            if "tandoor" in category:
                return PHOTO["naan"]
            if "drink" in category:
                return PHOTO["drink"]
            return PHOTO["rice"]
        
        filtered = filtered[:12]
        if filtered:
            st.caption(f"Showing {len(filtered)} menu item(s). Choose a dish and add it to your cart.")
            menu_grid = st.columns(2, gap="medium")
            for item_index, item in enumerate(filtered):
                item_name = str(item.get("item", "Menu Item"))
                item_category = str(item.get("category", "Kolachi Special"))
                item_code = str(item.get("code", ""))
                item_price = item.get("price_pkr", item.get("price", ""))
                with menu_grid[item_index % 2]:
                    with st.container(border=True):
                        st.image(menu_photo(item), use_container_width=True)
                        st.markdown(
                            f'<div class="menu-card-title">{item_name}</div>'
                            f'<div class="menu-card-meta">{item_category} &nbsp; • &nbsp; {item_code}</div>'
                            f'<div class="menu-card-price">{format_rupees(item_price)}</div>',
                            unsafe_allow_html=True
                        )
                        qty = st.number_input(
                            "Quantity", min_value=1, max_value=10, value=1, step=1,
                            key=f"qty_{item_code}"
                        )
                        if st.button(
                            "＋ Add to Cart",
                            key=f"add_{item_code}",
                            use_container_width=True,
                        ):
                            cart = dict(st.session_state.get("menu_cart", {}))
                            clean_code = str(item_code).strip().upper()
                            selected_qty = int(st.session_state.get(f"qty_{item_code}", qty) or 1)
                            if not clean_code:
                                st.error("This menu item has no item code, so it cannot be added.")
                            else:
                                cart[clean_code] = int(cart.get(clean_code, 0)) + selected_qty
                                st.session_state.menu_cart = cart
                                st.session_state.cart_chat_active = False
                                st.session_state.last_added_item = clean_code
                                st.success(f"Added {item_name} × {selected_qty} to cart.")
                                st.rerun()
                        if st.session_state.get("last_added_item") == str(item_code).strip().upper():
                            st.caption("✓ Added to your cart")
        else:
            st.info("No menu items matched your search.")

        cart = st.session_state.menu_cart
        if cart:
            st.markdown("### Your Cart")
            menu_by_code = {
                str(x.get("code", x.get("item_code", ""))): x
                for x in menu
                if x.get("code", x.get("item_code"))
            }
            subtotal = 0
            for code, quantity in list(cart.items()):
                dish = menu_by_code.get(code)
                if not dish:
                    continue
                price = int(float(dish.get("price_pkr", dish.get("price", 0)) or 0))
                subtotal += price * quantity
                c1, c2 = st.columns([3, 1])
                with c1:
                    st.write(f"{dish.get('item', dish.get('name', code))} × {quantity} — {format_rupees(price * quantity)}")
                with c2:
                    if st.button(
                        "Remove",
                        key=f"remove_{code}",
                        on_click=remove_menu_item_from_cart,
                        args=(code,),
                    ):
                        pass
            st.write(f"**Subtotal: {format_rupees(subtotal)}**")
            st.caption("Delivery fee is calculated after choosing an area.")
            if st.button("Review & Confirm Order", key="review_cart"):
                st.session_state.cart_chat_active = True
                st.session_state.pending_chat_prompt = "Please review my selected cart and help me complete the order."
                st.rerun()
            if st.button("Clear Cart", key="clear_cart"):
                st.session_state.menu_cart = {}
                st.session_state.cart_chat_active = False
                st.rerun()

    elif active_page == "RESERVATIONS":
        st.markdown('<div class="panel-title">Reserve Your Table</div><div class="panel-sub">Our AI assistant can check availability and create your reservation.</div>', unsafe_allow_html=True)
        st.info("In the chat on the right, type: I want to reserve a table. The assistant will collect your name, email, date, time and party size.")
        if st.button("Start Reservation Chat", key="start_reservation_chat"):
            st.session_state.pending_chat_prompt = "I want to reserve a table."
            st.rerun()

    elif active_page == "ORDERS":
        st.markdown('<div class="panel-title">Order Tracking</div><div class="panel-sub">Enter your Order ID to check progress. Staff can update the status below.</div>', unsafe_allow_html=True)
        order_id = st.text_input("Customer Order ID", placeholder="e.g. ORD-XXXXXXXXXX", key="customer_track_id")
        if st.button("Track Order", key="track_order_btn"):
            st.session_state["tracked_order_id"] = order_id
        tracked_id = st.session_state.get("tracked_order_id", "")
        if tracked_id:
            order = find_order(tracked_id)
            if not order:
                st.error("We could not find that Order ID. Please check it and try again.")
            else:
                status = order.get("status", "Order Confirmed")
                try:
                    current_step = ORDER_STATUSES.index(status)
                except ValueError:
                    current_step = 0
                st.success(f"Current status: {status}")
                st.progress((current_step + 1) / len(ORDER_STATUSES))
                for i, step in enumerate(ORDER_STATUSES):
                    cls = "done" if i <= current_step else ""
                    marker = "✓" if i <= current_step else "○"
                    st.markdown(f'<div class="status-step {cls}">{marker} &nbsp; {step}</div>', unsafe_allow_html=True)
                st.write(f"**Order total:** {format_rupees(order.get('total', ''))}")
                for item in parse_items(order)[:12]:
                    if isinstance(item, dict):
                        st.write(f"• {item.get('item') or item.get('name') or item.get('code') or 'Menu item'} × {item.get('quantity', item.get('qty', ''))}")
                st.caption("Demo tracking is updated manually by restaurant staff. Live rider GPS is not connected.")
        import csv

        st.divider()
        st.markdown(
            '<div class="panel-title">Staff Order Desk</div>'
            '<div class="panel-sub">Authorized staff only. Customer tracking remains available above.</div>',
            unsafe_allow_html=True
        )

        # Expire idle staff sessions after 30 minutes.
        if st.session_state.get("staff_authenticated", False):
            last_activity = st.session_state.get("staff_authenticated_at", 0)
            if time.time() - last_activity > 1800:
                st.session_state.staff_authenticated = False
                st.session_state.pop("staff_authenticated_at", None)
                st.warning("Staff session expired. Please log in again.")
            else:
                st.session_state.staff_authenticated_at = time.time()

        if not st.session_state.get("staff_authenticated", False):
            with st.form("staff_login_form", clear_on_submit=True):
                login_password = st.text_input(
                    "Staff password", type="password",
                    help="This password is configured privately on the server."
                )
                login_submitted = st.form_submit_button("Staff Login")
            if login_submitted:
                try:
                    verify_staff_password(login_password)
                    st.session_state.staff_authenticated = True
                    st.session_state.staff_authenticated_at = time.time()
                    st.success("Staff access verified.")
                    st.rerun()
                except ValueError as exc:
                    st.error(str(exc))
        else:
            logout_col, info_col = st.columns([1, 3])
            with logout_col:
                if st.button("Staff Logout", key="staff_logout_btn"):
                    st.session_state.staff_authenticated = False
                    st.session_state.pop("staff_authenticated_at", None)
                    st.rerun()
            with info_col:
                st.caption("Staff session active. Each status change requires password confirmation.")

            if ORDERS_FILE.exists():
                with ORDERS_FILE.open("r", encoding="utf-8-sig", newline="") as f:
                    orders = list(csv.DictReader(f))
            else:
                orders = []

            order_ids = [
                (row.get("order_id") or "").strip()
                for row in reversed(orders)
                if (row.get("order_id") or "").strip()
            ]

            if not order_ids:
                st.info("No saved orders yet.")
            else:
                with st.form("staff_update_order_form", clear_on_submit=True):
                    staff_id = st.selectbox("Select Order", order_ids, key="staff_order_id")
                    new_status = st.selectbox("New order status", ORDER_STATUSES, key="staff_new_status")
                    action_password = st.text_input(
                        "Confirm staff password to save",
                        type="password",
                        help="Required for every order-status change."
                    )
                    save_status = st.form_submit_button("Save Status Update")
                if save_status:
                    try:
                        result = update_order_status(staff_id, new_status, action_password)
                        st.success(f'{result["order_id"]} updated to: {result["status"]}')
                    except ValueError as exc:
                        st.error(str(exc))

    elif active_page == "COMPLAINTS":
        st.markdown('<div class="panel-title">Customer Support & Complaints</div><div class="panel-sub">We are here to help resolve your concern.</div>', unsafe_allow_html=True)
        st.info("Use the Kolachi Assistant on the right. Provide your valid Order ID and explain the issue. The assistant will record your complaint.")
        if st.button("Start Complaint Chat", key="start_complaint_chat"):
            st.session_state.pending_chat_prompt = "I want to submit a complaint."
            st.rerun()

    elif active_page == "ABOUT US":
        st.markdown('<div class="panel-title">About Kolachi</div>', unsafe_allow_html=True)
        st.write("Kolachi Restaurant & Grill — a restaurant assistant demonstration built with Python, Streamlit and Pydantic AI.")
        st.caption("This is an academic demo. Menu, prices and order data are local project data and are not a live restaurant service.")

with chat_col:
    st.markdown("""
    <div class="panel">
      <div style="display:flex;align-items:center;gap:10px;">
        <div style="width:42px;height:42px;border-radius:50%;background:linear-gradient(135deg,#f4d27a,#a56b18);display:grid;place-items:center;color:#201506;font-size:22px;">♨</div>
        <div><div class="panel-title" style="margin:0">Kolachi Assistant</div><div class="panel-sub" style="margin:0">● Online • Your dining concierge</div></div>
      </div>
    </div>
    """, unsafe_allow_html=True)
    st.write("")
    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []
    if "chat_messages" not in st.session_state:
        st.session_state.chat_messages = [
            {"role":"assistant","content":"Welcome to Kolachi! 🍽️ How may I help you today? I can help with the menu, orders, reservations and complaints."}
        ]

    chat_box = st.container(height=470, border=True)
    with chat_box:
        for msg in st.session_state.chat_messages:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])

    if st.session_state.get("last_response_seconds") is not None:
        st.caption(f"Last AI response: {st.session_state.last_response_seconds:.1f} seconds")

    with st.form("kolachi_chat_form", clear_on_submit=True):
        prompt = st.text_input("Message", placeholder="Ask about menu, place an order...", label_visibility="collapsed")
        send = st.form_submit_button("Send Message", use_container_width=True)
    pending_prompt = st.session_state.pop("pending_chat_prompt", "")
    user_prompt = prompt.strip() if send and prompt.strip() else pending_prompt
    if user_prompt:
        st.session_state.chat_messages.append({"role":"user","content":user_prompt})
        with st.spinner("Kolachi Assistant is thinking..."):
            try:
                agent_prompt = user_prompt
                if st.session_state.get("cart_chat_active") and st.session_state.menu_cart:
                    cart_data = st.session_state.menu_cart
                    agent_prompt += (
                        "\nCurrent menu cart (code: quantity): " + json.dumps(cart_data)
                        + "\nUse these selected items for this order. Ask for name, mobile, email, "
                        "address and delivery area if missing. Calculate the total using the order tool, "
                        "show it and ask for explicit confirmation before saving. Do not save yet "
                        "unless the customer explicitly confirms the final order. If the customer "
                        "requests changes, clarify the revised items before saving."
                    )
                # Keep only recent model messages to prevent the prompt growing
                # indefinitely and slowing down every later request.
                MAX_HISTORY_MESSAGES = 12
                recent_history = st.session_state.chat_history[-MAX_HISTORY_MESSAGES:]

                request_started = time.perf_counter()
                result = agent.run_sync(
                    agent_prompt,
                    message_history=recent_history,
                )
                response_seconds = time.perf_counter() - request_started
                answer = str(result.output)

                # Store a bounded history (including tool interactions).
                st.session_state.chat_history = result.all_messages()[-MAX_HISTORY_MESSAGES:]
                st.session_state.last_response_seconds = response_seconds
            except Exception as exc:
                if "request_started" in locals():
                    st.session_state.last_response_seconds = time.perf_counter() - request_started
                answer = f"Sorry, something went wrong. Please try again. (Details: {type(exc).__name__})"
                import traceback
                traceback.print_exception(exc)
                # Keep technical details in the terminal rather than exposing secrets to customers.
                print("Agent error:", repr(exc))
        st.session_state.chat_messages.append({"role":"assistant","content":answer})
        import re
        order_match = re.search(r"\bORD-[A-F0-9]{8,12}\b", answer, flags=re.IGNORECASE)
        if order_match:
            st.session_state.tracked_order_id = order_match.group(0).upper()
            st.session_state.active_page = "ORDERS"
            st.session_state.menu_cart = {}
            st.session_state.cart_chat_active = False
        st.rerun()

    st.markdown('<div class="small-note">AI assistant • Menu, order placement, reservations and complaints</div>', unsafe_allow_html=True)

st.markdown("---")
st.markdown('<div style="text-align:center;color:#9d927c;font-size:10px;letter-spacing:2px">KOLACHI RESTAURANT & GRILL • ACADEMIC DEMONSTRATION PROJECT</div>', unsafe_allow_html=True)
st.caption("Student demo only. Prices and availability are based on the local project data, not a live restaurant system.")
