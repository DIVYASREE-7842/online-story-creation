from flask import Flask, render_template, request, redirect, url_for, flash, session, send_file,jsonify
import mysql.connector
from itsdangerous import URLSafeTimedSerializer
from flask_mail import Mail, Message
import os
import io
import csv,random,string
from flask import Response
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
import requests
app = Flask(__name__)
app.secret_key = 'your_secret_key'

# Setup mail (example with Gmail)
app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USERNAME'] = 'lovelydivya977@gmail.com'
app.config['MAIL_PASSWORD'] = 'mxrh xrzu tpxw trbi'
mail = Mail(app)

# Serializer for tokens
s = URLSafeTimedSerializer(app.secret_key)

# ---------------- DB CONNECTION HELPER ----------------
def get_db_connection():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="7842557971",
        database="story_fls_db"
    )

# ---------------- UPLOAD SETTINGS ----------------
app.config['UPLOAD_FOLDER'] = 'static/uploads'
app.config['ALLOWED_EXTENSIONS'] = {'png', 'jpg', 'jpeg', 'gif'}
def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']

# ---------------- LOGIN REQUIRED DECORATOR ----------------
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            if request.headers.get('Content-Type') == 'application/json':
                return jsonify({"error": "Login required"}), 401
            flash("Please login to access this page.", "warning")
            return redirect(url_for('login_page'))
        return f(*args, **kwargs)
    return decorated_function


# ---------------- REGISTER ----------------
# API configuration
api_id = "bkgwS1F2bFhGOHVBeUJLUUtiZEZiemtydmtuMk8xbGV1Nlo4UEVoYQ=="
base_url = 'https://api.countrystatecity.in/v1'
headers = {
    'X-CSCAPI-KEY': api_id,
}
# ------------ API Helper ------------
@app.route('/api/countries')
def get_countries():
    try:
        response = requests.get(f"{base_url}/countries", headers=headers)
        return jsonify(response.json())
    except Exception as e:
        return jsonify({"error": str(e)})

@app.route('/api/countries/<country_code>/states')
def get_states(country_code):
    try:
        response = requests.get(f"{base_url}/countries/{country_code}/states", headers=headers)
        return jsonify(response.json())
    except Exception as e:
        return jsonify({"error": str(e)})

@app.route('/api/countries/<country_code>/states/<state_code>/cities')
def get_cities(country_code, state_code):
    try:
        response = requests.get(f"{base_url}/countries/{country_code}/states/{state_code}/cities", headers=headers)
        return jsonify(response.json())
    except Exception as e:
        return jsonify({"error": str(e)})

    
# Helper functions to get names from codes
def get_country_name(country_code):
    try:
        response = requests.get(f"{base_url}/countries/{country_code}", headers=headers)
        if response.status_code == 200:
            return response.json().get('name', 'Unknown Country')
        else:
            return 'Unknown Country'
    except:
        return 'Unknown Country'

def get_state_name(country_code, state_code):
    try:
        response = requests.get(f"{base_url}/countries/{country_code}/states/{state_code}", headers=headers)
        if response.status_code == 200:
            return response.json().get('name', 'Unknown State')
        else:
            return 'Unknown State'
    except:
        return 'Unknown State'

def get_city_name(country_code, state_code, city_code):
    try:
        response = requests.get(f"{base_url}/countries/{country_code}/states/{state_code}/cities", headers=headers)
        if response.status_code == 200:
            cities = response.json()
            
            # If the API returns a list of cities, find the matching one
            if isinstance(cities, list):
                for city in cities:
                    # Try matching by ID
                    if str(city.get('id')) == str(city_code):
                        return city.get('name', 'Unknown City')
                    # Try matching by ISO2 code  
                    if str(city.get('iso2')) == str(city_code):
                        return city.get('name', 'Unknown City')
                    # Try matching by name
                    if city.get('name') == city_code:
                        return city_code
            
            return 'Unknown City'
        else:
            return 'Unknown City'
    except Exception as e:
        print(f"Exception in get_city_name: {e}")
        return 'Unknown City'
    
