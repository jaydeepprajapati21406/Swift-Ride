"""
SwiftRide - Taxi Booking Management System
Backend: Flask + PyMongo (MongoDB)
Assignment: Advanced Database with MongoDB
Course Code: 4040233206
Silver Oak College of Computer Application
"""

from flask import Flask, request, jsonify, render_template
from flask_cors import CORS
from pymongo import MongoClient
from bson import ObjectId
from bson.errors import InvalidId
from datetime import datetime, date
import re

app = Flask(__name__)
CORS(app)  # Allow frontend to connect

# ─────────────────────────────────────────
#  MongoDB Connection
# ─────────────────────────────────────────
try:
    client = MongoClient("mongodb://localhost:27017/", serverSelectionTimeoutMS=3000)
    client.server_info()  # Test connection
    db = client["swiftride_db"]
    print("✅ Connected to MongoDB — swiftride_db")
except Exception as e:
    print(f"❌ MongoDB Connection Failed: {e}")
    db = None

# Collections
def get_bookings():  return db["bookings"]
def get_drivers():   return db["drivers"]
def get_users():     return db["users"]


# ─────────────────────────────────────────
#  Helpers
# ─────────────────────────────────────────
def serialize(doc):
    """Convert MongoDB document to JSON-serializable dict."""
    if doc is None:
        return None
    doc["_id"] = str(doc["_id"])
    if "driver_id" in doc and doc["driver_id"]:
        doc["driver_id"] = str(doc["driver_id"])
    return doc

def bad_request(msg, code=400):
    return jsonify({"success": False, "error": msg}), code

def no_db():
    return jsonify({"success": False, "error": "Database not connected"}), 503


# ─────────────────────────────────────────
#  SERVE FRONTEND
# ─────────────────────────────────────────
@app.route("/")
def index():
    return render_template("index.html")


# ═══════════════════════════════════════════
#  BOOKINGS CRUD
# ═══════════════════════════════════════════

@app.route("/api/bookings", methods=["GET"])
def get_all_bookings():
    """List bookings with optional filter by status and search."""
    if db is None: return no_db()
    query = {}
    status = request.args.get("status")
    search = request.args.get("search", "").strip()

    if status:
        query["status"] = status
    if search:
        query["$or"] = [
            {"passenger_name": {"$regex": search, "$options": "i"}},
            {"phone":           {"$regex": search, "$options": "i"}},
            {"pickup_location": {"$regex": search, "$options": "i"}},
        ]

    bookings = list(get_bookings().find(query).sort("created_at", -1).limit(200))
    return jsonify({"success": True, "bookings": [serialize(b) for b in bookings]})


@app.route("/api/bookings", methods=["POST"])
def create_booking():
    """Create a new booking."""
    if db is None: return no_db()
    data = request.get_json(silent=True) or {}

    # Validation
    required = ["passenger_name", "phone", "pickup_location", "drop_location", "vehicle_type", "fare"]
    for field in required:
        if not data.get(field):
            return bad_request(f"Missing field: {field}")

    booking = {
        "passenger_name":  data["passenger_name"].strip(),
        "phone":           data["phone"].strip(),
        "pickup_location": data["pickup_location"].strip(),
        "drop_location":   data["drop_location"].strip(),
        "vehicle_type":    data["vehicle_type"],
        "distance_km":     float(data.get("distance_km", 0)),
        "fare":            round(float(data["fare"]), 2),
        "status":          "Pending",
        "driver_id":       None,
        "driver_name":     None,
        "created_at":      datetime.utcnow(),
        "updated_at":      datetime.utcnow(),
    }

    result = get_bookings().insert_one(booking)
    return jsonify({"success": True, "booking_id": str(result.inserted_id)}), 201


@app.route("/api/bookings/<booking_id>", methods=["GET"])
def get_booking(booking_id):
    """Get a single booking by ID."""
    if db is None: return no_db()
    try:
        booking = get_bookings().find_one({"_id": ObjectId(booking_id)})
        if not booking: return bad_request("Booking not found", 404)
        return jsonify({"success": True, "booking": serialize(booking)})
    except InvalidId:
        return bad_request("Invalid booking ID")


@app.route("/api/bookings/<booking_id>", methods=["PUT"])
def update_booking(booking_id):
    """Update booking status and/or driver."""
    if db is None: return no_db()
    data = request.get_json(silent=True) or {}

    valid_statuses = ["Pending", "Confirmed", "Completed", "Cancelled"]
    updates = {"updated_at": datetime.utcnow()}

    if "status" in data:
        if data["status"] not in valid_statuses:
            return bad_request(f"Invalid status. Choose from: {valid_statuses}")
        updates["status"] = data["status"]

    if "driver_id" in data:
        if data["driver_id"]:
            try:
                driver = get_drivers().find_one({"_id": ObjectId(data["driver_id"])})
                if driver:
                    updates["driver_id"] = str(data["driver_id"])
                    updates["driver_name"] = driver["name"]
                else:
                    return bad_request("Driver not found", 404)
            except InvalidId:
                return bad_request("Invalid driver ID")
        else:
            updates["driver_id"] = None
            updates["driver_name"] = None

    try:
        result = get_bookings().update_one(
            {"_id": ObjectId(booking_id)},
            {"$set": updates}
        )
        if result.matched_count == 0:
            return bad_request("Booking not found", 404)
        return jsonify({"success": True, "modified": result.modified_count})
    except InvalidId:
        return bad_request("Invalid booking ID")


