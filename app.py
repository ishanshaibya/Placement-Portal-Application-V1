from flask import Flask, render_template, request, redirect, url_for, flash, session
from models import db, Admin, Student, Company, PlacementDrive, Application
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import os

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key-here'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///placement.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

with app.app_context():
    db.create_all()
    admin = Admin.query.filter_by(username='admin').first()
    if not admin:
        admin = Admin(username='admin', password=generate_password_hash('admin123'))
        db.session.add(admin)
        db.session.commit()


# ========== HOME & AUTH ==========

@app.route('/')
def home():
    return redirect(url_for('login'))


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        role = request.form['role']
        if role == 'admin':
            user = Admin.query.filter_by(username=email).first()
        elif role == 'student':
            user = Student.query.filter_by(email=email).first()
        elif role == 'company':
            user = Company.query.filter_by(email=email).first()
        else:
            user = None
        if user and check_password_hash(user.password, password):
            if role == 'student' and not user.is_active:
                flash('Your account has been deactivated. Contact admin.', 'danger')
                return redirect(url_for('login'))
            if role == 'company' and not user.is_active:
                flash('Your account has been deactivated. Contact admin.', 'danger')
                return redirect(url_for('login'))
            if role == 'company' and user.approval_status != 'Approved':
                flash('Your account is not yet approved by admin.', 'warning')
                return redirect(url_for('login'))
            session['user_id'] = user.id
            session['role'] = role
            flash('Login successful!', 'success')
            if role == 'admin':
                return redirect(url_for('admin_dashboard'))
            elif role == 'student':
                return redirect(url_for('student_dashboard'))
            elif role == 'company':
                return redirect(url_for('company_dashboard'))
        else:
            flash('Invalid credentials. Please try again.', 'danger')
    return render_template('login.html')


@app.route('/register/student', methods=['GET', 'POST'])
def register_student():
    if request.method == 'POST':
        email = request.form['email']
        existing = Student.query.filter_by(email=email).first()
        pwd = request.form['password']
        if len(pwd) < 6 or not any(c.isupper() for c in pwd) or not any(c.isdigit() for c in pwd) or not any(c in '!@#$%^&*()_+-=[]{}|;:,.<>?/' for c in pwd):
            flash('Password must be at least 6 characters with one uppercase, one number, and one symbol.', 'danger')
            return redirect(url_for('register_student'))
        if '@' not in email or '.' not in email:
            flash('Invalid email format.', 'danger')
            return redirect(url_for('register_student'))
        if existing:
            flash('Email already registered!', 'danger')
            return redirect(url_for('register_student'))
        student = Student(
            name=request.form['name'],
            email=email,
            password=generate_password_hash(request.form['password']),
            phone=request.form.get('phone', ''),
            education=request.form.get('education', ''),
            skills=request.form.get('skills', '')
        )
        db.session.add(student)
        db.session.commit()
        flash('Registration successful! Please login.', 'success')
        return redirect(url_for('login'))
    return render_template('register_student.html')


@app.route('/register/company', methods=['GET', 'POST'])
def register_company():
    if request.method == 'POST':
        email = request.form['email']
        existing = Company.query.filter_by(email=email).first()
        pwd = request.form['password']
        if len(pwd) < 6 or not any(c.isupper() for c in pwd) or not any(c.isdigit() for c in pwd) or not any(c in '!@#$%^&*()_+-=[]{}|;:,.<>?/' for c in pwd):
            flash('Password must be at least 6 characters with one uppercase, one number, and one symbol.', 'danger')
            return redirect(url_for('register_company'))
        if '@' not in email or '.' not in email:
            flash('Invalid email format.', 'danger')
            return redirect(url_for('register_company'))
        if existing:
            flash('Email already registered!', 'danger')
            return redirect(url_for('register_company'))
        company = Company(
            name=request.form['name'],
            email=email,
            password=generate_password_hash(request.form['password']),
            hr_contact=request.form.get('hr_contact', ''),
            website=request.form.get('website', ''),
            industry=request.form.get('industry', '')
        )
        db.session.add(company)
        db.session.commit()
        flash('Registration successful! Please wait for admin approval.', 'success')
        return redirect(url_for('login'))
    return render_template('register_company.html')


@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out.', 'success')
    return redirect(url_for('login'))


# ========== ADMIN ROUTES ==========

