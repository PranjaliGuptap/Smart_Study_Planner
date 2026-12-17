Smart Study Planner

Project Description

Smart Study Planner is a web-based application developed using Python, Flask, and MySQL. It helps students organize their study schedules, manage subjects, track tasks, and monitor their academic progress.

Features

- User Registration and Login
- Personal Dashboard
- Subject Management
- Study Plan Management
- Task Management
- Study Goals
- Progress Tracking
- Settings Management
- Upcoming Exams

Technologies Used

- Frontend: HTML, CSS, JavaScript
- Backend: Python, Flask
- Database: MySQL
- Tools: Visual Studio Code, MySQL

Project Structure

SmartStudyPlanner/
│
├── static\css
│   └── style.css
│
├── templates/
│   ├── dashboard.html
│   ├── goals.html
│   ├── index.html
│   ├── login.html
│   ├── register.html
│   ├── study_plan.html
│   ├── subjects.html
│   └── tasks.html
│
├── app.py
├── README.md
├── requirements.txt
├── smart_planner.sql
└── subjects_study_db.sql


Installation and Setup

1. Download or clone this repository.
2. Install the required packages:

pip install -r requirements.txt

3. Create a MySQL database named "smart_study_planner".
4. Configure your database credentials and Flask secret key in a local ".env" file.
5. Run the application:

python app.py

6. Open your browser and visit:

http://127.0.0.1:5001

Project Purpose

The main purpose of Smart Study Planner is to help students manage their study activities efficiently, maintain a proper study routine, and track their learning progress.

Developer

Developed as a B.Voc Software Development academic project.