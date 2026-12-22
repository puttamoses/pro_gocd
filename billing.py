from bikes import catalogue

# code: (description, percent off, minimum quantity)
OFFERS = {"": ("No offer", 0, 1),
          "FEST10": ("Festival offer: 10% off", 10, 1),
          "STUDENT5": ("Student offer: 5% off", 5, 1),
          "FLEET15": ("15% off on 3 or more bikes", 15, 3)}

def gst_rate(bike):
    if bike["category"] == "Electric":
        return 5
    return 18 if bike["cc"] <= 350 else 40

def bill(bike_id, qty=1, code=""):
    bike = next((b for b in catalogue() if b["id"] == bike_id), None)
    if bike is None:
        raise ValueError("Unknown bike")
    if not 1 <= qty <= 100:
        raise ValueError("Quantity must be 1 to 100")
    code = code.strip().upper()
    if code not in OFFERS:
        raise ValueError("Invalid offer code")
    _, percent, minimum = OFFERS[code]
    if qty < minimum:
        raise ValueError(f"{code} needs at least {minimum} bikes")
    subtotal = bike["price"] * qty
    discount = round(subtotal * percent / 100, 2)
    gst = round((subtotal - discount) * gst_rate(bike) / 100, 2)
    return {"bike": bike["name"], "qty": qty, "subtotal": subtotal,
            "discount": discount, "gst_percent": gst_rate(bike), "gst": gst,
            "total": round(subtotal - discount + gst, 2)}
