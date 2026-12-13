import streamlit as st
import sqlite3
import hashlib
import secrets
from pathlib import Path
from datetime import datetime

# ---------------- DATABASE ----------------

DB = Path(__file__).with_name("lifelink_secure.db")

def connect():
    return sqlite3.connect(DB)

def create_tables():
    with connect() as con:
        con.execute("""
            CREATE TABLE IF NOT EXISTS donors (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                phone TEXT UNIQUE NOT NULL,
                blood_group TEXT NOT NULL,
                city TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL
            )
        """)

        con.execute("""
            CREATE TABLE IF NOT EXISTS requests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                request_code TEXT UNIQUE NOT NULL,
                donor_id INTEGER NOT NULL,
                requester_name TEXT NOT NULL,
                requester_phone TEXT NOT NULL,
                message TEXT NOT NULL,
                status TEXT DEFAULT 'Pending',
                created_at TEXT NOT NULL,
                FOREIGN KEY(donor_id) REFERENCES donors(id)
            )
        """)

create_tables()

# ---------------- PASSWORD SECURITY ----------------

def hash_password(password, salt=None):
    if salt is None:
        salt = secrets.token_hex(16)

    hashed = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode(),
        salt.encode(),
        200000
    ).hex()

    return salt + ":" + hashed

def verify_password(password, stored):
    try:
        salt, old_hash = stored.split(":")
        return hash_password(password, salt).split(":")[1] == old_hash
    except ValueError:
        return False

# ---------------- PAGE SETTINGS ----------------

st.set_page_config(
    page_title="LifeLink - Blood Donor Finder",
    page_icon="🩸",
    layout="wide"
)

st.markdown("""
<style>
.main {
    background-color: #fffafa;
}
h1, h2, h3 {
    color: #b30024;
}
.stButton button {
    background-color: #c90032;
    color: white;
    border-radius: 8px;
}
</style>
""", unsafe_allow_html=True)

if "donor_id" not in st.session_state:
    st.session_state.donor_id = None

if "selected_donor" not in st.session_state:
    st.session_state.selected_donor = None

if "search_results" not in st.session_state:
    st.session_state.search_results = []

# ---------------- NAVIGATION ----------------

st.sidebar.title("🩸 LifeLink")

if st.session_state.donor_id:
    pages = [
        "Home",
        "Find Donors",
        "My Requests",
        "Donor Dashboard",
        "Donor Profile",
        "About Us",
        "Logout"
    ]
else:
    pages = [
        "Home",
        "Donor Registration",
        "Donor Login",
        "Find Donors",
        "My Requests",
        "About Us"
    ]

page = st.sidebar.radio("Navigation", pages)

# ---------------- HOME ----------------

if page == "Home":
    st.title("🩸 LifeLink")
    st.subheader("Smart Blood Donor Finder")

    st.write("""
    LifeLink helps people search for blood donors based on
    blood group and city.

    Our goal is to make donor searching easier while protecting
    personal information.
    """)

    st.info(
        "Donor name and mobile number are shared with the requester "
        "only after the donor accepts the request."
    )

    st.markdown("### Our Features")
    st.write("✅ Donor Registration")
    st.write("✅ Secure Donor Login")
    st.write("✅ Blood Group and City Search")
    st.write("✅ Send Blood Requests")
    st.write("✅ Accept or Reject Requests")
    st.write("✅ Privacy Protection")

# ---------------- DONOR REGISTRATION ----------------

elif page == "Donor Registration":
    st.title("Donor Registration")

    with st.form("register_form"):
        name = st.text_input("Full Name")
        phone = st.text_input("Mobile Number")
        blood = st.selectbox(
            "Blood Group",
            ["A+", "A-", "B+", "B-", "O+", "O-", "AB+", "AB-"]
        )
        city = st.text_input("City")
        email = st.text_input("Email")
        password = st.text_input("Password", type="password")
        confirm = st.text_input("Confirm Password", type="password")

        submit = st.form_submit_button("Create Account")

    if submit:
        if not all([name, phone, city, email, password, confirm]):
            st.error("Please fill all the fields.")

        elif not phone.isdigit() or len(phone) != 10:
            st.error("Enter a valid 10-digit mobile number.")

        elif password != confirm:
            st.error("Passwords do not match.")

        elif len(password) < 8:
            st.error("Password must contain at least 8 characters.")

        else:
            try:
                with connect() as con:
                    con.execute("""
                        INSERT INTO donors
                        (name, phone, blood_group, city, email, password)
                        VALUES (?, ?, ?, ?, ?, ?)
                    """, (
                        name.strip(),
                        phone.strip(),
                        blood,
                        city.strip(),
                        email.strip().lower(),
                        hash_password(password)
                    ))

                st.success("Registration successful! Please login.")

            except sqlite3.IntegrityError:
                st.error("This email or mobile number is already registered.")

