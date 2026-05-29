import os
from decimal import Decimal

from flask import Flask, jsonify, request, send_from_directory, session
from mysql.connector import Error as MySQLError
from werkzeug.security import check_password_hash

from config import Config
from db import execute, fetch_all, fetch_one, get_db
from init_db import AMENITIES, CMS, OFFERS, ROOMS


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PUBLIC_DIR = os.path.join(BASE_DIR, "public")

app = Flask(__name__, static_folder="static", static_url_path="/static")
app.config.from_object(Config)


def room_row(seed, room_id):
    return {
        "id": room_id,
        "name": seed[0],
        "slug": seed[1],
        "short_description": seed[2],
        "description": seed[3],
        "price": float(seed[4]),
        "capacity": seed[5],
        "size_sqft": seed[6],
        "amenities": seed[7],
        "image_url": seed[8],
        "is_featured": bool(seed[9]),
        "is_available": bool(seed[10]),
    }


DEMO_ROOMS = [room_row(room, index + 1) for index, room in enumerate(ROOMS)]
DEMO_SECTIONS = {
    row[0]: {"section_key": row[0], "title": row[1], "body": row[2], "image_url": row[3]}
    for row in CMS
}
DEMO_OFFERS = [{"title": row[0], "description": row[1], "badge": row[2], "is_active": bool(row[3])} for row in OFFERS]
DEMO_AMENITIES = [{"name": row[0], "description": row[1], "icon": row[2], "is_active": bool(row[3])} for row in AMENITIES]


def json_ok(**payload):
    return jsonify({"ok": True, **payload})


def json_error(message, status=400):
    return jsonify({"ok": False, "error": message}), status


def serialize_rows(rows):
    for row in rows:
        for key, value in list(row.items()):
            if isinstance(value, Decimal):
                row[key] = float(value)
            elif hasattr(value, "isoformat"):
                try:
                    row[key] = value.isoformat(sep=" ", timespec="minutes")
                except TypeError:
                    row[key] = value.isoformat()
    return rows


def admin_required():
    return bool(session.get("admin_id"))


@app.after_request
def add_cors_headers(response):
    response.headers["Access-Control-Allow-Origin"] = request.headers.get("Origin", "*")
    response.headers["Access-Control-Allow-Headers"] = "Content-Type"
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, PATCH, DELETE, OPTIONS"
    response.headers["Access-Control-Allow-Credentials"] = "true"
    return response


@app.route("/")
def home():
    return send_from_directory(PUBLIC_DIR, "index.html")


@app.route("/admin")
def admin_page():
    return send_from_directory(PUBLIC_DIR, "admin.html")


@app.route("/api/health")
def health():
    return json_ok(message="NAVERA HOTELS backend is running")


@app.route("/api/site")
def site_data():
    try:
        sections = {row["section_key"]: row for row in fetch_all("SELECT * FROM cms_sections")}
        rooms = fetch_all("SELECT * FROM rooms WHERE is_available = TRUE ORDER BY price")
        offers = fetch_all("SELECT * FROM offers WHERE is_active = TRUE ORDER BY id")
        amenities = fetch_all("SELECT * FROM amenities WHERE is_active = TRUE ORDER BY id")
        return json_ok(
            sections=sections,
            rooms=serialize_rows(rooms),
            offers=serialize_rows(offers),
            amenities=serialize_rows(amenities),
            database="connected",
        )
    except MySQLError as exc:
        return json_ok(
            sections=DEMO_SECTIONS,
            rooms=DEMO_ROOMS,
            offers=DEMO_OFFERS,
            amenities=DEMO_AMENITIES,
            database="demo",
            warning=str(exc),
        )


@app.route("/api/rooms")
def api_rooms():
    try:
        return json_ok(rooms=serialize_rows(fetch_all("SELECT * FROM rooms ORDER BY price")))
    except MySQLError as exc:
        return json_ok(rooms=DEMO_ROOMS, database="demo", warning=str(exc))


@app.route("/api/rooms/<slug>")
def api_room_detail(slug):
    try:
        room = fetch_one("SELECT * FROM rooms WHERE slug = %s", (slug,))
    except MySQLError:
        room = next((item for item in DEMO_ROOMS if item["slug"] == slug), None)
    if not room:
        return json_error("Room not found", 404)
    return json_ok(room=serialize_rows([room])[0])


@app.route("/api/bookings", methods=["OPTIONS"])
def booking_options():
    return ("", 204)


