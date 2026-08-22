# -*- coding: utf-8 -*-
"""
Dayflow Attendance Model
========================
Provides complete attendance management for Dayflow HRMS:
- Daily/weekly attendance tracking
- Check-in / Check-out with duration and overtime calculation
- Status management (Present, Absent, Half-day, Leave)
- Role-based views for Employees and HR/Admin
- Payroll integration interfaces
- Multi-tier validation against duplicate active check-ins and invalid check-outs
"""

from datetime import datetime, time, timedelta
from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError


class DayflowAttendance(models.Model):
    """
    Dayflow Attendance Record
    Stores employee daily check-in, check-out, duration, overtime, and status.
    """
    _name = 'dayflow.attendance'
    _description = 'Dayflow Attendance'
    _order = 'check_in desc, id desc'
    _rec_name = 'display_name'

    # ── Core Fields ──────────────────────────────────────────────────────────
    employee_id = fields.Many2one(
        'hr.employee',
        string='Employee',
        required=True,
        index=True,
        ondelete='cascade',
        default=lambda self: self._default_employee_id(),
        help='The employee whose attendance is being recorded.',
    )

    user_id = fields.Many2one(
        'res.users',
        string='Related User',
        related='employee_id.user_id',
        store=True,
        index=True,
        readonly=True,
        help='User linked to this employee profile.',
    )

    date = fields.Date(
        string='Date',
        required=True,
        index=True,
        default=fields.Date.context_today,
        help='The attendance date.',
    )

    check_in = fields.Datetime(
        string='Check In',
        required=True,
        index=True,
        default=fields.Datetime.now,
        help='Timestamp when the employee checked in.',
    )

    check_out = fields.Datetime(
        string='Check Out',
        index=True,
        help='Timestamp when the employee checked out.',
    )

    worked_hours = fields.Float(
        string='Work Hours',
        digits=(16, 2),
        compute='_compute_worked_hours',
        store=True,
        readonly=True,
        help='Total duration of work in hours for this session.',
    )

    extra_hours = fields.Float(
        string='Extra Hours',
        digits=(16, 2),
        compute='_compute_extra_hours',
        store=True,
        readonly=True,
        help='Overtime hours worked beyond standard daily hours.',
    )

    status = fields.Selection(
        [
            ('present', 'Present'),
            ('absent', 'Absent'),
            ('half_day', 'Half-day'),
            ('leave', 'Leave'),
        ],
        string='Status',
        required=True,
        default='present',
        index=True,
        help='Attendance status: Present, Absent, Half-day, or Leave.',
    )

    standard_hours = fields.Float(
        string='Standard Daily Hours',
        default=8.0,
        digits=(16, 2),
        help='Baseline work hours expected per day (default 8.0 hrs).',
    )

    # ── Relational / Organizational Fields ────────────────────────────────────
    department_id = fields.Many2one(
        'hr.department',
        string='Department',
        related='employee_id.department_id',
        store=True,
        index=True,
        readonly=True,
    )

    company_id = fields.Many2one(
        'res.company',
        string='Company',
        required=True,
        default=lambda self: self.env.company,
        index=True,
    )

    notes = fields.Text(
        string='Notes / Reason',
        help='Optional remarks regarding this attendance record.',
    )

    active = fields.Boolean(
        string='Active',
        default=True,
    )

    # ── Computed Helpers for UI ──────────────────────────────────────────────
    display_name = fields.Char(
        string='Display Name',
        compute='_compute_display_name',
        store=False,
    )

    is_current_user = fields.Boolean(
        string='Is Current User Record',
        compute='_compute_is_current_user',
        store=False,
    )

    is_checked_in = fields.Boolean(
        string='Currently Checked In',
        compute='_compute_is_checked_in',
        search='_search_is_checked_in',
        store=False,
    )

    # ── Default Helpers ──────────────────────────────────────────────────────
    @api.model
    def _default_employee_id(self):
        """Retrieve the employee associated with the current logged-in user."""
        return self.env['hr.employee'].search([('user_id', '=', self.env.uid)], limit=1)

    # ── Computations ─────────────────────────────────────────────────────────
    @api.depends('employee_id.name', 'date', 'check_in')
    def _compute_display_name(self):
        for record in self:
            emp_name = record.employee_id.name or _('Unknown Employee')
            att_date = record.date or (record.check_in.date() if record.check_in else fields.Date.today())
            record.display_name = f"{emp_name} - {att_date}"

    @api.depends('check_in', 'check_out')
    def _compute_worked_hours(self):
        for record in self:
            if record.check_in and record.check_out:
                delta = record.check_out - record.check_in
                # Convert total seconds to fractional hours
                hours = delta.total_seconds() / 3600.0
                record.worked_hours = max(0.0, round(hours, 2))
            else:
                record.worked_hours = 0.0

    @api.depends('worked_hours', 'standard_hours', 'status')
    def _compute_extra_hours(self):
        for record in self:
            if record.status in ['present', 'half_day'] and record.worked_hours > record.standard_hours:
                overtime = record.worked_hours - record.standard_hours
                record.extra_hours = max(0.0, round(overtime, 2))
            else:
                record.extra_hours = 0.0

    @api.depends('employee_id')
    def _compute_is_current_user(self):
        current_employee = self.env['hr.employee'].search([('user_id', '=', self.env.uid)], limit=1)
        for record in self:
            record.is_current_user = bool(current_employee and record.employee_id.id == current_employee.id)

    @api.depends('check_in', 'check_out')
    def _compute_is_checked_in(self):
        for record in self:
            record.is_checked_in = bool(record.check_in and not record.check_out)

    def _search_is_checked_in(self, operator, value):
        if operator not in ['=', '!=']:
            raise NotImplementedError(_("Unsupported search operator %s for is_checked_in") % operator)
        is_true = (value is True and operator == '=') or (value is False and operator == '!=')
        if is_true:
            return [('check_in', '!=', False), ('check_out', '=', False)]
        else:
            return ['|', ('check_in', '=', False), ('check_out', '!=', False)]

    # ── Constraints & Validations ────────────────────────────────────────────
    @api.constrains('check_in', 'check_out')
    def _check_validity(self):
        for record in self:
            if record.check_in and record.check_out:
                if record.check_out < record.check_in:
                    raise ValidationError(
                        _("Check-Out time (%s) cannot be earlier than Check-In time (%s).")
                        % (record.check_out, record.check_in)
                    )

    @api.constrains('employee_id', 'check_in', 'check_out')
    def _check_no_duplicate_active_checkin(self):
        """Ensure an employee cannot have multiple open (active) check-ins."""
        for record in self:
            if not record.check_out:
                active_records = self.search([
                    ('employee_id', '=', record.employee_id.id),
                    ('check_out', '=', False),
                    ('id', '!=', record.id),
                ])
                if active_records:
                    raise ValidationError(
                        _("Employee '%s' already has an active check-in session (Started at %s). "
                          "Please check out before initiating a new check-in.")
                        % (record.employee_id.name, active_records[0].check_in)
                    )

    @api.constrains('employee_id', 'date', 'check_in', 'check_out')
    def _check_no_overlapping_attendances(self):
        """Prevent overlapping attendance periods for the same employee."""
        for record in self:
            if record.check_in and record.check_out:
                domain = [
                    ('id', '!=', record.id),
                    ('employee_id', '=', record.employee_id.id),
                    ('check_in', '<', record.check_out),
                    ('check_out', '>', record.check_in),
                ]
                overlapping = self.search(domain, limit=1)
                if overlapping:
                    raise ValidationError(
                        _("Cannot create overlapping attendance records for employee '%s'. "
                          "Conflict with attendance from %s to %s.")
                        % (record.employee_id.name, overlapping.check_in, overlapping.check_out)
                    )

    # ── Business Actions ─────────────────────────────────────────────────────
    @api.model
    def action_check_in(self, employee_id=None):
        """
        Record a check-in for the specified employee (or current user's employee).
        Validates that no active session is open.
        """
        if not employee_id:
            employee = self.env['hr.employee'].search([('user_id', '=', self.env.uid)], limit=1)
            if not employee:
                raise UserError(_("No employee record linked to the current user (%s).") % self.env.user.name)
        else:
            employee = self.env['hr.employee'].browse(employee_id)
            if not employee.exists():
                raise UserError(_("Specified employee does not exist."))

        # Check for existing active check-in
        active_attendance = self.search([
            ('employee_id', '=', employee.id),
            ('check_out', '=', False),
        ], limit=1)

        if active_attendance:
            raise ValidationError(
                _("Employee '%s' is already checked in since %s.")
                % (employee.name, active_attendance.check_in.strftime('%Y-%m-%d %H:%M:%S'))
            )

        now = fields.Datetime.now()
        attendance = self.create({
            'employee_id': employee.id,
            'date': fields.Date.context_today(self),
            'check_in': now,
            'status': 'present',
        })

        # Synchronize core user state if field exists
        if hasattr(self.env.user, 'dayflow_attendance_state'):
            if employee.user_id and employee.user_id.id == self.env.uid:
                self.env.user.sudo().write({
                    'dayflow_attendance_state': 'checked_in',
                    'dayflow_last_check_in': now,
                })

        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Dayflow Attendance'),
                'message': _('Checked in successfully at %s') % now.strftime('%H:%M:%S'),
                'type': 'success',
                'sticky': False,
            }
        }

    @api.model
    def action_check_out(self, employee_id=None):
        """
        Record a check-out for the specified employee (or current user's employee).
        Validates that an active check-in exists.
        """
        if not employee_id:
            employee = self.env['hr.employee'].search([('user_id', '=', self.env.uid)], limit=1)
            if not employee:
                raise UserError(_("No employee record linked to the current user (%s).") % self.env.user.name)
        else:
            employee = self.env['hr.employee'].browse(employee_id)
            if not employee.exists():
                raise UserError(_("Specified employee does not exist."))

        # Find open attendance
        active_attendance = self.search([
            ('employee_id', '=', employee.id),
            ('check_out', '=', False),
        ], order='check_in desc', limit=1)

        if not active_attendance:
            raise ValidationError(
                _("No active check-in record found for '%s'. You must check in first before checking out.")
                % employee.name
            )

        now = fields.Datetime.now()
        active_attendance.write({
            'check_out': now,
        })

        # Synchronize core user state if field exists
        if hasattr(self.env.user, 'dayflow_attendance_state'):
            if employee.user_id and employee.user_id.id == self.env.uid:
                self.env.user.sudo().write({
                    'dayflow_attendance_state': 'checked_out',
                })

        worked = active_attendance.worked_hours
        extra = active_attendance.extra_hours
        msg = _('Checked out at %s. Worked: %s hrs') % (now.strftime('%H:%M:%S'), worked)
        if extra > 0:
            msg += _(' (Overtime: +%s hrs)') % extra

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

    def action_set_present(self):
        self.write({'status': 'present'})

    def action_set_absent(self):
        self.write({'status': 'absent'})

    def action_set_half_day(self):
        self.write({'status': 'half_day'})

    def action_set_leave(self):
        self.write({'status': 'leave'})

    def action_manual_check_out(self):
        """Button action on the attendance form to check out the record."""
        self.ensure_one()
        if self.check_out:
            raise UserError(_("This attendance record is already checked out at %s.") % self.check_out)
        self.write({'check_out': fields.Datetime.now()})

    # ── Payroll & Reporting Integration API ───────────────────────────────────
    @api.model
    def get_payroll_attendance_summary(self, employee_id, date_from, date_to):
        """
        Exposes reliable attendance metrics for payroll / salary calculation modules.
        Returns aggregate metrics for the given employee within the specified date range.
        """
        domain = [
            ('employee_id', '=', employee_id),
            ('date', '>=', date_from),
            ('date', '<=', date_to),
        ]
        attendances = self.search(domain)

        total_records = len(attendances)
        present_count = len(attendances.filtered(lambda a: a.status == 'present'))
        half_day_count = len(attendances.filtered(lambda a: a.status == 'half_day'))
        leave_count = len(attendances.filtered(lambda a: a.status == 'leave'))
        absent_count = len(attendances.filtered(lambda a: a.status == 'absent'))

        total_worked_hours = sum(attendances.mapped('worked_hours'))
        total_extra_hours = sum(attendances.mapped('extra_hours'))

        # Effective paid days formula: Present (1.0) + Half-Day (0.5)
        effective_worked_days = present_count + (0.5 * half_day_count)

        return {
            'employee_id': employee_id,
            'date_from': date_from,
            'date_to': date_to,
            'total_records': total_records,
            'present_days': present_count,
            'half_days': half_day_count,
            'leave_days': leave_count,
            'absent_days': absent_count,
            'effective_worked_days': effective_worked_days,
            'total_worked_hours': round(total_worked_hours, 2),
            'total_extra_hours': round(total_extra_hours, 2),
            'unpaid_deduction_days': absent_count + (0.5 * half_day_count),
        }

    @api.model
    def get_daily_attendance_stats(self, target_date=None):
        """Aggregated stats for the daily attendance overview."""
        if not target_date:
            target_date = fields.Date.context_today(self)

        records = self.search([('date', '=', target_date)])
        return {
            'date': target_date,
            'total_checked_in': len(records.filtered(lambda r: not r.check_out)),
            'total_present': len(records.filtered(lambda r: r.status == 'present')),
            'total_half_day': len(records.filtered(lambda r: r.status == 'half_day')),
            'total_leave': len(records.filtered(lambda r: r.status == 'leave')),
            'total_absent': len(records.filtered(lambda r: r.status == 'absent')),
            'total_hours': round(sum(records.mapped('worked_hours')), 2),
        }

    @api.model
    def get_weekly_attendance_stats(self, start_date=None, end_date=None):
        """Aggregated stats for weekly attendance overview."""
        today = fields.Date.context_today(self)
        if not start_date:
            # Beginning of current week (Monday)
            start_date = today - timedelta(days=today.weekday())
        if not end_date:
            # End of current week (Sunday)
            end_date = start_date + timedelta(days=6)

        records = self.search([
            ('date', '>=', start_date),
            ('date', '<=', end_date),
        ])

        return {
            'start_date': start_date,
            'end_date': end_date,
            'total_records': len(records),
            'total_worked_hours': round(sum(records.mapped('worked_hours')), 2),
            'total_extra_hours': round(sum(records.mapped('extra_hours')), 2),
            'unique_employees_present': len(records.filtered(lambda r: r.status in ['present', 'half_day']).mapped('employee_id')),
        }


