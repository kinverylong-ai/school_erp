(function () {
    function is_restricted_accountant() {
        return (
            window.frappe &&
            frappe.user_roles &&
            (frappe.user_roles.includes("Accounts User") ||
                frappe.user_roles.includes("Accounts Manager")) &&
            !frappe.user_roles.includes("System Manager")
        );
    }

    function guard_workspace_show() {
        if (
            window.frappe &&
            frappe.views &&
            frappe.views.Workspace &&
            !frappe.views.Workspace._school_erp_guarded
        ) {
            const orig_show = frappe.views.Workspace.prototype.show;
            frappe.views.Workspace.prototype.show = function () {
                const r = frappe.get_route ? frappe.get_route() : [];
                if (r && r[0] && r[0] !== "Workspaces") {
                    return;
                }
                return orig_show.apply(this, arguments);
            };
            frappe.views.Workspace._school_erp_guarded = true;
        }
    }

    function redirect_accountant() {
        guard_workspace_show();
        if (!is_restricted_accountant()) return;

        const path = window.location.pathname || "";
        const r = frappe.get_route ? frappe.get_route() : null;

        if (path.includes("/app/user") || (r && r[1] === "User")) {
            return;
        }

        const blocked_ws = [
            "Accounting",
            "Payables",
            "Receivables",
            "Financial Reports",
        ];
        const is_accounting =
            path === "/app" ||
            path === "/app/" ||
            path === "/app/accounting" ||
            path.startsWith("/app/accounting/") ||
            (r &&
                (r[0] === "accounting" ||
                    (r[0] === "Workspaces" && blocked_ws.includes(r[1])) ||
                    (r.length > 1 && r[1] === "Accounting")));

        if (is_accounting && frappe.set_route) {
            frappe.set_route("List", "Fees");
        }
    }

    function bind_hooks() {
        guard_workspace_show();
        if (
            window.frappe &&
            frappe.router &&
            typeof frappe.router.on === "function" &&
            !frappe.router._school_erp_acc_bound
        ) {
            frappe.router.on("change", redirect_accountant);
            frappe.router._school_erp_acc_bound = true;
        }
        redirect_accountant();
    }

    if (window.jQuery) {
        jQuery(document).on("startup app_ready", bind_hooks);
        jQuery(document).ready(bind_hooks);
    }
    bind_hooks();
    setTimeout(bind_hooks, 500);
    setTimeout(bind_hooks, 1500);
    setTimeout(bind_hooks, 3500);
})();
