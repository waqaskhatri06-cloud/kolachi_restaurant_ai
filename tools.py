import csv
import json
import os
import hmac
from datetime import datetime
from uuid import uuid4

from knowledge_base import BASE_DIR, load_menu, load_policies


def verify_staff_password(password: str) -> bool:
    """Verify staff credentials against a server-side environment secret."""
    expected = os.environ.get("KOLACHI_STAFF_PASSWORD")
    if not expected:
        raise ValueError(
            "Staff access is not configured. Set KOLACHI_STAFF_PASSWORD "
            "in the server environment or private .env file."
        )
    if not isinstance(password, str) or not hmac.compare_digest(password, expected):
        raise ValueError("Incorrect staff password.")
    return True



def calculate_order(items: dict[str, int], area: str):
    policies = load_policies()["orders"]
    menu = {item["code"]: item for item in load_menu()}
    fees = {
        name.strip().lower(): fee
        for name, fee in policies["delivery_areas"].items()
    }

    if not isinstance(area, str) or not area.strip():
        raise ValueError("Please provide a valid delivery area.")

    def normalize_area(value):
        return "".join(char for char in value.lower() if char.isalnum())

    requested_area = normalize_area(area)
    matched_area = next(
        (name for name in fees if normalize_area(name) in requested_area),
        None
    )
    if matched_area is None:
        raise ValueError("Delivery is not available in this area. Please select a listed delivery area.")

    area = matched_area
    fee = fees[area]
    if not items:
        raise ValueError("Please select at least one item.")

    lines = []
    subtotal = 0

    for code, quantity in items.items():
        code = code.strip().upper()
        if code not in menu:
            raise ValueError(f"Unknown menu code: {code}")

        limit = policies["max_quantity_per_item"]
        if type(quantity) is not int or not 1 <= quantity <= limit:
            raise ValueError(f"Quantity must be between 1 and {limit}.")

        item = menu[code]
        price = int(item["price_pkr"])
        amount = price * quantity
        subtotal += amount

        lines.append({
            "code": code,
            "item": item["item"],
            "quantity": quantity,
            "unit_price": price,
            "amount": amount
        })

    minimum = policies["minimum_before_fee"]
    if subtotal < minimum:
        raise ValueError(f"Minimum order is Rs {minimum} before delivery.")

    delivery_fee = fees[area]
    return {
        "items": lines,
        "subtotal": subtotal,
        "delivery_fee": delivery_fee,
        "total": subtotal + delivery_fee
    }


def save_order(name, mobile, email, address, items, area, confirmed=False):
    if confirmed is not True:
        raise ValueError("Customer confirmation required.")

    if not all(isinstance(value, str) and value.strip()
               for value in (name, mobile, email, address)):
        raise ValueError("Name, mobile, email and address are required.")

    if len(name.strip()) > 100 or len(email.strip()) > 254 or len(address.strip()) > 500:
        raise ValueError("Name, email or address is longer than the allowed limit.")

    import re

    mobile = re.sub(r"[\s-]", "", mobile)

    if mobile.startswith("+92"):
        mobile = "0" + mobile[3:]
    elif mobile.startswith("92"):
        mobile = "0" + mobile[2:]

    if not re.fullmatch(r"03\d{9}", mobile):
        raise ValueError("Please enter a valid Pakistani mobile number.")
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email.strip()):
        raise ValueError("Please enter a valid email address.")

    result = calculate_order(items, area)
    order_id = "ORD-" + uuid4().hex[:10].upper()
    path = BASE_DIR / "orders.csv"
    
    row = {
        "order_id": order_id,
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "name": name.strip(),
        "mobile": mobile,
        "email": email.strip(),
        "address": address.strip(),
        "area": area,
        "items": json.dumps(result["items"], ensure_ascii=False),
        "quantity": sum(line["quantity"] for line in result["items"]),
        "subtotal": result["subtotal"],
        "delivery_fee": result["delivery_fee"],
        "total": result["total"],
        "status": "Order Confirmed"
    }

    columns = [
        "order_id", "created_at", "name", "mobile", "email",
        "address", "area", "items", "quantity", "subtotal",
        "delivery_fee", "total", "status"
    ]

    existing_rows = []

    if path.exists():
        with path.open("r", encoding="utf-8-sig", newline="") as file:
            existing_rows = list(csv.DictReader(file))

    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=columns)
        writer.writeheader()
        writer.writerows(existing_rows)
        writer.writerow(row)

    return order_id


from datetime import date, time, timedelta


