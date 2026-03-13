print("[AGRILINK] Flask app.py is running!")
from flask import Flask, render_template, request, redirect, url_for, session, g, flash, jsonify
from werkzeug.security import check_password_hash, generate_password_hash
import sqlite3
import os
from datetime import datetime, timedelta
from flask_mail import Mail, Message
import os, time
from werkzeug.utils import secure_filename




UPLOAD_FOLDER = "static/uploads/produce/"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif"}

# ======================================================
# 🌾 Flask App Configuration
# ======================================================
app = Flask(__name__)
app.secret_key = "agrilink_secret_key"
DATABASE = "database.db"
# ======================================
# 📧 Email Configuration
# ======================================
# ======================================
# 📧 Email Configuration (FULLY FIXED)
# ======================================
app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True

# Your Gmail (same for login & sender)
app.config['MAIL_USERNAME'] = 'agrilinkservicesorg@gmail.com'

# 16-digit Gmail App Password (NO SPACES!)
app.config['MAIL_PASSWORD'] = 'lbjekzfelktvexmh'   # <-- FIXED

# Sender email must MATCH MAIL_USERNAME
app.config['MAIL_DEFAULT_SENDER'] = 'agrilinkservicesorg@gmail.com'

mail = Mail(app)


mail = Mail(app)

# Session configuration
app.config['SESSION_COOKIE_SECURE'] = False
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(seconds=1800)  # 30 minutes
app.config['SESSION_COOKIE_HTTPONLY'] = True

# Force debug mode ON
app.debug = True
app.config['DEBUG'] = True
app.config['PROPAGATE_EXCEPTIONS'] = True

import logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

# ======================================================
# 🧱 Database Connection Helper
# ======================================================
def get_db():
    try:
        if "db" not in g:
            # Check if database file exists
            if not os.path.exists(DATABASE):
                logger.error(f"Database file not found: {DATABASE}")
                init_db()
                logger.info("Database initialized")
            
            g.db = sqlite3.connect(DATABASE)
            g.db.row_factory = sqlite3.Row
            
            # Verify that Users table exists
            cursor = g.db.cursor()
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='Users'")
            if not cursor.fetchone():
                logger.error("Users table not found in database")
                init_db()
                logger.info("Database re-initialized")
        return g.db
    except Exception as e:
        logger.error(f"Database connection error: {str(e)}", exc_info=True)
        raise

#sender email function
def send_email(to, subject, body):
    try:
        print("=== EMAIL DEBUG ===")
        print("TO:", to)
        print("SUBJECT:", subject)
        print("====================")

        msg = Message(subject, recipients=[to])
        msg.body = body
        mail.send(msg)

        print("EMAIL SENT SUCCESSFULLY!")
    except Exception as e:
        print("EMAIL ERROR:", e)



@app.teardown_appcontext
def close_db(exception):
    db = g.pop("db", None)
    if db is not None:
        db.close()

def get_db_connection():
    """
    Return a direct sqlite3.Connection (not stored on the app context).
    This mirrors the behavior expected by parts of the code that call
    get_db_connection() instead of get_db().
    """
    # Ensure database file exists (init if missing)
    if not os.path.exists(DATABASE):
        logger.warning(f"Database file not found when opening direct connection: {DATABASE}. Initializing DB.")
        init_db()
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

# ======================================================
# 🔧 Initialize Database Command
# ======================================================
def init_db():
    # If database exists, delete it first
    if os.path.exists(DATABASE):
        os.remove(DATABASE)
        logger.info(f"Removed existing database: {DATABASE}")
    
    # Create a new database and initialize schema
    conn = sqlite3.connect(DATABASE)
    try:
        with open("schema.sql", mode="r", encoding="utf-8") as f:
            conn.executescript(f.read())
        conn.commit()
        logger.info("Created new database with schema")
    finally:
        conn.close()

@app.cli.command("init-db")
def init_db_command():
    init_db()
    print("✅ Database initialized successfully!")

# ======================================================
# 🏠 Home Page
# ======================================================
@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        phone = request.form["phone"]
        password = request.form["password"]

        db = get_db()
        user = db.execute(
            "SELECT * FROM Users WHERE Phone=?", (phone,)
        ).fetchone()

        if user:
            # Check password (support both hashed and plain)
            try:
                password_matches = check_password_hash(user["Password"], password)
            except Exception:
                password_matches = user["Password"] == password

            if password_matches:
                session.clear()
                session["user_id"] = user["UserID"]
                session["name"] = user["Name"]
                session.permanent = True

                # Determine role by checking if farmer or buyer
                farmer = db.execute(
                    "SELECT FarmerID FROM Farmers WHERE UserID=?", (user["UserID"],)
                ).fetchone()
                buyer = db.execute(
                    "SELECT BuyerID FROM Buyers WHERE UserID=?", (user["UserID"],)
                ).fetchone()

                if farmer:
                    session["role"] = "farmer"
                    return redirect(url_for("farmer_dashboard"))
                elif buyer:
                    session["role"] = "buyer"
                    return redirect(url_for("buyer_dashboard"))
            else:
                return render_template("index.html", error="Invalid phone or password!")
        else:
            return render_template("index.html", error="Invalid phone or password!")

    return render_template("index.html")




