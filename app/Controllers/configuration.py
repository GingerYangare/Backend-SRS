from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import GeneralParameter, AdministrativeStaff, User
from app.schemas import ParameterIn, UserCreate
from app.security import require_roles

router = APIRouter(prefix="/configuration", tags=["Configuración"])


@router.get("/parameters")
def list_parameters(db: Session = Depends(get_db), _user=Depends(require_roles("Administrador", "Contador"))):
    return db.query(GeneralParameter).order_by(GeneralParameter.key).all()


@router.put("/parameters")
def update_parameter(data: ParameterIn, db: Session = Depends(get_db), _user=Depends(require_roles("Administrador"))):
    item = db.query(GeneralParameter).filter_by(key=data.key).first()
    if item:
        item.value = data.value
    else:
        item = GeneralParameter(key=data.key, value=data.value)
        db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.post("/administrative-staff")
def create_staff(data: dict, db: Session = Depends(get_db), _user=Depends(require_roles("Administrador"))):
    required = ["identification", "last_names", "first_names", "position", "phone", "email"]
    missing = [key for key in required if not data.get(key)]
    if missing:
        raise HTTPException(400, f"Faltan campos obligatorios: {', '.join(missing)}.")
    item = AdministrativeStaff(**{k: data[k] for k in required}, user_id=data.get("user_id"))
    db.add(item)
    db.commit()
    db.refresh(item)
    return item
