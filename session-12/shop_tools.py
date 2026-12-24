"""Session 12: what the shop's support agent can do.

Each tool has two parts:

    the function       ordinary Python, which our code runs
    the description    text the model reads to decide when to use the tool

The model never runs a function itself. It asks for one by name, and the loop
in agent.py runs it.
"""
from pathlib import Path

from shop_data import (CUSTOMERS, MESSAGES, ORDER_ITEMS, ORDERS, PACKAGES, PRODUCTS, REFUNDS, REPLACEMENTS)

TODAY = "2026-12-23"  # fixed, so the return deadlines work out the same on any day

SYSTEM_PROMPT = f"""You are the support assistant for Fernhill Home, a small online home goods shop.
Today is {TODAY}. You are talking with Maya Chen (customer 1, maya.chen@example.com), who is signed in.
Use the tools to look up facts. Do not guess. Keep answers short and plain."""


# ---------- The functions ----------

def find_orders(email):
    found = []
    for order_id, (customer_id, ordered, status, delivered, _) in ORDERS.items():
        if CUSTOMERS[customer_id]["email"] == email:
            found.append({"order_id": order_id, "ordered": ordered, "status": status, "delivered": delivered})
    return found


def get_order(order_id):
    if order_id not in ORDERS:
        raise ValueError(f"No order {order_id}")
    customer_id, ordered, status, delivered, tracking_number = ORDERS[order_id]
    items = []
    for item_order, product_id, quantity, price_paid, final_sale in ORDER_ITEMS:
        if item_order == order_id:
            items.append({"product_id": product_id, "name": PRODUCTS[product_id]["name"], "quantity": quantity,
                          "price_paid": price_paid, "final_sale": final_sale})
    return {"id": order_id, "customer_id": customer_id, "ordered": ordered, "status": status,
            "delivered": delivered, "tracking_number": tracking_number, "items": items}


def check_stock(product_id):
    if product_id not in PRODUCTS:
        raise ValueError(f"No product {product_id}")
    return {"product_id": product_id, **PRODUCTS[product_id]}


def read_returns_policy():
    return (Path(__file__).parent / "returns_policy.md").read_text(encoding="utf-8")


def track_package(tracking_number):
    if tracking_number not in PACKAGES:
        raise ValueError(f"No active package with tracking number {tracking_number}")
    return {"tracking_number": tracking_number, **PACKAGES[tracking_number]}


def check_item_is_in_order(order_id, product_id):
    if not any(item[0] == order_id and item[1] == product_id for item in ORDER_ITEMS):
        raise ValueError(f"Product {product_id} is not in order {order_id}")


def issue_refund(order_id, product_id, amount, reason):
    check_item_is_in_order(order_id, product_id)
    REFUNDS.append({"order_id": order_id, "product_id": product_id, "amount": amount, "reason": reason})
    return f"Refund of ${amount:.2f} issued for product {product_id} in order {order_id}."


def send_replacement(order_id, product_id):
    check_item_is_in_order(order_id, product_id)
    if PRODUCTS[product_id]["stock"] < 1:
        raise ValueError("This product is out of stock, so no replacement was sent")
    PRODUCTS[product_id]["stock"] -= 1
    REPLACEMENTS.append({"order_id": order_id, "product_id": product_id})
    return f"Replacement for product {product_id} is on its way."


def send_message(customer_id, text):
    MESSAGES.append({"customer_id": customer_id, "text": text})
    return "Message sent."


# ---------- What the model is told about each one ----------

def tool(name, description, function, **inputs):
    """Put one tool together. Each input is written as name=(type, what it is)."""
    return {
        "name": name,
        "description": description,
        "function": function,
        "parameters": {
            "type": "object",
            "properties": {key: {"type": kind, "description": text} for key, (kind, text) in inputs.items()},
            "required": list(inputs),
        },
    }


ORDER_ID = ("integer", "The order number, such as 1031")
PRODUCT_ID = ("integer", "The product id, found in the order")

TOOLS = [
    tool("find_orders", "List a customer's orders with dates and status.", find_orders,
         email=("string", "The customer's email address")),
    tool("get_order", "Get one order: dates, tracking number, and each item with the price actually paid.", get_order,
         order_id=ORDER_ID),
    tool("check_stock", "Get a product's current list price and how many are in stock.", check_stock,
         product_id=PRODUCT_ID),
    tool("read_returns_policy", "Read the shop's full policy on returns, damage and refunds.", read_returns_policy),
    tool("issue_refund", "Send money back for one item in an order. This cannot be undone.", issue_refund,
         order_id=ORDER_ID, product_id=PRODUCT_ID, amount=("number", "Dollars to refund"),
         reason=("string", "Why the refund is being made")),
    tool("send_replacement", "Send a new one of an item in an order. This cannot be undone.", send_replacement,
         order_id=ORDER_ID, product_id=PRODUCT_ID),
    tool("send_message", "Send a message to a customer's inbox. Not needed for replying in this chat.", send_message,
         customer_id=("integer", "The customer id"), text=("string", "The message")),
    tool("track_package", "Get the live status of a package from the delivery company.", track_package,
         tracking_number=("string", "The tracking number, found in the order")),
]


def needs_approval(tool_name, arguments):
    """The shop's rule: a person must approve any refund over $100."""
    return tool_name == "issue_refund" and float(arguments.get("amount", 0)) > 100