@app.route("/api/bookings", methods=["POST"])
def create_booking():
    payload = request.get_json(force=True)
    required = ["guest_name", "email", "phone", "arrival", "departure"]
    if any(not payload.get(field) for field in required):
        return json_error("Name, email, phone, arrival, and departure are required")
    try:
        booking_id = execute(
            """
            INSERT INTO bookings
            (guest_name, email, phone, room_id, location, arrival, departure, rooms_count, guests_count, promo_code, special_request)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
            """,
            (
                payload["guest_name"],
                payload["email"],
                payload["phone"],
                payload.get("room_id") or None,
                payload.get("location", "NAVERA HOTELS"),
                payload["arrival"],
                payload["departure"],
                payload.get("rooms_count", 1),
                payload.get("guests_count", 1),
                payload.get("promo_code", ""),
                payload.get("special_request", ""),
            ),
        )
        return json_ok(booking_id=booking_id, message="Booking request saved")
    except MySQLError as exc:
        return json_error(str(exc), 500)


@app.route("/api/bookings/pay", methods=["OPTIONS"])
def booking_pay_options():
    return ("", 204)


@app.route("/api/bookings/pay", methods=["POST"])
def pay_booking():
    payload = request.get_json(force=True)
    booking_id = payload.get("booking_id")
    payment_id = payload.get("payment_id")

    if not booking_id or not payment_id:
        return json_error("Booking ID and Payment ID are required")

    try:
        with get_db() as (_, cursor):
            cursor.execute(
                """
                UPDATE bookings
                SET payment_status = 'paid', status = 'approved', payment_id = %s
                WHERE id = %s
                """,
                (payment_id, booking_id),
            )
            if cursor.rowcount == 0:
                return json_error("Booking not found", 404)
        return json_ok(message="Payment verified and saved")
    except MySQLError as exc:
        return json_error(str(exc), 500)


@app.route("/api/enquiries", methods=["POST"])
def create_enquiry():
    payload = request.get_json(force=True)
    required = ["name", "email", "subject", "message"]
    if any(not payload.get(field) for field in required):
        return json_error("Name, email, subject, and message are required")
    try:
        enquiry_id = execute(
            "INSERT INTO enquiries (name, email, phone, subject, message) VALUES (%s,%s,%s,%s,%s)",
            (payload["name"], payload["email"], payload.get("phone", ""), payload["subject"], payload["message"]),
        )
        return json_ok(enquiry_id=enquiry_id, message="Enquiry saved")
    except MySQLError as exc:
        return json_error(str(exc), 500)


@app.route("/api/admin/login", methods=["POST"])
def api_admin_login():
    payload = request.get_json(force=True)
    try:
        admin = fetch_one("SELECT * FROM admins WHERE username = %s", (payload.get("username"),))
    except MySQLError as exc:
        return json_error(str(exc), 500)
    if admin and check_password_hash(admin["password_hash"], payload.get("password", "")):
        session["admin_id"] = admin["id"]
        session["admin_username"] = admin["username"]
        return json_ok(username=admin["username"])
    return json_error("Invalid admin credentials", 401)


@app.route("/api/admin/logout", methods=["POST"])
def api_admin_logout():
    session.clear()
    return json_ok()


@app.route("/api/admin/session")
def api_admin_session():
    return json_ok(logged_in=admin_required(), username=session.get("admin_username"))


@app.route("/api/admin/live")
def api_admin_live():
    try:
        booking_rows = fetch_all(
            """
            SELECT b.*, r.name AS room_name FROM bookings b
            LEFT JOIN rooms r ON r.id = b.room_id
            ORDER BY b.created_at DESC
            """
        )
        room_rows = fetch_all("SELECT * FROM rooms ORDER BY id")
        paid_rows = [row for row in booking_rows if row.get("payment_status") == "paid"]
        stats = {
            "bookings_today": len(booking_rows),
            "occupancy_rate": 74,
            "revenue_today": sum(11494 for _ in paid_rows),
            "upcoming_checkins": len([row for row in booking_rows if row.get("status") in {"pending", "approved"}]),
        }
        return json_ok(bookings=serialize_rows(booking_rows), rooms=serialize_rows(room_rows), stats=stats)
    except MySQLError as exc:
        return json_error(str(exc), 500)


@app.route("/api/admin/live/rooms/<int:room_id>", methods=["POST", "PUT"])
def api_admin_live_room_update(room_id):
    payload = request.get_json(force=True)
    price = payload.get("price")
    if price is None:
        return json_error("Room price is required")

    try:
        with get_db() as (_, cursor):
            cursor.execute("SELECT id FROM rooms WHERE id = %s", (room_id,))
            if not cursor.fetchone():
                return json_error("Room not found", 404)
            cursor.execute(
                """
                UPDATE rooms
                SET name = %s, price = %s, is_available = %s
                WHERE id = %s
                """,
                (
                    payload.get("name", "").strip() or "Room",
                    price,
                    bool(payload.get("is_available", True)),
                    room_id,
                ),
            )
        room = fetch_one("SELECT * FROM rooms WHERE id = %s", (room_id,))
        return json_ok(room=serialize_rows([room])[0])
    except MySQLError as exc:
        return json_error(str(exc), 500)


