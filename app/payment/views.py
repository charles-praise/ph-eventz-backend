from core.deps import DB, CurrentUser
from app.payment import services
from app.payment.schemas import PaymentMethodIn, PaymentMethodOut, WalletOut, WalletTxOut


async def ensure_wallet(user: CurrentUser, db: DB) -> WalletOut:
    return await services.ensure_wallet(db, user.id)


async def wallet_transactions(user: CurrentUser, db: DB) -> list[WalletTxOut]:
    return await services.list_wallet_tx(db, user.id)


async def list_payment_methods(user: CurrentUser, db: DB) -> list[PaymentMethodOut]:
    rows = await services.list_payment_methods(db, user.id)
    return [
        PaymentMethodOut(
            id=str(r.id), label=r.label, brand=r.brand,
            last_four=r.last_four, is_default=r.is_default,
        )
        for r in rows
    ]


async def add_payment_method(
    payload: PaymentMethodIn, user: CurrentUser, db: DB
) -> PaymentMethodOut:
    row = await services.add_payment_method(db, user.id, payload)
    return PaymentMethodOut(
        id=str(row.id), label=row.label, brand=row.brand,
        last_four=row.last_four, is_default=row.is_default,
    )