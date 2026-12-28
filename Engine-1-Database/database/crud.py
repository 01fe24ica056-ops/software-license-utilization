"""CRUD and query operations for Engine 1 (MySQL)."""

from datetime import date, datetime
import pymysql

from database.connection import (
    DatabaseConstraintError,
    DatabaseError,
    get_connection,
    is_constraint_error,
)


def _format_date(value):
    """Convert MySQL date/datetime values to ISO YYYY-MM-DD strings when present."""
    if value is None:
        return None
    if isinstance(value, (date, datetime)):
        return value.strftime("%Y-%m-%d")
    return str(value)


# ==========================================
# SOFTWARE PRODUCT & METADATA CRUD
# ==========================================

def count_software():
    """Return total count of software products."""
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT COUNT(*) FROM software_product")
            return cursor.fetchone()[0]
    except pymysql.MySQLError as exc:
        raise DatabaseError(f"Failed to count software products: {exc}") from exc
    finally:
        connection.close()


def get_all_software():
    """Return all software products joined with optional metadata."""
    connection = get_connection(dict_cursor=True)
    try:
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT
                    p.product_id AS id,
                    p.product_name AS name,
                    p.vendor,
                    COALESCE(p.version, '') AS version,
                    COALESCE(p.category, '') AS category,
                    COALESCE(m.description, '') AS description
                FROM software_product p
                LEFT JOIN software_metadata m
                    ON p.product_id = m.product_id
                ORDER BY p.product_id DESC
            """)
            return cursor.fetchall()
    except pymysql.MySQLError as exc:
        raise DatabaseError(f"Failed to fetch software products: {exc}") from exc
    finally:
        connection.close()


def get_software_by_id(product_id):
    """Return a single software product by ID, or None if not found."""
    connection = get_connection(dict_cursor=True)
    try:
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT
                    p.product_id AS id,
                    p.product_name AS name,
                    p.vendor,
                    COALESCE(p.version, '') AS version,
                    COALESCE(p.category, '') AS category,
                    COALESCE(m.description, '') AS description
                FROM software_product p
                LEFT JOIN software_metadata m
                    ON p.product_id = m.product_id
                WHERE p.product_id = %s
            """, (product_id,))
            return cursor.fetchone()
    except pymysql.MySQLError as exc:
        raise DatabaseError(f"Failed to fetch software product {product_id}: {exc}") from exc
    finally:
        connection.close()


def create_software(name, vendor, version="", category="", description=""):
    """Insert a new software product and its metadata description."""
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute("""
                INSERT INTO software_product (product_name, vendor, version, category)
                VALUES (%s, %s, %s, %s)
            """, (name, vendor, version, category))
            product_id = cursor.lastrowid

            cursor.execute("""
                INSERT INTO software_metadata (product_id, description)
                VALUES (%s, %s)
            """, (product_id, description))
        connection.commit()
        return product_id
    except pymysql.MySQLError as exc:
        connection.rollback()
        if is_constraint_error(exc):
            raise DatabaseConstraintError(f"Invalid software data: {exc}") from exc
        raise DatabaseError(f"Failed to create software product: {exc}") from exc
    finally:
        connection.close()


def update_software(product_id, name, vendor, version="", category="", description=""):
    """Update an existing software product and upsert its description."""
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute("""
                UPDATE software_product
                SET product_name = %s,
                    vendor = %s,
                    version = %s,
                    category = %s
                WHERE product_id = %s
            """, (name, vendor, version, category, product_id))

            cursor.execute("""
                INSERT INTO software_metadata (product_id, description)
                VALUES (%s, %s)
                ON DUPLICATE KEY UPDATE description = VALUES(description)
            """, (product_id, description))
        connection.commit()
    except pymysql.MySQLError as exc:
        connection.rollback()
        if is_constraint_error(exc):
            raise DatabaseConstraintError(f"Invalid software update: {exc}") from exc
        raise DatabaseError(f"Failed to update software product {product_id}: {exc}") from exc
    finally:
        connection.close()


