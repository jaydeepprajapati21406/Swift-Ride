"""
SwiftRide — Command Line Interface
Menu-driven MongoDB application (as per assignment task 3)
Uses pymongo to interact with the swiftride_db database
"""

from pymongo import MongoClient
from bson import ObjectId
from datetime import datetime
import os, sys

# ─────────────────────────────────────────
#  Colors for terminal output
# ─────────────────────────────────────────
class C:
    YELLOW = '\033[93m'
    GREEN  = '\033[92m'
    RED    = '\033[91m'
    CYAN   = '\033[96m'
    BOLD   = '\033[1m'
    RESET  = '\033[0m'
    DIM    = '\033[2m'

def clear(): os.system('cls' if os.name == 'nt' else 'clear')

def banner():
    print(f"""
{C.YELLOW}{C.BOLD}
  ╔══════════════════════════════════════════╗
  ║   🚖  SWIFTRIDE TAXI BOOKING SYSTEM     ║
  ║      MongoDB CLI — Assignment Task 3     ║
  ╚══════════════════════════════════════════╝
{C.RESET}""")

def divider(): print(f"{C.DIM}{'─'*50}{C.RESET}")

def success(msg): print(f"\n{C.GREEN}  ✔  {msg}{C.RESET}")
def error(msg):   print(f"\n{C.RED}  ✖  {msg}{C.RESET}")
def info(msg):    print(f"\n{C.CYAN}  ℹ  {msg}{C.RESET}")


# ─────────────────────────────────────────
#  MongoDB Connection
# ─────────────────────────────────────────
try:
    client = MongoClient("mongodb://localhost:27017/", serverSelectionTimeoutMS=3000)
    client.server_info()
    db = client["swiftride_db"]
    bookings = db["bookings"]
    drivers  = db["drivers"]
    print(f"\n{C.GREEN}  ✔  Connected to MongoDB — swiftride_db{C.RESET}")
except Exception as e:
    print(f"\n{C.RED}  ✖  MongoDB not available: {e}{C.RESET}")
    print("     Make sure MongoDB is running: mongod --dbpath /data/db")
    sys.exit(1)


# ══════════════════════════════════════════
#  BOOKING FUNCTIONS
# ══════════════════════════════════════════

def add_booking():
    """INSERT — Create a new taxi booking."""
    print(f"\n{C.YELLOW}{C.BOLD}  ── ADD NEW BOOKING ──{C.RESET}")
    divider()
    name    = input("  Passenger Name  : ").strip()
    phone   = input("  Phone Number    : ").strip()
    pickup  = input("  Pickup Location : ").strip()
    drop    = input("  Drop Location   : ").strip()

    print(f"\n  Vehicle Types: {C.YELLOW}1{C.RESET}=Mini  {C.YELLOW}2{C.RESET}=Sedan  {C.YELLOW}3{C.RESET}=SUV  {C.YELLOW}4{C.RESET}=Auto")
    v_choice = input("  Select Vehicle  : ").strip()
    vehicles = {"1":"Mini","2":"Sedan","3":"SUV","4":"Auto"}
    vehicle  = vehicles.get(v_choice, "Mini")

    try:
        distance = float(input("  Distance (km)   : ").strip())
    except ValueError:
        error("Invalid distance"); return

    # Fare calculation
    fares = {"Mini":(30,10),"Sedan":(50,14),"SUV":(80,20),"Auto":(20,7)}
    base, per_km = fares[vehicle]
    fare = base + distance * per_km

    print(f"\n  {C.CYAN}Estimated Fare: ₹{fare:.0f}{C.RESET}  ({vehicle}, {distance}km)")
    confirm = input("  Confirm booking? (y/n): ").strip().lower()
    if confirm != 'y': info("Booking cancelled."); return

    doc = {
        "passenger_name":  name,
        "phone":           phone,
        "pickup_location": pickup,
        "drop_location":   drop,
        "vehicle_type":    vehicle,
        "distance_km":     distance,
        "fare":            round(fare, 2),
        "status":          "Pending",
        "driver_id":       None,
        "driver_name":     None,
        "created_at":      datetime.utcnow(),
        "updated_at":      datetime.utcnow(),
    }
    result = bookings.insert_one(doc)
    success(f"Booking Created! ID: {result.inserted_id}")


