from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import Patient, Appointment, Doctor
from app.security import get_current_user

router = APIRouter(tags=["Servicio web externo"])


@router.get("/pacientes/{cedula}/citas")
def appointments_by_id(cedula: str, db: Session = Depends(get_db), _user=Depends(get_current_user)):
    patient = db.query(Patient).filter_by(identification=cedula).first()
    if not patient:
        raise HTTPException(404, "No existe un paciente con la identificación indicada.")
    rows = db.query(Appointment).filter_by(patient_id=patient.id).order_by(Appointment.appointment_date.desc(), Appointment.start_time.desc()).all()
    grouped = {"atendidas": [], "canceladas": [], "pendientes": []}
    for item in rows:
        doctor = db.get(Doctor, item.doctor_id)
        record = {"fecha": item.appointment_date.isoformat(), "hora": item.start_time.strftime("%H:%M"),
                  "medico": f"{doctor.first_names} {doctor.last_names}" if doctor else "No disponible",
                  "especialidad": ", ".join(s.name for s in doctor.specialties) if doctor else "",
                  "estado": item.status}
        key = {"Atendida": "atendidas", "Cancelada": "canceladas", "Pendiente": "pendientes"}.get(item.status)
        if key: grouped[key].append(record)
    return grouped
