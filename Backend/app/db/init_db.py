from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from app.core.config import settings
from app.db.base import Base

_db_url = settings.DATABASE_URL
connect_args = {"check_same_thread": False} if "sqlite" in _db_url else {}
engine = create_engine(_db_url, connect_args=connect_args, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def init_db():
    from app.models.user import User
    from app.models.advocate_profile import Advocate
    from app.models.conversation import Conversation
    from app.models.message import Message
    from app.models.ai_history import ChatSession, ChatMessage
    from app.core.security import hash_password

    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        if db.query(Advocate).count() == 0:
            seed_advocates = [
                Advocate(
                    name="Vishnu",
                    region="Coimbatore",
                    email="vishnu.advocate@guardian.law",
                    phone="+91 9876543201",
                    password=hash_password("Advocate@123"),
                    aadhar="987654321001",
                    barcouncilno="TN/2345/2016",
                    case="Criminal Defense, Cyber Crime & Constitutional Law",
                    description="Dedicated to protecting citizens' rights and constitutional safeguards with a specialized practice in cyber legal advisory, trial court defense, and bail proceedings.",
                    image="/download.jpg",
                    is_active=True,
                    is_verified=True
                ),
                Advocate(
                    name="Sriraam",
                    region="Salem",
                    email="sriraam.advocate@guardian.law",
                    phone="+91 9876543202",
                    password=hash_password("Advocate@123"),
                    aadhar="987654321002",
                    barcouncilno="TN/3456/2014",
                    case="Consumer Protection, Banking & Arbitration",
                    description="Specialized in consumer court litigations, banking recovery regulations, commercial arbitration, and contractual enforcement.",
                    image="/download.jpg",
                    is_active=True,
                    is_verified=True
                ),
                Advocate(
                    name="Sethu",
                    region="Chennai",
                    email="sethu.advocate@guardian.law",
                    phone="+91 9876543203",
                    password=hash_password("Advocate@123"),
                    aadhar="987654321003",
                    barcouncilno="TN/4567/2012",
                    case="Property, Civil & Corporate Criminal Defense",
                    description="Specializing in High Court civil disputes, property partition suits, corporate legal consultation, and complex criminal defense.",
                    image="/download.jpg",
                    is_active=True,
                    is_verified=True
                ),
                Advocate(
                    name="Udhaya",
                    region="Madurai",
                    email="udhaya.advocate@guardian.law",
                    phone="+91 9876543204",
                    password=hash_password("Advocate@123"),
                    aadhar="987654321004",
                    barcouncilno="TN/1234/2010",
                    case="Family Law, Land Tenancy & Labor Law",
                    description="Senior practitioner in district courts handling civil mediation, property settlements, matrimonial disputes, and labor grievance redressal.",
                    image="/download.jpg",
                    is_active=True,
                    is_verified=True
                ),
                Advocate(
                    name="Maddy",
                    region="Tiruchirappalli",
                    email="maddy.advocate@guardian.law",
                    phone="+91 9876543205",
                    password=hash_password("Advocate@123"),
                    aadhar="987654321005",
                    barcouncilno="TN/5678/2018",
                    case="Cyber Law, Employment & Civil Disputes",
                    description="Practicing advocate focusing on workplace disputes, cyber fraud recovery, tenancy matters, and pre-litigation legal notices.",
                    image="/download.jpg",
                    is_active=True,
                    is_verified=True
                ),
            ]
            for adv in seed_advocates:
                db.add(adv)
            db.commit()

        if db.query(User).count() == 0:
            seed_users = [
                User(
                    name="Vishnu",
                    region="Coimbatore",
                    email="vishnu.user@gmail.com",
                    phone="+91 9876543211",
                    password=hash_password("User@123"),
                    aadhar="123456789001",
                    costPreferences="Rs. 15,000",
                    image="/download.jpg",
                    is_active=True
                ),
                User(
                    name="Sriraam",
                    region="Salem",
                    email="sriraam.user@gmail.com",
                    phone="+91 9876543212",
                    password=hash_password("User@123"),
                    aadhar="123456789002",
                    costPreferences="Rs. 10,000",
                    image="/download.jpg",
                    is_active=True
                ),
                User(
                    name="Sethu",
                    region="Chennai",
                    email="sethu.user@gmail.com",
                    phone="+91 9876543213",
                    password=hash_password("User@123"),
                    aadhar="123456789003",
                    costPreferences="Rs. 25,000",
                    image="/download.jpg",
                    is_active=True
                ),
                User(
                    name="Udhaya",
                    region="Madurai",
                    email="udhaya.user@gmail.com",
                    phone="+91 9876543214",
                    password=hash_password("User@123"),
                    aadhar="123456789004",
                    costPreferences="Rs. 30,000",
                    image="/download.jpg",
                    is_active=True
                ),
                User(
                    name="Maddy",
                    region="Tiruchirappalli",
                    email="maddy.user@gmail.com",
                    phone="+91 9876543215",
                    password=hash_password("User@123"),
                    aadhar="123456789005",
                    costPreferences="Rs. 20,000",
                    image="/download.jpg",
                    is_active=True
                ),
            ]
            for usr in seed_users:
                db.add(usr)
            db.commit()

        if "postgresql" in settings.DATABASE_URL:
            try:
                db.execute(text("SELECT setval(pg_get_serial_sequence('\"Users\"', 'id'), coalesce(max(id), 1)) FROM \"Users\";"))
                db.execute(text("SELECT setval(pg_get_serial_sequence('\"Advocates\"', 'id'), coalesce(max(id), 1)) FROM \"Advocates\";"))
                db.commit()
            except Exception:
                db.rollback()
    finally:
        db.close()