# --------------------------------------
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        try:
            username = request.form['username']
            gender = request.form['gender']
            country_code = request.form['country']  # This is country code like "IN"
            state_code = request.form['state']      # This is state code like "AP"
            city_code = request.form['city']        # This is city code/ID
            dob = request.form['dob']
            phone = request.form['phone']
            address = request.form['address']
            email = request.form['email']
            skills = request.form.getlist('skills')
            skill = ','.join(skills).strip()
            password = request.form['password']
            confirm_password = request.form['confirm_password']
            profile_photo = request.files.get('profile_photo')
            
            if password != confirm_password:
                flash('Passwords do not match!', 'danger')
                return redirect(url_for('register'))

            filename = None
            if profile_photo and allowed_file(profile_photo.filename):
                filename = secure_filename(profile_photo.filename)
                photo_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                profile_photo.save(photo_path)
            else:
                flash('Invalid or missing profile photo!', 'danger')
                return redirect(url_for('register'))
            
            # Get the city NAME from the city code/ID (since city_id column stores names)
            city_name = get_city_name(country_code, state_code, city_code)
            
            conn = get_db_connection()
            cursor = conn.cursor(dictionary=True)
            hashed_password = generate_password_hash(password)

            cursor.execute(
                """INSERT INTO user 
                (username, gender, country_id, state_id, city_id,  
                 dob, phone, address, email, skills, password_hash, photo) 
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
                (username, gender, country_code, state_code, city_name,  # country code, state code, city name
                 dob, phone, address, email, skill, hashed_password, filename)
            )
            conn.commit()
            flash('Registration successful! Please log in.', 'success')
            return redirect(url_for('login_page'))

        except mysql.connector.IntegrityError:
            flash('Username or email already exists.', 'danger')
        except Exception as e:
            flash(f"Error: {e}", 'danger')
        finally:
            try:
                cursor.close()
                conn.close()
            except:
                pass

    return render_template('register.html')
    # -------------- CSV ------------
@app.route("/export_csv")
def export_csv():
    try:
        user_id = session.get("user_id")
        if not user_id:
            return "You must be logged in to export your stories.", 403

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        # Only fetch stories for this admin
        cursor.execute("SELECT * FROM story WHERE user_id = %s", (user_id,))
        rows = cursor.fetchall()

        if not rows:
            return "No stories found for this user.", 404

        header = rows[0].keys()

        # Streaming CSV
        def generate():
            data = csv.writer(Echo())
            yield data.writerow(header)
            for row in rows:
                yield data.writerow(row.values())

        return Response(
            generate(),
            mimetype="text/csv",
            headers={"Content-Disposition": "attachment;filename=my_stories.csv"}
        )
    except Exception as e:
        return f"Error: {e}"
    finally:
        cursor.close()
        conn.close()


# Helper class for csv.writer
class Echo:
    def write(self, value):
        return value
    
# --------- Helper function to generate captcha ---------
# --- Generate captcha ---
def gen_captcha():
    return ''.join(random.choices(string.ascii_uppercase + string.digits, k=5))

# --- Login page ---
@app.route("/login", methods=["GET"])
def login_page():
    captcha_text = gen_captcha()
    session["captcha_text"] = captcha_text
    return render_template("login.html", captcha_text=captcha_text)

# --- Refresh captcha ---
@app.route("/captcha", methods=["GET"])
def refresh_captcha():
    captcha_text = gen_captcha()
    session["captcha_text"] = captcha_text
    return jsonify({"captcha": captcha_text})

# --- AJAX login ---
@app.route("/api/login", methods=["POST"])
def api_login():
    data = request.get_json() or {}
    username = data.get("username", "").strip()
    password = data.get("password", "").strip()
    captcha_input = data.get("captcha", "").strip().upper()

    # Validate captcha
    if captcha_input != session.get("captcha_text", "").upper():
        return jsonify({"success": False, "message": "Invalid captcha"})

    # Check user credentials
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM user WHERE username=%s", (username,))
    user = cursor.fetchone()

    cursor.close()
    conn.close()
    
    if user and check_password_hash(user["password_hash"], password):
        session["user_id"] = user["user_id"]
        return jsonify({"success": True, "message": "Login successful"})
    else:
        return jsonify({"success": False, "message": "Invalid username or password"})

# ---------------- ADMIN STORIES -------------
@app.route('/admin')
def admin_stories():
    if 'user_id' not in session:
        flash('Please login to view your profile', 'warning')
        return redirect(url_for('login_page'))
    
   
    conn = None
    cursor = None
    user = None
    stories = []

    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        # ✅ Fetch user details
        cursor.execute("SELECT * FROM user WHERE user_id = %s", (session['user_id'],))
        user = cursor.fetchone()

        if not user:
            flash('User not found', 'danger')
            return redirect(url_for('login_page'))
        
        # ✅ Fetch stories
        cursor.execute("SELECT * FROM story WHERE user_id = %s ORDER BY created_at DESC", (session['user_id'],))
        stories = cursor.fetchall()
        
    except Exception as e:
        flash(f"Error loading profile: {e}", "danger")
        return redirect(url_for('home'))

    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()  

    return render_template(
        'admin_stories.html',
        stories=stories,
    )
# --------------Account ----------
@app.route('/account', methods=['GET', 'POST'])
def account():
    if 'user_id' not in session:
        flash("Please log in to access your account.", "warning")
        return redirect(url_for('login_page'))
    
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT * FROM user WHERE user_id=%s", (session['user_id'],))
    user = cursor.fetchone()
    
    if not user:
        flash("User not found.", "danger")
        return redirect(url_for('login_page'))

    
    
    if request.method == 'POST':
        try:
            new_name = request.form['username']
            gender = request.form['gender']
            # Get codes/IDs instead of names
            country_id = request.form['country_code']
            state_id = request.form['state_code']
            city_id = request.form['city_id']            
            email = request.form['email']
            dob = request.form['dob']
            phone = request.form['phone']
            address = request.form['address']

            skills = request.form.getlist('skills')
            skill = ','.join(skills).strip()

            # Password update
            old_password = request.form.get('old_password', '')
            new_password = request.form.get('new_password', '')
            confirm_password = request.form.get('confirm_password', '')
            hashed_password = user['password_hash']  # keep old password by default
            if old_password and new_password:
                if not check_password_hash(user['password_hash'], old_password):
                    flash("Old password is incorrect.", "danger")
                    return redirect(url_for('account'))
                if new_password != confirm_password:
                    flash("New passwords do not match.", "danger")
                    return redirect(url_for('account'))
                hashed_password = generate_password_hash(new_password)

            # Profile photo upload
            photo_file = request.files.get('profile_photo')
            photo_filename = user['photo']  # keep old photo
            if photo_file and photo_file.filename != '':
                if allowed_file(photo_file.filename):
                    filename = secure_filename(photo_file.filename)
                    photo_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                    photo_file.save(photo_path)
                    photo_filename = filename
                else:
                    flash("Invalid file type for profile photo.", "danger")
                    return redirect(url_for('account'))
            
            # Get country, state, city names from codes
            city_name = get_city_name(country_id, state_id, city_id)
            
            cursor.execute("""
                UPDATE user
                SET username=%s, gender=%s, country_id=%s, state_id=%s, city_id=%s, 
                     dob=%s, phone=%s, address=%s, skills=%s,
                    password_hash=%s, photo=%s, email=%s
                WHERE user_id=%s
            """, (new_name, gender, country_id, state_id,
                   city_name, dob, phone, address, skill,
                  hashed_password, photo_filename, email, session['user_id']))
            conn.commit()

            flash("Account updated successfully!", "success")
            return redirect(url_for('profile'))
        
        except Exception as e:
            conn.rollback()
            print("❌ Update Error:", str(e))
            flash("Update failed: " + str(e), "danger")
        finally:
            cursor.close()
            conn.close()

    return render_template('account.html', user=user)
    # ---------------- LOGOUT ----------------
@app.route('/logout')
def logout():
    session.clear()
    flash("Logged out successfully!", "info")
    return redirect(url_for('home'))

    # ---------------- HOME PAGE ----------------
@app.route('/')
def home():
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""
            SELECT story.*, user.username 
            FROM story 
            LEFT JOIN user ON story.user_id = user.user_id 
            ORDER BY story.created_at DESC
        """)

        stories = cursor.fetchall()

        cursor.execute("""
            SELECT COUNT(*) AS total_stories,
                COALESCE(SUM(downloads), 0) AS total_downloads,
                COALESCE(SUM(purchases), 0) AS total_purchases
            FROM story
        """)

        stats = cursor.fetchone()
    except Exception as e:
        flash(f"Error loading stories: {e}", "danger")
        stories, stats = [], {}

    finally:
        try:
            cursor.close()
            conn.close()
        except:
            pass
    return render_template('home.html', stories=stories, stats=stats)

    # ---------------- DOWNLOADS ----------------
