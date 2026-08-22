# -*- coding: utf-8 -*-
{
    'name': 'Dayflow Time-Off',
    'version': '1.0',
    'category': 'Human Resources',
    'summary': 'Time-Off / Leave Management for Dayflow HRMS',
    'description': """
Dayflow Time-Off Management
===========================
Allows employees to request time-off and HR/Admin to approve or reject them.
Includes leave types like Paid Time Off, Sick Leave, and Unpaid Leave.
    """,
    'author': 'Dayflow Team',
    'depends': ['base', 'hr'], # Assuming standard hr module for hr.employee, replace with dayflow_employee if needed
    'data': [
        'security/security.xml',
        'security/ir.model.access.csv',
        'data/leave_types.xml',
        'views/timeoff_views.xml',
        # 'views/timeoff_templates.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
    'license': 'LGPL-3',
}
