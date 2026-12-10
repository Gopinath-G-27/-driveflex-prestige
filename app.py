import os
import random
import string
import math
from datetime import datetime, timedelta, date
from functools import wraps
from urllib.parse import urlparse
from flask import Flask, render_template, request, redirect, url_for, session, flash, abort, make_response, send_from_directory
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from db import DatabaseUnavailable, get_db_connection

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY")
if not app.secret_key:
    raise RuntimeError("Set a strong SECRET_KEY in the environment before starting the website.")
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = os.getenv("SESSION_COOKIE_SECURE", "0").lower() in {
    "1", "true", "yes"
}
app.permanent_session_lifetime = timedelta(hours=8)
app.config["UPLOAD_FOLDER"] = os.path.join("uploads")
app.config["MAX_CONTENT_LENGTH"] = 8 * 1024 * 1024
os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)


@app.errorhandler(DatabaseUnavailable)
def database_unavailable(error):
    app.logger.warning("Database unavailable: %s", error)
    response = make_response(
        "<!doctype html><html lang='en'><meta charset='utf-8'>"
        "<meta name='viewport' content='width=device-width, initial-scale=1'>"
        "<title>Database unavailable — DriveFlex Prestige</title>"
        "<body style='font:16px sans-serif;max-width:640px;margin:12vh auto;padding:24px'>"
        "<h1>DriveFlex is temporarily unavailable</h1>"
        "<p>We could not load the fleet database. Please check the TiDB connection "
        "configuration and try again.</p></body></html>",
        503,
    )
    response.headers["Retry-After"] = "60"
    return response


@app.before_request
def refresh_session_user():
    if request.endpoint == "static":
        return

    user_id = session.get("user_id")
    if user_id is None:
        session.pop("user", None)
        return

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(
            "SELECT id,full_name,email,phone,role,membership_tier,kyc_status,dob,address,"
            "dl_number,dl_expiry,dl_front_path,dl_back_path,id_proof_path "
            "FROM users WHERE id=%s",
            (user_id,),
        )
        user = cursor.fetchone()
        if user is None:
            session.clear()
        else:
            session["user"] = user
    finally:
        cursor.close()
        conn.close()


# ---------- Legacy demo fixtures; public fleet routes read from TiDB only ----------
DEMO_HUBS = [
    {"id": 1, "name": "Mumbai Worli Prestige Lounge", "city": "Mumbai", "address": "Dr. Annie Besant Rd, Worli, Mumbai 400018", "open_hours": "07:00 AM - 11:00 PM", "phone": "+91 22 4000 8820"},
    {"id": 2, "name": "Bengaluru UB City Flagship Hub", "city": "Bengaluru", "address": "24 Vittal Mallya Rd, Ashok Nagar, Bengaluru 560001", "open_hours": "08:00 AM - 10:30 PM", "phone": "+91 80 4112 9900"},
    {"id": 3, "name": "New Delhi Aerocity VIP Terminal", "city": "New Delhi", "address": "Hospitality District, Aerocity, New Delhi 110037", "open_hours": "24 Hours Concierge", "phone": "+91 11 4500 7711"},
    {"id": 4, "name": "Chennai Boat Club Prestige Salon", "city": "Chennai", "address": "Boat Club Road, RA Puram, Chennai 600028", "open_hours": "08:00 AM - 10:00 PM", "phone": "+91 44 2435 6600"},
]

DEMO_VEHICLES = [
    {"id": 1, "name": "2025 Aston Martin DBS Volante", "brand": "Aston Martin", "category": "Supercars", "plate_number": "MH-01-DF-0001", "hub_id": 1, "hub_name": "Mumbai Worli Prestige Lounge", "daily_rate": 85000.0, "security_deposit": 150000.0, "engine_spec": "5.2L V12 Twin-Turbo", "horsepower": 715, "acceleration": "0-100 km/h in 3.4s", "top_speed": "340 km/h", "transmission": "8-Speed ZF Automatic", "fuel_type": "Petrol", "seating": 4, "mileage_limit_km": 200, "odometer_km": 4120, "utilization_pct": 84, "status": "Available", "rating": 5.0, "review_count": 48, "image_url": "https://images.unsplash.com/photo-1603584173870-7f23fdae1b7a?auto=format&fit=crop&w=1200&q=85", "interior_desc": "Oxford Tan Semi-Aniline Leather & Satin Twill Carbon"},
    {"id": 2, "name": "2025 Rolls-Royce Spectre", "brand": "Rolls-Royce", "category": "Ultra-Luxury Sedans", "plate_number": "MH-01-DF-0007", "hub_id": 1, "hub_name": "Mumbai Worli Prestige Lounge", "daily_rate": 125000.0, "security_deposit": 250000.0, "engine_spec": "Dual-Motor All-Electric", "horsepower": 577, "acceleration": "0-100 km/h in 4.4s", "top_speed": "250 km/h", "transmission": "Single-Speed Direct", "fuel_type": "Electric", "seating": 4, "mileage_limit_km": 250, "odometer_km": 2840, "utilization_pct": 88, "status": "Available", "rating": 5.0, "review_count": 32, "image_url": "https://images.unsplash.com/photo-1631295868223-63265b40d9e4?auto=format&fit=crop&w=1200&q=85", "interior_desc": "Bespoke Starlight Doors, Grace White & Navy Leather"},
    {"id": 3, "name": "2025 Ferrari Roma Spider", "brand": "Ferrari", "category": "Grand Tourers", "plate_number": "KA-01-DF-0911", "hub_id": 2, "hub_name": "Bengaluru UB City Flagship Hub", "daily_rate": 95000.0, "security_deposit": 175000.0, "engine_spec": "3.9L V8 Twin-Turbo", "horsepower": 612, "acceleration": "0-100 km/h in 3.4s", "top_speed": "320 km/h", "transmission": "8-Speed F1 DCT", "fuel_type": "Petrol", "seating": 2, "mileage_limit_km": 200, "odometer_km": 3150, "utilization_pct": 79, "status": "Available", "rating": 4.9, "review_count": 54, "image_url": "https://images.unsplash.com/photo-1592198084033-aade902d1aae?auto=format&fit=crop&w=1200&q=85", "interior_desc": "Cuoio Heritage Full-Grain Leather & Carbon Racing Seats"},
    {"id": 4, "name": "2025 Lamborghini Urus Performante", "brand": "Lamborghini", "category": "Luxury SUVs", "plate_number": "DL-01-DF-7777", "hub_id": 3, "hub_name": "New Delhi Aerocity VIP Terminal", "daily_rate": 78000.0, "security_deposit": 140000.0, "engine_spec": "4.0L V8 Twin-Turbo", "horsepower": 657, "acceleration": "0-100 km/h in 3.3s", "top_speed": "306 km/h", "transmission": "8-Speed Automatic", "fuel_type": "Petrol", "seating": 5, "mileage_limit_km": 250, "odometer_km": 6420, "utilization_pct": 91, "status": "Available", "rating": 4.9, "review_count": 68, "image_url": "https://images.unsplash.com/photo-1544636331-e26879cd4d9b?auto=format&fit=crop&w=1200&q=85", "interior_desc": "Nero Cosmus Alcantara with Giallo Taurus Stitching"},
    {"id": 5, "name": "2025 Porsche 911 GT3 RS", "brand": "Porsche", "category": "Supercars", "plate_number": "KA-01-DF-9920", "hub_id": 2, "hub_name": "Bengaluru UB City Flagship Hub", "daily_rate": 82000.0, "security_deposit": 150000.0, "engine_spec": "4.0L Flat-6 Naturally Aspirated", "horsepower": 518, "acceleration": "0-100 km/h in 3.2s", "top_speed": "296 km/h", "transmission": "7-Speed PDK", "fuel_type": "Petrol", "seating": 2, "mileage_limit_km": 180, "odometer_km": 1890, "utilization_pct": 82, "status": "Maintenance", "rating": 5.0, "review_count": 41, "image_url": "https://images.unsplash.com/photo-1503376780353-7e6692767b70?auto=format&fit=crop&w=1200&q=85", "interior_desc": "Weissach Package Race-Tex & Lightweight Carbon Buckets"},
    {"id": 6, "name": "2025 Bentley Bentayga EWB Mulliner", "brand": "Bentley", "category": "Chauffeur Elite", "plate_number": "TN-01-DF-5000", "hub_id": 4, "hub_name": "Chennai Boat Club Prestige Salon", "daily_rate": 88000.0, "security_deposit": 150000.0, "engine_spec": "4.0L V8 Twin-Turbo", "horsepower": 542, "acceleration": "0-100 km/h in 4.5s", "top_speed": "290 km/h", "transmission": "8-Speed Automatic", "fuel_type": "Petrol", "seating": 4, "mileage_limit_km": 250, "odometer_km": 5600, "utilization_pct": 74, "status": "Available", "rating": 4.9, "review_count": 29, "image_url": "https://images.unsplash.com/photo-1563720223185-11003d516935?auto=format&fit=crop&w=1200&q=85", "interior_desc": "Airline Seat Specification, Diamond Quilted Hide & Champagne Cooler"},
]

