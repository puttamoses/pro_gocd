import os
import sys
from html import escape
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse
from bikes import catalogue
from billing import OFFERS, bill

STYLE = """<style>
:root{--red:#b3121f;--green:#0f5c3f;--dark:#08251c;--gold:#f2c14e;--paper:#fffdf8}
*{box-sizing:border-box}body{margin:0;font-family:system-ui,sans-serif;background:var(--dark);color:#1c2420}
nav{position:sticky;top:0;z-index:2;display:flex;flex-wrap:wrap;gap:16px;align-items:center;padding:12px 24px;background:var(--red);border-bottom:4px solid var(--gold)}
nav a{color:#fff;text-decoration:none;font-weight:600}nav .logo{font:700 1.5rem Georgia,serif;margin-right:auto}
main{max-width:1150px;margin:auto;padding:20px}
.hero{text-align:center;color:#fff;padding:36px 16px;border-radius:20px;margin-bottom:20px;background:radial-gradient(#ffffff66 2px,transparent 3px) 0 0/48px 48px,linear-gradient(135deg,var(--green),#7a0c15)}
.hero h1{font:700 clamp(1.8rem,5vw,3rem) Georgia,serif;margin:0;color:var(--gold)}
h2,.count{color:var(--gold)}
.grid{display:grid;gap:18px;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));margin-bottom:20px}
.card{background:var(--paper);border-radius:16px;padding:18px;margin-bottom:16px;box-shadow:0 6px 18px #0005}
.grid .card{margin:0;transition:transform .2s}.grid .card:hover{transform:translateY(-6px)}
.tag{font-size:.75rem;font-weight:700;background:#e5f2ea;color:var(--green);padding:4px 10px;border-radius:20px}
h3{margin:12px 0 4px}.price{font-size:1.5rem;font-weight:800;color:var(--red);margin:0 0 8px}
ul.spec{list-style:none;padding:0;color:#55615a;line-height:1.8}
.btn,button{display:inline-block;border:0;border-radius:10px;padding:10px 18px;background:var(--green);color:#fff;font-weight:600;text-decoration:none;cursor:pointer}
input,select{padding:10px;margin:4px;border:1px solid #c8cfc9;border-radius:10px;max-width:100%}
.flip{height:170px;perspective:800px;cursor:pointer}
.flip div{position:relative;height:100%;transform-style:preserve-3d;transition:transform .6s}
.flip:hover div,.flip:focus div{transform:rotateY(180deg)}
.flip section{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;padding:14px;border-radius:16px;border:3px dashed var(--gold);backface-visibility:hidden;-webkit-backface-visibility:hidden;background:var(--red);color:#fff;font-size:1.2rem}
.flip section+section{transform:rotateY(180deg);background:var(--paper);color:var(--green)}
</style>"""

CARDS = [("🎄", "Festival Gift", "10% off any bike", "FEST10"),
         ("🎓", "Student Gift", "5% off for students", "STUDENT5"),
         ("🛷", "Santa's Fleet", "15% off on 3 or more", "FLEET15")]

def flashcards():
    return "<h2>🎅 Christmas offers: hover or tap a card</h2><div class=grid>" + "".join(
        f"<div class=flip tabindex=0><div><section><big>{icon}</big><b>{title}</b></section>"
        f"<section>{text}<p>Use code <b>{code}</b></p></section></div></div>"
        for icon, title, text, code in CARDS) + "</div>"

def find(value):
    return next((b for b in catalogue() if str(b["id"]) == str(value)), None)

def search(text="", category="", budget=""):
    limit = int(budget) if budget.isdecimal() else 10**9
    return [b for b in catalogue() if text.lower() in b["name"].lower()
            and category in ("", b["category"]) and b["price"] <= limit]

def emi(amount, months=36, rate=10.0):
    r = rate / 1200
    return round(amount * r / (1 - (1 + r) ** -months), 2)

def select(name, items, chosen=""):
    opts = "".join(f"<option value='{v}'{' selected' if str(v) == chosen else ''}>{t}</option>" for v, t in items)
    return f"<select name={name}>{opts}</select>"

