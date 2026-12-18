from flask import Flask, render_template, request, redirect, url_for, session, flash
import boto3
import uuid
from decimal import Decimal
from pathlib import Path
from functools import wraps
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import date

app = Flask(__name__)
import os
app.secret_key = os.environ.get("SPORTSPHERE_SECRET_KEY")

BASE_DIR = Path(__file__).resolve().parent

# ==========================================
# AWS DYNAMODB CONNECTION
# ==========================================

AWS_REGION = "ap-southeast-2"

dynamodb = boto3.resource("dynamodb", region_name=AWS_REGION)

users_table = dynamodb.Table("SportSphereUsers")
bookings_table = dynamodb.Table("SportSphereBookings")
sponsorship_table = dynamodb.Table("SportSphereSponsorshipRequests")


def ddb_get_user(email):
    response = users_table.get_item(Key={"email": email})
    return response.get("Item")


def ddb_scan_all(table):
    items = []
    response = table.scan()
    items.extend(response.get("Items", []))

    while "LastEvaluatedKey" in response:
        response = table.scan(
            ExclusiveStartKey=response["LastEvaluatedKey"]
        )
        items.extend(response.get("Items", []))

    return items


# ==========================================
# SPORTS AND EVENTS
# ==========================================

SPORTS = [
    "Cricket", "Football", "Badminton", "Tennis",
    "Basketball", "Volleyball", "Hockey", "Kabaddi",
    "Athletics", "Chess", "Golf"
]

EVENTS = [
    {
        "name": "India vs Australia",
        "sport": "Cricket",
        "date": "2027-01-15",
        "venue": "Hyderabad Cricket Stadium",
        "price": 5000,
        "image": "https://images.unsplash.com/photo-1531415074968-036ba1b575da"
    },
    {
        "name": "T20 Cricket Championship",
        "sport": "Cricket",
        "date": "2027-02-10",
        "venue": "Rajiv Gandhi International Stadium",
        "price": 4000,
        "image": "https://images.unsplash.com/photo-1540747913346-19e32dc3e97e"
    },
    {
        "name": "National Football Tournament",
        "sport": "Football",
        "date": "2027-01-20",
        "venue": "Gachibowli Stadium",
        "price": 3000,
        "image": "https://images.unsplash.com/photo-1574629810360-7efbbe195018"
    },
    {
        "name": "Football Champions League",
        "sport": "Football",
        "date": "2027-02-18",
        "venue": "Mumbai Football Arena",
        "price": 4500,
        "image": "https://images.unsplash.com/photo-1508098682722-e99c643e7f0b"
    },
    {
        "name": "National Badminton League",
        "sport": "Badminton",
        "date": "2027-01-25",
        "venue": "Indoor Stadium, Hyderabad",
        "price": 5000,
        "image": "https://images.unsplash.com/photo-1626224583764-f87db24ac4ea"
    },
    {
        "name": "International Tennis Open",
        "sport": "Tennis",
        "date": "2027-02-05",
        "venue": "Bengaluru Tennis Centre",
        "price": 3500,
        "image": "https://images.unsplash.com/photo-1595435934249-5df7ed86e1c0"
    },
    {
        "name": "National Basketball Championship",
        "sport": "Basketball",
        "date": "2027-02-12",
        "venue": "Indoor Sports Arena",
        "price": 3000,
        "image": "https://images.unsplash.com/photo-1546519638-68e109498ffc"
    },
    {
        "name": "Volleyball Championship",
        "sport": "Volleyball",
        "date": "2027-02-20",
        "venue": "National Sports Complex",
        "price": 2500,
        "image": "https://images.unsplash.com/photo-1612872087720-bb876e2e67d1"
    },
    {
        "name": "National Hockey League",
        "sport": "Hockey",
        "date": "2027-03-01",
        "venue": "Hockey Stadium, Hyderabad",
        "price": 15000,
        "image": "https://images.unsplash.com/photo-1580748141549-71748dbe0f5b"
    },
    {
        "name": "Pro Kabaddi Tournament",
        "sport": "Kabaddi",
        "date": "2027-03-08",
        "venue": "Indoor Stadium",
        "price": 3000,
        "image": "https://images.unsplash.com/photo-1519861531473-9200262188bf"
    },
    {
        "name": "National Athletics Meet",
        "sport": "Athletics",
        "date": "2027-03-15",
        "venue": "Athletics Stadium",
        "price": 2000,
        "image": "https://images.unsplash.com/photo-1461896836934-ffe607ba8211"
    },
    {
        "name": "International Chess Tournament",
        "sport": "Chess",
        "date": "2027-03-20",
        "venue": "Convention Centre",
        "price": 9000,
        "image": "https://images.unsplash.com/photo-1586165368502-1bad197a6461"
    },
    {
        "name": "National Golf Championship",
        "sport": "Golf",
        "date": "2027-03-25",
        "venue": "Golf Course",
        "price": 4000,
        "image": "https://images.unsplash.com/photo-1535131749006-b7f58c99034b"
    }
]


