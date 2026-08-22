# -*- coding: utf-8 -*-
{
    'name': 'Dayflow Attendance',
    'version': '17.0.1.0.0',
    'category': 'Human Resources/Dayflow',
    'summary': 'Attendance Tracking, Check-In/Check-Out, Daily/Weekly Views, and Overtime Calculation for Dayflow HRMS',
    'description': """
Dayflow Attendance Module (Person 3)
====================================
Comprehensive attendance management tailored for the Dayflow HRMS suite.

Key Features:
- Employee self-service Check-In and Check-Out with live status indicators.
- Role-adaptive views:
  * Employee View: Clean personal daily attendance log, worked hours, and extra hours.
  * Admin / HR View: Organization-wide attendance overview, daily/weekly filtering, search, and department grouping.
- Attendance statuses: Present, Absent, Half-day, and Leave.
- Automatic computation of worked duration and overtime (extra hours).
- Multi-tier validation: Prevents duplicate active check-ins and invalid check-out sequences.
- Clean payroll integration endpoints for reporting and salary calculations.
- Strict multi-company and record-level security rules.
    """,
    'author': 'Dayflow HRMS Team (Person 3)',
    'website': 'https://github.com/Jeel-Pipaliya/Dayflow',
    'license': 'LGPL-3',
    'depends': [
        'base',
        'hr',
        'dayflow_core',
        'dayflow_employee',
    ],
    'data': [
        'security/security.xml',
        'security/ir.model.access.csv',
        'views/attendance_views.xml',
        'views/attendance_templates.xml',
    ],
    'demo': [],
    'installable': True,
    'application': False,
    'auto_install': False,
}
