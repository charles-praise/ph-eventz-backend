import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.payment.models import PaymentMethod, WalletAccount, WalletTransaction
from app.payment.schemas import PaymentMethodIn, WalletOut, WalletTxOut


async def ensure_wallet(db: AsyncSession, user_id: uuid.UUID) -> WalletOut:
    row = await db.scalar(
        select(WalletAccount).where(WalletAccount.user_id == user_id)
    )
    if row is None:
        row = WalletAccount(user_id=user_id)
        db.add(row)
        await db.commit()
        await db.refresh(row)
    return WalletOut(balance=float(row.balance))


async def list_wallet_tx(db: AsyncSession, user_id: uuid.UUID):
    stmt = (
        select(WalletTransaction).where(WalletTransaction.user_id == user_id)
        .order_by(WalletTransaction.created_at.desc()).limit(100)
    )
    rows = (await db.execute(stmt)).scalars().all()
    return [
        WalletTxOut(
            id=str(r.id), transaction_type=r.transaction_type,
            title=r.title, subtitle=r.subtitle, amount=float(r.amount),
            created_at=r.created_at.isoformat(),
        )
        for r in rows
    ]


async def list_payment_methods(db: AsyncSession, user_id: uuid.UUID):
    stmt = select(PaymentMethod).where(PaymentMethod.user_id == user_id)
    return (await db.execute(stmt)).scalars().all()


async def add_payment_method(
    db: AsyncSession, user_id: uuid.UUID, payload: PaymentMethodIn
):
    row = PaymentMethod(user_id=user_id, **payload.model_dump())
    db.add(row)
    await db.commit()
    await db.refresh(row)
    return row