# ======================================================
# 🧍 Register Page
# ======================================================
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        try:
            name = request.form["name"].strip()
            phone = request.form["phone"].strip()
            email = request.form.get("email", "").strip()
            aadhar = request.form.get("aadhar", "").strip()
            location = request.form["location"].strip()
            password = request.form["password"]
            role = request.form["role"]

            # Email required for buyers
            if role == "Buyer" and not email:
                flash("Email is required for buyers!", "error")
                return render_template("register.html")

            if not phone.isdigit() or len(phone) != 10:
                flash("Phone number must be 10 digits", "error")
                return render_template("register.html")

            if aadhar and (not aadhar.isdigit() or len(aadhar) != 12):
                flash("Aadhar number must be 12 digits", "error")
                return render_template("register.html")

            if len(password) < 6:
                flash("Password must be at least 6 characters", "error")
                return render_template("register.html")

            if not name.replace(" ", "").isalpha():
                flash("Name can only contain letters and spaces", "error")
                return render_template("register.html")

            if role not in ["Farmer", "Buyer"]:
                flash("Invalid role selected", "error")
                return render_template("register.html")

            db = get_db()

            # CHECK UNIQUE PHONE
            existing = db.execute(
                "SELECT * FROM Users WHERE Phone=?", (phone,)
            ).fetchone()

            if existing:
                flash("Phone number already registered!", "error")
                return render_template("register.html")

            # HASH PASSWORD
            hashed_password = generate_password_hash(password)

            # INSERT USER
            cursor = db.execute("""
                INSERT INTO Users (Name, Email, Phone, Password, Role, Location, Aadhar)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (name.title(), email, phone, hashed_password, role, location, aadhar))

            user_id = cursor.lastrowid

            # INSERT ROLE TABLE ENTRY
            if role == "Farmer":
                db.execute("INSERT INTO Farmers (UserID) VALUES (?)", (user_id,))

            elif role == "Buyer":
                businessName = request.form.get("businessName", "").strip()
                db.execute("""
                    INSERT INTO Buyers (UserID, BusinessName)
                    VALUES (?, ?)
                """, (user_id, businessName))

            db.commit()

            flash("Registration successful! Please log in.", "success")
            return redirect(url_for("login"))

        except Exception as e:
            if 'db' in locals():
                db.rollback()
            app.logger.error(f"Registration error: {str(e)}", exc_info=True)
            flash("An error occurred during registration. Please try again.", "error")
            return render_template("register.html")

    return render_template("register.html")


# ======================================================
# 🔐 Login Page (Phone + Password)
# ======================================================
@app.route("/login", methods=["GET", "POST"])
def login():
    # If already logged in, redirect to appropriate dashboard
    if request.method == "GET" and session.get("user_id"):
        role = session.get("role", "").lower()
        if role == "farmer":
            return redirect(url_for("farmer_dashboard"))
        elif role == "buyer":
            return redirect(url_for("buyer_dashboard"))

    if request.method == "POST":
        phone = request.form.get("phone", "").strip()
        password = request.form.get("password", "").strip()

        db = get_db()
        user = db.execute("SELECT * FROM Users WHERE Phone = ?", (phone,)).fetchone()
        if not user:
            flash("Invalid phone number or password", "error")
            return render_template("login.html")

        try:
            password_matches = check_password_hash(user["Password"], password)
        except Exception:
            password_matches = user["Password"] == password

        if not password_matches:
            flash("Invalid phone number or password", "error")
            return render_template("login.html")

        # Successful login
        session.clear()
        session["user_id"] = user["UserID"]
        session["name"] = user["Name"]
        session.permanent = True

        # Determine role
        farmer = db.execute("SELECT FarmerID FROM Farmers WHERE UserID = ?", (user["UserID"],)).fetchone()
        buyer = db.execute("SELECT BuyerID FROM Buyers WHERE UserID = ?", (user["UserID"],)).fetchone()

        if farmer:
            session["role"] = "farmer"
            return redirect(url_for("farmer_dashboard"))
        if buyer:
            session["role"] = "buyer"
            return redirect(url_for("buyer_dashboard"))

        flash("User profile missing a role. Please contact support.", "error")
        return render_template("login.html")

    return render_template("login.html")


# ======================================================
# 🚪 Logout
# ======================================================
@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

# ======================================================
# 🌾 Farmer Dashboard
# ======================================================
@app.route("/farmer_dashboard")
def farmer_dashboard():
    if "user_id" not in session or session.get("role", "").lower() != "farmer":
        flash("Please login as a farmer to access your dashboard", "error")
        return redirect(url_for("login"))

    db = get_db()

    # ---------------------------
    # 1) Get Farmer Details
    # ---------------------------
    farmer = db.execute("""
        SELECT f.*, u.Name, u.Email, u.Phone 
        FROM Farmers f
        JOIN Users u ON f.UserID = u.UserID
        WHERE f.UserID = ?
    """, (session["user_id"],)).fetchone()

    if not farmer:
        flash("Farmer profile not found", "error")
        return redirect(url_for("login"))

    # ---------------------------
    # 2) Get Produce Listings
    # ---------------------------
    produce_listings = db.execute("""
        SELECT p.*, pc.CategoryName
        FROM Produce p
        LEFT JOIN ProduceCategory pc ON p.CategoryID = pc.CategoryID
        WHERE p.FarmerID = (SELECT FarmerID FROM Farmers WHERE UserID = ?)
        ORDER BY p.ProduceID DESC
    """, (session["user_id"],)).fetchall()

    # ---------------------------
    # 3) Get Machinery + Rent Requests
    # ---------------------------
    machinery_listings = db.execute("""
        SELECT 
            m.MachineryID,
            m.FarmerID,
            m.Name,
            m.Type,
            m.Description,
            m.RentPrice,
            m.Availability,
            m.ImagePath,

            r.RentalID AS RequestID,
            r.Days AS RentDays,
            r.TotalAmount AS RentAmount,
            r.Status AS RentStatus,

            u.Name AS RenterName,
            u.Phone AS RenterPhone

        FROM Machinery m
        JOIN Farmers f ON m.FarmerID = f.FarmerID

        LEFT JOIN Rentals r 
            ON r.MachineryID = m.MachineryID 
            AND r.Status = 'Requested'

        LEFT JOIN Buyers b ON r.BuyerID = b.BuyerID
        LEFT JOIN Users u ON b.UserID = u.UserID

        WHERE f.UserID = ?
        ORDER BY m.MachineryID DESC
    """, (session["user_id"],)).fetchall()

    # ---------------------------
    # 4) Get Farmer Orders
    # ---------------------------
    orders = db.execute("""
        SELECT o.*, p.Name AS ProduceName, u.Name AS BuyerName
        FROM Orders o
        JOIN Produce p ON o.ProduceID = p.ProduceID
        JOIN Buyers b ON o.BuyerID = b.BuyerID
        JOIN Users u ON b.UserID = u.UserID
        WHERE p.FarmerID = (SELECT FarmerID FROM Farmers WHERE UserID = ?)
        ORDER BY o.OrderDate DESC
    """, (session["user_id"],)).fetchall()

    # ---------------------------
    # 5) Machinery available from other farmers
    # ---------------------------
    available_machinery = db.execute("""
        SELECT m.*, u.Name AS OwnerName, u.Phone AS OwnerPhone
        FROM Machinery m
        JOIN Farmers f ON m.FarmerID = f.FarmerID
        JOIN Users u ON f.UserID = u.UserID
        WHERE m.Availability = 1 AND f.UserID != ?
        ORDER BY m.MachineryID DESC
    """, (session["user_id"],)).fetchall()

    # ---------------------------
    # 6) Totals
    # ---------------------------
    totals = {
        "produce_count": len(produce_listings),
        "machinery_available": sum(1 for m in machinery_listings if m["Availability"] == 1),
        "active_bookings": len(orders),
        "earnings": sum(float(o["TotalAmount"] or 0) for o in orders)
    }

    # ---------------------------
    # 7) Chart Data
    # ---------------------------
    chart_data = {
        "earnings": {
            "labels": ["Week 1", "Week 2", "Week 3", "Week 4"],
            "datasets": [{
                "label": "Earnings (₹)",
                "data": [1200, 1500, 1800, 2200],
                "backgroundColor": "#28a745"
            }]
        },
        "top": {
            "labels": ["Tomatoes", "Onions", "Wheat"],
            "datasets": [{
                "label": "Units Sold",
                "data": [45, 30, 25],
                "backgroundColor": ["#FF6384", "#36A2EB", "#FFCE56"]
            }]
        }
    }

    return render_template(
        "farmer_dashboard.html",
        farmer=farmer,
        produce_listings=produce_listings,
        machinery_listings=machinery_listings,
        available_machinery=available_machinery,
        orders=orders,
        totals=totals,
        chart_data=chart_data
    )




# ======================================================
# 🛒 Buyer Dashboard
# ======================================================
@app.route("/buyer_dashboard")
def buyer_dashboard():
    if "user_id" not in session or session.get("role", "").lower() != "buyer":
        flash("Please login as a buyer first.", "error")
        return redirect(url_for("login"))

    db = get_db()
    # Fetch available produce
    produce_list = db.execute("""
        SELECT p.*, f.FarmerID, u.Name AS FarmerName, u.Phone AS FarmerPhone
        FROM Produce p
        JOIN Farmers f ON p.FarmerID = f.FarmerID
        JOIN Users u ON f.UserID = u.UserID
        WHERE p.Quantity > 0
        ORDER BY p.Name ASC
    """).fetchall()

    # Fetch buyer's existing orders
    orders = db.execute("""
        SELECT o.*, p.Name AS ProduceName, u.Name AS FarmerName
        FROM Orders o
        JOIN Produce p ON o.ProduceID = p.ProduceID
        JOIN Farmers f ON p.FarmerID = f.FarmerID
        JOIN Users u ON f.UserID = u.UserID
        WHERE o.BuyerID = (SELECT BuyerID FROM Buyers WHERE UserID = ?)
        ORDER BY o.OrderDate DESC
    """, (session["user_id"],)).fetchall()

    return render_template("buyer_dashboard.html", produce_list=produce_list, orders=orders)
@app.route("/place_order", methods=["POST"])
def place_order():
    if "user_id" not in session or session.get("role", "").lower() != "buyer":
        flash("Please login as a buyer first.", "error")
        return redirect(url_for("login"))

    produce_id = request.form.get("produce_id")
    quantity = int(request.form.get("quantity", 0))

    db = get_db()
    produce = db.execute("SELECT * FROM Produce WHERE ProduceID = ?", (produce_id,)).fetchone()

    if not produce:
        flash("Produce not found.", "error")
        return redirect(url_for("buyer_dashboard"))

    if quantity <= 0 or quantity > produce["Quantity"]:
        flash("Invalid quantity selected.", "error")
        return redirect(url_for("buyer_dashboard"))

    total_amount = produce["PricePerUnit"] * quantity
    
    # Get buyer ID
    buyer = db.execute("SELECT BuyerID FROM Buyers WHERE UserID = ?", (session["user_id"],)).fetchone()
    if not buyer:
        flash("Buyer profile not found.", "error")
        return redirect(url_for("buyer_dashboard"))

    db.execute("""
        INSERT INTO Orders (BuyerID, ProduceID, Quantity, TotalAmount, Status, OrderDate)
        VALUES (?, ?, ?, ?, 'Pending', CURRENT_TIMESTAMP)
    """, (buyer["BuyerID"], produce_id, quantity, total_amount))

    db.execute("UPDATE Produce SET Quantity = Quantity - ? WHERE ProduceID = ?", (quantity, produce_id))
    db.commit()

    flash("✅ Order placed successfully!", "success")
    return redirect(url_for("buyer_dashboard"))

# ======================================================
# 🧭 Farmer Profile Creation / Update
# ======================================================
@app.route("/farmer_profile", methods=["GET", "POST"])
def farmer_profile():
    if "user_id" not in session or session.get("role", "").lower() != "farmer":
        return redirect(url_for("login"))

    db = get_db()

    # Fetch farmer data
    existing = db.execute(
        "SELECT * FROM Farmers WHERE UserID=?", 
        (session["user_id"],)
    ).fetchone()

    # Fetch user table info including location
    user = db.execute(
        "SELECT * FROM Users WHERE UserID=?", 
        (session["user_id"],)
    ).fetchone()

    if request.method == "POST":
        farm_type = request.form["farm_type"]
        farm_size = request.form["farm_size"]
        bank_upi = request.form.get("bank_upi", "").strip()

        if existing:
            # Update
            db.execute(
                """
                UPDATE Farmers
                SET FarmType=?, FarmSize=?, BankUPI=?
                WHERE UserID=?
                """,
                (farm_type, farm_size, bank_upi, session["user_id"]),
            )
        else:
            # Insert new farmer profile
            db.execute(
                """
                INSERT INTO Farmers (UserID, FarmType, FarmSize, BankUPI)
                VALUES (?, ?, ?, ?)
                """,
                (session["user_id"], farm_type, farm_size, bank_upi),
            )

        db.commit()

        flash("Profile updated successfully!", "success")
        return redirect(url_for("farmer_profile"))

    return render_template("farmer_profile.html", user=user, profile=existing)


# ======================================================
# 👀 View Farmer Profile
# ======================================================
@app.route("/view_profile")
def view_profile():
    if "user_id" not in session or session.get("role", "").lower() != "farmer":
        return redirect(url_for("login"))

    db = get_db()
    user = db.execute(
        "SELECT * FROM Users WHERE UserID=?", (session["user_id"],)
    ).fetchone()

    profile = db.execute(
        "SELECT * FROM Farmers WHERE UserID=?", (session["user_id"],)
    ).fetchone()

    return render_template("view_profile.html", user=user, profile=profile)

# ================================
# 🚜 FARMER: ADD MACHINERY
# ================================
@app.route("/add_machinery", methods=["GET", "POST"])
def add_machinery():
    if "user_id" not in session or session.get("role", "").lower() != "farmer":
        return redirect(url_for("login"))

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        machinery_type = request.form.get("type", "").strip()
        description = request.form.get("description", "").strip()
        price_raw = request.form.get("price", "").strip()

        if not all([name, machinery_type, price_raw]):
            flash("All fields are required", "error")
            return render_template("add_machinery.html")

        try:
            price = float(price_raw)
        except ValueError:
            flash("Invalid price value", "error")
            return render_template("add_machinery.html")

        try:
            db = get_db()
            farmer = db.execute("SELECT FarmerID FROM Farmers WHERE UserID=?", (session["user_id"],)).fetchone()
            if not farmer:
                flash("Farmer profile not found", "error")
                return render_template("add_machinery.html")
            
            db.execute(
                "INSERT INTO Machinery (FarmerID, Name, Type, RentPrice, Description, Availability) VALUES (?, ?, ?, ?, ?, ?)",
                (farmer["FarmerID"], name, machinery_type, price, description, 1),
            )
            db.commit()
            flash("✅ Machinery added successfully!", "success")
            return redirect(url_for("view_machinery"))
        except Exception as e:
            if 'db' in locals():
                db.rollback()
            app.logger.error(f"Add machinery error: {str(e)}", exc_info=True)
            flash("An error occurred while adding machinery. Please try again.", "error")
            return render_template("add_machinery.html")

    return render_template("add_machinery.html")


@app.route("/view_machinery")
def view_machinery():
    if "user_id" not in session or session.get("role", "").lower() != "farmer":
        return redirect(url_for("login"))

    db = get_db()
    machinery = db.execute("""
        SELECT m.* FROM Machinery m
        JOIN Farmers f ON m.FarmerID = f.FarmerID
        WHERE f.UserID=?
    """, (session["user_id"],)).fetchall()

    return render_template("view_machinery.html", machinery=machinery)


# ======================================
# 🧭 Browse Available Machinery (public/buyers/farmers)
# ======================================
@app.route("/browse_machinery")
def browse_machinery():
    # Show all currently available machinery for rent
    db = get_db()
    try:
        machinery = db.execute("""
            SELECT m.*, u.Name AS OwnerName, u.Phone AS OwnerPhone
            FROM Machinery m
            JOIN Farmers f ON m.FarmerID = f.FarmerID
            JOIN Users u ON f.UserID = u.UserID
            WHERE m.Availability = 1
            ORDER BY m.MachineryID DESC
        """).fetchall()

        return render_template("browse_machinery.html", machinery=machinery)
    except Exception as e:
        app.logger.error(f"Error loading browse_machinery: {e}", exc_info=True)
        flash("An error occurred loading available machinery.", "error")
        return redirect(url_for("buyer_dashboard"))

# ======================================
# 🚜 FARMER: RENT MACHINERY
# ======================================

@app.route("/rent_machinery/<int:machinery_id>", methods=["POST"])
def rent_machinery(machinery_id):
    # Allow both Buyers and Farmers to rent machinery (support farmer-to-farmer renting)
    if "user_id" not in session or session.get("role", "").lower() not in ("buyer", "farmer"):
        flash("Please login as a buyer or farmer to rent machinery.", "error")
        return redirect(url_for("login"))

    # Validate input
    try:
        days = int(request.form.get("days", 0))
        if days <= 0:
            flash("Please enter a valid number of days.", "error")
            return redirect(url_for("buyer_dashboard"))
    except ValueError:
        flash("Invalid number of days entered.", "error")
        return redirect(url_for("buyer_dashboard"))

    db = get_db()
    try:
        # Fetch machinery details
        machinery = db.execute(
            "SELECT m.*, f.FarmerID FROM Machinery m JOIN Farmers f ON m.FarmerID = f.FarmerID WHERE m.MachineryID = ?",
            (machinery_id,)
        ).fetchone()

        if not machinery:
            flash("❌ Machinery not found.", "error")
            return redirect(url_for("buyer_dashboard"))

        if machinery["Availability"] == 0:
            flash("❌ Machinery is currently not available for rent.", "error")
            return redirect(url_for("buyer_dashboard"))

        # Get or create a Buyer profile for the renting user
        buyer = db.execute("SELECT BuyerID FROM Buyers WHERE UserID = ?", (session["user_id"],)).fetchone()
        if not buyer:
            # If a farmer is renting and does not have a Buyers profile, create one so Rentals can reference it.
            if session.get("role", "").lower() == "farmer":
                # Create a minimal Buyers row (Location and BusinessName are required columns) using placeholders
                cursor = db.execute(
                    "INSERT INTO Buyers (UserID, Location, BusinessName, AadhaarPhoto) VALUES (?, ?, ?, ?)",
                    (session["user_id"], "", "", "")
                )
                db.commit()
                buyer = {"BuyerID": cursor.lastrowid}
            else:
                flash("Buyer profile not found.", "error")
                return redirect(url_for("buyer_dashboard"))

        # Calculate total cost
        total = machinery["RentPrice"] * days

        # Insert rental request (not active yet)
        db.execute("""
            INSERT INTO Rentals (BuyerID, FarmerID, MachineryID, Days, TotalAmount, RentDate, Status, PaymentStatus)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            buyer["BuyerID"],
            machinery["FarmerID"],
            machinery_id,
            days,
            total,
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "Requested",
            "Pending"
        ))

        db.commit()

        flash("✅ Rental request sent to machinery owner!", "success")
        return render_template(
            "rent_success.html",
            machinery=machinery,
            days=days,
            total=total
        )

    except Exception as e:
        app.logger.error(f"Error renting machinery: {e}", exc_info=True)
        flash("An error occurred while processing your rental.", "error")
        return redirect(url_for("buyer_dashboard"))

