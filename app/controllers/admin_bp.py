from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from app.repositories import order_repo, service_repo, user_repo, payment_repo, report_repo
from app.services import order_service, payment_service
from app.utils.auth_decorators import role_required

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


@admin_bp.route("/")
@role_required("admin", "cashier")
def dashboard():
    kpi = report_repo.get_kpi_summary()
    daily_rev = report_repo.get_daily_revenue(14)
    payment_breakdown = report_repo.get_payment_breakdown()
    top_services = report_repo.get_top_services(5)
    recent_orders = order_repo.list_orders_admin(limit=8)
    return render_template(
        "admin/dashboard.html",
        kpi=kpi,
        daily_rev=daily_rev,
        payment_breakdown=payment_breakdown,
        top_services=top_services,
        recent_orders=recent_orders,
    )


@admin_bp.route("/orders")
@role_required("admin", "cashier")
def orders():
    status_filter = request.args.get("status", "").strip()
    payment_filter = request.args.get("payment_status", "").strip()
    search = request.args.get("q", "").strip()
    order_list = order_repo.list_orders_admin(
        status_filter=status_filter,
        payment_filter=payment_filter,
        search=search,
    )
    services = service_repo.list_services(active_only=True)
    return render_template(
        "admin/orders.html",
        orders=order_list,
        services=services,
        status_filter=status_filter,
        payment_filter=payment_filter,
        search=search,
    )


@admin_bp.route("/orders/walk-in", methods=["POST"])
@role_required("admin", "cashier")
def create_walk_in_order():
    customer_name = request.form.get("customer_name", "").strip()
    customer_phone = request.form.get("customer_phone", "").strip()
    delivery_type = request.form.get("delivery_type", "drop_off_pickup")
    special_notes = request.form.get("special_notes", "").strip()
    service_ids = request.form.getlist("service_id[]")
    qtys = request.form.getlist("qty[]")

    items_payload = []
    for idx, sid in enumerate(service_ids):
        if not sid:
            continue
        try:
            q = float(qtys[idx]) if idx < len(qtys) and qtys[idx] else 0
        except ValueError:
            q = 0
        if q > 0:
            items_payload.append({"service_id": int(sid), "qty": q, "item_notes": ""})

    try:
        order = order_service.create_order(
            customer_name=customer_name,
            customer_phone=customer_phone,
            items_payload=items_payload,
            created_by_staff_id=session["user_id"],
            source="walk_in",
            delivery_type=delivery_type,
            special_notes=special_notes,
            initial_status="dicuci",
            is_weighed_now=True,
        )
        flash(f"Pesanan walk-in #{order['order_code']} berhasil dicatat!", "success")
        return redirect(url_for("admin.order_detail", order_id=order["id"]))
    except ValueError as exc:
        flash(str(exc), "error")
        return redirect(url_for("admin.orders"))


@admin_bp.route("/orders/<int:order_id>")
@role_required("admin", "cashier")
def order_detail(order_id):
    order = order_repo.get_order_by_id(order_id)
    if not order:
        flash("Pesanan tidak ditemukan.", "error")
        return redirect(url_for("admin.orders"))
    items = order_repo.get_order_items(order_id)
    logs = order_repo.get_order_logs(order_id)
    payments = payment_repo.get_payments_by_order(order_id)
    return render_template(
        "admin/order_detail.html",
        order=order,
        items=items,
        logs=logs,
        payments=payments,
    )


@admin_bp.route("/orders/<int:order_id>/weigh", methods=["POST"])
@role_required("admin", "cashier")
def weigh_order(order_id):
    items = order_repo.get_order_items(order_id)
    actual_qtys = {}
    for item in items:
        raw_val = request.form.get(f"actual_qty_{item['id']}")
        if raw_val:
            actual_qtys[item["id"]] = float(raw_val)

    delivery_fee = request.form.get("delivery_fee", "0")
    payment_status = request.form.get("payment_status", "belum_bayar")

    try:
        order_service.update_actual_weights(
            order_id=order_id,
            actual_qtys_map=actual_qtys,
            delivery_fee=delivery_fee,
            payment_status=payment_status,
            staff_id=session["user_id"],
        )
        flash("Berat aktual & total tagihan berhasil diperbarui!", "success")
    except ValueError as exc:
        flash(str(exc), "error")
    return redirect(url_for("admin.order_detail", order_id=order_id))