def delete_software(product_id):
    """Delete a software product if not linked to any licenses."""
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT product_id FROM software_product WHERE product_id = %s",
                (product_id,),
            )
            if not cursor.fetchone():
                return False

            cursor.execute(
                "SELECT license_id FROM license WHERE product_id = %s LIMIT 1",
                (product_id,),
            )
            if cursor.fetchone():
                raise DatabaseConstraintError(
                    "Cannot delete software linked to existing licenses."
                )

            cursor.execute(
                "DELETE FROM software_metadata WHERE product_id = %s",
                (product_id,),
            )
            cursor.execute(
                "DELETE FROM software_product WHERE product_id = %s",
                (product_id,),
            )
        connection.commit()
        return True
    except DatabaseConstraintError:
        connection.rollback()
        raise
    except pymysql.MySQLError as exc:
        connection.rollback()
        raise DatabaseError(f"Failed to delete software product {product_id}: {exc}") from exc
    finally:
        connection.close()


# ==========================================
# DEPARTMENT & EMPLOYEE CRUD
# ==========================================

def get_all_departments():
    """Return all departments ordered by name."""
    connection = get_connection(dict_cursor=True)
    try:
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT department_id, department_name
                FROM department
                ORDER BY department_name
            """)
            return cursor.fetchall()
    except pymysql.MySQLError as exc:
        raise DatabaseError(f"Failed to fetch departments: {exc}") from exc
    finally:
        connection.close()


def get_department_by_id(department_id):
    """Return a department row by ID, or None."""
    connection = get_connection(dict_cursor=True)
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT department_id, department_name FROM department WHERE department_id = %s",
                (department_id,),
            )
            return cursor.fetchone()
    except pymysql.MySQLError as exc:
        raise DatabaseError(f"Failed to fetch department {department_id}: {exc}") from exc
    finally:
        connection.close()


def create_department(department_name):
    """Create a new department and return its ID."""
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                "INSERT INTO department (department_name) VALUES (%s)",
                (department_name,),
            )
            dept_id = cursor.lastrowid
        connection.commit()
        return dept_id
    except pymysql.MySQLError as exc:
        connection.rollback()
        if is_constraint_error(exc):
            raise DatabaseConstraintError("Department name already exists.") from exc
        raise DatabaseError(f"Failed to create department: {exc}") from exc
    finally:
        connection.close()


def get_department_report(department_id=None):
    """Return department-wise assignment and active allocation totals."""
    connection = get_connection(dict_cursor=True)
    try:
        with connection.cursor() as cursor:
            where_clause = ""
            params = []
            if department_id is not None:
                where_clause = "WHERE d.department_id = %s"
                params.append(department_id)

            cursor.execute(f"""
                SELECT
                    d.department_id,
                    d.department_name,
                    COUNT(DISTINCT a.assignment_id) AS total_assignments,
                    COALESCE(SUM(
                        CASE
                            WHEN a.status = 'Active' THEN a.quantity
                            ELSE 0
                        END
                    ), 0) AS allocated_qty
                FROM department d
                LEFT JOIN employee e
                    ON e.department_id = d.department_id
                LEFT JOIN license_assignment a
                    ON a.department_id = d.department_id
                    OR a.employee_id = e.employee_id
                {where_clause}
                GROUP BY d.department_id, d.department_name
                ORDER BY d.department_name
            """, tuple(params))
            rows = cursor.fetchall()
            for row in rows:
                row["allocated_qty"] = int(row["allocated_qty"] or 0)
            return rows
    except pymysql.MySQLError as exc:
        raise DatabaseError(f"Failed to fetch department report: {exc}") from exc
    finally:
        connection.close()


def get_all_employees():
    """Return all employees with their department name."""
    connection = get_connection(dict_cursor=True)
    try:
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT
                    e.employee_id,
                    e.employee_name,
                    COALESCE(e.email, '') AS email,
                    e.department_id,
                    COALESCE(d.department_name, 'Unassigned') AS department_name
                FROM employee e
                LEFT JOIN department d
                    ON e.department_id = d.department_id
                ORDER BY e.employee_name
            """)
            return cursor.fetchall()
    except pymysql.MySQLError as exc:
        raise DatabaseError(f"Failed to fetch employees: {exc}") from exc
    finally:
        connection.close()