# ======================================
# 🔁 FARMER: MARK MACHINERY AS RETURNED
# ======================================
@app.route("/mark_returned/<int:rental_id>")
def mark_returned(rental_id):
    if "user_id" not in session or session.get("role", "").lower() != "farmer":
        return redirect(url_for("login"))

    db = get_db()

    try:
        # Find the rental record - ensure farmer owns the machinery
        rental = db.execute("""
            SELECT r.*, m.MachineryID FROM Rentals r
            JOIN Machinery m ON r.MachineryID = m.MachineryID
            JOIN Farmers f ON m.FarmerID = f.FarmerID
            WHERE r.RentalID=? AND f.UserID=?
        """, (rental_id, session["user_id"])).fetchone()

        if rental:
            # Update rental status
            db.execute(
                "UPDATE Rentals SET Status='Returned' WHERE RentalID=?",
                (rental_id,)
            )

            # Make machinery available again
            db.execute(
                "UPDATE Machinery SET Availability=1 WHERE MachineryID=?",
                (rental["MachineryID"],)
            )

            db.commit()
            flash("✅ Machinery marked as returned and available again!")
        else:
            flash("❌ Invalid operation — you don't own this machinery.")

    except Exception as e:
        app.logger.error(f"Error marking rental as returned: {e}")
        flash("An error occurred", "error")
    
    return redirect(url_for("machinery_rentals"))