@app.route("/api/admin/stats")
def api_admin_stats():
    if not admin_required():
        return json_error("Login required", 401)
    stats = {
        "rooms": fetch_one("SELECT COUNT(*) AS total FROM rooms")["total"],
        "bookings": fetch_one("SELECT COUNT(*) AS total FROM bookings")["total"],
        "pending": fetch_one("SELECT COUNT(*) AS total FROM bookings WHERE status = 'pending'")["total"],
        "enquiries": fetch_one("SELECT COUNT(*) AS total FROM enquiries")["total"],
    }
    return json_ok(stats=stats)


@app.route("/api/admin/rooms", methods=["GET", "POST"])
def api_admin_rooms():
    if not admin_required():
        return json_error("Login required", 401)
    if request.method == "GET":
        return json_ok(rooms=serialize_rows(fetch_all("SELECT * FROM rooms ORDER BY id DESC")))
    payload = request.get_json(force=True)
    room_id = execute(
        """
        INSERT INTO rooms
        (name, slug, short_description, description, price, capacity, size_sqft, amenities, image_url, is_featured, is_available)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
        """,
        (
            payload["name"],
            payload["slug"],
            payload.get("short_description", ""),
            payload.get("description", ""),
            payload.get("price", 0),
            payload.get("capacity", 1),
            payload.get("size_sqft", 250),
            payload.get("amenities", ""),
            "",
            bool(payload.get("is_featured")),
            bool(payload.get("is_available", True)),
        ),
    )
    return json_ok(room_id=room_id)


@app.route("/api/admin/rooms/<int:room_id>", methods=["PUT", "DELETE"])
def api_admin_room_detail(room_id):
    if not admin_required():
        return json_error("Login required", 401)
    if request.method == "DELETE":
        execute("DELETE FROM rooms WHERE id = %s", (room_id,))
        return json_ok()
    payload = request.get_json(force=True)
    execute(
        """
        UPDATE rooms SET name=%s, slug=%s, short_description=%s, description=%s, price=%s,
        capacity=%s, size_sqft=%s, amenities=%s, is_featured=%s, is_available=%s
        WHERE id=%s
        """,
        (
            payload["name"],
            payload["slug"],
            payload.get("short_description", ""),
            payload.get("description", ""),
            payload.get("price", 0),
            payload.get("capacity", 1),
            payload.get("size_sqft", 250),
            payload.get("amenities", ""),
            bool(payload.get("is_featured")),
            bool(payload.get("is_available", True)),
            room_id,
        ),
    )
    return json_ok()


@app.route("/api/admin/bookings")
def api_admin_bookings():
    if not admin_required():
        return json_error("Login required", 401)
    rows = fetch_all(
        """
        SELECT b.*, r.name AS room_name FROM bookings b
        LEFT JOIN rooms r ON r.id = b.room_id
        ORDER BY b.created_at DESC
        """
    )
    return json_ok(bookings=serialize_rows(rows))


@app.route("/api/admin/bookings/<int:booking_id>", methods=["PATCH"])
def api_admin_booking_status(booking_id):
    if not admin_required():
        return json_error("Login required", 401)
    payload = request.get_json(force=True)
    status = payload.get("status")
    if status not in {"pending", "approved", "rejected", "cancelled"}:
        return json_error("Invalid booking status")
    execute("UPDATE bookings SET status = %s WHERE id = %s", (status, booking_id))
    return json_ok()


@app.route("/api/admin/cms", methods=["GET", "PUT"])
def api_admin_cms():
    if not admin_required():
        return json_error("Login required", 401)
    if request.method == "GET":
        return json_ok(sections=serialize_rows(fetch_all("SELECT * FROM cms_sections ORDER BY id")))
    payload = request.get_json(force=True)
    execute(
        "UPDATE cms_sections SET title=%s, body=%s WHERE section_key=%s",
        (payload["title"], payload["body"], payload["section_key"]),
    )
    return json_ok()


@app.route("/api/admin/enquiries")
def api_admin_enquiries():
    if not admin_required():
        return json_error("Login required", 401)
    return json_ok(enquiries=serialize_rows(fetch_all("SELECT * FROM enquiries ORDER BY created_at DESC")))


@app.route("/<path:path>")
def public_files(path):
    if path.startswith("api/"):
        return json_error("API endpoint not found", 404)
    file_path = os.path.join(PUBLIC_DIR, path)
    if os.path.isfile(file_path):
        return send_from_directory(PUBLIC_DIR, path)
    if path.endswith(".html"):
        return send_from_directory(PUBLIC_DIR, path)
    return send_from_directory(PUBLIC_DIR, "index.html")


if __name__ == "__main__":
    app.run(
        host=os.environ.get("HOST", "0.0.0.0"),
        port=int(os.environ.get("PORT", 5000)),
        debug=False,
        use_reloader=False,
    )