@app.route("/api/bookings/<booking_id>", methods=["DELETE"])
def delete_booking(booking_id):
    """Delete a booking."""
    if db is None: return no_db()
    try:
        result = get_bookings().delete_one({"_id": ObjectId(booking_id)})
        if result.deleted_count == 0:
            return bad_request("Booking not found", 404)
        return jsonify({"success": True, "message": "Booking deleted"})
    except InvalidId:
        return bad_request("Invalid booking ID")


# ═══════════════════════════════════════════
#  DRIVERS CRUD
# ═══════════════════════════════════════════

@app.route("/api/drivers", methods=["GET"])
def get_all_drivers():
    """List all drivers."""
    if db is None: return no_db()
    drivers = list(get_drivers().find({}).sort("name", 1))
    return jsonify({"success": True, "drivers": [serialize(d) for d in drivers]})


@app.route("/api/drivers", methods=["POST"])
def add_driver():
    """Register a new driver."""
    if db is None: return no_db()
    data = request.get_json(silent=True) or {}

    required = ["name", "phone", "vehicle_type", "license_plate"]
    for field in required:
        if not data.get(field):
            return bad_request(f"Missing field: {field}")

    # Check duplicate license plate
    existing = get_drivers().find_one({"license_plate": data["license_plate"].upper()})
    if existing:
        return bad_request("License plate already registered")

    driver = {
        "name":          data["name"].strip(),
        "phone":         data["phone"].strip(),
        "vehicle_type":  data["vehicle_type"],
        "license_plate": data["license_plate"].upper().strip(),
        "is_available":  True,
        "rating":        5.0,
        "total_trips":   0,
        "joined_at":     datetime.utcnow(),
    }
    result = get_drivers().insert_one(driver)
    return jsonify({"success": True, "driver_id": str(result.inserted_id)}), 201


@app.route("/api/drivers/<driver_id>", methods=["DELETE"])
def remove_driver(driver_id):
    """Remove a driver."""
    if db is None: return no_db()
    try:
        result = get_drivers().delete_one({"_id": ObjectId(driver_id)})
        if result.deleted_count == 0:
            return bad_request("Driver not found", 404)
        return jsonify({"success": True, "message": "Driver removed"})
    except InvalidId:
        return bad_request("Invalid driver ID")


# ═══════════════════════════════════════════
#  DASHBOARD / ANALYTICS  (Aggregation Pipeline)
# ═══════════════════════════════════════════

@app.route("/api/dashboard", methods=["GET"])
def get_dashboard():
    """Return aggregated statistics for the dashboard."""
    if db is None: return no_db()

    # ── Booking counts by status ──
    pipeline_status = [
        {"$group": {"_id": "$status", "count": {"$sum": 1}}}
    ]
    status_counts = {r["_id"]: r["count"] for r in get_bookings().aggregate(pipeline_status)}

    # ── Total revenue ──
    pipeline_revenue = [
        {"$group": {"_id": None, "total": {"$sum": "$fare"}}}
    ]
    rev_result = list(get_bookings().aggregate(pipeline_revenue))
    total_revenue = rev_result[0]["total"] if rev_result else 0

    # ── Today's revenue ──
    today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    pipeline_today = [
        {"$match": {"created_at": {"$gte": today_start}}},
        {"$group": {"_id": None, "total": {"$sum": "$fare"}}}
    ]
    today_result = list(get_bookings().aggregate(pipeline_today))
    today_revenue = today_result[0]["total"] if today_result else 0

    # ── Vehicle stats ──
    pipeline_vehicles = [
        {"$group": {
            "_id": "$vehicle_type",
            "count":   {"$sum": 1},
            "revenue": {"$sum": "$fare"}
        }},
        {"$sort": {"count": -1}}
    ]
    vehicle_stats = list(get_bookings().aggregate(pipeline_vehicles))

    # ── Driver count ──
    total_drivers = get_drivers().count_documents({})
    available_drivers = get_drivers().count_documents({"is_available": True})

    return jsonify({
        "success":          True,
        "total_bookings":   sum(status_counts.values()),
        "pending":          status_counts.get("Pending", 0),
        "confirmed":        status_counts.get("Confirmed", 0),
        "completed":        status_counts.get("Completed", 0),
        "cancelled":        status_counts.get("Cancelled", 0),
        "total_revenue":    round(total_revenue, 2),
        "today_revenue":    round(today_revenue, 2),
        "total_drivers":    total_drivers,
        "available_drivers": available_drivers,
        "vehicle_stats":    vehicle_stats,
    })


