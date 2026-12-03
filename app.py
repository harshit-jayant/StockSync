import calendar
import csv
import copy
import io
import json
import time
from datetime import date, datetime
from pathlib import Path

import streamlit as st
from auth_service import (
    AuthDatabaseError,
    AuthenticationError,
    AuthorizationError,
    LoginLockedError,
    authenticate_user,
    change_password,
    create_employee,
    get_active_user,
    list_audit_logs,
    list_stock_history,
    list_users,
    migrate_auth_schema,
    reset_employee_password,
    set_employee_active,
)
from cloud_services import (
    CloudStoreError,
    ConcurrentUpdateError,
    load_cloud_state,
)
from deployment_config import (
    DeploymentConfigurationError,
    load_runtime_configuration,
)
from inventory_persistence import (
    InventoryPersistenceError,
    load_local_inventory_state,
    save_inventory_and_audit,
)


ROOT = Path(__file__).resolve().parent
DATA_FILE = ROOT / "backend" / "inventory_data.json"
NAV_ITEMS = [
    "Dashboard", "Products", "Raw Materials", "Bill of Materials", "Production",
    "Purchases", "Suppliers", "Sales & Orders", "Customers",
    "Reports", "Employee Management", "Audit Logs", "AI Inventory Counting",
    "Settings",
]
EMPLOYEE_NAV_ITEMS = [
    "Dashboard", "View Inventory", "Search Products", "Categories",
    "Storage Locations", "Stock History",
]
NAV_ICONS = {
    "Dashboard": "⌂",
    "Products": " ",
    "Raw Materials": " ",
    "Bill of Materials": " ",
    "Production": " ",
    "Purchases": " ",
    "Suppliers": " ",
    "Sales & Orders": " ",
    "Customers": " ",
    "Reports": " ",
    "Employee Management": " ",
    "Audit Logs": " ",
    "AI Inventory Counting": " ",
    "View Inventory": " ",
    "Search Products": " ",
    "Categories": " ",
    "Storage Locations": " ",
    "Stock History": " ",
    "Settings": "⚙",
}
PRODUCT_CATEGORIES = [
    "PT & CU Wire/440V - Fans & Motors", "PT/440V Wire - Motors", "AL/440V Wire - Motors",
    "Submersible Pumps 440V Cu Wire", "Motor Start 250V PP Cu Wire",
]
SUPPLIERS = ["A.B.S. Enterprises", "Simcon Components"]
CUSTOMERS = [
    "Urban Outfitters", "Makers & Co.", "Bluebird Fashion", "Northstar Retail",
]


def build_products():
    rows = [
        ("Fan Capacitor 2.5 MFD (28X52)", "QHPCWC6002X5", PRODUCT_CATEGORIES[0], "60/600", 28, 20, 248, 40),
        ("Fan Capacitor 3.15 MFD (28X52)", "QHPCWC6003X1", PRODUCT_CATEGORIES[0], "60/600", 32, 23, 186, 30),
        ("Fan Capacitor 4.0 MFD (28X52)", "QHPCWC6004X0", PRODUCT_CATEGORIES[0], "60/600", 36, 26, 24, 35),
        ("Fan Capacitor 5.0 MFD (30X57)", "QHPPWS6005X0", PRODUCT_CATEGORIES[0], "50/300", 44, 32, 92, 25),
        ("Fan Capacitor 6.0 MFD (30X57)", "QHPPWS6006X0", PRODUCT_CATEGORIES[0], "50/300", 52, 38, 164, 30),
        ("Fan Capacitor 8.0 MFD (30X57)", "QHPPWS6008X0", PRODUCT_CATEGORIES[0], "50/300", 64, 46, 108, 25),
        ("Fan Capacitor 10 MFD (30X57)", "QHPPWS6010X0", PRODUCT_CATEGORIES[0], "50/300", 76, 55, 74, 20),
        ("Fan Capacitor 12.5 MFD (35X57)", "QHPPWS6012X5", PRODUCT_CATEGORIES[0], "50/300", 90, 65, 18, 20),
        ("Fan Capacitor 15 MFD (35X57)", "QHPPWS6015X0", PRODUCT_CATEGORIES[0], "50/300", 100, 100, 58, 20),
        ("Fan Capacitor 20 MFD (35X57)", "QHPPWS6020X0", PRODUCT_CATEGORIES[0], "50/300", 120, 86, 42, 15),
        ("Fan Capacitor 22.5 MFD (40X70)", "QHPPWC6022X5", PRODUCT_CATEGORIES[0], "25/150", 135, 97, 36, 15),
        ("Fan Capacitor 30 MFD (40X94)", "QHPPWC6030X0", PRODUCT_CATEGORIES[0], "25/125", 160, 115, 28, 12),
        ("Fan Capacitor 40 MFD (45X94)", "QHPPWC6035X0", PRODUCT_CATEGORIES[0], "25/100", 200, 144, 16, 10),
        ("Motor Capacitor 25 MFD (40X94)", "QHPPWC6025X0", PRODUCT_CATEGORIES[1], "25/100", 140, 101, 96, 20),
        ("Motor Capacitor 36 MFD (45X94)", "QHPPWC6036X0", PRODUCT_CATEGORIES[1], "25/100", 180, 130, 55, 15),
        ("Motor Capacitor 45 MFD (50X94)", "QHPPWC6045X0", PRODUCT_CATEGORIES[1], "25/100", 220, 158, 44, 15),
        ("Motor Capacitor 50 MFD (50X94)", "QHPPWC6050X0", PRODUCT_CATEGORIES[1], "25/100", 240, 173, 62, 15),
        ("Motor Capacitor 36 MFD (45X94)", "QHLEWC6036X0", PRODUCT_CATEGORIES[2], "25/100", 290, 209, 48, 15),
        ("Motor Capacitor 50 MFD (50X94)", "QHLEWC6050X0", PRODUCT_CATEGORIES[2], "25/100", 410, 295, 32, 10),
        ("Motor Capacitor 72 MFD (50X143)", "QHLEWC6072X0", PRODUCT_CATEGORIES[2], "25/100", 541, 389, 20, 8),
        ("Submersible Capacitor 25 MFD (35X94)", "QHPCWS5025X0", PRODUCT_CATEGORIES[3], "25/150", 105, 76, 120, 25),
        ("Submersible Capacitor 36 MFD (35X94)", "QHPCWS5036X0", PRODUCT_CATEGORIES[3], "25/150", 120, 86, 88, 20),
        ("Submersible Capacitor 45 MFD (40X94)", "QHPCWS5045X0", PRODUCT_CATEGORIES[3], "25/125", 150, 108, 64, 20),
        ("Submersible Capacitor 50 MFD (45X94)", "QHPCWS5050X0", PRODUCT_CATEGORIES[3], "25/100", 160, 144, 30, 15),
        ("Submersible Capacitor 60 MFD (45X94)", "QHPCWS5060X0", PRODUCT_CATEGORIES[3], "25/100", 200, 166, 42, 15),
        ("Submersible Capacitor 72 MFD (50X94)", "QHPCWS5072X0", PRODUCT_CATEGORIES[3], "25/100", 230, 202, 28, 12),
        ("Motor Start Capacitor 80/100 (60 MFD) (40X94)", "QHGPWS5060X0", PRODUCT_CATEGORIES[4], "25/150", 245, 176, 72, 20),
        ("Motor Start Capacitor 100/120 (75 MFD) (40X94)", "QHGPWS5075X0", PRODUCT_CATEGORIES[4], "25/150", 335, 241, 54, 15),
        ("Motor Start Capacitor 120/150 (90 MFD) (45X94)", "QHGPWS5090X0", PRODUCT_CATEGORIES[4], "25/100", 415, 299, 38, 12),
        ("Motor Start Capacitor 150/200 (105 MFD) (50X94)", "QHGPWS5105X0", PRODUCT_CATEGORIES[4], "25/100", 440, 317, 28, 10),
        ("Motor Start Capacitor 200/250 (120 MFD) (50X94)", "QHGPWS5120X0", PRODUCT_CATEGORIES[4], "25/100", 480, 346, 22, 10),
    ]
    return [
        {
            "id": index,
            "name": name,
            "sku": sku,
            "category": category,
            "packing": packing,
            "price": price,
            "cost": cost,
            "stock": stock,
            "min": minimum,
            "status": "Low Stock" if stock <= minimum else "In Stock",
        }
        for index, (name, sku, category, packing, price, cost, stock, minimum)
        in enumerate(rows, start=1)
    ]


