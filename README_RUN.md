# Running the Bridge project

1. Create and activate a virtual environment:
   python -m venv env
   # Windows: env\Scripts\activate
   # macOS/Linux: source env/bin/activate

2. Install dependencies:
   pip install -r myproject/requirements.txt

3. Apply migrations:
   cd myproject
   python manage.py migrate

4. (Optional) Create an admin user:
   python manage.py createsuperuser

5. Run the dev server:
   python manage.py runserver

6. Open http://127.0.0.1:8000/ in your browser.

Verified routes (all return HTTP 200): /, /home, /company_portal,
/post_internship, /student_login, /student_register, /about,
/student_deshboard, /company_dashboard.

Note: myapp/models.py is currently empty, so registration/dashboard pages
are UI-only -- no data is persisted to the database yet.