@app.route('/downloads/<int:id>')
def download(id):
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("UPDATE story SET downloads = downloads + 1 WHERE id=%s", (id,))
        conn.commit()
    except Exception as e:
        flash(f"Error updating downloads: {e}", "danger")
    finally:
        cursor.close()
        conn.close()
    return redirect(url_for('home'))

#----------- Download -------------
@app.route('/download/<int:id>')
def download_story(id):    
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT * FROM story WHERE id = %s", (id,))
    story = cursor.fetchone()

    cursor.close()
    conn.close()

    if not story:
        flash("Story not found", "danger")
        return redirect(url_for('view_stories'))
    
    file_data = io.BytesIO()
    file_data.write(story['content'].encode('utf-8'))
    file_data.seek(0)
    return send_file(
        file_data,
        as_attachment=True,
        download_name=f"{story['title']}.txt",
        mimetype='text/plain'
    )

    # --------------------Like Story---------------------
@app.route('/like/<int:id>', methods=['POST'])
def like_story(id):
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("UPDATE story SET likes = likes + 1 WHERE id = %s", (id,))
        conn.commit()
    except Exception as e:
        flash(f"Error liking story: {e}", "danger")
    finally:
        try:
            cursor.close()
            conn.close()
        except:
            pass
    return redirect(url_for('view', id=id))