DEMO_BOOKINGS = [
    {"id": 1, "booking_code": "DFP-74021-MB", "user_id": 1, "customer_name": "Alexander Sterling", "vehicle_id": 1, "vehicle_name": "2025 Aston Martin DBS Volante", "plate_number": "MH-01-DF-0001", "vehicle_image": DEMO_VEHICLES[0]["image_url"], "engine_spec": "5.2L V12 Twin-Turbo", "horsepower": 715, "hub_name": "Mumbai Worli Prestige Lounge", "hub_address": "Dr. Annie Besant Rd, Worli, Mumbai 400018", "pickup_datetime": "2026-12-15 10:00", "dropoff_datetime": "2026-12-19 17:00", "days": 4, "base_amount": 340000.0, "addons_amount": 26000.0, "discount_amount": 15000.0, "tax_amount": 63180.0, "deposit_amount": 150000.0, "total_paid": 564180.0, "payment_method": "Mastercard •••• 8820", "status": "Upcoming", "deposit_status": "Hold Active"},
    {"id": 2, "booking_code": "DFP-61904-MB", "user_id": 1, "customer_name": "Alexander Sterling", "vehicle_id": 2, "vehicle_name": "2025 Rolls-Royce Spectre", "plate_number": "MH-01-DF-0007", "vehicle_image": DEMO_VEHICLES[1]["image_url"], "engine_spec": "Dual-Motor All-Electric", "horsepower": 577, "hub_name": "Mumbai Worli Prestige Lounge", "hub_address": "Dr. Annie Besant Rd, Worli, Mumbai 400018", "pickup_datetime": "2026-10-24 09:00", "dropoff_datetime": "2026-10-27 18:00", "days": 3, "base_amount": 375000.0, "addons_amount": 45000.0, "discount_amount": 0.0, "tax_amount": 75600.0, "deposit_amount": 250000.0, "total_paid": 495600.0, "payment_method": "UPI • alexander@okicici", "status": "Completed", "deposit_status": "Refunded"},
    {"id": 3, "booking_code": "DFP-58812-BL", "user_id": 1, "customer_name": "Alexander Sterling", "vehicle_id": 3, "vehicle_name": "2025 Ferrari Roma Spider", "plate_number": "KA-01-DF-0911", "vehicle_image": DEMO_VEHICLES[2]["image_url"], "engine_spec": "3.9L V8 Twin-Turbo", "horsepower": 612, "hub_name": "Bengaluru UB City Flagship Hub", "hub_address": "24 Vittal Mallya Rd, Bengaluru", "pickup_datetime": "2026-08-12 11:00", "dropoff_datetime": "2026-08-15 16:00", "days": 3, "base_amount": 285000.0, "addons_amount": 15000.0, "discount_amount": 0.0, "tax_amount": 54000.0, "deposit_amount": 175000.0, "total_paid": 354000.0, "payment_method": "Visa •••• 4242", "status": "Completed", "deposit_status": "Refunded"},
]

# ---------- TiDB Data Access Helpers ----------
def fetch_hubs():
    conn = get_db_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute("SELECT * FROM hubs ORDER BY id ASC")
            return cursor.fetchall()
        finally:
            cursor.close()
    finally:
        conn.close()


def fetch_vehicles(category=None, hub_id=None, brand=None, fuel=None, max_price=None, search_q=None):
    conn = get_db_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        try:
            query = (
                "SELECT v.*, h.name AS hub_name, h.city AS hub_city "
                "FROM vehicles v JOIN hubs h ON v.hub_id = h.id WHERE 1=1"
            )
            params = []
            if category and category != "All":
                query += " AND v.category = %s"
                params.append(category)
            if hub_id:
                query += " AND v.hub_id = %s"
                params.append(int(hub_id))
            if brand and brand != "All":
                query += " AND v.brand = %s"
                params.append(brand)
            if fuel and fuel != "All":
                query += " AND v.fuel_type = %s"
                params.append(fuel)
            if max_price:
                query += " AND v.daily_rate <= %s"
                params.append(float(max_price))
            if search_q:
                query += " AND (v.name LIKE %s OR v.plate_number LIKE %s OR v.brand LIKE %s)"
                like_q = f"%{search_q}%"
                params.extend([like_q, like_q, like_q])
            query += " ORDER BY v.daily_rate ASC, v.id ASC"
            cursor.execute(query, params)
            return cursor.fetchall()
        finally:
            cursor.close()
    finally:
        conn.close()


def fetch_vehicle_by_id(vehicle_id):
    conn = get_db_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute(
                "SELECT v.*, h.name AS hub_name, h.city AS hub_city, h.address AS hub_address "
                "FROM vehicles v JOIN hubs h ON v.hub_id = h.id WHERE v.id = %s",
                (vehicle_id,)
            )
            return cursor.fetchone()
        finally:
            cursor.close()
    finally:
        conn.close()


def fetch_bookings(user_id=None):
    conn = get_db_connection()
    if conn:
        cursor = conn.cursor(dictionary=True)
        query = (
            "SELECT b.*, u.full_name AS customer_name, v.name AS vehicle_name, v.plate_number, "
            "v.image_url AS vehicle_image, v.engine_spec, v.horsepower, "
            "h.name AS hub_name, h.address AS hub_address "
            "FROM bookings b "
            "JOIN users u ON b.user_id = u.id "
            "JOIN vehicles v ON b.vehicle_id = v.id "
            "JOIN hubs h ON b.pickup_hub_id = h.id"
        )
        params = []
        if user_id:
            query += " WHERE b.user_id = %s"
            params.append(user_id)
        query += " ORDER BY b.id DESC"
        cursor.execute(query, params)
        rows = cursor.fetchall()
        cursor.close()
        conn.close()
        return rows
    if user_id:
        return [b for b in DEMO_BOOKINGS if b["user_id"] == int(user_id)]
    return DEMO_BOOKINGS


def fetch_booking_by_code(code):
    conn = get_db_connection()
    if conn:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT b.*, u.full_name AS customer_name, u.email AS customer_email, "
            "v.name AS vehicle_name, v.plate_number, v.image_url AS vehicle_image, "
            "v.engine_spec, v.horsepower, v.odometer_km, "
            "h.name AS hub_name, h.address AS hub_address "
            "FROM bookings b "
            "JOIN users u ON b.user_id = u.id "
            "JOIN vehicles v ON b.vehicle_id = v.id "
            "JOIN hubs h ON b.pickup_hub_id = h.id "
            "WHERE b.booking_code = %s",
            (code,)
        )
        row = cursor.fetchone()
        cursor.close()
        conn.close()
        return row
    for b in DEMO_BOOKINGS:
        if b["booking_code"] == code:
            return b
    return None


@app.context_processor
def inject_globals():
    return {
        "current_user": session.get("user"),
        "hubs": fetch_hubs()
    }


def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user" not in session:
            flash("Please sign in to your DriveFlex Prestige account.")
            return redirect(url_for("login", next=request.url))
        return f(*args, **kwargs)
    return decorated


def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        user = session.get("user")
        if not user or user.get("role") not in ("admin", "staff"):
            flash("Executive Admin Portal access required.")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated


def is_safe_redirect_target(target):
    if not target:
        return False
    parsed = urlparse(target)
    return not parsed.scheme and not parsed.netloc and target.startswith("/") and not target.startswith("//")


@app.route("/")
def home():
    vehicles = fetch_vehicles()[:4]
    return render_template("home.html", featured_vehicles=vehicles)


@app.route("/vehicles")
def vehicles_list():
    category = request.args.get("category", "All")
    hub_raw = request.args.get("hub_id", "").strip()
    price_raw = request.args.get("max_price", "").strip()
    brand = request.args.get("brand", "All")
    fuel = request.args.get("fuel", "All")
    try:
        hub_id = int(hub_raw) if hub_raw else None
        max_price = float(price_raw) if price_raw else None
    except ValueError:
        abort(400)
    if hub_id is not None and hub_id < 1 or max_price is not None and max_price <= 0:
        abort(400)
    price_limit = max_price if max_price is not None else 25000
    vehicles = fetch_vehicles(category=category, hub_id=hub_id, brand=brand, fuel=fuel, max_price=price_limit)
    return render_template(
        "vehicles.html",
        vehicles=vehicles,
        selected_category=category,
        selected_hub=hub_id or "",
        selected_brand=brand,
        selected_fuel=fuel,
        max_price=price_limit
    )


@app.route("/vehicles/<int:vehicle_id>")
def vehicle_details(vehicle_id):
    vehicle = fetch_vehicle_by_id(vehicle_id)
    if not vehicle:
        flash("Requested masterpiece not found in our fleet.")
        return redirect(url_for("vehicles_list"))
    return render_template("vehicle_details.html", vehicle=vehicle)


