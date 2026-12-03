
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.alert import AlertUpdate
from app.services.alert_service import AlertService

router = APIRouter(prefix="/alerts", tags=["Alerts"])


@router.get("/")
def get_alerts(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    status: str | None = None,
    severity: str | None = None,
    predicted_class: str | None = None,
    db: Session = Depends(get_db),
):
    service = AlertService(db)

    try:
        return service.get_alerts(
            skip=skip,
            limit=limit,
            status=status,
            severity=severity,
            predicted_class=predicted_class,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/{alert_id}")
def get_alert(
    alert_id: int,
    db: Session = Depends(get_db),
):
    service = AlertService(db)

    try:
        return service.get_alert(alert_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.patch("/{alert_id}")
def update_alert(
    alert_id: int,
    data: AlertUpdate,
    db: Session = Depends(get_db),
):
    service = AlertService(db)

    try:
        return service.update_alert(alert_id, data)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
