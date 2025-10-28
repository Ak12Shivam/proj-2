from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, session
import sqlite3
import os
from werkzeug.utils import secure_filename
import datetime
import json
import uuid

# Configure Flask app
app = Flask(__name__)
app.secret_key = 'your_secret_key_here'  # Change this to a random secret key in production
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 100 * 1024 * 1024  # 100 MB max upload size (to handle multiple files)
app.config['DATABASE'] = 'database.db'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'mp4', 'mov'}

# Ensure upload folder exists
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Initialize database
def init_db():
    with app.app_context():
        conn = None
        try:
            conn = sqlite3.connect(app.config['DATABASE'])
            
            # Initialize database schema
            try:
                with open('schema.sql', 'r') as f:
                    schema_script = f.read()
                    conn.executescript(schema_script)
                print("Schema initialized successfully")
            except sqlite3.Error as e:
                print(f"Error initializing schema: {e}")
                print(f"Error details: {str(e)}")
            
            # Run migrations
            migrations_dir = 'migrations'
            if os.path.exists(migrations_dir):
                # Get list of migration files and sort them
                migration_files = sorted([f for f in os.listdir(migrations_dir) if f.endswith('.sql')])
                
                for filename in migration_files:
                    migration_path = os.path.join(migrations_dir, filename)
                    print(f"Running migration: {filename}")
                    
                    try:
                        with open(migration_path, 'r') as f:
                            migration_script = f.read()
                            conn.executescript(migration_script)
                        print(f"Migration {filename} completed successfully")
                    except sqlite3.Error as e:
                        print(f"Error in migration {filename}: {e}")
                        print(f"Error details: {str(e)}")
                        # Log the error but continue with other migrations
            
            conn.commit()
            print("Database initialization completed")
            
        except Exception as e:
            print(f"Unexpected error during database initialization: {e}")
            if conn:
                conn.rollback()
        finally:
            if conn:
                conn.close()

# Helper to get database connection
def get_db():
    conn = sqlite3.connect(app.config['DATABASE'])
    conn.row_factory = sqlite3.Row
    return conn

# Check if file extension is allowed
def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# Save uploaded media and return file path
def save_media(file):
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        # Add timestamp to filename to avoid collisions
        unique_filename = f"{uuid.uuid4()}_{filename}"
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], unique_filename)
        file.save(file_path)
        return file_path
    return None

# Home page route
@app.route('/')
def index():
    return render_template('index.html')

# Testimonials route
@app.route('/testimonials')
def testimonials():
    # Get filter parameters
    sort_by = request.args.get('sort', 'recent')
    service_filter = request.args.get('service', 'all')
    
    # Get testimonials from database
    conn = get_db()
    cursor = conn.cursor()
    
    # Base query
    query = 'SELECT * FROM testimonials WHERE approved = 1'
    params = []
    
    # Apply service filter if not 'all'
    if service_filter != 'all' and service_filter in ['cleaning', 'maintenance', 'waste']:
        if service_filter == 'cleaning':
            query += " AND service_type = 'Cleaning'"
        elif service_filter == 'maintenance':
            query += " AND service_type = 'Maintenance'"
        elif service_filter == 'waste':
            query += " AND service_type = 'Waste Management'"
    
    # Apply sorting
    if sort_by == 'recent':
        query += ' ORDER BY created_at DESC'
    elif sort_by == 'rating-high':
        query += ' ORDER BY rating DESC, created_at DESC'
    elif sort_by == 'rating-low':
        query += ' ORDER BY rating ASC, created_at DESC'
    else:
        query += ' ORDER BY created_at DESC'  # Default sorting
    
    cursor.execute(query, params)
    testimonials = cursor.fetchall()
    
    # Get testimonial stats
    cursor.execute('''
        SELECT 
            COUNT(*) as total,
            AVG(rating) as avg_rating,
            COUNT(CASE WHEN service_type = 'Cleaning' THEN 1 END) as cleaning_count,
            COUNT(CASE WHEN service_type = 'Maintenance' THEN 1 END) as maintenance_count,
            COUNT(CASE WHEN service_type = 'Waste Management' THEN 1 END) as waste_count
        FROM testimonials 
        WHERE approved = 1
    ''')
    stats = cursor.fetchone()
    
    conn.close()
    
    return render_template('testimonials.html', 
                          testimonials=testimonials, 
                          stats=stats,
                          current_sort=sort_by,
                          current_filter=service_filter)