# ---------------- DONOR LOGIN ----------------

elif page == "Donor Login":
    st.title("Donor Login")

    with st.form("login_form"):
        email = st.text_input("Email")
        password = st.text_input("Password", type="password")
        login = st.form_submit_button("Login")

    if login:
        with connect() as con:
            donor = con.execute("""
                SELECT id, password FROM donors WHERE email = ?
            """, (email.strip().lower(),)).fetchone()

        if donor and verify_password(password, donor[1]):
            st.session_state.donor_id = donor[0]
            st.success("Login successful!")
            st.rerun()
        else:
            st.error("Invalid email or password.")

# ---------------- FIND DONORS ----------------

elif page == "Find Donors":
    st.title("Find Blood Donors")

    st.write("Search for donors using blood group and city.")

    col1, col2 = st.columns(2)

    with col1:
        blood_search = st.selectbox(
            "Select Blood Group",
            ["A+", "A-", "B+", "B-", "O+", "O-", "AB+", "AB-"],
            key="blood_search"
        )

    with col2:
        city_search = st.text_input("Enter City", key="city_search")

    if st.button("Search Donors"):
        if not city_search.strip():
            st.warning("Please enter a city.")
            st.session_state.search_results = []
        else:
            with connect() as con:
                results = con.execute("""
                    SELECT id, blood_group, city
                    FROM donors
                    WHERE blood_group = ?
                    AND LOWER(TRIM(city)) = LOWER(TRIM(?))
                """, (blood_search, city_search.strip())).fetchall()

            st.session_state.search_results = results
            st.session_state.selected_donor = None

    results = st.session_state.search_results

    if results:
        st.success(f"{len(results)} matching donor(s) found!")

        for donor in results:
            donor_id, group, city = donor

            with st.container(border=True):
                st.write("**Blood Group:**", group)
                st.write("**City:**", city)

                if st.button(
                    "Request this Donor",
                    key=f"request_{donor_id}"
                ):
                    st.session_state.selected_donor = donor_id

    elif "city_search" in st.session_state and st.session_state.city_search.strip():
        st.info("No matching donors found. Try another city or blood group.")

    # Request form appears after selecting a donor
    if st.session_state.selected_donor:
        st.divider()
        st.subheader("Send Blood Request")

        with st.form("request_form"):
            requester_name = st.text_input("Your Full Name")
            requester_phone = st.text_input("Your Mobile Number")
            message = st.text_area("Request Message")

            send = st.form_submit_button("Send Request")

        if send:
            if not requester_name.strip() or not requester_phone.strip() or not message.strip():
                st.error("Please fill all request details.")

            elif not requester_phone.isdigit() or len(requester_phone) != 10:
                st.error("Enter a valid 10-digit mobile number.")

            else:
                request_code = secrets.token_urlsafe(18)

                with connect() as con:
                    con.execute("""
                        INSERT INTO requests
                        (request_code, donor_id, requester_name,
                         requester_phone, message, status, created_at)
                        VALUES (?, ?, ?, ?, ?, 'Pending', ?)
                    """, (
                        request_code,
                        st.session_state.selected_donor,
                        requester_name.strip(),
                        requester_phone.strip(),
                        message.strip(),
                        datetime.now().strftime("%Y-%m-%d %H:%M")
                    ))

                st.success("Request sent successfully!")
                st.write("**Your Request Code:**")
                st.code(request_code)
                st.warning(
                    "Save this request code. You need it to check your request status."
                )
                st.session_state.selected_donor = None

# ---------------- MY REQUESTS ----------------

