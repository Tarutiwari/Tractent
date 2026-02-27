import os
from flask import Flask, request, render_template, redirect, url_for, session, flash
from werkzeug.security import check_password_hash
from werkzeug.utils import secure_filename
from database import SessionLocal, Tractor, create_or_update_profile, create_tractor, create_booking, get_user_by_email, create_user, init_db, get_bookings_by_user,pwd_context
from datetime import datetime, time 



app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev_key") # Replace with a secure random key in production
app.config['UPLOAD_FOLDER'] = os.path.join('static', 'uploads')
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

#-------- routes ---------
@app.route("/")
def home():
    return render_template("home.html")

@app.route('/profile')
def profile_page():
    if 'user_email' not in session:
        return redirect(url_for('login'))
    user = get_user_by_email(session['user_email'])
    return render_template('profile.html', user=user)

#contacts
@app.route("/contact")
def contact():
    return render_template("contact.html")

#services
@app.route("/services")
def services():
    return render_template("services.html")

#sgrisuggestion
@app.route("/agrisuggestion")
def agrisuggestion():
    return render_template("agrisuggestion.html")

#user auth
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not email or not password:
            flash("Email and password are required.")
            return render_template("login.html")

        user = get_user_by_email(email)

        if user and pwd_context.verify(password, user.password):
            session["user_email"] = user.email
            session["username"] = user.username
            flash("Login successful.")
            return redirect(url_for("tractor_view"))

        flash("Invalid email or password.")
    
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.")
    return redirect(url_for("login"))

#signup page
@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not username or not email or not password:
            flash("All fields are required.")
            return render_template("signup.html")

        if get_user_by_email(email):
            flash("Email is already registered.")
            return render_template("signup.html")

        user = create_user(username, email, password)
        if user:
            flash("Account created successfully. Please log in.")
            return redirect(url_for("tractor_view"))
        else:
            flash("An error occurred. Please try again.")

    return render_template("signup.html")


#tractorviewpage
@app.route("/tractorview", methods=["GET", "POST"])
def tractor_view():
    with SessionLocal() as db:
        query = db.query(Tractor)
        
        if request.method == 'POST':
            location = request.form.get('location')
            model = request.form.get('model')
            min_price = request.form.get('min_price')
            max_price = request.form.get('max_price')

            if location:
                query = query.filter(Tractor.location.ilike(f"%{location}%"))
            if model:
                query = query.filter(Tractor.tractor_model.ilike(f"%{model}%"))
            if min_price:
                query = query.filter(Tractor.price >= float(min_price))
            if max_price:
                query = query.filter(Tractor.price <= float(max_price))

        tractors = query.all()
        return render_template("tractorview.html", tractors=tractors)
    

#add tractor
@app.route('/add-tractor', methods=['GET', 'POST'])
def add_tractor():
    if 'user_email' not in session:
        flash("Please login first to add a tractor.")
        return redirect(url_for('login'))

    if request.method == 'POST':
        tractor_name = request.form.get('name')
        tractor_model = request.form.get('model')
        location = request.form.get('location')
        price = request.form.get('price')
        
        photo_file = request.files.get('image')
        photo_filename = None
        
        if photo_file and photo_file.filename != '':
            filename = secure_filename(photo_file.filename)
            photo_file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
            photo_filename = filename

        if not tractor_name or not tractor_model or not location or not price:
            flash("Required fields are missing.")
            return redirect(url_for('add_tractor'))

        combined_model = f"{tractor_name} ({tractor_model})"

        create_tractor(
            email=session['user_email'],
            tractor_model=combined_model,
            location=location,
            price=float(price),
            photo=photo_filename
        )

        flash("Tractor added successfully.")
        return redirect(url_for('tractor_view'))

    return render_template('add.html')

# booking page
@app.route('/book/<int:tractor_id>', methods=['GET', 'POST'])
def book_tractor(tractor_id):
    if 'user_email' not in session:
        flash("Please login first.")
        return redirect(url_for('login'))

    with SessionLocal() as db:
        tractor = db.query(Tractor).filter(Tractor.tractor_id == tractor_id).first()

        if not tractor:
            flash("Tractor not found.")
            return redirect(url_for('tractor_view'))

        if request.method == 'POST':
            delivery_location = request.form.get('delivery_location')
            start_date_str = request.form.get('start_date')
            end_date_str = request.form.get('end_date')

            try:
                start_date = datetime.strptime(start_date_str, "%Y-%m-%d").date()
                end_date = datetime.strptime(end_date_str, "%Y-%m-%d").date()
            except:
                flash("Invalid date format.")
                return render_template("book_tractor.html", tractor=tractor)

            if start_date > end_date:
                flash("End date must be after start date.")
                return render_template("book_tractor.html", tractor=tractor)

            if not tractor.available:
                flash("Tractor already booked or unavailable.")
                return redirect(url_for('tractor_view'))

            # Book the tractor
            booking = create_booking(
                tractor_id=tractor_id,
                email=session['user_email'],
                delivery_location=delivery_location,
                start_date=start_date,
                end_date=end_date
            )

            tractor.available = False
            db.commit()

            flash("Booking successful.")
            return redirect(url_for('history_bhai'))

        return render_template("book_tractor.html", tractor=tractor)

@app.route('/history')
def history_bhai():
    if 'user_email' not in session:
        flash("Please login first.")
        return redirect(url_for('login'))
        
    bookings = get_bookings_by_user(session['user_email'])
    return render_template('history.html', bookings=bookings)

@app.route("/edit_profile", methods=["POST"])
def edit_profile():
    if "user_email" not in session:
        return redirect(url_for("login"))

    address = request.form.get("address")
    contact = request.form.get("contact")

    create_or_update_profile(
        email=session["user_email"],
        address=address,
        contact=contact
    )

    return redirect(url_for("profile_page"))

#photo upload 
@app.route("/upload_profile_photo", methods=["POST"])
def upload_profile_photo():
    if "user_email" not in session:
        return redirect(url_for("login"))

    file = request.files.get("photo")

    if file and file.filename != "":
        filename = secure_filename(file.filename)

        # Unique filename banane ke liye
        filename = f"{session['user_email']}_{int(time.time())}_{filename}"

        upload_folder = os.path.join("static", "profile_photos")
        os.makedirs(upload_folder, exist_ok=True)

        file.save(os.path.join(upload_folder, filename))

        create_or_update_profile(
            email=session["user_email"],
            photo=filename
        )

    return redirect(url_for("profile_page"))

if __name__ == "__main__":
    init_db()
    app.run(debug=True)
