#!/usr/bin/env python3
"""
============================================================
STAFF ACCOMMODATION & BUILDING MANAGEMENT SYSTEM
Saudi Arabia — Single-file Streamlit MVP
============================================================
Tech : Python 3.11+ | Streamlit | SQLAlchemy ORM | SQLite
============================================================
"""

# ============================================================
# SECTION 1 — IMPORTS & GLOBAL CONFIG
# ============================================================
import streamlit as st
import pandas as pd
import os, uuid
from datetime import datetime, date, timedelta

from sqlalchemy import (
    create_engine, Column, Integer, String, Float,
    Boolean, Date, DateTime, ForeignKey, Text
)
from sqlalchemy.orm import sessionmaker, relationship
try:
    from sqlalchemy.orm import declarative_base
except ImportError:
    from sqlalchemy.ext.declarative import declarative_base

from passlib.hash import pbkdf2_sha256          # no native bcrypt binary needed

# ── Paths ────────────────────────────────────
BASE_DIR    = os.path.dirname(os.path.abspath(__file__))
DB_PATH     = os.path.join(BASE_DIR, "accommodation.db")
UPLOADS_DIR = os.path.join(BASE_DIR, "uploads")
os.makedirs(UPLOADS_DIR, exist_ok=True)

# ── Engine  (swap DB_URL to postgres:// later)
DB_URL  = f"sqlite:///{DB_PATH}"
engine  = create_engine(DB_URL, echo=False,
                        connect_args={"check_same_thread": False})
Session = sessionmaker(bind=engine)
Base    = declarative_base()


# ============================================================
# SECTION 2 — ORM MODELS
# ============================================================
class User(Base):
    __tablename__ = "users"
    id                    = Column(Integer, primary_key=True, autoincrement=True)
    username              = Column(String(100), unique=True, nullable=False)
    password_hash         = Column(String(255), nullable=False)
    role                  = Column(String(50),  nullable=False, default="HRViewer")
    department            = Column(String(100), nullable=True)
    is_active             = Column(Boolean, default=True)
    force_password_change = Column(Boolean, default=False)
    created_at            = Column(DateTime, default=datetime.utcnow)


class Building(Base):
    __tablename__ = "buildings"
    id               = Column(Integer, primary_key=True, autoincrement=True)
    building_code    = Column(String(50),  unique=True, nullable=False)
    building_name_en = Column(String(200), nullable=False)
    building_name_ar = Column(String(200), nullable=True)
    city             = Column(String(100), nullable=True)
    district         = Column(String(100), nullable=True)
    address_text     = Column(Text,  nullable=True)
    gps_lat          = Column(Float, nullable=True)
    gps_lng          = Column(Float, nullable=True)
    landlord_name    = Column(String(200), nullable=True)
    landlord_contact = Column(String(100), nullable=True)
    notes            = Column(Text,  nullable=True)
    floors   = relationship("Floor",             back_populates="building", cascade="all, delete-orphan")
    leases   = relationship("Lease",             back_populates="building", cascade="all, delete-orphan")
    tickets  = relationship("MaintenanceTicket", back_populates="building", cascade="all, delete-orphan")


class Floor(Base):
    __tablename__ = "floors"
    id           = Column(Integer, primary_key=True, autoincrement=True)
    building_id  = Column(Integer, ForeignKey("buildings.id"), nullable=False)
    floor_number = Column(Integer, nullable=False)
    floor_label  = Column(String(100), nullable=True)
    building     = relationship("Building", back_populates="floors")
    units        = relationship("Unit",     back_populates="floor", cascade="all, delete-orphan")


class Unit(Base):
    __tablename__ = "units"
    id            = Column(Integer, primary_key=True, autoincrement=True)
    floor_id      = Column(Integer, ForeignKey("floors.id"),    nullable=False)
    building_id   = Column(Integer, ForeignKey("buildings.id"), nullable=False)
    unit_code     = Column(String(50), nullable=False)
    unit_type     = Column(String(20), nullable=False, default="apartment")
    bedrooms      = Column(Integer,    nullable=True)
    max_occupancy = Column(Integer,    nullable=False, default=1)
    furnished     = Column(Boolean,    default=False)
    gender_rule   = Column(String(20), nullable=False, default="mixed")
    notes         = Column(Text,       nullable=True)
    floor       = relationship("Floor",              back_populates="units")
    assignments = relationship("Assignment",         back_populates="unit",  cascade="all, delete-orphan")
    tickets     = relationship("MaintenanceTicket",  back_populates="unit")


class Employee(Base):
    __tablename__ = "employees"
    id                   = Column(Integer, primary_key=True, autoincrement=True)
    employee_id          = Column(String(50),  unique=True, nullable=False)
    full_name            = Column(String(200), nullable=False)
    nationality          = Column(String(100), nullable=True)
    department           = Column(String(100), nullable=True)
    job_title            = Column(String(100), nullable=True)
    manager_email        = Column(String(200), nullable=True)
    phone                = Column(String(50),  nullable=True)
    passport_number      = Column(String(100), nullable=True)
    passport_issue_date  = Column(Date,        nullable=True)
    passport_expiry_date = Column(Date,        nullable=True)
    passport_file_path   = Column(String(500), nullable=True)
    iqama_number         = Column(String(100), nullable=True)
    iqama_expiry_date    = Column(Date,        nullable=True)
    sponsor_name         = Column(String(200), nullable=True)
    iqama_file_path      = Column(String(500), nullable=True)
    assignments          = relationship("Assignment", back_populates="employee", cascade="all, delete-orphan")


class Assignment(Base):
    __tablename__ = "assignments"
    id                = Column(Integer, primary_key=True, autoincrement=True)
    employee_id_fk    = Column(Integer, ForeignKey("employees.id"), nullable=False)
    unit_id           = Column(Integer, ForeignKey("units.id"),     nullable=False)
    room_bed          = Column(String(100), nullable=True)
    start_date        = Column(Date,        nullable=False)
    expected_end_date = Column(Date,        nullable=True)
    move_out_date     = Column(Date,        nullable=True)
    status            = Column(String(20),  nullable=False, default="planned")
    notes             = Column(Text,        nullable=True)
    created_at        = Column(DateTime,    default=datetime.utcnow)
    employee = relationship("Employee", back_populates="assignments")
    unit     = relationship("Unit",     back_populates="assignments")


class Lease(Base):
    __tablename__ = "leases"
    id                   = Column(Integer, primary_key=True, autoincrement=True)
    building_id          = Column(Integer, ForeignKey("buildings.id"), nullable=False)
    contract_ref         = Column(String(100), unique=True, nullable=False)
    start_date           = Column(Date,  nullable=False)
    end_date             = Column(Date,  nullable=False)
    monthly_rent         = Column(Float, nullable=False)
    payment_day_of_month = Column(Integer, nullable=False, default=1)
    renewal_notice_days  = Column(Integer, nullable=False, default=90)
    notes                = Column(Text,  nullable=True)
    building = relationship("Building", back_populates="leases")


class MaintenanceTicket(Base):
    __tablename__ = "maintenance_tickets"
    id           = Column(Integer, primary_key=True, autoincrement=True)
    building_id  = Column(Integer, ForeignKey("buildings.id"), nullable=False)
    unit_id      = Column(Integer, ForeignKey("units.id"),     nullable=True)
    title        = Column(String(200), nullable=False)
    description  = Column(Text,        nullable=True)
    priority     = Column(String(10),  nullable=False, default="low")
    status       = Column(String(20),  nullable=False, default="open")
    created_date = Column(Date,        nullable=False)
    closed_date  = Column(Date,        nullable=True)
    vendor       = Column(String(200), nullable=True)
    cost         = Column(Float,       nullable=True)
    building = relationship("Building",       back_populates="tickets")
    unit     = relationship("Unit",           back_populates="tickets")