# ----------- Dislike Story ---------------
@app.route('/dislike/<int:id>', methods=['POST'])
def dislike_story(id):
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("UPDATE story SET dislikes = dislikes + 1 WHERE id = %s", (id,))
        conn.commit()
    except Exception as e:
        flash(f"Error disliking story: {e}", "danger")
    finally:
        try:
            cursor.close()
            conn.close()
        except:
            pass
    return redirect(url_for('view', id=id))
# ---------------- CREATE STORY ----------------
@app.route('/create', methods=['GET', 'POST'])
@login_required
def create():
    if request.method == 'POST':
        title = request.form['title']
        genre = request.form['genre']
        content = request.form['content']
        author = request.form['author']
        auth_file = request.files['auth_pp']
        auth_pp = None

        if auth_file and allowed_file(auth_file.filename):
            auth_pp = secure_filename(auth_file.filename)
            uploads_dir = os.path.join(app.root_path, app.config['UPLOAD_FOLDER'])
            os.makedirs(uploads_dir, exist_ok=True)
            file_path = os.path.join(uploads_dir, auth_pp)
            auth_file.save(file_path)
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            query = """
                INSERT INTO story (title, genre, content, author, auth_pp, user_id) 
                VALUES (%s, %s, %s, %s, %s, %s)
            """
            cursor.execute(query, (title, genre, content, author, auth_pp, session['user_id']))
            conn.commit()

            flash("Story created successfully!", "success")
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return 'Story created successfully!'
            return redirect(url_for('home'))
        
        except Exception as e:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
              return f"Error: {str(e)}", 500
            flash(f"Error creating story: {e}", "danger")
            return redirect(url_for('create'))
        finally:
            cursor.close()
            conn.close()
    return render_template('create.html')

