"""
Dayflow Employee Model
======================
Extends the standard hr.employee model with Dayflow-specific fields:
- Personal information (DOB, nationality, gender, marital status, etc.)
- Bank details (Account No, Bank Name, IFSC, PAN, UAN)
- Job information (Employee Code, Date of Joining)
- Integration hooks for attendance and time-off modules

Security:
- Employees can only read/write their own permitted fields
- HR/Admin can read and write all fields
"""

from odoo import api, fields, models, _
from odoo.exceptions import AccessError, ValidationError


class DayflowEmployee(models.Model):
    """
    Extends hr.employee with Dayflow-specific profile fields.
    Uses Odoo's built-in employee model to avoid duplicating standard concepts.
    """
    _inherit = 'hr.employee'
    _description = 'Dayflow Employee'

    # ── Employee Code ──────────────────────────────────────────────────────────
    dayflow_employee_code = fields.Char(
        string='Employee Code',
        copy=False,
        index=True,
        help='Unique employee identifier within Dayflow HRMS',
    )

    # ── Date of Joining ────────────────────────────────────────────────────────
    date_of_joining = fields.Date(
        string='Date of Joining',
        help='The official date this employee joined the company',
    )

    # ── Personal Information ───────────────────────────────────────────────────
    personal_email = fields.Char(
        string='Personal Email',
        help='Personal (non-work) email address of the employee',
    )

    nationality_id = fields.Many2one(
        'res.country',
        string='Nationality',
        help='Country of nationality',
    )

    # gender is already on hr.employee – we use it directly
    # marital is already on hr.employee – we use it directly

    # ── Bank Details ───────────────────────────────────────────────────────────
    bank_account_number = fields.Char(
        string='Account Number',
        help='Bank account number for salary disbursement',
    )

    bank_name = fields.Char(
        string='Bank Name',
        help='Name of the bank where salary account is held',
    )

    bank_ifsc_code = fields.Char(
        string='IFSC Code',
        help='Indian Financial System Code of the bank branch',
    )

    pan_number = fields.Char(
        string='PAN',
        help='Permanent Account Number for tax purposes',
    )

    uan_number = fields.Char(
        string='UAN',
        help='Universal Account Number for PF (Provident Fund)',
    )

    # ── Salary relationship ────────────────────────────────────────────────────
    salary_structure_id = fields.Many2one(
        'dayflow.salary.structure',
        string='Salary Structure',
        help='Active salary structure assigned to this employee',
        ondelete='set null',
    )

    # ── Computed salary display fields ─────────────────────────────────────────
    monthly_wage = fields.Monetary(
        string='Monthly Wage',
        related='salary_structure_id.wage',
        currency_field='currency_id',
        readonly=True,
        store=False,
        help='Gross monthly wage from assigned salary structure',
    )

    yearly_wage = fields.Monetary(
        string='Yearly Wage (CTC)',
        related='salary_structure_id.yearly_wage',
        currency_field='currency_id',
        readonly=True,
        store=False,
        help='Annual cost-to-company',
    )

    currency_id = fields.Many2one(
        'res.currency',
        string='Currency',
        default=lambda self: self.env.company.currency_id,
        readonly=True,
    )

    # ── Integration hooks (used by attendance & time-off modules) ──────────────
    attendance_ids = fields.One2many(
        'hr.attendance',
        'employee_id',
        string='Attendance Records',
        readonly=True,
        help='Linked by dayflow_attendance module',
    )

    # ── Auto-generate employee code ────────────────────────────────────────────
    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get('dayflow_employee_code'):
                vals['dayflow_employee_code'] = self.env['ir.sequence'].next_by_code(
                    'dayflow.employee.code'
                ) or _('New')
        return super().create(vals_list)

    # ── Field-level write restrictions ────────────────────────────────────────
    # Fields that an employee is allowed to self-edit
    EMPLOYEE_EDITABLE_FIELDS = {
        'private_street',
        'private_street2',
        'private_city',
        'private_state_id',
        'private_zip',
        'private_country_id',
        'mobile_phone',
        'personal_email',
        'image_1920',   # profile picture
    }

    def write(self, vals):
        """
        Enforce field-level security:
        - Employees may only edit their own permitted fields.
        - HR / Admin may edit all fields.
        """
        is_hr_admin = (
            self.env.user.has_group('hr.group_hr_manager') or
            self.env.user.has_group('hr.group_hr_user')
        )
        if not is_hr_admin:
            # Check if the employee is editing their own record
            linked_employee = self.env.user.employee_id
            for record in self:
                if record.id != linked_employee.id:
                    raise AccessError(
                        _("You are not allowed to edit another employee's profile.")
                    )
            # Check if any restricted field is being written
            restricted_fields = set(vals.keys()) - self.EMPLOYEE_EDITABLE_FIELDS
            if restricted_fields:
                raise AccessError(
                    _(
                        "You are not allowed to modify the following fields: %s"
                    ) % ', '.join(restricted_fields)
                )
        return super().write(vals)

    # ── Name search helper for integration ────────────────────────────────────
    @api.model
    def _name_search(self, name, domain=None, operator='ilike', limit=100, order=None):
        domain = domain or []
        if name:
            domain = [
                '|',
                ('name', operator, name),
                ('dayflow_employee_code', operator, name),
            ] + domain
        return self._search(domain, limit=limit, order=order)


class DayflowEmployeePublic(models.Model):
    """
    Extends the public employee model for portal/employee self-service views.
    Mirrors fields from hr.employee.public so employees can read their own data.
    """
    _inherit = 'hr.employee.public'

    dayflow_employee_code = fields.Char(
        related='employee_id.dayflow_employee_code',
        string='Employee Code',
        readonly=True,
    )

    date_of_joining = fields.Date(
        related='employee_id.date_of_joining',
        string='Date of Joining',
        readonly=True,
    )

    monthly_wage = fields.Monetary(
        related='employee_id.monthly_wage',
        string='Monthly Wage',
        currency_field='currency_id',
        readonly=True,
    )

    currency_id = fields.Many2one(
        related='employee_id.currency_id',
        readonly=True,
    )
