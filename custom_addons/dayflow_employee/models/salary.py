"""
Dayflow Salary Models
=====================
Custom salary structure and component models specific to Dayflow HRMS.

Models:
- dayflow.salary.structure  : Salary header (wage, working days/hours, PF, PT)
- dayflow.salary.component  : Individual salary component line

Calculation types supported:
  - fixed      : A fixed monetary amount
  - percentage : Percentage of the base wage

Standard components seeded via data/salary_data.xml:
  Basic Salary, HRA, Standard Allowance, Performance Bonus, LTA, Fixed Allowance

Business rule:
  Total of all Fixed-type components must not exceed the defined wage.
"""

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class DayflowSalaryStructure(models.Model):
    """
    Salary structure assigned to a Dayflow employee.
    Stores the gross wage and all component lines.
    """
    _name = 'dayflow.salary.structure'
    _description = 'Dayflow Salary Structure'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    # ── Header ─────────────────────────────────────────────────────────────────
    name = fields.Char(
        string='Structure Name',
        required=True,
        tracking=True,
        default='Standard',
    )

    employee_id = fields.Many2one(
        'hr.employee',
        string='Employee',
        required=True,
        ondelete='cascade',
        index=True,
        tracking=True,
    )

    currency_id = fields.Many2one(
        'res.currency',
        string='Currency',
        default=lambda self: self.env.company.currency_id,
        required=True,
    )

    # ── Wage ───────────────────────────────────────────────────────────────────
    wage = fields.Monetary(
        string='Monthly Wage (Gross)',
        currency_field='currency_id',
        required=True,
        tracking=True,
        help='Total gross monthly wage (CTC basis for calculations)',
    )

    yearly_wage = fields.Monetary(
        string='Yearly Wage (CTC)',
        currency_field='currency_id',
        compute='_compute_yearly_wage',
        store=True,
        help='Annual cost-to-company (wage × 12)',
    )

    # ── Working schedule ───────────────────────────────────────────────────────
    working_days = fields.Integer(
        string='Working Days / Month',
        default=26,
        help='Number of working days per month used for daily rate calculation',
    )

    working_hours = fields.Float(
        string='Working Hours / Day',
        default=8.0,
        help='Standard working hours per day',
    )

    # ── Statutory deductions ───────────────────────────────────────────────────
    pf_rate = fields.Float(
        string='PF Rate (%)',
        default=12.0,
        help="Employee's share of Provident Fund contribution (% of Basic)",
    )

    professional_tax = fields.Monetary(
        string='Professional Tax',
        currency_field='currency_id',
        default=200.0,
        help='Fixed monthly professional tax deduction',
    )

    # ── Component lines ────────────────────────────────────────────────────────
    component_ids = fields.One2many(
        'dayflow.salary.component',
        'structure_id',
        string='Salary Components',
        copy=True,
    )

    # ── Computed totals ────────────────────────────────────────────────────────
    total_earnings = fields.Monetary(
        string='Total Earnings',
        currency_field='currency_id',
        compute='_compute_totals',
        store=True,
        help='Sum of all earning component amounts',
    )

    pf_contribution = fields.Monetary(
        string='PF Contribution',
        currency_field='currency_id',
        compute='_compute_totals',
        store=True,
        help="Employee PF = PF Rate % of Basic Salary component",
    )

    net_salary = fields.Monetary(
        string='Net Salary',
        currency_field='currency_id',
        compute='_compute_totals',
        store=True,
        help='Net take-home: Total Earnings − PF − Professional Tax',
    )

    active = fields.Boolean(default=True)

    state = fields.Selection(
        [
            ('draft', 'Draft'),
            ('confirmed', 'Confirmed'),
        ],
        string='Status',
        default='draft',
        tracking=True,
    )

    # ── Compute methods ────────────────────────────────────────────────────────
    @api.depends('wage')
    def _compute_yearly_wage(self):
        for rec in self:
            rec.yearly_wage = rec.wage * 12

    @api.depends('component_ids.amount', 'component_ids.component_type', 'pf_rate', 'professional_tax')
    def _compute_totals(self):
        for rec in self:
            basic_amount = 0.0
            total = 0.0
            for comp in rec.component_ids:
                if comp.component_type == 'earning':
                    total += comp.amount
                    if comp.is_basic:
                        basic_amount = comp.amount
            rec.total_earnings = total
            rec.pf_contribution = basic_amount * (rec.pf_rate / 100.0)
            rec.net_salary = total - rec.pf_contribution - rec.professional_tax

    # ── Constraints ────────────────────────────────────────────────────────────
    @api.constrains('wage', 'component_ids')
    def _check_components_not_exceed_wage(self):
        """
        Ensure that the sum of Fixed-type earning components does not
        exceed the defined wage.
        """
        for rec in self:
            fixed_total = sum(
                comp.amount
                for comp in rec.component_ids
                if comp.component_type == 'earning' and comp.calculation_type == 'fixed'
            )
            if fixed_total > rec.wage:
                raise ValidationError(
                    _(
                        "Total of fixed earning components (%(total)s) exceeds "
                        "the defined wage (%(wage)s). Please adjust the components.",
                        total=fixed_total,
                        wage=rec.wage,
                    )
                )

    # ── Actions ────────────────────────────────────────────────────────────────
    def action_confirm(self):
        self.write({'state': 'confirmed'})

    def action_reset_draft(self):
        self.write({'state': 'draft'})

    def action_compute_components(self):
        """Recompute all percentage-based component amounts based on current wage."""
        for rec in self:
            for comp in rec.component_ids:
                comp._compute_amount()

    # ── _sql_constraints ──────────────────────────────────────────────────────
    _sql_constraints = [
        (
            'unique_active_structure_per_employee',
            'UNIQUE(employee_id, active)',
            'An employee can only have one active salary structure.',
        ),
    ]