#  ------------ VIEW STORY ----------------
@app.route("/view/<int:id>")
def view(id):
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM story WHERE id = %s", (id,))
        story = cursor.fetchone()

        if not story:
            flash("Story not found!", "warning")
            return redirect(url_for("view_stories"))
        
        if 'user_id' in session and story['user_id'] == session['user_id']:
            return render_template("view_admin.html", story=story) 
        
        return render_template("view_user.html", story=story)
    
    except Exception as e:
        flash(f"Error loading story: {e}", "danger")
        return redirect(url_for("view_stories"))
    finally:
        try:
            cursor.close()
            conn.close()
        except:
            pass

# ---------------view story -profile ----------
@app.route("/profile/view/<int:id>")
def view_story_profile(id):
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM story WHERE id = %s", (id,))
        story = cursor.fetchone()

        if not story:
            flash("Story not found!", "warning")
            return redirect(url_for("profile"))
        
        if 'user_id' in session and story['user_id'] == session['user_id']:
            return render_template("view_profile.html", story=story) 
        return render_template("view_profile.html")
    
    except Exception as e:
        flash(f"Error loading story: {e}", "danger")
        return redirect(url_for("profile"))
    finally:
        try:
            cursor.close()
            conn.close()
        except:
            pass

    # -------------- VIEW ALL STORIES ----------
@app.route('/viewstories')
def view_stories():
    try:
        # Get page number from query params (default = 1)
        page = request.args.get('page', 1, type=int)
        per_page = 6  # number of stories per page

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        # Get total number of stories
        cursor.execute("SELECT COUNT(*) AS total FROM story")
        total_stories = cursor.fetchone()['total']

        # Calculate total pages
        total_pages = (total_stories + per_page - 1) // per_page

        # Fetch only stories for this page
        offset = (page - 1) * per_page
        cursor.execute("SELECT * FROM story LIMIT %s OFFSET %s", (per_page, offset))
        stories = cursor.fetchall()
    except Exception as e:
        flash(f"Error loading story: {e}", "danger")
        stories = []
        page = 1
        total_pages = 1
    finally:
        try:
            cursor.close()
            conn.close()
        except:
            pass
    return render_template(
        'all_stories.html',
        stories=stories,
        page=page,
        total_pages=total_pages
    )


    # ---------------- SEARCH STORY ----------------
@app.route('/search')
def search():
    query = request.args.get('q', '').strip()
    page = request.args.get('page', 1, type=int)
    per_page = 3  # Number of results per page

    if not query:
        flash("Please enter a search term.", "warning")
        return redirect(url_for('home'))

    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        # Count total matching results
        cursor.execute("""
            SELECT COUNT(*) AS total 
            FROM story 
            WHERE title LIKE %s OR genre LIKE %s OR author LIKE %s
        """, (f'%{query}%', f'%{query}%', f'%{query}%'))
        total_results = cursor.fetchone()['total']

        # Fetch only results for current page
        offset = (page - 1) * per_page
        cursor.execute("""
            SELECT * FROM story 
            WHERE title LIKE %s OR genre LIKE %s OR author LIKE %s 
            ORDER BY created_at DESC 
            LIMIT %s OFFSET %s
        """, (f'%{query}%', f'%{query}%', f'%{query}%', per_page, offset))
        results = cursor.fetchall()

        total_pages = (total_results + per_page - 1) // per_page

    except Exception as e:
        flash(f"Error searching: {e}", "danger")
        results = []
        total_pages = 0

    finally:
        cursor.close()
        conn.close()

    return render_template('search.html', stories=results, query=query, page=page, total_pages=total_pages)

    # ---------------- UPDATE STORY ----------------