def create_employee(employee_name, email, department_id):
    """Create a new employee record."""
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute("""
                INSERT INTO employee (employee_name, email, department_id)
                VALUES (%s, %s, %s)
            """, (employee_name, email or None, department_id))
            emp_id = cursor.lastrowid
        connection.commit()
        return emp_id
    except pymysql.MySQLError as exc:
        connection.rollback()
        if is_constraint_error(exc):
            raise DatabaseConstraintError(
                "Employee could not be added. Check duplicate email or valid department."
            ) from exc
        raise DatabaseError(f"Failed to create employee: {exc}") from exc
    finally:
        connection.close()


# ==========================================
# LICENSE & METADATA CRUD
# ==========================================

def get_all_licenses():
    """Return all licenses with product details, active allocations, and metadata."""
    connection = get_connection(dict_cursor=True)
    try:
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT
                    l.license_id,
                    l.license_id AS id,
                    l.product_id,
                    sp.product_name,
                    sp.product_name AS software_name,
                    sp.vendor,
                    l.purchased_qty,
                    l.purchased_qty AS purchased,
                    COALESCE(SUM(
                        CASE
                            WHEN la.status = 'Active' THEN la.quantity
                            ELSE 0
                        END
                    ), 0) AS assigned_qty,
                    l.purchase_date,
                    l.expiry_date,
                    l.cost,
                    COALESCE(lm.license_type, 'Multi User') AS license_type,
                    COALESCE(lm.license_reference, '') AS license_reference,
                    COALESCE(lm.status, 'Active') AS status,
                    COALESCE(lm.status, 'Active') AS metadata_status
                FROM license l
                JOIN software_product sp
                    ON sp.product_id = l.product_id
                LEFT JOIN license_assignment la
                    ON la.license_id = l.license_id
                LEFT JOIN license_metadata lm
                    ON lm.license_id = l.license_id
                GROUP BY
                    l.license_id, l.product_id, sp.product_name, sp.vendor,
                    l.purchased_qty, l.purchase_date, l.expiry_date, l.cost,
                    lm.license_type, lm.license_reference, lm.status
                ORDER BY l.license_id DESC
            """)
            rows = cursor.fetchall()
            for row in rows:
                purchased = int(row["purchased_qty"] or 0)
                assigned = int(row["assigned_qty"] or 0)
                row["assigned"] = assigned
                row["assigned_qty"] = assigned
                row["available_qty"] = purchased - assigned
                row["cost"] = float(row["cost"] or 0)
                row["purchase_date"] = _format_date(row["purchase_date"])
                row["expiry_date"] = _format_date(row["expiry_date"])
            return rows
    except pymysql.MySQLError as exc:
        raise DatabaseError(f"Failed to fetch licenses: {exc}") from exc
    finally:
        connection.close()


def get_license_by_id(license_id):
    """Return a single license record with metadata and active allocation count."""
    connection = get_connection(dict_cursor=True)
    try:
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT
                    l.license_id,
                    l.license_id AS id,
                    l.product_id,
                    sp.product_name,
                    sp.product_name AS software_name,
                    sp.vendor,
                    l.purchased_qty,
                    l.purchased_qty AS purchased,
                    COALESCE(SUM(
                        CASE
                            WHEN la.status = 'Active' THEN la.quantity
                            ELSE 0
                        END
                    ), 0) AS assigned_qty,
                    l.purchase_date,
                    l.expiry_date,
                    l.cost,
                    COALESCE(lm.license_type, 'Multi User') AS license_type,
                    COALESCE(lm.license_reference, '') AS license_reference,
                    COALESCE(lm.status, 'Active') AS status
                FROM license l
                JOIN software_product sp
                    ON sp.product_id = l.product_id
                LEFT JOIN license_assignment la
                    ON la.license_id = l.license_id
                LEFT JOIN license_metadata lm
                    ON lm.license_id = l.license_id
                WHERE l.license_id = %s
                GROUP BY
                    l.license_id, l.product_id, sp.product_name, sp.vendor,
                    l.purchased_qty, l.purchase_date, l.expiry_date, l.cost,
                    lm.license_type, lm.license_reference, lm.status
            """, (license_id,))
            row = cursor.fetchone()
            if row:
                purchased = int(row["purchased_qty"] or 0)
                assigned = int(row["assigned_qty"] or 0)
                row["assigned"] = assigned
                row["assigned_qty"] = assigned
                row["available_qty"] = purchased - assigned
                row["cost"] = float(row["cost"] or 0)
                row["purchase_date"] = _format_date(row["purchase_date"])
                row["expiry_date"] = _format_date(row["expiry_date"])
            return row
    except pymysql.MySQLError as exc:
        raise DatabaseError(f"Failed to fetch license {license_id}: {exc}") from exc
    finally:
        connection.close()


