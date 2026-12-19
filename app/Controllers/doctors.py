from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import Doctor, Specialty, MedicalSchedule, ScheduleException, Appointment
from app.schemas import DoctorCreate, ScheduleCreate, ExceptionCreate
from app.security import require_roles

router = APIRouter(prefix="/doctors", tags=["Colaboradores y calendario"])


@router.post("")
def create_doctor(data: DoctorCreate, db: Session = Depends(get_db), _user=Depends(require_roles("Administrador"))):
    if db.query(Doctor).filter_by(identification=data.identification).first():
        raise HTTPException(409, "El médico ya está registrado.")
    specialties = []
    for name in data.specialties:
        specialty = db.query(Specialty).filter_by(name=name).first()
        if not specialty:
            specialty = Specialty(name=name)
            db.add(specialty)
            db.flush()
        specialties.append(specialty)
    doctor = Doctor(identification=data.identification, last_names=data.last_names,
                    first_names=data.first_names, professional_registration=data.professional_registration,
                    phone=data.phone, email=str(data.email), specialties=specialties)
    db.add(doctor)
    db.commit()
    db.refresh(doctor)
    return {"id": doctor.id, "names": f"{doctor.first_names} {doctor.last_names}",
            "specialties": [s.name for s in doctor.specialties], "active": doctor.active}


@router.get("")
def list_doctors(db: Session = Depends(get_db), _user=Depends(require_roles("Administrador", "Médico", "Recepción"))):
    return [{"id": d.id, "identification": d.identification, "names": f"{d.first_names} {d.last_names}",
             "specialties": [s.name for s in d.specialties], "active": d.active}
            for d in db.query(Doctor).order_by(Doctor.last_names).all()]


@router.post("/{doctor_id}/schedules")
def add_schedule(doctor_id: int, data: ScheduleCreate, db: Session = Depends(get_db), _user=Depends(require_roles("Administrador", "Médico"))):
    if not db.get(Doctor, doctor_id):
        raise HTTPException(404, "Médico no encontrado.")
    if data.start_time >= data.end_time:
        raise HTTPException(400, "La hora de inicio debe ser anterior a la hora de fin.")
    schedule = MedicalSchedule(doctor_id=doctor_id, **data.model_dump())
    db.add(schedule)
    db.commit()
    db.refresh(schedule)
    return schedule


@router.post("/{doctor_id}/exceptions")
def add_exception(doctor_id: int, data: ExceptionCreate, db: Session = Depends(get_db), _user=Depends(require_roles("Administrador", "Médico"))):
    if not db.get(Doctor, doctor_id):
        raise HTTPException(404, "Médico no encontrado.")
    if not data.blocks_day and (not data.start_time or not data.end_time or data.start_time >= data.end_time):
        raise HTTPException(400, "Defina un intervalo válido para el bloqueo parcial.")
    item = ScheduleException(doctor_id=doctor_id, **data.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.patch("/{doctor_id}/deactivate")
def deactivate_doctor(doctor_id: int, db: Session = Depends(get_db), _user=Depends(require_roles("Administrador"))):
    doctor = db.get(Doctor, doctor_id)
    if not doctor:
        raise HTTPException(404, "Médico no encontrado.")
    count = db.query(Appointment).filter_by(doctor_id=doctor_id, status="Pendiente").count()
    if count:
        raise HTTPException(409, f"No se puede inactivar el médico: tiene {count} cita(s) Pendiente(s) por reasignar o cancelar.")
    doctor.active = False
    db.commit()
    return {"message": "Médico inactivado."}
