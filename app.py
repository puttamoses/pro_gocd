import os
import sys
from html import escape
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse
from bikes import catalogue
from billing import OFFERS, bill

STYLE = """<style>
*{box-sizing:border-box}body{margin:0;font-family:system-ui,sans-serif;background:#f4f5f8;color:#2a2a35}
nav{display:flex;gap:20px;align-items:center;padding:14px 24px;background:#fff;box-shadow:0 1px 6px #0002}
nav a{color:#2a2a35;text-decoration:none;font-weight:600}nav .logo{color:#d9232d;font-size:1.4rem;margin-right:auto}
main{max-width:1150px;margin:auto;padding:20px}
.hero{text-align:center;padding:44px 16px;border-radius:14px;color:#fff;background:linear-gradient(120deg,#16324f,#7d1622)}
.hero h1{margin:0 0 18px}.hero input{width:min(520px,100%)}
.chips a{display:inline-block;background:#fff;border:1px solid #dde;border-radius:8px;padding:10px 16px;margin:4px;text-decoration:none;color:#2a2a35;font-weight:600}
.grid{display:grid;gap:16px;grid-template-columns:repeat(auto-fill,minmax(240px,1fr))}
.card{background:#fff;border:1px solid #e5e6ec;border-radius:12px;padding:18px;margin-bottom:16px}
.grid .card{margin:0}.grid .card:hover{box-shadow:0 8px 20px #0002}
.tag{font-size:.8rem;color:#82888f}h3{margin:6px 0}.price{font-size:1.35rem;font-weight:800;margin:6px 0}small{color:#82888f}
.btn,button{display:inline-block;background:#fff;color:#d9232d;border:1px solid #d9232d;border-radius:6px;padding:10px 18px;font-weight:700;text-decoration:none;cursor:pointer}
button{background:#d9232d;color:#fff}input,select{padding:11px;margin:4px;border:1px solid #ccd;border-radius:6px;max-width:100%}
.offer{background:#fff8e6;border:1px solid #f2d27a;border-radius:10px;padding:12px;margin:16px 0}
/* Christmas theme */
body{background:#eef6f0}
nav{background:#b3121f;border-bottom:8px dotted #f2c14e}nav a,nav .logo{color:#fff}nav .logo::before{content:"🎅 "}
.hero{background:radial-gradient(#fff9 2px,transparent 3px) 0 0/44px 44px,linear-gradient(120deg,#0f5c3f,#9b111e)}
.hero h1{color:#ffe29a;font-family:Georgia,serif}.hero h1::before,.hero h1::after{content:" 🎄 "}
h2{color:#0f5c3f}h2::before{content:"❄️ "}
.card{border-top:6px solid #b3121f}.grid .card:nth-child(even){border-top-color:#0f5c3f}
.offer{background:#0f5c3f;color:#fff;border:3px dashed #f2c14e}
body::after{content:"";position:fixed;inset:0;pointer-events:none;z-index:9;animation:snow 12s linear infinite;
background:radial-gradient(#9cc7e8 2px,transparent 3px) 0 0/130px 130px,radial-gradient(#fff 3px,transparent 4px) 40px 60px/190px 190px}
@keyframes snow{to{background-position:130px 1300px,230px 1960px}}
@media (prefers-reduced-motion:reduce){body::after{animation:none}}
</style>"""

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
    note = "Approx." if b["approx"] else "Avg."
    return (f"<span class=tag>{b['category']} · {b['engine']}</span><h3>{b['name']}</h3>"
            f"<p class=price>₹{b['price']:,}</p><p><small>{note} ex-showroom price</small></p>")

def home(q):
    brands = list(dict.fromkeys(b["category"] for b in catalogue()))
    cats = [("", "All brands")] + [(c, c) for c in brands]
    budgets = [("", "Any budget")] + [(n, f"Under ₹{n:,}") for n in (80000, 100000, 150000, 200000)]
    found = search(q.get("q", ""), q.get("category", ""), q.get("budget", ""))
    cards = "".join(f"<div class=card>{specs(b)}<a class=btn href='/bike?id={b['id']}'>Check offers &amp; EMI</a></div>" for b in found)
    chips = "".join(f"<a href='/?category={c.replace(' ', '+')}'>{c}</a>" for c in brands)
    return ("<form class=hero><h1>Merry Christmas! Find your ride</h1>"
            f"<input name=q placeholder='Search e.g. TVS Apache RTR 160' value='{escape(q.get('q', ''))}'><br>"
            f"{select('category', cats, q.get('category', ''))}{select('budget', budgets, q.get('budget', ''))}"
            "<button>Search</button></form>"
            "<div class=offer>🎄 <b>Christmas demo offers:</b> FEST10 (10% off) · STUDENT5 (5% off) · FLEET15 (15% off on 3+)</div>"
            f"<h2>Browse by brand</h2><div class=chips>{chips}</div>"
            f"<h2>{len(found)} bikes and scooters</h2><div class=grid>{cards}</div>")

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
                  f"Includes GST {b['gst_percent']}%: ₹{b['gst']:,.2f}<br><b>Total: ₹{b['total']:,.2f}</b>"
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
    a, b = q.get("a", "1"), q.get("b", "7")
    cards = "".join(f"<div class=card>{specs(x)}</div>" for x in (find(a), find(b)) if x)
    return (f"<form class=card action=/compare>{select('a', items, a)}{select('b', items, b)}"
            f"<button>Compare</button></form><div class=grid>{cards}</div>")

def page(query="", path="/"):
    q = {k: v[0] for k, v in parse_qs(query).items()}
    body = {"/bike": detail, "/compare": compare}.get(path, home)(q)
    return ("<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>"
            f"<title>Moses Bike</title>{STYLE}<nav><a class=logo href=/>Moses Bike</a>"
            "<a href=/>Bikes</a><a href=/compare>Compare</a></nav>"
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