def create_license(
    product_id,
    purchased_qty,
    purchase_date,
    expiry_date=None,
    cost=0.0,
    license_type="Multi User",
    license_reference="",
    status="Active",
):
    """Insert a new license and its metadata record."""
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute("""
                INSERT INTO license
                    (product_id, purchased_qty, purchase_date, expiry_date, cost)
                VALUES (%s, %s, %s, %s, %s)
            """, (product_id, purchased_qty, purchase_date, expiry_date or None, cost))
            license_id = cursor.lastrowid

            cursor.execute("""
                INSERT INTO license_metadata
                    (license_id, license_type, license_reference, status)
                VALUES (%s, %s, %s, %s)
            """, (license_id, license_type, license_reference, status))
        connection.commit()
        return license_id
    except pymysql.MySQLError as exc:
        connection.rollback()
        if is_constraint_error(exc):
            raise DatabaseConstraintError(
                "License data violates database constraints (check quantity, cost, or expiry >= purchase date)."
            ) from exc
        raise DatabaseError(f"Failed to create license: {exc}") from exc
    finally:
        connection.close()


def update_license(
    license_id,
    product_id,
    purchased_qty,
    purchase_date,
    expiry_date=None,
    cost=0.0,
    license_type="Multi User",
    license_reference="",
    status="Active",
):
    """Update a license and upsert its metadata."""
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute("""
                UPDATE license
                SET product_id = %s,
                    purchased_qty = %s,
                    purchase_date = %s,
                    expiry_date = %s,
                    cost = %s
                WHERE license_id = %s
            """, (product_id, purchased_qty, purchase_date, expiry_date or None, cost, license_id))

            cursor.execute("""
                INSERT INTO license_metadata
                    (license_id, license_type, license_reference, status)
                VALUES (%s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE
                    license_type = VALUES(license_type),
                    license_reference = VALUES(license_reference),
                    status = VALUES(status)
            """, (license_id, license_type, license_reference, status))
        connection.commit()
    except pymysql.MySQLError as exc:
        connection.rollback()
        if is_constraint_error(exc):
            msg = exc.args[1] if len(exc.args) > 1 else str(exc)
            raise DatabaseConstraintError(msg) from exc
        raise DatabaseError(f"Failed to update license {license_id}: {exc}") from exc
    finally:
        connection.close()


def delete_license(license_id):
    """Delete a license if it has no active assignments."""
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT license_id FROM license WHERE license_id = %s",
                (license_id,),
            )
            if not cursor.fetchone():
                return False

            cursor.execute("""
                SELECT assignment_id
                FROM license_assignment
                WHERE license_id = %s AND status = 'Active'
                LIMIT 1
            """, (license_id,))
            if cursor.fetchone():
                raise DatabaseConstraintError(
                    "Cannot delete license with active assignments. Release assignments first."
                )

            cursor.execute(
                "DELETE FROM license_assignment WHERE license_id = %s",
                (license_id,),
            )
            cursor.execute(
                "DELETE FROM license_metadata WHERE license_id = %s",
                (license_id,),
            )
            cursor.execute(
                "DELETE FROM license WHERE license_id = %s",
                (license_id,),
            )
        connection.commit()
        return True
    except DatabaseConstraintError:
        connection.rollback()
        raise
    except pymysql.MySQLError as exc:
        connection.rollback()
        raise DatabaseError(f"Failed to delete license {license_id}: {exc}") from exc
    finally:
        connection.close()