class AppConfig(Base):
    """Key-value store for runtime toggles."""
    __tablename__ = "app_config"
    id    = Column(Integer, primary_key=True, autoincrement=True)
    key   = Column(String(100), unique=True, nullable=False)
    value = Column(String(500), nullable=True)


# ============================================================
# SECTION 3 — DB INIT + SEED
# ============================================================
def init_db():
    Base.metadata.create_all(engine)
    session = Session()
    # admin
    if not session.query(User).filter_by(username="admin").first():
        session.add(User(
            username="admin",
            password_hash=pbkdf2_sha256.hash("admin123"),
            role="Admin",
            force_password_change=True
        ))
    # config
    if not session.query(AppConfig).filter_by(key="strict_compliance").first():
        session.add(AppConfig(key="strict_compliance", value="true"))
    # demo
    if not session.query(Building).first():
        _seed_demo(session)
    session.commit()
    session.close()


def _seed_demo(session):
    today = date.today()
    # ─ Buildings ─
    b1 = Building(
        building_code="BLD-RIY-001", building_name_en="Al-Hamra Residence",
        building_name_ar="إقامة الحمراء", city="Riyadh", district="Al-Maliki",
        address_text="King Fahd Street, Block 5, Riyadh",
        gps_lat=24.7136, gps_lng=46.6753,
        landlord_name="Al-Hamra Properties", landlord_contact="+966 11 123 4567",
        notes="Main residential compound"
    )
    b2 = Building(
        building_code="BLD-JED-001", building_name_en="Blue Tower Flats",
        building_name_ar="شقق البرج الأزرق", city="Jeddah", district="Al-Corniche",
        address_text="Corniche Road, Tower 12, Jeddah",
        landlord_name="Jeddah Housing Co.", landlord_contact="+966 12 987 6543"
    )
    session.add_all([b1, b2]); session.flush()

    # ─ Floors ─
    f1a = Floor(building_id=b1.id, floor_number=1, floor_label="Ground Floor")
    f1b = Floor(building_id=b1.id, floor_number=2, floor_label="Second Floor")
    f2a = Floor(building_id=b2.id, floor_number=1, floor_label="Floor 1")
    f2b = Floor(building_id=b2.id, floor_number=2, floor_label="Floor 2")
    session.add_all([f1a, f1b, f2a, f2b]); session.flush()

    # ─ Units ─
    u1 = Unit(floor_id=f1a.id, building_id=b1.id, unit_code="A101",
              unit_type="apartment", bedrooms=2, max_occupancy=4, furnished=True,  gender_rule="family", notes="Corner unit")
    u2 = Unit(floor_id=f1a.id, building_id=b1.id, unit_code="A102",
              unit_type="room",      bedrooms=1, max_occupancy=2, furnished=False, gender_rule="male")
    u3 = Unit(floor_id=f1b.id, building_id=b1.id, unit_code="A201",
              unit_type="apartment", bedrooms=3, max_occupancy=6, furnished=True,  gender_rule="family")
    u4 = Unit(floor_id=f2a.id, building_id=b2.id, unit_code="B101",
              unit_type="villa",     bedrooms=4, max_occupancy=8, furnished=True,  gender_rule="family")
    u5 = Unit(floor_id=f2b.id, building_id=b2.id, unit_code="B201",
              unit_type="apartment", bedrooms=2, max_occupancy=3, furnished=True,  gender_rule="mixed")
    session.add_all([u1, u2, u3, u4, u5]); session.flush()

    # ─ Employees ─
    emp1 = Employee(employee_id="EMP-001", full_name="Ahmed Al-Sayed",
        nationality="Egyptian", department="Engineering", job_title="Senior Engineer",
        phone="+966 50 111 2222",
        passport_number="P12345678",
        passport_issue_date=today - timedelta(days=1095),
        passport_expiry_date=today + timedelta(days=22),   # ⚠ expiring soon
        iqama_number="IQ987654321",
        iqama_expiry_date=today + timedelta(days=200),
        sponsor_name="AMIC Corp")
    emp2 = Employee(employee_id="EMP-002", full_name="Mohammed Al-Qahtani",
        nationality="Saudi", department="Operations", job_title="Operations Manager",
        phone="+966 50 333 4444",
        passport_number="P87654321",
        passport_expiry_date=today + timedelta(days=410),
        iqama_number="IQ111222333",
        iqama_expiry_date=today - timedelta(days=8),       # ⛔ EXPIRED
        sponsor_name="Saudi Aramco")
    emp3 = Employee(employee_id="EMP-003", full_name="Youssef Ibrahim",
        nationality="Jordanian", department="Engineering", job_title="Mechanical Engineer",
        phone="+966 50 555 6666",
        passport_number="P11223344",
        passport_expiry_date=today + timedelta(days=500),
        iqama_number="IQ444555666",
        iqama_expiry_date=today + timedelta(days=41),      # ⚠ 41 days
        sponsor_name="AMIC Corp")
    emp4 = Employee(employee_id="EMP-004", full_name="Sarah Al-Mutairi",
        nationality="Saudi", department="HR", job_title="HR Coordinator",
        phone="+966 50 777 8888",
        passport_number="P99887766",
        passport_expiry_date=today + timedelta(days=600),
        iqama_number="IQ777888999",
        iqama_expiry_date=today + timedelta(days=310))
    session.add_all([emp1, emp2, emp3, emp4]); session.flush()

    # ─ Assignments ─
    session.add(Assignment(employee_id_fk=emp1.id, unit_id=u1.id, room_bed="Room 1",
        start_date=today - timedelta(days=90), expected_end_date=today + timedelta(days=275), status="active"))
    session.add(Assignment(employee_id_fk=emp2.id, unit_id=u2.id,
        start_date=today - timedelta(days=60), expected_end_date=today + timedelta(days=300), status="active"))
    session.add(Assignment(employee_id_fk=emp3.id, unit_id=u1.id, room_bed="Room 2",
        start_date=today - timedelta(days=30), expected_end_date=today + timedelta(days=335), status="active"))
    session.add(Assignment(employee_id_fk=emp4.id, unit_id=u4.id,
        start_date=today + timedelta(days=10), expected_end_date=today + timedelta(days=375), status="planned"))

    # ─ Leases ─
    session.add(Lease(building_id=b1.id, contract_ref="LSE-2024-001",
        start_date=today - timedelta(days=180), end_date=today + timedelta(days=42),
        monthly_rent=18000.0, payment_day_of_month=1, renewal_notice_days=90))
    session.add(Lease(building_id=b2.id, contract_ref="LSE-2024-002",
        start_date=today - timedelta(days=100), end_date=today + timedelta(days=265),
        monthly_rent=25000.0, payment_day_of_month=15, renewal_notice_days=60))

    # ─ Maintenance ─
    session.add(MaintenanceTicket(building_id=b1.id, unit_id=u1.id,
        title="AC Malfunction – A101", description="Air conditioner not cooling.",
        priority="high", status="open", created_date=today - timedelta(days=3)))
    session.add(MaintenanceTicket(building_id=b1.id, unit_id=u2.id,
        title="Kitchen Sink Leak", description="Slow leak under sink.",
        priority="med", status="in_progress", created_date=today - timedelta(days=7),
        vendor="Al-Najm Maintenance", cost=350.0))
    session.add(MaintenanceTicket(building_id=b2.id, unit_id=u4.id,
        title="Garden Fence Repair", description="Perimeter fence damaged.",
        priority="low", status="open", created_date=today - timedelta(days=1)))