# ═══════════════════════════════════════════
#  SEED SAMPLE DATA  (for demo/testing)
# ═══════════════════════════════════════════

@app.route("/api/seed", methods=["POST"])
def seed_data():
    """Insert sample data for testing. Call once."""
    if db is None: return no_db()

    # Sample Drivers
    sample_drivers = [
        {"name": "Ramesh Patel",  "phone": "+91 98765 43210", "vehicle_type": "Sedan", "license_plate": "GJ01AB1234", "is_available": True, "rating": 4.8, "total_trips": 142, "joined_at": datetime.utcnow()},
        {"name": "Suresh Shah",   "phone": "+91 87654 32109", "vehicle_type": "SUV",   "license_plate": "GJ05CD5678", "is_available": True, "rating": 4.6, "total_trips": 89,  "joined_at": datetime.utcnow()},
        {"name": "Mukesh Joshi",  "phone": "+91 76543 21098", "vehicle_type": "Mini",  "license_plate": "GJ01EF9012", "is_available": False,"rating": 4.9, "total_trips": 310, "joined_at": datetime.utcnow()},
        {"name": "Dinesh Kumar",  "phone": "+91 65432 10987", "vehicle_type": "Auto",  "license_plate": "GJ06GH3456", "is_available": True, "rating": 4.5, "total_trips": 55,  "joined_at": datetime.utcnow()},
    ]
    driver_ids = get_drivers().insert_many(sample_drivers).inserted_ids

    # Sample Bookings
    sample_bookings = [
        {"passenger_name": "Aarav Mehta",   "phone": "+91 91234 56789", "pickup_location": "Satellite, Ahmedabad", "drop_location": "Airport, Ahmedabad", "vehicle_type": "Sedan", "distance_km": 18, "fare": 302, "status": "Completed", "driver_id": str(driver_ids[0]), "driver_name": "Ramesh Patel", "created_at": datetime.utcnow(), "updated_at": datetime.utcnow()},
        {"passenger_name": "Priya Singh",   "phone": "+91 82345 67890", "pickup_location": "Bopal, Ahmedabad",     "drop_location": "CG Road, Ahmedabad",  "vehicle_type": "Mini",  "distance_km": 12, "fare": 150, "status": "Confirmed", "driver_id": str(driver_ids[2]), "driver_name": "Mukesh Joshi", "created_at": datetime.utcnow(), "updated_at": datetime.utcnow()},
        {"passenger_name": "Rohan Desai",   "phone": "+91 73456 78901", "pickup_location": "Maninagar",           "drop_location": "Naroda",               "vehicle_type": "Auto",  "distance_km": 8,  "fare": 76,  "status": "Pending",   "driver_id": None, "driver_name": None, "created_at": datetime.utcnow(), "updated_at": datetime.utcnow()},
        {"passenger_name": "Nisha Patel",   "phone": "+91 64567 89012", "pickup_location": "Navrangpura",         "drop_location": "Vastrapur",            "vehicle_type": "SUV",   "distance_km": 5,  "fare": 180, "status": "Pending",   "driver_id": None, "driver_name": None, "created_at": datetime.utcnow(), "updated_at": datetime.utcnow()},
        {"passenger_name": "Raj Sharma",    "phone": "+91 55678 90123", "pickup_location": "Thaltej",             "drop_location": "GIFT City",            "vehicle_type": "Sedan", "distance_km": 25, "fare": 400, "status": "Cancelled", "driver_id": None, "driver_name": None, "created_at": datetime.utcnow(), "updated_at": datetime.utcnow()},
        {"passenger_name": "Kavya Modi",    "phone": "+91 46789 01234", "pickup_location": "Paldi",               "drop_location": "Drive-In Road",        "vehicle_type": "Mini",  "distance_km": 9,  "fare": 120, "status": "Completed", "driver_id": str(driver_ids[0]), "driver_name": "Ramesh Patel", "created_at": datetime.utcnow(), "updated_at": datetime.utcnow()},
    ]
    get_bookings().insert_many(sample_bookings)

    return jsonify({"success": True, "message": f"Seeded {len(sample_drivers)} drivers and {len(sample_bookings)} bookings"})


# ─────────────────────────────────────────
if __name__ == "__main__":
    print("=" * 50)
    print("  SwiftRide Taxi Booking System")
    print("  Flask + MongoDB Backend")
    print("  Running on: http://localhost:5000")
    print("=" * 50)
    app.run(debug=True, port=5000)
