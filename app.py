import os
from datetime import datetime
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import func

app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "change-this-secret-key")
app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv(
    "DATABASE_URL", "mysql+pymysql://root:password@localhost/water_management"
)
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
db = SQLAlchemy(app)

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    phone = db.Column(db.String(20))
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), default="resident", nullable=False)
    area_id = db.Column(db.Integer, db.ForeignKey("area.id"))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    @property
    def area(self):
        return Area.query.get(self.area_id) if self.area_id else None

class Area(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    pincode = db.Column(db.String(10))
    latitude = db.Column(db.Float)
    longitude = db.Column(db.Float)
    households = db.Column(db.Integer, default=0)

class WaterStatus(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    area_id = db.Column(db.Integer, db.ForeignKey("area.id"), nullable=False)
    availability = db.Column(db.String(30), default="Unknown")
    supply_note = db.Column(db.String(255))
    updated_at = db.Column(db.DateTime, default=datetime.utcnow)
    area = db.relationship("Area", backref="water_statuses")

class Report(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    area_id = db.Column(db.Integer, db.ForeignKey("area.id"), nullable=False)
    report_type = db.Column(db.String(30), nullable=False)
    description = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(30), default="Pending")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    user = db.relationship("User")
    area = db.relationship("Area")

class TankerRequest(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    area_id = db.Column(db.Integer, db.ForeignKey("area.id"), nullable=False)
    quantity_litres = db.Column(db.Integer, nullable=False)
    delivery_address = db.Column(db.String(255), nullable=False)
    preferred_date = db.Column(db.String(20))
    status = db.Column(db.String(30), default="Requested")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    user = db.relationship("User")
    area = db.relationship("Area")

# Demonstration locality coordinates and household estimates.
AREA_SEEDS = [
    ("Miyapur","500049",17.4965,78.3636,12000),
    ("Kukatpally","500072",17.4849,78.4138,18000),
    ("Gachibowli","500032",17.4401,78.3489,15000),
    ("Madhapur","500081",17.4483,78.3915,14000),
    ("Manikonda","500089",17.4010,78.3760,9000),
    ("Narsingi","500075",17.3915,78.3670,7000),
    ("Serilingampally","500019",17.4810,78.3240,8500),
    ("Patancheru","502319",17.5333,78.2640,6000),
    ("Hafeezpet","500049",17.4840,78.3560,7500),
    ("Nizampet","500090",17.5170,78.3860,8000),
]

def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to continue.", "warning")
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped

def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        user = db.session.get(User, session["user_id"])
        if not user or user.role != "admin":
            flash("Administrator access required.", "danger")
            return redirect(url_for("dashboard"))
        return view(*args, **kwargs)
    return wrapped

@app.context_processor
def inject_user():
    user = db.session.get(User, session["user_id"]) if session.get("user_id") else None
    return {"current_user": user}

@app.route("/")
def index():
    areas = Area.query.order_by(Area.name).all()
    statuses = {s.area_id:s for s in WaterStatus.query.all()}
    return render_template("index.html", areas=areas, statuses=statuses)

@app.route("/register", methods=["GET","POST"])
def register():
    areas = Area.query.order_by(Area.name).all()
    if request.method == "POST":
        name = request.form.get("name","").strip()
        email = request.form.get("email","").strip().lower()
        phone = request.form.get("phone","").strip()
        password = request.form.get("password","")
        area_id = request.form.get("area_id") or None
        if not name or not email or len(password) < 8:
            flash("Enter your name, valid email and a password of at least 8 characters.", "danger")
        elif User.query.filter_by(email=email).first():
            flash("An account with this email already exists.", "danger")
        else:
            user = User(name=name,email=email,phone=phone,password_hash=generate_password_hash(password),
                        area_id=int(area_id) if area_id else None)
            db.session.add(user); db.session.commit()
            flash("Registration successful. Please log in.", "success")
            return redirect(url_for("login"))
    return render_template("register.html", areas=areas)

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email","").strip().lower()
        password = request.form.get("password","")
        user = User.query.filter_by(email=email).first()
        if user and check_password_hash(user.password_hash,password):
            session.clear()
            session["user_id"] = user.id
            flash("Welcome back, " + user.name + "!", "success")
            return redirect(url_for("admin_dashboard" if user.role=="admin" else "dashboard"))
        flash("Incorrect email or password.", "danger")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("index"))

@app.route("/dashboard")
@login_required
def dashboard():
    user = db.session.get(User,session["user_id"])
    reports = Report.query.filter_by(user_id=user.id).order_by(Report.created_at.desc()).limit(5).all()
    bookings = TankerRequest.query.filter_by(user_id=user.id).order_by(TankerRequest.created_at.desc()).limit(5).all()
    areas = Area.query.order_by(Area.name).all()
    statuses = {s.area_id:s for s in WaterStatus.query.all()}
    return render_template("dashboard.html",reports=reports,bookings=bookings,areas=areas,statuses=statuses)

@app.route("/report", methods=["GET","POST"])
@login_required
def report():
    areas = Area.query.order_by(Area.name).all()
    if request.method == "POST":
        area_id = request.form.get("area_id",type=int)
        kind = request.form.get("report_type","")
        description = request.form.get("description","").strip()
        if not area_id or not Area.query.get(area_id) or kind not in ["Water shortage","Leakage","Quality issue","Other"] or len(description)<10:
            flash("Please complete all fields. Description must be at least 10 characters.", "danger")
        else:
            db.session.add(Report(user_id=session["user_id"],area_id=area_id,report_type=kind,description=description))
            db.session.commit()
            flash("Report submitted. It will appear as pending until verified by an administrator.", "success")
            return redirect(url_for("dashboard"))
    return render_template("report.html",areas=areas)

@app.route("/tanker", methods=["GET","POST"])
@login_required
def tanker():
    areas = Area.query.order_by(Area.name).all()
    if request.method == "POST":
        area_id=request.form.get("area_id",type=int)
        quantity=request.form.get("quantity_litres",type=int)
        address=request.form.get("delivery_address","").strip()
        date=request.form.get("preferred_date","").strip()
        if not area_id or not Area.query.get(area_id) or quantity not in [1000,2000,5000,10000] or len(address)<8:
            flash("Please enter a valid area, quantity and delivery address.", "danger")
        else:
            db.session.add(TankerRequest(user_id=session["user_id"],area_id=area_id,quantity_litres=quantity,
                                         delivery_address=address,preferred_date=date))
            db.session.commit()
            flash("Tanker request submitted. This prototype does not dispatch a real tanker.", "success")
            return redirect(url_for("dashboard"))
    return render_template("tanker.html",areas=areas)

@app.route("/admin")
@admin_required
def admin_dashboard():
    reports=Report.query.order_by(Report.created_at.desc()).all()
    bookings=TankerRequest.query.order_by(TankerRequest.created_at.desc()).all()
    areas=Area.query.order_by(Area.name).all()
    counts={
        "reports":Report.query.count(),
        "pending":Report.query.filter_by(status="Pending").count(),
        "bookings":TankerRequest.query.count(),
        "users":User.query.filter_by(role="resident").count()
    }
    return render_template("admin.html",reports=reports,bookings=bookings,areas=areas,counts=counts)

@app.route("/admin/report/<int:report_id>", methods=["POST"])
@admin_required
def update_report(report_id):
    item=Report.query.get_or_404(report_id)
    status=request.form.get("status")
    if status in ["Verified","Resolved","Rejected"]:
        item.status=status
        db.session.commit()
        flash("Report status updated.", "success")
    return redirect(url_for("admin_dashboard"))

@app.route("/admin/tanker/<int:booking_id>", methods=["POST"])
@admin_required
def update_tanker(booking_id):
    item=TankerRequest.query.get_or_404(booking_id)
    status=request.form.get("status")
    if status in ["Approved","Assigned","Delivered","Cancelled"]:
        item.status=status
        db.session.commit()
        flash("Tanker request updated.", "success")
    return redirect(url_for("admin_dashboard"))

@app.route("/api/areas")
def api_areas():
    output=[]
    for area in Area.query.order_by(Area.name).all():
        status=WaterStatus.query.filter_by(area_id=area.id).order_by(WaterStatus.updated_at.desc()).first()
        verified=Report.query.filter_by(area_id=area.id,status="Verified",report_type="Water shortage").count()
        output.append({"id":area.id,"name":area.name,"lat":area.latitude,"lng":area.longitude,
                       "availability":status.availability if status else "Unknown",
                       "verified_reports":verified,
                       "note":status.supply_note if status else "No recent update"})
    return jsonify(output)

@app.route("/seed")
def seed():
    # One-time local demo setup. Disable or remove this route before public deployment.
    if User.query.filter_by(email="admin@water.local").first():
        return "Demo data already exists. Admin: admin@water.local / Admin@123"
    for name,pin,lat,lng,homes in AREA_SEEDS:
        area=Area(name=name,pincode=pin,latitude=lat,longitude=lng,households=homes)
        db.session.add(area)
    db.session.commit()
    levels=["Normal","Moderate","High","Critical","Moderate","High","Normal","High","Moderate","Critical"]
    notes=["Routine supply reported","Intermittent supply reported","Monitor local supply","Demo shortage status","Supply timing varies","Community reports need verification","Routine supply reported","Demo shortage status","Monitor local supply","Demo shortage status"]
    for i,area in enumerate(Area.query.order_by(Area.id).all()):
        db.session.add(WaterStatus(area_id=area.id,availability=levels[i],supply_note=notes[i]))
    admin=User(name="Project Administrator",email="admin@water.local",phone="0000000000",
               password_hash=generate_password_hash("Admin@123"),role="admin")
    db.session.add(admin); db.session.commit()
    return "Demo data created. Admin login: admin@water.local / Admin@123. Change the password before deployment."

@app.route("/health")
def health():
    return {"status":"ok","application":"Smart Hyderabad Water Management"}

if __name__ == "__main__":
    app.run(debug=True)
