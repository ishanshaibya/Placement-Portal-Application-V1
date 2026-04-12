# Placement Portal Application

A Flask-based campus placement portal connecting students, companies, and a placement admin.

## Tech Stack
- Python 3.12, Flask, Flask-SQLAlchemy
- SQLite, Werkzeug, Jinja2
- Bootstrap 5 (Bootswatch Cosmo), Chart.js

## How to Run

1. Clone the repository:
   git clone https://github.com/24f3004075/Placement-Portal-Application-V1.git
   cd Placement-Portal-Application-V1

2. Install dependencies:
   pip install flask flask-sqlalchemy flask-login

3. Run the app:
   python3 app.py

4. Open browser and go to: http://127.0.0.1:5000

## Default Admin Login
- Username: admin
- Password: admin123

## Project Structure
- app.py - Main Flask application with all routes
- models.py - Database models (Admin, Student, Company, PlacementDrive, Application)
- templates/ - Jinja2 HTML templates
- static/uploads/ - Student-uploaded resume files

## Features
- Role-based authentication (Admin, Student, Company)
- Admin: manage companies, students, drives, approve/reject, blacklist
- Company: create placement drives, review applications, update status
- Student: browse drives, apply, upload resume, track applications
- Search, charts, responsive UI, form validation

## Notes
- Database is auto-created on first run (instance/placement.db)
- Resume uploads stored in static/uploads/