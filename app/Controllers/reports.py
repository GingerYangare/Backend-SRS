from datetime import date
from io import BytesIO
from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session
from sqlalchemy import and_
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from openpyxl import Workbook
from openpyxl.styles import Font
from app.database import get_db
from app.models import (JournalEntry, JournalDetail, AccountingAccount, Invoice,
                        Patient, Consultation, Appointment, Prescription, PrescriptionItem,
                        MedicalOrder, MedicalCertificate, AuditLog)
from app.security import require_roles

router = APIRouter(prefix="/reports", tags=["Reportes y documentos"])


def _pdf(title: str, rows: list[str]) -> bytes:
    buffer = BytesIO()
    c = canvas.Canvas(buffer, pagesize=letter)
    width, height = letter
    y = height - 55
    c.setFont("Helvetica-Bold", 14)
    c.drawString(45, y, title)
    y -= 30
    c.setFont("Helvetica", 9)
    for row in rows:
        if y < 55:
            c.showPage(); y = height - 55; c.setFont("Helvetica", 9)
        c.drawString(45, y, str(row)[:115])
        y -= 15
    c.save()
    return buffer.getvalue()


def _xlsx(title: str, headers: list[str], rows: list[list]):
    wb = Workbook()
    ws = wb.active
    ws.title = title[:31]
    ws.append(headers)
    for cell in ws[1]: cell.font = Font(bold=True)
    for row in rows: ws.append(row)
    for column_cells in ws.columns:
        width = min(max(len(str(c.value or "")) for c in column_cells) + 2, 35)
        ws.column_dimensions[column_cells[0].column_letter].width = width
    b = BytesIO(); wb.save(b); return b.getvalue()


@router.get("/journal.pdf")
def journal_pdf(start: date, end: date, db: Session = Depends(get_db), _user=Depends(require_roles("Administrador", "Contador"))):
    entries = db.query(JournalEntry).filter(JournalEntry.entry_date.between(start, end)).order_by(JournalEntry.entry_date).all()
    rows = []
    for e in entries:
        for d in db.query(JournalDetail).filter_by(entry_id=e.id).all():
            account = db.get(AccountingAccount, d.account_id)
            rows.append(f"{e.entry_date} | {e.entry_number} | {account.code} {account.name} | Debe {d.debit:.2f} | Haber {d.credit:.2f}")
    return Response(_pdf("Libro Diario SGC-Med", rows), media_type="application/pdf",
                    headers={"Content-Disposition": "attachment; filename=libro_diario.pdf"})


