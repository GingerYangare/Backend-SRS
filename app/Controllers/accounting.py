from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import Invoice, AccountingAccount, CashTransaction, JournalEntry, JournalDetail
from app.schemas import InvoiceCreate, ExpenseCreate, CancelInvoiceIn, AccountCreate
from app.security import require_roles
from app.services.accounting import create_invoice, create_expense, cancel_invoice

router = APIRouter(tags=["Ingresos, egresos y contabilidad"])


@router.post("/accounts")
def create_account(data: AccountCreate, db: Session = Depends(get_db), _user=Depends(require_roles("Administrador", "Contador"))):
    if db.query(AccountingAccount).filter_by(code=data.code).first():
        raise HTTPException(409, "El código de cuenta ya existe.")
    if data.level > 1:
        parent = db.get(AccountingAccount, data.parent_id) if data.parent_id else None
        if not parent or parent.level != data.level - 1:
            raise HTTPException(400, "La cuenta debe tener una cuenta padre del nivel inmediatamente anterior.")
    elif data.parent_id:
        raise HTTPException(400, "Una cuenta de nivel 1 no puede tener cuenta padre.")
    item = AccountingAccount(**data.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.get("/accounts")
def list_accounts(db: Session = Depends(get_db), _user=Depends(require_roles("Administrador", "Contador"))):
    return db.query(AccountingAccount).order_by(AccountingAccount.code).all()


@router.post("/invoices")
def add_invoice(data: InvoiceCreate, db: Session = Depends(get_db), user=Depends(require_roles("Administrador", "Recepción", "Contador"))):
    return create_invoice(db, data, user.id)


@router.get("/invoices")
def list_invoices(db: Session = Depends(get_db), _user=Depends(require_roles("Administrador", "Recepción", "Contador"))):
    return db.query(Invoice).order_by(Invoice.issue_date.desc(), Invoice.sequence_number.desc()).all()


@router.patch("/invoices/{invoice_id}/cancel")
def annul_invoice(invoice_id: int, data: CancelInvoiceIn, db: Session = Depends(get_db), user=Depends(require_roles("Administrador"))):
    invoice = db.get(Invoice, invoice_id)
    if not invoice: raise HTTPException(404, "Comprobante no encontrado.")
    return cancel_invoice(db, invoice, data.reason, user.id)


@router.post("/expenses")
def add_expense(data: ExpenseCreate, db: Session = Depends(get_db), user=Depends(require_roles("Administrador", "Recepción", "Contador"))):
    return create_expense(db, data, user.id)


@router.get("/cash-transactions")
def list_cash_transactions(db: Session = Depends(get_db), _user=Depends(require_roles("Administrador", "Contador"))):
    return db.query(CashTransaction).order_by(CashTransaction.transaction_date.desc()).all()


@router.get("/journal")
def list_journal(db: Session = Depends(get_db), _user=Depends(require_roles("Administrador", "Contador"))):
    entries = db.query(JournalEntry).order_by(JournalEntry.entry_date, JournalEntry.entry_number).all()
    result = []
    for entry in entries:
        details = db.query(JournalDetail).filter_by(entry_id=entry.id).all()
        result.append({"entry": entry, "details": details,
                       "debit_total": sum(d.debit for d in details),
                       "credit_total": sum(d.credit for d in details)})
    return result