# ==========================================
# LOGIN PROTECTION
# ==========================================

def login_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        if "email" not in session:
            return redirect(url_for("login"))
        return function(*args, **kwargs)
    return wrapper


def role_required(required_role):
    def decorator(function):
        @wraps(function)
        def wrapper(*args, **kwargs):
            if "email" not in session:
                return redirect(url_for("login"))

            if session.get("role") != required_role:
                return "Access Denied", 403

            return function(*args, **kwargs)
        return wrapper
    return decorator


# ==========================================
# HOME
# ==========================================

@app.route("/")
def home():
    matches = [
        {
            "name": "Pro Kabaddi Tournament",
            "sport": "Kabaddi",
            "date": "Today",
            "venue": "Hyderabad",
            "status": "Upcoming",
            "score": "Match Not Started"
        },
        {
            "name": "Football Championship",
            "sport": "Football",
            "date": "Today",
            "venue": "Mumbai",
            "status": "Upcoming",
            "score": "Match Not Started"
        },
        {
            "name": "Hockey League",
            "sport": "Hockey",
            "date": "Tomorrow",
            "venue": "Delhi",
            "status": "Upcoming",
            "score": "Match Not Started"
        }
    ]

    return render_template(
        "index.html",
        events=EVENTS,
        sports=SPORTS,
        matches=matches
    )


# ==========================================
# SPORT PAGE
# ==========================================

@app.route("/sport/<sport_name>")
def sport(sport_name):
    selected_sport = next(
        (s for s in SPORTS if s.lower() == sport_name.lower()),
        None
    )

    if not selected_sport:
        return "Sport not found", 404

    sport_events = [
        event for event in EVENTS
        if event["sport"] == selected_sport
    ]

    return render_template(
        "sport.html",
        sport=selected_sport,
        events=sport_events
    )


# ==========================================
# EVENT DETAILS
# ==========================================

@app.route("/event/<path:event_name>")
def event_details(event_name):
    event = next(
        (e for e in EVENTS if e["name"] == event_name),
        None
    )

    if not event:
        return "Event not found", 404

    return render_template("event.html", event=event)