@admin_bp.route("/orders/<int:order_id>/status", methods=["POST"])
@role_required("admin", "cashier")
def update_status(order_id):
    new_status = request.form.get("new_status", "")
    note = request.form.get("note", "").strip()
    try:
        order_service.change_order_status(order_id, new_status, note, session["user_id"])
        flash("Status pesanan diperbarui & notifikasi dikirim ke pelanggan.", "success")
    except ValueError as exc:
        flash(str(exc), "error")
    return redirect(url_for("admin.order_detail", order_id=order_id))


@admin_bp.route("/payments/<int:payment_id>/verify", methods=["POST"])
@role_required("admin", "cashier")
def verify_payment(payment_id):
    decision = request.form.get("decision", "verified")
    order_id = request.form.get("order_id", type=int)
    try:
        payment_service.verify_payment_action(payment_id, decision, session["user_id"])
        flash("Status verifikasi pembayaran berhasil disimpan.", "success")
    except ValueError as exc:
        flash(str(exc), "error")
    return redirect(url_for("admin.order_detail", order_id=order_id))


@admin_bp.route("/services", methods=["GET", "POST"])
@role_required("admin", "cashier")
def services():
    if request.method == "POST":
        action = request.form.get("action", "create")
        if action == "create":
            service_repo.create_service(
                name=request.form.get("name", "").strip(),
                category=request.form.get("category", "kiloan"),
                unit_type=request.form.get("unit_type", "kg"),
                price=float(request.form.get("price", 0)),
                discount_percent=float(request.form.get("discount_percent", 0)),
                estimated_hours=int(request.form.get("estimated_hours", 24)),
                description=request.form.get("description", "").strip(),
            )
            flash("Layanan baru berhasil ditambahkan.", "success")
        elif action == "update":
            sid = int(request.form.get("service_id"))
            service_repo.update_service(
                service_id=sid,
                name=request.form.get("name", "").strip(),
                category=request.form.get("category", "kiloan"),
                unit_type=request.form.get("unit_type", "kg"),
                price=float(request.form.get("price", 0)),
                discount_percent=float(request.form.get("discount_percent", 0)),
                estimated_hours=int(request.form.get("estimated_hours", 24)),
                description=request.form.get("description", "").strip(),
                is_active=1 if request.form.get("is_active") == "1" else 0,
            )
            flash("Data layanan berhasil diperbarui.", "success")
        elif action == "delete":
            sid = int(request.form.get("service_id"))
            res = service_repo.delete_service(sid)
            flash(
                "Layanan diarsipkan karena sudah memiliki riwayat transaksi." if res == "archived" else "Layanan dihapus.",
                "info",
            )
        return redirect(url_for("admin.services"))

    all_services = service_repo.list_services(active_only=False)
    return render_template("admin/services.html", services=all_services)


@admin_bp.route("/customers")
@role_required("admin", "cashier")
def customers():
    search = request.args.get("q", "").strip()
    customer_list = user_repo.list_customers(search=search)
    return render_template("admin/customers.html", customers=customer_list, search=search)


@admin_bp.route("/reports")
@role_required("admin", "cashier")
def reports():
    kpi = report_repo.get_kpi_summary()
    daily_rev = report_repo.get_daily_revenue(14)
    weekly_rev = report_repo.get_weekly_revenue(8)
    monthly_rev = report_repo.get_monthly_revenue(6)
    payment_breakdown = report_repo.get_payment_breakdown()
    top_services = report_repo.get_top_services(8)
    return render_template(
        "admin/reports.html",
        kpi=kpi,
        daily_rev=daily_rev,
        weekly_rev=weekly_rev,
        monthly_rev=monthly_rev,
        payment_breakdown=payment_breakdown,
        top_services=top_services,
    )


@admin_bp.route("/receipt/<order_code>/thermal")
@role_required("admin", "cashier")
def thermal_receipt(order_code):
    order = order_repo.get_order_by_code(order_code)
    if not order:
        flash("Pesanan tidak ditemukan.", "error")
        return redirect(url_for("admin.orders"))
    items = order_repo.get_order_items(order["id"])
    return render_template("admin/thermal_receipt.html", order=order, items=items)
