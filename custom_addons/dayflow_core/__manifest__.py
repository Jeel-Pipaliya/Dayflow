# -*- coding: utf-8 -*-
{
    'name': 'Dayflow HRMS - Core & Authentication',
    'version': '17.0.1.0.0',
    'category': 'Human Resources/Dayflow',
    'summary': 'Core authentication, role-based access control, navigation, and role-adaptive dashboards for Dayflow HRMS',
    'description': """
Dayflow HRMS - Core, Authentication & Access Control (Person 1)
==============================================================
This module serves as the foundational core for the Dayflow HRMS suite:
- **Authentication & Security**: Secure sign-in, login validation, session handling, and role-based permissions.
- **Security Groups**: Dayflow Employee, Dayflow HR Officer, Dayflow Admin with structured permission inheritance.
- **Role-Adaptive Dashboards**: Real-time stats, metrics, quick action shortcuts, and personalized cards for both Employees and HR/Admin.
- **Unified Navigation**: Centralized navigation hierarchy, top bar hooks, and user avatar profile/logout integration.
- **Extensible Integration Hooks**: Clear architectural integration points for `dayflow_employee`, `dayflow_attendance`, and `dayflow_timeoff`.
    """,
    'author': 'Dayflow Team (Person 1)',
    'website': 'https://github.com/Jeel-Pipaliya/Dayflow',
    'license': 'LGPL-3',
    'depends': [
        'base',
        'web',
        'mail',
    ],
    'data': [
        'security/groups.xml',
        'security/ir.model.access.csv',
        'security/security.xml',
        'data/data.xml',
        'views/res_users_views.xml',
        'views/dashboard_views.xml',
        'views/menu_views.xml',
        'views/login_views.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'dayflow_core/static/src/scss/dashboard.scss',
            'dayflow_core/static/src/scss/navigation.scss',
            'dayflow_core/static/src/js/dayflow_dashboard.js',
            'dayflow_core/static/src/xml/dashboard_templates.xml',
        ],
        'web.assets_frontend': [
            'dayflow_core/static/src/scss/login.scss',
        ],
    },
    'installable': True,
    'application': True,
    'auto_install': False,
}
