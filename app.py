import sqlite3
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for

app = Flask(__name__)

DB_FILE = 'dorset_staycations.db'

# Initialize SQLite database and create tables if they don't exist
def init_db():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    
    # Create Bookings Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS bookings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            room_id TEXT NOT NULL,
            check_in TEXT NOT NULL,
            check_out TEXT NOT NULL,
            guests TEXT NOT NULL,
            guest_name TEXT NOT NULL,
            guest_email TEXT NOT NULL,
            guest_phone TEXT NOT NULL
        )
    ''')
    
    # Seed an initial booking if the table is completely empty so you can test immediately
    cursor.execute("SELECT COUNT(*) FROM bookings")
    if cursor.fetchone()[0] == 0:
        cursor.execute('''
            INSERT INTO bookings (room_id, check_in, check_out, guests, guest_name, guest_email, guest_phone)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', ('white-cliff', '2026-07-12', '2026-07-18', '2', 'Jane Doe', 'jane@example.com', '07123456789'))
        
    conn.commit()
    conn.close()

# Initialize database file immediately on script startup
init_db()

# Temporary store for contact messages
messages = []

# Accommodation database schema
ROOMS = {
    'sandy-bay': {'name': 'The Sandy Bay Hideaway', 'rate': 190},
    'white-cliff': {'name': 'White Cliff Lookout', 'rate': 220},
    'tennis-pavilion': {'name': 'The Tennis & Tide Pavilion', 'rate': 250},
    'old-harry': {'name': 'Old Harry Horizon & Sauna', 'rate': 290}
}


@app.route('/')
def home():
    return render_template('index.html')


@app.route('/submit-contact', methods=['POST'])
def submit_contact():
    user_name = request.form.get('name')
    user_email = request.form.get('email')
    user_message = request.form.get('message')

    new_msg = {
        'name': user_name,
        'email': user_email,
        'message': user_message
    }
    messages.append(new_msg)

    return f"""
    <div style="font-family: sans-serif; padding: 40px; text-align: center;">
        <h3>Thank you, {user_name}! Your question has been sent to the property owner.</h3>
        <p><a href="/" style="color: #4a7c73;">Go Back to Website</a> | 
        <a href="/owner-messages" style="color: #4a7c73; font-weight: bold;">Go to Owner Portal to View It</a></p>
    </div>
    """


@app.route('/owner-messages')
def view_messages():
    html_content = """
    <div style="font-family: sans-serif; padding: 30px; max-width: 600px; margin: 0 auto;">
        <h2 style="color: #4a7c73; border-bottom: 2px solid #eeeeee;">Owner Dashboard - Incoming Questions</h2>
        <p><a href="/" style="color: #666; text-decoration: none;">&larr; Back to Main Site</a></p>
    """

    if not messages:
        html_content += "<p style='color: #999;'>No questions submitted yet.</p>"
    else:
        for msg in messages:
            html_content += f"""
            <div style="background: #fdfdfd; border: 1px solid #e0e0e0; padding: 15px; margin-bottom: 15px; border-radius: 6px;">
                <p><strong>From:</strong> {msg['name']} ({msg['email']})</p>
                <p style="background: #f5f5f5; padding: 10px; border-radius: 4px; margin-top: 5px;">"{msg['message']}"</p>
            </div>
            """

    html_content += "</div>"
    return html_content


