# Sample catalogue: 5 categories x 10 series = 50 bikes (made-up data)
SERIES = ["Falcon","Tiger","Storm","Bolt","Raptor","Comet","Viper","Titan","Blaze","Nomad"]
# category: (base cc, cc step, base price, price step, base mileage km/l or range km)
CATS = {"Commuter": (100, 5, 68000, 3000, 72),
        "Sports": (150, 22, 125000, 17000, 50),
        "Cruiser": (220, 40, 165000, 24000, 42),
        "Adventure": (200, 30, 180000, 21000, 38),
        "Electric": (0, 0, 95000, 9000, 100)}

def catalogue():
    bikes = []
    for c, (cat, (cc, ccs, price, ps, eff)) in enumerate(CATS.items()):
        for i, name in enumerate(SERIES):
            ev = cat == "Electric"
            engine = cc + ccs * i
            bikes.append({
                "id": c * 10 + i + 1, "name": f"Moses {name} {cat}", "category": cat,
                "engine": f"{3 + i // 3} kW motor" if ev else f"{engine} cc",
                "cc": engine, "price": price + ps * i,
                "mileage": f"{eff + 6 * i} km range" if ev else f"{eff - i} km/l",
                "brakes": "Disc + ABS" if i >= 4 else "Drum + CBS"})
    return bikes
