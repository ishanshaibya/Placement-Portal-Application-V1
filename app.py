from flask import Flask, render_template, request, redirect, url_for, flash, session
from models import db, Admin, Student, Company, PlacementDrive, Application
from werkzeug.security import generate_password_hash, check_password_hash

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
        name = request.form['name']
        email = request.form['email']
        password = request.form['password']
        phone = request.form.get('phone', '')
        education = request.form.get('education', '')
        skills = request.form.get('skills', '')

        existing = Student.query.filter_by(email=email).first()
        if existing:
            flash('Email already registered!', 'danger')
            return redirect(url_for('register_student'))
        
        student = Student(
            name=name,
            email=email,
            password=generate_password_hash(password),
            phone=phone,
            education=education,
            skills=skills
        )
        db.session.add(student)
        db.session.commit()
        flash('Registration successful! Please login.', 'success')
        return redirect(url_for('login'))

    return render_template('register_student.html')


@app.route('/register/company', methods=['GET', 'POST'])
def register_company():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        password = request.form['password']
        hr_contact = request.form.get('hr_contact', '')
        website = request.form.get('website', '')
        industry = request.form.get('industry', '')

        existing = Company.query.filter_by(email=email).first()
        if existing:
            flash('Email already registered!', 'danger')
            return redirect(url_for('register_company'))
        
        company = Company(
            name=name,
            email=email,
            password=generate_password_hash(password),
            hr_contact=hr_contact,
            website=website,
            industry=industry
        )
        db.session.add(company)
        db.session.commit()
        flash('Registration successful! Please wait for admin approval.', 'success')
        return redirect(url_for('login'))
    
    return render_template('register_company.html')



@app.route('/admin/dashboard')
def admin_dashboard():
    if session.get('role') != 'admin':
        flash('Access denied.', 'danger')
        return redirect(url_for('login'))
    
    students = Student.query.all()
    companies = Company.query.all()
    drives = PlacementDrive.query.all()
    applications = Application.query.all()

    return render_template('admin_dashboard.html',
        students=students,
        companies=companies,
        drives=drives,
        applications=applications
    )



@app.route('/student/dashboard')
def student_dashboard():
    if session.get('role') != 'student':
        flash('Access denied.', 'danger')
        return redirect(url_for('login'))
    student = Student.query.get(session['user_id'])
    drives = PlacementDrive.query.filter_by(status='Approved').all()
    applications = Application.query.filter_by(student_id=student.id).all()
    return render_template('student_dashboard.html', student=student, drives=drives, applications=applications)


@app.route('/company/dashboard')
def company_dashboard():
    if session.get('role') != 'company':
        flash('Access denied.', 'danger')
        return redirect(url_for('login'))
    company = Company.query.get(session['user_id'])
    drives = PlacementDrive.query.filter_by(company_id=company.id).all()
    return render_template('company_dashboard.html', company=company, drives=drives)


@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out.', 'success')
    return redirect(url_for('login'))



@app.route('/admin/company/<int:id>/approve')
def approve_company(id):
    if session.get('role') != 'admin':
        flash('Access denied.', 'danger')
        return redirect(url_for('login'))
    company = Company.query.get_or_404(id)
    company.approval_status = 'Approved'
    db.session.commit()
    flash(f'{company.name} has been approved!', 'success')
    return redirect(url_for('admin_dashboard'))


@app.route('/admin/company/<int:id>/reject')
def reject_company(id):
    if session.get('role') != 'admin':
        flash('Access denied.', 'danger')
        return redirect(url_for('login'))
    company = Company.query.get_or_404(id)
    company.approval_status = 'Rejected'
    db.session.commit()
    flash(f'{company.name} has been rejected.', 'danger')
    return redirect(url_for('admin_dashboard'))



@app.route('/admin/company/<int:id>/blacklist')
def blacklist_company(id):
    if session.get('role') != 'admin':
        flash('Access denied.', 'danger')
        return redirect(url_for('login'))
    company = Company.query.get_or_404(id)
    company.is_active = False
    db.session.commit()
    flash(f'{company.name} has been blacklisted.', 'danger')
    return redirect(url_for('admin_dashboard'))


@app.route('/admin/company/<int:id>/activate')
def activate_company(id):
    if session.get('role') != 'admin':
        flash('Access denied.', 'danger')
        return redirect(url_for('login'))
    company = Company.query.get_or_404(id)
    company.is_active = True
    db.session.commit()
    flash(f'{company.name} has been activated.', 'success')
    return redirect(url_for('admin_dashboard'))



@app.route('/admin/student/<int:id>/blacklist')
def blacklist_student(id):
    if session.get('role') != 'admin':
        flash('Access denied.', 'danger')
        return redirect(url_for('login'))
    student = Student.query.get_or_404(id)
    student.is_active = False
    db.session.commit()
    flash(f'{student.name} has been blacklisted.', 'danger')
    return redirect(url_for('admin_dashboard'))



@app.route('/admin/student/<int:id>/activate')
def activate_student(id):
    if session.get('role') != 'admin':
        flash('Access denied.', 'danger')
        return redirect(url_for('login'))
    student = Student.query.get_or_404(id)
    student.is_active = True
    db.session.commit()
    flash(f'{student.name} has been activated.', 'success')
    return redirect(url_for('admin_dashboard'))