@app.route('/admin/dashboard')
def admin_dashboard():
    if session.get('role') != 'admin':
        flash('Access denied.', 'danger')
        return redirect(url_for('login'))
    applications = Application.query.all()
    companies = Company.query.all()
    chart_data = {
        'approved': len([c for c in companies if c.approval_status == 'Approved']),
        'pending': len([c for c in companies if c.approval_status == 'Pending']),
        'rejected': len([c for c in companies if c.approval_status == 'Rejected']),
        'app_applied': len([a for a in applications if a.status == 'Applied']),
        'app_shortlisted': len([a for a in applications if a.status == 'Shortlisted']),
        'app_selected': len([a for a in applications if a.status == 'Selected']),
        'app_rejected': len([a for a in applications if a.status == 'Rejected']),
    }
    return render_template('admin_dashboard.html',
        students=Student.query.all(),
        companies=companies,
        drives=PlacementDrive.query.all(),
        applications=applications,
        chart_data=chart_data
    )


@app.route('/admin/search')
def admin_search():
    if session.get('role') != 'admin':
        flash('Access denied.', 'danger')
        return redirect(url_for('login'))
    student_query = request.args.get('student_query', '')
    company_query = request.args.get('company_query', '')
    drive_query = request.args.get('drive_query', '')
    students = Student.query.filter(Student.name.contains(student_query) | Student.email.contains(student_query)).all() if student_query else Student.query.all()
    companies = Company.query.filter(Company.name.contains(company_query) | Company.email.contains(company_query) | Company.industry.contains(company_query)).all() if company_query else Company.query.all()
    drives = PlacementDrive.query.filter(PlacementDrive.job_title.contains(drive_query)).all() if drive_query else PlacementDrive.query.all()
    companies_all = Company.query.all()
    applications_all = Application.query.all()
    chart_data = {
        'approved': len([c for c in companies_all if c.approval_status == 'Approved']),
        'pending': len([c for c in companies_all if c.approval_status == 'Pending']),
        'rejected': len([c for c in companies_all if c.approval_status == 'Rejected']),
        'app_applied': len([a for a in applications_all if a.status == 'Applied']),
        'app_shortlisted': len([a for a in applications_all if a.status == 'Shortlisted']),
        'app_selected': len([a for a in applications_all if a.status == 'Selected']),
        'app_rejected': len([a for a in applications_all if a.status == 'Rejected']),
    }
    return render_template('admin_dashboard.html', students=students, companies=companies, drives=drives, applications=applications_all, chart_data=chart_data, student_query=student_query, company_query=company_query, drive_query=drive_query)


@app.route('/admin/company/<int:id>/approve')
def approve_company(id):
    if session.get('role') != 'admin':
        return redirect(url_for('login'))
    company = Company.query.get_or_404(id)
    company.approval_status = 'Approved'
    db.session.commit()
    flash(f'{company.name} has been approved!', 'success')
    return redirect(url_for('admin_dashboard'))


@app.route('/admin/company/<int:id>/reject')
def reject_company(id):
    if session.get('role') != 'admin':
        return redirect(url_for('login'))
    company = Company.query.get_or_404(id)
    company.approval_status = 'Rejected'
    db.session.commit()
    flash(f'{company.name} has been rejected.', 'danger')
    return redirect(url_for('admin_dashboard'))


@app.route('/admin/company/<int:id>/blacklist')
def blacklist_company(id):
    if session.get('role') != 'admin':
        return redirect(url_for('login'))
    company = Company.query.get_or_404(id)
    company.is_active = False
    for drive in company.drives:
        if drive.status == 'Approved':
            drive.status = 'Closed'
    db.session.commit()
    flash(f'{company.name} has been blacklisted and their drives closed.', 'danger')
    return redirect(url_for('admin_dashboard'))


@app.route('/admin/company/<int:id>/activate')
def activate_company(id):
    if session.get('role') != 'admin':
        return redirect(url_for('login'))
    company = Company.query.get_or_404(id)
    company.is_active = True
    db.session.commit()
    flash(f'{company.name} has been activated.', 'success')
    return redirect(url_for('admin_dashboard'))


@app.route('/admin/student/<int:id>/blacklist')
def blacklist_student(id):
    if session.get('role') != 'admin':
        return redirect(url_for('login'))
    student = Student.query.get_or_404(id)
    student.is_active = False
    db.session.commit()
    flash(f'{student.name} has been blacklisted.', 'danger')
    return redirect(url_for('admin_dashboard'))