@router.get("/journal.xlsx")
def journal_xlsx(start: date, end: date, db: Session = Depends(get_db), _user=Depends(require_roles("Administrador", "Contador"))):
    entries = db.query(JournalEntry).filter(JournalEntry.entry_date.between(start, end)).order_by(JournalEntry.entry_date).all()
    rows = []
    for e in entries:
        for d in db.query(JournalDetail).filter_by(entry_id=e.id).all():
            a = db.get(AccountingAccount, d.account_id)
            rows.append([e.entry_date.isoformat(), e.entry_number, a.code, a.name, d.debit, d.credit])
    return Response(_xlsx("Libro Diario", ["Fecha", "Número", "Cuenta", "Nombre", "Debe", "Haber"], rows),
                    media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": "attachment; filename=libro_diario.xlsx"})


@router.get("/invoices.pdf")
def invoice_summary_pdf(start: date, end: date, status: str | None = None, db: Session = Depends(get_db),
                        _user=Depends(require_roles("Administrador", "Contador"))):
    q = db.query(Invoice).filter(Invoice.issue_date.between(start, end))
    if status: q = q.filter(Invoice.status == status)
    invoices = q.order_by(Invoice.issue_date).all()
    rows = [f"{i.issue_date} | {i.establishment}-{i.emission_point}-{i.sequence_number:09d} | {i.status} | Subtotal {i.subtotal:.2f} | IVA {i.iva_amount:.2f} | Total {i.total:.2f}" for i in invoices]
    rows.append(f"Cantidad: {len(invoices)} | Total: {sum(i.total for i in invoices):.2f}")
    return Response(_pdf("Resumen de comprobantes de venta", rows), media_type="application/pdf",
                    headers={"Content-Disposition": "attachment; filename=resumen_comprobantes.pdf"})


@router.get("/invoices.xlsx")
def invoice_summary_xlsx(start: date, end: date, status: str | None = None, db: Session = Depends(get_db),
                         _user=Depends(require_roles("Administrador", "Contador"))):
    q = db.query(Invoice).filter(Invoice.issue_date.between(start, end))
    if status: q = q.filter(Invoice.status == status)
    invoices = q.order_by(Invoice.issue_date).all()
    rows = [[i.issue_date.isoformat(), i.sequence_number, i.status, i.subtotal, i.iva_amount, i.total] for i in invoices]
    return Response(_xlsx("Comprobantes", ["Fecha", "Número", "Estado", "Subtotal", "IVA", "Total"], rows),
                    media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": "attachment; filename=resumen_comprobantes.xlsx"})


@router.get("/patients/{patient_id}/history.pdf")
def clinical_history(patient_id: int, db: Session = Depends(get_db), user=Depends(require_roles("Administrador", "Médico"))):
    patient = db.get(Patient, patient_id)
    if not patient: raise HTTPException(404, "Paciente no encontrado.")
    db.add(AuditLog(user_id=user.id, patient_id=patient.id, action="LECTURA_HISTORIA_CLINICA", details="Historia clínica exportada a PDF."))
    db.commit()
    appointments = db.query(Appointment).filter_by(patient_id=patient_id, status="Atendida").order_by(Appointment.appointment_date.desc()).all()
    rows = [f"Paciente: {patient.first_names} {patient.last_names} | Identificación: {patient.identification}"]
    for a in appointments:
        consult = db.query(Consultation).filter_by(appointment_id=a.id).first()
        if consult:
            rows.append(f"{a.appointment_date} | CIE-10 {consult.diagnosis_cie10} | Motivo: {consult.motive}")
            for rx in db.query(Prescription).filter_by(consultation_id=consult.id).all():
                for item in db.query(PrescriptionItem).filter_by(prescription_id=rx.id).all():
                    rows.append(f"Prescripción: {item.medicine} {item.dose}, {item.route}, {item.frequency}, {item.duration}")
            for order in db.query(MedicalOrder).filter_by(consultation_id=consult.id).all():
                rows.append(f"Orden: {order.exam_type} | {order.clinical_indication} | {order.priority}")
            for cert in db.query(MedicalCertificate).filter_by(consultation_id=consult.id).all():
                rows.append(f"Certificado: {cert.certificate_type} | No. {cert.year}-{cert.sequence_number}")
    return Response(_pdf("Historia Clínica SGC-Med", rows), media_type="application/pdf",
                    headers={"Content-Disposition": "attachment; filename=historia_clinica.pdf"})


@router.get("/consultations/prescriptions/{prescription_id}.pdf")
def prescription_pdf(prescription_id: int, db: Session = Depends(get_db), _user=Depends(require_roles("Administrador", "Médico"))):
    prescription = db.get(Prescription, prescription_id)
    if not prescription: raise HTTPException(404, "Prescripción no encontrada.")
    consultation = db.get(Consultation, prescription.consultation_id)
    appointment = db.get(Appointment, consultation.appointment_id)
    patient = db.get(Patient, appointment.patient_id)
    rows = [f"Paciente: {patient.first_names} {patient.last_names}",
            f"Identificación: {patient.identification}", f"Fecha: {prescription.created_at:%Y-%m-%d}"]
    for item in db.query(PrescriptionItem).filter_by(prescription_id=prescription.id).all():
        rows.append(f"{item.medicine}: {item.dose}; vía {item.route}; frecuencia {item.frequency}; duración {item.duration}; {item.instructions or ''}")
    return Response(_pdf("Prescripción médica SGC-Med", rows), media_type="application/pdf",
                    headers={"Content-Disposition": "attachment; filename=prescripcion.pdf"})


@router.get("/consultations/orders/{order_id}.pdf")
def medical_order_pdf(order_id: int, db: Session = Depends(get_db), _user=Depends(require_roles("Administrador", "Médico"))):
    order = db.get(MedicalOrder, order_id)
    if not order: raise HTTPException(404, "Orden médica no encontrada.")
    consultation = db.get(Consultation, order.consultation_id)
    appointment = db.get(Appointment, consultation.appointment_id)
    patient = db.get(Patient, appointment.patient_id)
    rows = [f"Paciente: {patient.first_names} {patient.last_names}",
            f"Identificación: {patient.identification}", f"Fecha: {order.created_at:%Y-%m-%d}",
            f"Tipo: {order.exam_type}", f"Indicación clínica: {order.clinical_indication}",
            f"Prioridad: {order.priority}"]
    return Response(_pdf("Orden médica SGC-Med", rows), media_type="application/pdf",
                    headers={"Content-Disposition": "attachment; filename=orden_medica.pdf"})


@router.get("/certificates/{certificate_id}.pdf")
def certificate_pdf(certificate_id: int, copy: bool = False, db: Session = Depends(get_db),
                    _user=Depends(require_roles("Administrador", "Médico"))):
    cert = db.get(MedicalCertificate, certificate_id)
    if not cert: raise HTTPException(404, "Certificado no encontrado.")
    patient = db.get(Patient, cert.patient_id)
    rows = [f"Número: {cert.year}-{cert.sequence_number:04d}",
            f"Paciente: {patient.first_names} {patient.last_names}",
            f"Identificación: {patient.identification}", f"Tipo: {cert.certificate_type}",
            f"Fecha: {cert.issue_date}", f"Diagnóstico: {cert.diagnosis or 'No especificado'}",
            f"Días de reposo: {cert.rest_days or 'No aplica'}", f"Observaciones: {cert.observations or ''}",
            f"Médico: {cert.doctor_signature}"]
    if copy: rows.insert(0, "COPIA")
    return Response(_pdf("Certificado médico SGC-Med", rows), media_type="application/pdf",
                    headers={"Content-Disposition": "attachment; filename=certificado_medico.pdf"})
