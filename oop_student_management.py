"""Student Academic Management System - OOP Edition
Run from VS Code with: python oop_student_management.py
Records are stored in CSV; report cards are saved as text files.
"""
from abc import ABC, abstractmethod
import csv
from pathlib import Path
import re

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "student_data_oop"
REPORT_DIR = BASE_DIR / "academic_reports"
CSV_FILE = DATA_DIR / "students.csv"


class Person(ABC):
    """Abstract base class for people managed by the application."""
    def __init__(self, name):
        self.name = name

    @abstractmethod
    def display_identity(self):
        """Return a displayable identity string."""
        raise NotImplementedError


class Subject:
    """A subject and the student's mark for it."""
    def __init__(self, name, mark):
        name = name.strip()
        if not name:
            raise ValueError("Subject name cannot be empty.")
        mark = float(mark)
        if not 0 <= mark <= 100:
            raise ValueError("Marks must be between 0 and 100.")
        self.name = name
        self.mark = mark


class Attendance:
    """Encapsulates total and attended class counts."""
    def __init__(self, attended=0, total=0):
        self.update(attended, total)

    def update(self, attended, total):
        attended, total = int(attended), int(total)
        if attended < 0 or total < 0 or attended > total:
            raise ValueError("Attendance must be non-negative; attended cannot exceed total.")
        self.__attended = attended
        self.__total = total

    @property
    def attended(self):
        return self.__attended

    @property
    def total(self):
        return self.__total

    @property
    def percentage(self):
        return self.__attended / self.__total * 100 if self.__total else 0.0


class Student(Person):
    """Student model with encapsulated roll number and marks."""
    def __init__(self, roll_number, name, department, subjects=None, attendance=None):
        super().__init__(name)
        roll_number = str(roll_number).strip()
        department = str(department).strip()
        if not roll_number or not name.strip() or not department:
            raise ValueError("Roll number, name, and department are required.")
        self.__roll_number = roll_number
        self.department = department
        self.__subjects = {s.name.casefold(): s for s in (subjects or [])}
        self.attendance = attendance or Attendance()

    @property
    def roll_number(self):
        return self.__roll_number

    @property
    def subjects(self):
        return dict(self.__subjects)

    def set_name(self, name):
        name = name.strip()
        if not name:
            raise ValueError("Name cannot be empty.")
        self.name = name

    def set_department(self, department):
        department = department.strip()
        if not department:
            raise ValueError("Department cannot be empty.")
        self.department = department

    def add_or_update_subject(self, subject_name, mark):
        subject = Subject(subject_name, mark)
        self.__subjects[subject.name.casefold()] = subject

    def calculate_average(self):
        marks = [subject.mark for subject in self.__subjects.values()]
        return sum(marks) / len(marks) if marks else 0.0

    def calculate_grade(self):
        average = self.calculate_average()
        if average >= 90: return "A+"
        if average >= 80: return "A"
        if average >= 70: return "B"
        if average >= 60: return "C"
        if average >= 50: return "D"
        if average >= 35: return "E"
        return "F"

    def display_identity(self):
        return f"Student: {self.name} (Roll: {self.roll_number})"


class Report(ABC):
    """Abstract interface for report generation."""
    @abstractmethod
    def generate(self, student):
        raise NotImplementedError


class AcademicReport(Report):
    """Concrete academic report; implements the Report interface."""
    def generate(self, student):
        subjects = sorted(student.subjects.values(), key=lambda item: item.name.casefold())
        lines = [
            "STUDENT ACADEMIC REPORT", "=" * 32,
            student.display_identity(), f"Department: {student.department}", "", "SUBJECT MARKS", "-" * 32,
        ]
        lines.extend(f"{subject.name}: {subject.mark:g}/100" for subject in subjects)
        marks = [subject.mark for subject in subjects]
        best = max(subjects, key=lambda item: item.mark).name if subjects else "N/A"
        lowest = min(subjects, key=lambda item: item.mark).name if subjects else "N/A"
        lines.extend([
            "", f"Average: {student.calculate_average():.2f}%",
            f"Grade: {student.calculate_grade()}", f"Highest subject: {best}",
            f"Lowest subject: {lowest}",
            f"Attendance: {student.attendance.attended}/{student.attendance.total} "
            f"({student.attendance.percentage:.2f}%)",
        ])
        return "\n".join(lines)