# ============================================================
# SECTION 4 — AUTH & CONFIG HELPERS
# ============================================================
def authenticate(username, password):
    session = Session()
    user = session.query(User).filter_by(username=username, is_active=True).first()
    session.close()
    if user and pbkdf2_sha256.verify(password, user.password_hash):
        return user
    return None

def get_config(key):
    session = Session()
    row = session.query(AppConfig).filter_by(key=key).first()
    session.close()
    return row.value if row else None

def set_config(key, value):
    session = Session()
    row = session.query(AppConfig).filter_by(key=key).first()
    if row:
        row.value = value
    else:
        session.add(AppConfig(key=key, value=value))
    session.commit()
    session.close()

def is_strict():
    return get_config("strict_compliance") == "true"

def has_role(*roles):
    return st.session_state.get("role") in roles

def can_edit():
    return has_role("Admin", "AccommodationOfficer")


# ============================================================
# SECTION 5 — SMALL UTILITIES
# ============================================================
def _safe_float(val):
    try:
        return float(val) if val and str(val).strip() else None
    except (ValueError, TypeError):
        return None

def _parse_date(txt):
    if not txt or not str(txt).strip():
        return None
    try:
        return datetime.strptime(str(txt).strip(), "%Y-%m-%d").date()
    except ValueError:
        return None

def save_upload(file, subfolder="docs"):
    if file is None:
        return None
    folder = os.path.join(UPLOADS_DIR, subfolder)
    os.makedirs(folder, exist_ok=True)
    fname = uuid.uuid4().hex + "_" + file.name
    with open(os.path.join(folder, fname), "wb") as fh:
        fh.write(file.getbuffer())
    return os.path.join(subfolder, fname)

def doc_warnings(emp):
    """Returns (passport_msg, iqama_msg) or None."""
    today = date.today()
    pw = iw = None
    if emp.passport_expiry_date:
        d = (emp.passport_expiry_date - today).days
        if   d < 0  : pw = f"⛔ Passport EXPIRED ({-d} days ago)"
        elif d <= 60: pw = f"⚠️  Passport expiring in {d} days"
    if emp.iqama_expiry_date:
        d = (emp.iqama_expiry_date - today).days
        if   d < 0  : iw = f"⛔ Iqama EXPIRED ({-d} days ago)"
        elif d <= 60: iw = f"⚠️  Iqama expiring in {d} days"
    return pw, iw

def active_occ(unit_id):
    session = Session()
    n = session.query(Assignment).filter_by(unit_id=unit_id, status="active").count()
    session.close()
    return n

def dl_csv(label, df, fname):
    st.download_button(label=label, data=df.to_csv(index=False).encode("utf-8"),
                       file_name=fname, mime="text/csv")


# ============================================================
# SECTION 6 — PAGE: LOGIN
# ============================================================
def page_login():
    _, mid, _ = st.columns([1, 2, 1])
    with mid:
        st.markdown("<br><br>", unsafe_allow_html=True)
        st.title("🏢 Staff Accommodation & Building Management")
        st.caption("Saudi Arabia — AMIC Internal Portal")
        st.divider()
        with st.form("login_form", clear_on_submit=False):
            username = st.text_input("Username", placeholder="admin")
            password = st.text_input("Password", type="password")
            submit   = st.form_submit_button("Login", use_container_width=True, type="primary")
        if submit:
            if not username.strip() or not password.strip():
                st.error("Both fields are required.")
                return
            user = authenticate(username.strip(), password.strip())
            if user:
                st.session_state.update(
                    logged_in=True, username=user.username,
                    role=user.role, user_id=user.id,
                    department=user.department,
                    force_pw_change=user.force_password_change,
                    current_page="Dashboard"
                )
                st.rerun()
            else:
                st.error("Invalid username or password.")


# ============================================================
# SECTION 7 — PAGE: DASHBOARD
# ============================================================
def page_dashboard():
    st.title("📊 Dashboard")
    session = Session()
    today   = date.today()

    # ── KPIs ──
    cols = st.columns(5)
    cols[0].metric("🏢 Buildings",          session.query(Building).count())
    cols[1].metric("🏠 Units",              session.query(Unit).count())
    cols[2].metric("👤 Employees",          session.query(Employee).count())
    cols[3].metric("📋 Active Assignments", session.query(Assignment).filter_by(status="active").count())
    cols[4].metric("🔧 Open Tickets",       session.query(MaintenanceTicket).filter(
                                                MaintenanceTicket.status.in_(["open","in_progress"])).count())

    # ── Occupancy overview ──
    st.divider()
    st.subheader("🏠 Occupancy Snapshot")
    bld_rows = []
    for b in session.query(Building).all():
        units = session.query(Unit).filter_by(building_id=b.id).all()
        total_max  = sum(u.max_occupancy for u in units)
        total_occ  = sum(active_occ(u.id) for u in units)
        pct = round((total_occ / total_max * 100), 1) if total_max else 0
        bld_rows.append({"Building": b.building_name_en, "Code": b.building_code,
                         "Units": len(units), "Occupied": total_occ,
                         "Capacity": total_max, "Occ %": pct})
    if bld_rows:
        st.dataframe(pd.DataFrame(bld_rows), use_container_width=True, hide_index=True)

    # ── Doc alerts ──
    st.divider()
    st.subheader("⚠️  Document Expiry Alerts")
    alerts = []
    for e in session.query(Employee).all():
        pw, iw = doc_warnings(e)
        if pw: alerts.append({"Employee": e.full_name, "ID": e.employee_id, "Dept": e.department or "—", "Alert": pw})
        if iw: alerts.append({"Employee": e.full_name, "ID": e.employee_id, "Dept": e.department or "—", "Alert": iw})
    st.dataframe(pd.DataFrame(alerts), use_container_width=True, hide_index=True) if alerts else st.info("No alerts.")

    # ── Lease alerts ──
    exp_leases = session.query(Lease).filter(Lease.end_date >= today,
                                             Lease.end_date <= today + timedelta(days=90)).all()
    if exp_leases:
        st.divider()
        st.subheader("📄 Lease Alerts  (≤ 90 days)")
        rows = []
        for l in exp_leases:
            b = session.get(Building, l.building_id)
            rows.append({"Contract": l.contract_ref,
                         "Building": b.building_name_en if b else "—",
                         "End Date": str(l.end_date),
                         "Days Left": (l.end_date - today).days,
                         "Monthly Rent (SAR)": l.monthly_rent})
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

    # ── Open tickets ──
    st.divider()
    st.subheader("🔧 Open / In-Progress Tickets")
    prio_ord = {"urgent":0,"high":1,"med":2,"low":3}
    open_t = sorted(
        session.query(MaintenanceTicket).filter(
            MaintenanceTicket.status.in_(["open","in_progress"])).all(),
        key=lambda t: prio_ord.get(t.priority, 99))
    if open_t:
        rows = []
        for t in open_t:
            b = session.get(Building, t.building_id)
            u = session.get(Unit, t.unit_id) if t.unit_id else None
            rows.append({"Title": t.title, "Building": b.building_name_en if b else "—",
                         "Unit": u.unit_code if u else "—",
                         "Priority": t.priority.upper(), "Status": t.status,
                         "Created": str(t.created_date)})
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
    else:
        st.info("No open tickets.")
    session.close()


