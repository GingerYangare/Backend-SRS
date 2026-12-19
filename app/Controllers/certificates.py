from datetime import date
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.database import get_db
from app.models import Consultation, Appointment, MedicalCertificate, Doctor
from app.schemas import CertificateCreate
from app.security import require_roles

router = APIRouter(prefix="/certificates", tags=["Certificados médicos"])


@router.post("")
def create_certificate(data: CertificateCreate, db: Session = Depends(get_db), user=Depends(require_roles("Médico"))):
    consultation = db.get(Consultation, data.consultation_id)
    if not consultation:
        raise HTTPException(404, "Consulta no encontrada.")
    appointment = db.get(Appointment, consultation.appointment_id)
    doctor = db.get(Doctor, appointment.doctor_id)
    if not doctor:
        raise HTTPException(409, "El médico asociado a la cita no existe.")
    if data.certificate_type == "Reposo" and not data.rest_days:
        raise HTTPException(400, "Los certificados de reposo requieren indicar los días de reposo.")
    year = data.issue_date.year
    last = db.query(func.max(MedicalCertificate.sequence_number)).filter_by(year=year).scalar()
    cert = MedicalCertificate(consultation_id=consultation.id, patient_id=appointment.patient_id,
                              doctor_id=doctor.id, certificate_type=data.certificate_type,
                              issue_date=data.issue_date, diagnosis=data.diagnosis,
                              rest_days=data.rest_days if data.certificate_type == "Reposo" else None,
                              observations=data.observations, doctor_signature=data.doctor_signature,
                              year=year, sequence_number=int(last or 0) + 1)
    db.add(cert)
    db.commit()
    db.refresh(cert)
    return {"id": cert.id, "year": cert.year, "number": cert.sequence_number,
            "type": cert.certificate_type, "pdf": f"/api/v1/reports/certificates/{cert.id}.pdf"}
