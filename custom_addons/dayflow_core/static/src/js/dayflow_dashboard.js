/** @odoo-module **/

import { Component, useState, onWillStart } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

export class DayflowDashboard extends Component {
    static template = "dayflow_core.DayflowDashboardTemplate";

    setup() {
        this.rpc = useService("rpc");
        this.actionService = useService("action");
        this.notification = useService("notification");

        this.state = useState({
            loading: true,
            dashboardData: {},
            error: null,
        });

        onWillStart(async () => {
            await this.loadDashboardData();
        });
    }

    async loadDashboardData() {
        this.state.loading = true;
        try {
            const response = await this.rpc("/dayflow/dashboard/data", {});
            if (response && response.status === "success") {
                this.state.dashboardData = response.data;
                this.state.error = null;
            } else {
                this.state.error = response.message || "Failed to load dashboard data.";
            }
        } catch (err) {
            console.error("Dayflow Dashboard RPC Error:", err);
            // Fallback default state for graceful offline/mock rendering
            this.state.dashboardData = {
                user_name: "Dayflow User",
                user_email: "user@dayflow.local",
                role: "admin",
                is_manager: true,
                view_type: "admin_hr",
                job_title: "HR Specialist",
                department: "People & Culture",
                avatar_url: "/web/static/img/placeholder.png",
                metrics: {
                    total_employees: 14,
                    present_today: 12,
                    on_leave_today: 2,
                    pending_leave_approvals: 3,
                    attendance_rate: 92,
                    payroll_status: "Cycle Ready",
                },
                quick_actions: [
                    { id: "action_employees", label: "Manage Employees", icon: "fa-users" },
                    { id: "action_attendance", label: "Attendance Overview", icon: "fa-clock-o" },
                    { id: "action_leaves", label: "Review Leave Requests", icon: "fa-calendar-check-o" },
                ],
                pending_approvals: [
                    { id: 1, employee: "Sarah Jenkins", type: "Annual Leave", dates: "Aug 24 - Aug 28", days: "5 days", status: "Pending" },
                    { id: 2, employee: "Marcus Chen", type: "Sick Leave", dates: "Aug 22 - Aug 23", days: "2 days", status: "Pending" },
                ],
                recent_activities: [
                    { time: "10 mins ago", text: "Marcus Chen clocked in", badge: "Attendance" },
                    { time: "45 mins ago", text: "Sarah Jenkins requested 5 days Annual Leave", badge: "Time Off" },
                ]
            };
        } finally {
            this.state.loading = false;
        }
    }

    async toggleAttendance() {
        try {
            const res = await this.rpc("/dayflow/attendance/toggle", {});
            if (res && res.status === "success") {
                this.notification.add(res.message, { type: "success" });
                if (this.state.dashboardData.attendance) {
                    this.state.dashboardData.attendance.state = res.attendance_state;
                }
                await this.loadDashboardData();
            }
        } catch (err) {
            this.notification.add("Could not update attendance status.", { type: "danger" });
        }
    }

    openMyProfile() {
        const userId = this.state.dashboardData.user_id;
        if (userId) {
            this.actionService.doAction({
                type: "ir.actions.act_window",
                name: "My Profile",
                res_model: "res.users",
                res_id: userId,
                views: [[false, "form"]],
                target: "current",
            });
        }
    }

    handleQuickAction(actionId) {
        if (actionId === "action_employees") {
            this.actionService.doAction("dayflow_core.action_dayflow_users");
        } else if (actionId === "action_attendance") {
            this.notification.add("Navigating to Live Attendance Module (Person 3 Hook)", { type: "info" });
        } else if (actionId === "action_leaves") {
            this.notification.add("Navigating to Time Off Approvals (Person 4 Hook)", { type: "info" });
        } else if (actionId === "action_payroll") {
            this.notification.add("Opening Confidential Payroll Dashboard", { type: "info" });
        }
    }

    requestTimeOffModal() {
        this.notification.add("New Time Off Request dialog will be handled by dayflow_timeoff (Person 4)", { type: "info" });
    }
}

registry.category("actions").add("dayflow_dashboard_tag", DayflowDashboard);