# ============================================================
# SECTION 8 — PAGE: BUILDINGS & STRUCTURE
# ============================================================
def page_buildings():
    st.title("🏢 Buildings & Structure")
    session = Session()

    # ── Create Building ──
    if can_edit():
        with st.expander("➕ Create New Building", expanded=False):
            with st.form("form_new_bld", clear_on_submit=True):
                bc   = st.text_input("Building Code *", placeholder="BLD-RIY-003")
                bne  = st.text_input("Name (EN) *")
                bna  = st.text_input("Name (AR)")
                c1, c2 = st.columns(2)
                city     = c1.text_input("City")
                district = c2.text_input("District")
                addr     = st.text_input("Address")
                c1, c2   = st.columns(2)
                lat  = c1.text_input("GPS Lat")
                lng  = c2.text_input("GPS Lng")
                c1, c2   = st.columns(2)
                ln   = c1.text_input("Landlord Name")
                lc   = c2.text_input("Landlord Contact")
                notes = st.text_area("Notes")
                ok = st.form_submit_button("Create", type="primary")
            if ok:
                bc = bc.strip()
                if not bc or not bne.strip():
                    st.error("Code & Name (EN) required.")
                elif session.query(Building).filter_by(building_code=bc).first():
                    st.error(f"Code '{bc}' already exists.")
                else:
                    session.add(Building(
                        building_code=bc, building_name_en=bne.strip(),
                        building_name_ar=bna or None, city=city or None,
                        district=district or None, address_text=addr or None,
                        gps_lat=_safe_float(lat), gps_lng=_safe_float(lng),
                        landlord_name=ln or None, landlord_contact=lc or None,
                        notes=notes or None))
                    session.commit()
                    st.success(f"✅ Building '{bne.strip()}' created."); st.rerun()

    # ── List ──
    buildings = session.query(Building).order_by(Building.building_code).all()
    if not buildings:
        st.info("No buildings yet."); session.close(); return

    for b in buildings:
        with st.expander(f"🏢  {b.building_code}  —  {b.building_name_en}", expanded=False):
            col_info, col_del = st.columns([5, 1])
            with col_info:
                st.caption(f"AR: {b.building_name_ar or '—'}  |  City: {b.city or '—'}  |  District: {b.district or '—'}")
                st.caption(f"Address: {b.address_text or '—'}  |  GPS: ({b.gps_lat or '—'}, {b.gps_lng or '—'})")
                st.caption(f"Landlord: {b.landlord_name or '—'}  · Contact: {b.landlord_contact or '—'}")
                if b.notes: st.caption(f"Notes: {b.notes}")
            with col_del:
                if can_edit() and st.button("🗑️ Del", key=f"del_b_{b.id}"):
                    session.delete(b); session.commit()
                    st.success("Deleted."); st.rerun()

            # ── Add floor ──
            if can_edit():
                with st.expander("  ➕ Add Floor", expanded=False):
                    with st.form(f"frm_fl_{b.id}", clear_on_submit=True):
                        fn = st.number_input("Floor #", min_value=0, step=1, value=1)
                        fl_lbl = st.text_input("Label (optional)")
                        ok = st.form_submit_button("Add Floor")
                    if ok:
                        if session.query(Floor).filter_by(building_id=b.id, floor_number=fn).first():
                            st.error(f"Floor {fn} exists.")
                        else:
                            session.add(Floor(building_id=b.id, floor_number=fn, floor_label=fl_lbl or None))
                            session.commit(); st.success(f"Floor {fn} added."); st.rerun()

            # ── Floors + Units ──
            for fl in session.query(Floor).filter_by(building_id=b.id).order_by(Floor.floor_number).all():
                lbl = f"Floor {fl.floor_number}" + (f" — {fl.floor_label}" if fl.floor_label else "")
                st.markdown(f"  **{lbl}**")

                # add unit
                if can_edit():
                    with st.expander(f"    ➕ Add Unit to {lbl}", expanded=False):
                        with st.form(f"frm_u_{fl.id}", clear_on_submit=True):
                            uc   = st.text_input("Unit Code *")
                            ut   = st.selectbox("Type", ["apartment","room","villa"])
                            bed  = st.number_input("Bedrooms", min_value=0, max_value=20, value=1)
                            mocc = st.number_input("Max Occupancy", min_value=1, max_value=50, value=2)
                            furn = st.checkbox("Furnished")
                            gr   = st.selectbox("Gender Rule", ["male","female","family","mixed"])
                            un   = st.text_area("Notes")
                            ok   = st.form_submit_button("Add Unit")
                        if ok:
                            uc = uc.strip()
                            if not uc:
                                st.error("Unit code required.")
                            elif session.query(Unit).filter_by(building_id=b.id, unit_code=uc).first():
                                st.error(f"Code '{uc}' exists in this building.")
                            else:
                                session.add(Unit(floor_id=fl.id, building_id=b.id, unit_code=uc,
                                    unit_type=ut, bedrooms=bed, max_occupancy=mocc,
                                    furnished=furn, gender_rule=gr, notes=un or None))
                                session.commit(); st.success("Unit added."); st.rerun()

                # unit table
                units = session.query(Unit).filter_by(floor_id=fl.id).order_by(Unit.unit_code).all()
                if units:
                    rows = []
                    for u in units:
                        o = active_occ(u.id)
                        rows.append({"Code": u.unit_code, "Type": u.unit_type, "Beds": u.bedrooms,
                                     "Max Occ": u.max_occupancy, "Current": o,
                                     "Flag": "⛔ OVER" if o > u.max_occupancy else ("🟡 Full" if o == u.max_occupancy else "✅"),
                                     "Furnished": "Yes" if u.furnished else "No", "Gender": u.gender_rule})
                    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
                else:
                    st.caption("    (no units)")

                if can_edit():
                    if st.button(f"    🗑️ Delete Floor {fl.floor_number}", key=f"del_fl_{fl.id}"):
                        session.delete(fl); session.commit()
                        st.success("Floor deleted."); st.rerun()

    session.close()


