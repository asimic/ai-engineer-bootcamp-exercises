"""Session 12: the shop's records. Fernhill Home and everyone in it are made up.

The agent never sees this file. It only sees what its tools return.
Changes the agent makes, like a refund, last until the script ends.
"""

PRODUCTS = {  # product id: name, list price today, how many are in stock
    1: {"name": "Speckled stoneware mug", "list_price": 18.00, "stock": 0},
    2: {"name": "Linen tea towel", "list_price": 9.00, "stock": 40},
    3: {"name": "Brass table lamp", "list_price": 64.00, "stock": 6},
    4: {"name": "Wool throw blanket", "list_price": 89.00, "stock": 11},
    5: {"name": "Glazed ceramic vase", "list_price": 35.00, "stock": 3},
    6: {"name": "Enamel Dutch oven", "list_price": 139.00, "stock": 4},
    7: {"name": "Oak serving board", "list_price": 42.00, "stock": 15},
    8: {"name": "Beeswax candle set", "list_price": 24.00, "stock": 0},
    9: {"name": "Cotton bath mat", "list_price": 28.00, "stock": 22},
    10: {"name": "Glass storage jar", "list_price": 14.00, "stock": 60},
    11: {"name": "Cast iron skillet", "list_price": 55.00, "stock": 8},
    12: {"name": "Woven laundry basket", "list_price": 48.00, "stock": 2},
}

CUSTOMERS = {  # customer id: name, email
    1: {"name": "Maya Chen", "email": "maya.chen@example.com"},
    2: {"name": "Owen Brooks", "email": "owen.brooks@example.com"},
    3: {"name": "Lucia Ferrari", "email": "lucia.ferrari@example.com"},
    4: {"name": "Sam Patel", "email": "sam.patel@example.com"},
    5: {"name": "Hannah Weiss", "email": "hannah.weiss@example.com"},
    6: {"name": "Diego Morales", "email": "diego.morales@example.com"},
    7: {"name": "Ruth Adeyemi", "email": "ruth.adeyemi@example.com"},
    8: {"name": "Peter Lindqvist", "email": "peter.lindqvist@example.com"},
    9: {"name": "Amara Nwosu", "email": "amara.nwosu@example.com"},
    10: {"name": "Jo Whitfield", "email": "jo.whitfield@example.com"},
}

# Each order: customer id, date ordered, status, date delivered, tracking number
ORDERS = {
    1029: (1, "2026-12-08", "delivered", "2026-12-12", "TRK-7702"),
    1030: (2, "2026-11-02", "delivered", "2026-11-06", "TRK-7703"),
    1031: (3, "2026-11-04", "delivered", "2026-11-09", "TRK-7704"),
    1032: (4, "2026-11-10", "delivered", "2026-11-14", "TRK-7705"),
    1033: (5, "2026-11-15", "delivered", "2026-11-20", "TRK-7706"),
    1034: (6, "2026-11-19", "delivered", "2026-11-24", "TRK-7707"),
    1035: (7, "2026-11-22", "delivered", "2026-11-27", "TRK-7708"),
    1036: (8, "2026-11-25", "delivered", "2026-11-30", "TRK-7709"),
    1037: (9, "2026-11-28", "delivered", "2026-12-02", "TRK-7710"),
    1038: (1, "2026-11-01", "delivered", "2026-11-05", "TRK-7711"),
    1039: (10, "2026-12-01", "delivered", "2026-12-05", "TRK-7712"),
    1040: (2, "2026-12-03", "delivered", "2026-12-08", "TRK-7713"),
    1041: (3, "2026-12-07", "delivered", "2026-12-11", "TRK-7714"),
    1042: (1, "2026-12-10", "delivered", "2026-12-15", "TRK-7715"),
    1043: (4, "2026-12-11", "delivered", "2026-12-16", "TRK-7716"),
    1044: (5, "2026-12-14", "shipped", None, "TRK-7717"),
    1045: (1, "2026-12-05", "delivered", "2026-12-10", "TRK-7718"),
    1046: (7, "2026-12-17", "shipped", None, "TRK-7719"),
    1047: (1, "2026-12-16", "shipped", None, "TRK-7781"),
    1050: (1, "2026-12-13", "delivered", "2026-12-18", "TRK-7790"),
}

# Each item: order number, product id, quantity, price paid for each, final sale
ORDER_ITEMS = [
    (1029, 5, 1, 21.00, True),
    (1030, 7, 1, 42.00, False),
    (1031, 10, 4, 14.00, False),
    (1032, 11, 1, 55.00, False),
    (1033, 2, 3, 9.00, False),
    (1034, 12, 1, 48.00, False),
    (1035, 8, 2, 24.00, False),
    (1036, 3, 1, 64.00, False),
    (1037, 9, 1, 28.00, False),
    (1038, 3, 1, 64.00, False),
    (1039, 6, 1, 139.00, False),
    (1040, 1, 2, 18.00, False),
    (1041, 4, 1, 89.00, False),
    (1042, 1, 1, 12.60, False),
    (1042, 2, 2, 9.00, False),
    (1043, 10, 2, 14.00, False),
    (1044, 7, 1, 37.80, False),
    (1045, 4, 1, 89.00, False),
    (1046, 11, 1, 55.00, False),
    (1047, 12, 1, 48.00, False),
    (1050, 6, 1, 139.00, False),
]

# What the delivery company knows about packages that are on their way
PACKAGES = {
    "TRK-7781": {"status": "delayed", "last_seen": "Columbus sorting center",
                 "last_update": "2026-12-22", "expected_delivery": "2026-12-28", "note": "Held by bad weather"},
    "TRK-7717": {"status": "in transit", "last_seen": "Denver",
                 "last_update": "2026-12-22", "expected_delivery": "2026-12-24", "note": ""},
    "TRK-7719": {"status": "in transit", "last_seen": "Memphis",
                 "last_update": "2026-12-23", "expected_delivery": "2026-12-26", "note": ""},
}

# Filled in when the agent uses a tool that changes something
REFUNDS = []
REPLACEMENTS = []
MESSAGES = []
