from flask import Flask, render_template, request, redirect, url_for, flash , abort
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import or_,select
from sqlalchemy.exc import IntegrityError
from datetime import datetime,timezone


app = Flask(__name__)
app.config["SECRET_KEY"] = "your_secret_key"
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///studentsdatabase.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)

# Student model

class Student(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    course = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(20), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.now(timezone.utc), nullable=False)
    
    
    
# Validation and normalization from data
def get_student_data():
    name = request.form.get("name","").strip()
    email = request.form.get("email","").strip()
    course = request.form.get("course","").strip()
    phone = request.form.get("phone","").strip()
    
    if not all([name , email , course , phone]):
        flash("All fields are required.", "error")
        return None
    if len(name)>100 or len(email)>100 or len(course)>100 or len(phone)>20 :
        flash("Field lengths exceeded.", "error")
        return None
    if "@" not in email or "." not in email:
        flash("Invalid email format.", "error")
        return None
    
    return {
        "name":name,
        "email":email,
        "course":course,
        "phone":phone   
    },None
    

# List sesrch and pagination

@app.route("/",methods=["GET"])
def index():
    return redirect(url_for("list_students"))

@app.route("/students", methods=["GET"])
def list_students():
    q = request.args.get("q", "").strip()
    page = request.args.get("page", 1, type=int)
    per_page = 10
    if page is None or page < 1:
        page = 1
    stmt = select(Student)
    if q:
        pattern = f"%{q}%"
        stmt = stmt.where(or_(Student.name.ilike(pattern),
                              Student.email.ilike(pattern), 
                              Student.course.ilike(pattern), 
                              Student.phone.ilike(pattern)))
    
    stmt = stmt.order_by(Student.id.desc())
    pagination = db.paginate(stmt, page=page, per_page=per_page, error_out=False)
    
    return render_template("students.html", students=pagination.items, pagination=pagination, q=q)



# Create student

@app.route("/students/add", methods=["GET", "POST"])
def add_student():
    if request.method == "POST":
        data, error = get_student_data()
        if error:
            flash(error,"danger")
            return render_template("student_form.html", student=None)
        student = Student(**data)
        db.session.add(student)
        try:    
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            flash("Email already exists.", "danger")
            return render_template("student_form.html", student=None)   
        flash("Student added successfully.", "success")
        return redirect(url_for("list_students"))
    return render_template("student_form.html", student=None)

# update Student

@app.route("/students/<int:student_id>/edit", methods=["GET", "POST"])
def edit_student(student_id):
    student = db.get_or_404(Student, student_id)
    if request.method == "POST":
        data,error = get_student_data()
        if error:
            flash(error,"danger")
            return render_template("student_form.html", student=student)
        for key,value in data.items():
            setattr(student,key,value)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            flash("This email is already exist","danger")
            return render_template("student_form.html", student=student)
        flash("student updated sucessfully","sucess")
        return redirect(url_for("list_students"))
    return render_template("student_form.html", student=student)

# delete student

@app.route("/students/<int:student_id>/delete",methods =["POST"])
def delete_student(student_id):
    student = db.get_or_404(Student, student_id)
    db.session.delete(student)
    db.session.commit()
    flash("Student deleted sucessfully","sucess")
    return redirect(url_for("list_students"))

with app.app_context():
    db.create_all()
    
if __name__ == "__main__":
    app.run(debug=True)