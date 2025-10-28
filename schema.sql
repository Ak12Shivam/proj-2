-- Schema for the quotation web app

-- Clients table to store client information
CREATE TABLE IF NOT EXISTS clients (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT NOT NULL,
    phone TEXT NOT NULL,
    address TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Quotations table to store all quotations
CREATE TABLE IF NOT EXISTS quotations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    client_id INTEGER NOT NULL,
    division TEXT NOT NULL,  -- Cleaning, Maintenance, or Waste
    preferred_date TEXT NOT NULL,
    preferred_time TEXT NOT NULL,
    access_method TEXT NOT NULL,
    pets TEXT,
    special_notes TEXT,
    estimated_price REAL,
    status TEXT DEFAULT 'Pending',  -- Pending, Confirmed, Cancelled, Completed
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (client_id) REFERENCES clients (id)
);

-- Cleaning quotation details
CREATE TABLE IF NOT EXISTS cleaning_details (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    quotation_id INTEGER NOT NULL,
    cleaning_type TEXT NOT NULL,  -- Basic, Deep, Move-In, Airbnb, Office
    bedrooms INTEGER NOT NULL,
    bathrooms INTEGER NOT NULL,
    square_feet INTEGER NOT NULL,
    condition_level TEXT NOT NULL,  -- Light, Standard, Heavy
    inside_fridge BOOLEAN DEFAULT 0,
    inside_oven BOOLEAN DEFAULT 0,
    interior_windows BOOLEAN DEFAULT 0,
    parking_type TEXT,
    FOREIGN KEY (quotation_id) REFERENCES quotations (id)
);

-- Maintenance quotation details
CREATE TABLE IF NOT EXISTS maintenance_details (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    quotation_id INTEGER NOT NULL,
    category TEXT NOT NULL,  -- Handyman, Plumbing, Electrical, HVAC, Painting, Regrouting
    description TEXT NOT NULL,
    materials_provided BOOLEAN DEFAULT 0,
    ladder_required BOOLEAN DEFAULT 0,
    urgency TEXT NOT NULL,  -- Routine, Urgent, Emergency
    FOREIGN KEY (quotation_id) REFERENCES quotations (id)
);

-- Waste management quotation details
CREATE TABLE IF NOT EXISTS waste_details (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    quotation_id INTEGER NOT NULL,
    waste_type TEXT NOT NULL,  -- Furniture, Mattress, Appliances, Debris
    volume TEXT NOT NULL,  -- Small, Medium, Large
    access_method TEXT NOT NULL,  -- Ground, Elevator, Stairs
    hoa_restrictions TEXT,
    FOREIGN KEY (quotation_id) REFERENCES quotations (id)
);

-- Photos table to store uploaded photos
CREATE TABLE IF NOT EXISTS photos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    quotation_id INTEGER NOT NULL,
    file_path TEXT NOT NULL,
    uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (quotation_id) REFERENCES quotations (id)
);

-- Testimonials table to store customer reviews
CREATE TABLE IF NOT EXISTS testimonials (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT NOT NULL,
    service_type TEXT NOT NULL,
    rating REAL NOT NULL,
    content TEXT NOT NULL,
    photo_path TEXT,
    approved BOOLEAN DEFAULT 0,
    featured BOOLEAN DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);