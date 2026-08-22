"""
Dayflow Employee Module — Test Suite
=====================================
Tests cover:
  1. Admin can view and edit any employee
  2. HR Officer can view employees but not edit
  3. Employee sees only their own profile
  4. Employee cannot edit restricted fields
  5. Employee cannot access another employee's salary
  6. Salary calculations: fixed, percentage, percentage_of_component
  7. PF and professional tax computation
  8. Wage constraint: fixed components must not exceed wage
"""

from odoo.tests.common import TransactionCase, tagged
from odoo.exceptions import AccessError, ValidationError


@tagged('dayflow', 'dayflow_employee', 'post_install', '-at_install')
class TestDayflowEmployeeSecurity(TransactionCase):
    """Security and access-control tests."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()

        # Groups
        cls.group_employee = cls.env.ref('dayflow_employee.group_dayflow_employee')
        cls.group_hr_officer = cls.env.ref('dayflow_employee.group_dayflow_hr_officer')
        cls.group_hr_manager = cls.env.ref('dayflow_employee.group_dayflow_hr_manager')

        # Users
        cls.user_admin = cls.env.ref('base.user_admin')

        cls.user_hr_manager = cls.env['res.users'].create({
            'name': 'HR Manager Test',
            'login': 'test_hr_manager@dayflow.test',
            'email': 'test_hr_manager@dayflow.test',
            'groups_id': [(6, 0, [cls.group_hr_manager.id])],
        })

        cls.user_hr_officer = cls.env['res.users'].create({
            'name': 'HR Officer Test',
            'login': 'test_hr_officer@dayflow.test',
            'email': 'test_hr_officer@dayflow.test',
            'groups_id': [(6, 0, [cls.group_hr_officer.id])],
        })

        cls.user_employee_1 = cls.env['res.users'].create({
            'name': 'Employee One',
            'login': 'emp1@dayflow.test',
            'email': 'emp1@dayflow.test',
            'groups_id': [(6, 0, [cls.group_employee.id])],
        })

        cls.user_employee_2 = cls.env['res.users'].create({
            'name': 'Employee Two',
            'login': 'emp2@dayflow.test',
            'email': 'emp2@dayflow.test',
            'groups_id': [(6, 0, [cls.group_employee.id])],
        })

        # Employee records
        cls.employee_1 = cls.env['hr.employee'].create({
            'name': 'Employee One',
            'user_id': cls.user_employee_1.id,
            'work_email': 'emp1@dayflow.test',
            'mobile_phone': '9000000001',
        })

        cls.employee_2 = cls.env['hr.employee'].create({
            'name': 'Employee Two',
            'user_id': cls.user_employee_2.id,
            'work_email': 'emp2@dayflow.test',
            'mobile_phone': '9000000002',
        })

        # Salary structure for employee_1
        cls.salary_1 = cls.env['dayflow.salary.structure'].create({
            'name': 'Standard',
            'employee_id': cls.employee_1.id,
            'wage': 50000.0,
            'pf_rate': 12.0,
            'professional_tax': 200.0,
        })

    # ── Admin tests ────────────────────────────────────────────────────────────

    def test_admin_can_view_all_employees(self):
        """Admin should be able to read all employee records."""
        employees = self.env['hr.employee'].sudo(self.user_admin.id).search([])
        self.assertIn(self.employee_1, employees)
        self.assertIn(self.employee_2, employees)

    def test_admin_can_edit_employee(self):
        """Admin should be able to write to any employee field."""
        self.employee_1.sudo(self.user_admin.id).write({'mobile_phone': '9999999999'})
        self.assertEqual(self.employee_1.mobile_phone, '9999999999')

    # ── HR Manager tests ───────────────────────────────────────────────────────

    def test_hr_manager_can_edit_salary(self):
        """HR Manager should be able to update a salary structure."""
        self.salary_1.sudo(self.user_hr_manager.id).write({'wage': 60000.0})
        self.assertEqual(self.salary_1.wage, 60000.0)
        # Reset
        self.salary_1.write({'wage': 50000.0})

    # ── HR Officer tests ───────────────────────────────────────────────────────

    def test_hr_officer_can_read_employees(self):
        """HR Officer should be able to read all employee records."""
        employees = self.env['hr.employee'].sudo(self.user_hr_officer.id).search([])
        self.assertIn(self.employee_1, employees)

    def test_hr_officer_cannot_write_salary(self):
        """HR Officer should NOT be able to modify salary structures."""
        with self.assertRaises(AccessError):
            self.salary_1.sudo(self.user_hr_officer.id).write({'wage': 70000.0})

    # ── Employee self-service tests ────────────────────────────────────────────

    def test_employee_sees_only_own_record(self):
        """Employee should only find their own hr.employee record."""
        result = self.env['hr.employee'].sudo(self.user_employee_1.id).search([])
        self.assertIn(self.employee_1, result)
        self.assertNotIn(self.employee_2, result)

    def test_employee_can_edit_permitted_fields(self):
        """Employee should be able to edit address and mobile."""
        self.employee_1.sudo(self.user_employee_1.id).write({
            'mobile_phone': '9111111111',
            'personal_email': 'personal@test.com',
        })
        self.assertEqual(self.employee_1.mobile_phone, '9111111111')

    def test_employee_cannot_edit_restricted_fields(self):
        """Employee should NOT be able to edit restricted fields like job_id."""
        with self.assertRaises(AccessError):
            self.employee_1.sudo(self.user_employee_1.id).write({
                'name': 'Hacked Name',
            })

    def test_employee_cannot_edit_another_employee(self):
        """Employee should NOT be able to edit another employee's record."""
        with self.assertRaises(AccessError):
            self.employee_2.sudo(self.user_employee_1.id).write({
                'mobile_phone': '9222222222',
            })

    def test_employee_cannot_access_another_salary(self):
        """Employee should NOT be able to read another employee's salary."""
        # salary_1 belongs to employee_1; employee_2 should not see it
        salary_visible = self.env['dayflow.salary.structure'].sudo(
            self.user_employee_2.id
        ).search([('id', '=', self.salary_1.id)])
        self.assertFalse(salary_visible)

    def test_employee_can_read_own_salary(self):
        """Employee should be able to read their own salary structure."""
        salary_visible = self.env['dayflow.salary.structure'].sudo(
            self.user_employee_1.id
        ).search([('id', '=', self.salary_1.id)])
        self.assertTrue(salary_visible)