def view_bookings():
    """FIND — View all bookings with optional filter."""
    print(f"\n{C.YELLOW}{C.BOLD}  ── VIEW BOOKINGS ──{C.RESET}")
    divider()
    print(f"  Filter by Status: {C.YELLOW}1{C.RESET}=All  {C.YELLOW}2{C.RESET}=Pending  {C.YELLOW}3{C.RESET}=Confirmed  {C.YELLOW}4{C.RESET}=Completed  {C.YELLOW}5{C.RESET}=Cancelled")
    choice = input("  Select filter   : ").strip()
    status_map = {"2":"Pending","3":"Confirmed","4":"Completed","5":"Cancelled"}
    query = {}
    if choice in status_map:
        query["status"] = status_map[choice]

    results = list(bookings.find(query).sort("created_at", -1).limit(50))

    if not results:
        info("No bookings found."); return

    print(f"\n  {C.BOLD}{'ID':<10} {'PASSENGER':<18} {'VEHICLE':<8} {'FARE':>7}  {'STATUS':<12} {'PICKUP':<20}{C.RESET}")
    divider()
    status_colors = {
        "Pending": C.YELLOW, "Confirmed": C.GREEN,
        "Completed": C.CYAN, "Cancelled": C.RED
    }
    for b in results:
        sid = str(b["_id"])[-8:].upper()
        sc  = status_colors.get(b.get("status",""), C.RESET)
        print(f"  {sid:<10} {b['passenger_name']:<18} {b['vehicle_type']:<8} ₹{b['fare']:>6.0f}  {sc}{b.get('status',''):<12}{C.RESET} {b['pickup_location'][:20]}")

    print(f"\n  {C.DIM}Total: {len(results)} bookings{C.RESET}")


def search_booking():
    """FIND with regex — Search bookings by name or phone."""
    print(f"\n{C.YELLOW}{C.BOLD}  ── SEARCH BOOKING ──{C.RESET}")
    divider()
    term = input("  Enter name or phone: ").strip()
    if not term: return

    results = list(bookings.find({
        "$or": [
            {"passenger_name": {"$regex": term, "$options": "i"}},
            {"phone":          {"$regex": term, "$options": "i"}},
        ]
    }))

    if not results:
        info(f"No bookings found for '{term}'"); return

    for b in results:
        print(f"\n  {C.CYAN}Booking ID : {b['_id']}{C.RESET}")
        print(f"  Passenger  : {b['passenger_name']} ({b['phone']})")
        print(f"  Route      : {b['pickup_location']} → {b['drop_location']}")
        print(f"  Vehicle    : {b['vehicle_type']}  |  Fare: ₹{b['fare']}")
        print(f"  Status     : {b.get('status','N/A')}  |  Driver: {b.get('driver_name','Unassigned')}")
    print()


def update_booking_status():
    """UPDATE — Change booking status."""
    print(f"\n{C.YELLOW}{C.BOLD}  ── UPDATE BOOKING STATUS ──{C.RESET}")
    divider()
    booking_id = input("  Enter Booking ID (last 8 chars): ").strip().upper()

    # Try to find by full ID or partial match
    all_bookings = list(bookings.find({}))
    found = None
    for b in all_bookings:
        if str(b["_id"]).upper().endswith(booking_id) or str(b["_id"]) == booking_id:
            found = b; break

    if not found:
        error(f"Booking '{booking_id}' not found"); return

    print(f"\n  Found: {C.CYAN}{found['passenger_name']}{C.RESET} — {found['pickup_location']} → {found['drop_location']}")
    print(f"  Current Status: {C.YELLOW}{found.get('status')}{C.RESET}")
    print(f"\n  New Status: {C.YELLOW}1{C.RESET}=Pending  {C.YELLOW}2{C.RESET}=Confirmed  {C.YELLOW}3{C.RESET}=Completed  {C.YELLOW}4{C.RESET}=Cancelled")
    s_choice = input("  Select new status: ").strip()
    s_map = {"1":"Pending","2":"Confirmed","3":"Completed","4":"Cancelled"}
    if s_choice not in s_map: error("Invalid choice"); return

    new_status = s_map[s_choice]
    bookings.update_one(
        {"_id": found["_id"]},
        {"$set": {"status": new_status, "updated_at": datetime.utcnow()}}
    )
    success(f"Status updated to '{new_status}'")


