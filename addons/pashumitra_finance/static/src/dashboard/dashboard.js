/** @odoo-module **/

import { Component, onWillStart, proxy } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

export class PashumitraFinanceDashboard extends Component {
    static template = "pashumitra_finance.Dashboard";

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
            this.state.data = await this.orm.call("pashumitra.finance.dashboard", "get_dashboard_data", []);
        } catch (err) {
            this.state.error = err?.message || "Unable to load finance dashboard.";
        } finally {
            this.state.loading = false;
        }
    }

    openAction(resModel, name, domain = [], viewMode = "list,form") {
        this.action.doAction({
            type: "ir.actions.act_window",
            name,
            res_model: resModel,
            view_mode: viewMode,
            views: viewMode.split(",").map((v) => [false, v.trim()]),
            domain,
        });
    }
}

registry.category("actions").add("pashumitra_finance.dashboard", PashumitraFinanceDashboard);