# Submit testimonial
@app.route('/submit-testimonial', methods=['POST'])
def submit_testimonial():
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        service_type = request.form.get('service_type')
        rating = request.form.get('rating')
        content = request.form.get('content')
        
        # Validate required fields
        if not all([name, email, service_type, rating, content]):
            flash('Please fill in all required fields', 'danger')
            return redirect(url_for('testimonials') + '#testimonial-form-section')
        
        # Validate email format
        import re
        email_pattern = re.compile(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$')
        if not email_pattern.match(email):
            flash('Please enter a valid email address', 'danger')
            return redirect(url_for('testimonials') + '#testimonial-form-section')
        
        # Validate content length
        if len(content) < 10:
            flash('Your testimonial must be at least 10 characters long', 'danger')
            return redirect(url_for('testimonials') + '#testimonial-form-section')
        
        # Limit content length
        if len(content) > 500:
            content = content[:500]
        
        try:
            # Connect to database
            conn = get_db()
            cursor = conn.cursor()
            
            # Check if user has already submitted a testimonial with the same email
            cursor.execute('SELECT id FROM testimonials WHERE email = ?', (email,))
            existing = cursor.fetchone()
            
            if existing:
                # Update the existing testimonial instead of creating a new one
                cursor.execute('''
                    UPDATE testimonials 
                    SET name = ?, service_type = ?, rating = ?, content = ?, 
                        approved = 0, created_at = datetime('now')
                    WHERE email = ?
                ''', (name, service_type, rating, content, email))
                
                flash('Your testimonial has been updated and will be republished after review.', 'info')
            else:
                # Insert new testimonial (initially not approved)
                cursor.execute('''
                    INSERT INTO testimonials 
                    (name, email, service_type, rating, content, approved, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, datetime('now'))
                ''', (name, email, service_type, rating, content, 0))
                
                flash('Thank you for your testimonial! It will be published after review.', 'success')
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            app.logger.error(f"Testimonial submission error: {str(e)}")
            flash('An error occurred while submitting your testimonial. Please try again.', 'danger')
        
        return redirect(url_for('testimonials') + '#testimonial-form-section')

# Create new quotation - Step 1: Choose Division
@app.route('/quote/division', methods=['GET'])
def quote_division():
    return render_template('quote_division.html')

# Step 2: Core Questions
@app.route('/quote/core', methods=['GET', 'POST'])
def quote_core():
    if request.method == 'POST':
        # Get division from form
        division = request.form.get('division')
        if not division:
            flash('Please select a service division', 'error')
            return redirect(url_for('quote_division'))
        
        # Store division in session
        return render_template('quote_core.html', division=division)
    
    # If GET request, redirect to division selection
    return redirect(url_for('quote_division'))

# Step 3: Branch Questions (division specific)
@app.route('/quote/branch/<division>', methods=['GET', 'POST'])
def quote_branch(division):
    if request.method == 'POST':
        # Process core info and store in session
        client_data = {
            'name': request.form.get('name'),
            'email': request.form.get('email'),
            'phone': request.form.get('phone'),
            'address': request.form.get('address'),
            'zone': request.form.get('zone'),
            'preferred_date': request.form.get('preferred_date'),
            'preferred_time': request.form.get('preferred_time'),
            'access_method': request.form.get('access_method'),
            'pets': request.form.get('pets'),
            'special_notes': request.form.get('special_notes')
        }
        
        # Validate core data
        if not all([client_data['name'], client_data['email'], client_data['phone'], 
                   client_data['address'], client_data['preferred_date']]):
            flash('Please fill all required fields', 'error')
            return render_template('quote_core.html', division=division, client_data=client_data)
        
        # Render branch specific template based on division
        return render_template(f'quote_{division.lower()}.html', client_data=client_data)
    
    # If GET request, redirect to core questions
    return redirect(url_for('quote_core'))

# Step 4: Photo Upload
@app.route('/quote/photos/<division>', methods=['GET', 'POST'])
def quote_photos(division):
    if request.method == 'POST':
        # Process branch specific data
        branch_data = {}
        
        # Collect data based on division
        if division == 'cleaning':
            branch_data = {
                'cleaning_type': request.form.get('cleaning_type'),
                'bedrooms': request.form.get('bedrooms'),
                'bathrooms': request.form.get('bathrooms'),
                'square_feet': request.form.get('square_feet'),
                'condition_level': request.form.get('condition_level'),
                'inside_fridge': 'inside_fridge' in request.form,
                'inside_oven': 'inside_oven' in request.form,
                'interior_windows': 'interior_windows' in request.form,
                'parking_type': request.form.get('parking_type')
            }
        elif division == 'maintenance':
            branch_data = {
                'category': request.form.get('category'),
                'description': request.form.get('description'),
                'materials_provided': 'materials_provided' in request.form,
                'ladder_required': 'ladder_required' in request.form,
                'urgency': request.form.get('urgency')
            }
        elif division == 'waste':
            branch_data = {
                'waste_type': request.form.get('waste_type'),
                'volume': request.form.get('volume'),
                'access_method': request.form.get('access_method'),
                'hoa_restrictions': request.form.get('hoa_restrictions')
            }
        
        # Get client data from form (passed through hidden fields)
        client_data = {
            'name': request.form.get('name'),
            'email': request.form.get('email'),
            'phone': request.form.get('phone'),
            'address': request.form.get('address'),
            'zone': request.form.get('zone'),
            'preferred_date': request.form.get('preferred_date'),
            'preferred_time': request.form.get('preferred_time'),
            'access_method': request.form.get('access_method'),
            'pets': request.form.get('pets'),
            'special_notes': request.form.get('special_notes')
        }
        
        # Calculate estimated price
        estimated_price = calculate_price(division, branch_data)
        
        # Render photo upload template
        return render_template('quote_photos.html', 
                             division=division, 
                             client_data=client_data, 
                             branch_data=branch_data,
                             estimated_price=estimated_price)
    
    # If GET request, redirect to division selection
    return redirect(url_for('quote_division'))

# Step 5 & 6: Price Estimation and Summary
@app.route('/quote/summary', methods=['POST'])
def quote_summary():
    # Get division
    division = request.form.get('division')
    
    # Get client data from form
    client_data = {
        'name': request.form.get('name'),
        'email': request.form.get('email'),
        'phone': request.form.get('phone'),
        'address': request.form.get('address'),
        'zone': request.form.get('zone'),
        'preferred_date': request.form.get('preferred_date'),
        'preferred_time': request.form.get('preferred_time'),
        'access_method': request.form.get('access_method'),
        'pets': request.form.get('pets'),
        'special_notes': request.form.get('special_notes')
    }
    
    # Get branch data from form (stored as JSON in hidden field)
    branch_data = json.loads(request.form.get('branch_data', '{}'))
    
    # Get estimated price from form
    estimated_price = float(request.form.get('estimated_price', 0))
    
    # Process photo uploads
    photos = []
    for i in range(5):  # Allow up to 5 photos
        if f'photo{i}' in request.files:
            file = request.files[f'photo{i}']
            if file and file.filename:
                file_path = save_media(file)
                if file_path:
                    photos.append(file_path)
    
    # Check if photos are required
    if division in ['maintenance', 'waste'] and not photos:
        flash('At least one photo is required for this service type', 'error')
        return render_template('quote_photos.html', 
                             division=division, 
                             client_data=client_data, 
                             branch_data=branch_data,
                             estimated_price=estimated_price)
    
    if division == 'cleaning' and branch_data.get('condition_level') == 'Heavy' and not photos:
        flash('At least one photo is required for Heavy condition cleaning', 'error')
        return render_template('quote_photos.html', 
                             division=division, 
                             client_data=client_data, 
                             branch_data=branch_data,
                             estimated_price=estimated_price)
    
    # Render summary page
    return render_template('quote_summary.html', 
                         division=division,
                         client_data=client_data,
                         branch_data=branch_data,
                         estimated_price=estimated_price,
                         photos=photos)

# Step 7: Submit Quote
@app.route('/quote/submit', methods=['POST'])
def quote_submit():
    # Get division
    division = request.form.get('division')
    
    # Get client data from form
    client_data = {
        'name': request.form.get('name'),
        'email': request.form.get('email'),
        'phone': request.form.get('phone'),
        'address': request.form.get('address'),
        'zone': request.form.get('zone'),
        'preferred_date': request.form.get('preferred_date'),
        'preferred_time': request.form.get('preferred_time'),
        'access_method': request.form.get('access_method'),
        'pets': request.form.get('pets'),
        'special_notes': request.form.get('special_notes')
    }
    
    # Get branch data from form (stored as JSON in hidden field)
    branch_data = json.loads(request.form.get('branch_data', '{}'))
    
    # Get estimated price and photos from form
    estimated_price = float(request.form.get('estimated_price', 0))
    photos = json.loads(request.form.get('photos', '[]'))
    
    # Connect to database
    conn = get_db()
    cursor = conn.cursor()
    
    try:
        # Insert client data
        cursor.execute('''
            INSERT INTO clients (name, email, phone, address, zone)
            VALUES (?, ?, ?, ?, ?)
        ''', (client_data['name'], client_data['email'], client_data['phone'], 
              client_data['address'], client_data['zone']))
        client_id = cursor.lastrowid
        
        # Insert quotation data
        cursor.execute('''
            INSERT INTO quotations (client_id, division, preferred_date, preferred_time, 
                                  access_method, pets, special_notes, estimated_price)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (client_id, division, client_data['preferred_date'], 
              client_data['preferred_time'], client_data['access_method'],
              client_data['pets'], client_data['special_notes'], estimated_price))
        quotation_id = cursor.lastrowid
        
        # Insert branch specific data
        if division == 'cleaning':
            cursor.execute('''
                INSERT INTO cleaning_details (quotation_id, cleaning_type, bedrooms, bathrooms, 
                                            square_feet, condition_level, inside_fridge, 
                                            inside_oven, interior_windows, parking_type)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (quotation_id, branch_data['cleaning_type'], int(branch_data['bedrooms']), 
                  int(branch_data['bathrooms']), int(branch_data['square_feet']), 
                  branch_data['condition_level'], branch_data['inside_fridge'], 
                  branch_data['inside_oven'], branch_data['interior_windows'], 
                  branch_data['parking_type']))
        elif division == 'maintenance':
            cursor.execute('''
                INSERT INTO maintenance_details (quotation_id, category, description, 
                                              materials_provided, ladder_required, urgency)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (quotation_id, branch_data['category'], branch_data['description'], 
                  branch_data['materials_provided'], branch_data['ladder_required'], 
                  branch_data['urgency']))
        elif division == 'waste':
            cursor.execute('''
                INSERT INTO waste_details (quotation_id, waste_type, volume, 
                                         access_method, hoa_restrictions)
                VALUES (?, ?, ?, ?, ?)
            ''', (quotation_id, branch_data['waste_type'], branch_data['volume'], 
                  branch_data['access_method'], branch_data['hoa_restrictions']))
        
        # Insert photos
        for photo_path in photos:
            cursor.execute('''
                INSERT INTO photos (quotation_id, file_path)
                VALUES (?, ?)
            ''', (quotation_id, photo_path))
        
        # Commit changes
        conn.commit()
        
        # Show confirmation page
        return render_template('quote_confirmation.html', 
                             quotation_id=quotation_id,
                             client_data=client_data)
    except Exception as e:
        conn.rollback()
        flash(f'Error: {str(e)}', 'error')
        return redirect(url_for('index'))
    finally:
        conn.close()

# Calculate estimated price based on division and service details
def calculate_price(division, data):
    base_price = 0
    
    if division == 'cleaning':
        # Base price calculation for cleaning
        cleaning_type_rates = {
            'Basic': 120,
            'Deep': 180,
            'Move-In': 200,
            'Airbnb': 150,
            'Office': 200
        }
        
        condition_multipliers = {
            'Light': 0.8,
            'Standard': 1.0,
            'Heavy': 1.3
        }
        
        # Base price from cleaning type
        base_price = cleaning_type_rates.get(data.get('cleaning_type', 'Basic'), 120)
        
        # Add based on rooms
        base_price += int(data.get('bedrooms', 1)) * 25
        base_price += float(data.get('bathrooms', 1)) * 35
        
        # Adjust for square footage
        sq_ft = int(data.get('square_feet', 1000))
        if sq_ft > 2000:
            base_price += (sq_ft - 2000) // 500 * 30
        
        # Condition multiplier
        base_price *= condition_multipliers.get(data.get('condition_level', 'Standard'), 1.0)
        
        # Add-ons
        if data.get('inside_fridge'):
            base_price += 25
        if data.get('inside_oven'):
            base_price += 30
        if data.get('interior_windows'):
            base_price += 40
            
    elif division == 'maintenance':
        # Base price calculation for maintenance
        category_base_rates = {
            'Handyman': 80,
            'Plumbing': 120,
            'Electrical': 130,
            'HVAC': 150,
            'Painting': 110,
            'Regrouting': 100
        }
        
        urgency_multipliers = {
            'Routine': 1.0,
            'Urgent': 1.5,
            'Emergency': 2.0
        }
        
        # Base price from category
        base_price = category_base_rates.get(data.get('category', 'Handyman'), 80)
        
        # Minimum 2 hours
        base_price *= 2
        
        # Adjust for urgency
        base_price *= urgency_multipliers.get(data.get('urgency', 'Routine'), 1.0)
        
        # Additional for ladder requirement
        if data.get('ladder_required'):
            base_price += 25
            
    elif division == 'waste':
        # Base price calculation for waste
        waste_type_rates = {
            'Furniture': 75,
            'Mattress': 60,
            'Appliances': 90,
            'Debris': 100
        }
        
        volume_multipliers = {
            'Small': 1.0,
            'Medium': 1.5,
            'Large': 2.0
        }
        
        access_fees = {
            'Ground': 0,
            'Elevator': 25,
            'Stairs': 45
        }
        
        # Base price from waste type
        base_price = waste_type_rates.get(data.get('waste_type', 'Furniture'), 75)
        
        # Adjust for volume
        base_price *= volume_multipliers.get(data.get('volume', 'Medium'), 1.5)
        
        # Add access fee
        base_price += access_fees.get(data.get('access_method', 'Ground'), 0)
    
    # Round to nearest 5
    return round(base_price / 5) * 5

# AJAX endpoint to calculate price in real-time
@app.route('/calculate-price', methods=['POST'])
def calculate_price_ajax():
    data = request.get_json()
    division = data.get('division')
    branch_data = data.get('branch_data', {})
    
    price = calculate_price(division, branch_data)
    
    return jsonify({'price': price})

# Admin Routes

# Basic admin credentials (in a production app, use proper authentication)
admin_username = "admin"
admin_password = "admin123"

@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    # For debugging
    print("Admin login route accessed")
    print("Session:", session)
    
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        print(f"Login attempt - Username: {username}")
        
        if username == admin_username and password == admin_password:
            # Simple session management (should use proper Flask-Login in production)
            session['admin_logged_in'] = True
            session.modified = True  # Ensure session is saved
            print("Login successful, session updated:", session)
            return redirect(url_for('admin_dashboard'))
        else:
            flash('Invalid credentials', 'error')
            print("Login failed: Invalid credentials")
            return render_template('admin_login.html')
    
    return render_template('admin_login.html')

@app.route('/admin', methods=['GET', 'POST'])
def admin_root():
    # Check if already logged in
    if session.get('admin_logged_in'):
        return redirect(url_for('admin_dashboard'))
    # Otherwise redirect to login page
    return redirect(url_for('admin_login'))

# Admin dashboard route is next

@app.route('/admin/dashboard')
def admin_dashboard():
    # For debugging
    print("Admin dashboard route accessed")
    print("Session:", session)
    
    # Check if admin is logged in
    if not session.get('admin_logged_in', False):
        flash('Please login first', 'error')
        print("Access denied: Not logged in")
        return redirect(url_for('admin_login'))
    
    # Get active tab
    active_tab = request.args.get('tab', 'quotations')
    
    # Get page number for pagination
    page = request.args.get('page', 1, type=int)
    per_page = 10
    offset = (page - 1) * per_page
    
    # Get filter parameters
    status_filter = request.args.get('status', '')
    division_filter = request.args.get('division', '')
    search_query = request.args.get('search', '')
    
    # Connect to database
    conn = get_db()
    cursor = conn.cursor()
    
    # Base query
    query = '''
        SELECT q.id, q.division, c.name, c.email, c.phone, q.preferred_date, 
               q.estimated_price, q.status, q.created_at
        FROM quotations q
        JOIN clients c ON q.client_id = c.id
        WHERE 1=1
    '''
    params = []
    
    # Apply filters
    if status_filter:
        query += ' AND q.status = ?'
        params.append(status_filter)
    
    if division_filter:
        query += ' AND q.division = ?'
        params.append(division_filter)
    
    if search_query:
        query += ' AND (c.name LIKE ? OR c.email LIKE ? OR c.phone LIKE ? OR c.address LIKE ?)'
        search_term = f'%{search_query}%'
        params.extend([search_term, search_term, search_term, search_term])
    
    # Count total records for pagination
    count_query = f"SELECT COUNT(*) as count FROM ({query}) as filtered"
    cursor.execute(count_query, params)
    total_count = cursor.fetchone()['count']
    total_pages = (total_count + per_page - 1) // per_page
    
    # Get paginated data with sorting
    query += ' ORDER BY q.created_at DESC LIMIT ? OFFSET ?'
    params.extend([per_page, offset])
    
    cursor.execute(query, params)
    quotations = cursor.fetchall()
    
    # Get stats for dashboard cards
    cursor.execute('SELECT COUNT(*) as count FROM quotations WHERE status = "Pending"')
    pending_count = cursor.fetchone()['count']
    
    cursor.execute('SELECT COUNT(*) as count FROM quotations WHERE status = "Confirmed"')
    confirmed_count = cursor.fetchone()['count']
    
    cursor.execute('SELECT SUM(estimated_price) as total FROM quotations WHERE status = "Confirmed"')
    confirmed_value = cursor.fetchone()['total'] or 0
    
    cursor.execute('SELECT division, COUNT(*) as count FROM quotations GROUP BY division')
    division_counts = {row['division']: row['count'] for row in cursor.fetchall()}
    
    # Calculate average price if there are quotations
    avg_price = 0
    if total_count > 0:
        cursor.execute('SELECT AVG(estimated_price) as avg FROM quotations')
        avg_price = cursor.fetchone()['avg'] or 0
        avg_price = round(avg_price)
    
    # Count total clients
    cursor.execute('SELECT COUNT(*) as count FROM clients')
    total_clients = cursor.fetchone()['count']
    
    # Count quotes from this week
    from datetime import datetime, timedelta
    one_week_ago = datetime.now() - timedelta(days=7)
    cursor.execute('SELECT COUNT(*) as count FROM quotations WHERE created_at >= ?', 
                  [one_week_ago.strftime('%Y-%m-%d')])
    this_week = cursor.fetchone()['count']
    
    # Placeholder week change (in a real app, would compare to previous week)
    week_change = 5  # Just a placeholder value
    
    # Close connection
    conn.close()
    
    # Create stats dictionary for the dashboard
    stats = {
        'total_quotations': total_count,
        'pending_quotes': pending_count,
        'confirmed_count': confirmed_count,
        'confirmed_value': confirmed_value,
        'division_counts': division_counts,
        'this_week': this_week,
        'week_change': week_change,
        'avg_price': avg_price,
        'total_clients': total_clients
    }
    
    # Get clients data if the clients tab is active
    clients = []
    if active_tab == 'clients':
        conn = get_db()
        cursor = conn.cursor()
        
        clients_query = '''
            SELECT c.*, COUNT(q.id) as quotes_count
            FROM clients c
            LEFT JOIN quotations q ON c.id = q.client_id
            GROUP BY c.id
            ORDER BY c.created_at DESC
            LIMIT ? OFFSET ?
        '''
        cursor.execute(clients_query, [per_page, offset])
        clients = cursor.fetchall()
        
        # Count total clients for pagination
        cursor.execute('SELECT COUNT(*) as count FROM clients')
        total_clients_count = cursor.fetchone()['count']
        total_pages = (total_clients_count + per_page - 1) // per_page
        
        conn.close()
    
    return render_template('admin_dashboard.html', 
                         quotations=quotations,
                         clients=clients,
                         current_page=page,
                         total_pages=total_pages,
                         status_filter=status_filter,
                         division_filter=division_filter,
                         search_query=search_query,
                         active_tab=active_tab,
                         pending_count=pending_count,
                         confirmed_count=confirmed_count,
                         confirmed_value=confirmed_value,
                         division_counts=division_counts,
                         stats=stats)

@app.route('/admin/quotation/<int:quote_id>')
def admin_quotation(quote_id):
    # Check if admin is logged in
    if not session.get('admin_logged_in', False):
        flash('Please login first', 'error')
        return redirect(url_for('admin_login'))
    
    # Connect to database
    conn = get_db()
    cursor = conn.cursor()
    
    # Get quotation data
    cursor.execute('''
        SELECT q.*, c.*
        FROM quotations q
        JOIN clients c ON q.client_id = c.id
        WHERE q.id = ?
    ''', [quote_id])
    quotation = cursor.fetchone()
    
    if not quotation:
        flash('Quotation not found', 'error')
        return redirect(url_for('admin_dashboard'))
    
    # Get service-specific details
    branch_data = None
    division = quotation['division']
    
    if division == 'cleaning':
        cursor.execute('SELECT * FROM cleaning_details WHERE quotation_id = ?', [quote_id])
        branch_data = cursor.fetchone()
    elif division == 'maintenance':
        cursor.execute('SELECT * FROM maintenance_details WHERE quotation_id = ?', [quote_id])
        branch_data = cursor.fetchone()
    elif division == 'waste':
        cursor.execute('SELECT * FROM waste_details WHERE quotation_id = ?', [quote_id])
        branch_data = cursor.fetchone()
    
    # Get photos
    cursor.execute('SELECT * FROM photos WHERE quotation_id = ?', [quote_id])
    photos = cursor.fetchall()
    
    # Close connection
    conn.close()
    
    # Create a client object from the quotation data
    client_fields = ['id', 'name', 'email', 'phone', 'address', 'zone']
    client = {field: quotation[field] for field in client_fields if field in quotation}
    
    return render_template('admin_quotation.html', 
                         quote=quotation,
                         client=client,
                         branch_data=branch_data,
                         details=branch_data,  # Add details variable to match what the template is using
                         photos=photos,
                         division=division)

@app.route('/admin/quotation/<int:quote_id>/update', methods=['POST'])
def update_quotation_status(quote_id):
    # Check if admin is logged in
    if not session.get('admin_logged_in', False):
        flash('Please login first', 'error')
        return redirect(url_for('admin_login'))
    
    # Get status from form
    status = request.form.get('status')
    
    # Update status in database
    conn = get_db()
    cursor = conn.cursor()
    
    try:
        cursor.execute('UPDATE quotations SET status = ? WHERE id = ?', [status, quote_id])
        conn.commit()
        flash('Status updated successfully', 'success')
    except Exception as e:
        conn.rollback()
        flash(f'Error updating status: {str(e)}', 'error')
    finally:
        conn.close()
    
    return redirect(url_for('admin_quotation', quote_id=quote_id))

@app.route('/admin/quotation/<int:quote_id>/edit', methods=['GET', 'POST'])
def edit_quotation(quote_id):
    # Check if admin is logged in
    if not session.get('admin_logged_in', False):
        flash('Please login first', 'error')
        return redirect(url_for('admin_login'))
    
    # Get quotation data
    conn = get_db()
    cursor = conn.cursor()
    
    if request.method == 'POST':
        # Process form submission for editing
        # Update quotation status
        status = request.form.get('status')
        
        # Get client data updates
        client_id = request.form.get('client_id')
        client_name = request.form.get('name')
        client_email = request.form.get('email')
        client_phone = request.form.get('phone')
        client_address = request.form.get('address')
        client_zone = request.form.get('zone')
        
        # Get quotation updates
        preferred_date = request.form.get('preferred_date')
        preferred_time = request.form.get('preferred_time')
        access_method = request.form.get('access_method')
        pets = request.form.get('pets')
        special_notes = request.form.get('special_notes')
        
        try:
            # Update client information
            cursor.execute('''
                UPDATE clients
                SET name = ?, email = ?, phone = ?, address = ?, zone = ?
                WHERE id = ?
            ''', [client_name, client_email, client_phone, client_address, client_zone, client_id])
            
            # Update quotation information
            cursor.execute('''
                UPDATE quotations
                SET status = ?, preferred_date = ?, preferred_time = ?, 
                    access_method = ?, pets = ?, special_notes = ?
                WHERE id = ?
            ''', [status, preferred_date, preferred_time, access_method, 
                  pets, special_notes, quote_id])
            
            conn.commit()
            flash('Quotation updated successfully', 'success')
            return redirect(url_for('admin_quotation', quote_id=quote_id))
        
        except Exception as e:
            conn.rollback()
            flash(f'Error updating quotation: {str(e)}', 'error')
    
    # For GET requests, retrieve quotation data for the form
    cursor.execute('''
        SELECT q.*, c.*
        FROM quotations q
        JOIN clients c ON q.client_id = c.id
        WHERE q.id = ?
    ''', [quote_id])
    quotation = cursor.fetchone()
    
    if not quotation:
        flash('Quotation not found', 'error')
        return redirect(url_for('admin_dashboard'))
    
    # Get service-specific details
    branch_data = None
    division = quotation['division']
    
    if division == 'cleaning':
        cursor.execute('SELECT * FROM cleaning_details WHERE quotation_id = ?', [quote_id])
        branch_data = cursor.fetchone()
    elif division == 'maintenance':
        cursor.execute('SELECT * FROM maintenance_details WHERE quotation_id = ?', [quote_id])
        branch_data = cursor.fetchone()
    elif division == 'waste':
        cursor.execute('SELECT * FROM waste_details WHERE quotation_id = ?', [quote_id])
        branch_data = cursor.fetchone()
    
    # Create a client object from the quotation data
    client_fields = ['id', 'name', 'email', 'phone', 'address', 'zone']
    client = {field: quotation[field] for field in client_fields if field in quotation}
    
    # Close connection
    conn.close()
    
    return render_template('admin_quotation.html', 
                          quote=quotation,
                          client=client,
                          branch_data=branch_data,
                          details=branch_data,
                          photos=[],  # Will need to fetch photos if needed
                          division=division,
                          edit_mode=True)

@app.route('/admin/quotation/<int:quote_id>/print')
def print_quotation(quote_id):
    # Check if admin is logged in
    if not session.get('admin_logged_in', False):
        flash('Please login first', 'error')
        return redirect(url_for('admin_login'))
    
    # Get quotation data
    conn = get_db()
    cursor = conn.cursor()
    
    # Get quotation data with client details
    cursor.execute('''
        SELECT q.*, c.*
        FROM quotations q
        JOIN clients c ON q.client_id = c.id
        WHERE q.id = ?
    ''', [quote_id])
    quotation = cursor.fetchone()
    
    if not quotation:
        flash('Quotation not found', 'error')
        return redirect(url_for('admin_dashboard'))
    
    # Get service-specific details
    branch_data = None
    division = quotation['division']
    
    if division == 'cleaning':
        cursor.execute('SELECT * FROM cleaning_details WHERE quotation_id = ?', [quote_id])
        branch_data = cursor.fetchone()
    elif division == 'maintenance':
        cursor.execute('SELECT * FROM maintenance_details WHERE quotation_id = ?', [quote_id])
        branch_data = cursor.fetchone()
    elif division == 'waste':
        cursor.execute('SELECT * FROM waste_details WHERE quotation_id = ?', [quote_id])
        branch_data = cursor.fetchone()
    
    # Get photos
    cursor.execute('SELECT * FROM photos WHERE quotation_id = ?', [quote_id])
    photos = cursor.fetchall()
    
    conn.close()
    
    # Create a client object from the quotation data
    client_fields = ['id', 'name', 'email', 'phone', 'address', 'zone']
    client = {field: quotation[field] for field in client_fields if field in quotation}
    
    # Use a dedicated print template that's optimized for printing
    return render_template('print_quotation.html', 
                         quote=quotation,
                         client=client,
                         branch_data=branch_data,
                         details=branch_data,
                         photos=photos,
                         division=division)

@app.route('/admin/client/<int:client_id>')
def admin_client(client_id):
    # Check if admin is logged in
    if not session.get('admin_logged_in', False):
        flash('Please login first', 'error')
        return redirect(url_for('admin_login'))
    
    # Get client data
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute('SELECT * FROM clients WHERE id = ?', [client_id])
    client = cursor.fetchone()
    
    if not client:
        flash('Client not found', 'error')
        return redirect(url_for('admin_dashboard'))
    
    # Get all quotations from this client
    cursor.execute('''
        SELECT q.*, COUNT(p.id) as photo_count 
        FROM quotations q 
        LEFT JOIN photos p ON q.id = p.quotation_id
        WHERE q.client_id = ?
        GROUP BY q.id
        ORDER BY q.created_at DESC
    ''', [client_id])
    quotations = cursor.fetchall()
    
    # Close connection
    conn.close()
    
    return render_template('admin_client.html', 
                         client=client,
                         quotations=quotations)

@app.route('/admin/client/<int:client_id>/edit', methods=['GET', 'POST'])
def edit_client(client_id):
    # Check if admin is logged in
    if not session.get('admin_logged_in', False):
        flash('Please login first', 'error')
        return redirect(url_for('admin_login'))
    
    # Get client data
    conn = get_db()
    cursor = conn.cursor()
    
    if request.method == 'POST':
        # Get form data
        name = request.form.get('name')
        email = request.form.get('email')
        phone = request.form.get('phone')
        address = request.form.get('address')
        zone = request.form.get('zone')
        
        # Basic validation
        if not all([name, email, phone, address]):
            flash('Please fill all required fields', 'error')
            return redirect(url_for('edit_client', client_id=client_id))
        
        try:
            # Update client data
            cursor.execute('''
                UPDATE clients 
                SET name = ?, email = ?, phone = ?, address = ?, zone = ?
                WHERE id = ?
            ''', [name, email, phone, address, zone, client_id])
            
            conn.commit()
            flash('Client updated successfully', 'success')
            return redirect(url_for('admin_client', client_id=client_id))
        except Exception as e:
            conn.rollback()
            flash(f'Error updating client: {str(e)}', 'error')
    
    # Get client data for form display
    cursor.execute('SELECT * FROM clients WHERE id = ?', [client_id])
    client = cursor.fetchone()
    
    if not client:
        flash('Client not found', 'error')
        return redirect(url_for('admin_dashboard'))
    
    conn.close()
    
    return render_template('admin_edit_client.html', client=client)

@app.route('/admin/quotation/<int:quote_id>/delete')
def delete_quotation(quote_id):
    # Check if admin is logged in
    if not session.get('admin_logged_in', False):
        flash('Please login first', 'error')
        return redirect(url_for('admin_login'))
    
    # Delete the quotation
    conn = get_db()
    cursor = conn.cursor()
    
    try:
        # First, delete related records in child tables
        cursor.execute('DELETE FROM photos WHERE quotation_id = ?', [quote_id])
        cursor.execute('DELETE FROM cleaning_details WHERE quotation_id = ?', [quote_id])
        cursor.execute('DELETE FROM maintenance_details WHERE quotation_id = ?', [quote_id])
        cursor.execute('DELETE FROM waste_details WHERE quotation_id = ?', [quote_id])
        
        # Then delete the quotation itself
        cursor.execute('DELETE FROM quotations WHERE id = ?', [quote_id])
        
        conn.commit()
        flash('Quotation deleted successfully', 'success')
    except Exception as e:
        conn.rollback()
        flash(f'Error deleting quotation: {str(e)}', 'error')
    finally:
        conn.close()
    
    return redirect(url_for('admin_dashboard'))

# Admin testimonial management routes
@app.route('/admin/testimonials')
def admin_testimonials():
    # Check if admin is logged in
    if not session.get('admin_logged_in', False):
        flash('Please login first', 'danger')
        return redirect(url_for('admin_login'))
    
    # Get filter parameters
    status_filter = request.args.get('status', '')
    featured_filter = request.args.get('featured', '')
    search_query = request.args.get('search', '')
    
    # Connect to database
    conn = get_db()
    cursor = conn.cursor()
    
    # Build query based on filters
    query = 'SELECT * FROM testimonials WHERE 1=1'
    params = []
    
    if status_filter:
        query += ' AND approved = ?'
        params.append(status_filter)
        
    if featured_filter:
        query += ' AND featured = ?'
        params.append(featured_filter)
        
    if search_query:
        query += ' AND (name LIKE ? OR content LIKE ? OR email LIKE ?)'
        search_term = f'%{search_query}%'
        params.extend([search_term, search_term, search_term])
    
    # Execute query with ordering
    query += ' ORDER BY created_at DESC'
    cursor.execute(query, params)
    testimonials = cursor.fetchall()
    
    # Get testimonial stats
    cursor.execute('''
        SELECT 
            COUNT(*) as total,
            COUNT(CASE WHEN approved = 1 THEN 1 END) as approved,
            COUNT(CASE WHEN approved = 0 THEN 1 END) as pending,
            COUNT(CASE WHEN featured = 1 THEN 1 END) as featured,
            AVG(rating) as avg_rating
        FROM testimonials
    ''')
    stats = cursor.fetchone()
    
    conn.close()
    
    return render_template('admin_testimonials.html',
                          testimonials=testimonials,
                          stats=stats,
                          status_filter=status_filter,
                          featured_filter=featured_filter,
                          search_query=search_query)

@app.route('/admin/testimonial/<int:id>/approve')
def approve_testimonial(id):
    # Check if admin is logged in
    if not session.get('admin_logged_in', False):
        flash('Please login first', 'danger')
        return redirect(url_for('admin_login'))
    
    try:
        conn = get_db()
        cursor = conn.cursor()
        
        # Approve testimonial
        cursor.execute('UPDATE testimonials SET approved = 1 WHERE id = ?', [id])
        conn.commit()
        
        flash('Testimonial approved successfully', 'success')
    except Exception as e:
        flash(f'Error approving testimonial: {str(e)}', 'danger')
    
    return redirect(url_for('admin_testimonials'))

@app.route('/admin/testimonial/<int:id>/reject')
def reject_testimonial(id):
    # Check if admin is logged in
    if not session.get('admin_logged_in', False):
        flash('Please login first', 'danger')
        return redirect(url_for('admin_login'))
    
    try:
        conn = get_db()
        cursor = conn.cursor()
        
        # Reject testimonial
        cursor.execute('UPDATE testimonials SET approved = 0 WHERE id = ?', [id])
        conn.commit()
        
        flash('Testimonial rejected', 'warning')
    except Exception as e:
        flash(f'Error rejecting testimonial: {str(e)}', 'danger')
    
    return redirect(url_for('admin_testimonials'))

@app.route('/admin/testimonial/<int:id>/feature')
def feature_testimonial(id):
    # Check if admin is logged in
    if not session.get('admin_logged_in', False):
        flash('Please login first', 'danger')
        return redirect(url_for('admin_login'))
    
    try:
        conn = get_db()
        cursor = conn.cursor()
        
        # Feature testimonial
        cursor.execute('UPDATE testimonials SET featured = 1 WHERE id = ?', [id])
        conn.commit()
        
        flash('Testimonial featured successfully', 'success')
    except Exception as e:
        flash(f'Error featuring testimonial: {str(e)}', 'danger')
    
    return redirect(url_for('admin_testimonials'))

@app.route('/admin/testimonial/<int:id>/unfeature')
def unfeature_testimonial(id):
    # Check if admin is logged in
    if not session.get('admin_logged_in', False):
        flash('Please login first', 'danger')
        return redirect(url_for('admin_login'))
    
    try:
        conn = get_db()
        cursor = conn.cursor()
        
        # Unfeature testimonial
        cursor.execute('UPDATE testimonials SET featured = 0 WHERE id = ?', [id])
        conn.commit()
        
        flash('Testimonial removed from featured', 'info')
    except Exception as e:
        flash(f'Error unfeaturing testimonial: {str(e)}', 'danger')
    
    return redirect(url_for('admin_testimonials'))

@app.route('/admin/testimonial/<int:id>/delete')
def delete_testimonial(id):
    # Check if admin is logged in
    if not session.get('admin_logged_in', False):
        flash('Please login first', 'danger')
        return redirect(url_for('admin_login'))
    
    try:
        conn = get_db()
        cursor = conn.cursor()
        
        # Delete testimonial
        cursor.execute('DELETE FROM testimonials WHERE id = ?', [id])
        conn.commit()
        
        flash('Testimonial deleted successfully', 'success')
    except Exception as e:
        flash(f'Error deleting testimonial: {str(e)}', 'danger')
    
    return redirect(url_for('admin_testimonials'))

@app.route('/admin/testimonial/<int:id>/edit', methods=['GET', 'POST'])
def edit_testimonial(id):
    # Check if admin is logged in
    if not session.get('admin_logged_in', False):
        flash('Please login first', 'danger')
        return redirect(url_for('admin_login'))
    
    conn = get_db()
    cursor = conn.cursor()
    
    if request.method == 'POST':
        # Get form data
        name = request.form.get('name')
        email = request.form.get('email')
        service_type = request.form.get('service_type')
        rating = float(request.form.get('rating', 5))
        content = request.form.get('content')
        approved = int(request.form.get('approved', 0))
        featured = int(request.form.get('featured', 0))
        
        # Basic validation
        if not all([name, email, service_type, content]):
            flash('Please fill all required fields', 'danger')
            return redirect(url_for('edit_testimonial', id=id))
        
        try:
            # Update testimonial
            cursor.execute('''
                UPDATE testimonials 
                SET name = ?, email = ?, service_type = ?, rating = ?, 
                    content = ?, approved = ?, featured = ?
                WHERE id = ?
            ''', [name, email, service_type, rating, content, 
                 approved, featured, id])
            
            conn.commit()
            flash('Testimonial updated successfully', 'success')
            return redirect(url_for('admin_testimonials'))
        except Exception as e:
            conn.rollback()
            flash(f'Error updating testimonial: {str(e)}', 'danger')
    
    # Get testimonial data for display
    cursor.execute('SELECT * FROM testimonials WHERE id = ?', [id])
    testimonial = cursor.fetchone()
    
    if not testimonial:
        flash('Testimonial not found', 'danger')
        return redirect(url_for('admin_testimonials'))
    
    conn.close()
    
    return render_template('admin_edit_testimonial.html', testimonial=testimonial)

@app.route('/admin/client/<int:client_id>/delete')
def delete_client(client_id):
    # Check if admin is logged in
    if not session.get('admin_logged_in', False):
        flash('Please login first', 'error')
        return redirect(url_for('admin_login'))
    
    # Delete the client and related quotations
    conn = get_db()
    cursor = conn.cursor()
    
    try:
        # First get all quotations for this client
        cursor.execute('SELECT id FROM quotations WHERE client_id = ?', [client_id])
        quotation_ids = [row['id'] for row in cursor.fetchall()]
        
        # Delete related records in child tables for each quotation
        for quote_id in quotation_ids:
            cursor.execute('DELETE FROM photos WHERE quotation_id = ?', [quote_id])
            cursor.execute('DELETE FROM cleaning_details WHERE quotation_id = ?', [quote_id])
            cursor.execute('DELETE FROM maintenance_details WHERE quotation_id = ?', [quote_id])
            cursor.execute('DELETE FROM waste_details WHERE quotation_id = ?', [quote_id])
        
        # Delete all quotations for this client
        cursor.execute('DELETE FROM quotations WHERE client_id = ?', [client_id])
        
        # Finally, delete the client
        cursor.execute('DELETE FROM clients WHERE id = ?', [client_id])
        
        conn.commit()
        flash('Client and all associated quotations deleted successfully', 'success')
    except Exception as e:
        conn.rollback()
        flash(f'Error deleting client: {str(e)}', 'error')
    finally:
        conn.close()
    
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/logout')
def admin_logout():
    session.pop('admin_logged_in', None)
    session.modified = True  # Ensure session is saved
    print("Admin logout - Session after logout:", session)
    flash('Logged out successfully', 'success')
    return redirect(url_for('admin_login'))

# Diagnostic route to check session state
@app.route('/debug/session')
def debug_session():
    return {
        'session': dict(session),
        'admin_logged_in': session.get('admin_logged_in', False)
    }

if __name__ == '__main__':
    init_db()
    app.run(debug=True, host='0.0.0.0', port=5000)