class DayflowSalaryComponent(models.Model):
    """
    A single line in a salary structure representing one earning or deduction.
    """
    _name = 'dayflow.salary.component'
    _description = 'Dayflow Salary Component'
    _order = 'sequence, id'

    structure_id = fields.Many2one(
        'dayflow.salary.structure',
        string='Salary Structure',
        required=True,
        ondelete='cascade',
        index=True,
    )

    sequence = fields.Integer(string='Sequence', default=10)

    name = fields.Char(
        string='Component Name',
        required=True,
    )

    code = fields.Char(
        string='Code',
        required=True,
        help='Short code used in calculations (e.g. BASIC, HRA)',
    )

    component_type = fields.Selection(
        [
            ('earning', 'Earning'),
            ('deduction', 'Deduction'),
        ],
        string='Type',
        required=True,
        default='earning',
    )

    calculation_type = fields.Selection(
        [
            ('fixed', 'Fixed Amount'),
            ('percentage', 'Percentage of Wage'),
            ('percentage_of_component', 'Percentage of Another Component'),
        ],
        string='Calculation',
        required=True,
        default='fixed',
    )

    rate = fields.Float(
        string='Rate / Amount',
        help=(
            'For Fixed: the fixed monetary amount. '
            'For Percentage: the % value (e.g. 50 for 50%). '
            'For Percentage of Component: the % of the base component.'
        ),
    )

    base_component_id = fields.Many2one(
        'dayflow.salary.component',
        string='Base Component',
        help='Used when Calculation = "Percentage of Another Component"',
        domain="[('structure_id', '=', structure_id), ('id', '!=', id)]",
    )

    amount = fields.Monetary(
        string='Amount',
        currency_field='currency_id',
        compute='_compute_amount',
        store=True,
        help='Computed monetary value of this component',
    )

    currency_id = fields.Many2one(
        related='structure_id.currency_id',
        readonly=True,
    )

    is_basic = fields.Boolean(
        string='Is Basic Salary',
        default=False,
        help='Mark this component as the Basic Salary for PF calculation',
    )

    description = fields.Text(string='Description')

    # ── Compute amount ────────────────────────────────────────────────────────
    @api.depends(
        'calculation_type', 'rate',
        'structure_id.wage',
        'base_component_id.amount',
    )
    def _compute_amount(self):
        for comp in self:
            wage = comp.structure_id.wage or 0.0
            if comp.calculation_type == 'fixed':
                comp.amount = comp.rate
            elif comp.calculation_type == 'percentage':
                comp.amount = wage * (comp.rate / 100.0)
            elif comp.calculation_type == 'percentage_of_component':
                base_amount = comp.base_component_id.amount if comp.base_component_id else 0.0
                comp.amount = base_amount * (comp.rate / 100.0)
            else:
                comp.amount = 0.0

    # ── Constraints ───────────────────────────────────────────────────────────
    @api.constrains('is_basic', 'structure_id')
    def _check_single_basic(self):
        for comp in self:
            if comp.is_basic:
                others = self.search([
                    ('structure_id', '=', comp.structure_id.id),
                    ('is_basic', '=', True),
                    ('id', '!=', comp.id),
                ])
                if others:
                    raise ValidationError(
                        _("Only one component can be marked as Basic Salary per structure.")
                    )


class DayflowSalaryComponentTemplate(models.Model):
    """
    Reusable salary component templates that can be applied to any structure.
    Seeded via data/salary_data.xml.
    """
    _name = 'dayflow.salary.component.template'
    _description = 'Dayflow Salary Component Template'
    _order = 'sequence, id'

    name = fields.Char(string='Component Name', required=True)
    code = fields.Char(string='Code', required=True)
    sequence = fields.Integer(default=10)
    component_type = fields.Selection(
        [('earning', 'Earning'), ('deduction', 'Deduction')],
        required=True,
        default='earning',
    )
    calculation_type = fields.Selection(
        [
            ('fixed', 'Fixed Amount'),
            ('percentage', 'Percentage of Wage'),
            ('percentage_of_component', 'Percentage of Another Component'),
        ],
        required=True,
        default='percentage',
    )
    default_rate = fields.Float(string='Default Rate', default=0.0)
    is_basic = fields.Boolean(default=False)
    description = fields.Text()
    active = fields.Boolean(default=True)