# ======================================================
# 🍅 Add Produce
# ======================================================

@app.route('/add_produce', methods=['GET', 'POST'])
def add_produce():
    if 'user_id' not in session or session.get('role') != 'farmer':
        return redirect(url_for('login'))

    db = get_db()

    if request.method == 'POST':
        category_id = request.form['category']
        name = request.form['name']
        quantity = request.form['quantity']
        price = request.form['price']
        image = request.files['image']

        # Handle category
        if category_id.startswith("new:"):
            new_name = category_id.replace("new:", "")
            db.execute("INSERT INTO ProduceCategory (CategoryName) VALUES (?)", (new_name,))
            db.commit()
            category_id = db.execute("SELECT last_insert_rowid()").fetchone()[0]

        # Save image
        filename = image.filename
        path = f"uploads/produce/{filename}"
        image.save("static/" + path)

        farmer = db.execute("SELECT FarmerID FROM Farmers WHERE UserID=?", (session['user_id'],)).fetchone()

        db.execute("""
            INSERT INTO Produce (FarmerID, Name, Quantity, PricePerUnit, CategoryID, ImagePath, Availability)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (farmer["FarmerID"], name, quantity, price, category_id, filename, 1))

        db.commit()

        flash("Produce added successfully!", "success")
        return redirect(url_for('farmer_dashboard'))

    categories = db.execute("SELECT * FROM ProduceCategory").fetchall()
    return render_template("add_produce.html", categories=categories)


# ======================================
# 📜 FARMER: VIEW MACHINERY RENTAL HISTORY
# ======================================
@app.route("/machinery_rentals")
def machinery_rentals():
    if "user_id" not in session or session.get("role", "").lower() != "farmer":
        return redirect(url_for("login"))

    db = get_db()

    # Machinery rentals given out by this farmer
    given = db.execute("""
        SELECT r.*, m.Name, u.Name AS RenterName, u.Phone AS RenterPhone
        FROM Rentals r
        JOIN Machinery m ON r.MachineryID = m.MachineryID
        JOIN Buyers b ON r.BuyerID = b.BuyerID
        JOIN Users u ON b.UserID = u.UserID
        WHERE r.FarmerID = (SELECT FarmerID FROM Farmers WHERE UserID = ?)
        ORDER BY r.RentDate DESC
    """, (session["user_id"],)).fetchall()

    # Machinery rentals the user has rented
    rented = db.execute("""
        SELECT r.*, m.Name, f.UserID AS OwnerUserID, u.Name AS OwnerName, u.Phone AS OwnerPhone
        FROM Rentals r
        JOIN Machinery m ON r.MachineryID = m.MachineryID
        JOIN Farmers f ON m.FarmerID = f.FarmerID
        JOIN Users u ON f.UserID = u.UserID
        WHERE r.BuyerID = (SELECT BuyerID FROM Buyers WHERE UserID = ?)
        ORDER BY r.RentDate DESC
    """, (session["user_id"],)).fetchall()

    return render_template("machinery_rentals.html", rented=rented, given=given)
#accept rent ======================================
@app.route("/accept_rent/<int:request_id>", methods=["POST"])
def accept_rent(request_id):
    if "user_id" not in session or session.get("role", "").lower() != "farmer":
        flash("Please login as a farmer", "error")
        return redirect(url_for("login"))

    db = get_db()

    # Find rental request from Rentals table
    req = db.execute("""
        SELECT r.*, m.Name AS MachineryName, m.RentPrice,
               f.FarmerID AS OwnerFarmerID,
               u.Email AS RenterEmail, u.Name AS RenterName
        FROM Rentals r
        JOIN Machinery m ON r.MachineryID = m.MachineryID
        JOIN Buyers b ON r.BuyerID = b.BuyerID
        JOIN Users u ON b.UserID = u.UserID
        JOIN Farmers f ON m.FarmerID = f.FarmerID
        WHERE r.RentalID = ?
    """, (request_id,)).fetchone()

    if not req:
        flash("Request not found", "error")
        return redirect(url_for("farmer_dashboard"))

    # Check owner
    owner = db.execute("SELECT FarmerID FROM Farmers WHERE UserID=?", (session["user_id"],)).fetchone()
    if owner["FarmerID"] != req["OwnerFarmerID"]:
        flash("Not authorized", "error")
        return redirect(url_for("farmer_dashboard"))

    # Accept request
    db.execute("UPDATE Rentals SET Status='Accepted' WHERE RentalID=?", (request_id,))
    db.execute("UPDATE Machinery SET Availability=0 WHERE MachineryID=?", (req["MachineryID"],))
    db.commit()

    flash("Rental request accepted!", "success")
    return redirect(url_for("farmer_dashboard"))



# ======================================================
# 📦 Browse produce (for buyers)
# ======================================================
@app.route('/browse_produce')
def browse_produce():
    if 'user_id' not in session or session.get('role', '').lower() != 'buyer':
        flash('Please login as a buyer to browse produce', 'error')
        return redirect(url_for('login'))

    db = get_db()
    produces = db.execute("""
        SELECT p.*, f.FarmerID, u.Name as FarmerName, u.Phone as FarmerPhone 
        FROM Produce p
        JOIN Farmers f ON p.FarmerID = f.FarmerID
        JOIN Users u ON f.UserID = u.UserID 
        WHERE p.Availability = 1
    """).fetchall()
    return render_template('browse_produce.html', produces=produces)

# ======================================================
# 🛒 BUYER: PLACE PRODUCE ORDER
# ======================================================
@app.route("/order_produce/<int:produce_id>", methods=["POST"])
def order_produce(produce_id):
    if "user_id" not in session or session.get("role", "").lower() != "buyer":
        flash("Please login as a buyer to place orders", "error")
        return redirect(url_for("login"))

    try:
        quantity = float(request.form["quantity"])
        db = get_db()

        # Get buyer ID
        buyer = db.execute("SELECT BuyerID FROM Buyers WHERE UserID = ?", (session["user_id"],)).fetchone()
        if not buyer:
            flash("Buyer profile not found.", "error")
            return redirect(url_for("browse_produce"))

        # Get produce details with farmer information
        produce = db.execute("""
            SELECT p.*, f.FarmerID, u.Name as FarmerName, u.Phone as FarmerPhone
            FROM Produce p 
            JOIN Farmers f ON p.FarmerID = f.FarmerID
            JOIN Users u ON f.UserID = u.UserID 
            WHERE p.ProduceID=?
        """, (produce_id,)).fetchone()

        if not produce or not produce["Availability"]:
            flash("Sorry, this produce is not available!", "error")
            return redirect(url_for("browse_produce"))

        total_amount = produce["PricePerUnit"] * quantity

        db.execute(
            """
            INSERT INTO Orders (BuyerID, ProduceID, Quantity, TotalAmount, OrderDate, Status)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                buyer["BuyerID"],
                produce_id,
                quantity,
                total_amount,
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "Pending",
            ),
        )

        db.execute(
            """
            INSERT INTO Transactions (Amount, TransactionDate, Status)
            VALUES (?, ?, ?)
            """,
            (
                total_amount,
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "Pending",
            ),
        )

        db.commit()
        flash("✅ Order placed successfully!", "success")
        return render_template("order_success.html", produce=produce, quantity=quantity, total=total_amount)

    except Exception as e:
        if 'db' in locals():
            db.rollback()
        flash("❌ " + str(e), "error")
        return render_template("order_fail.html")
