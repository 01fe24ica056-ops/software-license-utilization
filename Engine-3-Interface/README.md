# Engine 3 – Web Interface & Role-Based Access Control

## Purpose
Engine 3 provides the Flask web interface, templates, stylesheets, authentication, and role-based access control (RBAC) for **LicenseHub**.

## Roles & Access Matrix
| Feature / Route | Administrator | License Manager | Department Head | Management |
| :--- | :---: | :---: | :---: | :---: |
| Login / Logout | Yes | Yes | Yes | Yes |
| Dashboard (`/dashboard`) | Org-wide | Org-wide | Dept-scoped | Org-wide + Expenditure |
| Software Management (`/software`) | Full CRUD | Full CRUD | Denied (403) | Denied (403) |
| License Management (`/licenses`) | Full CRUD | Full CRUD | Denied (403) | Denied (403) |
| License Assignments (`/assignments`) | Assign & Release | Assign & Release | Denied (403) | Denied (403) |
| Usage Tracking (`/usage`) | Add & View | Add & View | View (Dept-scoped) | View (Org-wide) |
| Utilization Reports (`/reports`, `/reports/export`) | Org-wide + Export | Org-wide + Export | Dept-scoped + Export | Org-wide + Export |
| Department Report (`/departments`) | Org-wide | Org-wide | Dept-scoped | Org-wide |
| Expiry Tracking (`/expiry`) | Org-wide | Org-wide | Dept-scoped | Org-wide |
| Employees & Departments (`/employees`) | Full CRUD | Denied (403) | Denied (403) | Denied (403) |
| User Management (`/users`) | Full CRUD | Denied (403) | Denied (403) | Denied (403) |

## Files
- `engine3/__init__.py` – Blueprint registration (`init_app`).
- `engine3/auth.py` – `role_required` decorator and department scoping helper.
- `engine3/database.py` – Calls Engine 1 schema setup.
- `engine3/routes.py` – All web routes, form validation, RBAC enforcement, and Excel export.
- `engine3/templates/` – Jinja2 HTML templates (`login.html`, `dashboard.html`, `software.html`, `edit_software.html`, `license.html`, `edit_license.html`, `assignments.html`, `usage.html`, `reports.html`, `departments.html`, `expiry.html`, `employees.html`, `users.html`, `403.html`, `_sidebar.html`).
- `engine3/static/css/` – Stylesheets for all pages.
