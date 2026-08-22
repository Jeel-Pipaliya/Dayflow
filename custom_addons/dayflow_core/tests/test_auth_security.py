# -*- coding: utf-8 -*-
from odoo.tests.common import TransactionCase
from odoo.exceptions import AccessError


class TestDayflowAuthSecurity(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()

        cls.group_employee = cls.env.ref('dayflow_core.group_dayflow_employee')
        cls.group_hr = cls.env.ref('dayflow_core.group_dayflow_hr_officer')
        cls.group_admin = cls.env.ref('dayflow_core.group_dayflow_admin')

        # Test Employee User
        cls.test_employee_user = cls.env['res.users'].create({
            'name': 'Test Dayflow Employee',
            'login': 'test_dayflow_emp',
            'email': 'test_emp@dayflow.local',
            'groups_id': [(6, 0, [cls.group_employee.id])],
            'dayflow_department': 'Engineering',
            'dayflow_job_title': 'Software Engineer',
            'dayflow_annual_leave_balance': 15.0,
            'dayflow_sick_leave_balance': 8.0,
            'dayflow_casual_leave_balance': 5.0,
        })

        # Test HR Officer User
        cls.test_hr_user = cls.env['res.users'].create({
            'name': 'Test Dayflow HR',
            'login': 'test_dayflow_hr',
            'email': 'test_hr@dayflow.local',
            'groups_id': [(6, 0, [cls.group_hr.id])],
            'dayflow_department': 'Human Resources',
            'dayflow_job_title': 'HR Lead',
        })

        # Test Admin User
        cls.test_admin_user = cls.env['res.users'].create({
            'name': 'Test Dayflow Admin',
            'login': 'test_dayflow_admin',
            'email': 'test_admin@dayflow.local',
            'groups_id': [(6, 0, [cls.group_admin.id])],
            'dayflow_department': 'Executive',
            'dayflow_job_title': 'System Administrator',
        })

    def test_01_security_groups_hierarchy(self):
        """Test group hierarchy inheritance: Admin -> HR -> Employee"""
        # HR Officer should imply Employee group
        self.assertIn(
            self.group_employee,
            self.group_hr.trans_implied_ids or self.group_hr.implied_ids,
            "HR Officer group must inherit Dayflow Employee group"
        )

        # Admin should imply HR Officer group
        self.assertIn(
            self.group_hr,
            self.group_admin.trans_implied_ids or self.group_admin.implied_ids,
            "Admin group must inherit Dayflow HR Officer group"
        )

    def test_02_user_role_computation(self):
        """Test computed dayflow_role field on res.users"""
        self.assertEqual(self.test_employee_user.dayflow_role, 'employee')
        self.assertTrue(self.test_employee_user.is_dayflow_employee)
        self.assertFalse(self.test_employee_user.is_dayflow_admin)

        self.assertEqual(self.test_hr_user.dayflow_role, 'hr_officer')
        self.assertTrue(self.test_hr_user.is_dayflow_hr)
        self.assertFalse(self.test_hr_user.is_dayflow_admin)

        self.assertEqual(self.test_admin_user.dayflow_role, 'admin')
        self.assertTrue(self.test_admin_user.is_dayflow_admin)
        self.assertTrue(self.test_admin_user.is_dayflow_hr)

    def test_03_dashboard_data_employee_payload(self):
        """Test dashboard data output for regular Employee user"""
        data = self.test_employee_user.get_dayflow_dashboard_data()

        self.assertEqual(data['view_type'], 'employee')
        self.assertEqual(data['role'], 'employee')
        self.assertFalse(data['is_manager'])
        self.assertIn('attendance', data)
        self.assertIn('leave_balances', data)
        self.assertEqual(data['leave_balances']['annual'], 15.0)
        self.assertEqual(data['leave_balances']['sick'], 8.0)
        self.assertIn('salary_info', data)
        self.assertIn('upcoming_holidays', data)

    def test_04_dashboard_data_admin_hr_payload(self):
        """Test dashboard data output for Admin & HR users"""
        data = self.test_hr_user.get_dayflow_dashboard_data()

        self.assertEqual(data['view_type'], 'admin_hr')
        self.assertEqual(data['role'], 'hr_officer')
        self.assertTrue(data['is_manager'])
        self.assertIn('metrics', data)
        self.assertIn('total_employees', data['metrics'])
        self.assertIn('pending_leave_approvals', data['metrics'])
        self.assertIn('quick_actions', data)
        self.assertIn('pending_approvals', data)
        self.assertIn('recent_activities', data)

    def test_05_attendance_toggle(self):
        """Test check-in and check-out simulation on user model"""
        user = self.test_employee_user
        self.assertEqual(user.dayflow_attendance_state, 'checked_out')

        # Check in
        user.action_toggle_dayflow_attendance()
        self.assertEqual(user.dayflow_attendance_state, 'checked_in')
        self.assertTrue(user.dayflow_last_check_in)

        # Check out
        user.action_toggle_dayflow_attendance()
        self.assertEqual(user.dayflow_attendance_state, 'checked_out')
