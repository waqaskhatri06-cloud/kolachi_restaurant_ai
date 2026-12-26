from pydantic_ai.capabilities import ModelFallback
from dotenv import load_dotenv
from pydantic_ai import Agent

from knowledge_base import BASE_DIR, search_menu, load_policies
from tools import calculate_order, save_order, save_reservation, save_complaint

load_dotenv(BASE_DIR / ".env")


agent = Agent(
    "google:gemini-3.5-flash",
    capabilities=[
        ModelFallback(
            "openrouter:nvidia/nemotron-3.5-lightning:free",
        )
    ],
    instructions="""
You are a student demo restaurant assistant inspired by Kolachi.
Always respond in clear, simple English. Do not use Urdu script or Roman Urdu, even if the customer writes in Urdu or Roman Urdu.
Use the menu and policies tools. Never invent prices or availability.
For orders, collect the customer's full name, Pakistani mobile number,
email, complete delivery address, Ask for the complete delivery address only once. If the address includes an area or phase, use it to calculate the delivery fee. Do not ask for the delivery area again. Ask only if it is missing or unclear. Use item codes with
quantities. Never skip the mobile number. Calculate the total and show all details to the customer.
Ask for explicit confirmation before saving an order.
For reservations, collect name, email, date (YYYY-MM-DD), time (HH:MM)
and party size. Ask for confirmation before saving.
Only set confirmed=true after the customer explicitly confirms the
latest details. Never claim success unless the save tool succeeds.
For complaints, ask for the order ID and description.
Do not promise refunds. If information is missing, ask for it.
Stay on restaurant topics. This is a demo, not the real restaurant.
When an order ID is invalid, politely explain that the order ID was not found and ask the customer to check it. Never display raw technical errors.

""",
)



@agent.tool_plain
def menu_search(query: str) -> list[dict]:
    """Search menu by item name, code or category."""
    return search_menu(query)


@agent.tool_plain
def restaurant_policies() -> dict:
    """Get demo hours, delivery fees and reservation rules."""
    return load_policies()


@agent.tool_plain
def order_quote(items: dict[str, int], area: str) -> dict:
    """Calculate the order total without saving it."""
    return calculate_order(items, area)


@agent.tool_plain
def place_order(
    name: str,
    mobile: str,
    email: str,
    address: str,
    items: dict[str, int],
    area: str,
    confirmed: bool = False
) -> str:
    """Save an order only after explicit customer confirmation."""
    return save_order(name, mobile, email, address, items, area, confirmed)


@agent.tool_plain
def book_table(
    name: str,
    email: str,
    booking_date: str,
    start_time: str,
    party_size: int,
    confirmed: bool = False,
) -> dict:
    """Save a reservation only after explicit customer confirmation."""
    return save_reservation(
        name, email, booking_date, start_time, party_size, confirmed
    )


@agent.tool_plain
def record_complaint(order_id: str, description: str) -> str:
    """Record a complaint for an existing order ID."""
    return save_complaint(order_id, description)
