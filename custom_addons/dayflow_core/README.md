# Dayflow HRMS - Core & Authentication (`dayflow_core`)

## Overview

`dayflow_core` is the foundational base module of the **Dayflow HRMS** platform. It provides the central security framework, Role-Based Access Control (RBAC), branded authentication, unified top-level navigation, and role-adaptive dashboards for both administrative and self-service employees.

---

## 👥 Security Architecture & Roles

Dayflow HRMS defines a 3-tier hierarchical security model under category `Dayflow HRMS`:

| Role | Odoo XML ID | Inherits From | Privileges |
| :--- | :--- | :--- | :--- |
| **Dayflow Employee** | `dayflow_core.group_dayflow_employee` | `base.group_user` | Personal dashboard, personal profile, own attendance, own time-off balances, own salary summary. |
| **Dayflow HR Officer** | `dayflow_core.group_dayflow_hr_officer` | `group_dayflow_employee` | Workforce directory, team attendance logs, leave approval queue, HR metrics dashboard. |
| **Dayflow Admin** | `dayflow_core.group_dayflow_admin` | `group_dayflow_hr_officer`, `base.group_system` | Full system access, configuration, user role assignments, security settings. |

---

## 🔑 Pre-configured Demo Accounts

| Role | Username / Login | Password | Primary Group |
| :--- | :--- | :--- | :--- |
| **Admin** | `admin_dayflow` | `admin_password` | `dayflow_core.group_dayflow_admin` |
| **HR Officer** | `hr_dayflow` | `hr_password` | `dayflow_core.group_dayflow_hr_officer` |
| **Employee** | `employee_dayflow` | `employee_password` | `dayflow_core.group_dayflow_employee` |

---

## 🧭 Navigation & Menu Hierarchy

```
Dayflow HRMS (Root Menu)
├── 📊 Dashboard (All Users - Role Adaptive)
├── 👥 Employees (HR & Admin only - Hook for Person 2)
├── ⏱️ Attendance (Hook for Person 3)
│   ├── My Attendance (All Employees)
│   └── Attendance Overview (HR & Admin)
├── 🌴 Time Off (Hook for Person 4)
│   ├── My Time Off (All Employees)
│   └── Leave Approvals (HR & Admin)
├── 💵 Payroll
│   ├── My Salary Info (All Employees)
│   └── Payroll Overview (HR & Admin)
└── ⚙️ Configuration (Admin only)
    └── User Roles & Access
```

---

## 📊 Role-Adaptive Dashboards

The module provides live dashboards tailored dynamically to the user's role:

- **Admin & HR Dashboard (`view_type == 'admin_hr'`)**:
  - Headcount KPI cards: Total Employees, Present Today, On Leave Today, Pending Approvals.
  - Interactive Action Shortcuts: Manage Employees, Review Leaves, Attendance Overview.
  - Pending Approvals Queue: Actionable cards for one-click reviews.
  - Live activity feed tracking recent clock-ins and requests.
- **Employee Self-Service Dashboard (`view_type == 'employee'`)**:
  - Welcome Banner with user avatar, role badge, department, and work phone.
  - Attendance Status widget with fast Clock-In / Clock-Out toggle.
  - Live Leave Balances: Annual Leave, Sick Leave, Casual Leave.
  - Confidential Salary Summary.
  - Upcoming holidays and announcements feed.

---

## 🔌 Integration Hooks for Teammates

### Person 2 (`dayflow_employee`)
- Depend on `dayflow_core`.
- Extend or link to `res.users` via `dayflow_employee_ref` or add `employee_id` relation.
- Target menu: `dayflow_core.menu_dayflow_employees_root`.

### Person 3 (`dayflow_attendance`)
- Depend on `dayflow_core`.
- Override `action_toggle_dayflow_attendance()` or link to custom `dayflow.attendance` records.
- Target menu: `dayflow_core.menu_dayflow_attendance_manage`.

### Person 4 (`dayflow_timeoff`)
- Depend on `dayflow_core`.
- Compute dynamic balances for `dayflow_annual_leave_balance`, `dayflow_sick_leave_balance`, etc.
- Target menu: `dayflow_core.menu_dayflow_timeoff_approvals`.

---

## 🧪 Testing & Verification

Run the automated test suite:
```bash
odoo-bin -c odoo.conf -d <database_name> -u dayflow_core --test-enable --stop-after-init
```
