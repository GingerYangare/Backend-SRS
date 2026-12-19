from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import Appointment, Patient, Consultation, Addendum, Prescription, PrescriptionItem, MedicalOrder, AuditLog
from app.schemas import ConsultationCreate, AddendumCreate, PrescriptionCreate, MedicalOrderCreate
from app.security import require_roles

router = APIRouter(prefix="/consultations", tags=["Consultas médicas"])


@router.post("")
def create_consultation(data: ConsultationCreate, db: Session = Depends(get_db), user=Depends(require_roles("Médico"))):
    appointment = db.get(Appointment, data.appointment_id)
    if not appointment:
        raise HTTPException(404, "Cita no encontrada.")
    if appointment.status != "Pendiente":
        raise HTTPException(409, "Solo se puede registrar una consulta para una cita Pendiente.")
    patient = db.get(Patient, appointment.patient_id)
    if not patient or not patient.consent_at:
        raise HTTPException(409, "No se puede crear la primera consulta sin consentimiento para el tratamiento de datos personales.")
    if db.query(Consultation).filter_by(appointment_id=appointment.id).first():
        raise HTTPException(409, "La cita ya tiene una consulta registrada.")
    consultation = Consultation(**data.model_dump(), status="Cerrada")
    db.add(consultation)
    appointment.status = "Atendida"
    db.add(AuditLog(user_id=user.id, patient_id=patient.id, action="CONSULTA_CERRADA", details=f"Consulta registrada para cita {appointment.id}."))
    db.commit()
    db.refresh(consultation)
    return consultation


@router.post("/{consultation_id}/addenda")
def add_addendum(consultation_id: int, data: AddendumCreate, db: Session = Depends(get_db), user=Depends(require_roles("Médico"))):
    consultation = db.get(Consultation, consultation_id)
    if not consultation:
        raise HTTPException(404, "Consulta no encontrada.")
    appointment = db.get(Appointment, consultation.appointment_id)
    patient = db.get(Patient, appointment.patient_id)
    item = Addendum(consultation_id=consultation.id, author_user_id=user.id, content=data.content)
    db.add(item)
    db.add(AuditLog(user_id=user.id, patient_id=patient.id, action="ADENDA", details=f"Adenda añadida a consulta {consultation.id}."))
    db.commit()
    db.refresh(item)
    return item


@router.post("/prescriptions")
def create_prescription(data: PrescriptionCreate, db: Session = Depends(get_db), user=Depends(require_roles("Médico"))):
    consultation = db.get(Consultation, data.consultation_id)
    if not consultation: raise HTTPException(404, "Consulta no encontrada.")
    prescription = Prescription(consultation_id=consultation.id)
    db.add(prescription)
    db.flush()
    for x in data.items:
        db.add(PrescriptionItem(prescription_id=prescription.id, **x.model_dump()))
    db.commit()
    db.refresh(prescription)
    return {"id": prescription.id, "consultation_id": prescription.consultation_id,
            "items": [i.model_dump() for i in data.items], "pdf": f"/api/v1/consultations/prescriptions/{prescription.id}/pdf"}


@router.post("/orders")
def create_order(data: MedicalOrderCreate, db: Session = Depends(get_db), user=Depends(require_roles("Médico"))):
    if not db.get(Consultation, data.consultation_id):
        raise HTTPException(404, "Consulta no encontrada.")
    order = MedicalOrder(**data.model_dump())
    db.add(order)
    db.commit()
    db.refresh(order)
    return {"id": order.id, "consultation_id": order.consultation_id,
            "exam_type": order.exam_type, "priority": order.priority,
            "pdf": f"/api/v1/consultations/orders/{order.id}/pdf"}