def get_total_expenditure():
    """Return total cost across all licenses."""
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT COALESCE(SUM(cost), 0) FROM license")
            return float(cursor.fetchone()[0] or 0)
    except pymysql.MySQLError as exc:
        raise DatabaseError(f"Failed to calculate total expenditure: {exc}") from exc
    finally:
        connection.close()


def get_expired_licenses():
    """Return licenses whose expiry date is before today."""
    connection = get_connection(dict_cursor=True)
    try:
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT
                    l.license_id,
                    p.product_name,
                    p.vendor,
                    l.purchased_qty,
                    l.purchase_date,
                    l.expiry_date
                FROM license l
                JOIN software_product p
                    ON l.product_id = p.product_id
                WHERE l.expiry_date IS NOT NULL
                  AND l.expiry_date < CURDATE()
                ORDER BY l.expiry_date
            """)
            rows = cursor.fetchall()
            for row in rows:
                row["purchase_date"] = _format_date(row["purchase_date"])
                row["expiry_date"] = _format_date(row["expiry_date"])
            return rows
    except pymysql.MySQLError as exc:
        raise DatabaseError(f"Failed to fetch expired licenses: {exc}") from exc
    finally:
        connection.close()


def get_upcoming_expiry_licenses(days=30):
    """Return licenses expiring within the next `days` days."""
    connection = get_connection(dict_cursor=True)
    try:
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT
                    l.license_id,
                    p.product_name,
                    p.vendor,
                    l.purchased_qty,
                    l.purchase_date,
                    l.expiry_date
                FROM license l
                JOIN software_product p
                    ON l.product_id = p.product_id
                WHERE l.expiry_date IS NOT NULL
                  AND l.expiry_date >= CURDATE()
                  AND l.expiry_date <= DATE_ADD(CURDATE(), INTERVAL %s DAY)
                ORDER BY l.expiry_date
            """, (days,))
            rows = cursor.fetchall()
            for row in rows:
                row["purchase_date"] = _format_date(row["purchase_date"])
                row["expiry_date"] = _format_date(row["expiry_date"])
            return rows
    except pymysql.MySQLError as exc:
        raise DatabaseError(f"Failed to fetch upcoming expiry licenses: {exc}") from exc
    finally:
        connection.close()


# ==========================================
# LICENSE ASSIGNMENT CRUD
# ==========================================

def create_assignment(license_id, quantity, employee_id=None, department_id=None):
    """Assign license seats to an employee or a department."""
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute("""
                INSERT INTO license_assignment
                    (license_id, employee_id, department_id, quantity, status)
                VALUES (%s, %s, %s, %s, 'Active')
            """, (license_id, employee_id, department_id, quantity))
            assignment_id = cursor.lastrowid
        connection.commit()
        return assignment_id
    except pymysql.MySQLError as exc:
        connection.rollback()
        if is_constraint_error(exc):
            msg = exc.args[1] if len(exc.args) > 1 else str(exc)
            raise DatabaseConstraintError(msg) from exc
        raise DatabaseError(f"Failed to create license assignment: {exc}") from exc
    finally:
        connection.close()