@app.route('/update/<int:id>', methods=['GET', 'POST'])
def update_story(id):
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM story WHERE id=%s", (id,))
        story = cursor.fetchone()

        if not story:
            flash("Story not found.", "danger")
            return redirect(url_for('view_stories'))
        
        if request.method == 'POST':
            title = request.form['title']
            genre = request.form['genre']
            content = request.form['content']
            author = request.form['author']

            # Handle file upload
            photo_file = request.files.get('auth_pp')
            if photo_file and photo_file.filename != '':
                filename = secure_filename(photo_file.filename)
                uploads_dir = os.path.join(app.root_path, app.config['UPLOAD_FOLDER'])
                os.makedirs(uploads_dir, exist_ok=True)
                file_path = os.path.join(uploads_dir, filename)
                photo_file.save(file_path)

                cursor.execute("""
                    UPDATE story 
                    SET title=%s, genre=%s, content=%s, author=%s, auth_pp=%s
                    WHERE id=%s
                """, (title, genre, content, author, filename, id))
            else:
                cursor.execute("""
                    UPDATE story 
                    SET title=%s, genre=%s, content=%s, author=%s
                    WHERE id=%s
                """, (title, genre, content, author, id))
            conn.commit()

            flash("Story updated successfully!", "success")
            return redirect(url_for('view', id=id))
    
        return render_template('update.html', story=story)
    except Exception as e:
        flash(f"Error updating story: {e}", "danger")
        return redirect(url_for('view_stories'))
    finally:
        try:
            cursor.close()
            conn.close()
        except:
            pass

# --------------- update story-profile ----------
@app.route('/profile/update/<int:id>', methods=['GET', 'POST'])
def update_from_profile(id):
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM story WHERE id=%s", (id,))
        story = cursor.fetchone()

        if not story:
            flash("Story not found.", "danger")
            return redirect(url_for('view_stories'))
        
        if request.method == 'POST':
            title = request.form['title']
            genre = request.form['genre']
            content = request.form['content']
            author = request.form['author']

            # Handle file upload
            photo_file = request.files.get('auth_pp')
            if photo_file and photo_file.filename != '':
                filename = secure_filename(photo_file.filename)
                uploads_dir = os.path.join(app.root_path, app.config['UPLOAD_FOLDER'])
                os.makedirs(uploads_dir, exist_ok=True)
                file_path = os.path.join(uploads_dir, filename)
                photo_file.save(file_path)

                cursor.execute("""
                    UPDATE story 
                    SET title=%s, genre=%s, content=%s, author=%s, auth_pp=%s
                    WHERE id=%s
                """, (title, genre, content, author, filename, id))
            else:
                cursor.execute("""
                    UPDATE story 
                    SET title=%s, genre=%s, content=%s, author=%s
                    WHERE id=%s
                """, (title, genre, content, author, id))
            conn.commit()

            flash("Story updated successfully!", "success")
            return redirect(url_for('profile', id=id))
    
        return render_template('update_profile.html', story=story)
    except Exception as e:
        flash(f"Error updating story: {e}", "danger")
        return redirect(url_for('profile'))
    finally:
        try:
            cursor.close()
            conn.close()
        except:
            pass

# ---------------- DELETE STORY ----------------
@app.route('/delete/<int:id>', methods=['POST'])
@login_required
def delete_story(id):
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM story WHERE id = %s", (id,))
        story = cursor.fetchone()

        if not story:
            flash("Story not found!", "danger")
            return redirect(url_for('home'))
        
        # Restrict deletion to the owner
        if story['user_id'] != session['user_id']:
            flash("You are not allowed to delete this story.", "danger")
            return redirect(url_for('home'))
        
        cursor.execute("DELETE FROM story WHERE id = %s AND user_id = %s", (id, session['user_id']))
        conn.commit()

        flash("Story deleted successfully!", "success")
    except Exception as e:
        flash(f"Error deleting story: {e}", "danger")
    finally:
        cursor.close()
        conn.close()
    return redirect(url_for('home'))


