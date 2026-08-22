# dayflow_employee — Module Documentation

## Overview

`dayflow_employee` is the **Person 2** module of the Dayflow HRMS team. It provides:

- Employee management (cards, list, search)
- Employee profile with tabs: Work Info / Private Info / Salary Info / Security
- Personal & job information
- Bank details (Account, IFSC, PAN, UAN)
- Salary structure with configurable components
- PF and Professional Tax calculations
- Role-based access control (Employee / HR Officer / HR Manager)

---

## Module Structure

```
custom_addons/dayflow_employee/
├── __init__.py
├── __manifest__.py
├── models/
│   ├── __init__.py
│   ├── employee.py          # Extends hr.employee with Dayflow fields
│   └── salary.py            # dayflow.salary.structure & dayflow.salary.component
├── views/
│   ├── employee_views.xml   # Kanban, List, Search, Menus
│   ├── profile_views.xml    # Profile form + My Profile self-service form
│   └── salary_views.xml     # Salary structure form/list + component templates
├── security/
│   ├── security.xml         # Groups + Record Rules
│   └── ir.model.access.csv  # Model-level ACL
├── data/
│   └── salary_data.xml      # Employee code sequence + component templates
├── static/src/css/
│   └── employee.css         # Kanban card & salary UI styles
└── tests/
    ├── __init__.py
    └── test_employee.py     # Full security + calculation test suite
```

---

## Dependencies

| Dependency | Reason |
|---|---|
| `dayflow_core` | Core authentication, base configuration |
| `hr` | Standard Odoo employee model (`hr.employee`) |
| `mail` | Chatter/tracking on employee and salary records |

---

## Security Groups

| Group | XML ID | Access Level |
|---|---|---|
| Employee | `group_dayflow_employee` | Read own profile, edit permitted fields only |
| HR Officer | `group_dayflow_hr_officer` | Read all employees and salaries |
| HR Manager | `group_dayflow_hr_manager` | Full CRUD on all employee and salary records |

### Record Rules

| Rule | Applies To | Effect |
|---|---|---|
| Employee reads own | `hr.employee` (Employee group) | Domain: `user_id = uid` |
| HR Officer reads all | `hr.employee` (HR Officer group) | Domain: `True` |
| HR Manager full | `hr.employee` (HR Manager group) | Full CRUD |
| Employee reads own salary | `dayflow.salary.structure` | Domain: `employee_id.user_id = uid` |
| HR Manager full salary | `dayflow.salary.structure` | Full CRUD |

### Employee-Editable Fields (self-service)

Employees can only write these fields on **their own** record:
- `private_street`, `private_street2`, `private_city`, `private_state_id`, `private_zip`, `private_country_id`
- `mobile_phone`
- `personal_email`
- `image_1920` (profile picture)

Any attempt to write other fields raises `AccessError`.

---

## Models

### `hr.employee` (extended)

| Field | Type | Description |
|---|---|---|
| `dayflow_employee_code` | Char | Auto-generated (`EMP/0001`) via `ir.sequence` |
| `date_of_joining` | Date | Official joining date |
| `personal_email` | Char | Personal (non-work) email |
| `nationality_id` | Many2one `res.country` | Nationality |
| `bank_account_number` | Char | Bank account number |
| `bank_name` | Char | Bank name |
| `bank_ifsc_code` | Char | IFSC code |
| `pan_number` | Char | PAN |
| `uan_number` | Char | UAN for PF |
| `salary_structure_id` | Many2one `dayflow.salary.structure` | Active salary structure |
| `monthly_wage` | Monetary (computed) | From salary structure |
| `yearly_wage` | Monetary (computed) | `monthly_wage × 12` |

### `dayflow.salary.structure`

| Field | Type | Description |
|---|---|---|
| `employee_id` | Many2one `hr.employee` | Owner employee |
| `wage` | Monetary | Gross monthly wage |
| `yearly_wage` | Monetary (computed) | `wage × 12` |
| `working_days` | Integer | Default 26 |
| `working_hours` | Float | Default 8.0 |
| `pf_rate` | Float | Default 12% |
| `professional_tax` | Monetary | Default ₹200 |
| `component_ids` | One2many | Salary components |
| `total_earnings` | Monetary (computed) | Sum of earning components |
| `pf_contribution` | Monetary (computed) | `basic × pf_rate%` |
| `net_salary` | Monetary (computed) | `total_earnings − pf − pt` |

### `dayflow.salary.component`

| Calculation Type | Formula |
|---|---|
| `fixed` | `amount = rate` |
| `percentage` | `amount = wage × rate / 100` |
| `percentage_of_component` | `amount = base_component.amount × rate / 100` |

---

## Salary Calculation Example

**Wage = ₹50,000**

| Component | Calculation | Amount |
|---|---|---|
| Basic Salary | 50% of Wage | ₹25,000 |
| HRA | 25% of Wage | ₹12,500 |
| Standard Allowance | Fixed | ₹1,500 |
| Performance Bonus | 10% of Wage | ₹5,000 |
| LTA | 8.33% of Wage | ₹4,165 |
| **Total Earnings** | | **₹48,165** |
| PF (12% of Basic) | | ₹3,000 |
| Professional Tax | Fixed | ₹200 |
| **Net Take-Home** | | **₹44,965** |

---

## Integration Points

Other Dayflow modules can integrate using:

```python
# Attendance → link to employee
employee_id = fields.Many2one('hr.employee', ...)

# Time-off → link to employee  
employee_id = fields.Many2one('hr.employee', ...)

# Core → identify logged-in employee
employee = request.env['hr.employee'].search([('user_id', '=', request.uid)], limit=1)
```

---

## Running Tests

```bash
# Run all dayflow_employee tests
python odoo-bin -d <database> --test-tags dayflow_employee --stop-after-init

# Run only security tests
python odoo-bin -d <database> --test-tags dayflow --stop-after-init
```

---

## Installation

1. Place `dayflow_employee/` in your `custom_addons/` directory
2. Ensure `dayflow_core` is installed first
3. Update Apps list and install **Dayflow Employee**

```bash
python odoo-bin -d <database> -i dayflow_employee --stop-after-init
```