def delete_booking_cli():
    """DELETE — Remove a booking."""
    print(f"\n{C.YELLOW}{C.BOLD}  ── DELETE BOOKING ──{C.RESET}")
    divider()
    booking_id = input("  Enter Booking ID (last 8 chars): ").strip().upper()

    all_bookings = list(bookings.find({}))
    found = None
    for b in all_bookings:
        if str(b["_id"]).upper().endswith(booking_id):
            found = b; break

    if not found: error("Booking not found"); return

    print(f"\n  Found: {C.RED}{found['passenger_name']}{C.RESET} — {found['pickup_location']} → {found['drop_location']}")
    confirm = input(f"  {C.RED}Permanently delete this booking? (yes/no): {C.RESET}").strip().lower()
    if confirm != "yes": info("Deletion cancelled."); return

    bookings.delete_one({"_id": found["_id"]})
    success("Booking permanently deleted.")


# ══════════════════════════════════════════
#  DRIVER FUNCTIONS
# ══════════════════════════════════════════

def add_driver_cli():
    """INSERT — Add a new driver."""
    print(f"\n{C.YELLOW}{C.BOLD}  ── ADD DRIVER ──{C.RESET}")
    divider()
    name    = input("  Driver Name     : ").strip()
    phone   = input("  Phone Number    : ").strip()
    plate   = input("  License Plate   : ").strip().upper()
    print(f"  Vehicle: {C.YELLOW}1{C.RESET}=Mini  {C.YELLOW}2{C.RESET}=Sedan  {C.YELLOW}3{C.RESET}=SUV  {C.YELLOW}4{C.RESET}=Auto")
    v_choice = input("  Select Vehicle  : ").strip()
    vehicles = {"1":"Mini","2":"Sedan","3":"SUV","4":"Auto"}
    vehicle  = vehicles.get(v_choice, "Sedan")

    # Duplicate check
    if drivers.find_one({"license_plate": plate}):
        error(f"License plate {plate} already registered"); return

    doc = {
        "name":          name,
        "phone":         phone,
        "vehicle_type":  vehicle,
        "license_plate": plate,
        "is_available":  True,
        "rating":        5.0,
        "total_trips":   0,
        "joined_at":     datetime.utcnow(),
    }
    result = drivers.insert_one(doc)
    success(f"Driver Added! ID: {result.inserted_id}")


def view_drivers_cli():
    """FIND — List all drivers."""
    print(f"\n{C.YELLOW}{C.BOLD}  ── ALL DRIVERS ──{C.RESET}")
    divider()
    all_drivers = list(drivers.find({}).sort("name", 1))
    if not all_drivers: info("No drivers registered."); return

    print(f"  {C.BOLD}{'NAME':<18} {'VEHICLE':<8} {'PLATE':<14} {'RATING':>6}  STATUS{C.RESET}")
    divider()
    for d in all_drivers:
        avail = f"{C.GREEN}Available{C.RESET}" if d.get("is_available") else f"{C.RED}Busy{C.RESET}"
        print(f"  {d['name']:<18} {d['vehicle_type']:<8} {d['license_plate']:<14} ⭐{d.get('rating',5.0):.1f}    {avail}")
    print(f"\n  {C.DIM}Total: {len(all_drivers)} drivers{C.RESET}")


# ══════════════════════════════════════════
#  ANALYTICS (Aggregation)
# ══════════════════════════════════════════

