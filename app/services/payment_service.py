from app.db import transaction
from app.repositories import order_repo, payment_repo
from app.services import notification_service
from app.utils.helpers import save_proof_file


def submit_payment(order_id, method, amount, proof_file=None, notes=None):
    """Submit customer payment selection and optional proof-of-transfer upload."""
    order = order_repo.get_order_by_id(order_id)
    if not order:
        raise ValueError("Pesanan tidak ditemukan.")

    proof_url = None
    if proof_file and proof_file.filename:
        proof_url = save_proof_file(proof_file)

    if method in ("transfer_bank", "qris_ewallet") and not proof_url:
        raise ValueError("Mohon unggah bukti transfer/pembayaran untuk metode non-tunai.")

    new_order_payment_status = "belum_bayar" if method == "cod" else "menunggu_verifikasi"

    with transaction() as conn:
        payment_repo.create_payment(
            order_id=order_id,
            method=method,
            amount=float(amount or order["actual_total"]),
            proof_url=proof_url,
            notes=notes,
            status="pending",
            conn=conn,
        )
        # Update order payment_status
        from app.db import execute
        execute(
            "UPDATE orders SET payment_status = %s WHERE id = %s",
            (new_order_payment_status, order_id),
            conn=conn,
        )

        notification_service.dispatch_order_notification(
            user_id=order["user_id"],
            order_id=order_id,
            order_code=order["order_code"],
            customer_phone=order["customer_phone"],
            title=f"Pembayaran #{order['order_code']} Diterima",
            message="Bukti pembayaran Anda sedang menunggu verifikasi kasir." if method != "cod" else "Metode Bayar di Tempat (COD) dipilih.",
            include_external=False,
            conn=conn,
        )


def verify_payment_action(payment_id, decision, staff_id):
    """Admin/Cashier verifies or rejects a submitted payment."""
    if decision not in ("verified", "rejected"):
        raise ValueError("Keputusan verifikasi tidak valid.")

    with transaction() as conn:
        pay = payment_repo.get_payment_by_id(payment_id, conn=conn)
        if not pay:
            raise ValueError("Data pembayaran tidak ditemukan.")

        payment_repo.verify_payment(payment_id, decision, staff_id, conn=conn)
        order = order_repo.get_order_by_id(pay["order_id"], conn=conn)

        new_order_pay_status = "lunas" if decision == "verified" else "belum_bayar"
        from app.db import execute
        execute(
            "UPDATE orders SET payment_status = %s WHERE id = %s",
            (new_order_pay_status, pay["order_id"]),
            conn=conn,
        )

        notification_service.dispatch_order_notification(
            user_id=order["user_id"],
            order_id=order["id"],
            order_code=order["order_code"],
            customer_phone=order["customer_phone"],
            title=f"Pembayaran #{order['order_code']} {'Lunas' if decision == 'verified' else 'Ditolak'}",
            message=(
                "Pembayaran Anda telah diverifikasi oleh kasir. Terima kasih!"
                if decision == "verified"
                else "Bukti pembayaran ditolak. Mohon unggah ulang bukti transfer yang valid."
            ),
            include_external=True,
            conn=conn,
        )