@app.route("/checkout/<int:vehicle_id>", methods=["GET", "POST"])
@login_required
def checkout(vehicle_id):
    vehicle = fetch_vehicle_by_id(vehicle_id)
    if not vehicle or vehicle.get("status") in ("Maintenance", "Retired"):
        flash("This vehicle is not currently available for reservation.")
        return redirect(url_for("vehicles_list"))

    pickup_raw = request.values.get("pickup", "")
    dropoff_raw = request.values.get("dropoff", "")
    try:
        pickup_dt = datetime.fromisoformat(pickup_raw)
        dropoff_dt = datetime.fromisoformat(dropoff_raw)
        if pickup_dt < datetime.now() or dropoff_dt <= pickup_dt:
            raise ValueError
        days = max(1, math.ceil((dropoff_dt - pickup_dt).total_seconds() / 86400))
        if days > 60:
            raise ValueError
    except (TypeError, ValueError):
        flash("Choose valid future pickup and return date/time values before checkout.")
        return redirect(url_for("vehicle_details", vehicle_id=vehicle_id))

    white_glove = request.values.get("white_glove", "1") == "1"
    chauffeur = request.values.get("chauffeur", "0") == "1"
    insurance = request.values.get("insurance", "1") == "1"
    base_amount = float(vehicle["daily_rate"]) * days
    addons_amount = (5000.0 if white_glove else 0.0) + (12000.0 * days if chauffeur else 0.0) + (4500.0 * days if insurance else 0.0)
    promo_code = request.values.get("promo", "").strip().upper()
    discount_amount = 0.0
    if promo_code:
        conn = get_db_connection()
        if conn:
            cur = conn.cursor(dictionary=True)
            cur.execute("SELECT * FROM coupons WHERE code=%s AND is_active=1 AND (valid_from IS NULL OR valid_from<=CURDATE()) AND (valid_until IS NULL OR valid_until>=CURDATE()) AND (max_uses IS NULL OR used_count<max_uses)", (promo_code,))
            coupon = cur.fetchone(); cur.close(); conn.close()
            if coupon:
                eligible = base_amount + addons_amount
                discount_amount = min(eligible, eligible * float(coupon["discount_value"])/100 if coupon["discount_type"] == "Percent" else float(coupon["discount_value"]))
            else:
                flash("That promo code is invalid or expired.")
                promo_code = ""

    taxable = max(0.0, base_amount + addons_amount - discount_amount)
    tax_amount = round(taxable * 0.18, 2)
    deposit_amount = float(vehicle["security_deposit"])
    total_due = round(taxable + tax_amount + deposit_amount, 2)

    if request.method == "POST":
        user = session.get("user")
        payment_method = request.form.get("payment_method", "UPI")
        code = "DFP-" + "".join(random.choices(string.digits, k=5)) + "-IN"
        conn = get_db_connection()
        if not conn:
            conflict = False
            for existing in DEMO_BOOKINGS:
                if existing.get("vehicle_id") == vehicle_id and existing.get("status") in ("Upcoming", "Active"):
                    try:
                        old_start=datetime.fromisoformat(str(existing["pickup_datetime"]))
                        old_end=datetime.fromisoformat(str(existing["dropoff_datetime"]))
                        if old_start < dropoff_dt and old_end > pickup_dt: conflict=True; break
                    except (TypeError,ValueError,KeyError):
                        continue
            if conflict:
                flash("This vehicle is already reserved for part or all of those dates. Choose another time.")
                return redirect(url_for("vehicle_details", vehicle_id=vehicle_id))
            code = "DFP-" + "".join(random.choices(string.digits,k=5)) + "-IN"
            DEMO_BOOKINGS.insert(0, {"id":max([b.get("id",0) for b in DEMO_BOOKINGS]+[0])+1,"booking_code":code,"user_id":user["id"],"customer_name":user["full_name"],"vehicle_id":vehicle_id,"vehicle_name":vehicle["name"],"plate_number":vehicle["plate_number"],"vehicle_image":vehicle["image_url"],"engine_spec":vehicle["engine_spec"],"horsepower":vehicle["horsepower"],"hub_name":vehicle.get("hub_name","Mumbai Worli Prestige Lounge"),"hub_address":vehicle.get("hub_address","Prestige Hub"),"pickup_datetime":pickup_dt.strftime("%Y-%m-%d %H:%M"),"dropoff_datetime":dropoff_dt.strftime("%Y-%m-%d %H:%M"),"days":days,"white_glove_delivery":white_glove,"chauffeur_service":chauffeur,"zero_deductible_insurance":insurance,"base_amount":base_amount,"addons_amount":addons_amount,"discount_amount":discount_amount,"tax_amount":tax_amount,"deposit_amount":deposit_amount,"total_paid":total_due,"payment_method":payment_method,"status":"Upcoming","deposit_status":"Hold Active","payment_status":"Pending"})
            flash("Demo reservation created in temporary memory. Connect MySQL to save it permanently.")
            return redirect(url_for("booking_success",booking_code=code))
        cursor = conn.cursor(dictionary=True)
        try:
            conn.start_transaction()
            cursor.execute("SELECT id,status FROM vehicles WHERE id=%s FOR UPDATE", (vehicle_id,))
            locked_vehicle = cursor.fetchone()
            if not locked_vehicle or locked_vehicle["status"] in ("Maintenance", "Retired"):
                raise ValueError("This vehicle is not available for booking.")
            if promo_code:
                cursor.execute("SELECT id,is_active,max_uses,used_count,valid_from,valid_until FROM coupons WHERE code=%s FOR UPDATE", (promo_code,))
                locked_coupon = cursor.fetchone()
                today = date.today()
                if (not locked_coupon or not locked_coupon["is_active"] or
                    (locked_coupon["max_uses"] is not None and locked_coupon["used_count"] >= locked_coupon["max_uses"]) or
                    (locked_coupon["valid_from"] and locked_coupon["valid_from"] > today) or
                    (locked_coupon["valid_until"] and locked_coupon["valid_until"] < today)):
                    raise ValueError("This coupon has expired or reached its usage limit. Please remove it and retry.")
            cursor.execute("SELECT booking_code FROM bookings WHERE vehicle_id=%s AND status IN ('Upcoming','Active') AND pickup_datetime < %s AND dropoff_datetime > %s LIMIT 1", (vehicle_id, dropoff_dt, pickup_dt))
            conflict = cursor.fetchone()
            if conflict:
                raise ValueError("This vehicle is already reserved for part or all of those dates. Choose another time.")
            cursor.execute("SELECT id FROM vehicle_maintenance WHERE vehicle_id=%s AND status IN ('Scheduled','In Progress') AND start_date < DATE(%s) AND COALESCE(end_date,start_date) >= DATE(%s) LIMIT 1", (vehicle_id, dropoff_dt, pickup_dt))
            if cursor.fetchone():
                raise ValueError("The vehicle is scheduled for maintenance during your selected dates.")
            cursor.execute("""INSERT INTO bookings (booking_code,user_id,vehicle_id,pickup_hub_id,dropoff_hub_id,
                pickup_datetime,dropoff_datetime,days,white_glove_delivery,chauffeur_service,zero_deductible_insurance,
                promo_code,base_amount,addons_amount,discount_amount,tax_amount,deposit_amount,total_paid,payment_method,status)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,'Upcoming')""",
                (code,user["id"],vehicle_id,vehicle["hub_id"],vehicle["hub_id"],pickup_dt,dropoff_dt,days,
                 white_glove,chauffeur,insurance,promo_code or None,base_amount,addons_amount,discount_amount,
                 tax_amount,deposit_amount,total_due,payment_method))
            booking_id = cursor.lastrowid
            cursor.execute("INSERT INTO payments(booking_id,user_id,amount,currency,method,status) VALUES(%s,%s,%s,'INR',%s,'Pending')", (booking_id,user["id"],total_due,payment_method))
            if promo_code:
                cursor.execute("UPDATE coupons SET used_count=used_count+1 WHERE code=%s", (promo_code,))
            conn.commit()
            create_notification(user["id"], "Reservation created", f"Your reservation {code} has been created. Payment is pending.")
            return redirect(url_for("booking_success", booking_code=code))
        except ValueError as exc:
            conn.rollback(); flash(str(exc))
            return redirect(url_for("vehicle_details", vehicle_id=vehicle_id))
        except Exception:
            conn.rollback(); app.logger.exception("Reservation could not be created")
            flash("We could not create the reservation. Please try again.")
            return redirect(url_for("vehicle_details", vehicle_id=vehicle_id))
        finally:
            cursor.close(); conn.close()

    return render_template("checkout.html", vehicle=vehicle, days=days, pickup_date=pickup_dt.strftime("%Y-%m-%d %H:%M"),
        dropoff_date=dropoff_dt.strftime("%Y-%m-%d %H:%M"), white_glove=white_glove, chauffeur=chauffeur,
        base_amount=base_amount, addons_amount=addons_amount, discount_amount=discount_amount,
        tax_amount=tax_amount, deposit_amount=deposit_amount, total_due=total_due, promo_code=promo_code)


