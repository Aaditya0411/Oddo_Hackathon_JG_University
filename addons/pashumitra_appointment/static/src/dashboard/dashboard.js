/** @odoo-module **/

import { Component, onWillStart, proxy } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

export class PashumitraAppointmentDashboard extends Component {
    static template = "pashumitra_appointment.Dashboard";

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.state = proxy({
            loading: true,
            error: null,
            data: null,
        });

        onWillStart(async () => {
            await this.loadData();
        });
    }

    async loadData() {
        this.state.loading = true;
        this.state.error = null;
        try {
            this.state.data = await this.orm.call("pashumitra.appointment.dashboard", "get_dashboard_data", []);
        } catch (err) {
            this.state.error = err?.message || "Unable to load appointment dashboard.";
        } finally {
            this.state.loading = false;
        }
    }

    openAppointments(name, domain = [], viewMode = "list,calendar,form") {
        this.action.doAction({
            type: "ir.actions.act_window",
            name,
            res_model: "pashumitra.appointment",
            view_mode: viewMode,
            views: viewMode.split(",").map((v) => [false, v.trim()]),
            domain,
        });
    }

    openRecord(resId, name) {
        this.action.doAction({
            type: "ir.actions.act_window",
            name,
            res_model: "pashumitra.appointment",
            res_id: resId,
            view_mode: "form",
            views: [[false, "form"]],
        });
    }

    get maxWorkload() {
        if (!this.state.data?.staff_workload?.length) {
            return 1;
        }
        return Math.max(...this.state.data.staff_workload.map((w) => w.count), 1);
    }

    workloadPct(count) {
        return Math.round((count / this.maxWorkload) * 100);
    }

    get stateBadgeClass() {
        return {
            draft: "text-bg-secondary",
            confirmed: "text-bg-info",
            checked_in: "text-bg-warning",
            in_progress: "text-bg-primary",
            completed: "text-bg-success",
            cancelled: "text-bg-dark",
            no_show: "text-bg-danger",
        };
    }
}

registry.category("actions").add("pashumitra_appointment.dashboard", PashumitraAppointmentDashboard);