# ======================================================
# 👨‍🌾 Farmer: View & Manage Orders
# ======================================================
@app.route("/farmer_orders")
def farmer_orders():
    if "user_id" not in session or session.get("role", "").lower() != "farmer":
        flash("Please log in as a farmer.", "error")
        return redirect(url_for("login"))

    db = get_db()

    orders = db.execute("""
        SELECT 
            o.*,
            p.Name AS ProduceName,

            -- Buyer details
            u_buyer.Name AS BuyerName,
            u_buyer.Email AS BuyerEmail,
            u_buyer.Phone AS BuyerPhone,
            u_buyer.Location AS BuyerAddress,

            -- Farmer details
            u_farmer.Name AS FarmerName,
            u_farmer.Email AS FarmerEmail,
            u_farmer.Phone AS FarmerPhone,
            f.Address AS FarmerAddress

        FROM Orders o
        JOIN Produce p ON o.ProduceID = p.ProduceID
        JOIN Buyers b ON o.BuyerID = b.BuyerID
        JOIN Users u_buyer ON b.UserID = u_buyer.UserID
        JOIN Farmers f ON p.FarmerID = f.FarmerID
        JOIN Users u_farmer ON f.UserID = u_farmer.UserID
        WHERE f.UserID = ?
        ORDER BY o.OrderDate DESC
    """, (session["user_id"],)).fetchall()

    return render_template("farmer_orders.html", orders=orders)