# ============================================================
# SECTION 9 — PAGE: EMPLOYEES
# ============================================================
def page_employees():
    st.title("👤 Employees")
    session = Session()
    dept_scope = st.session_state.get("department") if has_role("Manager") else None

    if can_edit():
        with st.expander("➕ Create Employee", expanded=False):
            with st.form("frm_new_emp", clear_on_submit=True):
                c1, c2 = st.columns(2)
                eid   = c1.text_input("Employee ID *")
                fname = c2.text_input("Full Name *")
                c1, c2, c3 = st.columns(3)
                nat  = c1.text_input("Nationality")
                dept = c2.text_input("Department")
                jt   = c3.text_input("Job Title")
                c1, c2 = st.columns(2)
                me    = c1.text_input("Manager Email")
                phone = c2.text_input("Phone")
                st.markdown("**📘 Passport**")
                c1, c2, c3 = st.columns(3)
                pn      = c1.text_input("Passport No.")
                pid_txt = c2.text_input("Passport Issue Date")
                ped_txt = c3.text_input("Passport Expiry Date")
                p_up    = st.file_uploader("Passport copy", type=["pdf","jpg","jpeg","png"], key="p_up")
                st.markdown("**📗 Iqama**")
                c1, c2, c3 = st.columns(3)
                iqn     = c1.text_input("Iqama No.")
                iqe_txt = c2.text_input("Iqama Expiry Date")
                sn      = c3.text_input("Sponsor")
                iq_up   = st.file_uploader("Iqama copy", type=["pdf","jpg","jpeg","png"], key="iq_up")
                ok = st.form_submit_button("Create", type="primary")
            if ok:
                eid = eid.strip()
                if not eid or not fname.strip():
                    st.error("ID & Name required.")
                elif session.query(Employee).filter_by(employee_id=eid).first():
                    st.error(f"ID '{eid}' exists.")
                else:
                    session.add(Employee(
                        employee_id=eid, full_name=fname.strip(),
                        nationality=nat or None, department=dept or None,
                        job_title=jt or None, manager_email=me or None, phone=phone or None,
                        passport_number=pn or None,
                        passport_issue_date=_parse_date(pid_txt),
                        passport_expiry_date=_parse_date(ped_txt),
                        passport_file_path=save_upload(p_up, "passports"),
                        iqama_number=iqn or None,
                        iqama_expiry_date=_parse_date(iqe_txt),
                        sponsor_name=sn or None,
                        iqama_file_path=save_upload(iq_up, "iqamas")))
                    session.commit()
                    st.success(f"✅ '{fname.strip()}' created."); st.rerun()

    # ── Search ──
    search = st.text_input("🔍 Search name / ID / department", placeholder="e.g. EMP-001")

    q = session.query(Employee)
    if dept_scope:
        q = q.filter(Employee.department == dept_scope)
    if search:
        q = q.filter(
            Employee.full_name.ilike(f"%{search}%")  |
            Employee.employee_id.ilike(f"%{search}%") |
            Employee.department.ilike(f"%{search}%"))
    employees = q.order_by(Employee.employee_id).all()

    if not employees:
        st.info("No employees match."); session.close(); return

    # ── Summary table ──
    rows = []
    for e in employees:
        pw, iw = doc_warnings(e)
        rows.append({"ID": e.employee_id, "Name": e.full_name,
                     "Nationality": e.nationality or "—",
                     "Department": e.department or "—",
                     "Job Title": e.job_title or "—",
                     "Alerts": "; ".join(filter(None, [pw, iw])) or "✅ OK"})
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

    # ── Detail + history ──
    opts = [f"{e.employee_id} — {e.full_name}" for e in employees]
    sel = st.selectbox("Select employee for detail / assignment history", opts, index=None)
    if sel:
        eid_sel = sel.split(" — ")[0]
        emp = session.query(Employee).filter_by(employee_id=eid_sel).first()
        st.divider()
        st.markdown(f"### 👤 {emp.full_name}  `{emp.employee_id}`")
        st.markdown(f"Dept: **{emp.department}** | Job: **{emp.job_title}** | Nat: **{emp.nationality}**")
        if emp.phone: st.caption(f"📞 {emp.phone}")
        pw, iw = doc_warnings(emp)
        if pw: st.warning(pw)
        if iw: st.warning(iw)
        c1, c2 = st.columns(2)
        c1.caption(f"📘 Passport: {emp.passport_number or '—'} | Exp: {emp.passport_expiry_date or '—'}")
        c2.caption(f"📗 Iqama: {emp.iqama_number or '—'} | Exp: {emp.iqama_expiry_date or '—'} | Sponsor: {emp.sponsor_name or '—'}")

        # current + history
        asgns = session.query(Assignment).filter_by(employee_id_fk=emp.id).order_by(Assignment.created_at.desc()).all()
        if asgns:
            st.markdown("**📋 Assignment History**")
            hist = []
            for a in asgns:
                u = session.get(Unit, a.unit_id)
                b = session.get(Building, u.building_id) if u else None
                hist.append({"Status": a.status,
                             "Building": b.building_name_en if b else "—",
                             "Unit": u.unit_code if u else "—",
                             "Room/Bed": a.room_bed or "—",
                             "Start": str(a.start_date),
                             "Exp End": str(a.expected_end_date) if a.expected_end_date else "—",
                             "Move Out": str(a.move_out_date) if a.move_out_date else "—"})
            st.dataframe(pd.DataFrame(hist), use_container_width=True, hide_index=True)
        else:
            st.info("No assignments.")

        if can_edit():
            if st.button(f"🗑️ Delete {emp.full_name}", key=f"del_emp_{emp.id}"):
                session.delete(emp); session.commit()
                st.success("Employee deleted."); st.rerun()
    session.close()


# ============================================================
# SECTION 10 — PAGE: ASSIGNMENTS
# ============================================================
def page_assignments():
    st.title("📋 Accommodation Assignments")
    session = Session()
    today   = date.today()
    strict  = is_strict()

    # ── Create ──
    if can_edit():
        with st.expander("➕ Create Assignment", expanded=False):
            employees = session.query(Employee).order_by(Employee.employee_id).all()
            units     = session.query(Unit).all()
            emp_opts  = [f"{e.employee_id} — {e.full_name}" for e in employees]
            unit_opts = []
            for u in units:
                b = session.get(Building, u.building_id)
                occ = active_occ(u.id)
                flag = " [FULL]" if occ >= u.max_occupancy else ""
                unit_opts.append(f"{u.id}|{u.unit_code} — {b.building_name_en if b else ''} (max {u.max_occupancy}, active {occ}){flag}")

            with st.form("frm_new_asgn", clear_on_submit=False):
                sel_e = st.selectbox("Employee *", emp_opts,  index=None)
                sel_u = st.selectbox("Unit *",     unit_opts, index=None)
                rb    = st.text_input("Room / Bed (optional)")
                c1, c2 = st.columns(2)
                sd  = c1.date_input("Start Date *",      value=today)
                eed = c2.date_input("Expected End Date", value=today + timedelta(days=365))
                status = st.selectbox("Status", ["planned","active","checked_out","transferred"])
                notes  = st.text_area("Notes")
                ok = st.form_submit_button("Create Assignment", type="primary")

            if ok:
                if not sel_e or not sel_u:
                    st.error("Employee and Unit are required.")
                else:
                    eid_v  = sel_e.split(" — ")[0]
                    uid_v  = int(sel_u.split("|")[0])
                    emp    = session.query(Employee).filter_by(employee_id=eid_v).first()
                    unit   = session.get(Unit, uid_v)
                    blocked = False

                    # Compliance
                    if emp:
                        for doc_name, exp_d in [("Passport", emp.passport_expiry_date),
                                                ("Iqama",    emp.iqama_expiry_date)]:
                            if exp_d and exp_d < today:
                                if strict:
                                    st.error(f"⛔ {doc_name} EXPIRED – blocked (strict compliance ON). Update document first.")
                                    blocked = True
                                else:
                                    st.warning(f"⚠️ {doc_name} EXPIRED – strict OFF, proceeding with warning.")
                            elif exp_d and (exp_d - today).days <= 60:
                                st.warning(f"⚠️ {doc_name} expiring in {(exp_d - today).days} days.")

                    # Max occupancy gate
                    if not blocked and status == "active":
                        if active_occ(uid_v) >= unit.max_occupancy:
                            st.error(f"⛔ Unit {unit.unit_code} is at max occupancy ({unit.max_occupancy}).")
                            blocked = True

                    if not blocked:
                        session.add(Assignment(
                            employee_id_fk=emp.id, unit_id=uid_v,
                            room_bed=rb or None, start_date=sd,
                            expected_end_date=eed, status=status,
                            notes=notes or None))
                        session.commit()
                        st.success("✅ Assignment created."); st.rerun()

    # ── List + filters ──
    st.divider()
    st.subheader("All Assignments")
    c1, c2, c3 = st.columns(3)
    f_status  = c1.selectbox("Status",   ["All","planned","active","checked_out","transferred"], key="asgn_filter_status")
    bld_names = [b.building_name_en for b in session.query(Building).all()]
    f_bld     = c2.selectbox("Building", ["All"] + bld_names)
    f_emp     = c3.text_input("Employee search")

    q = session.query(Assignment)
    if f_status != "All":
        q = q.filter(Assignment.status == f_status)

    rows = []
    for a in q.order_by(Assignment.created_at.desc()).all():
        emp  = session.get(Employee, a.employee_id_fk)
        unit = session.get(Unit, a.unit_id)
        bld  = session.get(Building, unit.building_id) if unit else None
        if f_bld  != "All" and (not bld or bld.building_name_en != f_bld): continue
        if f_emp  and emp and f_emp.lower() not in (emp.full_name + emp.employee_id).lower(): continue
        rows.append({"ID": a.id, "Employee": emp.full_name if emp else "—",
                     "EmpID": emp.employee_id if emp else "—",
                     "Building": bld.building_name_en if bld else "—",
                     "Unit": unit.unit_code if unit else "—",
                     "Room/Bed": a.room_bed or "—", "Status": a.status,
                     "Start": str(a.start_date),
                     "Exp End": str(a.expected_end_date) if a.expected_end_date else "—",
                     "Move Out": str(a.move_out_date) if a.move_out_date else "—"})

    if rows:
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
        # ── Update ──
        if can_edit():
            st.divider()
            st.markdown("**Update an Assignment**")
            upd_id = st.selectbox("Assignment ID", [r["ID"] for r in rows], index=None)
            if upd_id:
                asgn = session.get(Assignment, upd_id)
                statuses = ["planned","active","checked_out","transferred"]
                c1, c2, c3 = st.columns(3)
                ns  = c1.selectbox("New Status", statuses, index=statuses.index(asgn.status), key="asgn_upd_status")
                mod = c2.date_input("Move-out Date", value=asgn.move_out_date or today, key="asgn_upd_moveout")
                nu  = c3.text_input("Notes", value=asgn.notes or "", key="asgn_upd_notes")
                if st.button("💾 Save Update", type="primary"):
                    if ns == "active" and asgn.status != "active":
                        unit = session.get(Unit, asgn.unit_id)
                        if active_occ(asgn.unit_id) >= unit.max_occupancy:
                            st.error(f"⛔ Unit {unit.unit_code} at max ({unit.max_occupancy}).")
                            session.close(); return
                    asgn.status = ns
                    asgn.notes  = nu or None
                    if ns == "checked_out":
                        asgn.move_out_date = mod
                    session.commit(); st.success("✅ Updated."); st.rerun()
    else:
        st.info("No assignments match filters.")
    session.close()


