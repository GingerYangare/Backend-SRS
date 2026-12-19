from sqlalchemy.orm import Session
from app.models import Patient, Appointment


class PatientRepository:
    def __init__(self, db: Session): self.db = db
    def by_identification(self, identification: str):
        return self.db.query(Patient).filter(Patient.identification == identification).first()
    def search(self, term: str | None = None):
        query = self.db.query(Patient)
        if term:
            query = query.filter((Patient.identification == term) | (Patient.last_names.ilike(f"%{term}%")))
        return query.order_by(Patient.last_names, Patient.first_names).all()


class AppointmentRepository:
    def __init__(self, db: Session): self.db = db
    def overlapping(self, doctor_id, appointment_date, start_time, end_time, exclude_id=None):
        query = self.db.query(Appointment).filter(
            Appointment.doctor_id == doctor_id,
            Appointment.appointment_date == appointment_date,
            Appointment.status != "Cancelada",
            Appointment.start_time < end_time,
            Appointment.end_time > start_time,
        )
        if exclude_id is not None:
            query = query.filter(Appointment.id != exclude_id)
        return query.first()