# ==========================================
# REGISTRATION
# ==========================================

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")
        role = request.form.get("role", "user").strip().lower()
        company = request.form.get("company", "").strip()

        if not full_name or not email or not password or not confirm_password:
            return render_template("register.html", error="Please fill all required fields.")

        if role not in ["user", "sponsor"]:
            return render_template("register.html", error="Invalid account type.")

        if len(password) < 6:
            return render_template("register.html", error="Password must contain at least 6 characters.")

        if password != confirm_password:
            return render_template("register.html", error="Passwords do not match.")

        if role == "sponsor" and not company:
            return render_template("register.html", error="Please enter your company name.")

        status = "approved" if role == "user" else "pending"

        if role == "user":
            company = ""

        item = {
            "email": email,
            "id": str(uuid.uuid4()),
            "full_name": full_name,
            "password": generate_password_hash(password),
            "role": role,
            "status": status,
            "company": company
        }

        try:
            users_table.put_item(
                Item=item,
                ConditionExpression="attribute_not_exists(email)"
            )
        except Exception:
            return render_template("register.html", error="Email already registered or cloud database error.")

        if role == "sponsor":
            return render_template("login.html", message="Sponsor registration successful! Wait for Admin approval.")

        return render_template("login.html", message="Registration successful! Please login.")

    return render_template("register.html")


# ==========================================
# LOGIN
# ==========================================

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        user = ddb_get_user(email)

        if not user:
            return render_template(
                "login.html",
                error="Invalid email or password."
            )

        stored_password = user["password"]

        try:
            password_ok = check_password_hash(stored_password, password)
        except (ValueError, TypeError):
            password_ok = False

        if not password_ok:
            return render_template(
                "login.html",
                error="Invalid email or password."
            )

        if user["role"] == "sponsor" and user["status"] != "approved":
            return render_template(
                "login.html",
                error="Your sponsor account is waiting for Admin approval."
            )

        session.clear()
        session["user"] = user["full_name"]
        session["email"] = user["email"]
        session["role"] = user["role"]

        if user["role"] == "admin":
            return redirect(url_for("admin_dashboard"))

        if user["role"] == "sponsor":
            return redirect(url_for("sponsor_dashboard"))

        return redirect(url_for("home"))

    return render_template("login.html")


# ==========================================
# BOOK EVENT
# ==========================================

@app.route("/book/<path:event_name>", methods=["GET", "POST"])
@login_required
@role_required("user")
def book_event(event_name):
    event = next(
        (e for e in EVENTS if e["name"] == event_name),
        None
    )

    if not event:
        return "Event not found", 404

    if request.method == "POST":
        try:
            tickets = int(request.form.get("tickets", "1"))
        except ValueError:
            tickets = 0

        if tickets < 1 or tickets > 10:
            return render_template(
                "booking.html",
                event=event,
                error="Please select between 1 and 10 tickets."
            )

        total_amount = tickets * event["price"]

        return render_template(
            "payment.html",
            event=event,
            tickets=tickets,
            total_amount=total_amount
        )

    return render_template("booking.html", event=event)


# ==========================================
# PAYMENT
# ==========================================

@app.route("/payment/<path:event_name>", methods=["POST"])
@login_required
@role_required("user")
def payment(event_name):
    event = next(
        (e for e in EVENTS if e["name"] == event_name),
        None
    )

    if not event:
        return "Event not found", 404

    try:
        tickets = int(request.form.get("tickets", "1"))
    except ValueError:
        tickets = 0

    if tickets < 1 or tickets > 10:
        return "Invalid ticket quantity", 400

    payment_method = request.form.get("payment_method", "UPI Demo")

    allowed_methods = ["UPI Demo", "Card Demo", "Pay at Venue"]

    if payment_method not in allowed_methods:
        return "Invalid payment method", 400

    total_amount = tickets * event["price"]

    booking_id = str(uuid.uuid4())

    bookings_table.put_item(Item={
        "booking_id": booking_id,
        "user_email": session["email"],
        "event_name": event["name"],
        "tickets": tickets,
        "total_amount": Decimal(str(total_amount)),
        "payment_method": payment_method,
        "status": "Confirmed"
    })

    return render_template(
        "payment_success.html",
        event=event,
        tickets=tickets,
        total_amount=total_amount,
        payment_method=payment_method
    )


# ==========================================
# MY BOOKINGS
# ==========================================

