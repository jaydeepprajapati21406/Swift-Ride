# 🚖 SwiftRide — Taxi Booking Management System

**Course:** Advanced Database with MongoDB | Code: 4040233206
**College:** Silver Oak College of Computer Application — BCA Sem 4

---

## 📁 Project Structure

```
taxi_booking/
├── app.py              ← Flask REST API (Web Backend)
├── cli.py              ← Menu-driven CLI app (Assignment Task 3)
├── requirements.txt    ← Python dependencies
├── README.md           ← This file
└── templates/
    └── index.html      ← Frontend (HTML + CSS + JS)
```

---

## ⚙️ Setup Instructions

### Step 1 — Install MongoDB
Download from: https://www.mongodb.com/try/download/community
Start MongoDB service: `mongod --dbpath /data/db`

### Step 2 — Install Python Dependencies
```bash
pip install -r requirements.txt
```
Or individually:
```bash
pip install flask flask-cors pymongo
```

### Step 3A — Run Web App (Flask + HTML)
```bash
python app.py
```
Open browser: **http://localhost:5000**

Seed sample data (first time only):
```bash
curl -X POST http://localhost:5000/api/seed
```

### Step 3B — Run CLI App (Assignment Task 3)
```bash
python cli.py
```

---

## 🗄️ MongoDB Collections

### `swiftride_db.bookings`
```json
{
  "_id": ObjectId,
  "passenger_name": "Aarav Mehta",
  "phone": "+91 91234 56789",
  "pickup_location": "Satellite, Ahmedabad",
  "drop_location": "Airport, Ahmedabad",
  "vehicle_type": "Sedan",
  "distance_km": 18,
  "fare": 302.0,
  "status": "Pending | Confirmed | Completed | Cancelled",
  "driver_id": ObjectId | null,
  "driver_name": "Ramesh Patel" | null,
  "created_at": ISODate,
  "updated_at": ISODate
}
```

### `swiftride_db.drivers`
```json
{
  "_id": ObjectId,
  "name": "Ramesh Patel",
  "phone": "+91 98765 43210",
  "vehicle_type": "Sedan",
  "license_plate": "GJ01AB1234",
  "is_available": true,
  "rating": 4.8,
  "total_trips": 142,
  "joined_at": ISODate
}
```

---

## 🔌 REST API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/bookings` | List all bookings |
| POST | `/api/bookings` | Create booking |
| GET | `/api/bookings/:id` | Get single booking |
| PUT | `/api/bookings/:id` | Update status/driver |
| DELETE | `/api/bookings/:id` | Delete booking |
| GET | `/api/drivers` | List all drivers |
| POST | `/api/drivers` | Add driver |
| DELETE | `/api/drivers/:id` | Remove driver |
| GET | `/api/dashboard` | Analytics stats |
| POST | `/api/seed` | Insert sample data |

---

## 🧩 MongoDB Concepts Used

- **CRUD** — Create, Read, Update, Delete operations
- **Aggregation Pipeline** — `$group`, `$match`, `$sort` for analytics
- **Regex Queries** — `$regex` for search functionality
- **Sorting & Limiting** — `.sort()`, `.limit()` on queries
- **ObjectId** — MongoDB's native unique identifier
- **Indexing** — Can add indexes on `status`, `passenger_name`
- **Collections** — Separate `bookings` and `drivers` collections
- **PyMongo** — Python driver for MongoDB

---

## 💡 Fare Calculation

| Vehicle | Base Fare | Per KM |
|---------|-----------|--------|
| Mini    | ₹30       | ₹10    |
| Sedan   | ₹50       | ₹14    |
| SUV     | ₹80       | ₹20    |
| Auto    | ₹20       | ₹7     |

**Formula:** `Fare = Base + (Distance × Per_KM)`

---

## 📊 Dashboard Analytics (MongoDB Aggregation)

```python
# Status breakdown with revenue
pipeline = [
    {"$group": {
        "_id": "$status",
        "count": {"$sum": 1},
        "revenue": {"$sum": "$fare"}
    }}
]
```

---

*Assignment by Silver Oak College of Computer Application*
*Course: Advanced Database with MongoDB (4040233206)*
