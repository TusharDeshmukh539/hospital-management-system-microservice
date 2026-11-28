# internal routes for other services

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from services.patient_service.app.database import get_db
from services.patient_service.app.schemas.patient import PatientInternalCreate, PatientInternalOut
from services.patient_service.app.services import patient_service

router = APIRouter(prefix="/internal/patients", tags=["Internal (service to service)"])


@router.post("", response_model=PatientInternalOut, status_code=201)
def create_patient(data: PatientInternalCreate, db: Session = Depends(get_db)):
    return patient_service.create_patient(db, data)


@router.get("/{patient_id}", response_model=PatientInternalOut)
def patient_by_id(patient_id: int, db: Session = Depends(get_db)):
    return patient_service.get_patient(db, patient_id)


@router.get("/by-user/{user_id}", response_model=PatientInternalOut)
def patient_by_user(user_id: int, db: Session = Depends(get_db)):
    return patient_service.get_patient_by_user(db, user_id)