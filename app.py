from io import BytesIO

from flask import Flask, render_template, request, redirect, send_file, session
import mysql.connector
import os
from dotenv import load_dotenv

load_dotenv()

from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.enums import TA_CENTER

app = Flask(__name__)

app.secret_key = os.getenv("SECRET_KEY")

def get_db_connection():
    return mysql.connector.connect(
        host=os.getenv("DB_HOST"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        database=os.getenv("DB_NAME")
    )

@app.route("/", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        username = request.form.get("username")
        password = request.form.get("password")
        role = request.form.get("role")

        db = get_db_connection()
        cursor = db.cursor(dictionary=True)

        cursor.execute(
         "SELECT * FROM users WHERE username = %s AND password = %s AND role = %s",
            (username, password, role)
        )

        user = cursor.fetchone()

        cursor.close()
        db.close()

        if user:

            session["role"] = role
            session["username"] = username

            if role == "Super Admin":
                return redirect("/dashboard")

            elif role == "Veterinarian":
                return redirect("/veterinarian_dashboard")

            elif role == "Staff":
                return redirect("/staff_dashboard")

            elif role == "Customer":
                return redirect("/customer_dashboard")

        message = "Invalid username or password."
        return render_template("login.html", message=message)

    return render_template("login.html")

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        username = request.form.get("username")
        email = request.form.get("email")
        password = request.form.get("password")
        confirm_password = request.form.get("confirm_password")

        if password != confirm_password:
            return render_template(
                "register.html",
                message="Passwords do not match."
            )

        db = get_db_connection()
        cursor = db.cursor()

        try:
            cursor.execute(
                "INSERT INTO users (username, email, password) VALUES (%s, %s, %s)",
                (username, email, password)
            )

            db.commit()

        except mysql.connector.Error:
            db.rollback()

            cursor.close()
            db.close()

            return render_template(
                "register.html",
                message="Username or email already exists."
            )

        cursor.close()
        db.close()

        return redirect("/")

    return render_template("register.html")

@app.route("/forgot_password", methods=["GET", "POST"])
def forgot_password():

    if request.method == "POST":

        username = request.form.get("username")
        email = request.form.get("email")
        new_password = request.form.get("new_password")
        confirm_password = request.form.get("confirm_password")

        if new_password != confirm_password:
            return render_template(
                "forgot_password.html",
                message="Passwords do not match."
            )

        db = get_db_connection()
        cursor = db.cursor(dictionary=True)

        cursor.execute(
            "SELECT * FROM users WHERE username = %s AND email = %s",
            (username, email)
        )

        user = cursor.fetchone()

        if not user:
            cursor.close()
            db.close()

            return render_template(
                "forgot_password.html",
                message="Username or email not found."
            )

        cursor.close()

        cursor = db.cursor()

        cursor.execute(
            "UPDATE users SET password = %s WHERE username = %s AND email = %s",
            (new_password, username, email)
        )

        db.commit()

        cursor.close()
        db.close()

        return redirect("/")

    return render_template("forgot_password.html")

@app.route("/dashboard")
def dashboard():

    if session.get("role") != "Super Admin":

        if session.get("role") == "Veterinarian":
            return redirect("/veterinarian_dashboard")

        elif session.get("role") == "Staff":
            return redirect("/staff_dashboard")

        elif session.get("role") == "Customer":
            return redirect("/customer_dashboard")

        else:
            return redirect("/")

    db = get_db_connection()
    cursor = db.cursor()

    cursor.execute("SELECT username, email, phone, role FROM users WHERE username = 'shifa'")
    admin = cursor.fetchone()

    cursor.execute("SELECT COUNT(*) FROM pets")
    total_pets = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM owners")
    total_owners = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM veterinarians")
    total_veterinarians = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM appointments WHERE appointment_date = CURDATE()")
    total_appointments = cursor.fetchone()[0]

    notifications = []

    if total_appointments > 0:
        notifications.append(
            f"📅 You have {total_appointments} appointment(s) today."
        )

    cursor.execute("""
        SELECT COUNT(*)
        FROM vaccinations
        WHERE next_due_date BETWEEN CURDATE()
        AND DATE_ADD(CURDATE(), INTERVAL 7 DAY)
    """)

    vaccines_due = cursor.fetchone()[0]

    if vaccines_due > 0:
        notifications.append(
            f"💉 {vaccines_due} vaccination(s) are due within 7 days."
        )

    cursor.execute("""
        SELECT COUNT(*)
        FROM appointments
        WHERE appointment_date = DATE_ADD(CURDATE(), INTERVAL 1 DAY)
    """)

    tomorrow_appointments = cursor.fetchone()[0]

    if tomorrow_appointments > 0:
        notifications.append(
            f"📅 You have {tomorrow_appointments} appointment(s) tomorrow."
        )

    cursor.close()
    db.close()

    return render_template(
        "dashboard.html",
        total_pets=total_pets,
        total_owners=total_owners,
        total_veterinarians=total_veterinarians,
        total_appointments=total_appointments,
        notifications=notifications,
        admin=admin
    )

@app.route("/pets")
def pets():

    if session.get("role") == "Customer":
        return redirect("/customer_pets")

    db = get_db_connection()
    cursor = db.cursor(dictionary=True)

    cursor.execute("SELECT * FROM pets ORDER BY id DESC")
    pets = cursor.fetchall()

    cursor.close()
    db.close()

    return render_template("pets.html", pets=pets)

@app.route("/customer_pets")
def customer_pets():

    db = get_db_connection()
    cursor = db.cursor(dictionary=True)

    cursor.execute(
        "SELECT * FROM pets WHERE owner_name = %s ORDER BY id DESC",
        (session.get("username"),)
    )

    pets = cursor.fetchall()

    cursor.close()
    db.close()

    return render_template("pets.html", pets=pets)

@app.route("/owners")
def owners():

    if session.get("role") == "Customer":
        return redirect("/customer_owner")

    db = get_db_connection()
    cursor = db.cursor(dictionary=True)

    cursor.execute("SELECT * FROM owners ORDER BY id DESC")
    owners = cursor.fetchall()

    cursor.close()
    db.close()

    return render_template("owners.html", owners=owners)

@app.route("/customer_owner")
def customer_owner():

    db = get_db_connection()
    cursor = db.cursor(dictionary=True)

    cursor.execute(
        "SELECT * FROM owners WHERE owner_name = %s ORDER BY id DESC",
        (session.get("username"),)
    )

    owners = cursor.fetchall()

    cursor.close()
    db.close()

    return render_template("owners.html", owners=owners)

@app.route("/add_pet", methods=["POST"])
def add_pet():

    pet_name = request.form.get("pet_name")
    species = request.form.get("species")
    breed = request.form.get("breed")
    age = request.form.get("age")
    gender = request.form.get("gender")
    owner_name = request.form.get("owner_name")
    contact = request.form.get("contact")

    db = get_db_connection()
    cursor = db.cursor()

    sql = """
    INSERT INTO pets
    (pet_name, species, breed, age, gender, owner_name, contact)
    VALUES (%s, %s, %s, %s, %s, %s, %s)
    """

    values = (
        pet_name,
        species,
        breed,
        age,
        gender,
        owner_name,
        contact
    )

    cursor.execute(sql, values)
    db.commit()

    cursor.close()
    db.close()

    return redirect("/pets")

@app.route("/add_customer_pet", methods=["POST"])
def add_customer_pet():

    pet_name = request.form.get("pet_name")
    species = request.form.get("species")
    breed = request.form.get("breed")
    age = request.form.get("age")
    gender = request.form.get("gender")
    contact = request.form.get("contact")

    owner_name = session.get("username")

    db = get_db_connection()
    cursor = db.cursor()

    sql = """
    INSERT INTO pets
    (pet_name, species, breed, age, gender, owner_name, contact)
    VALUES (%s, %s, %s, %s, %s, %s, %s)
    """

    values = (
        pet_name,
        species,
        breed,
        age,
        gender,
        owner_name,
        contact
    )

    cursor.execute(sql, values)
    db.commit()

    cursor.close()
    db.close()

    return redirect("/customer_pets")

@app.route("/add_owner", methods=["POST"])
def add_owner():

    owner_name = request.form.get("owner_name")
    contact = request.form.get("contact")
    email = request.form.get("email")
    address = request.form.get("address")

    db = get_db_connection()
    cursor = db.cursor()

    sql = """
    INSERT INTO owners
    (owner_name, contact, email, address)
    VALUES (%s, %s, %s, %s)
    """

    values = (
        owner_name,
        contact,
        email,
        address
    )

    cursor.execute(sql, values)
    db.commit()

    cursor.close()
    db.close()

    return redirect("/owners")

@app.route("/add_customer_owner", methods=["POST"])
def add_customer_owner():

    owner_name = session.get("username")
    contact = request.form.get("contact")
    email = request.form.get("email")
    address = request.form.get("address")

    db = get_db_connection()
    cursor = db.cursor()

    sql = """
    INSERT INTO owners
    (owner_name, contact, email, address)
    VALUES (%s, %s, %s, %s)
    """

    values = (
        owner_name,
        contact,
        email,
        address
    )

    cursor.execute(sql, values)
    db.commit()

    cursor.close()
    db.close()

    return redirect("/customer_owner")

@app.route("/veterinarians")
def veterinarians():

    db = get_db_connection()
    cursor = db.cursor(dictionary=True)

    cursor.execute("SELECT * FROM veterinarians ORDER BY id DESC")
    veterinarians = cursor.fetchall()

    cursor.close()
    db.close()

    return render_template("veterinarians.html", veterinarians=veterinarians)


@app.route("/add_veterinarian", methods=["POST"])
def add_veterinarian():

    vet_name = request.form.get("vet_name")
    specialization = request.form.get("specialization")
    contact = request.form.get("contact")
    email = request.form.get("email")

    db = get_db_connection()
    cursor = db.cursor()

    sql = """
    INSERT INTO veterinarians
    (vet_name, specialization, contact, email)
    VALUES (%s, %s, %s, %s)
    """

    values = (
        vet_name,
        specialization,
        contact,
        email
    )

    cursor.execute(sql, values)
    db.commit()

    cursor.close()
    db.close()

    return redirect("/veterinarians")

@app.route("/delete_veterinarian/<int:vet_id>")
def delete_veterinarian(vet_id):

    db = get_db_connection()
    cursor = db.cursor()

    cursor.execute(
        "DELETE FROM veterinarians WHERE id = %s",
        (vet_id,)
    )

    db.commit()

    cursor.close()
    db.close()

    return redirect("/veterinarians")

@app.route("/edit_veterinarian/<int:vet_id>", methods=["GET", "POST"])
def edit_veterinarian(vet_id):

    db = get_db_connection()
    cursor = db.cursor(dictionary=True)

    if request.method == "POST":

        vet_name = request.form.get("vet_name")
        specialization = request.form.get("specialization")
        contact = request.form.get("contact")
        email = request.form.get("email")

        sql = """
        UPDATE veterinarians
        SET vet_name = %s,
            specialization = %s,
            contact = %s,
            email = %s
        WHERE id = %s
        """

        values = (
            vet_name,
            specialization,
            contact,
            email,
            vet_id
        )

        cursor.execute(sql, values)
        db.commit()

        cursor.close()
        db.close()

        return redirect("/veterinarians")

    cursor.execute(
        "SELECT * FROM veterinarians WHERE id = %s",
        (vet_id,)
    )

    veterinarian = cursor.fetchone()

    cursor.close()
    db.close()

    return render_template(
        "edit_veterinarian.html",
        veterinarian=veterinarian
    )

@app.route("/appointments")
def appointments():

    if session.get("role") == "Customer":
        return redirect("/customer_appointments")

    db = get_db_connection()
    cursor = db.cursor(dictionary=True)

    cursor.execute("SELECT * FROM appointments ORDER BY id DESC")
    appointments = cursor.fetchall()

    cursor.close()
    db.close()

    return render_template("appointments.html", appointments=appointments)

@app.route("/customer_appointments")
def customer_appointments():

    db = get_db_connection()
    cursor = db.cursor(dictionary=True)

    cursor.execute(
        "SELECT * FROM appointments WHERE owner_name = %s ORDER BY id DESC",
        (session.get("username"),)
    )

    appointments = cursor.fetchall()

    cursor.close()
    db.close()

    return render_template("appointments.html", appointments=appointments)

@app.route("/add_appointment", methods=["POST"])
def add_appointment():

    pet_name = request.form.get("pet_name")
    owner_name = request.form.get("owner_name")
    vet_name = request.form.get("vet_name")
    appointment_date = request.form.get("appointment_date")
    appointment_time = request.form.get("appointment_time")
    reason = request.form.get("reason")
    status = request.form.get("status")

    db = get_db_connection()
    cursor = db.cursor()

    sql = """
    INSERT INTO appointments
    (pet_name, owner_name, vet_name, appointment_date, appointment_time, reason, status)
    VALUES (%s, %s, %s, %s, %s, %s, %s)
    """

    values = (
        pet_name,
        owner_name,
        vet_name,
        appointment_date,
        appointment_time,
        reason,
        status
    )

    cursor.execute(sql, values)
    db.commit()

    cursor.close()
    db.close()

    return redirect("/appointments")

@app.route("/add_customer_appointment", methods=["POST"])
def add_customer_appointment():

    pet_name = request.form.get("pet_name")
    vet_name = request.form.get("vet_name")
    appointment_date = request.form.get("appointment_date")
    appointment_time = request.form.get("appointment_time")
    reason = request.form.get("reason")
    status = request.form.get("status")

    owner_name = session.get("username")

    db = get_db_connection()
    cursor = db.cursor()

    sql = """
    INSERT INTO appointments
    (pet_name, owner_name, vet_name, appointment_date, appointment_time, reason, status)
    VALUES (%s, %s, %s, %s, %s, %s, %s)
    """

    values = (
        pet_name,
        owner_name,
        vet_name,
        appointment_date,
        appointment_time,
        reason,
        status
    )

    cursor.execute(sql, values)
    db.commit()

    cursor.close()
    db.close()

    return redirect("/customer_appointments")

@app.route("/edit_appointment/<int:appointment_id>", methods=["GET", "POST"])
def edit_appointment(appointment_id):

    db = get_db_connection()
    cursor = db.cursor(dictionary=True)

    if request.method == "POST":

        pet_name = request.form.get("pet_name")
        owner_name = request.form.get("owner_name")
        vet_name = request.form.get("vet_name")
        appointment_date = request.form.get("appointment_date")
        appointment_time = request.form.get("appointment_time")
        reason = request.form.get("reason")
        status = request.form.get("status")

        sql = """
        UPDATE appointments
        SET pet_name = %s,
            owner_name = %s,
            vet_name = %s,
            appointment_date = %s,
            appointment_time = %s,
            reason = %s,
            status = %s
        WHERE id = %s
        """

        values = (
            pet_name,
            owner_name,
            vet_name,
            appointment_date,
            appointment_time,
            reason,
            status,
            appointment_id
        )

        cursor.execute(sql, values)
        db.commit()

        cursor.close()
        db.close()

        return redirect("/appointments")

    cursor.execute(
        "SELECT * FROM appointments WHERE id = %s",
        (appointment_id,)
    )

    appointment = cursor.fetchone()

    cursor.close()
    db.close()

    return render_template(
        "edit_appointment.html",
        appointment=appointment
    )

@app.route("/delete_appointment/<int:appointment_id>")
def delete_appointment(appointment_id):

    db = get_db_connection()
    cursor = db.cursor()

    cursor.execute(
        "DELETE FROM appointments WHERE id = %s",
        (appointment_id,)
    )

    db.commit()

    cursor.close()
    db.close()

    return redirect("/appointments")

@app.route("/vaccinations")
def vaccinations():

    if session.get("role") == "Customer":
        return redirect("/customer_vaccinations")

    db = get_db_connection()
    cursor = db.cursor(dictionary=True)

    cursor.execute("SELECT * FROM vaccinations ORDER BY id DESC")
    vaccinations = cursor.fetchall()

    cursor.close()
    db.close()

    return render_template("vaccinations.html", vaccinations=vaccinations)

@app.route("/customer_vaccinations")
def customer_vaccinations():

    db = get_db_connection()
    cursor = db.cursor(dictionary=True)

    cursor.execute(
        "SELECT * FROM vaccinations WHERE pet_name IN (SELECT pet_name FROM pets WHERE owner_name = %s) ORDER BY id DESC",
        (session.get("username"),)
    )

    vaccinations = cursor.fetchall()

    cursor.close()
    db.close()

    return render_template("vaccinations.html", vaccinations=vaccinations)


@app.route("/add_vaccination", methods=["POST"])
def add_vaccination():

    pet_name = request.form.get("pet_name")
    vaccine_name = request.form.get("vaccine_name")
    vaccination_date = request.form.get("vaccination_date")
    next_due_date = request.form.get("next_due_date")
    veterinarian = request.form.get("veterinarian")
    notes = request.form.get("notes")

    db = get_db_connection()
    cursor = db.cursor()

    sql = """
    INSERT INTO vaccinations
    (pet_name, vaccine_name, vaccination_date, next_due_date, veterinarian, notes)
    VALUES (%s, %s, %s, %s, %s, %s)
    """

    values = (
        pet_name,
        vaccine_name,
        vaccination_date,
        next_due_date,
        veterinarian,
        notes
    )

    cursor.execute(sql, values)
    db.commit()

    cursor.close()
    db.close()

    return redirect("/vaccinations")

@app.route("/add_customer_vaccination", methods=["POST"])
def add_customer_vaccination():

    pet_name = request.form.get("pet_name")
    vaccine_name = request.form.get("vaccine_name")
    vaccination_date = request.form.get("vaccination_date")
    next_due_date = request.form.get("next_due_date")
    veterinarian = request.form.get("veterinarian")
    notes = request.form.get("notes")

    db = get_db_connection()
    cursor = db.cursor()

    sql = """
    INSERT INTO vaccinations
    (pet_name, vaccine_name, vaccination_date, next_due_date, veterinarian, notes)
    VALUES (%s, %s, %s, %s, %s, %s)
    """

    values = (
        pet_name,
        vaccine_name,
        vaccination_date,
        next_due_date,
        veterinarian,
        notes
    )

    cursor.execute(sql, values)
    db.commit()

    cursor.close()
    db.close()

    return redirect("/customer_vaccinations")

@app.route("/edit_vaccination/<int:vaccination_id>", methods=["GET", "POST"])
def edit_vaccination(vaccination_id):

    db = get_db_connection()
    cursor = db.cursor(dictionary=True)

    if request.method == "POST":

        pet_name = request.form.get("pet_name")
        vaccine_name = request.form.get("vaccine_name")
        vaccination_date = request.form.get("vaccination_date")
        next_due_date = request.form.get("next_due_date")
        veterinarian = request.form.get("veterinarian")
        notes = request.form.get("notes")

        sql = """
        UPDATE vaccinations
        SET pet_name = %s,
            vaccine_name = %s,
            vaccination_date = %s,
            next_due_date = %s,
            veterinarian = %s,
            notes = %s
        WHERE id = %s
        """

        values = (
            pet_name,
            vaccine_name,
            vaccination_date,
            next_due_date,
            veterinarian,
            notes,
            vaccination_id
        )

        cursor.execute(sql, values)
        db.commit()

        cursor.close()
        db.close()

        return redirect("/vaccinations")

    cursor.execute(
        "SELECT * FROM vaccinations WHERE id = %s",
        (vaccination_id,)
    )

    vaccination = cursor.fetchone()

    cursor.close()
    db.close()

    return render_template(
        "edit_vaccination.html",
        vaccination=vaccination
    )

@app.route("/delete_vaccination/<int:vaccination_id>")
def delete_vaccination(vaccination_id):

    db = get_db_connection()
    cursor = db.cursor()

    cursor.execute(
        "DELETE FROM vaccinations WHERE id = %s",
        (vaccination_id,)
    )

    db.commit()

    cursor.close()
    db.close()

    return redirect("/vaccinations")

@app.route("/medical_records")
def medical_records():

    if session.get("role") == "Customer":
        return redirect("/customer_medical_records")

    db = get_db_connection()
    cursor = db.cursor(dictionary=True)

    cursor.execute("SELECT * FROM medical_records ORDER BY id DESC")
    medical_records = cursor.fetchall()

    cursor.close()
    db.close()

    return render_template(
        "medical_records.html",
        medical_records=medical_records
    )

@app.route("/customer_medical_records")
def customer_medical_records():

    db = get_db_connection()
    cursor = db.cursor(dictionary=True)

    cursor.execute(
        """SELECT * FROM medical_records
           WHERE pet_name IN (
               SELECT pet_name FROM pets
               WHERE owner_name = %s
           )
           ORDER BY id DESC""",
        (session.get("username"),)
    )

    medical_records = cursor.fetchall()

    cursor.close()
    db.close()

    return render_template(
        "medical_records.html",
        medical_records=medical_records
    )

@app.route("/add_medical_record", methods=["POST"])
def add_medical_record():

    pet_name = request.form.get("pet_name")
    owner_name = request.form.get("owner_name")
    veterinarian = request.form.get("veterinarian")
    visit_date = request.form.get("visit_date")
    diagnosis = request.form.get("diagnosis")
    treatment = request.form.get("treatment")
    medicines = request.form.get("medicines")
    notes = request.form.get("notes")

    db = get_db_connection()
    cursor = db.cursor()

    sql = """
    INSERT INTO medical_records
    (pet_name, owner_name, veterinarian, visit_date,
     diagnosis, treatment, medicines, notes)
    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
    """

    values = (
        pet_name,
        owner_name,
        veterinarian,
        visit_date,
        diagnosis,
        treatment,
        medicines,
        notes
    )

    cursor.execute(sql, values)
    db.commit()

    cursor.close()
    db.close()

    return redirect("/medical_records")

@app.route("/add_customer_medical_record", methods=["POST"])
def add_customer_medical_record():

    pet_name = request.form.get("pet_name")
    veterinarian = request.form.get("veterinarian")
    visit_date = request.form.get("visit_date")
    diagnosis = request.form.get("diagnosis")
    treatment = request.form.get("treatment")
    medicines = request.form.get("medicines")
    notes = request.form.get("notes")

    owner_name = session.get("username")

    db = get_db_connection()
    cursor = db.cursor()

    sql = """
    INSERT INTO medical_records
    (pet_name, owner_name, veterinarian, visit_date,
     diagnosis, treatment, medicines, notes)
    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
    """

    values = (
        pet_name,
        owner_name,
        veterinarian,
        visit_date,
        diagnosis,
        treatment,
        medicines,
        notes
    )

    cursor.execute(sql, values)
    db.commit()

    cursor.close()
    db.close()

    return redirect("/customer_medical_records")

@app.route("/edit_medical_record/<int:record_id>", methods=["GET", "POST"])
def edit_medical_record(record_id):

    db = get_db_connection()
    cursor = db.cursor(dictionary=True)

    if request.method == "POST":

        pet_name = request.form.get("pet_name")
        owner_name = request.form.get("owner_name")
        veterinarian = request.form.get("veterinarian")
        visit_date = request.form.get("visit_date")
        diagnosis = request.form.get("diagnosis")
        treatment = request.form.get("treatment")
        medicines = request.form.get("medicines")
        notes = request.form.get("notes")

        sql = """
        UPDATE medical_records
        SET pet_name = %s,
            owner_name = %s,
            veterinarian = %s,
            visit_date = %s,
            diagnosis = %s,
            treatment = %s,
            medicines = %s,
            notes = %s
        WHERE id = %s
        """

        values = (
            pet_name,
            owner_name,
            veterinarian,
            visit_date,
            diagnosis,
            treatment,
            medicines,
            notes,
            record_id
        )

        cursor.execute(sql, values)
        db.commit()

        cursor.close()
        db.close()

        return redirect("/medical_records")

    cursor.execute(
        "SELECT * FROM medical_records WHERE id = %s",
        (record_id,)
    )

    record = cursor.fetchone()

    cursor.close()
    db.close()

    return render_template(
        "edit_medical_record.html",
        record=record
    )

@app.route("/delete_medical_record/<int:record_id>")
def delete_medical_record(record_id):

    db = get_db_connection()
    cursor = db.cursor()

    cursor.execute(
        "DELETE FROM medical_records WHERE id = %s",
        (record_id,)
    )

    db.commit()

    cursor.close()
    db.close()

    return redirect("/medical_records")

@app.route("/billing")
def billing():

    if session.get("role") == "Customer":
        return redirect("/customer_billing")

    db = get_db_connection()
    cursor = db.cursor(dictionary=True)

    cursor.execute("SELECT * FROM billing ORDER BY id DESC")
    billing = cursor.fetchall()

    cursor.close()
    db.close()

    return render_template(
        "billing.html",
        billing=billing
    )

@app.route("/customer_billing")
def customer_billing():

    db = get_db_connection()
    cursor = db.cursor(dictionary=True)

    cursor.execute(
        """SELECT * FROM billing
           WHERE pet_name IN (
               SELECT pet_name FROM pets
               WHERE owner_name = %s
           )
           ORDER BY id DESC""",
        (session.get("username"),)
    )

    billing = cursor.fetchall()

    cursor.close()
    db.close()

    return render_template(
        "billing.html",
        billing=billing
    )

@app.route("/add_billing", methods=["POST"])
def add_billing():

    invoice_number = request.form.get("invoice_number")
    pet_name = request.form.get("pet_name")
    owner_name = request.form.get("owner_name")
    service = request.form.get("service")
    amount = request.form.get("amount")
    payment_status = request.form.get("payment_status")
    billing_date = request.form.get("billing_date")

    db = get_db_connection()
    cursor = db.cursor()

    sql = """
    INSERT INTO billing
    (invoice_number, pet_name, owner_name, service,
     amount, payment_status, billing_date)
    VALUES (%s, %s, %s, %s, %s, %s, %s)
    """

    values = (
        invoice_number,
        pet_name,
        owner_name,
        service,
        amount,
        payment_status,
        billing_date
    )

    cursor.execute(sql, values)
    db.commit()

    cursor.close()
    db.close()

    return redirect("/billing")

@app.route("/add_customer_billing", methods=["POST"])
def add_customer_billing():

    invoice_number = request.form.get("invoice_number")
    pet_name = request.form.get("pet_name")
    service = request.form.get("service")
    amount = request.form.get("amount")
    payment_status = request.form.get("payment_status")
    billing_date = request.form.get("billing_date")

    owner_name = session.get("username")

    db = get_db_connection()
    cursor = db.cursor()

    sql = """
    INSERT INTO billing
    (invoice_number, pet_name, owner_name, service,
     amount, payment_status, billing_date)
    VALUES (%s, %s, %s, %s, %s, %s, %s)
    """

    values = (
        invoice_number,
        pet_name,
        owner_name,
        service,
        amount,
        payment_status,
        billing_date
    )

    cursor.execute(sql, values)
    db.commit()

    cursor.close()
    db.close()

    return redirect("/customer_billing")

@app.route("/edit_billing/<int:billing_id>", methods=["GET", "POST"])
def edit_billing(billing_id):

    db = get_db_connection()
    cursor = db.cursor(dictionary=True)

    if request.method == "POST":

        invoice_number = request.form.get("invoice_number")
        pet_name = request.form.get("pet_name")
        owner_name = request.form.get("owner_name")
        service = request.form.get("service")
        amount = request.form.get("amount")
        payment_status = request.form.get("payment_status")
        billing_date = request.form.get("billing_date")

        sql = """
        UPDATE billing
        SET invoice_number = %s,
            pet_name = %s,
            owner_name = %s,
            service = %s,
            amount = %s,
            payment_status = %s,
            billing_date = %s
        WHERE id = %s
        """

        values = (
            invoice_number,
            pet_name,
            owner_name,
            service,
            amount,
            payment_status,
            billing_date,
            billing_id
        )

        cursor.execute(sql, values)
        db.commit()

        cursor.close()
        db.close()

        return redirect("/billing")

    cursor.execute(
        "SELECT * FROM billing WHERE id = %s",
        (billing_id,)
    )

    bill = cursor.fetchone()

    cursor.close()
    db.close()

    return render_template(
        "edit_billing.html",
        bill=bill
    )

@app.route("/delete_billing/<int:billing_id>")
def delete_billing(billing_id):

    db = get_db_connection()
    cursor = db.cursor()

    cursor.execute(
        "DELETE FROM billing WHERE id = %s",
        (billing_id,)
    )

    db.commit()

    cursor.close()
    db.close()

    return redirect("/billing")

@app.route("/reports")
def reports():

    # Customer is not allowed to access Reports
    if session.get("role") == "Customer":
        return redirect("/customer_dashboard")

    db = get_db_connection()
    cursor = db.cursor(dictionary=True)

    cursor.execute("SELECT pet_name FROM pets")
    pets = cursor.fetchall()

    cursor.execute("SELECT COUNT(*) AS total FROM pets")
    total_pets = cursor.fetchone()["total"]

    cursor.execute("SELECT COUNT(*) AS total FROM owners")
    total_owners = cursor.fetchone()["total"]

    cursor.execute("SELECT COUNT(*) AS total FROM veterinarians")
    total_vets = cursor.fetchone()["total"]

    cursor.execute("SELECT COUNT(*) AS total FROM appointments")
    total_appointments = cursor.fetchone()["total"]

    cursor.execute("SELECT * FROM billing ORDER BY id DESC")
    billing = cursor.fetchall()

    cursor.execute("SELECT * FROM medical_records ORDER BY id DESC")
    medical_records = cursor.fetchall()

    cursor.close()
    db.close()

    return render_template(
        "reports.html",
        total_pets=total_pets,
        total_owners=total_owners,
        total_vets=total_vets,
        total_appointments=total_appointments,
        billing=billing,
        medical_records=medical_records,
        pets=pets
    )

@app.route("/edit_pet/<int:pet_id>", methods=["GET", "POST"])
def edit_pet(pet_id):

    db = get_db_connection()
    cursor = db.cursor(dictionary=True)

    if request.method == "POST":

        pet_name = request.form.get("pet_name")
        species = request.form.get("species")
        breed = request.form.get("breed")
        age = request.form.get("age")
        gender = request.form.get("gender")
        owner_name = request.form.get("owner_name")
        contact = request.form.get("contact")

        sql = """
        UPDATE pets
        SET pet_name = %s,
            species = %s,
            breed = %s,
            age = %s,
            gender = %s,
            owner_name = %s,
            contact = %s
        WHERE id = %s
        """

        values = (
            pet_name,
            species,
            breed,
            age,
            gender,
            owner_name,
            contact,
            pet_id
        )

        cursor.execute(sql, values)
        db.commit()

        cursor.close()
        db.close()

        return redirect("/pets")

    cursor.execute(
        "SELECT * FROM pets WHERE id = %s",
        (pet_id,)
    )

    pet = cursor.fetchone()

    cursor.close()
    db.close()

    return render_template(
        "edit_pet.html",
        pet=pet
    )

@app.route("/delete_pet/<int:pet_id>")
def delete_pet(pet_id):

    db = get_db_connection()
    cursor = db.cursor()

    cursor.execute(
        "DELETE FROM pets WHERE id = %s",
        (pet_id,)
    )

    db.commit()

    cursor.close()
    db.close()

    return redirect("/pets")

@app.route("/edit_owner/<int:owner_id>", methods=["GET", "POST"])
def edit_owner(owner_id):

    db = get_db_connection()
    cursor = db.cursor(dictionary=True)

    if request.method == "POST":

        owner_name = request.form.get("owner_name")
        contact = request.form.get("contact")
        email = request.form.get("email")
        address = request.form.get("address")

        sql = """
        UPDATE owners
        SET owner_name = %s,
            contact = %s,
            email = %s,
            address = %s
        WHERE id = %s
        """

        values = (
            owner_name,
            contact,
            email,
            address,
            owner_id
        )

        cursor.execute(sql, values)
        db.commit()

        cursor.close()
        db.close()

        return redirect("/owners")

    cursor.execute(
        "SELECT * FROM owners WHERE id = %s",
        (owner_id,)
    )

    owner = cursor.fetchone()

    cursor.close()
    db.close()

    return render_template(
        "edit_owner.html",
        owner=owner
    )

@app.route("/delete_owner/<int:owner_id>")
def delete_owner(owner_id):

    db = get_db_connection()
    cursor = db.cursor()

    cursor.execute(
        "DELETE FROM owners WHERE id = %s",
        (owner_id,)
    )

    db.commit()

    cursor.close()
    db.close()

    return redirect("/owners")

@app.route("/veterinarian_dashboard")
def veterinarian_dashboard():

    if session.get("role") != "Veterinarian":
        return redirect("/customer_dashboard")

    return render_template("veterinarian_dashboard.html")

@app.route("/staff_dashboard")
def staff_dashboard():

    if session.get("role") != "Staff":
        return redirect("/customer_dashboard")

    return render_template("staff_dashboard.html")

@app.route("/customer_dashboard")
def customer_dashboard():

    if session.get("role") != "Customer":

        if session.get("role") == "Veterinarian":
            return redirect("/veterinarian_dashboard")

        elif session.get("role") == "Staff":
            return redirect("/staff_dashboard")

        else:
            return redirect("/dashboard")

    return render_template("customer_dashboard.html")

@app.route("/export_report")
def export_report():

    pet_name = request.args.get("pet_name")

    if not pet_name:
        return "Please select a pet."

    db = get_db_connection()
    cursor = db.cursor(dictionary=True)

    cursor.execute(
        "SELECT * FROM pets WHERE pet_name = %s LIMIT 1",
        (pet_name,)
    )

    pet = cursor.fetchone()

    cursor.execute(
    "SELECT * FROM billing WHERE pet_name = %s ORDER BY id DESC",
    (pet_name,)
    )

    billing = cursor.fetchall()

    cursor.execute(
        "SELECT * FROM medical_records WHERE pet_name = %s ORDER BY id DESC",
        (pet_name,)
    )

    medical_records = cursor.fetchall()

    cursor.close()
    db.close()

    if not pet:
        return "Pet not found."

    billing_text = ""

    for bill in billing:
        billing_text += (
            f"Invoice: {bill['invoice_number']} | "
            f"Service: {bill['service']} | "
            f"Amount: Rs. {bill['amount']} | "
            f"Status: {bill['payment_status']} | "
            f"Date: {bill['billing_date']}\n"
        )

    if not billing_text:
        billing_text = "No billing records found."

    medical_text = ""

    for record in medical_records:
        medical_text += (
            f"Veterinarian: {record['veterinarian']} | "
            f"Visit Date: {record['visit_date']} | "
            f"Diagnosis: {record['diagnosis']} | "
            f"Treatment: {record['treatment']} | "
            f"Medicines: {record['medicines']}\n"
        )

    if not medical_text:
        medical_text = "No medical records found." 

    pdf_buffer = BytesIO()

    doc = SimpleDocTemplate(
        pdf_buffer,
        pagesize=A4,
        rightMargin=30,
        leftMargin=30,
        topMargin=30,
        bottomMargin=30
    )

    styles = getSampleStyleSheet()

    title_style = styles["Title"]
    title_style.alignment = TA_CENTER
    title_style.textColor = colors.HexColor("#6b5b95")

    heading_style = styles["Heading2"]
    heading_style.textColor = colors.HexColor("#51436f")

    normal_style = styles["BodyText"]
    normal_style.fontSize = 9

    story = []

    story.append(
        Paragraph("🐾 Pet Care ERP", title_style)
    )

    story.append(
        Paragraph("Pet Report", heading_style)
    )

    story.append(Spacer(1, 15))


    # Pet Details

    pet_data = [
        ["Pet Name", str(pet["pet_name"])],
        ["Species", str(pet["species"])],
        ["Breed", str(pet["breed"])],
        ["Age", str(pet["age"])],
        ["Gender", str(pet["gender"])],
        ["Owner", str(pet["owner_name"])],
        ["Contact", str(pet["contact"])]
    ]

    pet_table = Table(
        pet_data,
        colWidths=[120, 350]
    )

    pet_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#eee9f8")),
        ("TEXTCOLOR", (0, 0), (0, -1), colors.HexColor("#51436f")),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.lightgrey),
        ("PADDING", (0, 0), (-1, -1), 8),
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold")
    ]))

    story.append(pet_table)
    story.append(Spacer(1, 20))


    # Billing Summary

    story.append(
        Paragraph("💰 Billing Summary", heading_style)
    )

    story.append(Spacer(1, 10))

    billing_data = [
        ["Invoice", "Service", "Amount", "Status", "Date"]
    ]

    for bill in billing:

        billing_data.append([
            str(bill["invoice_number"]),
            str(bill["service"]),
            "Rs. " + str(bill["amount"]),
            str(bill["payment_status"]),
            str(bill["billing_date"])
        ])

    if len(billing_data) == 1:

        billing_data.append([
            "No billing records",
            "",
            "",
            "",
            ""
        ])

    billing_table = Table(
        billing_data,
        repeatRows=1,
        colWidths=[80, 170, 80, 90, 80]
    )

    billing_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#eee9f8")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#51436f")),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.lightgrey),
        ("PADDING", (0, 0), (-1, -1), 6),
        ("FONTSIZE", (0, 0), (-1, -1), 8)
    ]))

    story.append(billing_table)
    story.append(Spacer(1, 20))


    # Medical Records

    story.append(
        Paragraph("🏥 Medical Records Summary", heading_style)
    )

    story.append(Spacer(1, 10))

    medical_data = [
        [
            "Veterinarian",
            "Visit Date",
            "Diagnosis",
            "Treatment",
            "Medicines"
        ]
    ]

    for record in medical_records:

        medical_data.append([
            str(record["veterinarian"]),
            str(record["visit_date"]),
            str(record["diagnosis"]),
            str(record["treatment"]),
            str(record["medicines"])
        ])

    if len(medical_data) == 1:

        medical_data.append([
            "No medical records",
            "",
            "",
            "",
            ""
        ])

    medical_table = Table(
        medical_data,
        repeatRows=1,
        colWidths=[90, 75, 130, 130, 115]
    )

    medical_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#eee9f8")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#51436f")),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.lightgrey),
        ("PADDING", (0, 0), (-1, -1), 6),
        ("FONTSIZE", (0, 0), (-1, -1), 7)
    ]))

    story.append(medical_table)

    doc.build(story)

    pdf_buffer.seek(0)

    return send_file(
        pdf_buffer,
        as_attachment=True,
        download_name=f"{pet_name}_pet_report.pdf",
        mimetype="application/pdf"
    )

if __name__ == "__main__":
    app.run(debug=True)