def get_all_assignments(department_id=None, active_only=False):
    """Return license assignments, optionally filtered by department or active status."""
    connection = get_connection(dict_cursor=True)
    try:
        with connection.cursor() as cursor:
            conditions = []
            params = []

            if active_only:
                conditions.append("a.status = 'Active'")
            if department_id is not None:
                conditions.append("COALESCE(a.department_id, e.department_id) = %s")
                params.append(department_id)

            where_sql = f"WHERE {' AND '.join(conditions)}" if conditions else ""

            cursor.execute(f"""
                SELECT
                    a.assignment_id,
                    a.license_id,
                    p.product_name,
                    COALESCE(d.department_name, e.employee_name, 'N/A') AS assigned_to,
                    CASE
                        WHEN a.department_id IS NOT NULL THEN 'Department'
                        ELSE 'Employee'
                    END AS assignment_type,
                    COALESCE(a.department_id, e.department_id) AS department_id,
                    COALESCE(d.department_name, ed.department_name, 'Unassigned') AS department_name,
                    a.quantity,
                    a.status
                FROM license_assignment a
                JOIN license l
                    ON a.license_id = l.license_id
                JOIN software_product p
                    ON l.product_id = p.product_id
                LEFT JOIN department d
                    ON a.department_id = d.department_id
                LEFT JOIN employee e
                    ON a.employee_id = e.employee_id
                LEFT JOIN department ed
                    ON e.department_id = ed.department_id
                {where_sql}
                ORDER BY a.assignment_id DESC
            """, tuple(params))
            return cursor.fetchall()
    except pymysql.MySQLError as exc:
        raise DatabaseError(f"Failed to fetch assignments: {exc}") from exc
    finally:
        connection.close()


def release_assignment(assignment_id):
    """Release an active license assignment."""
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute("""
                UPDATE license_assignment
                SET status = 'Released'
                WHERE assignment_id = %s
                  AND status = 'Active'
            """, (assignment_id,))
            updated = cursor.rowcount
        connection.commit()
        return updated > 0
    except pymysql.MySQLError as exc:
        connection.rollback()
        raise DatabaseError(f"Failed to release assignment {assignment_id}: {exc}") from exc
    finally:
        connection.close()


# ==========================================
# USAGE RECORD CRUD
# ==========================================

def upsert_usage_record(assignment_id, usage_count, licenses_used, reporting_period, last_used=None):
    """Insert or update usage metrics for an active assignment and reporting period."""
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT quantity
                FROM license_assignment
                WHERE assignment_id = %s AND status = 'Active'
            """, (assignment_id,))
            row = cursor.fetchone()
            if row is None:
                raise DatabaseConstraintError("Please select a valid active assignment.")

            assigned_quantity = int(row[0])
            if licenses_used > assigned_quantity:
                raise DatabaseConstraintError(
                    f"Licenses used cannot be greater than assigned quantity ({assigned_quantity})."
                )

            cursor.execute("""
                INSERT INTO usage_record
                    (assignment_id, usage_count, reporting_period, last_used, licenses_used)
                VALUES (%s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE
                    usage_count = VALUES(usage_count),
                    last_used = VALUES(last_used),
                    licenses_used = VALUES(licenses_used)
            """, (
                assignment_id,
                usage_count,
                reporting_period,
                last_used or None,
                licenses_used,
            ))
        connection.commit()
    except DatabaseConstraintError:
        connection.rollback()
        raise
    except pymysql.MySQLError as exc:
        connection.rollback()
        if is_constraint_error(exc):
            raise DatabaseConstraintError(f"Invalid usage data: {exc}") from exc
        raise DatabaseError(f"Failed to save usage record: {exc}") from exc
    finally:
        connection.close()


def get_all_usage_records(department_id=None):
    """Return usage records with software and assignment information."""
    connection = get_connection(dict_cursor=True)
    try:
        with connection.cursor() as cursor:
            where_sql = ""
            params = []
            if department_id is not None:
                where_sql = "WHERE COALESCE(a.department_id, e.department_id) = %s"
                params.append(department_id)

            cursor.execute(f"""
                SELECT
                    u.usage_id,
                    p.product_name,
                    a.assignment_id,
                    a.quantity AS assigned_quantity,
                    COALESCE(d.department_name, e.employee_name, 'N/A') AS assigned_to,
                    COALESCE(d.department_name, ed.department_name, 'Unassigned') AS department_name,
                    u.usage_count,
                    u.licenses_used,
                    u.reporting_period,
                    u.last_used
                FROM usage_record u
                JOIN license_assignment a
                    ON u.assignment_id = a.assignment_id
                JOIN license l
                    ON a.license_id = l.license_id
                JOIN software_product p
                    ON l.product_id = p.product_id
                LEFT JOIN department d
                    ON a.department_id = d.department_id
                LEFT JOIN employee e
                    ON a.employee_id = e.employee_id
                LEFT JOIN department ed
                    ON e.department_id = ed.department_id
                {where_sql}
                ORDER BY u.reporting_period DESC, u.usage_id DESC
            """, tuple(params))
            rows = cursor.fetchall()
            for row in rows:
                row["last_used"] = _format_date(row["last_used"])
            return rows
    except pymysql.MySQLError as exc:
        raise DatabaseError(f"Failed to fetch usage records: {exc}") from exc
    finally:
        connection.close()


# ==========================================
# SYSTEM USER CRUD
# ==========================================

def count_users():
    """Return total number of system users."""
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT COUNT(*) FROM system_user")
            return cursor.fetchone()[0]
    except pymysql.MySQLError as exc:
        raise DatabaseError(f"Failed to count system users: {exc}") from exc
    finally:
        connection.close()


def get_user_by_username(username):
    """Fetch an active system user by username."""
    connection = get_connection(dict_cursor=True)
    try:
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT
                    user_id, full_name, username, password_hash,
                    role, department_id, is_active
                FROM system_user
                WHERE username = %s AND is_active = 1
            """, (username,))
            return cursor.fetchone()
    except pymysql.MySQLError as exc:
        raise DatabaseError(f"Failed to fetch user '{username}': {exc}") from exc
    finally:
        connection.close()


