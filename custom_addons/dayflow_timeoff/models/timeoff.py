from odoo import models, fields, api, exceptions
from datetime import timedelta

class DayflowTimeoffType(models.Model):
    _name = 'dayflow.timeoff.type'
    _description = 'Time-Off Type'

    name = fields.Char(string='Type Name', required=True)
    requires_allocation = fields.Boolean(string='Requires Allocation', default=True)


class DayflowTimeoffAllocation(models.Model):
    _name = 'dayflow.timeoff.allocation'
    _description = 'Time-Off Allocation'
    
    employee_id = fields.Many2one('hr.employee', string='Employee', required=True)
    leave_type_id = fields.Many2one('dayflow.timeoff.type', string='Leave Type', required=True)
    allocated_days = fields.Float(string='Allocated Days', required=True, default=0.0)
    
    used_days = fields.Float(string='Used Days', compute='_compute_used_days', store=False)
    remaining_days = fields.Float(string='Remaining Days', compute='_compute_remaining_days', store=False)

    @api.depends('employee_id', 'leave_type_id')
    def _compute_used_days(self):
        for record in self:
            requests = self.env['dayflow.timeoff.request'].search([
                ('employee_id', '=', record.employee_id.id),
                ('leave_type_id', '=', record.leave_type_id.id),
                ('state', '=', 'approved')
            ])
            record.used_days = sum(requests.mapped('duration'))

    @api.depends('allocated_days', 'used_days')
    def _compute_remaining_days(self):
        for record in self:
            record.remaining_days = record.allocated_days - record.used_days

    @api.constrains('employee_id', 'leave_type_id')
    def _check_unique_allocation(self):
        for record in self:
            domain = [
                ('employee_id', '=', record.employee_id.id),
                ('leave_type_id', '=', record.leave_type_id.id),
                ('id', '!=', record.id)
            ]
            if self.search_count(domain) > 0:
                raise exceptions.ValidationError("An allocation already exists for this leave type and employee.")


class DayflowTimeoffRequest(models.Model):
    _name = 'dayflow.timeoff.request'
    _description = 'Time-Off Request'
    
    employee_id = fields.Many2one('hr.employee', string='Employee', required=True, default=lambda self: self.env.user.employee_id)
    leave_type_id = fields.Many2one('dayflow.timeoff.type', string='Leave Type', required=True)
    start_date = fields.Date(string='Start Date', required=True)
    end_date = fields.Date(string='End Date', required=True)
    duration = fields.Float(string='Duration (Days)', compute='_compute_duration', store=True, readonly=False)
    remarks = fields.Text(string='Remarks')
    attachment = fields.Binary(string='Attachment')
    state = fields.Selection([
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected')
    ], string='Status', default='pending', tracking=True)
    admin_comment = fields.Text(string='Admin Comment')

    @api.depends('start_date', 'end_date')
    def _compute_duration(self):
        for record in self:
            if record.start_date and record.end_date:
                if record.start_date > record.end_date:
                    record.duration = 0.0
                else:
                    delta = record.end_date - record.start_date
                    record.duration = delta.days + 1
            else:
                record.duration = 0.0

    @api.constrains('start_date', 'end_date')
    def _check_dates(self):
        for record in self:
            if record.start_date and record.end_date and record.start_date > record.end_date:
                raise exceptions.ValidationError("End Date cannot be earlier than Start Date.")

    def action_approve(self):
        for record in self:
            if record.state != 'pending':
                continue
            
            if record.leave_type_id.requires_allocation:
                allocation = self.env['dayflow.timeoff.allocation'].search([
                    ('employee_id', '=', record.employee_id.id),
                    ('leave_type_id', '=', record.leave_type_id.id)
                ], limit=1)
                
                if not allocation or allocation.remaining_days < record.duration:
                    raise exceptions.ValidationError(f"Insufficient allocation for {record.leave_type_id.name}.")
            
            record.state = 'approved'

    def action_reject(self):
        for record in self:
            if record.state != 'pending':
                continue
            record.state = 'rejected'
