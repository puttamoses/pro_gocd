import os
import sys
from html import escape
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse
from bikes import catalogue
from billing import OFFERS, bill

STYLE = """<style>
body{font-family:Georgia,serif;margin:0;color:#1f2a1f;min-height:100vh;background-color:#0b3d2e;
background-image:radial-gradient(#ffffff55 2px,transparent 3px),radial-gradient(#ffffff33 1px,transparent 2px);
background-size:90px 90px,50px 50px}
header{background:#b3121f;padding:18px;text-align:center;border-bottom:6px solid #f2c14e}
header a{color:#fff;margin:0 12px;text-decoration:none}
header b{display:block;font-size:2em;color:#ffe29a;margin-bottom:6px}
main{padding:16px;max-width:1100px;margin:auto}
.count{color:#ffe29a;font-weight:bold}
.grid{display:grid;gap:16px;grid-template-columns:repeat(auto-fill,minmax(220px,1fr))}
.card{background:#fffaf0;border-radius:14px;border-top:6px solid #b3121f;padding:16px;margin-bottom:16px;box-shadow:0 4px 12px #0006}
.card h3{color:#0b6b3a;margin:0 0 8px}.card b{color:#b3121f;font-size:1.3em}
.card a,button{display:inline-block;background:#0b6b3a;color:#fff;border:0;border-radius:20px;padding:9px 16px;text-decoration:none;cursor:pointer}
input,select{padding:8px;margin:4px 4px 4px 0;border:1px solid #c9a44c;border-radius:8px}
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
    return (f"<h3>{b['name']}</h3><b>₹{b['price']:,}</b><p>{b['engine']}<br>{b['mileage']}<br>{b['brakes']}</p>")

def home(q):
    cats = [("", "All types")] + [(c, c) for c in dict.fromkeys(b["category"] for b in catalogue())]
    budgets = [("", "Any budget")] + [(n, f"Under ₹{n:,}") for n in (100000, 200000, 300000)]
    found = search(q.get("q", ""), q.get("category", ""), q.get("budget", ""))
    cards = "".join(f"<div class=card>{specs(b)}<a href='/bike?id={b['id']}'>View, EMI &amp; bill</a></div>" for b in found)
    return (f"<form class=card><input name=q placeholder='Search bike' value='{escape(q.get('q', ''))}'>"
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
    return ("<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width'>"
            f"<title>Moses Bike</title>{STYLE}<header><b>🎄 Moses Bike 🎅</b><a href=/>🏍️ Bikes</a>"
            f"<a href=/compare>🎁 Compare</a></header><main>{body}</main>")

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
