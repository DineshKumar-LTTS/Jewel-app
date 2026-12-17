import os, secrets, sqlite3, uuid
from functools import wraps
from urllib.parse import quote
from flask import Flask, abort, flash, g, redirect, render_template, request, send_from_directory, session, url_for

BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.environ.get("DATA_DIR", os.path.join(BASE, "data"))
UPLOADS = os.path.join(DATA, "uploads")
CATEGORIES = ["Necklace", "Earrings", "Bangles", "Full Set", "Other"]
TYPES = ["Antique", "Imitation"]

app = Flask(__name__)
app.config.update(
    SECRET_KEY=os.environ.get("SECRET_KEY") or secrets.token_hex(32),
    MAX_CONTENT_LENGTH=8 * 1024 * 1024,
    SESSION_COOKIE_SAMESITE="Lax",
)

def db():
    if "db" not in g:
        os.makedirs(UPLOADS, exist_ok=True)
        g.db = sqlite3.connect(os.path.join(DATA, "shop.db"))
        g.db.row_factory = sqlite3.Row
        g.db.execute("""CREATE TABLE IF NOT EXISTS item(
            id INTEGER PRIMARY KEY, name TEXT NOT NULL, category TEXT NOT NULL,
            type TEXT NOT NULL, price INTEGER NOT NULL, description TEXT, image TEXT NOT NULL)""")
    return g.db

@app.teardown_appcontext
def close_db(_):
    if "db" in g:
        g.pop("db").close()

@app.context_processor
def common():
    if "csrf" not in session:
        session["csrf"] = secrets.token_hex(16)
    return {"csrf": session["csrf"], "categories": CATEGORIES, "types": TYPES,
            "shop": os.environ.get("SHOP_NAME", "My Jewel Collections")}

@app.before_request
def check_csrf():
    if request.method == "POST" and (not session.get("csrf") or request.form.get("csrf") != session["csrf"]):
        abort(400)

def admin_only(view):
    @wraps(view)
    def wrapped(*a, **kw):
        if not session.get("admin"):
            return redirect(url_for("login"))
        return view(*a, **kw)
    return wrapped

def image_ext(head):
    if head.startswith(b"\xff\xd8\xff"): return "jpg"
    if head.startswith(b"\x89PNG\r\n\x1a\n"): return "png"
    if head[:4] == b"RIFF" and head[8:12] == b"WEBP": return "webp"
    return None

@app.get("/")
def home():
    cat, q = request.args.get("category", ""), request.args.get("q", "").strip()
    sql, args = "SELECT * FROM item WHERE 1=1", []
    if cat:
        sql += " AND category=?"; args.append(cat)
    if q:
        sql += " AND name LIKE ?"; args.append(f"%{q}%")
    items = db().execute(sql + " ORDER BY id DESC", args).fetchall()
    return render_template("home.html", items=items, cat=cat, q=q)

@app.get("/item/<int:item_id>")
def item(item_id):
    row = db().execute("SELECT * FROM item WHERE id=?", (item_id,)).fetchone() or abort(404)
    number = os.environ.get("WHATSAPP_NUMBER", "")
    msg = f"Hi, I am interested in {row['name']} (item #{row['id']}, Rs.{row['price']})"
    wa = f"https://wa.me/{number}?text={quote(msg)}" if number else None
    return render_template("item.html", i=row, wa=wa)

@app.get("/uploads/<path:name>")
def uploads(name):
    return send_from_directory(UPLOADS, name)

@app.route("/admin/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        password = os.environ.get("ADMIN_PASSWORD", "")
        if password and secrets.compare_digest(request.form.get("password", "").encode(), password.encode()):
            session["admin"] = True
            return redirect(url_for("admin"))
        flash("Wrong password, or ADMIN_PASSWORD is not set on the server.")
    return render_template("login.html")

@app.route("/admin", methods=["GET", "POST"])
@admin_only
def admin():
    if request.method == "POST":
        f, photo = request.form, request.files.get("photo")
        ext = None
        if photo:
            ext = image_ext(photo.stream.read(12)); photo.stream.seek(0)
        name, price = f.get("name", "").strip(), f.get("price", "")
        if not (ext and name and price.isdecimal() and len(price) < 10
                and f.get("category") in CATEGORIES and f.get("type") in TYPES):
            flash("Enter a name, a whole-rupee price and a JPG, PNG or WEBP photo.")
        else:
            db()  # creates the folders
            filename = f"{uuid.uuid4().hex}.{ext}"
            photo.save(os.path.join(UPLOADS, filename))
            db().execute("INSERT INTO item(name,category,type,price,description,image) VALUES(?,?,?,?,?,?)",
                         (name, f["category"], f["type"], int(price), f.get("description", "").strip(), filename))
            db().commit()
            flash("Item added.")
        return redirect(url_for("admin"))
    items = db().execute("SELECT * FROM item ORDER BY id DESC").fetchall()
    return render_template("admin.html", items=items)

@app.post("/admin/delete/<int:item_id>")
@admin_only
def delete(item_id):
    row = db().execute("SELECT image FROM item WHERE id=?", (item_id,)).fetchone() or abort(404)
    db().execute("DELETE FROM item WHERE id=?", (item_id,)); db().commit()
    path = os.path.join(UPLOADS, row["image"])
    if os.path.exists(path):
        os.remove(path)
    return redirect(url_for("admin"))

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
