from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, session
from flask_mysqldb import MySQL
from config import Config
from models import User
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import LoginManager, login_user, login_required, logout_user, current_user
import smtplib
from email.mime.text import MIMEText
from twilio.rest import Client
import MySQLdb.cursors
import logging
import os
from werkzeug.utils import secure_filename
# ------------------------ APP SETUP ------------------------
app = Flask(__name__)
app.secret_key = 'your_secret_key_here' 
app.config.from_object(Config)
mysql = MySQL(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'
logging.basicConfig(level=logging.INFO)
# ------------------------ UPLOAD CONFIG ------------------------
UPLOAD_FOLDER = 'static/uploads/'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}
def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS
# ------------------------ USER LOADER ------------------------
@login_manager.user_loader
def load_user(user_id):
    cur = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    cur.execute("SELECT * FROM users WHERE id=%s", (user_id,))
    row = cur.fetchone()
    if row:
        return User(row['id'], row['username'], row['email'], row.get('phone'))
    return None
# ------------------------ HOME PAGE ------------------------
@app.route('/')
def home():
    return render_template('index.html')
# ------------------------ USER REGISTER ------------------------
@app.route('/register', methods=['GET','POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        phone = request.form.get('phone')
        emergency_name = request.form.get('emergency_name')
        emergency_phone = request.form.get('emergency_phone')
        conn = mysql.connection
        cur = conn.cursor(MySQLdb.cursors.DictCursor)
        cur.execute("SELECT * FROM users WHERE email=%s", (email,))
        if cur.fetchone():
            flash("Email already exists", "danger")
            return redirect(url_for('register'))
        User.create(
            conn, username, email, password, phone,
            emergency_name, emergency_phone
        )
        flash("Registered successfully. Please login.", "success")
        return redirect(url_for('login'))

    return render_template('register.html')
# ------------------------ USER LOGIN ------------------------
@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']

        user = User.verify_login(mysql.connection, email, password)
        if user:
            login_user(user)
            return redirect(url_for('dashboard'))

        flash("Invalid credentials", "danger")

    return render_template('login.html')
# ------------------------ USER LOGOUT ------------------------
@app.route('/logout')
def logout():
    try:
        logout_user()
    except:
        pass
    session.pop('admin', None)
    return redirect(url_for('home'))
# ------------------------ USER DASHBOARD ------------------------
@app.route('/dashboard')
@login_required
def dashboard():
    return render_template('home.html', user=current_user)
# ------------------------ USER PROFILE ------------------------
@app.route('/profile')
@login_required
def profile():
    cur = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    cur.execute("SELECT * FROM users WHERE id=%s", (current_user.id,))
    data = cur.fetchone()
    return render_template('profile.html', user=data)
# ------------------------ UPDATE PERSONAL INFO ------------------------
@app.route('/update_personal_info', methods=['POST'])
@login_required
def update_personal_info():
    username = request.form.get('username')
    dob = request.form.get('dob')
    gender = request.form.get('gender')
    # Handle profile photo upload
    file = request.files.get('profile_photo')
    filename = None
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
    cur = mysql.connection.cursor()
    if filename:
        cur.execute("""
            UPDATE users
            SET username=%s, dob=%s, gender=%s, profile_photo=%s
            WHERE id=%s
        """, (username, dob, gender, filename, current_user.id))
    else:
        cur.execute("""
            UPDATE users
            SET username=%s, dob=%s, gender=%s
            WHERE id=%s
        """, (username, dob, gender, current_user.id))
    mysql.connection.commit()
    flash("Personal info updated", "success")
    return redirect(url_for('profile'))
# ------------------------ UPDATE CONTACT INFO ------------------------
@app.route('/update_contact_info', methods=['POST'])
@login_required
def update_contact_info():
    mobile = request.form.get('mobile')
    address = request.form.get('address')
    city = request.form.get('city')
    cur = mysql.connection.cursor()
    cur.execute("""
        UPDATE users
        SET phone=%s, address=%s, city=%s
        WHERE id=%s
    """, (mobile, address, city, current_user.id))
    mysql.connection.commit()
    flash("Contact info updated", "success")
    return redirect(url_for('profile'))
# ------------------------ UPDATE EMERGENCY CONTACTS ------------------------
@app.route('/update_emergency', methods=['POST'])
@login_required
def update_emergency():
    e1_name = request.form.get('e1_name')
    e1_phone = request.form.get('e1_phone')
    e2_name = request.form.get('e2_name')
    e2_phone = request.form.get('e2_phone')
    cur = mysql.connection.cursor()
    cur.execute("""
        UPDATE users
        SET emergency1_name=%s, emergency1_phone=%s,
            emergency2_name=%s, emergency2_phone=%s
        WHERE id=%s
    """, (e1_name, e1_phone, e2_name, e2_phone, current_user.id))
    mysql.connection.commit()
    flash("Emergency contacts updated", "success")
    return redirect(url_for('profile'))
# ------------------------ PANIC ALERT ------------------------
def send_email(to_email, subject, body):
    try:
        msg = MIMEText(body)
        msg['Subject'] = subject
        msg['From'] = app.config['MAIL_USERNAME']
        msg['To'] = to_email
        server = smtplib.SMTP(app.config['MAIL_SERVER'], app.config['MAIL_PORT'])
        server.starttls()
        server.login(app.config['MAIL_USERNAME'], app.config['MAIL_PASSWORD'])
        server.sendmail(app.config['MAIL_USERNAME'], [to_email], msg.as_string())
        server.quit()
        return True
    except Exception as e:
        app.logger.error("Email error: %s", e)
        return False
def send_whatsapp(to_number, body):
    try:
        client = Client(app.config['TWILIO_ACCOUNT_SID'], app.config['TWILIO_AUTH_TOKEN'])
        message = client.messages.create(
            body=body,
            from_=app.config['TWILIO_WHATSAPP_FROM'],
            to=f"whatsapp:{to_number}"
        )
        return message.sid
    except Exception as e:
        app.logger.error("WhatsApp error: %s", e)
        return None
@app.route('/panic', methods=['POST'])
@login_required
def panic():
    data = request.json or {}
    lat = data.get('lat')
    lng = data.get('lng')
    cur = mysql.connection.cursor()
    cur.execute("""
        INSERT INTO panic_events (user_id, latitude, longitude, message_sent, mail_sent, notified_admin)
        VALUES (%s,%s,%s,0,0,0)
    """, (current_user.id, lat, lng))
    mysql.connection.commit()
    event_id = cur.lastrowid
    # Get user data
    c = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    c.execute("SELECT * FROM users WHERE id=%s", (current_user.id,))
    row = c.fetchone()
    body = f"Panic Alert! User {current_user.username} is in danger.\nLocation: {lat}, {lng}"
    # Send email
    if row and row.get('email'):
        if send_email(row['email'], "Panic Alert", body):
            cur.execute("UPDATE panic_events SET mail_sent=1 WHERE id=%s", (event_id,))
            mysql.connection.commit()
    # Send WhatsApp
    if row and row.get('emergency1_phone'):
        if send_whatsapp(row['emergency1_phone'], body):
            cur.execute("UPDATE panic_events SET message_sent=1 WHERE id=%s", (event_id,))
            mysql.connection.commit()
    return jsonify({"status": "ok", "event_id": event_id})
# ------------------------ ADMIN LOGIN ------------------------
ADMIN_EMAIL = "admin@admin.com"
ADMIN_PASSWORD = "admin123"
@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        if email == "admin@admin.com" and password == "admin123":
            session['admin_logged_in'] = True   # VERY IMPORTANT
            return redirect(url_for('admin_dashboard'))
        else:
            flash("Invalid mailid or password", "danger")
            return redirect(url_for('admin_login'))
    return render_template('admin_login.html')
@app.route('/admin/dashboard')
def admin_dashboard():
    if not session.get('admin_logged_in'):
        flash('Please login first', 'warning')
        return redirect(url_for('admin_login'))
    report = [
        {"username": "John", "email": "john@example.com", "panic_count": 2},
        {"username": "Alice", "email": "alice@example.com", "panic_count": 5},
    ]

    return render_template('admin_dashboard.html', report=report)
@app.route('/admin/logout')
def admin_logout():
    session.pop('admin_logged_in', None)
    flash('Logged out successfully', 'success')
    return redirect(url_for('admin_login'))
# ------------------------ LIVE LOCATION ------------------------
@app.route('/live_location')
@login_required
def live_location():
    return render_template('live_location.html')

@app.route("/update_location", methods=["POST"])
def update_location():
    if "user_id" not in session:
        return {"status": "not_logged_in"}
    data = request.get_json()
    lat = data.get("lat")
    lng = data.get("lng")
    cur = mysql.connection.cursor()
    cur.execute("""
        UPDATE users
        SET latitude=%s, longitude=%s
        WHERE id=%s
    """, (lat, lng, session["user_id"]))
    mysql.connection.commit()
    return {"status": "success"}
# ------------------------ RUN APP ------------------------
if __name__ == '__main__':
    app.run(debug=True)
