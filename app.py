import os
import sys
from html import escape
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse
from bikes import catalogue
from billing import OFFERS, bill

STYLE = """<style>
:root{--pine:#10352a;--cream:#faf6ee;--gold:#c8a45c;--berry:#9e1b2f}
*{box-sizing:border-box}body{margin:0;font-family:system-ui,sans-serif;background:var(--cream);color:#22302a}
nav{display:flex;gap:24px;align-items:center;padding:18px 28px;background:var(--pine)}
nav a{color:var(--cream);text-decoration:none;font-weight:500}nav .logo{font:700 1.6rem Georgia,serif;color:var(--gold);margin-right:auto}
nav::after{content:"";position:absolute;left:0;right:0;top:66px;height:10px;background:radial-gradient(circle,#e8b84a 3px,transparent 4px) 0 0/48px 10px,radial-gradient(circle,#c0392b 3px,transparent 4px) 24px 0/48px 10px}
main{max-width:1150px;margin:auto;padding:28px 20px}
.hero{text-align:center;padding:56px 16px;border-radius:24px;background:var(--pine);color:var(--cream);border:1px solid var(--gold);box-shadow:inset 0 0 0 6px var(--pine),inset 0 0 0 7px var(--gold)}
.hero h1{font:400 clamp(1.8rem,5vw,2.8rem) Georgia,serif;margin:0 0 22px}.hero input{width:min(520px,100%)}
h2{font:400 1.7rem Georgia,serif;color:var(--pine);margin-top:36px}
.offer{text-align:center;margin-top:18px;padding:14px;border-radius:40px;background:var(--berry);color:#fff}
.chips a{display:inline-block;margin:4px;padding:9px 18px;border:1px solid var(--gold);border-radius:30px;color:var(--pine);text-decoration:none}
.chips a:hover{background:var(--pine);color:var(--cream)}
.grid{display:grid;gap:20px;grid-template-columns:repeat(auto-fill,minmax(240px,1fr))}
.card{background:#fff;border-radius:18px;padding:22px;margin-bottom:16px;box-shadow:0 2px 14px #10352a14}
.grid .card{margin:0;transition:.2s}.grid .card:hover{transform:translateY(-4px);box-shadow:0 12px 28px #10352a26}
.tag,small{color:#7b857f;font-size:.82rem}h3{margin:8px 0}.price{font:700 1.5rem Georgia,serif;color:var(--berry);margin:8px 0}
.btn,button{display:inline-block;background:var(--pine);color:var(--cream);border:0;border-radius:30px;padding:11px 20px;text-decoration:none;cursor:pointer}
.hero button{background:var(--gold);color:var(--pine);font-weight:700}
input,select{padding:12px 16px;margin:5px;border:1px solid #d8d2c4;border-radius:30px;background:#fff;max-width:100%}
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
    return ("<form class=hero><h1>Find your Christmas ride</h1>"
            f"<input name=q placeholder='Search e.g. TVS Apache RTR 160' value='{escape(q.get('q', ''))}'><br>"
            f"{select('category', cats, q.get('category', ''))}{select('budget', budgets, q.get('budget', ''))}"
            "<button>Search</button></form>"
            "<div class=offer><b>Christmas demo offers:</b> FEST10 (10% off) · STUDENT5 (5% off) · FLEET15 (15% off on 3+)</div>"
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
            f"<title>Moses Bikes</title>{STYLE}<nav><a class=logo href=/>Moses Bikes</a>"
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
        print(f"Moses Bikes OK: {len(catalogue())} bikes")
    else:
        host = os.environ.get("HOST", "127.0.0.1")
        print(f"Serving on {host}:8000  (Ctrl+C to stop)")
        HTTPServer((host, 8000), Handler).serve_forever()
