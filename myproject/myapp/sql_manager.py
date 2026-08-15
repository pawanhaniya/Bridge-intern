"""
BRIDGE - Pure SQL Operations & Query Execution Manager
Provides direct, parameterized SQL query execution, analytics, and connection health diagnostics.
"""

import time
from django.db import connection


def execute_sql_query(query, params=None, fetch_all=True, is_write=False):
    """
    Executes a raw parameterized SQL query securely.
    Returns list of dicts for SELECT queries or affected row count for write queries.
    """
    params = params or []
    with connection.cursor() as cursor:
        cursor.execute(query, params)
        if is_write:
            return cursor.rowcount
        
        if fetch_all:
            columns = [col[0] for col in cursor.description] if cursor.description else []
            rows = cursor.fetchall()
            return [dict(zip(columns, row)) for row in rows]
        else:
            if not cursor.description:
                return None
            columns = [col[0] for col in cursor.description]
            row = cursor.fetchone()
            return dict(zip(columns, row)) if row else None


def check_sql_health():
    """
    Performs a comprehensive SQL database health check and diagnostics.
    Returns connection vendor, latency, table counts, and schema status.
    """
    start_time = time.time()
    vendor = connection.vendor  # e.g., 'sqlite', 'mysql', 'postgresql'
    
    with connection.cursor() as cursor:
        # 1. Measure ping latency
        cursor.execute("SELECT 1")
        cursor.fetchone()
        latency_ms = round((time.time() - start_time) * 1000, 2)
        
        # 2. Get list of tables
        table_names = connection.introspection.table_names(cursor)
        
        # 3. Get row counts for core tables
        stats = {}
        for table in ['myapp_student', 'myapp_company', 'myapp_internship', 'myapp_application']:
            if table in table_names:
                cursor.execute(f"SELECT COUNT(*) FROM {table}")
                stats[table] = cursor.fetchone()[0]
            else:
                stats[table] = 0

    return {
        'status': 'HEALTHY',
        'vendor': vendor,
        'latency_ms': latency_ms,
        'total_tables': len(table_names),
        'table_stats': stats,
        'database_name': connection.settings_dict.get('NAME')
    }


def get_portal_metrics_sql():
    """
    Calculates platform KPI metrics using raw SQL aggregation.
    """
    sql = """
    SELECT 
        (SELECT COUNT(*) FROM myapp_student) as total_students,
        (SELECT COUNT(*) FROM myapp_company) as total_companies,
        (SELECT COUNT(*) FROM myapp_internship WHERE status = 'Open') as active_internships,
        (SELECT COUNT(*) FROM myapp_application) as total_applications
    """
    res = execute_sql_query(sql, fetch_all=False)
    return res or {
        'total_students': 0,
        'total_companies': 0,
        'active_internships': 0,
        'total_applications': 0
    }


def search_internships_sql(search_term='', domain='All'):
    """
    Performs full-text SQL search and filtering across internships.
    """
    conditions = ["i.status = 'Open'"]
    params = []

    if domain and domain != 'All':
        conditions.append("i.domain = %s")
        params.append(domain)

    if search_term:
        term = f"%{search_term.strip()}%"
        conditions.append("(i.title LIKE %s OR i.skills LIKE %s OR i.company_name_override LIKE %s OR c.name LIKE %s)")
        params.extend([term, term, term, term])

    where_clause = " AND ".join(conditions)

    sql = f"""
    SELECT 
        i.id,
        i.title,
        i.domain,
        i.skills,
        i.courses,
        i.duration,
        i.stipend,
        i.location,
        i.seats,
        i.apply_link,
        i.end_date,
        i.status,
        COALESCE(c.name, i.company_name_override, 'Partner Company') as company_name,
        COALESCE(c.logo, '') as company_logo
    FROM myapp_internship i
    LEFT JOIN myapp_company c ON i.company_id = c.id
    WHERE {where_clause}
    ORDER BY i.created_at DESC
    """
    return execute_sql_query(sql, params=params, fetch_all=True)


def get_company_applicants_sql(company_id):
    """
    Fetches student applicants for a specific company using SQL JOIN.
    """
    sql = """
    SELECT 
        a.id as application_id,
        a.status as application_status,
        a.applied_at,
        s.id as student_id,
        s.name as student_name,
        s.email as student_email,
        s.phone as student_phone,
        s.college as student_college,
        s.branch as student_branch,
        s.year as student_year,
        s.photo as student_photo,
        s.resume as student_resume,
        s.skills as student_skills,
        i.id as internship_id,
        i.title as internship_title
    FROM myapp_application a
    INNER JOIN myapp_student s ON a.student_id = s.id
    INNER JOIN myapp_internship i ON a.internship_id = i.id
    WHERE i.company_id = %s
    ORDER BY a.applied_at DESC
    """
    return execute_sql_query(sql, params=[company_id], fetch_all=True)