@app.route("/my-bookings")
@login_required
@role_required("user")
def my_bookings():
    bookings = [
        booking for booking in ddb_scan_all(bookings_table)
        if booking.get("user_email") == session["email"]
    ]

    bookings.sort(key=lambda b: b.get("booking_id", ""), reverse=True)

    return render_template("my_bookings.html", bookings=bookings)


# ==========================================
# USER ACCOUNT
# ==========================================

@app.route("/account")
@login_required
@role_required("user")
def account():
    user = ddb_get_user(session["email"])

    bookings = [
        booking for booking in ddb_scan_all(bookings_table)
        if booking.get("user_email") == session["email"]
    ]

    total_bookings = len(bookings)
    total_tickets = sum(int(b.get("tickets", 0)) for b in bookings)
    total_spent = sum(float(b.get("total_amount", 0)) for b in bookings)

    today = date.today().isoformat()

    upcoming_events = [e for e in EVENTS if e["date"] >= today]
    past_events = [e for e in EVENTS if e["date"] < today]

    return render_template(
        "account.html",
        user=user,
        user_name=user.get("full_name", session.get("user", "")) if user else session.get("user", ""),
        user_email=user.get("email", session.get("email", "")) if user else session.get("email", ""),
        bookings=bookings,
        total_bookings=total_bookings,
        total_tickets=total_tickets,
        total_spent=total_spent,
        upcoming_events=upcoming_events,
        past_events=past_events,
        upcoming_count=len(upcoming_events),
        past_count=len(past_events)
    )


# ==========================================
# ADMIN DASHBOARD
# ==========================================

@app.route("/admin")
@login_required
@role_required("admin")
def admin_dashboard():
    all_users = ddb_scan_all(users_table)

    users = [u for u in all_users if u.get("role") == "user"]
    sponsors = [u for u in all_users if u.get("role") == "sponsor"]
    pending_sponsors = [
        u for u in sponsors if u.get("status") == "pending"
    ]

    bookings = ddb_scan_all(bookings_table)

    sponsorship_requests = ddb_scan_all(sponsorship_table)

    all_users_by_email = {
        u.get("email"): u for u in all_users
    }

    for req in sponsorship_requests:
        sponsor = all_users_by_email.get(req.get("sponsor_email"), {})
        req["full_name"] = sponsor.get("full_name", "Unknown")
        req["company"] = sponsor.get("company", "N/A")

    sponsorship_requests.sort(
        key=lambda req: str(req.get("request_id", "")),
        reverse=True
    )

    pending_sponsorship_requests = [
        req for req in sponsorship_requests
        if req.get("status") == "pending"
    ]

    total_revenue = sum(
        float(b.get("total_amount", 0)) for b in bookings
    )

    return render_template(
        "admin_dashboard.html",
        users=users,
        sponsors=sponsors,
        pending_sponsors=pending_sponsors,
        bookings=bookings,
        events=EVENTS,
        sponsorship_requests=sponsorship_requests,
        pending_sponsorship_requests=pending_sponsorship_requests,
        total_users=len(users),
        total_sponsors=len(sponsors),
        total_bookings=len(bookings),
        total_revenue=total_revenue
    )


# ==========================================
# ADMIN ACCOUNT
# ==========================================

@app.route("/admin/account")
@login_required
@role_required("admin")
def admin_account():
    admin = ddb_get_user(session["email"])

    all_users = ddb_scan_all(users_table)
    bookings = ddb_scan_all(bookings_table)

    total_users = sum(1 for u in all_users if u.get("role") == "user")
    total_sponsors = sum(1 for u in all_users if u.get("role") == "sponsor")
    total_bookings = len(bookings)

    if admin is None:
        return "Admin account not found", 404

    return render_template(
        "admin_account.html",
        admin=admin,
        total_users=total_users,
        total_sponsors=total_sponsors,
        total_bookings=total_bookings
    )


# ==========================================
# APPROVE SPONSOR ACCOUNT
# ==========================================