# ===========================================================
# 📦 FARMER UPDATE ORDER + EMAIL TO BUYER + DELIVERY PARTNER
# ===========================================================
@app.route("/farmer_update_order/<int:order_id>/<action>")
def farmer_update_order(order_id, action):

    if "user_id" not in session or session.get("role", "").lower() != "farmer":
        flash("Unauthorized access", "error")
        return redirect(url_for("login"))

    db = get_db()

    try:
        # Get order + verify farmer ownership
        order = db.execute("""
            SELECT 
                o.*,
                p.Name AS ProduceName,

                u_buyer.Name AS BuyerName,
                u_buyer.Email AS BuyerEmail,
                u_buyer.Phone AS BuyerPhone,
                u_buyer.Location AS BuyerAddress,

                u_farmer.Name AS FarmerName,
                u_farmer.Email AS FarmerEmail,
                u_farmer.Phone AS FarmerPhone,
                f.Address AS FarmerAddress

            FROM Orders o
            JOIN Produce p ON o.ProduceID = p.ProduceID
            JOIN Buyers b ON o.BuyerID = b.BuyerID
            JOIN Users u_buyer ON b.UserID = u_buyer.UserID
            JOIN Farmers f ON p.FarmerID = f.FarmerID
            JOIN Users u_farmer ON f.UserID = u_farmer.UserID
            WHERE o.OrderID = ? AND u_farmer.UserID = ?
        """, (order_id, session["user_id"])).fetchone()

        if not order:
            flash("Order not found or unauthorized", "error")
            return redirect(url_for("farmer_orders"))

        # Map action → status
        valid_status = {
            "accept": "Accepted",
            "reject": "Rejected",
            "deliver": "Delivered"
        }

        if action not in valid_status:
            flash("Invalid action", "error")
            return redirect(url_for("farmer_orders"))

        new_status = valid_status[action]

        # Update database
        db.execute(
            "UPDATE Orders SET Status=? WHERE OrderID=?",
            (new_status, order_id)
        )

        # ------------------------------------------
        # 1️⃣ Send Email to Buyer (ACCEPTED)
        # ------------------------------------------
        if new_status == "Accepted" and order["BuyerEmail"]:
            body = f"""
Dear {order['BuyerName']},

Your order has been ACCEPTED.

📦 ORDER DETAILS
-------------------------
Order ID     : {order['OrderID']}
Produce      : {order['ProduceName']}
Quantity     : {order['Quantity']}
Amount       : ₹{order['TotalAmount']}
Order Date   : {order['OrderDate']}

👨‍🌾 Farmer Details
-------------------------
Name    : {order['FarmerName']}
Phone   : {order['FarmerPhone']}
Address : {order['FarmerAddress']}

Thank you for using AgriLink!
"""

            send_email(order["BuyerEmail"], "Your Order Has Been Accepted", body)

        # ------------------------------------------
        # 2️⃣ Send Email to Delivery Partner (DELIVERED)
        # ------------------------------------------
        if new_status == "Delivered":
            delivery_partners = db.execute(
                """
                SELECT dp.Name, dp.Email, dp.Phone
                FROM DeliveryPartners dp
                WHERE dp.FarmerID = (SELECT FarmerID FROM Farmers WHERE UserID = ?)
                  AND dp.Active = 1
                """,
                (session["user_id"],),
            ).fetchall()

            if delivery_partners:
                for delivery_partner in delivery_partners:
                    body = f"""
Dear {delivery_partner['Name']},

A delivery order is ready.

📦 ORDER DETAILS
-------------------------
Order ID    : {order['OrderID']}
Produce     : {order['ProduceName']}
Quantity    : {order['Quantity']}
Amount      : ₹{order['TotalAmount']}

📍 Farmer Location
-------------------------
Name    : {order['FarmerName']}
Phone   : {order['FarmerPhone']}
Address : {order['FarmerAddress']}

📍 Buyer Location
-------------------------
Name    : {order['BuyerName']}
Phone   : {order['BuyerPhone']}
Address : {order['BuyerAddress']}

Please arrange pickup and delivery.

– AgriLink
"""

                    send_email(
                        delivery_partner["Email"],
                        "New Delivery Assignment - AgriLink",
                        body,
                    )

        db.commit()
        flash(f"Order updated to '{new_status}'", "success")

    except Exception as e:
        db.rollback()
        flash("Error updating order: " + str(e), "error")

    return redirect(url_for("farmer_orders"))




# ======================================================
# 🌾 Farmer: View My Listings
# ======================================================
@app.route("/my_listings")
def my_listings():
    if "user_id" not in session or session.get("role", "").lower() != "farmer":
        flash("Please login as a farmer to view listings", "error")
        return redirect(url_for("login"))

    db = get_db()
    
    # Get farmer ID
    farmer = db.execute("SELECT FarmerID FROM Farmers WHERE UserID = ?", (session["user_id"],)).fetchone()
    if not farmer:
        flash("Farmer profile not found", "error")
        return redirect(url_for("login"))
    
    # Get farmer's produce listings
    produce = db.execute("""
        SELECT p.*, pc.CategoryName
        FROM Produce p
        LEFT JOIN ProduceCategory pc ON p.CategoryID = pc.CategoryID
        WHERE p.FarmerID = ? 
        ORDER BY p.Availability DESC, p.ProduceID DESC
    """, (farmer["FarmerID"],)).fetchall()

    # Get farmer's machinery listings
    machinery = db.execute("""
        SELECT m.*
        FROM Machinery m
        WHERE m.FarmerID = ?
        ORDER BY m.Availability DESC, m.MachineryID DESC
    """, (farmer["FarmerID"],)).fetchall()

    return render_template("my_listings.html", produce=produce, machinery=machinery)

# ======================================================
# 🧺 Buyer: View My Orders
# ======================================================
@app.route("/buyer_orders")
def buyer_orders():
    # Ensure only logged-in buyers can access
    if "user_id" not in session or session.get("role", "").lower() != "buyer":
        flash("Please log in as a buyer to view your orders.", "error")
        return redirect(url_for("login"))

    db = get_db()
    orders = db.execute("""
        SELECT 
            o.*, 
            p.Name AS ProduceName, 
            p.PricePerUnit,
            u.Name AS FarmerName, 
            u.Phone AS FarmerPhone
        FROM Orders o
        JOIN Produce p ON o.ProduceID = p.ProduceID
        JOIN Farmers f ON p.FarmerID = f.FarmerID
        JOIN Users u ON f.UserID = u.UserID
        WHERE o.BuyerID = (SELECT BuyerID FROM Buyers WHERE UserID = ?)
        ORDER BY o.OrderDate DESC
    """, (session["user_id"],)).fetchall()

    return render_template("buyer_orders.html", orders=orders)


@app.route("/get_orders")
def get_orders():
    if "user_id" not in session or session.get("role").lower() != "buyer":
        return jsonify({"error": "Unauthorized"}), 403

    db = get_db()
    orders = db.execute("""
        SELECT o.OrderID, p.Name AS ProduceName, u.Name AS FarmerName,
               o.Quantity, o.TotalAmount, o.Status
        FROM Orders o
        JOIN Produce p ON o.ProduceID = p.ProduceID
        JOIN Farmers f ON p.FarmerID = f.FarmerID
        JOIN Users u ON f.UserID = u.UserID
        WHERE o.BuyerID = (SELECT BuyerID FROM Buyers WHERE UserID = ?)
        ORDER BY o.OrderDate DESC
    """, (session["user_id"],)).fetchall()

    return jsonify([dict(row) for row in orders])

# ====================================
# 💳 PAYMENT: COMPLETE ORDER PAYMENT
# ====================================
@app.route("/make_payment/<int:order_id>", methods=["GET", "POST"])
def make_payment(order_id):
    if "user_id" not in session or session["role"] != "Buyer":
        return redirect(url_for("login"))

    db = get_db()
    order = db.execute("""
        SELECT o.*, p.Name AS ProduceName, u.Name AS FarmerName, f.FarmerID AS FarmerID, u.UserID AS FarmerUserID
        FROM Orders o
        JOIN Produce p ON o.ProduceID = p.ProduceID
        JOIN Farmers f ON p.FarmerID = f.FarmerID
        JOIN Users u ON f.UserID = u.UserID
        WHERE o.OrderID = ?
    """, (order_id,)).fetchone()

    if not order:
        return "Order not found", 404

    if request.method == "POST":
        method = request.form["payment_method"]
        amount = order["TotalAmount"]

        db.execute("""
            INSERT INTO Transactions (OrderID, BuyerID, FarmerID, Amount, PaymentMethod)
            VALUES (?, ?, ?, ?, ?)
        """, (order_id, session["user_id"], order["FarmerID"], amount, method))

        db.execute("UPDATE Orders SET Status = 'Completed' WHERE OrderID = ?", (order_id,))
        db.commit()

        return redirect(url_for("transactions"))

    return render_template("make_payment.html", order=order)