@app.route("/booking-success/<booking_code>")
@login_required
def booking_success(booking_code):
    booking = fetch_booking_by_code(booking_code)
    user = session.get("user", {})
    if not booking or (booking.get("user_id") != user.get("id") and user.get("role") not in ("admin", "staff")):
        abort(404)
    return render_template("booking_success.html", booking=booking)


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        conn = get_db_connection()
        try:
            cursor = conn.cursor(dictionary=True)
            try:
                cursor.execute(
                    "SELECT id,full_name,email,phone,role,membership_tier,kyc_status,dob,address,"
                    "dl_number,dl_expiry,dl_front_path,dl_back_path,id_proof_path,password_hash "
                    "FROM users WHERE email=%s",
                    (email,),
                )
                user = cursor.fetchone()
            finally:
                cursor.close()
        finally:
            conn.close()

        if user and check_password_hash(user["password_hash"], password):
            user.pop("password_hash", None)
            session.clear()
            session["user_id"] = user["id"]
            session["user"] = user
            session.permanent = True
            requested_next = request.args.get("next", "")
            if is_safe_redirect_target(requested_next):
                return redirect(requested_next)
            return redirect(url_for("admin_dashboard" if user["role"] in ("admin", "staff") else "dashboard_trips"))

        flash("Invalid email or password.")
    return render_template("login.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        phone = request.form.get("phone", "").strip()
        password = request.form.get("password", "")
        if not full_name or not email or not phone or len(password) < 8:
            flash("Enter your name, email, phone and a password of at least 8 characters.")
            return render_template("register.html")
        pw_hash = generate_password_hash(password)

        conn = get_db_connection()
        try:
            cursor = conn.cursor(dictionary=True)
            cursor.execute("SELECT id FROM users WHERE email=%s", (email,))
            if cursor.fetchone():
                flash("That email address is already registered.")
                return render_template("register.html")
            cursor.close()
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO users (full_name,email,phone,password_hash) VALUES (%s,%s,%s,%s)",
                (full_name, email, phone, pw_hash),
            )
            conn.commit()
            user_id = cursor.lastrowid
        finally:
            cursor.close()
            conn.close()

        session.clear()
        session["user_id"] = user_id
        session.permanent = True
        return redirect(url_for("dashboard_profile"))
    return render_template("register.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))


@app.route("/dashboard/trips")
@login_required
def dashboard_trips():
    user = session["user"]
    conn = get_db_connection()
    if conn:
        cur = conn.cursor(dictionary=True)
        cur.execute("SELECT booking_code,pickup_datetime FROM bookings WHERE user_id=%s AND status='Upcoming' AND pickup_datetime BETWEEN NOW() AND DATE_ADD(NOW(), INTERVAL 24 HOUR)", (user["id"],))
        for reminder in cur.fetchall():
            cur.execute("SELECT id FROM notifications WHERE user_id=%s AND title='Upcoming pickup reminder' AND message LIKE %s LIMIT 1", (user["id"], f"%{reminder['booking_code']}%"))
            if not cur.fetchone():
                cur.execute("INSERT INTO notifications(user_id,title,message) VALUES(%s,%s,%s)", (user["id"],"Upcoming pickup reminder",f"Your pickup for {reminder['booking_code']} is scheduled for {reminder['pickup_datetime']}"))
        conn.commit(); cur.close(); conn.close()
    bookings = fetch_bookings(user_id=user["id"])
    upcoming = [b for b in bookings if b["status"] in ("Upcoming", "Active")]
    completed = [b for b in bookings if b["status"] == "Completed"]
    cancelled = [b for b in bookings if b["status"] == "Cancelled"]
    return render_template("dashboard/trips.html", upcoming=upcoming, completed=completed, cancelled=cancelled)


@app.route("/dashboard/cancel/<booking_code>", methods=["POST"])
@login_required
def cancel_booking(booking_code):
    user = session["user"]
    conn = get_db_connection()
    if conn:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM bookings WHERE booking_code=%s AND user_id=%s", (booking_code,user["id"]))
        booking = cursor.fetchone()
        if not booking:
            cursor.close(); conn.close(); abort(404)
        if booking["status"] != "Upcoming":
            cursor.close(); conn.close(); flash("Only upcoming reservations can be cancelled online. Contact support for active-trip assistance.")
            return redirect(url_for("dashboard_trips"))
        cursor.execute("UPDATE bookings SET status='Cancelled',cancel_reason=%s WHERE booking_code=%s AND user_id=%s", (request.form.get("reason","Customer cancellation")[:500],booking_code,user["id"]))
        cursor.execute("SELECT id,amount,status FROM payments WHERE booking_id=%s ORDER BY id", (booking["id"],))
        payment_rows = cursor.fetchall()
        successful = [p for p in payment_rows if p["status"] == "Success"]
        for paid_row in successful:
            cursor.execute("UPDATE payments SET status='Refund Pending' WHERE id=%s", (paid_row["id"],))
            cursor.execute("INSERT INTO refunds(booking_id,payment_id,user_id,amount,reason,status) VALUES(%s,%s,%s,%s,%s,'Requested')", (booking["id"],paid_row["id"],user["id"],paid_row["amount"],request.form.get("reason","Customer cancellation")[:500]))
        for pending_row in payment_rows:
            if pending_row["status"] == "Pending":
                cursor.execute("UPDATE payments SET status='Failed' WHERE id=%s", (pending_row["id"],))
        cursor.execute("UPDATE bookings SET payment_status=%s WHERE id=%s", ("Refund Pending" if successful else "Failed",booking["id"]))
        conn.commit(); cursor.close(); conn.close()
    else:
        booking = next((b for b in DEMO_BOOKINGS if b["booking_code"] == booking_code and b["user_id"] == user["id"]), None)
        if not booking: abort(404)
        if booking["status"] != "Upcoming":
            flash("Only upcoming reservations can be cancelled online.")
            return redirect(url_for("dashboard_trips"))
        booking["status"] = "Cancelled"
        booking["deposit_status"] = "Hold Active"
    flash(f"Reservation {booking_code} cancelled. Any eligible refund is pending review; no refund is assumed processed.")
    return redirect(url_for("dashboard_trips"))


@app.route("/dashboard/profile", methods=["GET", "POST"])
@login_required
def dashboard_profile():
    user = session["user"]
    if request.method == "POST":
        full_name = request.form.get("full_name", user["full_name"])
        phone = request.form.get("phone", user["phone"])
        address = request.form.get("address", user.get("address", ""))
        dl_number = request.form.get("dl_number", user.get("dl_number", ""))
        dl_expiry = request.form.get("dl_expiry", user.get("dl_expiry", ""))

        kyc_changed = (dl_number != user.get("dl_number", "") or dl_expiry != user.get("dl_expiry", ""))
        saved_paths = {}
        allowed_ext = {"png", "jpg", "jpeg", "pdf"}
        for field_name in ["dl_front", "dl_back", "id_proof"]:
            file = request.files.get(field_name)
            if file and file.filename:
                safe_name = secure_filename(file.filename)
                ext = safe_name.rsplit(".", 1)[-1].lower() if "." in safe_name else ""
                if ext not in allowed_ext:
                    flash("Upload only JPG, PNG or PDF documents.")
                    return redirect(url_for("dashboard_profile"))
                filename = secure_filename(f"{user['id']}_{field_name}_{safe_name}")
                file.save(os.path.join(app.config["UPLOAD_FOLDER"], filename))
                saved_paths[field_name] = filename

        user.update({
            "full_name": full_name, "phone": phone, "address": address,
            "dl_number": dl_number, "dl_expiry": dl_expiry,
            "kyc_status": "Pending" if (saved_paths or kyc_changed) else user.get("kyc_status", "Pending")
        })
        conn = get_db_connection()
        if conn:
            cur = conn.cursor()
            fields = ["full_name=%s", "phone=%s", "address=%s", "dl_number=%s", "dl_expiry=%s"]
            values = [full_name, phone, address, dl_number, dl_expiry or None]
            for field_name, column in [("dl_front","dl_front_path"),("dl_back","dl_back_path"),("id_proof","id_proof_path")]:
                if field_name in saved_paths:
                    fields.append(f"{column}=%s"); values.append(saved_paths[field_name])
            if saved_paths or kyc_changed:
                fields.append("kyc_status='Pending'")
            values.append(user["id"])
            cur.execute("UPDATE users SET " + ",".join(fields) + " WHERE id=%s", values)
            conn.commit(); cur.close(); conn.close()
        session["user"] = user
        flash("Profile updated. Changed identity details or newly submitted documents are pending staff verification.")
        return redirect(url_for("dashboard_profile"))

    return render_template("dashboard/profile.html", user=user)


@app.route("/admin")
@admin_required
def admin_dashboard():
    vehicles = fetch_vehicles()
    bookings = fetch_bookings()
    conn = get_db_connection()
    pending_kyc = 0
    if conn:
        cur = conn.cursor(dictionary=True)
        cur.execute("SELECT COALESCE(SUM(amount),0) revenue FROM payments WHERE status='Success'")
        total_revenue = float(cur.fetchone()["revenue"])
        cur.execute("SELECT COUNT(*) n FROM users WHERE kyc_status='Pending'")
        pending_kyc = cur.fetchone()["n"]
        cur.close(); conn.close()
    else:
        total_revenue = sum(float(b["total_paid"]) for b in bookings if b["status"] != "Cancelled")
    active_count = len([v for v in vehicles if v["status"] == "On Trip"])
    return render_template(
        "admin/dashboard.html",
        vehicles=vehicles,
        bookings=bookings,
        total_revenue=total_revenue,
        active_count=active_count,
        total_fleet=len(vehicles), pending_kyc=pending_kyc
    )


@app.route("/admin/vehicles", methods=["GET", "POST"])
@admin_required
def admin_vehicles():
    if request.method == "POST":
        name = request.form.get("name")
        brand = request.form.get("brand")
        category = request.form.get("category")
        plate_number = request.form.get("plate_number")
        hub_id = int(request.form.get("hub_id", 1))
        daily_rate = float(request.form.get("daily_rate", 75000))
        engine_spec = request.form.get("engine_spec", "4.0L V8 Twin-Turbo")
        horsepower = int(request.form.get("horsepower", 600))
        image_url = request.form.get("image_url") or "https://images.unsplash.com/photo-1603584173870-7f23fdae1b7a?auto=format&fit=crop&w=1200&q=85"

        conn = get_db_connection()
        if conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO vehicles (name, brand, category, plate_number, hub_id, daily_rate, engine_spec, horsepower, acceleration, top_speed, image_url) "
                "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,'0-100 km/h in 3.5s','315 km/h',%s)",
                (name, brand, category, plate_number, hub_id, daily_rate, engine_spec, horsepower, image_url)
            )
            conn.commit()
            cursor.close()
            conn.close()
        else:
            DEMO_VEHICLES.append({
                "id": len(DEMO_VEHICLES) + 1, "name": name, "brand": brand, "category": category,
                "plate_number": plate_number, "hub_id": hub_id, "hub_name": "Mumbai Worli Prestige Lounge",
                "daily_rate": daily_rate, "security_deposit": 150000.0, "engine_spec": engine_spec,
                "horsepower": horsepower, "acceleration": "0-100 km/h in 3.5s", "top_speed": "315 km/h",
                "transmission": "8-Speed Automatic", "fuel_type": "Petrol", "seating": 4,
                "mileage_limit_km": 200, "odometer_km": 1200, "utilization_pct": 80, "status": "Available",
                "rating": 5.0, "review_count": 12, "image_url": image_url, "interior_desc": "Bespoke Leather Interior"
            })
        flash(f"{name} added to Prestige Fleet.")
        return redirect(url_for("admin_vehicles"))

    search_q = request.args.get("q", "")
    status_filter = request.args.get("status", "All")
    vehicles = fetch_vehicles(search_q=search_q)
    if status_filter != "All":
        vehicles = [v for v in vehicles if v["status"] == status_filter]
    return render_template("admin/vehicles.html", vehicles=vehicles, search_q=search_q, status_filter=status_filter)