@app.route("/admin/approve-sponsor/<path:email>", methods=["POST"])
@login_required
@role_required("admin")
def approve_sponsor(email):
    users_table.update_item(
        Key={"email": email},
        UpdateExpression="SET #status = :status",
        ConditionExpression="role = :role",
        ExpressionAttributeNames={"#status": "status"},
        ExpressionAttributeValues={
            ":status": "approved",
            ":role": "sponsor"
        }
    )

    flash("Sponsor approved successfully.")
    return redirect(url_for("admin_dashboard"))


@app.route("/admin/reject-sponsor/<path:email>", methods=["POST"])
@login_required
@role_required("admin")
def reject_sponsor(email):
    users_table.update_item(
        Key={"email": email},
        UpdateExpression="SET #status = :status",
        ConditionExpression="role = :role",
        ExpressionAttributeNames={"#status": "status"},
        ExpressionAttributeValues={
            ":status": "rejected",
            ":role": "sponsor"
        }
    )

    flash("Sponsor rejected.")
    return redirect(url_for("admin_dashboard"))


# SPONSOR DASHBOARD
# ==========================================

@app.route("/sponsor")
@login_required
@role_required("sponsor")
def sponsor_dashboard():
    sponsor = ddb_get_user(session["email"])

    if not sponsor:
        flash("Sponsor account not found.")
        return redirect(url_for("logout"))

    sponsorship_requests = [
        item for item in ddb_scan_all(sponsorship_table)
        if item.get("sponsor_email") == session["email"]
    ]

    sponsorship_requests.sort(
        key=lambda item: str(item.get("request_id", "")),
        reverse=True
    )

    return render_template(
        "sponsor_dashboard.html",
        sponsor=sponsor,
        user=sponsor,
        events=EVENTS,
        requests=sponsorship_requests
    )


# SPONSOR SUBMITS EVENT REQUEST
# ==========================================

@app.route("/sponsor/request/<path:event_name>", methods=["POST"])
@login_required
@role_required("sponsor")
def submit_sponsorship_request(event_name):
    event = next(
        (e for e in EVENTS if e["name"] == event_name),
        None
    )

    if event is None:
        return "Event not found", 404

    amount = Decimal(str(event["price"]))

    existing_requests = ddb_scan_all(sponsorship_table)

    for item in existing_requests:
        if (
            item.get("sponsor_email") == session["email"]
            and item.get("event_name") == event["name"]
            and item.get("status") in ["pending", "approved"]
        ):
            flash("You already have a pending or approved request for this event.")
            return redirect(url_for("sponsor_dashboard"))

    sponsorship_table.put_item(
        Item={
            "request_id": str(uuid.uuid4()),
            "sponsor_email": session["email"],
            "event_name": event["name"],
            "amount": amount,
            "status": "pending",
            "created_at": date.today().isoformat()
        }
    )

    flash("Sponsorship request submitted successfully!")
    return redirect(url_for("sponsor_dashboard"))


# ADMIN APPROVES OR REJECTS SPONSORSHIP
# ==========================================

@app.route(
    "/admin/sponsorship/<path:request_id>/<action>",
    methods=["POST"]
)
@login_required
@role_required("admin")
def admin_sponsorship_action(request_id, action):
    if action not in ["approved", "rejected"]:
        return "Invalid action", 400

    sponsorship = sponsorship_table.get_item(
        Key={"request_id": request_id}
    ).get("Item")

    if sponsorship is None:
        return "Sponsorship request not found", 404

    sponsorship_table.update_item(
        Key={"request_id": request_id},
        UpdateExpression="SET #status = :status",
        ExpressionAttributeNames={"#status": "status"},
        ExpressionAttributeValues={":status": action}
    )

    flash("Sponsorship request " + action + " successfully.")
    return redirect(url_for("admin_dashboard"))


# ==========================================
# LIVE MATCH CENTER
# ==========================================

