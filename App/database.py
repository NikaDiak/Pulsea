from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker

class Base(DeclarativeBase):
    pass

def make_session_factory(url:str):
    engine = create_engine(url, connect_args={"check_same_thread":False})
    Base.metadata.create_all(engine)
    return sessionmaker(engine, expire_on_commit=False)