@app.route("/admin/inspections/<booking_code>", methods=["GET", "POST"])
@admin_required
def admin_inspections(booking_code):
    booking = fetch_booking_by_code(booking_code)
    if not booking:
        abort(404)
    if request.method == "POST":
        return_odometer = int(request.form.get("return_odometer", 4350))
        return_fuel = int(request.form.get("return_fuel", 96))
        late_fee = float(request.form.get("late_fee", 0))
        excess_fee = float(request.form.get("excess_mileage_fee", 0))
        damage_fee = float(request.form.get("damage_fee", 0))
        damage_notes = request.form.get("damage_notes", "")
        staff_sig = request.form.get("staff_signature", "Sarah Jenkins")
        client_sig = request.form.get("client_signature", booking["customer_name"])

        deductions = late_fee + excess_fee + damage_fee
        refund_amt = max(0.0, float(booking["deposit_amount"]) - deductions)

        conn = get_db_connection()
        if conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO inspections (booking_id, pickup_odometer, return_odometer, return_fuel_pct, damage_notes, late_fee, excess_mileage_fee, damage_fee, deposit_refunded, staff_signature, client_signature) "
                "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) "
                "ON DUPLICATE KEY UPDATE return_odometer=%s, return_fuel_pct=%s, late_fee=%s, excess_mileage_fee=%s, damage_fee=%s, deposit_refunded=%s, damage_notes=%s, staff_signature=%s, client_signature=%s",
                (booking["id"], 4120, return_odometer, return_fuel, damage_notes, late_fee, excess_fee, damage_fee, refund_amt, staff_sig, client_sig, return_odometer, return_fuel, late_fee, excess_fee, damage_fee, refund_amt, damage_notes, staff_sig, client_sig)
            )
            deposit_state = "Refunded" if deductions == 0 else "Partially Deducted"
            cursor.execute("UPDATE bookings SET status = 'Completed', deposit_status = %s WHERE id = %s", (deposit_state, booking["id"]))
            if damage_notes.strip():
                cursor.execute("INSERT INTO damage_reports(booking_id,vehicle_id,reported_by,stage,description,estimated_cost) VALUES(%s,%s,%s,'Return',%s,%s)", (booking["id"],booking["vehicle_id"],booking["user_id"],damage_notes,damage_fee))
            if refund_amt > 0:
                settlement_reason = "Security deposit settlement after return inspection"
                cursor.execute("SELECT id FROM refunds WHERE booking_id=%s AND reason=%s LIMIT 1", (booking["id"],settlement_reason))
                existing_settlement = cursor.fetchone()
                if existing_settlement:
                    cursor.execute("UPDATE refunds SET amount=%s,status='Processed',updated_at=NOW() WHERE id=%s", (refund_amt,existing_settlement[0]))
                else:
                    cursor.execute("SELECT id FROM payments WHERE booking_id=%s AND status='Success' ORDER BY id DESC LIMIT 1", (booking["id"],))
                    payment_row = cursor.fetchone()
                    payment_id = payment_row[0] if payment_row else None
                    cursor.execute("INSERT INTO refunds(booking_id,payment_id,user_id,amount,reason,status) VALUES(%s,%s,%s,%s,%s,'Processed')", (booking["id"],payment_id,booking["user_id"],refund_amt,settlement_reason))
            conn.commit()
            create_notification(booking["user_id"],"Return inspection completed",f"Your return inspection for {booking_code} is complete. Deposit status: {deposit_state}.")
            cursor.close()
            conn.close()
        else:
            booking["status"] = "Completed"
            booking["deposit_status"] = "Refunded" if deductions == 0 else "Partially Deducted"

        flash(f"Inspection completed for {booking_code}. Security deposit of ₹{refund_amt:,.0f} released.")
        return redirect(url_for("admin_dashboard"))

    return render_template("admin/inspections.html", booking=booking)


# -----------------------------------------------------------------------------
# DriveFlex customer features: payment ledger, refunds, favourites, loyalty,
# support, reminders, invoices, booking changes, and damage dispute workflow.
# -----------------------------------------------------------------------------
def owned_booking(booking_code, user_id):
    conn = get_db_connection()
    if conn:
        cur = conn.cursor(dictionary=True)
        cur.execute("SELECT b.*,u.full_name AS customer_name,u.email AS customer_email,v.name AS vehicle_name,v.plate_number,v.image_url AS vehicle_image,v.engine_spec,v.horsepower,h.name AS hub_name,h.address AS hub_address FROM bookings b JOIN users u ON u.id=b.user_id JOIN vehicles v ON v.id=b.vehicle_id JOIN hubs h ON h.id=b.pickup_hub_id WHERE b.booking_code=%s AND b.user_id=%s", (booking_code, user_id))
        row = cur.fetchone(); cur.close(); conn.close()
        return row
    return next((b for b in DEMO_BOOKINGS if b["booking_code"] == booking_code and b["user_id"] == user_id), None)


def create_notification(user_id, title, message):
    conn = get_db_connection()
    if not conn:
        return
    cur = conn.cursor()
    cur.execute("INSERT INTO notifications(user_id,title,message) VALUES(%s,%s,%s)", (user_id,title,message))
    conn.commit(); cur.close(); conn.close()


@app.route("/booking/<booking_code>/modify", methods=["GET", "POST"])
@login_required
def modify_booking(booking_code):
    user = session["user"]
    booking = owned_booking(booking_code, user["id"])
    if not booking: abort(404)
    if booking["status"] not in ("Upcoming",):
        flash("Only upcoming bookings can be modified.")
        return redirect(url_for("dashboard_trips"))
    if request.method == "POST":
        try:
            pickup = datetime.fromisoformat(request.form.get("pickup_datetime", ""))
            dropoff = datetime.fromisoformat(request.form.get("dropoff_datetime", ""))
            if pickup < datetime.now() or dropoff <= pickup:
                raise ValueError("Choose future pickup and return times.")
            days = max(1, math.ceil((dropoff-pickup).total_seconds()/86400))
            if days > 60: raise ValueError("Bookings cannot exceed 60 days.")
            conn = get_db_connection()
            if not conn: raise RuntimeError("MySQL is required to modify a booking.")
            cur = conn.cursor(dictionary=True)
            conn.start_transaction()
            cur.execute("SELECT id FROM vehicles WHERE id=%s FOR UPDATE", (booking["vehicle_id"],))
            cur.execute("SELECT booking_code FROM bookings WHERE vehicle_id=%s AND booking_code<>%s AND status IN ('Upcoming','Active') AND pickup_datetime<%s AND dropoff_datetime>%s LIMIT 1", (booking["vehicle_id"],booking_code,dropoff,pickup))
            if cur.fetchone(): raise ValueError("The vehicle is already reserved for part of those dates.")
            cur.execute("SELECT id FROM vehicle_maintenance WHERE vehicle_id=%s AND status IN ('Scheduled','In Progress') AND start_date<DATE(%s) AND COALESCE(end_date,start_date)>=DATE(%s) LIMIT 1", (booking["vehicle_id"],dropoff,pickup))
            if cur.fetchone(): raise ValueError("The vehicle is scheduled for maintenance during those dates.")
            cur.execute("SELECT daily_rate FROM vehicles WHERE id=%s", (booking["vehicle_id"],)); vehicle = cur.fetchone()
            base = float(vehicle["daily_rate"])*days
            addons = (5000 if booking["white_glove_delivery"] else 0)+(12000*days if booking["chauffeur_service"] else 0)+(4500*days if booking["zero_deductible_insurance"] else 0)
            taxable=max(0,base+addons-float(booking["discount_amount"]))
            tax=round(taxable*.18,2); total=round(taxable+tax+float(booking["deposit_amount"]),2)
            delta = round(total - float(booking["total_paid"]), 2)
            cur.execute("SELECT id,status FROM payments WHERE booking_id=%s ORDER BY id DESC LIMIT 1", (booking["id"],))
            last_payment = cur.fetchone()
            cur.execute("UPDATE bookings SET pickup_datetime=%s,dropoff_datetime=%s,days=%s,base_amount=%s,addons_amount=%s,tax_amount=%s,total_paid=%s WHERE booking_code=%s AND user_id=%s", (pickup,dropoff,days,base,addons,tax,total,booking_code,user["id"]))
            if last_payment and last_payment["status"] == "Success" and delta > 0:
                cur.execute("INSERT INTO payments(booking_id,user_id,amount,currency,method,status) VALUES(%s,%s,%s,'INR','Booking adjustment','Pending')", (booking["id"],user["id"],delta))
                cur.execute("UPDATE bookings SET payment_status='Pending' WHERE id=%s", (booking["id"],))
            elif last_payment and last_payment["status"] == "Success" and delta < 0:
                cur.execute("INSERT INTO refunds(booking_id,payment_id,user_id,amount,reason,status) VALUES(%s,%s,%s,%s,'Booking date change adjustment','Requested')", (booking["id"],last_payment["id"],user["id"],abs(delta)))
                cur.execute("UPDATE payments SET status='Refund Pending' WHERE id=%s", (last_payment["id"],))
                cur.execute("UPDATE bookings SET payment_status='Refund Pending' WHERE id=%s", (booking["id"],))
            elif last_payment and last_payment["status"] == "Pending":
                cur.execute("UPDATE payments SET amount=%s WHERE id=%s", (total,last_payment["id"]))
            conn.commit(); cur.close(); conn.close()
            create_notification(user["id"],"Booking modified",f"Your reservation {booking_code} has been updated.")
            flash("Booking dates and price updated successfully.")
            return redirect(url_for("dashboard_trips"))
        except (ValueError, RuntimeError) as exc:
            if 'conn' in locals() and conn: conn.rollback(); cur.close(); conn.close()
            flash(str(exc))
    return render_template("dashboard/modify_booking.html", booking=booking)


@app.route("/payments")
@login_required
def payment_history():
    conn=get_db_connection(); rows=[]
    if conn:
        cur=conn.cursor(dictionary=True)
        cur.execute("SELECT p.*,b.booking_code,v.name vehicle_name FROM payments p JOIN bookings b ON b.id=p.booking_id JOIN vehicles v ON v.id=b.vehicle_id WHERE p.user_id=%s ORDER BY p.created_at DESC",(session['user']['id'],))
        rows=cur.fetchall(); cur.close(); conn.close()
    return render_template("dashboard/records.html",title="Payment History",rows=rows,columns=["transaction_ref","booking_code","vehicle_name","amount","method","status","created_at"])


@app.route("/refunds")
@login_required
def refund_history():
    conn=get_db_connection(); rows=[]
    if conn:
        cur=conn.cursor(dictionary=True)
        cur.execute("SELECT r.*,b.booking_code FROM refunds r JOIN bookings b ON b.id=r.booking_id WHERE r.user_id=%s ORDER BY r.created_at DESC",(session['user']['id'],))
        rows=cur.fetchall(); cur.close(); conn.close()
    return render_template("dashboard/records.html",title="Refund History",rows=rows,columns=["booking_code","amount","reason","status","admin_note","created_at"])


