from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import Patient, ThirdParty, AuditLog
from app.schemas import PatientCreate, PatientUpdate, PatientOut, ThirdPartyCreate
from app.security import require_roles
from app.services.patients import create_patient, update_patient, audit_patient_access

router = APIRouter(prefix="/patients", tags=["Pacientes"])


@router.post("", response_model=PatientOut)
def add_patient(data: PatientCreate, db: Session = Depends(get_db), user=Depends(require_roles("Administrador", "Recepción"))):
    return create_patient(db, data, user.id)


@router.get("", response_model=list[PatientOut])
def search_patients(q: str | None = Query(default=None), db: Session = Depends(get_db),
                    user=Depends(require_roles("Administrador", "Recepción", "Médico"))):
    query = db.query(Patient)
    if q:
        query = query.filter((Patient.identification == q) | (Patient.last_names.ilike(f"%{q}%")))
    patients = query.order_by(Patient.last_names).all()
    for p in patients:
        audit_patient_access(db, p.id, user.id, "CONSULTA_LISTADO")
    return patients


@router.get("/{patient_id}", response_model=PatientOut)
def get_patient(patient_id: int, db: Session = Depends(get_db), user=Depends(require_roles("Administrador", "Recepción", "Médico", "Contador"))):
    patient = db.get(Patient, patient_id)
    if not patient:
        raise HTTPException(404, "Paciente no encontrado.")
    audit_patient_access(db, patient.id, user.id, "LECTURA")
    return patient


@router.patch("/{patient_id}", response_model=PatientOut)
def edit_patient(patient_id: int, data: PatientUpdate, db: Session = Depends(get_db), user=Depends(require_roles("Administrador", "Recepción"))):
    patient = db.get(Patient, patient_id)
    if not patient:
        raise HTTPException(404, "Paciente no encontrado.")
    return update_patient(db, patient, data, user.id)


@router.post("/{patient_id}/consent")
def register_consent(patient_id: int, db: Session = Depends(get_db), user=Depends(require_roles("Administrador", "Recepción"))):
    patient = db.get(Patient, patient_id)
    if not patient:
        raise HTTPException(404, "Paciente no encontrado.")
    from datetime import datetime
    patient.consent_at, patient.consent_by_id = datetime.utcnow(), user.id
    db.add(AuditLog(user_id=user.id, patient_id=patient.id, action="CONSENTIMIENTO", details="Consentimiento registrado."))
    db.commit()
    return {"message": "Consentimiento registrado.", "consent_at": patient.consent_at}


@router.post("/third-parties")
def create_third_party(data: ThirdPartyCreate, db: Session = Depends(get_db), user=Depends(require_roles("Administrador", "Recepción", "Contador"))):
    if db.query(ThirdParty).filter_by(identification=data.identification).first():
        raise HTTPException(409, "El tercero ya está registrado.")
    patients = db.query(Patient).filter(Patient.id.in_(data.patient_ids)).all() if data.patient_ids else []
    if len(patients) != len(data.patient_ids):
        raise HTTPException(404, "Uno o más pacientes asociados no existen.")
    third = ThirdParty(identification=data.identification, legal_name=data.legal_name,
                       email=str(data.email) if data.email else None, address=data.address,
                       phone=data.phone, patients=patients)
    db.add(third)
    db.commit()
    db.refresh(third)
    return {"id": third.id, "identification": third.identification, "legal_name": third.legal_name,
            "patients": [p.id for p in third.patients]}