@app.route('/admin/student/<int:id>/activate')
def activate_student(id):
    if session.get('role') != 'admin':
        return redirect(url_for('login'))
    student = Student.query.get_or_404(id)
    student.is_active = True
    db.session.commit()
    flash(f'{student.name} has been activated.', 'success')
    return redirect(url_for('admin_dashboard'))


@app.route('/admin/drive/<int:id>/approve')
def approve_drive(id):
    if session.get('role') != 'admin':
        return redirect(url_for('login'))
    drive = PlacementDrive.query.get_or_404(id)
    drive.status = 'Approved'
    db.session.commit()
    flash(f'{drive.job_title} has been approved!', 'success')
    return redirect(url_for('admin_dashboard'))


@app.route('/admin/drive/<int:id>/reject')
def reject_drive(id):
    if session.get('role') != 'admin':
        return redirect(url_for('login'))
    drive = PlacementDrive.query.get_or_404(id)
    drive.status = 'Rejected'
    db.session.commit()
    flash(f'{drive.job_title} has been rejected!', 'danger')
    return redirect(url_for('admin_dashboard'))


@app.route('/admin/drive/<int:id>')
def admin_view_drive(id):
    if session.get('role') != 'admin':
        return redirect(url_for('login'))
    drive = PlacementDrive.query.get_or_404(id)
    applications = Application.query.filter_by(drive_id=drive.id).all()
    return render_template('admin_drive_details.html', drive=drive, applications=applications)


# ========== COMPANY ROUTES ==========

@app.route('/company/dashboard')
def company_dashboard():
    if session.get('role') != 'company':
        flash('Access denied.', 'danger')
        return redirect(url_for('login'))
    company = Company.query.get(session['user_id'])
    query = request.args.get('query', '')
    if query:
        drives = PlacementDrive.query.filter(
            PlacementDrive.company_id == company.id,
            (PlacementDrive.job_title.contains(query) | PlacementDrive.eligibility.contains(query))
        ).all()
    else:
        drives = PlacementDrive.query.filter_by(company_id=company.id).all()
    return render_template('company_dashboard.html', company=company, drives=drives, search_query=query)


@app.route('/company/drive/create', methods=['GET', 'POST'])
def create_drive():
    if session.get('role') != 'company':
        return redirect(url_for('login'))
    company = Company.query.get(session['user_id'])
    if company.approval_status != 'Approved':
        flash('Only approved companies can create drives.', 'danger')
        return redirect(url_for('company_dashboard'))
    if request.method == 'POST':
        if len(request.form['job_title']) < 3:
            flash('Job title must be at least 3 characters.', 'danger')
            return redirect(url_for('create_drive'))
        drive = PlacementDrive(
            company_id=session['user_id'],
            job_title=request.form['job_title'],
            job_description=request.form.get('job_description', ''),
            eligibility=request.form.get('eligibility', ''),
            salary_range=request.form.get('salary_range', ''),
        )
        deadline = request.form.get('application_deadline', '')
        if deadline:
            drive.application_deadline = datetime.strptime(deadline, '%Y-%m-%d')
        db.session.add(drive)
        db.session.commit()
        flash('Placement drive created! Waiting for admin approval.', 'success')
        return redirect(url_for('company_dashboard'))
    return render_template('create_drive.html')


@app.route('/company/drive/<int:id>/applications')
def view_drive_applications(id):
    if session.get('role') != 'company':
        return redirect(url_for('login'))
    drive = PlacementDrive.query.get_or_404(id)
    if drive.company_id != session['user_id']:
        return redirect(url_for('company_dashboard'))
    query = request.args.get('query', '')
    if query:
        applications = Application.query.join(Student).filter(
            Application.drive_id == drive.id,
            (Student.name.contains(query) | Student.email.contains(query) | Student.skills.contains(query))
        ).all()
    else:
        applications = Application.query.filter_by(drive_id=drive.id).all()
    return render_template('view_applications.html', drive=drive, applications=applications, search_query=query)


@app.route('/company/drive/<int:id>/update-status')
def update_drive_status(id):
    if session.get('role') != 'company':
        return redirect(url_for('login'))
    drive = PlacementDrive.query.get_or_404(id)
    if drive.company_id != session['user_id']:
        return redirect(url_for('company_dashboard'))
    new_status = request.args.get('status')
    if new_status in ['Approved', 'Closed']:
        drive.status = new_status
        db.session.commit()
        flash(f'Drive status updated to {new_status}.', 'success')
    return redirect(url_for('company_dashboard'))


