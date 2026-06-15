from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import check_password_hash
from database import (
    init_db,
    get_user_by_username,
    # patients
    get_all_patients, get_patient_by_id,
    add_patient, update_patient, delete_patient,
    # doctors
    get_all_doctors, get_doctor_by_id,
    add_doctor, update_doctor, delete_doctor,
    # nurses
    get_all_nurses, get_nurse_by_id,
    add_nurse, update_nurse, delete_nurse,
    count_nurses,
    # appointments
    get_all_appointments, get_appointment_by_id,
    add_appointment, update_appointment, delete_appointment,
    # dashboard
    count_patients, count_doctors,
    count_appointments, count_today_appointments,
    count_appointments_by_status,
    get_recent_patients, get_upcoming_appointments,
)
from auth import login_required, roles_required

app = Flask(__name__)
app.secret_key = 'hms_secret_key_change_in_production'

# Initialise DB tables on startup
with app.app_context():
    init_db()

# ── Pagination helper ──────────────────────────────────────────────────────────
PER_PAGE = 10

def paginate(items, page, per_page=PER_PAGE):
    total      = len(items)
    total_pages = max(1, (total + per_page - 1) // per_page)
    page        = max(1, min(page, total_pages))
    start       = (page - 1) * per_page
    end         = start + per_page
    return items[start:end], page, total_pages, total


# ══════════════════════════════════════════════════════════════════════════════
#  HOME
# ══════════════════════════════════════════════════════════════════════════════

@app.route('/')
def home():
    return render_template('index.html')


# ══════════════════════════════════════════════════════════════════════════════
#  AUTH
# ══════════════════════════════════════════════════════════════════════════════

@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        username      = request.form.get('username', '').strip()
        password      = request.form.get('password', '').strip()
        selected_role = request.form.get('selected_role', '').strip()

        if not username or not password:
            flash('Please fill in all fields.', 'danger')
            return render_template('login.html')

        if not selected_role:
            flash('Please select your role before signing in.', 'warning')
            return render_template('login.html')

        user = get_user_by_username(username)

        if user and check_password_hash(user['password'], password):
            # Validate that the chosen role tab matches the account role
            if user['role'] != selected_role:
                flash(
                    f'This account is registered as "{user["role"]}", '
                    f'not "{selected_role}". Please select the correct role.',
                    'danger'
                )
                return render_template('login.html')

            session['user_id']  = user['id']
            session['username'] = user['username']
            session['role']     = user['role']
            flash(f'Welcome back, {user["username"]}! Signed in as {user["role"]}.', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid username or password. Please try again.', 'danger')

    return render_template('login.html')


@app.route('/logout')
def logout():
    username = session.get('username', '')
    session.clear()
    flash(f'Goodbye, {username}! You have been signed out.', 'info')
    return redirect(url_for('login'))


# ══════════════════════════════════════════════════════════════════════════════
#  DASHBOARD
# ══════════════════════════════════════════════════════════════════════════════

@app.route('/dashboard')
@login_required
def dashboard():
    appt_by_status = count_appointments_by_status()
    stats = {
        'total_patients':     count_patients(),
        'total_doctors':      count_doctors(),
        'total_nurses':       count_nurses(),
        'total_appointments': count_appointments(),
        'today_appointments': count_today_appointments(),
        # chart data
        'scheduled_count':    appt_by_status.get('scheduled', 0),
        'completed_count':    appt_by_status.get('completed', 0),
        'cancelled_count':    appt_by_status.get('cancelled', 0),
    }
    return render_template(
        'dashboard.html',
        stats=stats,
        recent_patients=get_recent_patients(6),
        upcoming_appointments=get_upcoming_appointments(5),
    )


# ══════════════════════════════════════════════════════════════════════════════
#  PATIENTS
# ══════════════════════════════════════════════════════════════════════════════

@app.route('/patients')
@login_required
def patients():
    search = request.args.get('search', '').strip()
    page   = int(request.args.get('page', 1))

    all_p = get_all_patients()
    if search:
        all_p = [p for p in all_p
                 if search.lower() in p['name'].lower()
                 or search.lower() in p['disease'].lower()
                 or search.lower() in p['phone'].lower()]

    items, page, total_pages, total = paginate(all_p, page)
    return render_template(
        'patients/list.html',
        patients=items, search=search,
        page=page, total_pages=total_pages, total=total,
    )


@app.route('/patients/add', methods=['GET', 'POST'])
@login_required
@roles_required('admin', 'receptionist')
def add_patient_route():
    if request.method == 'POST':
        name    = request.form.get('name', '').strip()
        age     = request.form.get('age', '').strip()
        disease = request.form.get('disease', '').strip()
        phone   = request.form.get('phone', '').strip()

        errors = []
        if not name:    errors.append('Patient name is required.')
        if not age or not age.isdigit() or not (0 < int(age) < 150):
            errors.append('A valid age between 1 and 149 is required.')
        if not disease: errors.append('Disease / condition is required.')
        if not phone:   errors.append('Phone number is required.')

        if errors:
            for e in errors: flash(e, 'danger')
            return render_template('patients/add.html', form=request.form)

        add_patient(name, int(age), disease, phone)
        flash(f'Patient "{name}" registered successfully!', 'success')
        return redirect(url_for('patients'))

    return render_template('patients/add.html', form={})


@app.route('/patients/edit/<int:patient_id>', methods=['GET', 'POST'])
@login_required
@roles_required('admin', 'receptionist')
def edit_patient_route(patient_id):
    patient = get_patient_by_id(patient_id)
    if not patient:
        flash('Patient not found.', 'danger')
        return redirect(url_for('patients'))

    if request.method == 'POST':
        name    = request.form.get('name', '').strip()
        age     = request.form.get('age', '').strip()
        disease = request.form.get('disease', '').strip()
        phone   = request.form.get('phone', '').strip()

        errors = []
        if not name:    errors.append('Patient name is required.')
        if not age or not age.isdigit() or not (0 < int(age) < 150):
            errors.append('A valid age between 1 and 149 is required.')
        if not disease: errors.append('Disease / condition is required.')
        if not phone:   errors.append('Phone number is required.')

        if errors:
            for e in errors: flash(e, 'danger')
            return render_template('patients/edit.html', patient=patient)

        update_patient(patient_id, name, int(age), disease, phone)
        flash(f'Patient "{name}" updated successfully!', 'success')
        return redirect(url_for('patients'))

    return render_template('patients/edit.html', patient=patient)


@app.route('/patients/delete/<int:patient_id>')
@login_required
@roles_required('admin')
def delete_patient_route(patient_id):
    patient = get_patient_by_id(patient_id)
    if not patient:
        flash('Patient not found.', 'danger')
    else:
        delete_patient(patient_id)
        flash(f'Patient "{patient["name"]}" has been deleted.', 'success')
    return redirect(url_for('patients'))


# ══════════════════════════════════════════════════════════════════════════════
#  DOCTORS
# ══════════════════════════════════════════════════════════════════════════════

@app.route('/doctors')
@login_required
def doctors():
    search = request.args.get('search', '').strip()
    page   = int(request.args.get('page', 1))

    all_d = get_all_doctors()
    if search:
        all_d = [d for d in all_d
                 if search.lower() in d['name'].lower()
                 or search.lower() in d['specialization'].lower()]

    items, page, total_pages, total = paginate(all_d, page, per_page=12)
    return render_template(
        'doctors/list.html',
        doctors=items, search=search,
        page=page, total_pages=total_pages, total=total,
    )


@app.route('/doctors/add', methods=['GET', 'POST'])
@login_required
@roles_required('admin')
def add_doctor_route():
    if request.method == 'POST':
        name           = request.form.get('name', '').strip()
        specialization = request.form.get('specialization', '').strip()
        experience     = request.form.get('experience', '').strip()
        phone          = request.form.get('phone', '').strip()

        errors = []
        if not name:           errors.append('Doctor name is required.')
        if not specialization: errors.append('Specialization is required.')
        if not experience or not experience.isdigit():
            errors.append('A valid number of years experience is required.')
        if not phone:          errors.append('Phone number is required.')

        if errors:
            for e in errors: flash(e, 'danger')
            return render_template('doctors/add.html', form=request.form)

        add_doctor(name, specialization, int(experience), phone)
        flash(f'Dr. {name} added successfully!', 'success')
        return redirect(url_for('doctors'))

    return render_template('doctors/add.html', form={})


@app.route('/doctors/edit/<int:doctor_id>', methods=['GET', 'POST'])
@login_required
@roles_required('admin')
def edit_doctor_route(doctor_id):
    doctor = get_doctor_by_id(doctor_id)
    if not doctor:
        flash('Doctor not found.', 'danger')
        return redirect(url_for('doctors'))

    if request.method == 'POST':
        name           = request.form.get('name', '').strip()
        specialization = request.form.get('specialization', '').strip()
        experience     = request.form.get('experience', '').strip()
        phone          = request.form.get('phone', '').strip()

        errors = []
        if not name:           errors.append('Doctor name is required.')
        if not specialization: errors.append('Specialization is required.')
        if not experience or not experience.isdigit():
            errors.append('A valid number of years experience is required.')
        if not phone:          errors.append('Phone number is required.')

        if errors:
            for e in errors: flash(e, 'danger')
            return render_template('doctors/edit.html', doctor=doctor)

        update_doctor(doctor_id, name, specialization, int(experience), phone)
        flash(f'Dr. {name} updated successfully!', 'success')
        return redirect(url_for('doctors'))

    return render_template('doctors/edit.html', doctor=doctor)


@app.route('/doctors/delete/<int:doctor_id>')
@login_required
@roles_required('admin')
def delete_doctor_route(doctor_id):
    doctor = get_doctor_by_id(doctor_id)
    if not doctor:
        flash('Doctor not found.', 'danger')
    else:
        delete_doctor(doctor_id)
        flash(f'Dr. {doctor["name"]} removed from the system.', 'success')
    return redirect(url_for('doctors'))


# ══════════════════════════════════════════════════════════════════════════════
#  NURSES
# ══════════════════════════════════════════════════════════════════════════════

@app.route('/nurses')
@login_required
def nurses():
    search = request.args.get('search', '').strip()
    page   = int(request.args.get('page', 1))

    all_n = get_all_nurses()
    if search:
        all_n = [n for n in all_n
                 if search.lower() in n['name'].lower()
                 or search.lower() in n['department'].lower()]

    items, page, total_pages, total = paginate(all_n, page, per_page=12)
    return render_template(
        'nurses/list.html',
        nurses=items, search=search,
        page=page, total_pages=total_pages, total=total,
    )


@app.route('/nurses/add', methods=['GET', 'POST'])
@login_required
@roles_required('admin')
def add_nurse_route():
    all_doctors = get_all_doctors()
    if request.method == 'POST':
        name       = request.form.get('name', '').strip()
        department = request.form.get('department', '').strip()
        shift      = request.form.get('shift', '').strip()
        experience = request.form.get('experience', '').strip()
        phone      = request.form.get('phone', '').strip()
        doctor_id  = request.form.get('doctor_id', '').strip() or None

        errors = []
        if not name:       errors.append('Nurse name is required.')
        if not department: errors.append('Department is required.')
        if not shift:      errors.append('Shift is required.')
        if not experience or not experience.isdigit():
            errors.append('A valid number of years experience is required.')
        if not phone:      errors.append('Phone number is required.')

        if errors:
            for e in errors: flash(e, 'danger')
            return render_template('nurses/add.html', form=request.form, doctors=all_doctors)

        add_nurse(name, department, shift, int(experience), phone, doctor_id)
        flash(f'Nurse {name} added successfully!', 'success')
        return redirect(url_for('nurses'))

    return render_template('nurses/add.html', form={}, doctors=all_doctors)


@app.route('/nurses/edit/<int:nurse_id>', methods=['GET', 'POST'])
@login_required
@roles_required('admin')
def edit_nurse_route(nurse_id):
    nurse = get_nurse_by_id(nurse_id)
    all_doctors = get_all_doctors()
    
    if not nurse:
        flash('Nurse not found.', 'danger')
        return redirect(url_for('nurses'))

    if request.method == 'POST':
        name       = request.form.get('name', '').strip()
        department = request.form.get('department', '').strip()
        shift      = request.form.get('shift', '').strip()
        experience = request.form.get('experience', '').strip()
        phone      = request.form.get('phone', '').strip()
        doctor_id  = request.form.get('doctor_id', '').strip() or None

        errors = []
        if not name:       errors.append('Nurse name is required.')
        if not department: errors.append('Department is required.')
        if not shift:      errors.append('Shift is required.')
        if not experience or not experience.isdigit():
            errors.append('A valid number of years experience is required.')
        if not phone:      errors.append('Phone number is required.')

        if errors:
            for e in errors: flash(e, 'danger')
            return render_template('nurses/edit.html', nurse=nurse, doctors=all_doctors)

        update_nurse(nurse_id, name, department, shift, int(experience), phone, doctor_id)
        flash(f'Nurse {name} updated successfully!', 'success')
        return redirect(url_for('nurses'))

    return render_template('nurses/edit.html', nurse=nurse, doctors=all_doctors)


@app.route('/nurses/delete/<int:nurse_id>')
@login_required
@roles_required('admin')
def delete_nurse_route(nurse_id):
    nurse = get_nurse_by_id(nurse_id)
    if not nurse:
        flash('Nurse not found.', 'danger')
    else:
        delete_nurse(nurse_id)
        flash(f'Nurse {nurse["name"]} removed from the system.', 'success')
    return redirect(url_for('nurses'))


# ══════════════════════════════════════════════════════════════════════════════
#  APPOINTMENTS
# ══════════════════════════════════════════════════════════════════════════════

@app.route('/appointments')
@login_required
def appointments():
    status_filter = request.args.get('status', '').strip()
    page          = int(request.args.get('page', 1))

    all_a = get_all_appointments()
    if status_filter:
        all_a = [a for a in all_a if a['status'] == status_filter]

    items, page, total_pages, total = paginate(all_a, page)
    return render_template(
        'appointments/list.html',
        appointments=items, status_filter=status_filter,
        page=page, total_pages=total_pages, total=total,
    )


@app.route('/appointments/add', methods=['GET', 'POST'])
@login_required
@roles_required('admin', 'receptionist')
def add_appointment_route():
    all_patients = get_all_patients()
    all_doctors  = get_all_doctors()

    if request.method == 'POST':
        patient_id       = request.form.get('patient_id', '').strip()
        doctor_id        = request.form.get('doctor_id', '').strip()
        appointment_date = request.form.get('appointment_date', '').strip()
        status           = request.form.get('status', 'scheduled').strip()
        notes            = request.form.get('notes', '').strip()

        errors = []
        if not patient_id:       errors.append('Please select a patient.')
        if not doctor_id:        errors.append('Please select a doctor.')
        if not appointment_date: errors.append('Appointment date is required.')

        if errors:
            for e in errors: flash(e, 'danger')
            return render_template('appointments/add.html',
                                   patients=all_patients, doctors=all_doctors,
                                   form=request.form)

        add_appointment(int(patient_id), int(doctor_id), appointment_date, status, notes)
        flash('Appointment booked successfully!', 'success')
        return redirect(url_for('appointments'))

    return render_template('appointments/add.html',
                           patients=all_patients, doctors=all_doctors, form={})


@app.route('/appointments/edit/<int:appt_id>', methods=['GET', 'POST'])
@login_required
@roles_required('admin', 'receptionist')
def edit_appointment_route(appt_id):
    appt         = get_appointment_by_id(appt_id)
    all_patients = get_all_patients()
    all_doctors  = get_all_doctors()

    if not appt:
        flash('Appointment not found.', 'danger')
        return redirect(url_for('appointments'))

    if request.method == 'POST':
        patient_id       = request.form.get('patient_id', '').strip()
        doctor_id        = request.form.get('doctor_id', '').strip()
        appointment_date = request.form.get('appointment_date', '').strip()
        status           = request.form.get('status', 'scheduled').strip()
        notes            = request.form.get('notes', '').strip()

        errors = []
        if not patient_id:       errors.append('Please select a patient.')
        if not doctor_id:        errors.append('Please select a doctor.')
        if not appointment_date: errors.append('Appointment date is required.')

        if errors:
            for e in errors: flash(e, 'danger')
            return render_template('appointments/edit.html',
                                   appt=appt, patients=all_patients, doctors=all_doctors)

        update_appointment(appt_id, int(patient_id), int(doctor_id),
                           appointment_date, status, notes)
        flash('Appointment updated successfully!', 'success')
        return redirect(url_for('appointments'))

    return render_template('appointments/edit.html',
                           appt=appt, patients=all_patients, doctors=all_doctors)


@app.route('/appointments/delete/<int:appt_id>')
@login_required
@roles_required('admin', 'receptionist')
def delete_appointment_route(appt_id):
    appt = get_appointment_by_id(appt_id)
    if not appt:
        flash('Appointment not found.', 'danger')
    else:
        delete_appointment(appt_id)
        flash('Appointment has been cancelled and removed.', 'success')
    return redirect(url_for('appointments'))


# ══════════════════════════════════════════════════════════════════════════════
#  ERROR HANDLERS
# ══════════════════════════════════════════════════════════════════════════════

@app.errorhandler(404)
def page_not_found(e):
    return render_template('404.html'), 404


@app.errorhandler(403)
def forbidden(e):
    flash('Access denied. You do not have permission to view this page.', 'danger')
    return redirect(url_for('dashboard'))


# ══════════════════════════════════════════════════════════════════════════════

if __name__ == '__main__':
    app.run(debug=True)