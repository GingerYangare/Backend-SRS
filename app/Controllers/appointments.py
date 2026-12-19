from datetime import date
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import Appointment, Patient, Doctor, MedicalSchedule, ScheduleException
from app.schemas import AppointmentCreate, AppointmentChange
from app.security import get_current_user, require_roles
from app.services.appointments import create_appointment, change_appointment

router = APIRouter(prefix="/appointments", tags=["Citas"])


@router.post("")
def add_appointment(data: AppointmentCreate, db: Session = Depends(get_db), user=Depends(require_roles("Administrador", "Recepción"))):
    return create_appointment(db, data, user.id)


@router.get("")
def list_appointments(day: date | None = None, start_date: date | None = None, end_date: date | None = None, doctor_id: int | None = None,
                      status_filter: str | None = Query(default=None, alias="status"),
                      db: Session = Depends(get_db), user=Depends(require_roles("Administrador", "Recepción", "Médico"))):
    query = db.query(Appointment)
    if day: query = query.filter(Appointment.appointment_date == day)
    if start_date: query = query.filter(Appointment.appointment_date >= start_date)
    if end_date: query = query.filter(Appointment.appointment_date <= end_date)
    if start_date and end_date and start_date > end_date: raise HTTPException(400, "El inicio del rango debe ser anterior al fin.")
    if doctor_id: query = query.filter(Appointment.doctor_id == doctor_id)
    if status_filter: query = query.filter(Appointment.status == status_filter)
    rows = query.order_by(Appointment.appointment_date, Appointment.start_time).all()
    output = []
    for a in rows:
        patient, doctor = db.get(Patient, a.patient_id), db.get(Doctor, a.doctor_id)
        output.append({"id": a.id, "date": a.appointment_date, "start_time": a.start_time,
                       "end_time": a.end_time, "status": a.status, "motive": a.motive,
                       "patient": f"{patient.first_names} {patient.last_names}" if patient else None,
                       "reminder_status": a.reminder_status,
                       "doctor": f"{doctor.first_names} {doctor.last_names}" if doctor else None})
    return output


@router.patch("/{appointment_id}/reschedule")
def reschedule(appointment_id: int, data: AppointmentChange, db: Session = Depends(get_db), user=Depends(require_roles("Administrador", "Recepción"))):
    appointment = db.get(Appointment, appointment_id)
    if not appointment: raise HTTPException(404, "Cita no encontrada.")
    if not data.appointment_date or not data.start_time or not data.end_time:
        raise HTTPException(400, "Para reprogramar debe enviar fecha, hora de inicio y hora de fin.")
    return change_appointment(db, appointment, data, cancel=False, user_id=user.id)


@router.patch("/{appointment_id}/cancel")
def cancel(appointment_id: int, data: AppointmentChange, db: Session = Depends(get_db), user=Depends(require_roles("Administrador", "Recepción"))):
    appointment = db.get(Appointment, appointment_id)
    if not appointment: raise HTTPException(404, "Cita no encontrada.")
    return change_appointment(db, appointment, data, cancel=True, user_id=user.id)