elif page == "My Requests":
    st.title("My Blood Requests")

    st.write("Enter your request code and mobile number to check status.")

    request_code = st.text_input("Request Code")
    requester_phone = st.text_input("Your Mobile Number")

    if st.button("Check Request Status"):
        if not request_code.strip() or not requester_phone.strip():
            st.warning("Enter both request code and mobile number.")
        else:
            with connect() as con:
                req = con.execute("""
                    SELECT r.status, r.message, d.name, d.phone,
                           d.blood_group, d.city
                    FROM requests r
                    JOIN donors d ON r.donor_id = d.id
                    WHERE r.request_code = ?
                    AND r.requester_phone = ?
                """, (
                    request_code.strip(),
                    requester_phone.strip()
                )).fetchone()

            if not req:
                st.error("Request not found. Check your details.")
            else:
                status, message, name, phone, blood, city = req

                st.write("**Request Message:**", message)
                st.write("**Status:**", status)

                if status == "Accepted":
                    st.success("Your request has been accepted!")
                    st.write("**Donor Name:**", name)
                    st.write("**Donor Phone:**", phone)
                    st.write("**Blood Group:**", blood)
                    st.write("**City:**", city)

                elif status == "Rejected":
                    st.error("The donor has rejected your request.")

                else:
                    st.info("Your request is pending. Please wait for the donor.")

# ---------------- DONOR DASHBOARD ----------------

elif page == "Donor Dashboard":
    st.title("Received Blood Requests")

    if not st.session_state.donor_id:
        st.warning("Please login as a donor.")
    else:
        with connect() as con:
            requests = con.execute("""
                SELECT id, message, status, created_at
                FROM requests
                WHERE donor_id = ?
                ORDER BY id DESC
            """, (st.session_state.donor_id,)).fetchall()

        if not requests:
            st.info("No requests received yet.")

        for req in requests:
            req_id, message, status, created_at = req

            with st.container(border=True):
                st.write("**Request Message:**", message)
                st.write("**Date:**", created_at)
                st.write("**Status:**", status)

                if status == "Pending":
                    col1, col2 = st.columns(2)

                    with col1:
                        if st.button("Accept", key=f"accept_{req_id}"):
                            with connect() as con:
                                con.execute("""
                                    UPDATE requests
                                    SET status = 'Accepted'
                                    WHERE id = ? AND donor_id = ?
                                """, (req_id, st.session_state.donor_id))

                            st.success("Request accepted!")
                            st.rerun()

                    with col2:
                        if st.button("Reject", key=f"reject_{req_id}"):
                            with connect() as con:
                                con.execute("""
                                    UPDATE requests
                                    SET status = 'Rejected'
                                    WHERE id = ? AND donor_id = ?
                                """, (req_id, st.session_state.donor_id))

                            st.warning("Request rejected.")
                            st.rerun()

                elif status == "Accepted":
                    with connect() as con:
                        details = con.execute("""
                            SELECT requester_name, requester_phone
                            FROM requests
                            WHERE id = ? AND donor_id = ?
                        """, (req_id, st.session_state.donor_id)).fetchone()

                    if details:
                        st.write("**Requester Name:**", details[0])
                        st.write("**Requester Phone:**", details[1])

                else:
                    st.write("Request rejected.")

# ---------------- DONOR PROFILE ----------------

elif page == "Donor Profile":
    st.title("Donor Profile")

    if not st.session_state.donor_id:
        st.warning("Please login first.")
    else:
        with connect() as con:
            donor = con.execute("""
                SELECT name, phone, blood_group, city, email
                FROM donors WHERE id = ?
            """, (st.session_state.donor_id,)).fetchone()

        if donor:
            st.write("**Full Name:**", donor[0])
            st.write("**Mobile Number:**", donor[1])
            st.write("**Blood Group:**", donor[2])
            st.write("**City:**", donor[3])
            st.write("**Email:**", donor[4])

# ---------------- ABOUT US ----------------

elif page == "About Us":
    st.title("About LifeLink")

    st.write("""
    LifeLink is a student project designed to help people find
    blood donors based on blood group and city.

    It includes donor registration, secure login, donor search,
    request management and privacy protection.

    Donor contact information is displayed to the requester
    only after the donor accepts the request.
    """)

    st.info("LifeLink is a student demonstration project.")

# ---------------- LOGOUT ----------------

elif page == "Logout":
    st.session_state.donor_id = None
    st.session_state.selected_donor = None
    st.session_state.search_results = []
    st.success("Logged out successfully.")
    st.rerun()