class AcademicSystem:
    """Application controller for student operations and CSV persistence."""
    def __init__(self, csv_path=CSV_FILE):
        self.csv_path = Path(csv_path)
        self.students = {}
        self.report_generator = AcademicReport()
        self.load_records()

    def add_student(self, student):
        key = student.roll_number.casefold()
        if key in self.students:
            raise ValueError("A student with that roll number already exists.")
        self.students[key] = student
        self.save_records()

    def search_student(self, roll_number):
        student = self.students.get(str(roll_number).strip().casefold())
        if student is None:
            raise KeyError("Student record not found.")
        return student

    def update_student(self, roll_number, name=None, department=None):
        student = self.search_student(roll_number)
        if name is not None:
            student.set_name(name)
        if department is not None:
            student.set_department(department)
        self.save_records()
        return student

    def delete_student(self, roll_number):
        key = str(roll_number).strip().casefold()
        if key not in self.students:
            raise KeyError("Student record not found.")
        del self.students[key]
        self.save_records()

    def record_marks(self, roll_number, subject_name, mark):
        student = self.search_student(roll_number)
        student.add_or_update_subject(subject_name, mark)
        self.save_records()
        return student

    def record_attendance(self, roll_number, attended, total):
        student = self.search_student(roll_number)
        student.attendance.update(attended, total)
        self.save_records()
        return student

    def save_records(self):
        self.csv_path.parent.mkdir(parents=True, exist_ok=True)
        fields = ["roll_number", "name", "department", "subjects", "attended", "total"]
        temp_path = self.csv_path.with_suffix(".tmp")
        try:
            with temp_path.open("w", newline="", encoding="utf-8") as file:
                writer = csv.DictWriter(file, fieldnames=fields)
                writer.writeheader()
                for student in self.students.values():
                    subjects = {s.name: s.mark for s in student.subjects.values()}
                    writer.writerow({
                        "roll_number": student.roll_number,
                        "name": student.name,
                        "department": student.department,
                        "subjects": repr(subjects),
                        "attended": student.attendance.attended,
                        "total": student.attendance.total,
                    })
            temp_path.replace(self.csv_path)
        except OSError as error:
            print(f"File error while saving records: {error}")

    def load_records(self):
        if not self.csv_path.exists():
            return
        try:
            with self.csv_path.open("r", newline="", encoding="utf-8") as file:
                for row in csv.DictReader(file):
                    try:
                        # Parse the dictionary with safe literal parsing, not eval.
                        import ast
                        raw_subjects = ast.literal_eval(row.get("subjects", "{}"))
                        subjects = [Subject(name, mark) for name, mark in raw_subjects.items()]
                        attendance = Attendance(row.get("attended", 0), row.get("total", 0))
                        student = Student(row["roll_number"], row["name"], row["department"],
                                          subjects, attendance)
                        self.students[student.roll_number.casefold()] = student
                    except (KeyError, TypeError, ValueError, SyntaxError) as error:
                        print(f"Skipped an invalid student row: {error}")
        except (OSError, csv.Error) as error:
            print(f"File error while loading records: {error}")

    def generate_report(self, roll_number, save_text=True):
        student = self.search_student(roll_number)
        report_text = self.report_generator.generate(student)
        print("\n" + report_text)
        if save_text:
            REPORT_DIR.mkdir(parents=True, exist_ok=True)
            safe_roll = re.sub(r"[^A-Za-z0-9_-]", "_", student.roll_number)
            path = REPORT_DIR / f"report_{safe_roll}.txt"
            try:
                path.write_text(report_text, encoding="utf-8")
                print(f"Report saved to: {path}")
            except OSError as error:
                print(f"Could not save report: {error}")
        return report_text

    def list_students(self):
        if not self.students:
            print("No student records available.")
            return
        print(f"\n{'Roll Number':<18}{'Name':<26}{'Department':<20}{'Average':<12}{'Grade':<8}")
        print("-" * 84)
        for student in sorted(self.students.values(), key=lambda item: item.name.casefold()):
            print(f"{student.roll_number:<18}{student.name:<26}{student.department:<20}"
                  f"{student.calculate_average():>8.2f}%{'':<3}{student.calculate_grade():<8}")


def read_valid_mark():
    while True:
        try:
            value = float(input("Marks (0-100): ").strip())
            if 0 <= value <= 100:
                return value
            print("Marks must be between 0 and 100.")
        except ValueError:
            print("Enter marks as a number.")


def read_attendance_counts():
    while True:
        try:
            total = int(input("Total class days: ").strip())
            attended = int(input("Days attended: ").strip())
            if 0 <= attended <= total:
                return attended, total
            print("Use non-negative numbers; attended cannot exceed total.")
        except ValueError:
            print("Attendance counts must be whole numbers.")


def add_student_flow(system):
    roll = input("Roll number: ").strip()
    name = input("Student name: ").strip()
    department = input("Department: ").strip()
    if not all((roll, name, department)):
        print("Roll number, name, and department are required.")
        return
    student = Student(roll, name, department)
    try:
        system.add_student(student)
        print("Student added successfully.")
    except ValueError as error:
        print(error)


def menu():
    system = AcademicSystem()
    print(f"Loaded {len(system.students)} student record(s).")
    while True:
        print("\n===== STUDENT ACADEMIC MANAGEMENT SYSTEM (OOP) =====")
        print("1. Add student          2. Search student")
        print("3. Update student       4. Delete student")
        print("5. Enter/update marks   6. Record attendance")
        print("7. Generate report      8. List students")
        print("9. Save records         0. Exit")
        choice = input("Choice: ").strip()
        try:
            if choice == "1":
                add_student_flow(system)
            elif choice == "2":
                student = system.search_student(input("Roll number: "))
                print(student.display_identity(), "| Department:", student.department)
            elif choice == "3":
                roll = input("Roll number: ")
                name = input("New name (blank to keep): ").strip()
                dept = input("New department (blank to keep): ").strip()
                system.update_student(roll, name or None, dept or None)
                print("Student updated.")
            elif choice == "4":
                roll = input("Roll number to delete: ")
                if input("Confirm deletion? (y/n): ").strip().lower() == "y":
                    system.delete_student(roll)
                    print("Student deleted.")
                else:
                    print("Deletion cancelled.")
            elif choice == "5":
                roll = input("Roll number: ")
                subject = input("Subject: ").strip()
                mark = read_valid_mark()
                system.record_marks(roll, subject, mark)
                print("Marks saved.")
            elif choice == "6":
                roll = input("Roll number: ")
                attended, total = read_attendance_counts()
                system.record_attendance(roll, attended, total)
                print("Attendance saved.")
            elif choice == "7":
                system.generate_report(input("Roll number: "))
            elif choice == "8":
                system.list_students()
            elif choice == "9":
                system.save_records()
                print("Records saved.")
            elif choice == "0":
                system.save_records()
                print("Goodbye. Records saved.")
                break
            else:
                print("Invalid menu choice.")
        except KeyError as error:
            print(error.args[0])
        except (ValueError, OSError) as error:
            print(f"Could not complete operation: {error}")


if __name__ == "__main__":
    menu()