# ============================================================
# SECTION 11 — PAGE: LEASES
# ============================================================
def page_leases():
    st.title("📄 Leases & Contracts")
    session = Session()
    today   = date.today()
    buildings = session.query(Building).all()

    # ── Create ──
    if can_edit():
        with st.expander("➕ Create Lease", expanded=False):
            bld_opts = [f"{b.id}|{b.building_code} — {b.building_name_en}" for b in buildings]
            with st.form("frm_new_lease", clear_on_submit=True):
                sel_b  = st.selectbox("Building *", bld_opts, index=None)
                cref   = st.text_input("Contract Ref *", placeholder="LSE-2025-003")
                c1, c2 = st.columns(2)
                sd  = c1.date_input("Start *", value=today)
                ed  = c2.date_input("End *",   value=today + timedelta(days=365))
                c1, c2, c3 = st.columns(3)
                rent  = c1.number_input("Monthly Rent (SAR)", min_value=0.0, step=500.0)
                pay_d = c2.number_input("Payment Day",        min_value=1, max_value=31, value=1)
                rn_d  = c3.number_input("Renewal Notice Days",min_value=1, max_value=365, value=90)
                notes = st.text_area("Notes")
                ok = st.form_submit_button("Create Lease", type="primary")
            if ok:
                if not sel_b or not cref.strip():
                    st.error("Building and Contract Ref required.")
                elif session.query(Lease).filter_by(contract_ref=cref.strip()).first():
                    st.error(f"'{cref.strip()}' already exists.")
                else:
                    session.add(Lease(
                        building_id=int(sel_b.split("|")[0]),
                        contract_ref=cref.strip(), start_date=sd, end_date=ed,
                        monthly_rent=rent, payment_day_of_month=pay_d,
                        renewal_notice_days=rn_d, notes=notes or None))
                    session.commit()
                    st.success(f"✅ Lease '{cref.strip()}' created."); st.rerun()

    # ── List ──
    st.divider()
    st.subheader("All Leases")
    leases = session.query(Lease).order_by(Lease.end_date).all()
    if leases:
        rows = []
        for l in leases:
            b = session.get(Building, l.building_id)
            days_left = (l.end_date - today).days
            flag = ""
            if   days_left < 0 : flag = "⛔ EXPIRED"
            elif days_left <= l.renewal_notice_days: flag = f"⚠️ Renew within {l.renewal_notice_days}d"
            else: flag = "✅ OK"
            rows.append({"Contract": l.contract_ref,
                         "Building": b.building_name_en if b else "—",
                         "Start": str(l.start_date), "End": str(l.end_date),
                         "Days Left": days_left,
                         "Rent (SAR/mo)": l.monthly_rent,
                         "Pay Day": l.payment_day_of_month,
                         "Renew Notice (d)": l.renewal_notice_days,
                         "Status": flag})
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

        # delete
        if can_edit():
            st.divider()
            del_ref = st.selectbox("Delete lease by ref", [None] + [l.contract_ref for l in leases])
            if del_ref and st.button("🗑️ Delete selected", type="secondary"):
                l = session.query(Lease).filter_by(contract_ref=del_ref).first()
                if l:
                    session.delete(l); session.commit()
                    st.success("Lease deleted."); st.rerun()
    else:
        st.info("No leases.")
    session.close()