@app.route("/booking/<booking_code>/refund", methods=["POST"])
@login_required
def request_refund(booking_code):
    booking=owned_booking(booking_code,session['user']['id'])
    if not booking: abort(404)
    if booking['status'] != 'Cancelled':
        flash("Refund requests can be made after a booking is cancelled.")
        return redirect(url_for("dashboard_trips"))
    conn=get_db_connection()
    if not conn: flash("Refund requests require MySQL."); return redirect(url_for("dashboard_trips"))
    cur=conn.cursor(dictionary=True)
    cur.execute("SELECT id FROM refunds WHERE booking_id=%s AND status IN ('Requested','Approved','Processed') LIMIT 1",(booking['id'],))
    already=cur.fetchone()
    cur.execute("SELECT id FROM payments WHERE booking_id=%s AND status IN ('Success','Refund Pending') ORDER BY id DESC LIMIT 1",(booking['id'],))
    payment=cur.fetchone()
    if already:
        flash("A refund request is already recorded for this booking.")
    elif not payment:
        flash("No successful payment exists for this booking.")
    else:
        cur.execute("INSERT INTO refunds(booking_id,payment_id,user_id,amount,reason) VALUES(%s,%s,%s,%s,%s)",(booking['id'],payment['id'],session['user']['id'],booking['total_paid'],request.form.get('reason','Customer refund request')[:500]))
        cur.execute("UPDATE payments SET status='Refund Pending' WHERE id=%s",(payment['id'],))
        cur.execute("UPDATE bookings SET payment_status='Refund Pending' WHERE id=%s",(booking['id'],))
        conn.commit(); flash("Refund request submitted for admin approval.")
    cur.close(); conn.close(); return redirect(url_for("refund_history"))


