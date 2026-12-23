from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base,session_maker

Base = declarative_base()

database_url = ""

engine = create_engine(database_url,connect_args={"check_same_thread": False})

sessionlocal = session_maker(autocommit=False,autoflush=False,bind=engine)

def get_db():
    db = sessionlocal()
    try:
        yield db
    finally:
        db.close()