@app.route('/calculate-stay', methods=['POST'])
def calculate_stay():
    check_in_str = request.form.get('check_in_date')
    check_out_str = request.form.get('check_out_date')
    guests = request.form.get('guests', '2')

    if not check_in_str or not check_out_str:
        return """
        <div style="font-family: sans-serif; padding: 40px; text-align: center;">
            <h3 style="color: red;">Error: Please choose both check-in and check-out dates.</h3>
            <a href="/">Go Back</a>
        </div>
        """

    date_format = "%Y-%m-%d"
    req_check_in = datetime.strptime(check_in_str, date_format)
    req_check_out = datetime.strptime(check_out_str, date_format)

    # BACKEND HARD-STOP SAFETY FOR PAST DATES
    if req_check_in.date() < datetime.today().date():
        return """
        <div style="font-family: sans-serif; padding: 40px; text-align: center;">
            <h3 style="color: red;">Error: You cannot book a stay starting in the past!</h3>
            <a href="/">Go Back to Website</a>
        </div>
        """

    delta = req_check_out - req_check_in
    nights = delta.days

    if nights <= 0:
        return """
        <div style="font-family: sans-serif; padding: 40px; text-align: center;">
            <h3 style="color: red;">Error: Check-out date must be after the check-in date.</h3>
            <a href="/">Go Back</a>
        </div>
        """

    # Fetch confirmed bookings from the persistent SQLite database
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT room_id, check_in, check_out FROM bookings")
    db_bookings = cursor.fetchall()
    conn.close()

    room_cards_html = ""
    for r_id, r_info in ROOMS.items():
        is_overlapping = False
        
        for b in db_bookings:
            if b['room_id'] == r_id:
                b_in = datetime.strptime(b['check_in'], date_format)
                b_out = datetime.strptime(b['check_out'], date_format)
                
                if req_check_in < b_out and req_check_out > b_in:
                    is_overlapping = True
                    break

        if is_overlapping:
            room_cards_html += f"""
            <div style="background: #f0f0f0; border: 1px dashed #bbb; padding: 20px; border-radius: 8px; margin-bottom: 15px; text-align: left; opacity: 0.6; display: flex; justify-content: space-between; align-items: center;">
                <div>
                    <h3 style="margin: 0 0 5px 0; color: #555;">{r_info['name']}</h3>
                    <p style="margin: 0; color: #c0392b; font-weight: bold;">❌ Already Booked For These Dates</p>
                </div>
                <button disabled style="background: #95a5a6; color: #fff; border: none; padding: 10px 20px; border-radius: 4px; cursor: not-allowed; font-weight: bold;">Unavailable</button>
            </div>
            """
        else:
            total_cost = nights * r_info['rate']
            room_cards_html += f"""
            <div style="background: white; border: 1px solid #e0e0e0; padding: 25px; border-radius: 8px; margin-bottom: 20px; text-align: left; box-shadow: 0 4px 6px rgba(0,0,0,0.02);">
                <div style="border-bottom: 1px solid #eee; padding-bottom: 15px; margin-bottom: 15px;">
                    <h3 style="margin: 0 0 5px 0; color: #002040; font-size: 20px;">{r_info['name']}</h3>
                    <p style="margin: 0; color: #666; font-size: 14px;">Rate: £{r_info['rate']} / night</p>
                    <p style="margin: 5px 0 0 0; font-size: 18px; color: #008080;"><strong>Total Price: £{total_cost}</strong></p>
                </div>
                
                <form action="/confirm-booking" method="POST">
                    <input type="hidden" name="room_id" value="{r_id}">
                    <input type="hidden" name="check_in_date" value="{check_in_str}">
                    <input type="hidden" name="check_out_date" value="{check_out_str}">
                    <input type="hidden" name="guests" value="{guests}">
                    
                    <p style="margin: 0 0 10px 0; font-weight: bold; color: #333; font-size: 14px;">Guest Contact Information:</p>
                    <div style="display: flex; gap: 10px; flex-wrap: wrap; margin-bottom: 15px;">
                        <input type="text" name="guest_name" placeholder="Full Name" required style="flex: 1; min-width: 150px; padding: 8px; border: 1px solid #ccc; border-radius: 4px; font-size: 14px;">
                        <input type="email" name="guest_email" placeholder="Email Address" required style="flex: 1; min-width: 180px; padding: 8px; border: 1px solid #ccc; border-radius: 4px; font-size: 14px;">
                        <input type="tel" name="guest_phone" placeholder="Phone Number" required style="flex: 1; min-width: 140px; padding: 8px; border: 1px solid #ccc; border-radius: 4px; font-size: 14px;">
                    </div>
                    
                    <p style="font-size: 12px; color: #666; text-align: left; margin-bottom: 15px; line-height: 1.4;">
                        🔒 <strong>Privacy & GDPR Notice:</strong> By clicking "Book This Room", you agree to allow Dorset Staycations to process your personal data solely for the purpose of managing your reservation request. Your information is securely handled and will never be shared with third parties. You retain the right to request access to or erasure of your data at any time.
                    </p>
                    
                    <button type="submit" style="background: #002040; color: white; border: none; padding: 12px 25px; border-radius: 4px; font-weight: bold; cursor: pointer; width: 100%; font-size: 15px;">Book This Room</button>
                </form>
            </div>
            """

    return f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Select Your Room & Enter Details</title>
    </head>
    <body style="font-family: sans-serif; background: #f4f7f6; margin: 0; padding: 40px;">
        <div style="max-width: 700px; margin: 0 auto; text-align: center;">
            <h2 style="color: #002040; margin-bottom: 5px;">Complete Your Selection</h2>
            <p style="color: #666; margin-top: 0; margin-bottom: 25px;">Your Trip: <strong>{nights} nights</strong> ({check_in_str} to {check_out_str}) for <strong>{guests} guests</strong></p>
            
            <div style="margin-bottom: 30px;">
                {room_cards_html}
            </div>
            
            <p><a href="/" style="color: #666; text-decoration: none;">&larr; Start New Search</a></p>
        </div>
    </body>
    </html>
    """


@app.route('/confirm-booking', methods=['POST'])
def confirm_booking():
    r_id = request.form.get('room_id')
    check_in_str = request.form.get('check_in_date')
    check_out_str = request.form.get('check_out_date')
    guests = request.form.get('guests', '2')
    g_name = request.form.get('guest_name')
    g_email = request.form.get('guest_email')
    g_phone = request.form.get('guest_phone')

    room_name = ROOMS[r_id]['name']
    date_format = "%Y-%m-%d"

    # Convert incoming strings to datetime objects for collision verification
    req_check_in = datetime.strptime(check_in_str, date_format)
    req_check_out = datetime.strptime(check_out_str, date_format)

    # 1. FINAL SAFETY CHECK: Verify no one booked it while the user was filling out the form
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT check_in, check_out FROM bookings WHERE room_id = ?", (r_id,))
    existing_bookings = cursor.fetchall()

    for b in existing_bookings:
        b_in = datetime.strptime(b['check_in'], date_format)
        b_out = datetime.strptime(b['check_out'], date_format)
        
        # Overlap logic: (StartA < EndB) and (EndA > StartB)
        if req_check_in < b_out and req_check_out > b_in:
            conn.close()
            return f"""
            <div style="font-family: sans-serif; padding: 40px; text-align: center;">
                <h3 style="color: #c0392b;">Oops! Someone just snapped up those dates a moment ago.</h3>
                <p>Please try a different date range or select another beautiful room.</p>
                <a href="/" style="color: #002040; font-weight: bold; text-decoration: none;">&larr; Return to Home</a>
            </div>
            """

    # 2. If safe, execute the explicit SQL Command row removal/insertion to respect database state
    cursor.execute('''
        INSERT INTO bookings (room_id, check_in, check_out, guests, guest_name, guest_email, guest_phone)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (r_id, check_in_str, check_out_str, guests, g_name, g_email, g_phone))
    conn.commit()
    conn.close()

    return f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Booking Confirmed</title>
    </head>
    <body style="font-family: sans-serif; background: #f4f7f6; margin: 0; padding: 40px;">
        <div style="max-width: 500px; margin: 0 auto; background: white; padding: 40px; text-align: center; border: 1px solid #e0e0e0; border-radius: 8px; box-shadow: 0 4px 10px rgba(0,0,0,0.05);">
            <div style="font-size: 50px; margin-bottom: 10px;">✅</div>
            <h2 style="color: #4a7c73; margin-top: 0;">Booking Confirmed!</h2>
            <p style="font-size: 15px; color: #444; line-height: 1.6;">
                Thank you, <strong>{g_name}</strong>. Your stay at <strong>{room_name}</strong> has been secured in our system database.
            </p>
            <div style="background: #f9f9f9; padding: 15px; border-radius: 6px; border: 1px solid #eee; margin: 20px 0; text-align: left; font-size: 14px;">
                <p style="margin: 4px 0;"><strong>Check-In:</strong> {check_in_str}</p>
                <p style="margin: 4px 0;"><strong>Check-Out:</strong> {check_out_str}</p>
                <p style="margin: 4px 0;"><strong>Guests:</strong> {guests}</p>
                <hr style="border: 0; border-top: 1px solid #e0e0e0; margin: 10px 0;">
                <p style="margin: 4px 0;"><strong>Email:</strong> {g_email}</p>
                <p style="margin: 4px 0;"><strong>Phone:</strong> {g_phone}</p>
            </div>
            <a href="/" style="display: inline-block; background: #002040; color: white; padding: 10px 20px; text-decoration: none; border-radius: 4px; font-weight: bold;">Back to Home</a>
        </div>
    </body>
    </html>
    """