# ============================================================
# SECTION 12 — PAGE: MAINTENANCE
# ============================================================
def page_maintenance():
    st.title("🔧 Maintenance Tickets")
    session = Session()
    today   = date.today()

    # ── Create ──
    if can_edit():
        with st.expander("➕ Create Ticket", expanded=False):
            buildings = session.query(Building).all()
            bld_opts  = [f"{b.id}|{b.building_code} — {b.building_name_en}" for b in buildings]
            with st.form("frm_new_ticket", clear_on_submit=True):
                sel_b  = st.selectbox("Building *", bld_opts, index=None)
                # unit will depend on building – show all; user picks
                all_units = session.query(Unit).all()
                unit_opts = [f"{u.id}|{u.unit_code}" for u in all_units]
                sel_u  = st.selectbox("Unit (optional)", [None] + unit_opts)
                title  = st.text_input("Title *")
                desc   = st.text_area("Description")
                c1, c2 = st.columns(2)
                prio   = c1.selectbox("Priority", ["low","med","high","urgent"])
                status = c2.selectbox("Status",   ["open","in_progress","closed"])
                c1, c2 = st.columns(2)
                vendor = c1.text_input("Vendor")
                cost   = c2.text_input("Cost (SAR)")
                ok = st.form_submit_button("Create Ticket", type="primary")
            if ok:
                if not sel_b or not title.strip():
                    st.error("Building and Title required.")
                else:
                    uid_v = int(sel_u.split("|")[0]) if sel_u else None
                    session.add(MaintenanceTicket(
                        building_id=int(sel_b.split("|")[0]),
                        unit_id=uid_v, title=title.strip(),
                        description=desc or None,
                        priority=prio, status=status,
                        created_date=today,
                        closed_date=today if status == "closed" else None,
                        vendor=vendor or None,
                        cost=_safe_float(cost)))
                    session.commit()
                    st.success("✅ Ticket created."); st.rerun()

    # ── Filters ──
    st.divider()
    st.subheader("All Tickets")
    c1, c2, c3 = st.columns(3)
    f_status = c1.selectbox("Filter Status", ["All","open","in_progress","closed"], key="maint_filter_status")
    f_prio   = c2.selectbox("Priority", ["All","urgent","high","med","low"], key="maint_filter_prio")
    bld_names = [b.building_name_en for b in session.query(Building).all()]
    f_bld    = c3.selectbox("Building", ["All"] + bld_names)

    q = session.query(MaintenanceTicket)
    if f_status != "All": q = q.filter(MaintenanceTicket.status == f_status)
    if f_prio   != "All": q = q.filter(MaintenanceTicket.priority == f_prio)

    prio_order = {"urgent":0,"high":1,"med":2,"low":3}
    tickets = sorted(q.order_by(MaintenanceTicket.created_date.desc()).all(),
                     key=lambda t: prio_order.get(t.priority, 99))

    rows = []
    for t in tickets:
        b = session.get(Building, t.building_id)
        u = session.get(Unit, t.unit_id) if t.unit_id else None
        if f_bld != "All" and (not b or b.building_name_en != f_bld): continue
        rows.append({"ID": t.id, "Title": t.title,
                     "Building": b.building_name_en if b else "—",
                     "Unit": u.unit_code if u else "—",
                     "Priority": t.priority.upper(), "Status": t.status,
                     "Created": str(t.created_date),
                     "Closed": str(t.closed_date) if t.closed_date else "—",
                     "Vendor": t.vendor or "—",
                     "Cost (SAR)": t.cost if t.cost else "—"})

    if rows:
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
        # ── Update ──
        if can_edit():
            st.divider()
            st.markdown("**Update a Ticket**")
            upd_id = st.selectbox("Ticket ID", [r["ID"] for r in rows], index=None)
            if upd_id:
                ticket = session.get(MaintenanceTicket, upd_id)
                statuses  = ["open","in_progress","closed"]
                c1, c2 = st.columns(2)
                ns  = c1.selectbox("Update Status", statuses, index=statuses.index(ticket.status), key="maint_update_status")
                nv  = c2.text_input("Vendor", value=ticket.vendor or "", key="maint_update_vendor")
                nc  = st.text_input("Cost (SAR)", value=str(ticket.cost) if ticket.cost else "", key="maint_update_cost")
                if st.button("💾 Save", type="primary"):
                    ticket.status = ns
                    ticket.vendor = nv or None
                    ticket.cost   = _safe_float(nc)
                    if ns == "closed" and not ticket.closed_date:
                        ticket.closed_date = today
                    session.commit(); st.success("✅ Updated."); st.rerun()
    else:
        st.info("No tickets match filters.")

    # ── Summary by building ──
    st.divider()
    st.subheader("📊 Tickets by Building")
    summary = []
    for b in session.query(Building).all():
        all_t  = session.query(MaintenanceTicket).filter_by(building_id=b.id).count()
        open_t = session.query(MaintenanceTicket).filter_by(building_id=b.id, status="open").count()
        ip_t   = session.query(MaintenanceTicket).filter_by(building_id=b.id, status="in_progress").count()
        cl_t   = session.query(MaintenanceTicket).filter_by(building_id=b.id, status="closed").count()
        summary.append({"Building": b.building_name_en, "Total": all_t,
                        "Open": open_t, "In Progress": ip_t, "Closed": cl_t})
    if summary:
        st.dataframe(pd.DataFrame(summary), use_container_width=True, hide_index=True)

    session.close()


# ============================================================
# SECTION 13 — PAGE: REPORTS & SEARCH
# ============================================================
def page_reports():
    st.title("📊 Reports & Search")
    session = Session()
    today   = date.today()

    tab_emp, tab_unit, tab_occ, tab_vac, tab_docs = st.tabs([
        "Employee Search", "Unit Search", "Occupancy", "Vacant Units", "Document Expiry"])

    # ── Employee Search ──
    with tab_emp:
        st.subheader("🔍 Search Employee → Current Accommodation")
        srch = st.text_input("Name, ID, or Department")
        q = session.query(Employee)
        if srch:
            q = q.filter(
                Employee.full_name.ilike(f"%{srch}%")  |
                Employee.employee_id.ilike(f"%{srch}%") |
                Employee.department.ilike(f"%{srch}%"))
        rows = []
        for e in q.all():
            # latest active assignment
            active = session.query(Assignment).filter_by(
                employee_id_fk=e.id, status="active").order_by(Assignment.created_at.desc()).first()
            bld_name = unit_code = floor_num = "—"
            if active:
                u = session.get(Unit, active.unit_id)
                if u:
                    unit_code = u.unit_code
                    fl = session.get(Floor, u.floor_id)
                    if fl: floor_num = str(fl.floor_number)
                    b = session.get(Building, u.building_id)
                    if b: bld_name = b.building_name_en
            rows.append({"EmpID": e.employee_id, "Name": e.full_name,
                         "Dept": e.department or "—",
                         "Building": bld_name, "Floor": floor_num,
                         "Unit": unit_code,
                         "Assign Status": active.status if active else "None"})
        if rows:
            df = pd.DataFrame(rows)
            st.dataframe(df, use_container_width=True, hide_index=True)
            dl_csv("⬇️ Export CSV", df, "employee_search.csv")
        else:
            st.info("No results.")

    # ── Unit Search ──
    with tab_unit:
        st.subheader("🔍 Search Unit → Current Occupants")
        buildings = session.query(Building).all()
        sel_b = st.selectbox("Building", [None] + [f"{b.id}|{b.building_name_en}" for b in buildings])
        srch_u = st.text_input("Unit Code")
        q = session.query(Unit)
        if sel_b:
            q = q.filter(Unit.building_id == int(sel_b.split("|")[0]))
        if srch_u:
            q = q.filter(Unit.unit_code.ilike(f"%{srch_u}%"))
        for u in q.all():
            occ = active_occ(u.id)
            b = session.get(Building, u.building_id)
            fl = session.get(Floor, u.floor_id)
            flag = "⛔ OVER CAPACITY" if occ > u.max_occupancy else ("🟡 Full" if occ == u.max_occupancy else "✅ Available")
            st.markdown(f"---\n**Unit {u.unit_code}** — {b.building_name_en if b else '—'}, Floor {fl.floor_number if fl else '—'}")
            st.caption(f"Type: {u.unit_type} | Beds: {u.bedrooms} | Max Occ: {u.max_occupancy} | Current Active: {occ} | {flag}")
            # occupants
            actives = session.query(Assignment).filter_by(unit_id=u.id, status="active").all()
            if actives:
                occ_rows = []
                for a in actives:
                    e = session.get(Employee, a.employee_id_fk)
                    occ_rows.append({"Employee": e.full_name if e else "—",
                                     "EmpID": e.employee_id if e else "—",
                                     "Room/Bed": a.room_bed or "—",
                                     "Since": str(a.start_date)})
                st.dataframe(pd.DataFrame(occ_rows), use_container_width=True, hide_index=True)
            else:
                st.info("  No active occupants.")

    # ── Occupancy % by Building ──
    with tab_occ:
        st.subheader("🏢 Occupancy % by Building")
        rows = []
        for b in session.query(Building).all():
            units = session.query(Unit).filter_by(building_id=b.id).all()
            total_max = sum(u.max_occupancy for u in units)
            total_occ = sum(active_occ(u.id) for u in units)
            pct = round((total_occ / total_max * 100), 1) if total_max else 0
            rows.append({"Building": b.building_name_en, "Code": b.building_code,
                         "Units": len(units), "Active Occupants": total_occ,
                         "Max Capacity": total_max, "Occupancy %": pct})
        if rows:
            df = pd.DataFrame(rows)
            st.dataframe(df, use_container_width=True, hide_index=True)
            dl_csv("⬇️ Export Occupancy CSV", df, "occupancy_report.csv")
        else:
            st.info("No data.")

    # ── Vacant Units ──
    with tab_vac:
        st.subheader("🏠 Vacant Units (0 active assignments)")
        rows = []
        for u in session.query(Unit).all():
            if active_occ(u.id) == 0:
                b = session.get(Building, u.building_id)
                fl = session.get(Floor, u.floor_id)
                rows.append({"Building": b.building_name_en if b else "—",
                             "Floor": fl.floor_number if fl else "—",
                             "Unit Code": u.unit_code, "Type": u.unit_type,
                             "Beds": u.bedrooms, "Max Occ": u.max_occupancy,
                             "Furnished": "Yes" if u.furnished else "No",
                             "Gender Rule": u.gender_rule})
        if rows:
            df = pd.DataFrame(rows)
            st.dataframe(df, use_container_width=True, hide_index=True)
            dl_csv("⬇️ Export Vacant CSV", df, "vacant_units.csv")
        else:
            st.info("All units have at least one occupant.")

    # ── Document Expiry (30 / 60 / 90 days) ──
    with tab_docs:
        st.subheader("📅 Passport / Iqama Expiry Report")
        c1, c2 = st.columns(2)
        threshold = c1.selectbox("Show expiring within", [30, 60, 90])
        include_expired = c2.checkbox("Include already expired", value=True)

        rows = []
        for e in session.query(Employee).all():
            for doc_name, exp_d in [("Passport", e.passport_expiry_date),
                                    ("Iqama",    e.iqama_expiry_date)]:
                if exp_d is None: continue
                d = (exp_d - today).days
                if d < 0 and not include_expired: continue
                if d <= threshold:
                    rows.append({"Employee": e.full_name, "EmpID": e.employee_id,
                                 "Department": e.department or "—",
                                 "Document": doc_name, "Expiry Date": str(exp_d),
                                 "Days Left": d,
                                 "Status": "EXPIRED" if d < 0 else f"Expiring in {d}d"})
        if rows:
            df = pd.DataFrame(rows)
            st.dataframe(df, use_container_width=True, hide_index=True)
            dl_csv(f"⬇️ Export Expiry Report (≤{threshold}d)", df, f"doc_expiry_{threshold}d.csv")
        else:
            st.info(f"No documents expiring within {threshold} days.")
    session.close()


