# Quotation Web App

A comprehensive web application for requesting service quotations for Cleaning, Maintenance, and Waste Management services.

## Features

- Responsive design with Tailwind CSS
- Step-by-step dynamic form wizard
- Photo upload capabilities
- Live price estimation
- Summary and confirmation screens
- SQLite database for storing quotation data

## Tech Stack

- **Frontend**: HTML, Tailwind CSS, JavaScript
- **Backend**: Python/Flask
- **Database**: SQLite

## Project Structure

```
project-2/
├── app.py                  # Main Flask application
├── schema.sql              # SQLite database schema
├── requirements.txt        # Python dependencies
├── static/                 # Static assets
│   ├── css/                # Custom CSS (if needed beyond Tailwind)
│   ├── js/                 # JavaScript files
│   └── images/             # Image assets
├── templates/              # HTML templates
│   ├── base.html           # Base template with layout
│   ├── index.html          # Homepage
│   ├── quote_division.html # Step 1: Division selection
│   ├── quote_core.html     # Step 2: Core questions
│   ├── quote_cleaning.html # Step 3a: Cleaning details
│   ├── quote_maintenance.html # Step 3b: Maintenance details
│   ├── quote_waste.html    # Step 3c: Waste details
│   ├── quote_photos.html   # Step 4: Photo upload
│   ├── quote_summary.html  # Step 5: Quote summary
│   └── quote_confirmation.html # Final confirmation
└── uploads/                # Directory for uploaded photos
```

## Setup Instructions

1. **Clone the repository:**

   ```bash
   git clone <repository-url>
   cd project-2
   ```

2. **Create a virtual environment:**

   ```bash
   python -m venv venv
   ```

3. **Activate the virtual environment:**

   - On Windows:
     ```bash
     venv\Scripts\activate
     ```
   - On macOS/Linux:
     ```bash
     source venv/bin/activate
     ```

4. **Install dependencies:**

   ```bash
   pip install -r requirements.txt
   ```

5. **Initialize the database:**

   The database will be automatically initialized when you run the app for the first time.

6. **Run the application:**

   ```bash
   python app.py
   ```

7. **Access the application:**

   Open your browser and navigate to `http://127.0.0.1:5000/`

## Usage

1. Navigate to the homepage
2. Click on "Get Quote" to start the quotation process
3. Follow the step-by-step form:
   - Select service division (Cleaning, Maintenance, Waste)
   - Fill in client information
   - Provide service-specific details
   - Upload photos (if required)
   - Review summary and submit

## Development Notes

- The pricing algorithms in `calculate_price()` are simplified for demonstration purposes
- Photos are stored in the local filesystem in the `uploads` directory
- In a production environment, you would want to use a more robust database and cloud storage for files

## License

This project is licensed under the MIT License - see the LICENSE file for details.