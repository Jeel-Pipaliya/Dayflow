# -*- coding: utf-8 -*-
"""
Unit Tests for Dayflow Attendance Module
========================================
Verifies:
1. Employee check-in functionality and initial state
2. Employee check-out and duration calculation
3. Work hour and overtime (extra hours) calculation
4. Duplicate active check-in prevention
5. Invalid check-out prevention
6. Record Rule: Employee cannot view other employees' records
7. Admin can see all attendance records
8. HR Officer can see all attendance records
9. Daily attendance filtering
10. Weekly attendance filtering
11. Payroll summary data exposure
"""

from datetime import datetime, timedelta
from odoo.tests.common import TransactionCase, tagged
from odoo.exceptions import ValidationError, UserError, AccessError
from odoo import fields


@tagged('post_install', '-at_install', 'dayflow', 'attendance')
class TestDayflowAttendance(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()

        # Company
        cls.company = cls.env.ref('base.main_company')

        # Groups
        cls.group_employee = cls.env.ref('dayflow_core.group_dayflow_employee', raise_if_not_found=False) or cls.env.ref('base.group_user')
        cls.group_hr = cls.env.ref('dayflow_core.group_dayflow_hr_officer', raise_if_not_found=False) or cls.env.ref('base.group_user')
        cls.group_admin = cls.env.ref('dayflow_core.group_dayflow_admin', raise_if_not_found=False) or cls.env.ref('base.group_system')

        # Users
        cls.user_employee_a = cls.env['res.users'].create({
            'name': 'Alice Employee',
            'login': 'alice_emp',
            'email': 'alice@dayflow.test',
            'groups_id': [(6, 0, [cls.group_employee.id, cls.env.ref('base.group_user').id])],
        })

        cls.user_employee_b = cls.env['res.users'].create({
            'name': 'Bob Employee',
            'login': 'bob_emp',
            'email': 'bob@dayflow.test',
            'groups_id': [(6, 0, [cls.group_employee.id, cls.env.ref('base.group_user').id])],
        })

        cls.user_hr = cls.env['res.users'].create({
            'name': 'Helen HR Officer',
            'login': 'helen_hr',
            'email': 'helen@dayflow.test',
            'groups_id': [(6, 0, [cls.group_hr.id, cls.env.ref('base.group_user').id])],
        })

        cls.user_admin = cls.env['res.users'].create({
            'name': 'Arthur Admin',
            'login': 'arthur_admin',
            'email': 'arthur@dayflow.test',
            'groups_id': [(6, 0, [cls.group_admin.id, cls.env.ref('base.group_system').id])],
        })

        # Department
        cls.department = cls.env['hr.department'].create({
            'name': 'Engineering',
        })

        # Employees linked to Users
        cls.emp_a = cls.env['hr.employee'].create({
            'name': 'Alice Employee',
            'user_id': cls.user_employee_a.id,
            'department_id': cls.department.id,
        })

        cls.emp_b = cls.env['hr.employee'].create({
            'name': 'Bob Employee',
            'user_id': cls.user_employee_b.id,
            'department_id': cls.department.id,
        })

        cls.emp_hr = cls.env['hr.employee'].create({
            'name': 'Helen HR Officer',
            'user_id': cls.user_hr.id,
            'department_id': cls.department.id,
        })

    def test_01_employee_check_in(self):
        """Test 1: Employee check-in creates attendance record with correct initial status."""
        Attendance = self.env['dayflow.attendance'].with_user(self.user_employee_a)
        
        # Check in as Alice
        res = Attendance.action_check_in()
        self.assertEqual(res.get('type'), 'ir.actions.client')

        # Verify active record
        att = self.env['dayflow.attendance'].search([
            ('employee_id', '=', self.emp_a.id),
            ('check_out', '=', False),
        ])
        self.assertTrue(att, "Active attendance record should be created upon check-in.")
        self.assertEqual(att.status, 'present')
        self.assertEqual(att.date, fields.Date.today())
        self.assertTrue(att.check_in)
        self.assertFalse(att.check_out)
        self.assertEqual(att.worked_hours, 0.0)

    def test_02_employee_check_out(self):
        """Test 2: Employee check-out updates timestamp and computes duration."""
        Attendance = self.env['dayflow.attendance'].with_user(self.user_employee_a)
        
        # Initial check in
        Attendance.action_check_in()
        att = self.env['dayflow.attendance'].search([
            ('employee_id', '=', self.emp_a.id),
            ('check_out', '=', False),
        ])
        self.assertTrue(att)

        # Fast forward check-in by 8 hours for testing calculation
        check_in_time = datetime.now() - timedelta(hours=8)
        att.write({'check_in': check_in_time})

        # Check out as Alice
        res = Attendance.action_check_out()
        self.assertEqual(res.get('type'), 'ir.actions.client')

        att.invalidate_recordset()
        self.assertTrue(att.check_out, "Check out timestamp must be populated.")
        self.assertAlmostEqual(att.worked_hours, 8.0, delta=0.1)

    def test_03_work_hour_calculation(self):
        """Test 3: Verify accurate work duration and extra hours (overtime) computation."""
        check_in = datetime(2026, 8, 22, 9, 0, 0)
        # Worked 9.5 hours (Standard is 8.0 -> Overtime is 1.5)
        check_out = datetime(2026, 8, 22, 18, 30, 0)

        att = self.env['dayflow.attendance'].create({
            'employee_id': self.emp_a.id,
            'date': fields.Date.from_string('2026-08-22'),
            'check_in': check_in,
            'check_out': check_out,
            'standard_hours': 8.0,
            'status': 'present',
        })

        self.assertAlmostEqual(att.worked_hours, 9.5, delta=0.01)
        self.assertAlmostEqual(att.extra_hours, 1.5, delta=0.01)

    def test_04_duplicate_check_in_prevention(self):
        """Test 4: Attempting to check in multiple times without checking out raises ValidationError."""
        Attendance = self.env['dayflow.attendance'].with_user(self.user_employee_a)
        
        # First check in
        Attendance.action_check_in()

        # Second check in attempt should be rejected
        with self.assertRaises(ValidationError):
            Attendance.action_check_in()

    def test_05_invalid_check_out_prevention(self):
        """Test 5: Check-out without prior active check-in or invalid timestamps raises error."""
        Attendance = self.env['dayflow.attendance'].with_user(self.user_employee_a)
        
        # Check out when not checked in
        with self.assertRaises(ValidationError):
            Attendance.action_check_out()

        # Check out before check in timestamp validation
        with self.assertRaises(ValidationError):
            self.env['dayflow.attendance'].create({
                'employee_id': self.emp_a.id,
                'date': fields.Date.today(),
                'check_in': datetime(2026, 8, 22, 17, 0, 0),
                'check_out': datetime(2026, 8, 22, 9, 0, 0), # Check out earlier than check in
            })

    def test_06_employee_cannot_see_other_attendance(self):
        """Test 6: Record Rule ensures employee cannot see another employee's attendance."""
        # Create record for Alice
        att_alice = self.env['dayflow.attendance'].create({
            'employee_id': self.emp_a.id,
            'date': fields.Date.today(),
            'check_in': fields.Datetime.now(),
            'check_out': fields.Datetime.now() + timedelta(hours=8),
            'status': 'present',
        })

        # Create record for Bob
        att_bob = self.env['dayflow.attendance'].create({
            'employee_id': self.emp_b.id,
            'date': fields.Date.today(),
            'check_in': fields.Datetime.now(),
            'check_out': fields.Datetime.now() + timedelta(hours=8),
            'status': 'present',
        })

        # When Bob queries attendance records
        bob_visible_records = self.env['dayflow.attendance'].with_user(self.user_employee_b).search([])
        
        self.assertIn(att_bob, bob_visible_records, "Bob should see his own attendance.")
        self.assertNotIn(att_alice, bob_visible_records, "Bob must NOT be able to see Alice's attendance.")

    def test_07_admin_can_see_all_attendance(self):
        """Test 7: Admin user has visibility over all employee attendances."""
        att_alice = self.env['dayflow.attendance'].create({
            'employee_id': self.emp_a.id,
            'date': fields.Date.today(),
            'check_in': fields.Datetime.now(),
        })
        att_bob = self.env['dayflow.attendance'].create({
            'employee_id': self.emp_b.id,
            'date': fields.Date.today(),
            'check_in': fields.Datetime.now(),
        })

        admin_records = self.env['dayflow.attendance'].with_user(self.user_admin).search([])
        self.assertIn(att_alice, admin_records, "Admin must see Alice's attendance.")
        self.assertIn(att_bob, admin_records, "Admin must see Bob's attendance.")

    def test_08_hr_can_see_permitted_attendance(self):
        """Test 8: HR Officer has full visibility over all employee attendances."""
        att_alice = self.env['dayflow.attendance'].create({
            'employee_id': self.emp_a.id,
            'date': fields.Date.today(),
            'check_in': fields.Datetime.now(),
        })
        att_bob = self.env['dayflow.attendance'].create({
            'employee_id': self.emp_b.id,
            'date': fields.Date.today(),
            'check_in': fields.Datetime.now(),
        })

        hr_records = self.env['dayflow.attendance'].with_user(self.user_hr).search([])
        self.assertIn(att_alice, hr_records, "HR Officer must see Alice's attendance.")
        self.assertIn(att_bob, hr_records, "HR Officer must see Bob's attendance.")

    def test_09_daily_filtering(self):
        """Test 9: Daily attendance search filtering and statistics."""
        today = fields.Date.today()
        yesterday = today - timedelta(days=1)

        # Today's attendance
        att_today = self.env['dayflow.attendance'].create({
            'employee_id': self.emp_a.id,
            'date': today,
            'check_in': datetime.now(),
            'status': 'present',
        })

        # Yesterday's attendance
        att_yesterday = self.env['dayflow.attendance'].create({
            'employee_id': self.emp_a.id,
            'date': yesterday,
            'check_in': datetime.now() - timedelta(days=1),
            'status': 'present',
        })

        daily_results = self.env['dayflow.attendance'].search([('date', '=', today)])
        self.assertIn(att_today, daily_results)
        self.assertNotIn(att_yesterday, daily_results)

        stats = self.env['dayflow.attendance'].get_daily_attendance_stats(today)
        self.assertGreaterEqual(stats['total_present'], 1)

    def test_10_weekly_filtering(self):
        """Test 10: Weekly attendance search filtering and aggregations."""
        today = fields.Date.today()
        start_of_week = today - timedelta(days=today.weekday())
        end_of_week = start_of_week + timedelta(days=6)
        two_weeks_ago = today - timedelta(days=14)

        # Current week attendance
        att_this_week = self.env['dayflow.attendance'].create({
            'employee_id': self.emp_a.id,
            'date': start_of_week,
            'check_in': fields.Datetime.now(),
            'status': 'present',
        })

        # Old attendance
        att_old = self.env['dayflow.attendance'].create({
            'employee_id': self.emp_a.id,
            'date': two_weeks_ago,
            'check_in': fields.Datetime.now() - timedelta(days=14),
            'status': 'present',
        })

        weekly_results = self.env['dayflow.attendance'].search([
            ('date', '>=', start_of_week),
            ('date', '<=', end_of_week),
        ])
        self.assertIn(att_this_week, weekly_results)
        self.assertNotIn(att_old, weekly_results)

        weekly_stats = self.env['dayflow.attendance'].get_weekly_attendance_stats(start_of_week, end_of_week)
        self.assertGreaterEqual(weekly_stats['total_records'], 1)

    def test_11_payroll_data_reliability(self):
        """Test 11: Payroll data export helper returns reliable summary for downstream calculation."""
        date_from = fields.Date.from_string('2026-08-01')
        date_to = fields.Date.from_string('2026-08-05')

        # Day 1: Present (8.0 hrs, 0 overtime)
        self.env['dayflow.attendance'].create({
            'employee_id': self.emp_a.id,
            'date': fields.Date.from_string('2026-08-01'),
            'check_in': datetime(2026, 8, 1, 9, 0, 0),
            'check_out': datetime(2026, 8, 1, 17, 0, 0),
            'status': 'present',
        })

        # Day 2: Present with Overtime (10.0 hrs, 2.0 overtime)
        self.env['dayflow.attendance'].create({
            'employee_id': self.emp_a.id,
            'date': fields.Date.from_string('2026-08-02'),
            'check_in': datetime(2026, 8, 2, 9, 0, 0),
            'check_out': datetime(2026, 8, 2, 19, 0, 0),
            'status': 'present',
        })

        # Day 3: Half-Day (4.0 hrs)
        self.env['dayflow.attendance'].create({
            'employee_id': self.emp_a.id,
            'date': fields.Date.from_string('2026-08-03'),
            'check_in': datetime(2026, 8, 3, 9, 0, 0),
            'check_out': datetime(2026, 8, 3, 13, 0, 0),
            'status': 'half_day',
        })

        # Day 4: Leave (0 hrs)
        self.env['dayflow.attendance'].create({
            'employee_id': self.emp_a.id,
            'date': fields.Date.from_string('2026-08-04'),
            'check_in': datetime(2026, 8, 4, 9, 0, 0),
            'status': 'leave',
        })

        # Day 5: Absent (0 hrs)
        self.env['dayflow.attendance'].create({
            'employee_id': self.emp_a.id,
            'date': fields.Date.from_string('2026-08-05'),
            'check_in': datetime(2026, 8, 5, 9, 0, 0),
            'status': 'absent',
        })

        summary = self.env['dayflow.attendance'].get_payroll_attendance_summary(
            self.emp_a.id, date_from, date_to
        )

        self.assertEqual(summary['total_records'], 5)
        self.assertEqual(summary['present_days'], 2)
        self.assertEqual(summary['half_days'], 1)
        self.assertEqual(summary['leave_days'], 1)
        self.assertEqual(summary['absent_days'], 1)
        self.assertEqual(summary['effective_worked_days'], 2.5)
        self.assertAlmostEqual(summary['total_worked_hours'], 22.0, delta=0.01)
        self.assertAlmostEqual(summary['total_extra_hours'], 2.0, delta=0.01)
        self.assertEqual(summary['unpaid_deduction_days'], 1.5)