# ============================================================
# SECTION 14 — PAGE: ADMIN
# ============================================================
def page_admin():
    if not has_role("Admin"):
        st.warning("Admin access only."); return
    st.title("⚙️ Admin Panel")
    session = Session()

    # ── Strict compliance toggle ──
    current_strict = is_strict()
    st.subheader("Compliance Settings")
    toggle = st.toggle("Strict Compliance Mode",
                       value=current_strict,
                       help="When ON, assignments are BLOCKED if passport/iqama is expired.")
    if toggle != current_strict:
        set_config("strict_compliance", str(toggle).lower())
        st.success(f"Strict compliance set to {'ON' if toggle else 'OFF'}.")

    # ── Force-change password warning ──
    if st.session_state.get("force_pw_change"):
        st.warning("🔐 You are using the default admin password. Please change it below.")

    # ── Change admin password ──
    st.divider()
    st.subheader("🔐 Change Admin Password")
    with st.form("frm_pw", clear_on_submit=True):
        new_pw  = st.text_input("New Password", type="password")
        new_pw2 = st.text_input("Confirm",      type="password")
        ok = st.form_submit_button("Change Password", type="primary")
    if ok:
        if not new_pw or not new_pw2:
            st.error("Both fields required.")
        elif new_pw != new_pw2:
            st.error("Passwords don't match.")
        elif len(new_pw) < 6:
            st.error("Password must be ≥ 6 chars.")
        else:
            admin = session.query(User).filter_by(username="admin").first()
            admin.password_hash = pbkdf2_sha256.hash(new_pw)
            admin.force_password_change = False
            session.commit()
            st.session_state["force_pw_change"] = False
            st.success("✅ Password changed.")

    # ── User management ──
    st.divider()
    st.subheader("👥 Users")
    with st.expander("➕ Add User", expanded=False):
        with st.form("frm_add_user", clear_on_submit=True):
            uname = st.text_input("Username *")
            upwd  = st.text_input("Password *",   type="password")
            urole = st.selectbox("Role", ["Admin","AccommodationOfficer","HRViewer","Manager"])
            udept = st.text_input("Department (required for Manager role)")
            ok = st.form_submit_button("Add User", type="primary")
        if ok:
            uname = uname.strip()
            if not uname or not upwd:
                st.error("Username and password required.")
            elif session.query(User).filter_by(username=uname).first():
                st.error(f"'{uname}' already exists.")
            elif urole == "Manager" and not udept.strip():
                st.error("Department is required for Manager role.")
            else:
                session.add(User(
                    username=uname,
                    password_hash=pbkdf2_sha256.hash(upwd),
                    role=urole,
                    department=udept.strip() or None))
                session.commit()
                st.success(f"✅ User '{uname}' ({urole}) created."); st.rerun()

    # user table
    users = session.query(User).order_by(User.username).all()
    rows  = []
    for u in users:
        rows.append({"Username": u.username, "Role": u.role,
                     "Department": u.department or "—",
                     "Active": "Yes" if u.is_active else "No",
                     "Force PW Change": "Yes" if u.force_password_change else "No",
                     "Created": str(u.created_at)[:10] if u.created_at else "—"})
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

    # deactivate / activate
    st.divider()
    unames = [u.username for u in users]
    sel_u = st.selectbox("Toggle user active/inactive", [None] + unames)
    if sel_u and sel_u != "admin":
        usr = session.query(User).filter_by(username=sel_u).first()
        btn_label = "🔴 Deactivate" if usr.is_active else "🟢 Activate"
        if st.button(btn_label):
            usr.is_active = not usr.is_active
            session.commit()
            st.success(f"User '{sel_u}' is now {'active' if usr.is_active else 'inactive'}."); st.rerun()
    elif sel_u == "admin":
        st.warning("Cannot deactivate admin.")

    session.close()


# ============================================================
# SECTION 15 — MAIN ROUTER
# ============================================================
def main():
    # ── Page config ──
    st.set_page_config(
        page_title="AWPT Operations Management Portal",
        page_icon="🏢",
        layout="wide",
        initial_sidebar_state="expanded"
    )

    # ── Init DB once per process ──
    if "db_initialised" not in st.session_state:
        init_db()
        st.session_state["db_initialised"] = True

    # ── Auto-login as Admin (login disabled for now) ──
    if not st.session_state.get("logged_in"):
        st.session_state.update(
            logged_in=True,
            username="admin",
            role="Admin",
            user_id=1,
            department=None,
            force_pw_change=False,
            current_page="Dashboard"
        )

    # ── Sidebar navigation ──
    st.sidebar.title("⚙️ AWPT Operations Mgmt")
    st.sidebar.divider()

    pages = ["Dashboard", "Buildings & Structure", "Employees",
             "Assignments", "Leases", "Maintenance", "Reports"]
    if has_role("Admin"):
        pages.append("Admin")

    # disable pages not allowed for role
    for p in pages:
        if st.sidebar.button(p, use_container_width=True,
                             type="primary" if st.session_state.get("current_page") == p else "secondary"):
            st.session_state["current_page"] = p
            st.rerun()

    st.sidebar.divider()
    st.sidebar.caption("Login disabled — running as Admin")

    # ── Route ──
    page = st.session_state.get("current_page", "Dashboard")
    route_map = {
        "Dashboard":            page_dashboard,
        "Buildings & Structure":page_buildings,
        "Employees":            page_employees,
        "Assignments":          page_assignments,
        "Leases":               page_leases,
        "Maintenance":          page_maintenance,
        "Reports":              page_reports,
        "Admin":                page_admin,
    }
    (route_map.get(page) or page_dashboard)()


# ============================================================
# ENTRY POINT
# ============================================================
if __name__ == "__main__":
    main()
