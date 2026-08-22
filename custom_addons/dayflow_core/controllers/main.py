# -*- coding: utf-8 -*-
from odoo import http, _
from odoo.http import request
import logging

_logger = logging.getLogger(__name__)


class DayflowCoreController(http.Controller):

    @http.route('/dayflow/dashboard/data', type='json', auth='user', methods=['POST'])
    def get_dashboard_data(self, **kwargs):
        """Fetch live dashboard telemetry and metrics for current authenticated user."""
        try:
            user = request.env.user
            data = user.get_dayflow_dashboard_data()
            return {
                'status': 'success',
                'data': data,
            }
        except Exception as e:
            _logger.error("Error fetching Dayflow dashboard data: %s", str(e))
            return {
                'status': 'error',
                'message': str(e),
            }

    @http.route('/dayflow/attendance/toggle', type='json', auth='user', methods=['POST'])
    def toggle_attendance(self, **kwargs):
        """Toggle quick attendance check-in/check-out from dashboard UI."""
        try:
            user = request.env.user
            user.action_toggle_dayflow_attendance()
            return {
                'status': 'success',
                'attendance_state': user.dayflow_attendance_state,
                'message': _('Attendance status updated successfully.')
            }
        except Exception as e:
            _logger.error("Error updating attendance status: %s", str(e))
            return {
                'status': 'error',
                'message': str(e),
            }

    @http.route('/dayflow/my/profile', type='http', auth='user')
    def redirect_my_profile(self, **kwargs):
        """Redirect authenticated user directly to their Dayflow profile."""
        action = request.env.user.action_open_my_profile()
        action_id = action.get('id', False)
        return request.redirect(f'/web#id={request.env.user.id}&model=res.users&view_type=form')