@app.route("/payment/demo/<booking_code>", methods=["POST"])
@login_required
def demo_payment_success(booking_code):
    booking=owned_booking(booking_code,session['user']['id'])
    if not booking: abort(404)
    if booking['status'] == 'Cancelled': abort(400)
    conn=get_db_connection()
    if not conn:
        booking_row=next((b for b in DEMO_BOOKINGS if b['booking_code']==booking_code and b['user_id']==session['user']['id']),None)
        if not booking_row: abort(404)
        booking_row['payment_status']='Paid'; booking_row['transaction_ref']='DEMO-'+booking_code
        flash("Demo payment recorded in temporary memory. No real money was charged.")
        return redirect(url_for("booking_success",booking_code=booking_code))
    cur=conn.cursor(dictionary=True)
    cur.execute("SELECT id,status FROM payments WHERE booking_id=%s AND user_id=%s ORDER BY id DESC LIMIT 1",(booking['id'],session['user']['id']))
    payment=cur.fetchone()
    if payment and payment['status']=='Pending':
        ref="DEMO-"+booking_code
        cur.execute("UPDATE payments SET status='Success',transaction_ref=%s,paid_at=NOW() WHERE id=%s",(ref,payment['id']))
        cur.execute("UPDATE bookings SET payment_status='Paid' WHERE id=%s",(booking['id'],))
        points=max(1,int(float(booking['total_paid'])//100))
        cur.execute("INSERT INTO loyalty_transactions(user_id,points,description) VALUES(%s,%s,%s)",(session['user']['id'],points,f"Demo payment points for {booking_code}"))
        conn.commit(); flash("Demo payment recorded. No real money was charged.")
        create_notification(session['user']['id'],"Payment recorded",f"Demo payment recorded for {booking_code}.")
    else: flash("No pending demo payment was found for this booking.")
    cur.close(); conn.close(); return redirect(url_for("booking_success",booking_code=booking_code))


@app.route("/favorites")
@login_required
def favorites():
    conn=get_db_connection(); rows=[]
    if conn:
        cur=conn.cursor(dictionary=True)
        cur.execute("SELECT v.*,h.name hub_name FROM favorites f JOIN vehicles v ON v.id=f.vehicle_id JOIN hubs h ON h.id=v.hub_id WHERE f.user_id=%s ORDER BY f.created_at DESC",(session['user']['id'],))
        rows=cur.fetchall(); cur.close(); conn.close()
    return render_template("dashboard/favorites.html",vehicles=rows)


@app.route("/favorites/<int:vehicle_id>/toggle",methods=["POST"])
@login_required
def toggle_favorite(vehicle_id):
    conn=get_db_connection()
    if conn:
        cur=conn.cursor(dictionary=True); cur.execute("SELECT id FROM favorites WHERE user_id=%s AND vehicle_id=%s",(session['user']['id'],vehicle_id)); exists=cur.fetchone()
        if exists: cur.execute("DELETE FROM favorites WHERE user_id=%s AND vehicle_id=%s",(session['user']['id'],vehicle_id))
        else: cur.execute("INSERT INTO favorites(user_id,vehicle_id) VALUES(%s,%s)",(session['user']['id'],vehicle_id))
        conn.commit(); cur.close(); conn.close(); flash("Favourite list updated.")
    else: flash("Favourites require MySQL to be enabled.")
    return redirect(request.referrer or url_for("vehicles_list"))


@app.route("/loyalty")
@login_required
def loyalty_points():
    conn=get_db_connection(); rows=[]; points=0
    if conn:
        cur=conn.cursor(dictionary=True); cur.execute("SELECT * FROM loyalty_transactions WHERE user_id=%s ORDER BY created_at DESC",(session['user']['id'],)); rows=cur.fetchall(); points=sum(int(r['points']) for r in rows); cur.close(); conn.close()
    return render_template("dashboard/records.html",title=f"Loyalty Points: {points}",rows=rows,columns=["points","description","created_at"])


@app.route("/support",methods=["GET","POST"])
@login_required
def support_tickets():
    conn=get_db_connection()
    if request.method=='POST' and conn:
        subject=request.form.get('subject','').strip(); message=request.form.get('message','').strip()
        if subject and message:
            cur=conn.cursor(); cur.execute("INSERT INTO support_tickets(user_id,subject,message) VALUES(%s,%s,%s)",(session['user']['id'],subject[:180],message)); conn.commit(); cur.close(); flash("Support ticket created.")
        else: flash("Enter a subject and message.")
        conn.close(); return redirect(url_for('support_tickets'))
    rows=[]
    if conn:
        cur=conn.cursor(dictionary=True); cur.execute("SELECT * FROM support_tickets WHERE user_id=%s ORDER BY created_at DESC",(session['user']['id'],)); rows=cur.fetchall(); cur.close(); conn.close()
    return render_template("dashboard/support.html",rows=rows)


@app.route("/notifications")
@login_required
def customer_notifications():
    conn=get_db_connection(); rows=[]
    if conn:
        cur=conn.cursor(dictionary=True); cur.execute("SELECT * FROM notifications WHERE user_id=%s ORDER BY created_at DESC",(session['user']['id'],)); rows=cur.fetchall(); cur.execute("UPDATE notifications SET is_read=1 WHERE user_id=%s",(session['user']['id'],)); conn.commit(); cur.close(); conn.close()
    return render_template("dashboard/records.html",title="Notifications",rows=rows,columns=["title","message","created_at","is_read"])


@app.route("/invoice/<booking_code>")
@login_required
def download_invoice(booking_code):
    booking=owned_booking(booking_code,session['user']['id'])
    if not booking and session['user'].get('role') in ('admin','staff'): booking=fetch_booking_by_code(booking_code)
    if not booking: abort(404)
    response=make_response(render_template("dashboard/invoice.html",booking=booking))
    response.headers['Content-Disposition']=f'attachment; filename=DriveFlex-Invoice-{booking_code}.html'
    response.headers['Content-Type']='text/html; charset=utf-8'
    return response


@app.route("/booking/<booking_code>/damage",methods=["GET","POST"])
@login_required
def damage_register(booking_code):
    booking=owned_booking(booking_code,session['user']['id'])
    if not booking: abort(404)
    conn=get_db_connection(); reports=[]
    if request.method=='POST' and conn:
        stage=request.form.get('stage'); description=request.form.get('description','').strip()
        if stage not in ('Pickup','Return') or not description: flash("Choose an inspection stage and enter a description.")
        else:
            cur=conn.cursor(); cur.execute("INSERT INTO damage_reports(booking_id,vehicle_id,reported_by,stage,description,photo_url) VALUES(%s,%s,%s,%s,%s,%s)",(booking['id'],booking['vehicle_id'],session['user']['id'],stage,description,request.form.get('photo_url') or None)); conn.commit(); cur.close(); flash("Damage record added.")
        conn.close(); return redirect(url_for('damage_register',booking_code=booking_code))
    if conn:
        cur=conn.cursor(dictionary=True); cur.execute("SELECT * FROM damage_reports WHERE booking_id=%s ORDER BY created_at",(booking['id'],)); reports=cur.fetchall(); cur.close(); conn.close()
    return render_template("dashboard/damage.html",booking=booking,reports=reports)


@app.route("/damage/<int:report_id>/dispute",methods=["POST"])
@login_required
def dispute_damage(report_id):
    conn=get_db_connection()
    if not conn: abort(503)
    cur=conn.cursor(dictionary=True); cur.execute("SELECT d.*,b.booking_code FROM damage_reports d JOIN bookings b ON b.id=d.booking_id WHERE d.id=%s AND b.user_id=%s",(report_id,session['user']['id'])); report=cur.fetchone()
    if not report: cur.close(); conn.close(); abort(404)
    reason=request.form.get('reason','').strip()
    if reason:
        cur.execute("INSERT INTO damage_disputes(damage_report_id,user_id,reason) VALUES(%s,%s,%s)",(report_id,session['user']['id'],reason)); conn.commit(); flash("Damage dispute submitted for review.")
    cur.close(); conn.close(); return redirect(url_for('damage_register',booking_code=report['booking_code']))


@app.route("/review/<booking_code>",methods=["GET","POST"])
@login_required
def submit_review(booking_code):
    booking=owned_booking(booking_code,session['user']['id'])
    if not booking or booking['status']!='Completed': abort(404)
    conn=get_db_connection()
    if request.method=='POST' and conn:
        rating=request.form.get('rating',type=int); review=request.form.get('review_text','').strip()
        if rating not in range(1,6): flash("Choose a rating from 1 to 5.")
        else:
            cur=conn.cursor(); cur.execute("INSERT INTO reviews(user_id,vehicle_id,booking_id,rating,review_text) VALUES(%s,%s,%s,%s,%s)",(session['user']['id'],booking['vehicle_id'],booking['id'],rating,review)); conn.commit(); cur.close(); flash("Review submitted for moderation.")
        conn.close(); return redirect(url_for('dashboard_trips'))
    if conn: conn.close()
    return render_template('dashboard/review.html',booking=booking)


# -----------------------------------------------------------------------------
# Admin operations: bookings, customers/staff, payments/refunds, KYC, damage,
# support, reviews, coupons, pricing, maintenance and revenue reports.
# -----------------------------------------------------------------------------
@app.route("/admin/vehicles/<int:vehicle_id>/edit", methods=["GET", "POST"])
@admin_required
def admin_edit_vehicle(vehicle_id):
    vehicle=fetch_vehicle_by_id(vehicle_id)
    if not vehicle: abort(404)
    if request.method=="POST":
        name=request.form.get("name","").strip(); brand=request.form.get("brand","").strip(); category=request.form.get("category","")
        plate=request.form.get("plate_number","").strip(); hub_id=request.form.get("hub_id",type=int)
        rate=request.form.get("daily_rate",type=float); deposit=request.form.get("security_deposit",type=float)
        engine=request.form.get("engine_spec","").strip(); hp=request.form.get("horsepower",type=int); image=request.form.get("image_url","").strip(); status=request.form.get("status")
        valid_categories=("Supercars","Luxury SUVs","Grand Tourers","Ultra-Luxury Sedans","Chauffeur Elite")
        if (not name or not brand or not plate or hub_id is None or rate is None or deposit is None or not engine or hp is None or not image or rate<=0 or deposit<0 or hp<=0 or category not in valid_categories or status not in ("Available","On Trip","Maintenance","Retired")):
            flash("Complete all vehicle fields with valid values.")
            return render_template("admin/vehicle_edit.html",vehicle=vehicle,hubs=fetch_hubs())
        conn=get_db_connection()
        if conn:
            cur=conn.cursor(); cur.execute("UPDATE vehicles SET name=%s,brand=%s,category=%s,plate_number=%s,hub_id=%s,daily_rate=%s,security_deposit=%s,engine_spec=%s,horsepower=%s,image_url=%s,status=%s WHERE id=%s",(name,brand,category,plate,hub_id,rate,deposit,engine,hp,image,status,vehicle_id)); conn.commit(); cur.close(); conn.close(); flash("Vehicle details updated.")
        else:
            vehicle.update({"name":name,"brand":brand,"category":category,"plate_number":plate,"hub_id":hub_id,"daily_rate":rate,"security_deposit":deposit,"engine_spec":engine,"horsepower":hp,"image_url":image,"status":status})
            flash("Vehicle updated in demo mode.")
        return redirect(url_for("admin_vehicles"))
    return render_template("admin/vehicle_edit.html",vehicle=vehicle,hubs=fetch_hubs())


@app.route("/admin/vehicles/<int:vehicle_id>/update", methods=["POST"])
@admin_required
def admin_update_vehicle(vehicle_id):
    rate=request.form.get("daily_rate",type=float); status=request.form.get("status")
    if not rate or rate<=0 or status not in ("Available","On Trip","Maintenance","Retired"):
        flash("Enter a valid daily rate and vehicle status."); return redirect(url_for("admin_vehicles"))
    conn=get_db_connection()
    if conn:
        cur=conn.cursor(); cur.execute("UPDATE vehicles SET daily_rate=%s,status=%s WHERE id=%s",(rate,status,vehicle_id)); conn.commit(); cur.close(); conn.close(); flash("Vehicle pricing and status updated.")
    return redirect(url_for("admin_vehicles"))


@app.route("/admin/vehicles/<int:vehicle_id>/delete", methods=["POST"])
@admin_required
def admin_delete_vehicle(vehicle_id):
    conn=get_db_connection()
    if conn:
        cur=conn.cursor(dictionary=True); cur.execute("SELECT COUNT(*) n FROM bookings WHERE vehicle_id=%s",(vehicle_id,)); linked=cur.fetchone()['n']
        if linked:
            cur.close(); conn.close(); flash("This vehicle has booking history. Retire it instead of deleting it.")
        else:
            cur.execute("DELETE FROM vehicles WHERE id=%s",(vehicle_id,)); conn.commit(); cur.close(); conn.close(); flash("Vehicle deleted.")
    else:
        DEMO_VEHICLES[:] = [v for v in DEMO_VEHICLES if v['id'] != vehicle_id]
        flash("Vehicle removed from demo fleet.")
    return redirect(url_for("admin_vehicles"))


@app.route("/admin/manage/<section>", methods=["GET", "POST"])
@admin_required
def admin_manage(section):
    configs={
      "customers":("SELECT id,full_name,email,phone,membership_tier,kyc_status,created_at FROM users WHERE role='customer' ORDER BY id DESC",["id","full_name","email","phone","membership_tier","kyc_status"]),
      "staff":("SELECT id,full_name,email,phone,role,created_at FROM users WHERE role='staff' ORDER BY id DESC",["id","full_name","email","phone","role"]),
      "trustplus":("SELECT u.id,u.full_name,u.email,u.membership_tier,COALESCE(SUM(l.points),0) points FROM users u LEFT JOIN loyalty_transactions l ON l.user_id=u.id WHERE u.role='customer' GROUP BY u.id ORDER BY u.id DESC",["id","full_name","email","membership_tier","points"]),
      "payments":("SELECT p.*,b.booking_code FROM payments p JOIN bookings b ON b.id=p.booking_id ORDER BY p.created_at DESC",["id","booking_code","user_id","amount","method","status","transaction_ref","created_at"]),
      "refunds":("SELECT r.*,b.booking_code FROM refunds r JOIN bookings b ON b.id=r.booking_id ORDER BY r.created_at DESC",["id","booking_code","user_id","amount","reason","status","admin_note"]),
      "tickets":("SELECT t.*,u.full_name FROM support_tickets t JOIN users u ON u.id=t.user_id ORDER BY t.created_at DESC",["id","full_name","subject","message","status","admin_reply"]),
      "kyc":("SELECT id,full_name,email,phone,kyc_status,dl_number,dl_expiry,dl_front_path,dl_back_path,id_proof_path FROM users WHERE kyc_status<>'Verified' ORDER BY created_at DESC",["id","full_name","email","phone","kyc_status","dl_number","dl_expiry","dl_front_path","dl_back_path","id_proof_path"]),
      "damage":("SELECT d.*,b.booking_code,u.full_name FROM damage_reports d JOIN bookings b ON b.id=d.booking_id JOIN users u ON u.id=d.reported_by ORDER BY d.created_at DESC",["id","booking_code","full_name","stage","description","estimated_cost"]),
      "disputes":("SELECT x.*,u.full_name FROM damage_disputes x JOIN users u ON u.id=x.user_id ORDER BY x.created_at DESC",["id","damage_report_id","full_name","reason","status","admin_response"]),
      "reviews":("SELECT r.*,u.full_name,v.name vehicle_name FROM reviews r JOIN users u ON u.id=r.user_id JOIN vehicles v ON v.id=r.vehicle_id ORDER BY r.created_at DESC",["id","full_name","vehicle_name","rating","review_text","status"]),
      "coupons":("SELECT * FROM coupons ORDER BY id DESC",["id","code","discount_type","discount_value","valid_until","used_count","is_active"]),
      "maintenance":("SELECT m.*,v.name vehicle_name FROM vehicle_maintenance m JOIN vehicles v ON v.id=m.vehicle_id ORDER BY m.id DESC",["id","vehicle_name","description","start_date","end_date","status","cost"]),
      "vehicles":("SELECT id,name,brand,daily_rate,status FROM vehicles ORDER BY id DESC",["id","name","brand","daily_rate","status"])
    }
    if section not in configs: abort(404)
    conn=get_db_connection()
    if request.method=="POST" and conn:
        cur=conn.cursor(dictionary=True); rid=request.form.get("id",type=int); status=request.form.get("status")
        if section=="refunds" and rid and status in ("Approved","Rejected","Processed"):
            cur.execute("UPDATE refunds SET status=%s,admin_note=%s,updated_at=NOW() WHERE id=%s",(status,request.form.get("admin_note","")[:500],rid))
            if status=="Processed":
                cur.execute("SELECT booking_id,payment_id,amount FROM refunds WHERE id=%s",(rid,)); r=cur.fetchone()
                if r:
                    full_refund = False
                    if r['payment_id']:
                        cur.execute("SELECT amount FROM payments WHERE id=%s",(r['payment_id'],)); paid=cur.fetchone()
                        full_refund = bool(paid and float(r['amount']) >= float(paid['amount']))
                        cur.execute("UPDATE payments SET status=%s WHERE id=%s",('Refunded' if full_refund else 'Success',r['payment_id']))
                    cur.execute("UPDATE bookings SET payment_status=%s WHERE id=%s",('Refunded' if full_refund else 'Paid',r['booking_id']))
        elif section=="payments" and rid and status in ("Pending","Success","Failed","Refund Pending","Refunded"):
            cur.execute("UPDATE payments SET status=%s WHERE id=%s",(status,rid))
            cur.execute("SELECT booking_id FROM payments WHERE id=%s",(rid,)); linked=cur.fetchone()
            if linked: cur.execute("UPDATE bookings SET payment_status=%s WHERE id=%s",(status,linked['booking_id']))
        elif section=="tickets" and rid and status in ("Open","In Progress","Resolved","Closed"):
            cur.execute("UPDATE support_tickets SET status=%s,admin_reply=%s,updated_at=NOW() WHERE id=%s",(status,request.form.get("admin_reply","")[:5000],rid))
        elif section=="kyc" and rid and status in ("Pending","Verified","Rejected"):
            cur.execute("UPDATE users SET kyc_status=%s WHERE id=%s",(status,rid))
        elif section=="reviews" and rid and status in ("Pending","Published","Rejected"):
            cur.execute("UPDATE reviews SET status=%s WHERE id=%s",(status,rid))
        elif section=="disputes" and rid and status in ("Open","Under Review","Accepted","Rejected"):
            cur.execute("UPDATE damage_disputes SET status=%s,admin_response=%s WHERE id=%s",(status,request.form.get("admin_response","")[:5000],rid))
        elif section=="coupons" and rid and request.form.get("is_active") in ("0","1"):
            cur.execute("UPDATE coupons SET is_active=%s WHERE id=%s",(int(request.form.get("is_active")),rid))
        elif section=="vehicles" and rid:
            rate=request.form.get("daily_rate",type=float)
            if rate and rate>0 and status in ("Available","On Trip","Maintenance","Retired"):
                cur.execute("UPDATE vehicles SET daily_rate=%s,status=%s WHERE id=%s",(rate,status,rid))
        elif section=="trustplus" and rid and request.form.get("membership_tier") in ("Standard","Prestige Gold","Black Concierge"):
            cur.execute("UPDATE users SET membership_tier=%s WHERE id=%s AND role='customer'",(request.form.get("membership_tier"),rid))
            delta=request.form.get("points_delta",type=int) or 0
            if delta:
                cur.execute("INSERT INTO loyalty_transactions(user_id,points,description) VALUES(%s,%s,%s)",(rid,delta,request.form.get("description","Admin Trust+ adjustment")[:255]))
        elif section=="staff" and request.form.get("full_name") and request.form.get("email") and len(request.form.get("password", ""))>=8:
            cur.execute("INSERT INTO users(full_name,email,phone,password_hash,role) VALUES(%s,%s,%s,%s,'staff')",(request.form['full_name'],request.form['email'].lower(),request.form.get('phone',''),generate_password_hash(request.form['password'])))
            staff_id=cur.lastrowid; cur.execute("INSERT INTO staff_profiles(user_id,department) VALUES(%s,%s)",(staff_id,request.form.get('department','Operations')))
        elif section=="coupons" and request.form.get("code") and request.form.get("discount_value",type=float)>0:
            cur.execute("INSERT INTO coupons(code,discount_type,discount_value,valid_until,max_uses) VALUES(%s,%s,%s,%s,%s)",(request.form['code'].upper(),request.form.get('discount_type','Percent'),request.form.get('discount_value'),request.form.get('valid_until') or None,request.form.get('max_uses',type=int) or None))
        elif section=="maintenance" and rid and status in ("Scheduled","In Progress","Completed"):
            cur.execute("UPDATE vehicle_maintenance SET status=%s WHERE id=%s",(status,rid))
        elif section=="maintenance" and request.form.get("vehicle_id",type=int) and request.form.get("description") and request.form.get("start_date"):
            cur.execute("SELECT id FROM vehicles WHERE id=%s FOR UPDATE",(request.form['vehicle_id'],))
            if cur.fetchone():
                cur.execute("INSERT INTO vehicle_maintenance(vehicle_id,description,start_date,end_date,cost) VALUES(%s,%s,%s,%s,%s)",(request.form['vehicle_id'],request.form['description'],request.form['start_date'],request.form.get('end_date') or None,request.form.get('cost') or 0))
        conn.commit(); cur.close(); conn.close(); flash("Admin changes saved."); return redirect(url_for('admin_manage',section=section))
    rows=[]; vehicles=[]
    if conn:
        cur=conn.cursor(dictionary=True); cur.execute(configs[section][0]); rows=cur.fetchall()
        if section=="maintenance": cur.execute("SELECT id,name FROM vehicles ORDER BY name"); vehicles=cur.fetchall()
        cur.close(); conn.close()
    return render_template("admin/manage.html",section=section,title=section.title(),rows=rows,columns=configs[section][1],vehicles=vehicles)


@app.route("/admin/booking/<booking_code>/status", methods=["POST"])
@admin_required
def admin_booking_status(booking_code):
    status=request.form.get("status")
    if status not in ("Upcoming","Active","Completed","Cancelled"): abort(400)
    conn=get_db_connection()
    if conn:
        cur=conn.cursor(); cur.execute("UPDATE bookings SET status=%s WHERE booking_code=%s",(status,booking_code)); conn.commit(); cur.close(); conn.close(); flash("Booking status updated.")
    return redirect(url_for("admin_dashboard"))


@app.route("/admin/reports")
@admin_required
def admin_reports():
    conn=get_db_connection(); rows=[]
    if conn:
        cur=conn.cursor(dictionary=True); cur.execute("SELECT DATE_FORMAT(p.paid_at,'%Y-%m') month,COUNT(*) bookings,COALESCE(SUM(p.amount),0) booking_value FROM payments p WHERE p.status='Success' GROUP BY DATE_FORMAT(p.paid_at,'%Y-%m') ORDER BY month DESC LIMIT 12"); rows=cur.fetchall(); cur.close(); conn.close()
    return render_template("admin/reports.html",rows=rows)


@app.route("/uploads/<path:filename>")
@admin_required
def admin_uploaded_document(filename):
    return send_from_directory(app.config["UPLOAD_FOLDER"], filename, as_attachment=True)

@app.route("/admin/booking/<booking_code>/modify", methods=["GET", "POST"])
@admin_required
def admin_modify_booking(booking_code):
    booking=fetch_booking_by_code(booking_code)
    if not booking: abort(404)
    if request.method=="POST":
        try:
            pickup=datetime.fromisoformat(request.form.get("pickup_datetime","")); dropoff=datetime.fromisoformat(request.form.get("dropoff_datetime",""))
            if pickup < datetime.now() or dropoff <= pickup: raise ValueError("Enter valid future dates.")
            days=max(1,math.ceil((dropoff-pickup).total_seconds()/86400))
            if days>60: raise ValueError("Bookings cannot exceed 60 days.")
            conn=get_db_connection()
            if not conn: raise RuntimeError("MySQL is required for admin booking changes.")
            cur=conn.cursor(dictionary=True); conn.start_transaction()
            cur.execute("SELECT id FROM vehicles WHERE id=%s FOR UPDATE",(booking['vehicle_id'],))
            cur.execute("SELECT id FROM bookings WHERE vehicle_id=%s AND booking_code<>%s AND status IN ('Upcoming','Active') AND pickup_datetime<%s AND dropoff_datetime>%s LIMIT 1",(booking['vehicle_id'],booking_code,dropoff,pickup))
            if cur.fetchone(): raise ValueError("The vehicle conflicts with another reservation.")
            cur.execute("SELECT id FROM vehicle_maintenance WHERE vehicle_id=%s AND status IN ('Scheduled','In Progress') AND start_date<DATE(%s) AND COALESCE(end_date,start_date)>=DATE(%s) LIMIT 1",(booking['vehicle_id'],dropoff,pickup))
            if cur.fetchone(): raise ValueError("The vehicle is scheduled for maintenance during those dates.")
            cur.execute("SELECT daily_rate FROM vehicles WHERE id=%s",(booking['vehicle_id'],)); rate=float(cur.fetchone()['daily_rate'])
            base=rate*days
            addons=(5000 if booking['white_glove_delivery'] else 0)+(12000*days if booking['chauffeur_service'] else 0)+(4500*days if booking['zero_deductible_insurance'] else 0)
            taxable=max(0,base+addons-float(booking['discount_amount'])); tax=round(taxable*.18,2); total=round(taxable+tax+float(booking['deposit_amount']),2)
            delta=round(total-float(booking['total_paid']),2)
            cur.execute("UPDATE bookings SET pickup_datetime=%s,dropoff_datetime=%s,days=%s,base_amount=%s,addons_amount=%s,tax_amount=%s,total_paid=%s WHERE booking_code=%s",(pickup,dropoff,days,base,addons,tax,total,booking_code))
            cur.execute("SELECT id,status FROM payments WHERE booking_id=%s ORDER BY id DESC LIMIT 1",(booking['id'],)); pay=cur.fetchone()
            if pay and pay['status']=='Pending': cur.execute("UPDATE payments SET amount=%s WHERE id=%s",(total,pay['id']))
            elif pay and pay['status']=='Success' and delta>0: cur.execute("INSERT INTO payments(booking_id,user_id,amount,currency,method,status) VALUES(%s,%s,%s,'INR','Admin booking adjustment','Pending')",(booking['id'],booking['user_id'],delta)); cur.execute("UPDATE bookings SET payment_status='Pending' WHERE id=%s",(booking['id'],))
            elif pay and pay['status']=='Success' and delta<0: cur.execute("INSERT INTO refunds(booking_id,payment_id,user_id,amount,reason,status) VALUES(%s,%s,%s,%s,'Admin booking adjustment','Requested')",(booking['id'],pay['id'],booking['user_id'],abs(delta))); cur.execute("UPDATE payments SET status='Refund Pending' WHERE id=%s",(pay['id'],)); cur.execute("UPDATE bookings SET payment_status='Refund Pending' WHERE id=%s",(booking['id'],))
            conn.commit(); cur.close(); conn.close(); create_notification(booking['user_id'],'Booking modified',f'Your booking {booking_code} was modified by the DriveFlex team.'); flash("Booking details updated."); return redirect(url_for('admin_dashboard'))
        except (ValueError,RuntimeError) as exc:
            if 'conn' in locals() and conn:
                try: conn.rollback(); cur.close(); conn.close()
                except Exception: pass
            flash(str(exc))
    return render_template('admin/modify_booking.html',booking=booking)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=os.getenv("FLASK_DEBUG", "0") == "1")
