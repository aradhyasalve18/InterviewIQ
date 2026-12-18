"""Creates sample_data/sample_resume.pdf (a realistic fictional resume) for demos and tests."""
import sys
from pathlib import Path

try:
    import pymupdf as fitz
except ImportError:
    import fitz

LINES = """Aarav Mehta
aarav.mehta@example.com | +91 98765 43210 | github.com/aaravmehta | linkedin.com/in/aaravmehta

EDUCATION
B.Tech in Computer Engineering | Fr. Conceicao Rodrigues College of Engineering | 2024 - 2028

EXPERIENCE
Web Development Intern | ABC Technologies | Jun 2025 - Aug 2025
• Built the frontend of an expense management application using React and Tailwind CSS.
• Developed a dashboard and reusable components with hooks, and integrated REST APIs built with Node.js and Express.js.
• Worked with a mentor and used Git and GitHub for code reviews.

PROJECTS
Expense Tracker | React, Node.js, Express.js, MongoDB
• Full-stack application to record and visualise expenses with JWT based authentication.
• Designed MongoDB schemas using Mongoose and deployed the frontend on Vercel.
Library Management System | Java, MySQL
• Desktop application using OOP principles and JDBC to manage books and members.

TECHNICAL SKILLS
Languages: Java, Python, C++, JavaScript, SQL, HTML, CSS
Frameworks: React, Node.js, Express.js, Tailwind CSS
Databases: MongoDB, MySQL
Tools: Git, GitHub, Docker, Postman
Core: OOP, DBMS, Data Structures, Operating Systems

CERTIFICATIONS
AWS Cloud Practitioner Essentials - Amazon Web Services
Python for Data Science - NPTEL
""".splitlines()


def main(out: Path):
    doc = fitz.open()
    page = doc.new_page()
    y = 50
    for i, line in enumerate(LINES):
        if y > 780:
            page = doc.new_page(); y = 50
        big = i == 0
        page.insert_text((50, y), line, fontsize=16 if big else 10, fontname="helv")
        y += 22 if big else 14
    out.parent.mkdir(parents=True, exist_ok=True)
    doc.save(out)
    print("wrote", out)


if __name__ == "__main__":
    main(Path(__file__).resolve().parents[1] / "sample_data" / "sample_resume.pdf")
