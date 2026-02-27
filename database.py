
from sqlalchemy import create_engine, Column, String, Date, Float, ForeignKey, Integer,Boolean
from sqlalchemy.orm import declarative_base, relationship, sessionmaker
from datetime import date
from config import DATABASE_URL
from passlib.context import CryptContext

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

engine = create_engine(DATABASE_URL, echo=True)

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False
)

Base = declarative_base()



class User(Base):
    __tablename__ = "users"

    email = Column(String(255), primary_key=True, index=True)
    username = Column(String(120), nullable=False)
    password = Column(String(255), nullable=False)

    tractors = relationship("Tractor", back_populates="owner", cascade="all, delete-orphan")
    bookings = relationship("TractorBooking", back_populates="user", cascade="all, delete-orphan")
    profile = relationship("UserProfile", back_populates='user',uselist = False)

class Tractor(Base):
    __tablename__ = "tractors"

    tractor_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    email = Column(String(255), ForeignKey("users.email"), nullable=False, index=True)
    tractor_model = Column(String(150), nullable=False)
    location = Column(String(150), nullable=False)
    price = Column(Float, nullable=False)
    photo = Column(String(500), nullable=True)
    available = Column(Boolean, default= True)

    owner = relationship("User", back_populates="tractors")
    bookings = relationship("TractorBooking", back_populates="tractor", cascade="all, delete-orphan")


class TractorBooking(Base):
    __tablename__ = "tractor_bookings"

    booking_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    tractor_id = Column(Integer, ForeignKey("tractors.tractor_id"), nullable=False, index=True)
    email = Column(String(255), ForeignKey("users.email"), nullable=False, index=True)
    delivery_location = Column(String(200), nullable=False)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)

    tractor = relationship("Tractor", back_populates="bookings")
    user = relationship("User", back_populates="bookings")

class UserProfile(Base):
    __tablename__ = "user_profiles"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, ForeignKey("users.email"), unique=True, nullable=False)

    address = Column(String)
    contact_number = Column(String)
    profile_photo = Column(String)  # store filename only

    user = relationship("User", back_populates="profile")



def init_db() -> None:
    Base.metadata.create_all(bind=engine)

def create_user(username: str, email: str, password: str) -> User | None:
    with SessionLocal() as db:
        existing_user = db.query(User).filter(User.email == email).first()
        if existing_user:
            return None
        hashed_password = pwd_context.hash(password)
        user = User(username=username, email=email, password=hashed_password)
        db.add(user)
        db.commit()
        db.refresh(user)
        return user


def get_user_by_email(email: str) -> User | None:
    with SessionLocal() as db:
        return db.query(User).filter(User.email == email).first()


def create_tractor(
    email: str,
    tractor_model: str,
    location: str,
    price: float,
    photo: str | None = None,
) -> Tractor:
    with SessionLocal() as db:
        tractor = Tractor(
            email=email,
            tractor_model=tractor_model,
            location=location,
            price=price,
            photo=photo,
        )
        db.add(tractor)
        db.commit()
        db.refresh(tractor)
        return tractor


def get_all_tractors() -> list[Tractor]:
    with SessionLocal() as db:
        return db.query(Tractor).all()


def create_booking(
    tractor_id: int,
    email: str,
    delivery_location: str,
    start_date: date,
    end_date: date,
) -> TractorBooking:
    with SessionLocal() as db:
        booking = TractorBooking(
            tractor_id=tractor_id,
            email=email,
            delivery_location=delivery_location,
            start_date=start_date,
            end_date=end_date,
        )
        db.add(booking)
        db.commit()
        db.refresh(booking)
        return booking


def get_bookings_by_user(email: str) -> list[TractorBooking]:
    with SessionLocal() as db:
        return db.query(TractorBooking).filter(
            TractorBooking.email == email).all()



def create_or_update_profile(email, address=None, contact=None, photo=None):
    with SessionLocal() as db:
        profile = db.query(UserProfile).filter(
            UserProfile.email == email
        ).first()
        if profile:
            # Only update if value is provided
            if address is not None:
                profile.address = address
            if contact is not None:
                profile.contact_number = contact
            if photo is not None:
                profile.profile_photo = photo
        else:
            profile = UserProfile(
                email=email,
                address=address,
                contact_number=contact,
                profile_photo=photo
            )
        
            db.add(profile)

        db.commit()
        db.refresh(profile)
        return profile