def save_reservation(name, email, booking_date, start_time,
                     party_size, confirmed=False):
    if confirmed is not True:
        raise ValueError("Customer confirmation required.")

    if not isinstance(name, str) or not name.strip() or not isinstance(email, str) or not email.strip():
        raise ValueError("Name and email are required.")
    if len(name.strip()) > 100 or len(email.strip()) > 254:
        raise ValueError("Name or email is longer than the allowed limit.")

    policy = load_policies()["reservation"]

    # Enforce the party limit in the backend, regardless of prompt instructions.
    max_party = int(policy.get("max_party", 10))
    if type(party_size) is not int or not 1 <= party_size <= max_party:
        raise ValueError(f"Party size must be between 1 and {max_party}.")

    try:
        day = date.fromisoformat(booking_date)
        start = datetime.combine(day, time.fromisoformat(start_time))
    except (TypeError, ValueError):
        raise ValueError("Please provide a valid booking date (YYYY-MM-DD) and time (HH:MM).")

    today = date.today()
    if not today <= day <= today + timedelta(days=policy["advance_days"]):
        raise ValueError("Booking must be within the next 30 days.")

    if start <= datetime.now():
        raise ValueError("Please choose a future time.")

    opening = time.fromisoformat(load_policies()["hours"]["daily_open"])
    latest = time.fromisoformat(policy["last_start"])
    if not opening <= start.time() <= latest:
        raise ValueError("Booking time must be 17:00 to 22:30.")

    duration = timedelta(minutes=policy["duration_minutes"])
    end = start + duration
    path = BASE_DIR / "reservations.csv"
    reservation_columns = [
        "reservation_id", "name", "email", "date",
        "start_time", "party_size", "table_no", "status"
    ]
    if not path.exists() or path.stat().st_size == 0:
        with path.open("w", encoding="utf-8", newline="") as file:
            csv.writer(file).writerow(reservation_columns)

    occupied = set()
    with path.open("r", encoding="utf-8-sig", newline="") as file:
        for row in csv.DictReader(file):
            if (row.get("status") or "").strip().lower() != "confirmed":
                continue
            try:
                old_start = datetime.fromisoformat(
                    f'{row["date"]}T{row["start_time"]}'
                )
                old_table = int(row["table_no"])
            except (KeyError, TypeError, ValueError):
                # Ignore malformed historical rows rather than crashing a new booking.
                continue
            if start < old_start + duration and old_start < end:
                occupied.add(old_table)

    tables = sorted(
        policy["tables"],
        key=lambda table: (table["seats"], table["table_no"])
    )
    table = next(
        (t for t in tables
         if t["seats"] >= party_size and t["table_no"] not in occupied),
        None
    )
    if table is None:
        raise ValueError("No suitable table is available at this time.")

    reservation_id = "RES-" + uuid4().hex[:10].upper()
    with path.open("a", encoding="utf-8", newline="") as file:
        csv.writer(file).writerow([
            reservation_id, name, email, booking_date,
            start_time, party_size, table["table_no"], "confirmed"
        ])

    return {
        "reservation_id": reservation_id,
        "table_no": table["table_no"],
        "date": booking_date,
        "start_time": start_time,
        "party_size": party_size
    }
def save_complaint(order_id: str, description: str):
    if not isinstance(order_id, str) or not isinstance(description, str):
        raise ValueError("Order ID and complaint description must be text.")
    order_id = order_id.strip().upper()
    description = description.strip()

    if not order_id or not description:
        raise ValueError("Order ID and description are required.")
    if len(description) > 2000:
        raise ValueError("Complaint description must be 2000 characters or fewer.")

    with (BASE_DIR / "orders.csv").open(
        "r", encoding="utf-8-sig", newline=""
    ) as file:
        valid = any(
            row["order_id"].strip().upper() == order_id
            for row in csv.DictReader(file)
        )

    if not valid:
        raise ValueError("Order ID not found.")

    complaint_id = "CMP-" + uuid4().hex[:10].upper()
    with (BASE_DIR / "complaints.csv").open(
        "a", encoding="utf-8", newline=""
    ) as file:
        csv.writer(file).writerow([
            complaint_id,
            order_id,
            description,
            "open",
            datetime.now().isoformat(timespec="seconds")
        ])

    return complaint_id



# Order tracking and staff status management
ORDER_STATUSES = [
    "Order Confirmed",
    "Preparing Your Food",
    "Ready for Pickup",
    "Handed to Rider",
    "Out for Delivery",
    "Delivered",
]


def get_order_tracking(order_id: str):
    """Return customer-safe tracking details for an existing order."""
    order_id = order_id.strip().upper()
    if not order_id:
        raise ValueError("Please enter your Order ID.")

    path = BASE_DIR / "orders.csv"
    if not path.exists():
        raise ValueError("No orders are available yet.")

    with path.open("r", encoding="utf-8-sig", newline="") as file:
        for row in csv.DictReader(file):
            if row.get("order_id", "").strip().upper() == order_id:
                raw_status = (row.get("status") or "Order Confirmed").strip()
                # Keep older demo records compatible with the new timeline.
                if raw_status.lower() == "confirmed":
                    raw_status = "Order Confirmed"
                if raw_status not in ORDER_STATUSES:
                    raw_status = "Order Confirmed"
                try:
                    items = json.loads(row.get("items") or "[]")
                except json.JSONDecodeError:
                    items = []
                return {
                    "order_id": row.get("order_id", ""),
                    "created_at": row.get("created_at", ""),
                    "items": items,
                    "quantity": row.get("quantity", "0"),
                    "total": row.get("total", "0"),
                    "status": raw_status,
                }

    raise ValueError("Order ID not found. Please check your Order ID.")


def update_order_status(order_id: str, new_status: str, staff_password: str):
    """Update an order only after server-side staff password verification."""
    verify_staff_password(staff_password)

    if not isinstance(order_id, str) or not order_id.strip():
        raise ValueError("Please provide a valid Order ID.")
    order_id = order_id.strip().upper()

    if not isinstance(new_status, str) or new_status not in ORDER_STATUSES:
        raise ValueError("Invalid order status.")

    path = BASE_DIR / "orders.csv"
    if not path.exists():
        raise ValueError("No orders are available yet.")

    with path.open("r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        columns = reader.fieldnames
        rows = list(reader)

    if not columns or "order_id" not in columns or "status" not in columns:
        raise ValueError("orders.csv is missing required columns.")

    found = False
    for row in rows:
        if (row.get("order_id") or "").strip().upper() == order_id:
            row["status"] = new_status
            found = True
            break

    if not found:
        raise ValueError("Order ID not found.")

    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)

    return {"order_id": order_id, "status": new_status}
