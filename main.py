import sqlite3
import numpy as np
import pandas as pd
from pathlib import Path

folder = Path(__file__).parent

# Load student marks from CSV file
def load_marks():
    data = pd.read_csv(folder / "marks.csv")

    columns = ["student_id", "name", "semester",
               "subject", "credits", "grade_point"]

    for col in columns:
        if col not in data.columns:
            print("Missing column:", col)
            return None

    if data[columns].isnull().any().any():
        print("Some values are missing")
        return None

    if (data["credits"] <= 0).any():
        print("Credits must be greater than zero")
        return None

    if not data["grade_point"].between(0, 10).all():
        print("Grade point must be between 0 and 10")
        return None

    return data


class Student:
    def __init__(self, student_id, name, records):
        self.student_id = str(student_id)
        self.name = name
        self.records = records

    # Calculate credit-weighted average
    def calculate_average(self, records):
        return np.average(records["grade_point"],
                          weights=records["credits"])

    # Calculate SGPA of each semester
    def calculate_sgpa(self):
        result = {}

        for sem in self.records["semester"].unique():
            sem_records = self.records[
                self.records["semester"] == sem
            ]

            result[sem] = self.calculate_average(sem_records)

        return result

    # Calculate CGPA
    def calculate_cgpa(self):
        return self.calculate_average(self.records)


class ResultAnalyzer:
    def __init__(self, data):
        self.students = {}

        for student_id, records in data.groupby("student_id"):
            name = records["name"].iloc[0]

            student = Student(student_id, name, records)
            self.students[str(student_id)] = student

    # Display student ranking
    def show_ranking(self):
        students = sorted(
            self.students.values(),
            key=lambda s: s.calculate_cgpa(),
            reverse=True
        )

        for i, student in enumerate(students, start=1):
            print(
                i, student.name,
                "-", round(student.calculate_cgpa(), 2)
            )

    # Save results in database
    def save_results(self):
        con = sqlite3.connect(folder / "results.db")
        cur = con.cursor()

        cur.execute("""
            CREATE TABLE IF NOT EXISTS results (
                student_id TEXT PRIMARY KEY,
                name TEXT,
                cgpa REAL
            )
        """)

        cur.execute("DELETE FROM results")

        for student in self.students.values():
            cur.execute(
                "INSERT INTO results VALUES (?, ?, ?)",
                (
                    student.student_id,
                    student.name,
                    float(round(student.calculate_cgpa(), 2))
                )
            )

        con.commit()
        con.close()


def main():
    data = load_marks()

    if data is None:
        return

    analyzer = ResultAnalyzer(data)
    analyzer.save_results()

    while True:
        print("\n1. Student Report")
        print("2. Student Ranking")
        print("3. Exit")

        choice = input("Enter your choice: ")

        if choice == "1":
            sid = input("Enter Student ID: ")
            student = analyzer.students.get(sid)

            if student is None:
                print("Student not found")
            else:
                print("\nName:", student.name)

                sgpa = student.calculate_sgpa()

                for sem, score in sgpa.items():
                    print("Semester", sem, "SGPA:", round(score, 2))

                print("CGPA:", round(student.calculate_cgpa(), 2))

        elif choice == "2":
            analyzer.show_ranking()

        elif choice == "3":
            print("Program closed")
            break

        else:
            print("Invalid choice. Try again.")


if __name__ == "__main__":
    main()