def show_analytics():
    """Aggregation pipeline — show statistics."""
    print(f"\n{C.YELLOW}{C.BOLD}  ── ANALYTICS & REPORTS ──{C.RESET}")
    divider()

    # Total counts by status
    pipeline = [{"$group": {"_id": "$status", "count": {"$sum": 1}, "revenue": {"$sum": "$fare"}}}]
    results  = list(bookings.aggregate(pipeline))

    total_bookings = sum(r["count"] for r in results)
    total_revenue  = sum(r["revenue"] for r in results)

    print(f"\n  {C.BOLD}BOOKING STATUS SUMMARY{C.RESET}")
    divider()
    status_colors = {"Pending":C.YELLOW,"Confirmed":C.GREEN,"Completed":C.CYAN,"Cancelled":C.RED}
    for r in results:
        c = status_colors.get(r["_id"], C.RESET)
        bar = "█" * min(int(r["count"]), 30)
        print(f"  {c}{r['_id']:<12}{C.RESET} {bar} {r['count']} (₹{r['revenue']:.0f})")

    print(f"\n  {C.BOLD}Total Bookings : {total_bookings}{C.RESET}")
    print(f"  {C.BOLD}Total Revenue  : {C.YELLOW}₹{total_revenue:.2f}{C.RESET}")

    # Vehicle breakdown
    v_pipeline = [
        {"$group": {"_id": "$vehicle_type", "count": {"$sum": 1}, "revenue": {"$sum": "$fare"}}},
        {"$sort": {"count": -1}}
    ]
    v_results = list(bookings.aggregate(v_pipeline))
    print(f"\n  {C.BOLD}VEHICLE TYPE BREAKDOWN{C.RESET}")
    divider()
    for v in v_results:
        avg = v["revenue"] / v["count"] if v["count"] else 0
        print(f"  {C.CYAN}{v['_id']:<10}{C.RESET}  {v['count']} rides   Total: ₹{v['revenue']:.0f}   Avg: ₹{avg:.0f}")

    # Driver count
    total_drivers  = drivers.count_documents({})
    avail_drivers  = drivers.count_documents({"is_available": True})
    print(f"\n  {C.BOLD}DRIVERS: {total_drivers} total, {avail_drivers} available{C.RESET}")


# ══════════════════════════════════════════
#  MAIN MENU
# ══════════════════════════════════════════

def main_menu():
    while True:
        clear()
        banner()
        print(f"""  {C.YELLOW}BOOKINGS{C.RESET}
  {C.BOLD}1.{C.RESET} Add New Booking
  {C.BOLD}2.{C.RESET} View All Bookings
  {C.BOLD}3.{C.RESET} Search Booking
  {C.BOLD}4.{C.RESET} Update Booking Status
  {C.BOLD}5.{C.RESET} Delete Booking

  {C.YELLOW}DRIVERS{C.RESET}
  {C.BOLD}6.{C.RESET} Add Driver
  {C.BOLD}7.{C.RESET} View All Drivers

  {C.YELLOW}REPORTS{C.RESET}
  {C.BOLD}8.{C.RESET} Analytics Dashboard

  {C.RED}{C.BOLD}0.{C.RESET} Exit
""")
        divider()
        choice = input(f"  {C.YELLOW}Enter choice: {C.RESET}").strip()

        if   choice == "1": add_booking()
        elif choice == "2": view_bookings()
        elif choice == "3": search_booking()
        elif choice == "4": update_booking_status()
        elif choice == "5": delete_booking_cli()
        elif choice == "6": add_driver_cli()
        elif choice == "7": view_drivers_cli()
        elif choice == "8": show_analytics()
        elif choice == "0":
            print(f"\n{C.YELLOW}  Goodbye! Safe travels 🚖{C.RESET}\n")
            sys.exit(0)
        else:
            error("Invalid choice")

        input(f"\n  {C.DIM}Press Enter to continue...{C.RESET}")


if __name__ == "__main__":
    main_menu()
