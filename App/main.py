from datetime import date, datetime, timedelta
from fastapi import Depends, FastAPI, HTTPException, Request
from sqlalchemy import or_, select
from sqlalchemy.orm import Session
from App import models, schemas
from App.database import make_session_factory


Plans = [
    {"id": 1, "name": "Разовое", "visits": 1, "days": 7, "price": 1000},
    {"id": 2, "name": "8 занятий", "visits": 8, "days": 30, "price": 6000},
    {"id": 3, "name": "Безлимит", "visits": None, "days": 30, "price": 9000}
    ]

def get_db(request: Request):
    with request.app.state.session_factory() as session:
        yield session


def get_client_or_404(db: Session, client_id: int) -> models.Client:
    client = db.get(models.Client, client_id)
    if client is None:
        raise HTTPException(404, "Клиент не найден")
    return client


def get_active_membership(db: Session, client_id: int) -> models.Membership | None:
    m = models.Membership
    query = select(m).where(
        m.client_id == client_id,
        m.end_date >= date.today(),
        or_(m.visits_left.is_(None), m.visits_left > 0)
        )
    return db.scalars(query).first()


def create_app(database_url: str = "sqlite:///./pulsea.db") -> FastAPI:
    app = FastAPI(title="API абонементов фитнес-клуба")
    app.state.session_factory = make_session_factory(database_url)

    with app.state.session_factory() as db:
        for plan in Plans:
            if db.get(models.Plan, plan["id"]) is None:
                db.add(models.Plan(**plan))
        db.commit()

    @app.get(
            "/plans", 
            response_model=list[schemas.PlanOut]
            )
    def list_plans(db: Session = Depends(get_db)):
        return db.scalars(select(models.Plan).order_by(models.Plan.id)).all()

    @app.post(
            "/clients", 
            status_code=201, 
            response_model=schemas.ClientOut
            )
    def create_client(data: schemas.ClientCreate, db: Session = Depends(get_db)):
        query = select(models.Client).where(models.Client.phone == data.phone)
        if db.scalars(query).first():
            raise HTTPException(409, "Клиент с таким телефоном уже есть")
        client = models.Client(**data.model_dump())
        db.add(client)
        db.commit()
        return client

    @app.get(
            "/clients", 
            response_model=schemas.ClientOut
            )
    def find_client(phone: str, db: Session = Depends(get_db)):
        query = select(models.Client).where(models.Client.phone == phone)
        client = db.scalars(query).first()
        if client is None:
            raise HTTPException(404, "Клиент не найден")
        return client

    @app.get(
            "/clients/{client_id}", 
            response_model=schemas.ClientDetail
            )
    def get_client(client_id: int, db: Session = Depends(get_db)):
        client = get_client_or_404(db, client_id)
        return {
            "id": client.id,
            "name": client.name,
            "phone": client.phone,
            "active_membership": get_active_membership(db, client_id)
            }

    @app.post(
            "/clients/{client_id}/memberships",
            status_code=201,
            response_model=schemas.MembershipOut
            )
    def sell_membership(client_id: int, data: schemas.MembershipCreate, db: Session = Depends(get_db)):
        get_client_or_404(db, client_id)
        plan = db.get(models.Plan, data.plan_id)
        if plan is None:
            raise HTTPException(404, "Тариф не найден")
        if get_active_membership(db, client_id):
            raise HTTPException(409, "У клиента уже есть активный абонемент")
        today = date.today()
        membership = models.Membership(
            client_id=client_id,
            plan_id=plan.id,
            start_date=today,
            end_date=today + timedelta(days=plan.days),
            visits_left=plan.visits
            )
        db.add(membership)
        db.commit()
        return membership

    @app.post(
            "/clients/{client_id}/visits",
            status_code=201,
            response_model=schemas.VisitCreated
            )
    def create_visit(client_id: int, db: Session = Depends(get_db)):
        get_client_or_404(db, client_id)
        membership = get_active_membership(db, client_id)
        if membership is None:
            raise HTTPException(400, "Нет активного абонемента")
        if membership.visits_left is not None:
            membership.visits_left -= 1
        visit = models.Visit(
            client_id=client_id,
            membership_id=membership.id,
            visited_at=datetime.now()
            )
        db.add(visit)
        db.commit()
        return {
            "id": visit.id,
            "membership_id": visit.membership_id,
            "visited_at": visit.visited_at,
            "visits_left": membership.visits_left
            }

    @app.get(
            "/clients/{client_id}/visits", 
            response_model=list[schemas.VisitOut]
            )
    def list_visits(client_id: int, db: Session = Depends(get_db)):
        get_client_or_404(db, client_id)
        v = models.Visit
        query = (
            select(v)
            .where(v.client_id == client_id)
            .order_by(v.visited_at.desc(), v.id.desc())
            )
        return db.scalars(query).all()

    return app
app = create_app()