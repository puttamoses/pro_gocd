# Ex-showroom prices in rupees (include GST). "~" = rough estimate, verify before use.
# name, cc (0 = electric), price
DATA = """TVS Apache RTR 160,160,110528
TVS Ronin,226,131549
Bajaj Pulsar N160 2V,165,123006
Honda SP 125,124,91374
Royal Enfield Bullet 350,349,166981
Royal Enfield Classic 350,349,188934
Royal Enfield Hunter 350,349,137640
TVS iQube,0,121346
Ola S1 X,0,91999
Ampere Magnus G Max,0,102999
River Indie,0,158576
Ather Rizta,0,121147
TVS Jupiter 125,125,88742
Ola Roadster,0,104999
TVS Jupiter,113,77935
Hero Xtreme 125R,125,92865
Hero Destini 125,125,82424
Honda Activa,110,78947
Honda ADV 160,157,170000
Ather Konarc,0,101217
Suzuki Access 125,124,85577
TVS Ntorq 125,125,91553
TVS Apache RTR 200 4V,198,138404
QJ Motor SRC 250,249,137000
TVS Apache RTR 160 4V,160,116488
Bajaj Pulsar N160 4V,165,135482
Honda Shine 125,124,84366
TVS Raider 125,125,87617
Bajaj Chetak,0,121037
Yamaha R15 V4,155,177273
Bajaj Pulsar RS 200,200,183006
Hero HF Deluxe,97,59839
Hero Splendor Plus,97,~78000
Bajaj Platina 110,115,~70800
TVS Sport,110,~57000
TVS Radeon,110,~60000
Bajaj CT 110X,115,~70700
Honda Shine 100,99,~68000
Honda Livo,110,~83000
Bajaj Pulsar 125,125,~93000
Yamaha R15S,155,~157000
Bajaj Pulsar NS200,200,~135000
Bajaj Dominar 400,373,~225000
KTM 200 Duke,200,~195000
Royal Enfield Meteor 350,349,~195000
Royal Enfield Himalayan 450,452,~285000
Yamaha FZ-S,149,~122000
Suzuki Gixxer,155,~135000
Hero Xpulse 200,200,~148000
Jawa 42,294,~173000"""

def catalogue():
    bikes = []
    for i, row in enumerate(DATA.splitlines(), 1):
        name, cc, price = row.split(",")
        brand = "Royal Enfield" if name.startswith("Royal") else "QJ Motor" if name.startswith("QJ") else name.split()[0]
        cc = int(cc)
        bikes.append({"id": i, "name": name, "category": brand, "cc": cc,
                      "engine": f"{cc} cc" if cc else "Electric",
                      "price": int(price.lstrip("~")), "approx": price.startswith("~")})
    return bikes