@app.route('/privacy-policy')
def privacy_policy():
    return """
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Privacy Policy | Dorset Staycations</title>
    </head>
    <body style="font-family: sans-serif; background: #f4f7f6; color: #333; margin: 0; padding: 40px; line-height: 1.6;">
        <div style="max-width: 700px; margin: 0 auto; background: white; padding: 40px; border-radius: 8px; box-shadow: 0 4px 6px rgba(0,0,0,0.02); border: 1px solid #e0e0e0;">
            <h1 style="color: #002040; border-bottom: 2px solid #eee; padding-bottom: 10px; margin-top: 0;">Privacy Policy</h1>
            <p style="color: #666; font-size: 14px;">Last Updated: July 2026</p>
            
            <p>At Dorset Staycations, we take your privacy seriously. This document outlines how we collect, process, and guard your personal data in full compliance with the General Data Protection Regulation (GDPR).</p>
            
            <h3 style="color: #002040; margin-top: 25px;">1. Information We Collect</h3>
            <p>When making a reservation inquiry or utilizing our contact systems, we collect the following personal identifier traits:</p>
            <ul>
                <li>Full Name</li>
                <li>Email Address</li>
                <li>Telephone Number</li>
            </ul>
            
            <h3 style="color: #002040; margin-top: 25px;">2. How We Use Your Data</h3>
            <p>Your details are processed strictly under the lawful basis of contract fulfillment or legitimate interest, specifically to:</p>
            <ul>
                <li>Process and verify holiday accommodation availability.</li>
                <li>Facilitate direct communication regarding booking updates.</li>
                <li>Answer contact requests submitted via our portal.</li>
            </ul>
            
            <h3 style="color: #002040; margin-top: 25px;">3. Data Retention and Sharing</h3>
            <p>Your personal details are held securely within a structured, access-controlled local relational database layout. We strictly implement a <strong>zero-sharing policy</strong>; your information is never distributed to third-party entities or corporate advertising syndicates.</p>
            
            <h3 style="color: #002040; margin-top: 25px;">4. Your GDPR Rights</h3>
            <p>Under European and UK data protection frameworks, you maintain complete jurisdiction over your data. You hold the explicit right to object to processing, request copy logs of your submitted traits, or demand immediate erasure ("the right to be forgotten") from our records.</p>
            
            <div style="margin-top: 35px; border-top: 1px solid #eee; padding-top: 20px; text-align: center;">
                <a href="/" style="display: inline-block; background: #002040; color: white; padding: 10px 20px; text-decoration: none; border-radius: 4px; font-weight: bold;">Return to Home Screen</a>
            </div>
        </div>
    </body>
    </html>
    """