# -------------delete button- profile--------------
@app.route('/delete_profile/<int:id>', methods=['POST'])
@login_required
def delete_from_profile(id):
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM story WHERE id = %s", (id,))
        story = cursor.fetchone()

        if not story:
            flash("Story not found!", "danger")
            return redirect(url_for('profile'))

        if story['user_id'] != session['user_id']:
            flash("You are not allowed to delete this story.", "danger")
            return redirect(url_for('profile'))

        cursor.execute("DELETE FROM story WHERE id = %s AND user_id = %s", (id, session['user_id']))
        conn.commit()

        flash("Story deleted successfully!", "success")
    except Exception as e:
        flash(f"Error deleting story: {e}", "danger")
    finally:
        cursor.close()
        conn.close()
    return redirect(url_for('profile'))


# ---------------- PROFILE ----------------
def get_weather(city, state, country, api_key):
    # More accurate query: "city,state,country"
    query = f"{city},{state},{country}" if state else f"{city},{country}"
    url = f"http://api.openweathermap.org/data/2.5/weather?q={query}&appid={api_key}&units=metric"
    response = requests.get(url)

    if response.status_code == 200:
        data = response.json()
        return {
            "city": data.get("name"),
            "temperature": data["main"]["temp"],
            "humidity": data["main"]["humidity"],
            "wind_speed": data["wind"]["speed"],
            "description": data["weather"][0]["description"].title()
        }
    return None


@app.route('/profile')
def profile():
    if 'user_id' not in session:
        return redirect(url_for('login_page'))
    
   
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    # fetch user record
    cursor.execute("SELECT * FROM user WHERE user_id = %s", (session['user_id'],))
    user = cursor.fetchone()

    
    stories = []
    
    if not user:
        return redirect(url_for('login_page'))
    cursor.execute("SELECT * FROM story WHERE user_id = %s ORDER BY created_at DESC", (session['user_id'],))
    stories = cursor.fetchall()

    conn.close()
    cursor.close()

    # helper functions
    country_name = get_country_name(user["country_id"]) if user.get("country_id") else "Unknown Country"
    state_name   = get_state_name(user["country_id"], user["state_id"]) if user.get("state_id") else None
    city_name    = get_city_name(user["country_id"], user["state_id"], user["city_id"]) if user.get("city_id") else None

    # fetch weather
    weather_data = None
    if city_name and country_name and country_name != "Unknown Country":
        api_key = "89b2740cdf1c00198dc20eaf9cf4fe4f"  # OpenWeather API key
        weather_data = get_weather(city_name, state_name, country_name, api_key)

    return render_template(
        "profile.html",
        user=user,
        stories=stories,
        country_name=country_name,
        state_name=state_name,
        city_name=city_name,
        weather_data=weather_data
    )

# @app.route('/profile')
# def profile():
#     if 'user_id' not in session:
#         flash('Please login to view your profile', 'warning')
#         return redirect(url_for('login_page'))
    
   
#     conn = None
#     cursor = None
#     user = None
#     stories = []

#     try:
#         conn = get_db_connection()
#         cursor = conn.cursor(dictionary=True)

#         # ✅ Fetch user details
#         cursor.execute("SELECT * FROM user WHERE user_id = %s", (session['user_id'],))
#         user = cursor.fetchone()

#         if not user:
#             flash('User not found', 'danger')
#             return redirect(url_for('login_page'))
        
#         # ✅ Fetch stories
#         cursor.execute("SELECT * FROM story WHERE user_id = %s ORDER BY created_at DESC", (session['user_id'],))
#         stories = cursor.fetchall()
        
#     except Exception as e:
#         flash(f"Error loading profile: {e}", "danger")
#         return redirect(url_for('home'))

#     finally:
#         if cursor:
#             cursor.close()
#         if conn:
#             conn.close()

#     # ✅ Convert IDs → Names using API helpers
#     country_name = get_country_name(user["country_id"]) if user and user.get("country_id") else "Unknown Country"
#     state_name = get_state_name(user["country_id"], user["state_id"]) if user and user.get("state_id") else "Unknown State"
#     city_name = get_city_name(user["country_id"], user["state_id"], user["city_id"]) if user and user.get("city_id") else "Unknown City"