def initial_state():
    return {
        "products": build_products(),
        "materials": [
            {"id": 1, "name": "Metallized Polypropylene Film", "sku": "RM-MPF-001", "unit": "roll", "stock": 520, "cost": 310, "reorder": 100, "supplier": "Simcon Components"},
            {"id": 2, "name": "PT / CU Lead Wire", "sku": "RM-WIRE-002", "unit": "roll", "stock": 340, "cost": 95, "reorder": 80, "supplier": "A.B.S. Enterprises"},
            {"id": 3, "name": "Aluminium Motor Housing", "sku": "RM-HSG-003", "unit": "pcs", "stock": 480, "cost": 18, "reorder": 120, "supplier": "A.B.S. Enterprises"},
            {"id": 4, "name": "Resin Sealant", "sku": "RM-RSN-004", "unit": "litre", "stock": 76, "cost": 240, "reorder": 100, "supplier": "Simcon Components"},
            {"id": 5, "name": "Printed Product Label", "sku": "RM-LBL-005", "unit": "pcs", "stock": 410, "cost": 28, "reorder": 100, "supplier": "Simcon Components"},
        ],
        "orders": [
            {"id": "SO-2024-1048", "customer": "Urban Outfitters", "date": "Nov 18, 2026", "amount": 48200, "status": "Processing", "items": 38},
            {"id": "SO-2024-1047", "customer": "Makers & Co.", "date": "Nov 17, 2026", "amount": 28600, "status": "Shipped", "items": 22},
            {"id": "SO-2024-1046", "customer": "Bluebird Fashion", "date": "Nov 16, 2026", "amount": 19450, "status": "Delivered", "items": 16},
        ],
        "expenses": [],
    }


def cloud_credentials():
    configuration = load_runtime_configuration()
    if not configuration.supabase_url or not configuration.service_role_key:
        raise DeploymentConfigurationError(
            "Cloud mode requires server-side Supabase URL and service-role key configuration."
        )
    return configuration.supabase_url, configuration.service_role_key


def storage_mode():
    try:
        configuration = load_runtime_configuration()
    except DeploymentConfigurationError as error:
        st.error(str(error))
        st.stop()
    if configuration.mode not in ("local", "cloud"):
        st.error(
            "App mode is not configured. Set STOCKSYNC_APP_MODE or [app].mode "
            "to 'local' or 'cloud'."
        )
        st.stop()
    if configuration.mode == "cloud":
        try:
            cloud_credentials()
        except DeploymentConfigurationError as error:
            st.error(str(error))
            st.stop()
    return configuration.mode


def load_state():
    state, _version = load_local_inventory_state(DATA_FILE, initial_state)
    return state


def money(value):
    rounded = int(round(float(value or 0)))
    digits = str(abs(rounded))
    if len(digits) > 3:
        groups = []
        prefix = digits[:-3]
        while prefix:
            groups.append(prefix[-2:])
            prefix = prefix[:-2]
        digits = ",".join(reversed(groups)) + "," + digits[-3:]
    return "₹{}{}".format("-" if rounded < 0 else "", digits)


def parse_date(value):
    if not value:
        return None
    try:
        return date.fromisoformat(value)
    except (TypeError, ValueError):
        try:
            return datetime.strptime(value, "%b %d, %Y").date()
        except (TypeError, ValueError):
            return None


def in_period(value, year, month):
    record_date = parse_date(value)
    return bool(
        record_date
        and record_date.year == year
        and (month is None or record_date.month == month)
    )


def to_csv(rows):
    if not rows:
        return ""
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=list(rows[0].keys()))
    writer.writeheader()
    writer.writerows(rows)
    return output.getvalue()


def persist_and_rerun():
    user = require_admin()
    before = st.session_state.get(
        "_inventory_saved_snapshot",
        copy.deepcopy(st.session_state.inventory_data),
    )
    mode = st.session_state.get("_inventory_storage_mode")
    try:
        version = save_inventory_and_audit(
            st.session_state.inventory_data,
            st.session_state.get("_inventory_data_version"),
            user["id"],
            before,
        )
    except ConcurrentUpdateError:
        if mode == "cloud":
            url, api_key = cloud_credentials()
            latest_data, latest_version = load_cloud_state(
                url, api_key, initial_state()
            )
        else:
            latest_data, latest_version = load_local_inventory_state(
                DATA_FILE, initial_state
            )
        st.session_state.inventory_data = latest_data
        st.session_state._inventory_data_version = latest_version
        st.session_state["_inventory_save_warning"] = (
            "Another session saved changes first. The latest inventory was loaded; "
            "please review and try your change again."
        )
        st.rerun()
    except (CloudStoreError, InventoryPersistenceError) as error:
        st.error(str(error))
        st.stop()
    st.session_state._inventory_data_version = version
    st.session_state._inventory_saved_snapshot = copy.deepcopy(
        st.session_state.inventory_data
    )
    st.rerun()


@st.dialog("Confirm deletion")
def confirm_delete(collection_key, record_id, description):
    require_admin()
    st.warning("Delete {}? This action cannot be undone.".format(description))
    confirm, cancel = st.columns(2)
    with confirm:
        if st.button("Delete", type="primary", key="confirm_record_delete"):
            records = st.session_state.inventory_data[collection_key]
            records[:] = [record for record in records if str(record["id"]) != str(record_id)]
            persist_and_rerun()
    with cancel:
        if st.button("Cancel", key="cancel_record_delete"):
            st.rerun()


def page_header(title, subtitle=""):
    st.markdown(
        """
        <div class="page-heading">
            <div class="page-kicker">STOCKSYNC <span>•</span> INVENTORY WORKSPACE</div>
            <h1>{}</h1>
            <p>{}</p>
        </div>
        """.format(title, subtitle),
        unsafe_allow_html=True,
    )


def metric_card(icon, label, value, caption):
    st.markdown(
        """
        <div class="metric-card">
            <div class="metric-card-heading">
                <span class="metric-icon">{}</span>
                <span class="metric-card-label">{}</span>
            </div>
            <div class="metric-card-value">{}</div>
            <div class="metric-card-caption">{}</div>
        </div>
        """.format(icon, label, value, caption),
        unsafe_allow_html=True,
    )


def searchable_rows(rows, fields, query):
    if not query:
        return rows
    term = query.casefold()
    return [
        row for row in rows
        if any(term in str(row.get(field, "")).casefold() for field in fields)
    ]


def clear_login_session():
    for key in (
        "_auth_user_id",
        "_auth_user",
        "_auth_remember",
        "_auth_last_activity",
    ):
        st.session_state.pop(key, None)