def get_user_by_id(user_id):
    """Fetch an active system user by user_id."""
    connection = get_connection(dict_cursor=True)
    try:
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT
                    user_id, full_name, username, role, department_id, is_active
                FROM system_user
                WHERE user_id = %s AND is_active = 1
            """, (user_id,))
            return cursor.fetchone()
    except pymysql.MySQLError as exc:
        raise DatabaseError(f"Failed to fetch user '{user_id}': {exc}") from exc
    finally:
        connection.close()


def get_all_users():
    """Return all registered system users with department names."""
    connection = get_connection(dict_cursor=True)
    try:
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT
                    u.user_id,
                    COALESCE(u.full_name, u.username) AS full_name,
                    u.username,
                    u.role,
                    u.department_id,
                    COALESCE(d.department_name, '-') AS department_name,
                    u.is_active,
                    u.created_at
                FROM system_user u
                LEFT JOIN department d
                    ON u.department_id = d.department_id
                ORDER BY u.user_id DESC
            """)
            return cursor.fetchall()
    except pymysql.MySQLError as exc:
        raise DatabaseError(f"Failed to fetch system users: {exc}") from exc
    finally:
        connection.close()


def create_user(username, password_hash, role, full_name=None, department_id=None):
    """Create a new system user account."""
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute("""
                INSERT INTO system_user
                    (full_name, username, password_hash, role, department_id, is_active)
                VALUES (%s, %s, %s, %s, %s, 1)
            """, (full_name or None, username, password_hash, role, department_id))
            user_id = cursor.lastrowid
        connection.commit()
        return user_id
    except pymysql.MySQLError as exc:
        connection.rollback()
        if is_constraint_error(exc):
            raise DatabaseConstraintError(
                "Username already exists or invalid role/department specified."
            ) from exc
        raise DatabaseError(f"Failed to create user: {exc}") from exc
    finally:
        connection.close()


def toggle_user_active_status(user_id):
    """Toggle a user's active status (1 <-> 0)."""
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute("""
                UPDATE system_user
                SET is_active = CASE WHEN is_active = 1 THEN 0 ELSE 1 END
                WHERE user_id = %s
            """, (user_id,))
            updated = cursor.rowcount
        connection.commit()
        return updated > 0
    except pymysql.MySQLError as exc:
        connection.rollback()
        raise DatabaseError(f"Failed to toggle user status: {exc}") from exc
    finally:
        connection.close()


# ==========================================
# ENGINE 2 DATA AGGREGATION HELPER
# ==========================================

