/** @odoo-module **/

import { Component, onWillStart, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

export class PashuMitraDashboard extends Component {
    static template = "pashumitra_billing.Dashboard";

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.state = useState({
            loading: true,
            data: {},
        });
        onWillStart(async () => {
            await this.loadData();
        });
    }

    async loadData() {
        this.state.loading = true;
        this.state.data = await this.orm.call("pashumitra.dashboard", "get_dashboard_data", []);
        this.state.loading = false;
    }

    get occupancyPct() {
        const d = this.state.data;
        if (!d.kennels_total) return 0;
        return Math.round((d.kennels_occupied / d.kennels_total) * 100);
    }

    get dogPct() {
        const d = this.state.data;
        if (!d.dogs_total) return 0;
        return Math.round((d.dogs_occupied / d.dogs_total) * 100);
    }

    get catPct() {
        const d = this.state.data;
        if (!d.cats_total) return 0;
        return Math.round((d.cats_occupied / d.cats_total) * 100);
    }

    formatMoney(val) {
        const sym = this.state.data.currency_symbol || "₹";
        const num = Number(val || 0).toLocaleString("en-IN", {
            maximumFractionDigits: 0,
        });
        return `${sym}${num}`;
    }

    openAction(xmlId) {
        this.action.doAction(xmlId);
    }

    openAppointment(apptId) {
        this.action.doAction({
            type: "ir.actions.act_window",
            res_model: "resource.booking",
            res_id: apptId,
            views: [[false, "form"]],
        });
    }
}

registry.category("actions").add("pashumitra_dashboard", PashuMitraDashboard);