@tagged('dayflow', 'dayflow_employee', 'post_install', '-at_install')
class TestDayflowSalaryCalculations(TransactionCase):
    """Salary component calculation tests."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()

        cls.employee = cls.env['hr.employee'].create({
            'name': 'Calculation Test Employee',
            'work_email': 'calc@dayflow.test',
        })

        cls.structure = cls.env['dayflow.salary.structure'].create({
            'name': 'Test Structure',
            'employee_id': cls.employee.id,
            'wage': 50000.0,
            'pf_rate': 12.0,
            'professional_tax': 200.0,
        })

    def _create_component(self, **kwargs):
        return self.env['dayflow.salary.component'].create({
            'structure_id': self.structure.id,
            **kwargs,
        })

    # ── Fixed calculation ──────────────────────────────────────────────────────

    def test_fixed_component(self):
        """Fixed component: amount == rate."""
        comp = self._create_component(
            name='Fixed Test',
            code='FIXED_TEST',
            calculation_type='fixed',
            rate=5000.0,
        )
        self.assertAlmostEqual(comp.amount, 5000.0, places=2)

    # ── Percentage of wage ─────────────────────────────────────────────────────

    def test_percentage_of_wage(self):
        """50% of 50000 wage = 25000."""
        comp = self._create_component(
            name='Basic Test',
            code='BASIC_TEST',
            calculation_type='percentage',
            rate=50.0,
            is_basic=True,
        )
        self.assertAlmostEqual(comp.amount, 25000.0, places=2)

    # ── Percentage of another component ────────────────────────────────────────

    def test_percentage_of_component(self):
        """HRA = 50% of Basic (25000) = 12500."""
        basic = self._create_component(
            name='Basic',
            code='BASIC2',
            calculation_type='percentage',
            rate=50.0,
            is_basic=False,  # second structure, no is_basic uniqueness issue
        )
        hra = self._create_component(
            name='HRA',
            code='HRA2',
            calculation_type='percentage_of_component',
            rate=50.0,
            base_component_id=basic.id,
        )
        self.assertAlmostEqual(basic.amount, 25000.0, places=2)
        self.assertAlmostEqual(hra.amount, 12500.0, places=2)

    # ── PF calculation ─────────────────────────────────────────────────────────

    def test_pf_contribution(self):
        """PF = 12% of Basic. With Basic = 25000 → PF = 3000."""
        # Clear existing components
        self.structure.component_ids.unlink()
        basic = self._create_component(
            name='Basic Salary',
            code='BASIC_PF',
            calculation_type='percentage',
            rate=50.0,
            is_basic=True,
        )
        self.structure._compute_totals()
        expected_pf = 25000.0 * 0.12
        self.assertAlmostEqual(self.structure.pf_contribution, expected_pf, places=2)

    # ── Net salary ─────────────────────────────────────────────────────────────

    def test_net_salary(self):
        """Net = Total Earnings − PF − Professional Tax."""
        self.structure.component_ids.unlink()
        self._create_component(
            name='Basic Salary',
            code='BASIC_NET',
            calculation_type='percentage',
            rate=50.0,
            is_basic=True,
        )
        self.structure._compute_totals()
        # Basic = 25000, PF = 3000, PT = 200 → Net = 21800
        expected_net = 25000.0 - (25000.0 * 0.12) - 200.0
        self.assertAlmostEqual(self.structure.net_salary, expected_net, places=2)

    # ── Wage constraint ────────────────────────────────────────────────────────

    def test_fixed_components_exceed_wage_raises(self):
        """Creating fixed components exceeding wage should raise ValidationError."""
        self.structure.component_ids.unlink()
        with self.assertRaises(ValidationError):
            self.env['dayflow.salary.component'].create({
                'structure_id': self.structure.id,
                'name': 'Huge Fixed',
                'code': 'HUGE',
                'calculation_type': 'fixed',
                'rate': 99999.0,
            })

    # ── Yearly wage ────────────────────────────────────────────────────────────

    def test_yearly_wage(self):
        """Yearly wage = wage × 12."""
        self.assertAlmostEqual(self.structure.yearly_wage, 50000.0 * 12, places=2)

    # ── Single basic constraint ────────────────────────────────────────────────

    def test_single_basic_constraint(self):
        """Only one component can be is_basic=True per structure."""
        self.structure.component_ids.unlink()
        self._create_component(
            name='Basic 1',
            code='B1',
            calculation_type='fixed',
            rate=10000.0,
            is_basic=True,
        )
        with self.assertRaises(ValidationError):
            self._create_component(
                name='Basic 2',
                code='B2',
                calculation_type='fixed',
                rate=5000.0,
                is_basic=True,
            )