#     return render_template(
#         'profile.html',
#         user=user,
#         stories=stories,
#         country_name=country_name,
#         state_name=state_name,
#         city_name=city_name
#     )
# ---- Forgot password route ----
@app.route("/forgot_password", methods=["POST", "GET"])
def forgot_password():
    if request.method == "GET":
        return render_template("forgot_password.html")

    email = request.form.get("email")
    if not email:
        flash("Please enter your email address.", "danger")
        return redirect(url_for("forgot_password"))

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM user WHERE email = %s", (email,))
    user = cursor.fetchone()
    cursor.close()
    conn.close()

    if not user:
        flash("Email not registered!", "danger")
        return redirect(url_for("forgot_password"))

    # Generate reset token
    token = s.dumps(email, salt="password-reset-salt")
    reset_link = url_for("reset_password", token=token, _external=True)

    # Send email
    try:
        msg = Message("Password Reset Request",
                      sender="lovelydivya977@gmail.com",
                      recipients=[email])
        msg.body = f"Click here to reset your password: {reset_link}\n\nThis link will expire in 1 hour."
        mail.send(msg)
        flash("Reset link has been sent to your email.", "success")
    except Exception as e:
        flash("Failed to send email. Please try again later.", "danger")
        print(f"Email error: {e}")

    return redirect(url_for("login_page"))

@app.route("/reset_password/<token>", methods=["GET", "POST"])
def reset_password(token):
    try:
        email = s.loads(token, salt="password-reset-salt", max_age=3600)
    except:
        flash("The reset link is invalid or expired.", "danger")
        return redirect(url_for("forgot_password"))

    if request.method == "POST":
        password = request.form.get("password")
        confirm_password = request.form.get("confirm_password")
        
        if not password or not confirm_password:
            flash("Please fill in all fields.", "danger")
            return render_template("reset_password.html", token=token)
            
        if password != confirm_password:
            flash("Passwords do not match!", "danger")
            return render_template("reset_password.html", token=token)
            
        hashed_password = generate_password_hash(password)

        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("UPDATE user SET password_hash=%s WHERE email=%s", (hashed_password, email))
        conn.commit()
        cursor.close()
        conn.close()

        flash("Password reset successful! Please log in.", "success")
        return redirect(url_for("login_page"))

    return render_template("reset_password.html", token=token)

@app.route("/forgot_password_page")
def forgot_password_page():
    return render_template("forgot_password.html")

# --------------------WEATHER -----------------------
# @app.route('/weather')
# def weather():
#     if 'user_id' not in session:
#         return redirect(url_for('login_page'))

#     city = session.get('city')
#     if not city:
#         # Redirect to edit account page if city is not set
#         return redirect(url_for('account'))

#     api_key = 'a2ec9eb2bccfb4ea7a98518a0995303f'  # Replace with your actual API key
#     weather_data = get_weather(city, api_key)

#     return render_template('profile.html', weather_data=weather_data)

# def get_weather(city, api_key):
#     base_url = "http://api.openweathermap.org/data/2.5/weather"
#     params = {
#         'q': city,
#         'appid': api_key,
#         'units': 'metric'  # For Celsius
#     }
#     try:
#         response = requests.get(base_url, params=params)
#         response.raise_for_status()  # Raise an exception for bad status codes
#         data = response.json()
#         weather_info = {
#             'city': data['name'],
#             'temperature': data['main']['temp'],
#             'description': data['weather'][0]['description'],
#             'humidity': data['main']['humidity'],
#             'wind_speed': data['wind']['speed']
#         }
#         return weather_info
#     except requests.exceptions.RequestException as e:
#         print(f"Error fetching weather data: {e}")
#         return None

    # ---------------- RUN APP ----------------
if __name__ == '__main__':
    app.run(debug=True)