def login_page():
    columns = st.columns([1, 1.15, 1])
    with columns[1]:
        st.markdown(
            """
            <div style="text-align:center;padding:5vh 0 1.5rem">
                <div style="display:inline-grid;place-items:center;width:52px;height:52px;
                    border-radius:15px;background:#e6f1fc;color:#1d66aa;
                    font-size:26px;font-weight:800">S</div>
                <h1 style="margin:14px 0 4px;color:#173653">Welcome to StockSync</h1>
                <p style="margin:0;color:#71859b">Inventory Management System</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        show_password = st.checkbox("Show password", key="login_show_password")
        with st.form("stocksync_login"):
            email = st.text_input("Email / Username", autocomplete="username")
            password = st.text_input(
                "Password",
                type="default" if show_password else "password",
                autocomplete="current-password",
            )
            remember = st.checkbox("Remember me", help="Extends the idle timeout for this active app session.")
            submitted = st.form_submit_button(
                "Log in", type="primary", use_container_width=True
            )
        if submitted:
            if not email.strip() or not password:
                st.error("Enter your email and password.")
            else:
                with st.spinner("Signing in securely..."):
                    try:
                        user = authenticate_user(email, password)
                    except LoginLockedError as error:
                        st.error(str(error))
                    except AuthDatabaseError as error:
                        st.error(str(error))
                    else:
                        if user is None:
                            st.error("The email or password is incorrect, or this account is inactive.")
                        else:
                            st.session_state._auth_user_id = user["id"]
                            st.session_state._auth_user = user
                            st.session_state._auth_remember = remember
                            st.session_state._auth_last_activity = time.time()
                            st.rerun()
        st.markdown(
            """
            <div style="text-align:center;color:#71859b;margin-top:1.2rem">
                Forgot password? Employees should contact an administrator; administrators should contact the system operator.
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.caption(
            "First-time setup: create the owner account with "
            "`python bootstrap_admin.py --name \"Owner Name\" --email owner@company.com`."
        )


def require_current_user():
    user_id = st.session_state.get("_auth_user_id")
    if user_id is None:
        return None
    user = get_active_user(user_id)
    if user is None:
        clear_login_session()
        st.warning("Your account is inactive or no longer available. Please sign in again.")
        return None
    idle_seconds = 12 * 60 * 60 if st.session_state.get("_auth_remember") else 30 * 60
    last_activity = st.session_state.get("_auth_last_activity", 0)
    if time.time() - last_activity > idle_seconds:
        clear_login_session()
        st.warning("Your sign-in session expired. Please sign in again.")
        return None
    st.session_state._auth_user = user
    st.session_state._auth_last_activity = time.time()
    return user


def require_admin():
    user = get_active_user(st.session_state.get("_auth_user_id"))
    if user is None or user["role"] != "ADMIN":
        raise AuthorizationError("Administrator access is required for this operation.")
    return user


def password_change_page(user):
    page_header("Update your password", "A new password is required before continuing.")
    with st.form("required_password_change"):
        current_password = st.text_input("Temporary password", type="password")
        new_password = st.text_input("New password", type="password")
        confirmation = st.text_input("Confirm new password", type="password")
        submitted = st.form_submit_button("Update password", type="primary")
    if submitted:
        if new_password != confirmation:
            st.error("The new passwords do not match.")
        else:
            try:
                change_password(user["id"], current_password, new_password)
            except AuthenticationError as error:
                st.error(str(error))
            else:
                st.success("Password updated. Continue to your dashboard.")
                st.rerun()


def employee_dashboard(data):
    products = data["products"]
    materials = data["materials"]
    low_products = [item for item in products if item["stock"] <= item["min"]]
    low_materials = [
        item for item in materials if item["stock"] <= item["reorder"]
    ]
    page_header("Inventory Dashboard", "Read-only stock overview")
    metrics = [
        ("▦", "Finished products", len(products), "Product records"),
        ("◫", "Total product units", sum(int(item["stock"]) for item in products), "Available finished goods"),
        ("▤", "Raw material types", len(materials), "Distinct material records"),
        ("!", "Low-stock items", len(low_products) + len(low_materials), "At or below reorder level"),
    ]
    for column, metric in zip(st.columns(4), metrics):
        with column:
            metric_card(*metric)
    st.subheader("Items requiring attention")
    alerts = low_products + low_materials
    if alerts:
        st.dataframe(
            [
                {
                    "Item": item["name"],
                    "Part number": item["sku"],
                    "Available": item["stock"],
                    "Status": "Low Stock",
                }
                for item in alerts
            ],
            hide_index=True,
            width="stretch",
        )
    else:
        st.success("No products or materials are currently below their reorder levels.")


def categories_page(data):
    page_header("Product Categories", "View the categories assigned to finished products")
    categories = sorted({item["category"] for item in data["products"] if item.get("category")})
    st.dataframe(
        [{"Category": category} for category in categories],
        hide_index=True,
        width="stretch",
    )


def locations_page():
    page_header("Storage Locations", "Read-only view of configured inventory locations")
    st.info(
        "Storage locations are not yet represented in the current inventory data model."
    )


def stock_history_page(user):
    page_header("Stock History", "Recent saved changes to product and material quantities")
    history = list_stock_history(user["id"])
    if not history:
        st.info("No stock quantity changes have been recorded yet.")
        return
    st.dataframe(
        [
            {
                "Date": item["created_at"],
                "Record type": item["affected_type"].title(),
                "Record ID": item["affected_id"],
                "Previous quantity": item["details"].get("before"),
                "New quantity": item["details"].get("after"),
            }
            for item in history
        ],
        hide_index=True,
        width="stretch",
    )


def dashboard(data):
    products, materials, orders, expenses = (
        data["products"], data["materials"], data["orders"], data["expenses"]
    )
    page_header("Admin Dashboard", "Inventory and operations overview")
    record_years = {
        parsed.year
        for record in orders + expenses
        if (parsed := parse_date(record.get("date")))
    }
    years = sorted(record_years | {date.today().year}, reverse=True)
    filter_year, filter_month, _ = st.columns([1, 1.7, 3])
    with filter_year:
        year = st.selectbox("Year", years, index=0, key="dashboard_year")
    with filter_month:
        months = ["All months"] + [calendar.month_name[index] for index in range(1, 13)]
        month_label = st.selectbox("Month", months, key="dashboard_month")
    month = months.index(month_label) if month_label != "All months" else None

    filtered_orders = [
        order for order in orders if in_period(order.get("date"), year, month)
    ]
    filtered_expenses = [
        expense for expense in expenses if in_period(expense.get("date"), year, month)
    ]
    active_orders = [order for order in filtered_orders if order.get("status") != "Cancelled"]
    revenue = sum(float(order.get("amount", 0) or 0) for order in active_orders)
    expense_total = sum(float(item.get("amount", 0) or 0) for item in filtered_expenses)
    goods_value = sum(
        float(item.get("stock", 0) or 0) * float(item.get("cost", 0) or 0)
        for item in products
    )
    material_value = sum(
        float(item.get("stock", 0) or 0) * float(item.get("cost", 0) or 0)
        for item in materials
    )

    metrics = [
        ("▤", "Orders", len(active_orders), "Sales in selected period"),
        ("₹", "Revenue", money(revenue), "From active customer orders"),
        ("↗", "After Expenses", money(revenue - expense_total), "Revenue less recorded expenses"),
        ("▦", "Stock Value", money(goods_value + material_value), "Finished goods + materials"),
    ]
    for column, metric in zip(st.columns(4), metrics):
        with column:
            metric_card(*metric)

    left, right = st.columns([1.8, 1])
    with left, st.container(border=True):
        st.subheader("Revenue & Expenses")
        series = []
        period_count = calendar.monthrange(year, month)[1] if month else 12
        for index in range(period_count):
            label = str(index + 1) if month else calendar.month_abbr[index + 1]
            series.append({"Period": label, "Revenue": 0, "Expenses": 0})
        for record in active_orders:
            record_date = parse_date(record.get("date"))
            if record_date and record_date.year == year and (month is None or record_date.month == month):
                bucket = record_date.day - 1 if month else record_date.month - 1
                series[bucket]["Revenue"] += float(record.get("amount", 0) or 0)
        for record in filtered_expenses:
            record_date = parse_date(record.get("date"))
            if record_date:
                bucket = record_date.day - 1 if month else record_date.month - 1
                series[bucket]["Expenses"] += float(record.get("amount", 0) or 0)
        st.line_chart(series, x="Period", y=["Revenue", "Expenses"])

    with right, st.container(border=True):
        st.subheader("Inventory Overview")
        st.caption("Current stock value by type")
        total_value = goods_value + material_value
        st.metric("Finished goods", money(goods_value))
        st.progress(goods_value / total_value if total_value else 0)
        st.metric("Raw materials", money(material_value))
        st.progress(material_value / total_value if total_value else 0)

    lower_left, lower_right = st.columns([1.6, 1])
    with lower_left, st.container(border=True):
        st.subheader("Orders in Selected Period")
        st.caption("{} orders · selected year and month".format(len(filtered_orders)))
        if filtered_orders:
            st.dataframe(
                [
                    {
                        "Order": item["id"],
                        "Customer": item["customer"],
                        "Amount": money(item["amount"]),
                        "Status": item["status"],
                    }
                    for item in filtered_orders
                ],
                hide_index=True,
                width="stretch",
            )
        else:
            st.info("No orders for the selected period.")

    with lower_right, st.container(border=True):
        low_materials = [item for item in materials if item["stock"] <= item["reorder"]]
        low_products = [item for item in products if item["stock"] <= item["min"]]
        alerts = (low_materials + low_products)[:5]
        st.subheader("Stock Alerts")
        st.caption("{} items need attention".format(len(low_materials) + len(low_products)))
        for item in alerts:
            st.warning("{} · {} remaining".format(item["name"], item["stock"]))

    st.subheader("Revenue, Expenses & Remaining")
    st.caption("Selected period · remaining is revenue minus recorded expenses")
    totals = st.columns(3)
    totals[0].metric("Total Revenue", money(revenue))
    totals[1].metric("Recorded Expenses", money(expense_total))
    totals[2].metric("Revenue − Expenses", money(revenue - expense_total))
    categories = {}
    for expense in filtered_expenses:
        category = expense.get("category") or "Other"
        categories[category] = categories.get(category, 0) + float(expense.get("amount", 0) or 0)
    exp_left, exp_right = st.columns([1.8, 1])
    with exp_left:
        st.bar_chart(series, x="Period", y=["Revenue", "Expenses"])
    with exp_right, st.container(border=True):
        st.subheader("Expense Breakdown")
        st.caption("{} in selected period".format(money(expense_total)))
        if categories:
            for category, amount in categories.items():
                st.write("{} — {}".format(category, money(amount)))
                st.progress(amount / expense_total if expense_total else 0)
        else:
            st.info("No expenses recorded in this period.")
        with st.form("dashboard_add_expense"):
            category = st.selectbox(
                "Category",
                ["Raw Materials", "Manufacturing", "Packaging", "Transportation", "Employee", "Marketing", "Other"],
            )
            amount = st.number_input("Amount (₹)", min_value=0.01, step=100.0)
            expense_date = st.date_input("Date", value=date.today())
            if st.form_submit_button("Add Expense"):
                next_id = max([int(item.get("id", 0)) for item in expenses] + [0]) + 1
                expenses.append(
                    {
                        "id": next_id,
                        "category": category,
                        "amount": amount,
                        "date": expense_date.isoformat(),
                    }
                )
                persist_and_rerun()

        with st.expander("Edit or remove expense"):
            if not expenses:
                st.info("There are no recorded expenses to edit.")
            else:
                st.dataframe(
                    [
                        {
                            "Category": item.get("category", "Other"),
                            "Date": item.get("date", ""),
                            "Amount": money(item.get("amount", 0)),
                        }
                        for item in expenses
                    ],
                    hide_index=True,
                    width="stretch",
                )
                expense_id = st.selectbox(
                    "Expense to edit",
                    [item["id"] for item in expenses],
                    format_func=lambda item_id: next(
                        "{} · {} · {}".format(
                            item.get("category", "Other"),
                            item.get("date", ""),
                            money(item.get("amount", 0)),
                        )
                        for item in expenses if item["id"] == item_id
                    ),
                    key="edit_expense_selection",
                )
                expense = next(item for item in expenses if item["id"] == expense_id)
                expense_key = str(expense_id)
                expense_categories = list(
                    dict.fromkeys(
                        [
                            "Raw Materials", "Manufacturing", "Packaging", "Transportation",
                            "Employee", "Marketing", "Other", expense.get("category", "Other"),
                        ]
                    )
                )
                with st.form("edit_expense_{}".format(expense_key)):
                    category = st.selectbox(
                        "Category",
                        expense_categories,
                        index=expense_categories.index(expense.get("category", "Other")),
                        key="edit_expense_category_{}".format(expense_key),
                    )
                    amount = st.number_input(
                        "Amount (₹)",
                        min_value=0.0,
                        value=float(expense.get("amount", 0)),
                        step=100.0,
                        key="edit_expense_amount_{}".format(expense_key),
                    )
                    expense_date = st.date_input(
                        "Date",
                        value=parse_date(expense.get("date")) or date.today(),
                        key="edit_expense_date_{}".format(expense_key),
                    )
                    if st.form_submit_button("Save Expense Changes"):
                        expense.update(
                            {
                                "category": category,
                                "amount": amount,
                                "date": expense_date.isoformat(),
                            }
                        )
                        persist_and_rerun()
                if st.button("Remove expense", key="remove_expense_{}".format(expense_key)):
                    confirm_delete("expenses", expense_id, "{} expense".format(expense["category"]))


def products_page(data, query, read_only=False):
    products = data["products"]
    page_header(
        "Inventory" if read_only else "Finished Products",
        "{} capacitor models".format(len(products)),
    )
    status_filter = st.selectbox("Stock status", ["All", "In Stock", "Low Stock"])
    filtered = searchable_rows(products, ["name", "sku", "category"], query)
    if status_filter != "All":
        filtered = [item for item in filtered if item["status"] == status_filter]
    st.dataframe(
        [
            {
                "Finished Product": item["name"],
                "Item Code": item["sku"],
                "Application": item["category"],
                **({} if read_only else {
                    "Rate": money(item["price"]),
                    "Unit Cost": money(item["cost"]),
                }),
                "Packing": item["packing"],
                "Stock": item["stock"],
                "Status": item["status"],
            }
            for item in filtered
        ],
        hide_index=True,
        width="stretch",
    )
    if read_only:
        if filtered:
            selected = st.selectbox(
                "Product details",
                filtered,
                format_func=lambda item: "{} · {}".format(item["name"], item["sku"]),
            )
            st.markdown("**{}**".format(selected["name"]))
            st.write("Part number: {}".format(selected["sku"]))
            st.write("Category: {}".format(selected["category"]))
            st.write("Packing: {}".format(selected["packing"]))
            st.write("Available stock: {}".format(selected["stock"]))
            st.write("Status: {}".format(selected["status"]))
        return
    st.download_button(
        "Export product list",
        to_csv(filtered),
        "products.csv",
        "text/csv",
    )
    with st.expander("Add Product"):
        with st.form("add_product", clear_on_submit=True):
            name = st.text_input("Product name")
            sku = st.text_input("Item code")
            category = st.selectbox("Application", PRODUCT_CATEGORIES)
            packing = st.text_input("Packing", "25/100")
            price, cost = st.columns(2)
            with price:
                selling_price = st.number_input("Rate (₹)", min_value=0.0, step=1.0)
            with cost:
                manufacturing_cost = st.number_input("Unit cost (₹)", min_value=0.0, step=1.0)
            stock, minimum = st.columns(2)
            with stock:
                quantity = st.number_input("Stock", min_value=0, step=1)
            with minimum:
                reorder_level = st.number_input("Reorder level", min_value=0, step=1)
            if st.form_submit_button("Save Product"):
                if not name.strip() or not sku.strip():
                    st.error("Enter a product name and item code.")
                elif any(item["sku"].casefold() == sku.strip().casefold() for item in products):
                    st.error("That item code is already in use.")
                else:
                    products.append(
                        {
                            "id": max([int(item["id"]) for item in products] + [0]) + 1,
                            "name": name.strip(),
                            "sku": sku.strip(),
                            "category": category,
                            "packing": packing.strip(),
                            "price": selling_price,
                            "cost": manufacturing_cost,
                            "stock": quantity,
                            "min": reorder_level,
                            "status": "Low Stock" if quantity <= reorder_level else "In Stock",
                        }
                    )
                    persist_and_rerun()

    with st.expander("Edit or remove product"):
        if not products:
            st.info("There are no products to edit.")
        else:
            product_id = st.selectbox(
                "Product to edit",
                [item["id"] for item in products],
                format_func=lambda item_id: next(
                    "{} ({})".format(item["name"], item["sku"])
                    for item in products if item["id"] == item_id
                ),
                key="edit_product_selection",
            )
            product = next(item for item in products if item["id"] == product_id)
            product_key = str(product_id)
            categories = list(dict.fromkeys(PRODUCT_CATEGORIES + [product["category"]]))
            with st.form("edit_product_{}".format(product_key)):
                name = st.text_input(
                    "Product name", product["name"], key="edit_product_name_{}".format(product_key)
                )
                sku = st.text_input(
                    "Item code", product["sku"], key="edit_product_sku_{}".format(product_key)
                )
                category = st.selectbox(
                    "Application",
                    categories,
                    index=categories.index(product["category"]),
                    key="edit_product_category_{}".format(product_key),
                )
                packing = st.text_input(
                    "Packing", product["packing"], key="edit_product_packing_{}".format(product_key)
                )
                price, cost = st.columns(2)
                with price:
                    selling_price = st.number_input(
                        "Rate (₹)",
                        min_value=0.0,
                        value=float(product["price"]),
                        step=1.0,
                        key="edit_product_price_{}".format(product_key),
                    )
                with cost:
                    manufacturing_cost = st.number_input(
                        "Unit cost (₹)",
                        min_value=0.0,
                        value=float(product["cost"]),
                        step=1.0,
                        key="edit_product_cost_{}".format(product_key),
                    )
                stock, minimum = st.columns(2)
                with stock:
                    quantity = st.number_input(
                        "Stock",
                        min_value=0,
                        value=int(product["stock"]),
                        step=1,
                        key="edit_product_stock_{}".format(product_key),
                    )
                with minimum:
                    reorder_level = st.number_input(
                        "Reorder level",
                        min_value=0,
                        value=int(product["min"]),
                        step=1,
                        key="edit_product_min_{}".format(product_key),
                    )
                if st.form_submit_button("Save Product Changes"):
                    if not name.strip() or not sku.strip():
                        st.error("Enter a product name and item code.")
                    elif any(
                        item["id"] != product_id
                        and item["sku"].casefold() == sku.strip().casefold()
                        for item in products
                    ):
                        st.error("That item code is already in use.")
                    else:
                        product.update(
                            {
                                "name": name.strip(),
                                "sku": sku.strip(),
                                "category": category,
                                "packing": packing.strip(),
                                "price": selling_price,
                                "cost": manufacturing_cost,
                                "stock": quantity,
                                "min": reorder_level,
                                "status": "Low Stock" if quantity <= reorder_level else "In Stock",
                            }
                        )
                        persist_and_rerun()
            if st.button("Remove product", key="remove_product_{}".format(product_key)):
                confirm_delete("products", product_id, product["name"])


def materials_page(data, query, read_only=False):
    materials = data["materials"]
    page_header(
        "Raw Materials",
        "View component stock" if read_only else "Manage components and material inventory",
    )
    filtered = searchable_rows(materials, ["name", "sku", "supplier"], query)
    st.dataframe(
        [
            {
                "Material": item["name"],
                "SKU": item["sku"],
                **({} if read_only else {"Supplier": item["supplier"]}),
                "Stock": "{} {}".format(item["stock"], item["unit"]),
                **({} if read_only else {"Unit Cost": money(item["cost"])}),
                "Status": "Low Stock" if item["stock"] <= item["reorder"] else "In Stock",
            }
            for item in filtered
        ],
        hide_index=True,
        width="stretch",
    )
    if read_only:
        return
    with st.expander("Add Material"):
        with st.form("add_material", clear_on_submit=True):
            name = st.text_input("Material name")
            sku = st.text_input("SKU")
            supplier = st.selectbox("Supplier", SUPPLIERS)
            unit = st.selectbox("Unit", ["pcs", "roll", "litre", "kg", "meter"])
            stock, cost = st.columns(2)
            with stock:
                quantity = st.number_input("Stock", min_value=0, step=1)
            with cost:
                unit_cost = st.number_input("Unit cost (₹)", min_value=0.0, step=1.0)
            reorder = st.number_input("Reorder level", min_value=0, step=1)
            if st.form_submit_button("Save Material"):
                if not name.strip() or not sku.strip():
                    st.error("Enter a material name and SKU.")
                elif any(item["sku"].casefold() == sku.strip().casefold() for item in materials):
                    st.error("That SKU is already in use.")
                else:
                    materials.append(
                        {
                            "id": max([int(item["id"]) for item in materials] + [0]) + 1,
                            "name": name.strip(),
                            "sku": sku.strip(),
                            "unit": unit,
                            "stock": quantity,
                            "cost": unit_cost,
                            "reorder": reorder,
                            "supplier": supplier,
                        }
                    )
                    persist_and_rerun()

    with st.expander("Edit or remove material"):
        if not materials:
            st.info("There are no raw materials to edit.")
        else:
            material_id = st.selectbox(
                "Material to edit",
                [item["id"] for item in materials],
                format_func=lambda item_id: next(
                    "{} ({})".format(item["name"], item["sku"])
                    for item in materials if item["id"] == item_id
                ),
                key="edit_material_selection",
            )
            material = next(item for item in materials if item["id"] == material_id)
            material_key = str(material_id)
            suppliers = list(dict.fromkeys(SUPPLIERS + [material["supplier"]]))
            units = list(dict.fromkeys(["pcs", "roll", "litre", "kg", "meter", material["unit"]]))
            with st.form("edit_material_{}".format(material_key)):
                name = st.text_input(
                    "Material name", material["name"], key="edit_material_name_{}".format(material_key)
                )
                sku = st.text_input(
                    "SKU", material["sku"], key="edit_material_sku_{}".format(material_key)
                )
                supplier = st.selectbox(
                    "Supplier",
                    suppliers,
                    index=suppliers.index(material["supplier"]),
                    key="edit_material_supplier_{}".format(material_key),
                )
                unit = st.selectbox(
                    "Unit",
                    units,
                    index=units.index(material["unit"]),
                    key="edit_material_unit_{}".format(material_key),
                )
                stock, cost = st.columns(2)
                with stock:
                    quantity = st.number_input(
                        "Stock",
                        min_value=0,
                        value=int(material["stock"]),
                        step=1,
                        key="edit_material_stock_{}".format(material_key),
                    )
                with cost:
                    unit_cost = st.number_input(
                        "Unit cost (₹)",
                        min_value=0.0,
                        value=float(material["cost"]),
                        step=1.0,
                        key="edit_material_cost_{}".format(material_key),
                    )
                reorder = st.number_input(
                    "Reorder level",
                    min_value=0,
                    value=int(material["reorder"]),
                    step=1,
                    key="edit_material_reorder_{}".format(material_key),
                )
                if st.form_submit_button("Save Material Changes"):
                    if not name.strip() or not sku.strip():
                        st.error("Enter a material name and SKU.")
                    elif any(
                        item["id"] != material_id
                        and item["sku"].casefold() == sku.strip().casefold()
                        for item in materials
                    ):
                        st.error("That SKU is already in use.")
                    else:
                        material.update(
                            {
                                "name": name.strip(),
                                "sku": sku.strip(),
                                "unit": unit,
                                "stock": quantity,
                                "cost": unit_cost,
                                "reorder": reorder,
                                "supplier": supplier,
                            }
                        )
                        persist_and_rerun()
            if st.button("Remove material", key="remove_material_{}".format(material_key)):
                confirm_delete("materials", material_id, material["name"])


def orders_page(data, query):
    orders = data["orders"]
    page_header("Sales & Orders", "Create and manage customer orders")
    filtered = searchable_rows(orders, ["id", "customer"], query)
    st.dataframe(
        [
            {
                "Order": item["id"],
                "Customer": item["customer"],
                "Date": item["date"],
                "Items": item["items"],
                "Amount": money(item["amount"]),
                "Status": item["status"],
            }
            for item in filtered
        ],
        hide_index=True,
        width="stretch",
    )
    st.download_button("Export orders", to_csv(filtered), "sales-orders.csv", "text/csv")
    with st.expander("New Sales Order"):
        with st.form("add_order"):
            customer = st.text_input("Customer name")
            order_date = st.date_input("Date", value=date.today())
            item_count = st.number_input("Number of items", min_value=1, step=1)
            amount = st.number_input("Order amount (₹)", min_value=0.0, step=100.0)
            status = st.selectbox("Status", ["Pending", "Processing", "Shipped", "Delivered"])
            if st.form_submit_button("Save Order"):
                if not customer.strip():
                    st.error("Enter a customer name.")
                else:
                    number = max(
                        [int(str(item["id"]).rsplit("-", 1)[-1]) for item in orders if str(item["id"]).rsplit("-", 1)[-1].isdigit()]
                        + [1045]
                    ) + 1
                    orders.insert(
                        0,
                        {
                            "id": "SO-2024-{}".format(number),
                            "customer": customer.strip(),
                            "date": order_date.strftime("%b %d, %Y"),
                            "amount": amount,
                            "status": status,
                            "items": item_count,
                        },
                    )
                    persist_and_rerun()

    with st.expander("Edit or remove sales order"):
        if not orders:
            st.info("There are no sales orders to edit.")
        else:
            order_id = st.selectbox(
                "Order to edit",
                [item["id"] for item in orders],
                format_func=lambda item_id: next(
                    "{} · {}".format(item["id"], item["customer"])
                    for item in orders if item["id"] == item_id
                ),
                key="edit_order_selection",
            )
            order = next(item for item in orders if item["id"] == order_id)
            order_key = str(order_id)
            statuses = list(
                dict.fromkeys(["Pending", "Processing", "Shipped", "Delivered", order["status"]])
            )
            with st.form("edit_order_{}".format(order_key)):
                customer = st.text_input(
                    "Customer name", order["customer"], key="edit_order_customer_{}".format(order_key)
                )
                order_date = st.date_input(
                    "Date",
                    value=parse_date(order["date"]) or date.today(),
                    key="edit_order_date_{}".format(order_key),
                )
                item_count = st.number_input(
                    "Number of items",
                    min_value=1,
                    value=int(order["items"]),
                    step=1,
                    key="edit_order_items_{}".format(order_key),
                )
                amount = st.number_input(
                    "Order amount (₹)",
                    min_value=0.0,
                    value=float(order["amount"]),
                    step=100.0,
                    key="edit_order_amount_{}".format(order_key),
                )
                status = st.selectbox(
                    "Status",
                    statuses,
                    index=statuses.index(order["status"]),
                    key="edit_order_status_{}".format(order_key),
                )
                if st.form_submit_button("Save Order Changes"):
                    if not customer.strip():
                        st.error("Enter a customer name.")
                    else:
                        order.update(
                            {
                                "customer": customer.strip(),
                                "date": order_date.strftime("%b %d, %Y"),
                                "items": item_count,
                                "amount": amount,
                                "status": status,
                            }
                        )
                        persist_and_rerun()
            if st.button("Remove sales order", key="remove_order_{}".format(order_key)):
                confirm_delete("orders", order_id, order_id)


def bom_page(data):
    page_header("Bill of Materials", "Components required for one finished capacitor unit")
    products, materials = data["products"], data["materials"]
    if not products:
        st.info("Add a finished product to create a bill of materials.")
        return
    selected = st.selectbox("Finished product", products, format_func=lambda item: item["name"])
    st.subheader(selected["name"])
    rows = [
        {
            "Component": item["name"],
            "Quantity": "1 {}".format(item["unit"]),
            "Unit Cost": money(item["cost"]),
            "Total Cost": money(item["cost"]),
            "Availability": "Available" if item["stock"] >= item["reorder"] else "Shortage",
        }
        for item in materials
    ]
    st.dataframe(rows, hide_index=True, width="stretch")
    st.metric("Estimated Manufacturing Cost", money(sum(item["cost"] for item in materials)))


def production_page(data):
    page_header("Production", "Plan and track capacitor manufacturing orders")
    products, materials = data["products"], data["materials"]
    left, right = st.columns([1.5, 1])
    with left, st.container(border=True):
        st.subheader("Create Production Order")
        if not products:
            st.info("Add a finished product before planning production.")
            return
        product = st.selectbox("Finished product", products, format_func=lambda item: item["name"])
        quantity = st.number_input("Production quantity", min_value=1, value=25, step=1)
        st.subheader("Required Components")
        shortage = False
        for item in materials:
            available = item["stock"] >= quantity
            shortage = shortage or not available
            st.write(
                "{} — {} {} — {}".format(
                    item["name"], quantity, item["unit"], "Available" if available else "Short"
                )
            )
    with right, st.container(border=True):
        st.subheader("Order Summary")
        st.metric("Units", quantity)
        unit_cost = sum(float(item["cost"]) for item in materials)
        st.metric("Estimated cost", money(quantity * unit_cost))
        st.metric("Component readiness", "Shortage" if shortage else "Ready")
        if st.button("Start Production", type="primary", disabled=shortage):
            st.success("Production order for {} units started.".format(quantity))
        if shortage:
            st.warning("Insufficient component stock. Production cannot start.")


def purchases_page():
    page_header("Purchases", "Supplier orders and capacitor component receipts")
    rows = [
        {"PO Number": "PO-1008", "Supplier": "A.B.S. Enterprises", "Date": "Nov 18, 2026", "Amount": "₹62,000", "Delivery": "Nov 22", "Status": "Ordered"},
        {"PO Number": "PO-1007", "Supplier": "Simcon Components", "Date": "Nov 15, 2026", "Amount": "₹28,500", "Delivery": "Nov 19", "Status": "Partially Received"},
        {"PO Number": "PO-1006", "Supplier": "A.B.S. Enterprises", "Date": "Nov 12, 2026", "Amount": "₹18,900", "Delivery": "Nov 16", "Status": "Received"},
    ]
    st.dataframe(rows, hide_index=True, width="stretch")
    with st.form("create_purchase"):
        supplier = st.selectbox("Supplier", SUPPLIERS)
        if st.form_submit_button("Create Purchase Order"):
            st.success("Purchase order draft created for {}.".format(supplier))


def simple_list_page(title, rows):
    page_header(title, "Manage {} records".format(title.lower()))
    st.dataframe(
        [
            {
                "Name": name,
                "Contact": "{}@example.com".format(name.lower().replace(" ", "")),
                "Status": "Active",
            }
            for name in rows
        ],
        hide_index=True,
        use_container_width=True,
    )


def reports_page(data):
    page_header("Reports", "Generate and export business reports")
    reports = [
        ("Inventory Report", data["products"], "inventory.csv"),
        ("Raw Materials Report", data["materials"], "raw-materials.csv"),
        ("Sales Report", data["orders"], "sales.csv"),
        ("Expense Report", data["expenses"], "expenses.csv"),
    ]
    columns = st.columns(2)
    for index, (title, rows, filename) in enumerate(reports):
        with columns[index % 2], st.container(border=True):
            st.subheader(title)
            st.caption("CSV export")
            st.download_button(
                "Download {}".format(title),
                to_csv(rows),
                filename,
                "text/csv",
                key="download_{}".format(index),
            )


def notification_items(data):
    low_materials = [item for item in data["materials"] if item["stock"] <= item["reorder"]]
    low_products = [item for item in data["products"] if item["stock"] <= item["min"]]
    return [
        ("Low stock alert", "{} items are at or below reorder level".format(len(low_materials) + len(low_products))),
        ("Production shortage", "Review material availability before starting production"),
        ("Purchase received", "PO-1006 has been marked as received"),
        ("Pending order", "SO-2024-1048 is awaiting confirmation"),
    ]


def settings_page():
    page_header("Settings", "Manage company and account preferences")
    with st.form("settings"):
        company = st.text_input("Company name", "Simcon Capacitor")
        currency = st.selectbox("Currency", ["INR", "USD"])
        st.checkbox("Low stock alerts", value=True)
        st.checkbox("Purchase updates", value=True)
        st.checkbox("Production alerts", value=True)
        if st.form_submit_button("Save Changes"):
            st.success("{} settings saved.".format(company))


def employee_management_page(user):
    require_admin()
    page_header("Employee Management", "Create and manage read-only factory accounts")
    if "new_employee_credentials" in st.session_state:
        credentials = st.session_state.new_employee_credentials
        st.warning(
            "Share this one-time temporary password with the employee through a "
            "separate trusted channel. It will not be shown again after dismissal."
        )
        st.code(credentials["password"])
        if st.button("Dismiss temporary password"):
            del st.session_state["new_employee_credentials"]
            st.rerun()

    with st.form("create_employee_account", clear_on_submit=True):
        full_name = st.text_input("Employee full name")
        email = st.text_input("Employee email")
        create = st.form_submit_button("Create employee account", type="primary")
    if create:
        try:
            employee, temporary_password = create_employee(
                user["id"], full_name, email
            )
        except AuthenticationError as error:
            st.error(str(error))
        else:
            st.session_state.new_employee_credentials = {
                "email": employee["email"],
                "password": temporary_password,
            }
            st.success(
                "Created read-only employee account for {}. "
                "The employee must change the temporary password at first sign-in."
                .format(employee["email"])
            )
            st.rerun()

    users = list_users(user["id"])
    st.subheader("Accounts")
    st.dataframe(
        [
            {
                "Name": account["full_name"],
                "Email": account["email"],
                "Role": account["role"],
                "Status": "Active" if account["is_active"] else "Inactive",
                "Last sign-in": account["last_login"] or "Never",
            }
            for account in users
        ],
        hide_index=True,
        width="stretch",
    )
    employees = [account for account in users if account["role"] == "EMPLOYEE"]
    if not employees:
        return
    selected_id = st.selectbox(
        "Employee account",
        [account["id"] for account in employees],
        format_func=lambda account_id: next(
            "{} · {}".format(account["full_name"], account["email"])
            for account in employees
            if account["id"] == account_id
        ),
    )
    selected = next(account for account in employees if account["id"] == selected_id)
    action_columns = st.columns(2)
    with action_columns[0]:
        if st.button(
            "Deactivate account" if selected["is_active"] else "Activate account",
            key="toggle_employee_active",
        ):
            set_employee_active(user["id"], selected_id, not selected["is_active"])
            st.success("Employee account status updated.")
            st.rerun()
    with action_columns[1]:
        if st.button("Reset employee password", key="reset_employee_password"):
            temporary_password = reset_employee_password(user["id"], selected_id)
            st.session_state.new_employee_credentials = {
                "email": selected["email"],
                "password": temporary_password,
            }
            st.rerun()


def audit_logs_page(user):
    require_admin()
    page_header("Audit Logs", "Administrative actions and inventory changes")
    logs = list_audit_logs(user["id"])
    if not logs:
        st.info("No administrative actions have been recorded.")
        return
    st.dataframe(
        [
            {
                "Timestamp": item["created_at"],
                "User": item["actor_email"],
                "Action": item["action"],
                "Record": "{} · {}".format(
                    item["affected_type"], item["affected_id"]
                ),
                "Details": json.dumps(item["details"], ensure_ascii=False),
            }
            for item in logs
        ],
        hide_index=True,
        width="stretch",
    )


def future_ai_page():
    require_admin()
    page_header("AI Inventory Counting", "Future StockSync capability")
    st.info("AI-assisted counting and suggested adjustment approval are not implemented yet.")


def main():
    st.set_page_config(page_title="StockSync | Inventory Management", page_icon="📦", layout="wide")
    try:
        load_runtime_configuration()
    except DeploymentConfigurationError as error:
        st.error(str(error))
        st.stop()
    try:
        migrate_auth_schema()
    except AuthDatabaseError as error:
        st.error(str(error))
        st.stop()
    st.markdown(
        """
        <style>
        :root { color-scheme: light; }
        .stApp {
            background:
        radial-gradient(ellipse at 92% 2%, rgba(191, 219, 254, .46), transparent 34rem),
        linear-gradient(135deg, #f8fbff 0%, #edf4fb 100%);
            color: #18324d;
        }
        [data-testid="stHeader"] {
            background: rgba(248, 251, 255, .92);
            border-bottom: 1px solid #dce7f3;
        }
        [data-testid="stAppViewContainer"] { color: #18324d; }
        [data-testid="stMain"] .block-container {
            max-width: 1500px;
            padding-top: 2rem;
            padding-bottom: 3rem;
        }
        [data-testid="stSidebar"] {
            background: #ffffff;
            border-right: 1px solid #edf0f2;
            box-shadow: none;
            min-width: 280px !important;
            max-width: 280px !important;
        }
        [data-testid="stSidebar"] * { color: #3f4a57; }
        [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {
            color: #6a8199;
        }
        .brand-block {
            display: flex;
            align-items: center;
            gap: 12px;
            padding: 18px 12px 18px;
            margin: 0 8px 18px;
            border-bottom: 1px solid #eef1f3;
        }
        .brand-icon {
            display: grid;
            place-items: center;
            width: 38px;
            height: 38px;
            border-radius: 10px;
            color: #4f5b68;
            font-size: 19px;
            font-weight: 800;
            background: #f4f6f7;
            border: 1px solid #e8ebed;
            box-shadow: none;
        }
        .brand-name { color: #173a60; font-size: 17px; font-weight: 800; letter-spacing: .02em; }
        .brand-subtitle { color: #7389a0; font-size: 9px; font-weight: 700; letter-spacing: .12em; }
        [data-testid="stSidebar"] [data-testid="stRadio"] > label {
            display: none;
        }
        [data-testid="stSidebar"] [data-testid="stRadio"] div[role="radiogroup"] {
            gap: 3px;
            padding: 0 7px;
        }
        [data-testid="stSidebar"] [data-testid="stRadio"] label {
            min-height: 44px;
            margin: 0;
            padding: 8px 14px;
            border: 1px solid transparent;
            border-radius: 20px;
            font-size: 16px;
            font-weight: 500;
            transition: background .16s ease, box-shadow .16s ease, border-color .16s ease;
        }
        [data-testid="stSidebar"] [data-testid="stRadio"] label:hover {
            background: #f5f7f8;
            border-color: transparent;
        }
        [data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked) {
            color: #343a44;
            background: #ffffff;
            border-color: #e7eaed;
            box-shadow: 0 3px 10px rgba(28, 42, 54, .10);
            font-weight: 600;
        }
        [data-testid="stSidebar"] input[type="radio"] {
            width: 0;
            height: 0;
            opacity: 0;
        }
        [data-testid="stSidebar"] [data-testid="stTextInput"] {
            margin: 0 7px 10px;
        }
        [data-testid="stSidebar"] [data-testid="stTextInput"] input {
            border-radius: 20px;
            border-color: #e7eaed;
            background: #fafafa;
        }
        [data-testid="stSidebar"] hr {
            margin: 18px 14px 12px;
            border-color: #f0f2f3;
        }
        .page-heading {
            margin: 12px 0 22px;
            padding: 0 0 17px;
            border-bottom: 1px solid #dce7f2;
        }
        .page-kicker {
            margin-bottom: 7px;
            color: #5480ad;
            font-size: 10px;
            font-weight: 800;
            letter-spacing: .14em;
        }
        .page-kicker span { color: #2b79cb; padding: 0 4px; }
        .page-heading h1 {
            margin: 0;
            color: #173653;
            font-size: clamp(1.7rem, 3vw, 2.2rem);
            font-weight: 760;
            letter-spacing: -.035em;
        }
        .page-heading p {
            margin: 6px 0 0;
            color: #71859b;
            font-size: 14px;
        }
        h2, h3, h4 { color: #1d3d5d; letter-spacing: -.015em; }
        [data-testid="stMetric"] {
            min-height: 118px;
            padding: 17px 18px;
            background: linear-gradient(155deg, #fff 0%, #f7fbff 72%, #edf5fd 100%);
            border: 1px solid #d5e2ef;
            border-radius: 14px;
            box-shadow:
        inset 0 2px 0 rgba(255,255,255,.98),
        inset 0 -2px 4px rgba(97, 135, 174, .06),
        0 5px 12px rgba(49, 87, 128, .09);
        }
        [data-testid="stMetricLabel"] {
            color: #607a94;
            font-size: 11px;
            font-weight: 700;
            white-space: normal !important;
        }
        [data-testid="stMetricValue"] {
            color: #173f68;
            font-size: clamp(17px, 1.65vw, 23px) !important;
            font-weight: 760;
            overflow: visible !important;
            text-overflow: clip !important;
            white-space: normal !important;
        }
        [data-testid="stMetricValue"] > div {
            overflow: visible !important;
            text-overflow: clip !important;
            white-space: normal !important;
        }
        .metric-card {
            min-height: 126px;
            padding: 14px 15px;
            background: linear-gradient(155deg, #fff 0%, #f7fbff 72%, #edf5fd 100%);
            border: 1px solid #d5e2ef;
            border-radius: 14px;
            box-shadow:
                inset 0 2px 0 rgba(255,255,255,.98),
                inset 0 -2px 4px rgba(97, 135, 174, .06),
                0 5px 12px rgba(49, 87, 128, .09);
        }
        .metric-card-heading {
            display: flex;
            align-items: center;
            gap: 8px;
            min-height: 31px;
            color: #607a94;
            font-size: 11px;
            font-weight: 720;
            white-space: nowrap;
        }
        .metric-icon {
            display: grid;
            flex: 0 0 29px;
            place-items: center;
            width: 29px;
            height: 29px;
            color: #2169b2;
            background: linear-gradient(145deg, #f8fcff, #dcecff);
            border: 1px solid #c7def4;
            border-radius: 9px;
            box-shadow: inset 0 1px 0 #fff, 0 2px 4px rgba(37, 97, 157, .09);
            font-weight: 800;
        }
        .metric-card-value {
            margin-top: 9px;
            color: #173f68;
            font-size: clamp(17px, 1.65vw, 23px);
            font-weight: 780;
            letter-spacing: -.025em;
            line-height: 1.15;
            white-space: nowrap;
        }
        .metric-card-caption {
            margin-top: 5px;
            color: #8295a9;
            font-size: 9px;
            line-height: 1.25;
        }
        [data-testid="stMetricDelta"] { font-size: 11px; }
        [data-testid="stVerticalBlockBorderWrapper"] {
            background: linear-gradient(165deg, #fff 0%, #fbfdff 74%, #f3f8fd 100%);
            border: 1px solid #d7e3ef;
            border-radius: 15px;
            box-shadow:
        inset 0 2px 0 rgba(255,255,255,.96),
        0 6px 15px rgba(40, 78, 118, .075);
        }
        [data-testid="stDataFrame"] {
            overflow: hidden;
            border: 1px solid #d7e4f0;
            border-radius: 12px;
            box-shadow: 0 3px 9px rgba(35, 75, 120, .05);
        }
        [data-testid="stTextInput"] input,
        [data-testid="stNumberInput"] input,
        [data-testid="stDateInput"] input,
        [data-baseweb="select"] > div {
            color: #183b5d;
            background: #fff;
            border-color: #cad9e8;
            border-radius: 9px;
            box-shadow: inset 0 1px 2px rgba(35, 75, 120, .05);
        }
        [data-testid="stTextInput"] input:focus,
        [data-testid="stNumberInput"] input:focus,
        [data-testid="stDateInput"] input:focus {
            border-color: #4b91d7;
            box-shadow: 0 0 0 3px rgba(59, 130, 196, .14);
        }
        [data-testid="stButton"] > button,
        [data-testid="stDownloadButton"] > button,
        [data-testid="stFormSubmitButton"] > button {
            min-height: 39px;
            color: #244b70;
            background: linear-gradient(180deg, #fff 0%, #eaf2fa 100%);
            border: 1px solid #bfd0e1;
            border-radius: 9px;
            box-shadow: inset 0 1px 0 #fff, 0 2px 4px rgba(35, 75, 120, .09);
            font-weight: 650;
            transition: transform .12s ease, box-shadow .12s ease;
        }
        [data-testid="stButton"] > button:hover,
        [data-testid="stDownloadButton"] > button:hover,
        [data-testid="stFormSubmitButton"] > button:hover {
            color: #174f87;
            border-color: #8db4dc;
            background: linear-gradient(180deg, #fff 0%, #dcecff 100%);
            box-shadow: inset 0 1px 0 #fff, 0 4px 9px rgba(35, 100, 165, .16);
            transform: translateY(-1px);
        }
        [data-testid="stFormSubmitButton"] > button[kind="primary"] {
            color: #fff;
            background: linear-gradient(180deg, #4a9ae8, #226bbb);
            border-color: #1c62ad;
            box-shadow: inset 0 1px 0 rgba(255,255,255,.34), 0 4px 9px rgba(31, 99, 174, .22);
        }
        [data-testid="stProgressBar"] > div > div {
            background: linear-gradient(90deg, #69aef0, #2472c3);
            border-radius: 999px;
        }
        [data-testid="stProgressBar"] > div {
            background: #e2edf7;
            border-radius: 999px;
        }
        [data-testid="stExpander"] {
            background: rgba(255,255,255,.68);
            border: 1px solid #d5e2ef;
            border-radius: 12px;
        }
        [data-testid="stAlert"] { border-radius: 10px; }
        [data-testid="stCaptionContainer"] { color: #758aa0; }
        @media (max-width: 800px) {
            [data-testid="stMain"] .block-container { padding: 1.2rem 1rem 2rem; }
            [data-testid="stMetric"] { min-height: 100px; padding: 13px; }
            .metric-card { min-height: 116px; padding: 12px; }
            .metric-card-heading { font-size: 10px; }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    user = require_current_user()
    if user is None:
        login_page()
        st.stop()
    if user["must_change_password"]:
        password_change_page(user)
        st.stop()

    mode = storage_mode()
    is_admin = user["role"] == "ADMIN"
    st.session_state._inventory_storage_mode = mode
    if mode == "cloud":
        url, api_key = cloud_credentials()
        try:
            inventory_data, data_version = load_cloud_state(
                url, api_key, initial_state()
            )
        except CloudStoreError as error:
            st.error(str(error))
            st.stop()
        st.session_state.inventory_data = inventory_data
        st.session_state._inventory_data_source = "supabase"
        st.session_state._inventory_data_version = data_version
    else:
        try:
            inventory_data, data_version = load_local_inventory_state(
                DATA_FILE, initial_state
            )
        except InventoryPersistenceError as error:
            st.error(str(error))
            st.stop()
        st.session_state.inventory_data = inventory_data
        st.session_state._inventory_data_source = "sqlite"
        st.session_state._inventory_data_version = data_version
    data = st.session_state.inventory_data
    st.session_state._inventory_saved_snapshot = copy.deepcopy(data)
    save_warning = st.session_state.pop("_inventory_save_warning", None)
    if save_warning:
        st.warning(save_warning)

    with st.sidebar:
        st.markdown(
            """
            <div class="brand-block">
                <div class="brand-icon">S</div>
                <div>
                    <div class="brand-name">StockSync</div>
                    <div class="brand-subtitle">INVENTORY MANAGEMENT</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        query = st.text_input(
            "Quick search",
            placeholder=(
                "Product name or part number"
                if not is_admin
                else "Products, orders, materials"
            ),
        )
        nav_items = NAV_ITEMS if is_admin else EMPLOYEE_NAV_ITEMS
        page = st.radio(
            "WORKSPACE",
            nav_items,
            format_func=lambda item: "{}  {}".format(NAV_ICONS.get(item, " "), item),
            label_visibility="collapsed",
        )
        st.divider()
        st.markdown("**{}**".format(user["full_name"]))
        st.caption(
            "{} · {}".format(
                "Administrator" if is_admin else "Factory Employee", user["email"]
            )
        )
        if st.button("Log out", use_container_width=True):
            clear_login_session()
            st.rerun()

    if not is_admin and page not in EMPLOYEE_NAV_ITEMS:
        st.error("This page is not available to your account.")
        page = "Dashboard"

    if is_admin:
        _, notification_column = st.columns([8, 1.5])
        with notification_column:
            with st.popover("🔔 Notifications", help="View stock and order updates"):
                for title, message in notification_items(data):
                    with st.container(border=True):
                        st.markdown("**{}**".format(title))
                        st.caption(message)

    if page == "Dashboard" and is_admin:
        dashboard(data)
    elif page == "Dashboard":
        employee_dashboard(data)
    elif page == "View Inventory":
        products_page(data, query, read_only=True)
    elif page == "Search Products":
        products_page(data, query, read_only=True)
    elif page == "Categories":
        categories_page(data)
    elif page == "Storage Locations":
        locations_page()
    elif page == "Stock History":
        stock_history_page(user)
    elif page == "Products":
        products_page(data, query)
    elif page == "Raw Materials":
        materials_page(data, query)
    elif page == "Sales & Orders":
        orders_page(data, query)
    elif page == "Bill of Materials":
        bom_page(data)
    elif page == "Production":
        production_page(data)
    elif page == "Purchases":
        purchases_page()
    elif page == "Suppliers":
        simple_list_page("Suppliers", SUPPLIERS)
    elif page == "Customers":
        simple_list_page("Customers", CUSTOMERS)
    elif page == "Reports":
        reports_page(data)
    elif page == "Employee Management":
        employee_management_page(user)
    elif page == "Audit Logs":
        audit_logs_page(user)
    elif page == "AI Inventory Counting":
        future_ai_page()
    elif page == "Settings":
        settings_page()


if __name__ == "__main__":
    main()