# 💰 BOTH: VIEW TRANSACTION HISTORY
@app.route("/transactions")
def transactions():
    if "user_id" not in session:
        return redirect(url_for("login"))

    db = get_db()
    user_id = session["user_id"]
    role = session["role"]

    transactions = db.execute(
        """
        SELECT 
            t.TransactionType, 
            t.Amount, 
            t.TransactionDate, 
            t.Status,
            u1.Name AS BuyerName,
            u2.Name AS FarmerName
        FROM Transactions t
        LEFT JOIN Users u1 ON t.BuyerID = u1.UserID
        LEFT JOIN Users u2 ON t.FarmerID = u2.UserID
        WHERE t.BuyerID = ? OR t.FarmerID = ?
        ORDER BY t.TransactionDate DESC
        """,
        (user_id, user_id)
    ).fetchall()

    return render_template("transactions.html", transactions=transactions, role=role)



# ======================================================
# 🍅 FARMER: EDIT PRODUCE
# ======================================================
@app.route("/edit_produce/<int:produce_id>", methods=["GET", "POST"], endpoint="edit_produce")
def edit_produce(produce_id):
    if "user_id" not in session or session.get("role", "").lower() != "farmer":
        flash("Please login as a farmer to edit produce", "error")
        return redirect(url_for("login"))

    db = get_db()
    produce = db.execute("""
        SELECT p.* FROM Produce p
        JOIN Farmers f ON p.FarmerID = f.FarmerID
        WHERE p.ProduceID = ? AND f.UserID = ?
    """, (produce_id, session["user_id"])).fetchone()

    if not produce:
        flash("Produce not found or access denied", "error")
        return redirect(url_for("farmer_dashboard"))

    if request.method == "POST":
        try:
            name = request.form.get("name", "").strip()
            quantity = float(request.form.get("quantity", 0))
            price = float(request.form.get("price", 0))
            category_id = request.form.get("category")

            if not name or quantity <= 0 or price <= 0:
                flash("Please fill all fields with valid values", "error")
                return render_template("edit_produce.html", produce=produce, categories=db.execute("SELECT * FROM ProduceCategory").fetchall())

            db.execute("""
                UPDATE Produce 
                SET Name = ?, Quantity = ?, PricePerUnit = ?, CategoryID = ?
                WHERE ProduceID = ?
            """, (name, quantity, price, category_id, produce_id))
            db.commit()

            flash("✅ Produce updated successfully!", "success")
            return redirect(url_for("farmer_dashboard"))
        except Exception as e:
            db.rollback()
            app.logger.error(f"Edit produce error: {str(e)}")
            flash("An error occurred while updating produce", "error")
            return render_template("edit_produce.html", produce=produce, categories=db.execute("SELECT * FROM ProduceCategory").fetchall())

    categories = db.execute("SELECT * FROM ProduceCategory").fetchall()
    return render_template("edit_produce.html", produce=produce, categories=categories)


# ======================================================
# 🍅 FARMER: DELETE PRODUCE
# ======================================================
@app.route("/delete_produce/<int:produce_id>", methods=["POST"])
def delete_produce(produce_id):
    if "user_id" not in session or session.get("role", "").lower() != "farmer":
        flash("Please login as a farmer to delete produce", "error")
        return redirect(url_for("login"))

    db = get_db()
    try:
        produce = db.execute("""
            SELECT p.* FROM Produce p
            JOIN Farmers f ON p.FarmerID = f.FarmerID
            WHERE p.ProduceID = ? AND f.UserID = ?
        """, (produce_id, session["user_id"])).fetchone()

        if not produce:
            flash("Produce not found or access denied", "error")
            return redirect(url_for("farmer_dashboard"))

        db.execute("DELETE FROM Produce WHERE ProduceID = ?", (produce_id,))
        db.commit()

        flash("✅ Produce deleted successfully!", "success")
    except Exception as e:
        db.rollback()
        app.logger.error(f"Delete produce error: {str(e)}")
        flash("An error occurred while deleting produce", "error")

    return redirect(url_for("farmer_dashboard"))


# ======================================================
# 🚜 FARMER: EDIT MACHINERY
# ======================================================
@app.route("/edit_machinery/<int:machinery_id>", methods=["GET", "POST"])
def edit_machinery(machinery_id):
    if "user_id" not in session or session.get("role", "").lower() != "farmer":
        flash("Please login as a farmer to edit machinery", "error")
        return redirect(url_for("login"))

    db = get_db()
    machinery = db.execute("""
        SELECT m.* FROM Machinery m
        JOIN Farmers f ON m.FarmerID = f.FarmerID
        WHERE m.MachineryID = ? AND f.UserID = ?
    """, (machinery_id, session["user_id"])) .fetchone()

    if not machinery:
        flash("Machinery not found or access denied", "error")
        return redirect(url_for("farmer_dashboard"))

    if request.method == "POST":
        try:
            name = request.form.get("name", "").strip()
            machinery_type = request.form.get("type", "").strip()
            description = request.form.get("description", "").strip()
            price = float(request.form.get("price", 0))

            if not name or price <= 0:
                flash("Please provide valid name and price", "error")
                return render_template("add_machinery.html", machinery=machinery)

            db.execute("""
                UPDATE Machinery SET Name = ?, Type = ?, RentPrice = ?, Description = ? WHERE MachineryID = ?
            """, (name, machinery_type, price, description, machinery_id))
            db.commit()
            flash("✅ Machinery updated successfully!", "success")
            return redirect(url_for("my_listings"))
        except Exception as e:
            db.rollback()
            app.logger.error(f"Edit machinery error: {e}", exc_info=True)
            flash("An error occurred while updating machinery", "error")
            return render_template("add_machinery.html", machinery=machinery)

    return render_template("add_machinery.html", machinery=machinery)


# ======================================================
# 🚜 FARMER: DELETE MACHINERY
# ======================================================
@app.route("/delete_machinery/<int:machinery_id>", methods=["POST"])
def delete_machinery(machinery_id):
    if "user_id" not in session or session.get("role", "").lower() != "farmer":
        flash("Please login as a farmer to delete machinery", "error")
        return redirect(url_for("login"))

    db = get_db()
    try:
        mach = db.execute("""
            SELECT m.* FROM Machinery m
            JOIN Farmers f ON m.FarmerID = f.FarmerID
            WHERE m.MachineryID = ? AND f.UserID = ?
        """, (machinery_id, session["user_id"])) .fetchone()

        if not mach:
            flash("Machinery not found or access denied", "error")
            return redirect(url_for("farmer_dashboard"))

        db.execute("DELETE FROM Machinery WHERE MachineryID = ?", (machinery_id,))
        db.commit()
        flash("✅ Machinery deleted successfully!", "success")
    except Exception as e:
        db.rollback()
        app.logger.error(f"Delete machinery error: {e}", exc_info=True)
        flash("An error occurred while deleting machinery", "error")

    return redirect(url_for("my_listings"))

