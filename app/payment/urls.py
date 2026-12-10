from fastapi import APIRouter

from app.payment import views

router = APIRouter(prefix="/api/payment", tags=["payment"])

router.add_api_route("/wallet/ensure", views.ensure_wallet, methods=["POST"],
                     response_model=views.WalletOut)
router.add_api_route("/wallet/transactions", views.wallet_transactions,
                     methods=["GET"], response_model=list[views.WalletTxOut])
router.add_api_route("/payment-methods", views.list_payment_methods,
                     methods=["GET"], response_model=list[views.PaymentMethodOut])
router.add_api_route("/payment-methods", views.add_payment_method,
                     methods=["POST"], response_model=views.PaymentMethodOut,
                     status_code=201)