def fetch_license_records_raw(department_id=None):
    """
    Fetch normalized license records with active allocations and latest usage
    from MySQL for Engine 2 processing.
    If department_id is provided, scope quantities to that department's active assignments.
    """
    connection = get_connection(dict_cursor=True)
    try:
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT
                    l.license_id,
                    l.purchased_qty,
                    l.purchase_date,
                    l.expiry_date,
                    l.cost,
                    sp.product_name,
                    sp.vendor,
                    COALESCE(lm.license_type, 'Multi User') AS license_type,
                    COALESCE(lm.license_reference, '') AS license_reference,
                    COALESCE(lm.status, 'Active') AS metadata_status
                FROM license l
                JOIN software_product sp
                    ON l.product_id = sp.product_id
                LEFT JOIN license_metadata lm
                    ON l.license_id = lm.license_id
                ORDER BY l.license_id
            """)
            licenses = cursor.fetchall()

            records = []
            for lic in licenses:
                license_id = lic["license_id"]

                cursor.execute("""
                    SELECT
                        la.assignment_id,
                        la.quantity,
                        la.status,
                        COALESCE(la.department_id, e.department_id) AS dept_id,
                        d.department_name
                    FROM license_assignment la
                    LEFT JOIN employee e
                        ON la.employee_id = e.employee_id
                    LEFT JOIN department d
                        ON d.department_id = COALESCE(la.department_id, e.department_id)
                    WHERE la.license_id = %s
                """, (license_id,))
                assignments = cursor.fetchall()

                if department_id is not None:
                    active_assignments = [
                        a for a in assignments
                        if (a["status"] or "").lower() == "active"
                        and a["dept_id"] == department_id
                    ]
                    if not active_assignments:
                        continue
                    assigned = sum(int(a["quantity"] or 0) for a in active_assignments)
                    purchased_scope = assigned
                else:
                    active_assignments = [
                        a for a in assignments
                        if (a["status"] or "").lower() == "active"
                    ]
                    assigned = sum(int(a["quantity"] or 0) for a in active_assignments)
                    purchased_scope = int(lic["purchased_qty"] or 0)

                active_ids = [a["assignment_id"] for a in active_assignments]
                latest_period = None
                in_use = 0
                reported_assignments = 0

                if active_ids:
                    placeholders = ", ".join(["%s"] * len(active_ids))
                    cursor.execute(f"""
                        SELECT MAX(reporting_period) AS latest_period
                        FROM usage_record
                        WHERE assignment_id IN ({placeholders})
                    """, tuple(active_ids))
                    latest_row = cursor.fetchone()
                    latest_period = latest_row["latest_period"] if latest_row else None

                    if latest_period:
                        cursor.execute(f"""
                            SELECT assignment_id, licenses_used
                            FROM usage_record
                            WHERE assignment_id IN ({placeholders})
                              AND reporting_period = %s
                        """, tuple(active_ids) + (latest_period,))
                        usage_rows = cursor.fetchall()
                        for urow in usage_rows:
                            in_use += int(urow["licenses_used"] or 0)
                            reported_assignments += 1

                usage_data_complete = (
                    len(active_assignments) == reported_assignments
                    and latest_period is not None
                )

                dept_source = active_assignments if department_id is not None else assignments
                departments = sorted({
                    a["department_name"]
                    for a in dept_source
                    if a["department_name"]
                })

                records.append({
                    "license_id": license_id,
                    "software_name": lic["product_name"],
                    "vendor": lic["vendor"],
                    "quantity_purchased": purchased_scope,
                    "quantity_assigned": assigned,
                    "quantity_in_use": in_use,
                    "purchase_date": _format_date(lic["purchase_date"]),
                    "expiry_date": _format_date(lic["expiry_date"]),
                    "cost": float(lic["cost"] or 0),
                    "license_type": lic["license_type"],
                    "license_reference": lic["license_reference"],
                    "metadata_status": lic["metadata_status"],
                    "department": ", ".join(departments),
                    "departments": departments,
                    "reporting_period": latest_period,
                    "usage_data_complete": usage_data_complete,
                    "reported_assignments": reported_assignments,
                    "total_active_assignments": len(active_assignments),
                })

            return records
    except pymysql.MySQLError as exc:
        raise DatabaseError(f"Failed to fetch license records for reporting: {exc}") from exc
    finally:
        connection.close()
