{
    'name': 'Dayflow Employee',
    'version': '17.0.1.0.0',
    'summary': 'Employee Management, Profiles and Salary/Payroll for Dayflow HRMS',
    'description': """
        Dayflow Employee Module
        =======================
        Manages employee profiles, personal information, job details,
        salary structures and payroll visibility for the Dayflow HRMS.

        Features:
        - Employee cards with profile picture
        - Personal & job information tabs
        - Private information (DOB, address, nationality, etc.)
        - Bank details (Account, IFSC, PAN, UAN)
        - Salary structure with components (Basic, HRA, Bonus, etc.)
        - PF and Professional Tax calculations
        - Role-based access: Admin/HR full control, Employee read-only own data
    """,
    'category': 'Human Resources',
    'author': 'Dayflow HRMS Team',
    'website': 'https://github.com/Jeel-Pipaliya/Dayflow',
    'license': 'LGPL-3',
    'depends': [
        'dayflow_core',
        'hr',
        'mail',
    ],
    'data': [
        # Security (load first)
        'security/security.xml',
        'security/ir.model.access.csv',
        # Data
        'data/salary_data.xml',
        # Views
        'views/employee_views.xml',
        'views/profile_views.xml',
        'views/salary_views.xml',
    ],
    'demo': [],
    'installable': True,
    'application': False,
    'auto_install': False,
    'assets': {
        'web.assets_backend': [
            'dayflow_employee/static/src/css/employee.css',
        ],
    },
}
