/** @odoo-module **/

import { Component, onWillStart, proxy } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

// Extensible registry for Members 2, 3, and 4 to plug custom dashboard widgets.
export const pashumitraDashboardWidgetRegistry = registry.category("pashumitra_dashboard_widgets");

export class PashumitraDashboard extends Component {
    static template = "pashumitra_core.Dashboard";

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

    get extraWidgets() {
        return pashumitraDashboardWidgetRegistry.getAll();
    }

    async loadData() {
        this.state.loading = true;
        this.state.error = null;
        try {
            this.state.data = await this.orm.call("pashumitra.dashboard", "get_dashboard_data", []);
        } catch (err) {
            this.state.error = err?.message || "Unable to load dashboard data.";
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

    openRecord(resModel, resId, name) {
        this.action.doAction({
            type: "ir.actions.act_window",
            name,
            res_model: resModel,
            res_id: resId,
            view_mode: "form",
            views: [[false, "form"]],
        });
    }

    percent(value, total) {
        if (!total) {
            return 0;
        }
        return Math.round((value / total) * 100);
    }

    get stateBadgeClass() {
        return {
            new: "text-bg-info",
            contacted: "text-bg-warning",
            converted: "text-bg-success",
            lost: "text-bg-danger",
        };
    }
}

registry.category("actions").add("pashumitra_core.dashboard", PashumitraDashboard);