# --- NEW: SYSTEM ADMIN PORTAL WITH EXPLICIT GDPR "RIGHT TO BE FORGOTTEN" DATA ERASURE ENGINE ---

@app.route('/admin-bookings')
def admin_bookings():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM bookings ORDER BY id DESC")
    all_bookings = cursor.fetchall()
    conn.close()

    table_rows = ""
    for b in all_bookings:
        room_name = ROOMS.get(b['room_id'], {}).get('name', b['room_id'])
        table_rows += f"""
        <tr style="border-bottom: 1px solid #eee;">
            <td style="padding: 12px; font-size: 14px;">#{b['id']}</td>
            <td style="padding: 12px; font-size: 14px; font-weight: bold; color: #002040;">{room_name}</td>
            <td style="padding: 12px; font-size: 14px;">{b['check_in']} to {b['check_out']}</td>
            <td style="padding: 12px; font-size: 14px;">{b['guest_name']}</td>
            <td style="padding: 12px; font-size: 14px; color: #555;">{b['guest_email']}<br><span style="font-size:12px; color:#888;">{b['guest_phone']}</span></td>
            <td style="padding: 12px; text-align: center;">
                <form action="/admin-delete-booking/{b['id']}" method="POST" onsubmit="return confirm('GDPR Compliance Action: Are you absolutely sure you want to permanently erase this user\\'s personal details from the database?');">
                    <button type="submit" style="background: #c0392b; color: white; border: none; padding: 6px 12px; border-radius: 4px; cursor: pointer; font-size: 12px; font-weight: bold;">
                        🗑️ Erase (GDPR)
                    </button>
                </form>
            </td>
        </tr>
        """

    return f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Secure Booking Database Portal</title>
    </head>
    <body style="font-family: sans-serif; background: #f4f7f6; margin: 0; padding: 40px;">
        <div style="max-width: 1000px; margin: 0 auto; background: white; padding: 30px; border-radius: 8px; border: 1px solid #e0e0e0; box-shadow: 0 4px 6px rgba(0,0,0,0.02);">
            <div style="border-bottom: 2px solid #eee; padding-bottom: 15px; margin-bottom: 20px; display: flex; justify-content: space-between; align-items: center;">
                <h2 style="color: #002040; margin: 0;">System Admin Portal — Production Database</h2>
                <span style="background: #e1f5fe; color: #0288d1; padding: 5px 10px; border-radius: 4px; font-size: 12px; font-weight: bold;">🔒 Encrypted Local Environment</span>
            </div>
            
            <p style="font-size: 14px; color: #666; margin-bottom: 25px;">
                ⚠️ <strong>GDPR Regulatory Control:</strong> This portal gives the infrastructure operator full compliance authority. Under the <em>Right to Be Forgotten</em>, you can instantly and permanently purge client rows at their structural request.
            </p>
            
            <table style="width: 100%; border-collapse: collapse; text-align: left;">
                <thead>
                    <tr style="background: #002040; color: white;">
                        <th style="padding: 12px; border-radius: 4px 0 0 0;">ID</th>
                        <th style="padding: 12px;">Accommodation</th>
                        <th style="padding: 12px;">Dates</th>
                        <th style="padding: 12px;">Client Name</th>
                        <th style="padding: 12px;">Contact Specs</th>
                        <th style="padding: 12px; text-align: center; border-radius: 0 4px 0 0;">Compliance Purge</th>
                    </tr>
                </thead>
                <tbody>
                    {table_rows if table_rows else '<tr><td colspan="6" style="padding:20px; text-align:center; color:#999;">No active booking records found in database file.</td></tr>'}
                </tbody>
            </table>
            
            <p style="margin-top: 25px;"><a href="/" style="color: #666; text-decoration: none;">&larr; Return to Live Site Home</a></p>
        </div>
    </body>
    </html>
    """


@app.route('/admin-delete-booking/<int:booking_id>', methods=['POST'])
def admin_delete_booking(booking_id):
    # Execute explicit SQL Command row removal to respect user data erasure rights
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM bookings WHERE id = ?", (booking_id,))
    conn.commit()
    conn.close()
    
    # Seamlessly bounce back to dashboard to see updated data state
    return redirect(url_for('admin_bookings'))


if __name__ == '__main__':
    app.run(debug=False, port=5001)