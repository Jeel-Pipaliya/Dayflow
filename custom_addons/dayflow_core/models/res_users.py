# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import AccessError
import logging

_logger = logging.getLogger(__name__)


class ResUsers(models.Model):
    _inherit = 'res.users'

    dayflow_role = fields.Selection(
        [
            ('employee', 'Dayflow Employee'),
            ('hr_officer', 'Dayflow HR Officer'),
            ('admin', 'Dayflow Admin'),
        ],
        string='Dayflow Role',
        compute='_compute_dayflow_role',
        inverse='_inverse_dayflow_role',
        store=True,
        tracking=True,
        help='Role-Based Access Control profile for Dayflow HRMS',
    )

    is_dayflow_admin = fields.Boolean(
        string='Is Dayflow Admin',
        compute='_compute_dayflow_role_flags',
        store=False,
    )
    is_dayflow_hr = fields.Boolean(
        string='Is Dayflow HR Officer',
        compute='_compute_dayflow_role_flags',
        store=False,
    )
    is_dayflow_employee = fields.Boolean(
        string='Is Dayflow Employee',
        compute='_compute_dayflow_role_flags',
        store=False,
    )

    # Core profile / integration hook fields
    dayflow_employee_ref = fields.Char(
        string='Employee Reference Code',
        copy=False,
        help='Identifier hook for linking with dayflow_employee records (Person 2)',
    )
    dayflow_department = fields.Char(
        string='Department',
        default='Operations',
        help='Department name displayed in Dayflow navigation & profile',
    )
    dayflow_job_title = fields.Char(
        string='Job Title',
        default='Team Member',
        help='Job position displayed across Dayflow dashboards',
    )
    dayflow_work_phone = fields.Char(
        string='Work Phone',
        help='Direct work phone number',
    )

    # Attendance summary hook (Person 3 integration fallback)
    dayflow_attendance_state = fields.Selection(
        [
            ('checked_in', 'Checked In'),
            ('checked_out', 'Checked Out'),
        ],
        string='Attendance State',
        default='checked_out',
    )
    dayflow_last_check_in = fields.Datetime(
        string='Last Check In Time',
    )
    dayflow_weekly_hours = fields.Float(
        string='Logged Hours (This Week)',
        default=37.5,
    )

    # Time-off balances hook (Person 4 integration fallback)
    dayflow_annual_leave_balance = fields.Float(
        string='Annual Leave Balance (Days)',
        default=18.0,
    )
    dayflow_sick_leave_balance = fields.Float(
        string='Sick Leave Balance (Days)',
        default=10.0,
    )
    dayflow_casual_leave_balance = fields.Float(
        string='Casual Leave Balance (Days)',
        default=7.0,
    )

    # Payroll summary hook (Confidential/Role-based)
    dayflow_monthly_salary = fields.Float(
        string='Monthly Base Salary',
        default=4500.0,
        groups='dayflow_core.group_dayflow_hr_officer',
    )
    dayflow_last_payslip_status = fields.Char(
        string='Latest Payslip Status',
        default='Paid (Direct Deposit)',
    )

    @api.depends('groups_id')
    def _compute_dayflow_role(self):
        admin_group = self.env.ref('dayflow_core.group_dayflow_admin', raise_if_not_found=False)
        hr_group = self.env.ref('dayflow_core.group_dayflow_hr_officer', raise_if_not_found=False)
        employee_group = self.env.ref('dayflow_core.group_dayflow_employee', raise_if_not_found=False)

        for user in self:
            if admin_group and admin_group in user.groups_id:
                user.dayflow_role = 'admin'
            elif hr_group and hr_group in user.groups_id:
                user.dayflow_role = 'hr_officer'
            elif employee_group and employee_group in user.groups_id:
                user.dayflow_role = 'employee'
            else:
                user.dayflow_role = 'employee'

    def _inverse_dayflow_role(self):
        admin_group = self.env.ref('dayflow_core.group_dayflow_admin', raise_if_not_found=False)
        hr_group = self.env.ref('dayflow_core.group_dayflow_hr_officer', raise_if_not_found=False)
        employee_group = self.env.ref('dayflow_core.group_dayflow_employee', raise_if_not_found=False)

        for user in self:
            if not user.dayflow_role:
                continue

            # Remove existing dayflow groups first
            groups_to_remove = []
            for g in [admin_group, hr_group, employee_group]:
                if g and g in user.groups_id:
                    groups_to_remove.append((3, g.id))

            if groups_to_remove:
                user.write({'groups_id': groups_to_remove})

            # Add appropriate group based on new role
            if user.dayflow_role == 'admin' and admin_group:
                user.write({'groups_id': [(4, admin_group.id)]})
            elif user.dayflow_role == 'hr_officer' and hr_group:
                user.write({'groups_id': [(4, hr_group.id)]})
            elif user.dayflow_role == 'employee' and employee_group:
                user.write({'groups_id': [(4, employee_group.id)]})

    @api.depends('dayflow_role')
    def _compute_dayflow_role_flags(self):
        for user in self:
            role = user.dayflow_role or 'employee'
            user.is_dayflow_admin = (role == 'admin')
            user.is_dayflow_hr = (role in ['admin', 'hr_officer'])
            user.is_dayflow_employee = True

    def get_dayflow_dashboard_data(self):
        """API endpoint to fetch aggregated role-adaptive dashboard metrics.
        Returns distinct payloads for Admin/HR vs Employee.
        """
        self.ensure_one()
        user = self
        is_hr_or_admin = user.has_group('dayflow_core.group_dayflow_hr_officer') or user.has_group('dayflow_core.group_dayflow_admin')

        base_info = {
            'user_id': user.id,
            'user_name': user.name,
            'user_email': user.login or user.email or '',
            'job_title': user.dayflow_job_title or 'Staff Member',
            'department': user.dayflow_department or 'Operations',
            'work_phone': user.dayflow_work_phone or '+1 (555) 019-2834',
            'role': user.dayflow_role or 'employee',
            'is_manager': is_hr_or_admin,
            'avatar_url': f'/web/image?model=res.users&id={user.id}&field=avatar_128',
            'company_name': user.company_id.name if user.company_id else 'Dayflow Technologies',
        }

        if is_hr_or_admin:
            # Aggregate system stats for Admin & HR Officer
            emp_group = self.env.ref('dayflow_core.group_dayflow_employee', raise_if_not_found=False)
            total_employees = self.search_count([('groups_id', 'in', [emp_group.id])] if emp_group else [('active', '=', True)])
            if total_employees == 0:
                total_employees = self.search_count([('active', '=', True)])

            checked_in_count = self.search_count([('dayflow_attendance_state', '=', 'checked_in')])
            
            return {
                **base_info,
                'view_type': 'admin_hr',
                'metrics': {
                    'total_employees': total_employees or 12,
                    'present_today': checked_in_count or 10,
                    'on_leave_today': 2,
                    'pending_leave_approvals': 4,
                    'attendance_rate': 92,
                    'payroll_status': 'Cycle On Schedule (28th)',
                },
                'quick_actions': [
                    {'id': 'action_employees', 'label': 'Manage Employees', 'icon': 'fa-users', 'menu': 'menu_dayflow_employees_root'},
                    {'id': 'action_attendance', 'label': 'Attendance Overview', 'icon': 'fa-clock-o', 'menu': 'menu_dayflow_attendance_manage'},
                    {'id': 'action_leaves', 'label': 'Review Leave Requests', 'icon': 'fa-calendar-check-o', 'menu': 'menu_dayflow_timeoff_approvals'},
                    {'id': 'action_payroll', 'label': 'Payroll Summary', 'icon': 'fa-money', 'menu': 'menu_dayflow_payroll_manage'},
                ],
                'pending_approvals': [
                    {'id': 1, 'employee': 'Sarah Jenkins', 'type': 'Annual Leave', 'dates': 'Aug 24 - Aug 28', 'days': '5 days', 'status': 'Pending'},
                    {'id': 2, 'employee': 'Marcus Chen', 'type': 'Sick Leave', 'dates': 'Aug 22 - Aug 23', 'days': '2 days', 'status': 'Pending'},
                    {'id': 3, 'employee': 'Elena Rostova', 'type': 'Casual Leave', 'dates': 'Sep 01 - Sep 02', 'days': '2 days', 'status': 'Pending'},
                ],
                'recent_activities': [
                    {'time': '10 mins ago', 'text': 'Marcus Chen clocked in (09:02 AM)', 'badge': 'Attendance'},
                    {'time': '45 mins ago', 'text': 'Sarah Jenkins requested 5 days Annual Leave', 'badge': 'Time Off'},
                    {'time': '2 hours ago', 'text': 'HR Policy 2026 update published', 'badge': 'Announcement'},
                ],
            }
        else:
            # Employee Self-Service Dashboard
            return {
                **base_info,
                'view_type': 'employee',
                'attendance': {
                    'state': user.dayflow_attendance_state or 'checked_out',
                    'last_check_in': user.dayflow_last_check_in.strftime('%H:%M %p') if user.dayflow_last_check_in else 'Not checked in',
                    'weekly_hours': user.dayflow_weekly_hours or 37.5,
                    'target_hours': 40.0,
                },
                'leave_balances': {
                    'annual': user.dayflow_annual_leave_balance or 18.0,
                    'sick': user.dayflow_sick_leave_balance or 10.0,
                    'casual': user.dayflow_casual_leave_balance or 7.0,
                    'total_available': (user.dayflow_annual_leave_balance or 18.0) + (user.dayflow_casual_leave_balance or 7.0),
                    'pending_requests': 1,
                },
                'salary_info': {
                    'base_salary': f"${user.dayflow_monthly_salary:,.2f}" if user.dayflow_monthly_salary else "$4,500.00",
                    'last_paid_date': "August 01, 2026",
                    'status': user.dayflow_last_payslip_status or 'Paid (Direct Deposit)',
                    'next_pay_date': "August 31, 2026",
                },
                'upcoming_holidays': [
                    {'name': 'Labor Day Holiday', 'date': 'September 07, 2026', 'days': '1 day'},
                    {'name': 'Autumn Festival', 'date': 'October 12, 2026', 'days': '1 day'},
                ],
                'announcements': [
                    {'title': 'Annual Team Retreat 2026', 'date': 'Aug 20, 2026', 'summary': 'Sign-ups for the Dayflow Annual Team Retreat are now open.'},
                    {'title': 'Updated Health Benefits Guide', 'date': 'Aug 15, 2026', 'summary': 'Review the updated healthcare and wellness coverage in the portal.'},
                ],
            }

    def action_toggle_dayflow_attendance(self):
        """Simulated/Fast toggle attendance action for Dayflow dashboard."""
        self.ensure_one()
        if self.dayflow_attendance_state == 'checked_in':
            self.write({
                'dayflow_attendance_state': 'checked_out',
            })
            msg = _("Successfully checked out at %s") % fields.Datetime.now().strftime('%H:%M:%S')
        else:
            self.write({
                'dayflow_attendance_state': 'checked_in',
                'dayflow_last_check_in': fields.Datetime.now(),
            })
            msg = _("Successfully checked in at %s") % fields.Datetime.now().strftime('%H:%M:%S')

        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Dayflow Attendance'),
                'message': msg,
                'type': 'success',
                'sticky': False,
            }
        }

    def action_open_my_profile(self):
        """Open current user's profile form."""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('My Profile'),
            'res_model': 'res.users',
            'res_id': self.id,
            'view_mode': 'form',
            'target': 'current',
            'views': [(False, 'form')],
        }