@app.route("/live-matches")
def live_matches():
    matches = []

    for event in EVENTS:
        matches.append({
            "name": event["name"],
            "sport": event["sport"],
            "date": event["date"],
            "venue": event["venue"],
            "status": "Upcoming",
            "score": "Match not started"
        })

    return render_template(
        "live_matches.html",
        matches=matches
    )


# ==========================================
# TOURNAMENT FIXTURES
# ==========================================

@app.route("/fixtures")
def fixtures():
    fixtures_list = sorted(
        EVENTS,
        key=lambda event: event["date"]
    )

    return render_template(
        "fixtures.html",
        fixtures=fixtures_list
    )


# ==========================================
# QR TICKET
# ==========================================

@app.route("/ticket/<path:booking_id>")
@login_required
@role_required("user")
def qr_ticket(booking_id):
    booking = bookings_table.get_item(
        Key={"booking_id": booking_id}
    ).get("Item")

    if booking is None or booking.get("user_email") != session["email"]:
        return "Ticket not found", 404

    ticket_data = (
        "SportSphere Ticket | "
        + str(booking["booking_id"])
        + " | "
        + booking["user_email"]
        + " | "
        + booking["event_name"]
        + " | Tickets: "
        + str(booking["tickets"])
    )

    qr_url = (
        "https://api.qrserver.com/v1/create-qr-code/"
        "?size=250x250&data="
        + ticket_data.replace(" ", "%20")
    )

    return render_template(
        "ticket.html",
        booking=booking,
        qr_url=qr_url
    )


# ==========================================
# SPONSOR SHOWCASE
# ==========================================

@app.route("/sponsors-showcase")
def sponsors_showcase():
    requests = ddb_scan_all(sponsorship_table)
    all_users = ddb_scan_all(users_table)

    users_by_email = {
        u.get("email"): u for u in all_users
    }

    sponsors = []

    for req in requests:
        if req.get("status") == "approved":
            sponsor = users_by_email.get(
                req.get("sponsor_email"), {}
            )

            sponsors.append({
                "event_name": req.get("event_name"),
                "amount": req.get("amount", 0),
                "status": req.get("status"),
                "full_name": sponsor.get("full_name", "Unknown"),
                "company": sponsor.get("company", "N/A")
            })

    sponsors.sort(
        key=lambda x: float(x.get("amount", 0)),
        reverse=True
    )

    return render_template(
        "sponsors_showcase.html",
        sponsors=sponsors
    )


# ==========================================
# ADMIN ANALYTICS
# ==========================================

@app.route("/admin/analytics")
@login_required
@role_required("admin")
def admin_analytics():
    all_users = ddb_scan_all(users_table)
    bookings = ddb_scan_all(bookings_table)

    total_users = sum(
        1 for u in all_users if u.get("role") == "user"
    )

    total_sponsors = sum(
        1 for u in all_users
        if u.get("role") == "sponsor"
        and u.get("status") == "approved"
    )

    total_bookings = len(bookings)

    total_tickets = sum(
        int(b.get("tickets", 0)) for b in bookings
    )

    total_revenue = sum(
        float(b.get("total_amount", 0)) for b in bookings
    )

    event_totals = {}

    for booking in bookings:
        event_name = booking.get("event_name", "Unknown")
        event_totals[event_name] = (
            event_totals.get(event_name, 0)
            + int(booking.get("tickets", 0))
        )

    popular_events = [
        {"event_name": name, "ticket_count": count}
        for name, count in sorted(
            event_totals.items(),
            key=lambda item: item[1],
            reverse=True
        )
    ]

    return render_template(
        "admin_analytics.html",
        total_users=total_users,
        total_sponsors=total_sponsors,
        total_bookings=total_bookings,
        total_tickets=total_tickets,
        total_revenue=total_revenue,
        popular_events=popular_events
    )
# ==========================================
# LOGOUT
# ==========================================

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))


# ==========================================
# RUN APPLICATION
# ==========================================

if __name__ == "__main__":
    app.run(debug=True)