def specs(b):
    return (f"<span class=tag>{b['category']}</span><h3>🏍️ {b['name']}</h3><p class=price>₹{b['price']:,}</p>"
            f"<ul class=spec><li>⚙️ {b['engine']}<li>⛽ {b['mileage']}<li>🛑 {b['brakes']}</ul>")

def home(q):
    cats = [("", "All types")] + [(c, c) for c in dict.fromkeys(b["category"] for b in catalogue())]
    budgets = [("", "Any budget")] + [(n, f"Under ₹{n:,}") for n in (100000, 200000, 300000)]
    found = search(q.get("q", ""), q.get("category", ""), q.get("budget", ""))
    cards = "".join(f"<div class=card>{specs(b)}<a class=btn href='/bike?id={b['id']}'>View, EMI &amp; bill</a></div>" for b in found)
    hero = ("<div class=hero><h1>🎄 Ride into Christmas 🎄</h1>"
            "<p>50 bikes, festive offers and instant billing</p></div>") + flashcards()
    return (hero + f"<form class=card id=bikes><input name=q placeholder='Search bike' value='{escape(q.get('q', ''))}'>"
            f"{select('category', cats, q.get('category', ''))}{select('budget', budgets, q.get('budget', ''))}"
            f"<button>Search</button></form><p class=count>❄️ {len(found)} bikes</p><div class=grid>{cards}</div>")

def detail(q):
    bike = find(q.get("id"))
    if not bike:
        return "<div class=card>Bike not found</div>"
    try:
        try:
            qty, code = int(q.get("qty", 1)), q.get("code", "")
            down, months = float(q.get("down", 20000)), int(q.get("months", 36))
        except ValueError:
            raise ValueError("Enter numbers for quantity, down payment and months")
        b = bill(bike["id"], qty, code)
        if not (0 <= down < b["total"] and 6 <= months <= 60):
            raise ValueError("Check down payment and months (6 to 60)")
        result = (f"Subtotal: ₹{b['subtotal']:,.2f}<br>Discount: ₹{b['discount']:,.2f}<br>"
                  f"GST {b['gst_percent']}%: ₹{b['gst']:,.2f}<br><b>Total: ₹{b['total']:,.2f}</b>"
                  f"<p>EMI: ₹{emi(b['total'] - down, months):,.2f} x {months} months at 10% a year</p>")
    except ValueError as e:
        result = escape(str(e))
    offers = [(c, d[0]) for c, d in OFFERS.items()]
    return (f"<div class=card>{specs(bike)}</div><form class=card action=/bike><input type=hidden name=id value={bike['id']}>"
            f"Quantity <input name=qty type=number min=1 max=100 value='{escape(q.get('qty', '1'))}'><br>"
            f"Offer {select('code', offers, q.get('code', ''))}<br>"
            f"Down payment <input name=down type=number value='{escape(q.get('down', '20000'))}'><br>"
            f"Months <input name=months type=number value='{escape(q.get('months', '36'))}'><br>"
            f"<button>Calculate</button></form><div class=card>{result}</div>")

def compare(q):
    items = [(b["id"], b["name"]) for b in catalogue()]
    a, b = q.get("a", "1"), q.get("b", "11")
    cards = "".join(f"<div class=card>{specs(x)}</div>" for x in (find(a), find(b)) if x)
    return (f"<form class=card action=/compare>{select('a', items, a)}{select('b', items, b)}"
            f"<button>Compare</button></form><div class=grid>{cards}</div>")

def page(query="", path="/"):
    q = {k: v[0] for k, v in parse_qs(query).items()}
    body = {"/bike": detail, "/compare": compare}.get(path, home)(q)
    return ("<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>"
            f"<title>Moses Bike</title>{STYLE}<nav><a class=logo href=/>🎄 Moses Bike</a>"
            "<a href=/#bikes>Bikes</a><a href=/compare>Compare</a></nav>"
            f"<main>{body}</main>")

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        url = urlparse(self.path)
        body = page(url.query, url.path).encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(body)

if __name__ == "__main__":
    if "--check" in sys.argv:
        print(f"Moses Bike OK: {len(catalogue())} bikes")
    else:
        host = os.environ.get("HOST", "127.0.0.1")
        print(f"Serving on {host}:8000  (Ctrl+C to stop)")
        HTTPServer((host, 8000), Handler).serve_forever()