@app.route('/admin/drive/<int:id>/approve')
def approve_drive(id):
    if session.get('role') != 'admin':
        flash('Access denied.', 'danger')
        return redirect(url_for('login'))
    drive = PlacementDrive.query.get_or_404(id)
    drive.status = 'Approved'
    db.session.commit()
    flash(f'{drive.job_title} has been approved!', 'success')
    return redirect(url_for('admin_dashboard'))



@app.route('/admin/drive/<int:id>/reject')
def reject_drive(id):
    if session.get('role') != 'admin':
        flash('Access denied.', 'danger')
        return redirect(url_for('login'))
    drive = PlacementDrive.query.get_or_404(id)
    drive.status = 'Rejected'
    db.session.commit()
    flash(f'{drive.job_title} has been rejected!', 'danger')
    return redirect(url_for('admin_dashboard'))



@app.route('/admin/search')
def admin_search():
    if session.get('role') != 'admin':
        flash('Access denied.', 'danger')
        return redirect(url_for('login'))
    
    query = request.args.get('query', '')
    students = Student.query.filter(Student.name.contains(query) | Student.email.contains(query)).all()
    companies = Company.query.filter(Company.name.contains(query) | Company.email.contains(query)).all()

    return render_template('admin_dashboard.html',
        students=students,
        companies=companies,
        drives=PlacementDrive.query.all(),
        applications=Application.query.all(),
        search_query=query
    )



@app.route('/company/drive/create', methods=['GET', 'POST'])
def create_drive():
    if session.get('role') != 'company':
        flash('Access denied', 'danger')
        return redirect(url_for('login'))
    
    if request.method == 'POST':
        job_title = request.form['job_title']
        job_description = request.form.get('job_description', '')
        eligibility = request.form.get('eligibility', '')
        salary_range = request.form.get('salary_range', '')
        deadline = request.form.get('application_deadline', '')

        drive = PlacementDrive(
            company_id=session['user_id'],
            job_title=job_title,
            job_description=job_description,
            eligibility=eligibility,
            salary_range=salary_range,
        )

        if deadline:
            from datetime import datetime
            drive.application_deadline = datetime.strptime(deadline, '%Y-%m-%d')

        db.session.add(drive)
        db.session.commit()
        flash('Placement drive created! Waiting for admin approval.', 'success')
        return redirect(url_for('company_dashboard'))

    return render_template('create_drive.html')



@app.route('/company/drive/<int:id>/applications')
def view_drive_applications(id):
    if session.get('role') != 'company':
        flash('Access denied.', 'danger')
        return redirect(url_for('login'))
    drive = PlacementDrive.query.get_or_404(id)
    if drive.company_id != session['user_id']:
        flash('Access denied.', 'danger')
        return redirect(url_for('company_dashboard'))
    applications = Application.query.filter_by(drive_id=drive.id).all()
    return render_template('view_applications.html', drive=drive, applications=applications)



@app.route('/company/drive/<int:id>/close')
def close_drive(id):
    if session.get('role') != 'company':
        flash('Access denied.', 'danger')
        return redirect(url_for('login'))
    drive = PlacementDrive.query.get_or_404(id)
    if drive.company_id != session['user_id']:
        flash('Access denied.', 'danger')
        return redirect(url_for('company_dashboard'))
    drive.status = 'Closed'
    db.session.commit()
    flash(f'{drive.job_title} has been closed.', 'success')
    return redirect(url_for('company_dashboard'))



@app.route('/company/application/<int:id>/update/<status>')
def update_application_status(id, status):
    if session.get('role') != 'company':
        flash('Access denied.', 'danger')
        return redirect(url_for('login'))
    application = Application.query.get_or_404(id)
    drive = PlacementDrive.query.get(application.drive_id)
    if drive.company_id != session['user_id']:
        flash('Access denied.', 'danger')
        return redirect(url_for('company_dashboard'))
    if status in ['Shortlisted', 'Selected', 'Rejected']:
        application.status = status
        db.session.commit()
        flash(f'Application status updated to {status}.', 'success')
    return redirect(url_for('view_drive_applications', id=drive.id))



@app.route('/student/profile/edit', methods=['GET', 'POST'])
def edit_profile():
    if session.get('role') != 'student':
        flash('Access denied.', 'danger')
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
        student.email = request.form['email']
        student.phone = request.form.get('phone', '')
        student.education = request.form.get('education', '')
        student.skills = request.form.get('skills', '')
        resume = request.files.get('resume')
        if resume and resume.filename:
            import os
            filename = f"{student.id}_{resume.filename}"
            resume.save(os.path.join('static', 'uploads', filename))
            student.resume_path = filename
        db.session.commit()
        flash('Profile updated succesfully!', 'success')
        return redirect(url_for('student_dashboard'))
    
    return render_template('edit_profile.html', student=student)
    


@app.route('/student/apply/<int:id>')
def apply_drive(id):
    if session.get('role') != 'student':
        flash('Access denied.', 'danger')
        return redirect(url_for('login'))
    drive = PlacementDrive.query.get_or_404(id)   
    existing = Application.query.filter_by(student_id=session['user_id'], drive_id=drive.id).first()
    if existing:
        flash('You have already applied to this drive.', 'warning')
    else:
        application = Application(
            student_id=session['user_id'],
            drive_id=drive.id
        )
        db.session.add(application)
        db.session.commit()
        flash('Application submitted successfully!', 'success')
    return redirect(url_for('student_dashboard'))

if __name__ == '__main__':
    app.run(debug=True)