# ======================================================
# 👤 Buyer: View Profile
# ======================================================
@app.route("/buyer_profile", endpoint="buyer_profile")
def buyer_profile():
    if "user_id" not in session or session.get("role", "").lower() != "buyer":
        return redirect(url_for("login"))

    db = get_db()

    # Fetch buyer details + user details + location
    buyer = db.execute("""
        SELECT 
            u.Name, 
            u.Phone, 
            u.Email, 
            u.Aadhar,
            u.Location,
            b.BusinessName
        FROM Buyers b
        JOIN Users u ON b.UserID = u.UserID
        WHERE b.UserID = ?
    """, (session["user_id"],)).fetchone()

    if not buyer:
        flash("Buyer profile not found.", "error")
        return redirect(url_for("buyer_dashboard"))

    return render_template("buyer_profile.html", buyer=buyer)
@app.route("/register_delivery_partner", methods=["GET", "POST"])
def register_delivery_partner():
    # Must be logged in & must be a farmer
    if "user_id" not in session or session.get("role", "").lower() != "farmer":
        flash("Please log in as a farmer", "error")
        return redirect(url_for("login"))

    db = get_db()

    # Get farmer ID
    farmer = db.execute(
        "SELECT FarmerID FROM Farmers WHERE UserID = ?",
        (session["user_id"],)
    ).fetchone()

    if not farmer:
        flash("Farmer profile not found", "error")
        return redirect(url_for("farmer_dashboard"))

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        phone = request.form.get("phone", "").strip()
        whatsapp = request.form.get("whatsapp", "").strip()
        vehicle = request.form.get("vehicle", "").strip()

        if not name or not email:
            flash("Name and Email are required", "error")
            return render_template("register_delivery_partner.html")

        try:
            db.execute("""
                INSERT INTO DeliveryPartners 
                    (FarmerID, Name, Email, Phone, WhatsAppNumber, VehicleType)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                farmer["FarmerID"], 
                name, 
                email, 
                phone, 
                whatsapp, 
                vehicle
            ))
            db.commit()
            flash("Delivery partner registered successfully!", "success")
            return redirect(url_for("farmer_dashboard"))

        except Exception as e:
            db.rollback()
            flash("Error: " + str(e), "error")

    return render_template("register_delivery_partner.html")

# =======================================================
# 🛒 BUYER: PLACE ORDER FROM DASHBOARD (cart checkout)
# =======================================================
@app.route('/place_order_cart', methods=['POST'])
def place_order_cart():
    if 'user_id' not in session or session.get('role', '').lower() != 'buyer':
        return jsonify({'success': False, 'error': 'Unauthorized'}), 401
    data = request.get_json()
    cart = data.get('cart', [])
    db = get_db()
    buyer = db.execute("SELECT BuyerID FROM Buyers WHERE UserID = ?", (session['user_id'],)).fetchone()
    if not buyer:
        return jsonify({'success': False, 'error': 'Buyer profile not found'}), 400
    for item in cart:
        produce = db.execute("SELECT * FROM Produce WHERE ProduceID = ?", (item['id'],)).fetchone()
        if not produce:
            return jsonify({'success': False, 'error': f"Produce not found: {item['name']}"}), 400
        qty = int(item['qty'])
        if qty <= 0 or qty > produce['Quantity']:
            return jsonify({'success': False, 'error': f"Invalid quantity for {item['name']}"}), 400
        total_amount = produce['PricePerUnit'] * qty
        db.execute("""
            INSERT INTO Orders (BuyerID, ProduceID, Quantity, TotalAmount, Status, OrderDate)
            VALUES (?, ?, ?, ?, 'Pending', CURRENT_TIMESTAMP)
        """, (buyer['BuyerID'], item['id'], qty, total_amount))
        db.execute("UPDATE Produce SET Quantity = Quantity - ? WHERE ProduceID = ?", (qty, item['id']))
    db.commit()
    return jsonify({'success': True})

# ======================================
# 🚜 FARMER: APPROVE/REJECT MACHINERY RENTAL REQUESTS
# ======================================
@app.route('/rental_requests')
def rental_requests():
    if 'user_id' not in session or session.get('role', '').lower() != 'farmer':
        return redirect(url_for('login'))
    db = get_db()
    # Get FarmerID for current user
    farmer = db.execute("SELECT FarmerID FROM Farmers WHERE UserID = ?", (session['user_id'],)).fetchone()
    if not farmer:
        flash('Farmer profile not found.', 'error')
        return redirect(url_for('farmer_dashboard'))
    # Get all rental requests for this farmer's machinery
    requests = db.execute("""
        SELECT r.*, m.Name AS MachineryName, u.Name AS RenterName, u.Phone AS RenterPhone
        FROM Rentals r
        JOIN Machinery m ON r.MachineryID = m.MachineryID
        JOIN Buyers b ON r.BuyerID = b.BuyerID
        JOIN Users u ON b.UserID = u.UserID
        WHERE r.FarmerID = ? AND r.Status = 'Requested'
        ORDER BY r.RentDate DESC
    """, (farmer['FarmerID'],)).fetchall()
    return render_template('rental_requests.html', requests=requests)
#register delivery partner



@app.route('/rental_request_action/<int:rental_id>/<action>', methods=['POST'])
def rental_request_action(rental_id, action):
    if 'user_id' not in session or session.get('role', '').lower() != 'farmer':
        return redirect(url_for('login'))
    db = get_db()
    # Get FarmerID for current user
    farmer = db.execute("SELECT FarmerID FROM Farmers WHERE UserID = ?", (session['user_id'],)).fetchone()
    if not farmer:
        flash('Farmer profile not found.', 'error')
        return redirect(url_for('farmer_dashboard'))
    # Get rental request
    rental = db.execute("SELECT * FROM Rentals WHERE RentalID = ? AND FarmerID = ?", (rental_id, farmer['FarmerID'])).fetchone()
    if not rental:
        flash('Rental request not found.', 'error')
        return redirect(url_for('rental_requests'))
    if action == 'accept':
        # Accept this request
        db.execute("UPDATE Rentals SET Status = 'Active' WHERE RentalID = ?", (rental_id,))
        # Reject all other pending requests for the same machinery
        db.execute("UPDATE Rentals SET Status = 'Rejected' WHERE MachineryID = ? AND Status = 'Requested' AND RentalID != ?", (rental['MachineryID'], rental_id))
        # Set machinery as unavailable
        db.execute("UPDATE Machinery SET Availability = 0 WHERE MachineryID = ?", (rental['MachineryID'],))
        db.commit()
        flash('Rental request accepted. All other pending requests for this machinery have been rejected.', 'success')
    elif action == 'reject':
        db.execute("UPDATE Rentals SET Status = 'Rejected' WHERE RentalID = ?", (rental_id,))
        db.commit()
        flash('Rental request rejected.', 'info')
    else:
        flash('Invalid action.', 'error')
    return redirect(url_for('rental_requests'))
# ======================================================
# 🚀 Run Flask App
# ======================================================

# ======================================================
# 🚀 Run Flask App (moved to end)
# ======================================================
if __name__ == "__main__":
    app.run(debug=True, use_reloader=False)