@app.route('/company/application/<int:id>/update')
def update_application_status(id):
    if session.get('role') != 'company':
        return redirect(url_for('login'))
    application = Application.query.get_or_404(id)
    drive = PlacementDrive.query.get(application.drive_id)
    if drive.company_id != session['user_id']:
        return redirect(url_for('company_dashboard'))
    status = request.args.get('status')
    if status in ['Applied', 'Shortlisted', 'Selected', 'Rejected']:
        application.status = status
        db.session.commit()
        flash(f'Application status updated to {status}.', 'success')
    return redirect(url_for('view_drive_applications', id=drive.id))


# ========== STUDENT ROUTES ==========

@app.route('/student/dashboard')
def student_dashboard():
    if session.get('role') != 'student':
        flash('Access denied.', 'danger')
        return redirect(url_for('login'))
    student = Student.query.get(session['user_id'])
    query = request.args.get('query', '')
    if query:
        drives = PlacementDrive.query.join(Company).filter(
            PlacementDrive.status == 'Approved',
            (PlacementDrive.job_title.contains(query) | PlacementDrive.eligibility.contains(query) | Company.name.contains(query))
        ).all()
    else:
        drives = PlacementDrive.query.filter_by(status='Approved').all()
    applications = Application.query.filter_by(student_id=student.id).all()
    return render_template('student_dashboard.html', student=student, drives=drives, applications=applications, search_query=query)


@app.route('/student/profile/edit', methods=['GET', 'POST'])
def edit_profile():
    if session.get('role') != 'student':
        return redirect(url_for('login'))
    student = Student.query.get(session['user_id'])
    if request.method == 'POST':
        email = request.form['email']
        if email != student.email:
            existing = Student.query.filter_by(email=email).first()
            if existing:
                flash('Email already in use by another student!', 'danger')
                return redirect(url_for('edit_profile'))
        student.name = request.form['name']
        student.email = email
        student.phone = request.form.get('phone', '')
        student.education = request.form.get('education', '')
        student.skills = request.form.get('skills', '')
        resume = request.files.get('resume')
        if resume and resume.filename:
            filename = f"{student.id}_{resume.filename}"
            resume.save(os.path.join('static', 'uploads', filename))
            student.resume_path = filename
        db.session.commit()
        flash('Profile updated successfully!', 'success')
        return redirect(url_for('student_dashboard'))
    return render_template('edit_profile.html', student=student)


@app.route('/student/apply/<int:id>')
def apply_drive(id):
    if session.get('role') != 'student':
        return redirect(url_for('login'))
    drive = PlacementDrive.query.get_or_404(id)
    existing = Application.query.filter_by(student_id=session['user_id'], drive_id=drive.id).first()
    if existing:
        flash('You have already applied to this drive.', 'warning')
    else:
        application = Application(student_id=session['user_id'], drive_id=drive.id)
        db.session.add(application)
        db.session.commit()
        flash('Application submitted successfully!', 'success')
    return redirect(url_for('student_dashboard'))


@app.route('/student/drive/<int:id>')
def view_drive_details(id):
    if session.get('role') != 'student':
        return redirect(url_for('login'))
    drive = PlacementDrive.query.get_or_404(id)
    if drive.status != 'Approved':
        flash('This drive is not available.', 'danger')
        return redirect(url_for('student_dashboard'))
    already_applied = Application.query.filter_by(student_id=session['user_id'], drive_id=drive.id).first()
    return render_template('drive_details.html', drive=drive, already_applied=already_applied)


# ========== SHARED VIEW ROUTES ==========

@app.route('/view/student/<int:id>')
def view_student(id):
    if session.get('role') not in ['admin', 'company']:
        return redirect(url_for('login'))
    student = Student.query.get_or_404(id)
    return render_template('view_student.html', student=student)


@app.route('/view/company/<int:id>')
def view_company(id):
    if session.get('role') not in ['admin', 'student']:
        return redirect(url_for('login'))
    company = Company.query.get_or_404(id)
    drives = PlacementDrive.query.filter_by(company_id=company.id, status='Approved').all()
    return render_template('view_company.html', company=company, drives=drives)


if __name__ == '__main__':
    app.run(debug=True)