class DayflowEmployeeAttendance(models.Model):
    """
    Extends hr.employee to integrate Dayflow attendance records and live state.
    """
    _inherit = 'hr.employee'

    dayflow_attendance_ids = fields.One2many(
        'dayflow.attendance',
        'employee_id',
        string='Dayflow Attendance Records',
        help='Linked Dayflow attendance history.',
    )

    dayflow_attendance_state = fields.Selection(
        [
            ('checked_out', 'Checked Out'),
            ('checked_in', 'Checked In'),
        ],
        string='Attendance State',
        compute='_compute_dayflow_attendance_state',
        help='Live attendance status indicator.',
    )

    last_dayflow_attendance_id = fields.Many2one(
        'dayflow.attendance',
        string='Last Attendance Record',
        compute='_compute_dayflow_attendance_state',
    )

    today_worked_hours = fields.Float(
        string="Today's Work Hours",
        compute='_compute_today_attendance_hours',
        digits=(16, 2),
    )

    today_extra_hours = fields.Float(
        string="Today's Extra Hours",
        compute='_compute_today_attendance_hours',
        digits=(16, 2),
    )

    @api.depends('dayflow_attendance_ids', 'dayflow_attendance_ids.check_out')
    def _compute_dayflow_attendance_state(self):
        for employee in self:
            last_attendance = self.env['dayflow.attendance'].search([
                ('employee_id', '=', employee.id),
            ], order='check_in desc, id desc', limit=1)

            employee.last_dayflow_attendance_id = last_attendance
            if last_attendance and not last_attendance.check_out:
                employee.dayflow_attendance_state = 'checked_in'
            else:
                employee.dayflow_attendance_state = 'checked_out'

    def _compute_today_attendance_hours(self):
        today = fields.Date.context_today(self)
        for employee in self:
            today_records = self.env['dayflow.attendance'].search([
                ('employee_id', '=', employee.id),
                ('date', '=', today),
            ])
            employee.today_worked_hours = round(sum(today_records.mapped('worked_hours')), 2)
            employee.today_extra_hours = round(sum(today_records.mapped('extra_hours')), 2)

    def action_employee_check_in(self):
        """Action button on employee form to check in."""
        self.ensure_one()
        return self.env['dayflow.attendance'].action_check_in(employee_id=self.id)

    def action_employee_check_out(self):
        """Action button on employee form to check out."""
        self.ensure_one()
        return self.env['dayflow.attendance'].action_check_out(employee_id=self.id)
