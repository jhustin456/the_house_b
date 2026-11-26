# -*- coding: utf-8 -*-
"""
THE HOUSE B - Sistema de gestión
Aplicación web en Streamlit para productos, clientes, ventas, pagos,
inventario, reportes, préstamos e inversionistas.

Instalación:
    pip install -r requirements.txt
    streamlit run app.py

Primer acceso:
    Usuario: admin
    Contraseña: HouseB2026!
Cambia la contraseña desde el módulo Configuración después de ingresar.

IMPORTANTE:
- SQLite guarda los datos en the_house_b.db.
- En Streamlit Community Cloud el almacenamiento local puede ser efímero.
  Para producción con varios dispositivos, conecta una base de datos externa
  persistente (por ejemplo PostgreSQL/Supabase) antes de cargar datos reales.
- La aplicación no genera factura electrónica oficial ante la DIAN.
"""

import os
import io
import re
import hmac
import sqlite3
import hashlib
import secrets
from datetime import date, datetime, timedelta
from contextlib import contextmanager

import pandas as pd
import streamlit as st

APP_NAME = "THE HOUSE B"
DB_PATH = os.environ.get("HOUSEB_DB_PATH", "the_house_b.db")
CURRENCY = "COP"
LOW_STOCK_DEFAULT = 3

st.set_page_config(
    page_title="The House B | Ventas y Gestión",
    page_icon="🧢",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ----------------------------- ESTILO (THE HOUSE B DARK GOLD) ---------------
st.markdown("""
<style>
:root {
  --hb-bg: #0e0e0e;
  --hb-surface: #171614;
  --hb-surface-2: #1f1d19;
  --hb-sidebar: #111110;
  --hb-gold: #d6b26e;
  --hb-gold-deep: #b88b44;
  --hb-text: #f5f3ef;
  --hb-muted: #a69f93;
  --hb-line: #2c2822;
}

html, body, [class*="css"] {
  font-family: Arial, Helvetica, sans-serif !important;
  color: var(--hb-text);
}

.stApp, [data-testid="stAppViewContainer"] {
  background: var(--hb-bg) !important;
  color: var(--hb-text) !important;
}

[data-testid="stHeader"] {
  background: rgba(14, 14, 14, 0.94) !important;
  border-bottom: 1px solid var(--hb-line);
}

[data-testid="stSidebar"] {
  background: var(--hb-sidebar) !important;
  border-right: 1px solid var(--hb-line);
}

[data-testid="stSidebar"] * {
  color: var(--hb-text) !important;
}

[data-testid="stSidebar"] [data-testid="stRadio"] > div {
  gap: 4px;
}

[data-testid="stSidebar"] [data-testid="stRadio"] label {
  padding: 9px 12px;
  border-radius: 10px;
  transition: background 0.15s ease;
}

[data-testid="stSidebar"] [data-testid="stRadio"] label:hover {
  background: rgba(214, 178, 110, 0.10);
}

[data-testid="stMain"] *, [data-testid="stMain"] p,
[data-testid="stMain"] label, [data-testid="stMain"] span,
[data-testid="stMain"] small {
  color: var(--hb-text);
}

h1, h2, h3, h4 {
  font-family: Arial, Helvetica, sans-serif !important;
  font-weight: 700 !important;
  letter-spacing: -0.2px;
  color: var(--hb-text) !important;
}

.hb-logo-badge {
  width: 92px;
  height: 92px;
  margin: 0 auto 10px auto;
  border-radius: 999px;
  border: 2px solid var(--hb-gold);
  background: radial-gradient(circle at 30% 25%, #26231e, #0d0d0d 75%);
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.45);
}

.hb-logo-top {
  font-size: 9px;
  letter-spacing: 2px;
  color: var(--hb-gold) !important;
  text-transform: uppercase;
  font-weight: 700;
}

.hb-logo-main {
  font-size: 13px;
  font-weight: 800;
  letter-spacing: 1px;
  color: #ffffff !important;
  line-height: 1.15;
  text-align: center;
}

.hb-logo-b {
  font-size: 20px;
  font-weight: 900;
  color: var(--hb-gold) !important;
  line-height: 1;
  margin-top: 2px;
}

.hb-tagline {
  text-align: center;
  font-size: 10px;
  letter-spacing: 1.6px;
  color: var(--hb-muted) !important;
  text-transform: uppercase;
  margin-top: 4px;
}

.hb-footer-badge {
  margin-top: 14px;
  background: var(--hb-surface);
  border: 1px solid var(--hb-line);
  border-radius: 12px;
  padding: 12px 14px;
  font-size: 11px;
  line-height: 1.4;
  color: var(--hb-muted) !important;
}

.hb-hero {
  background:
    linear-gradient(95deg, rgba(16, 15, 13, 0.96) 0%, rgba(28, 25, 20, 0.88) 58%, rgba(44, 38, 29, 0.72) 100%),
    repeating-linear-gradient(
      135deg,
      rgba(214, 178, 110, 0.04) 0px,
      rgba(214, 178, 110, 0.04) 12px,
      transparent 12px,
      transparent 24px
    );
  border: 1px solid var(--hb-line);
  border-radius: 16px;
  padding: 22px 24px;
  margin-bottom: 18px;
}

.hb-kicker {
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 2px;
  text-transform: uppercase;
  color: var(--hb-gold) !important;
  margin-bottom: 6px;
}

.brand-title {
  font-family: Arial, Helvetica, sans-serif;
  font-size: clamp(28px, 4.2vw, 40px);
  font-weight: 800;
  letter-spacing: 1.5px;
  color: #ffffff !important;
  line-height: 1.1;
}

.brand-sub {
  color: var(--hb-muted) !important;
  font-size: 13px;
  margin-top: 6px;
}

.kpi {
  background: var(--hb-surface);
  border: 1px solid var(--hb-line);
  border-radius: 14px;
  padding: 18px 20px;
  min-height: 118px;
}

.kpi-accent {
  border-color: rgba(214, 178, 110, 0.45);
  background: linear-gradient(180deg, #1b1812 0%, #151412 100%);
}

.kpi-label {
  font-size: 11px;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 1px;
  color: var(--hb-muted) !important;
}

.kpi-value {
  color: #ffffff !important;
  font-size: 28px;
  font-weight: 800;
  margin-top: 8px;
  line-height: 1.15;
}

.kpi-note {
  color: var(--hb-muted) !important;
  font-size: 12px;
  margin-top: 8px;
}

div[data-testid="stMetric"] {
  background: var(--hb-surface);
  border: 1px solid var(--hb-line);
  padding: 14px 16px;
  border-radius: 14px;
}

div[data-testid="stMetric"] [data-testid="stMetricLabel"] * {
  color: var(--hb-muted) !important;
}

div[data-testid="stMetric"] [data-testid="stMetricValue"] * {
  color: #ffffff !important;
}

[data-testid="stTextInput"] input,
[data-testid="stNumberInput"] input,
[data-testid="stDateInput"] input,
[data-testid="stTextArea"] textarea,
[data-testid="stSelectbox"] div[data-baseweb="select"] > div,
[data-testid="stMultiSelect"] div[data-baseweb="select"] > div {
  background: var(--hb-surface-2) !important;
  color: var(--hb-text) !important;
  border: 1px solid #38332b !important;
  border-radius: 10px !important;
}

[data-testid="stTextInput"] input::placeholder,
[data-testid="stTextArea"] textarea::placeholder {
  color: #8f887c !important;
  opacity: 1;
}

[data-testid="stWidgetLabel"] p,
[data-testid="stWidgetLabel"] label,
[data-testid="stWidgetLabel"] span {
  color: #e6dfd3 !important;
  font-weight: 600;
}

[data-testid="stTabs"] button {
  color: var(--hb-muted) !important;
  font-weight: 600;
}

[data-testid="stTabs"] button[aria-selected="true"] {
  color: var(--hb-gold) !important;
  border-bottom-color: var(--hb-gold) !important;
}

.stButton > button,
.stDownloadButton > button,
[data-testid="stFormSubmitButton"] button {
  border-radius: 10px;
  font-weight: 700;
  min-height: 40px;
  background: var(--hb-surface-2);
  color: var(--hb-text) !important;
  border: 1px solid #3a352c;
}

.stButton > button:hover,
.stDownloadButton > button:hover,
[data-testid="stFormSubmitButton"] button:hover {
  border-color: var(--hb-gold);
  color: var(--hb-gold) !important;
}

.stButton > button[kind="primary"],
[data-testid="stFormSubmitButton"] button[kind="primary"] {
  background: var(--hb-gold) !important;
  border-color: var(--hb-gold) !important;
  color: #111110 !important;
}

.stButton > button[kind="primary"]:hover,
[data-testid="stFormSubmitButton"] button[kind="primary"]:hover {
  background: var(--hb-gold-deep) !important;
  border-color: var(--hb-gold-deep) !important;
  color: #111110 !important;
}

hr {
  border-color: var(--hb-line);
}

.login-wrap {
  max-width: 460px;
  margin: 5vh auto;
  background: var(--hb-surface);
  padding: 30px;
  border-radius: 18px;
  border: 1px solid var(--hb-line);
}

@media (max-width: 700px) {
  .block-container {
    padding-left: 1rem !important;
    padding-right: 1rem !important;
  }
  .hb-hero {
    padding: 16px;
  }
  .brand-title {
    font-size: 28px;
  }
  .kpi-value {
    font-size: 22px;
  }
  [data-testid="stTabs"] [role="tablist"] {
    gap: 5px;
    flex-wrap: wrap;
    white-space: normal;
  }
  [data-testid="stTabs"] button {
    font-size: 13px;
    padding: 8px 9px;
  }
  [data-testid="stMetric"] {
    padding: 10px;
  }
}
</style>
""", unsafe_allow_html=True)


# ----------------------------- BASE DE DATOS --------------------------------
def get_conn():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


@contextmanager
def db():
    conn = get_conn()
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def hash_password(password, salt=None):
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 180_000).hex()
    return salt, digest


def verify_password(password, salt, expected):
    _, actual = hash_password(password, salt)
    return hmac.compare_digest(actual, expected)


def init_db():
    with db() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS users(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            salt TEXT NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'owner',
            active INTEGER NOT NULL DEFAULT 1,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS products(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            code TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            category TEXT NOT NULL DEFAULT 'Gorras',
            description TEXT DEFAULT '',
            color TEXT DEFAULT '',
            size TEXT DEFAULT '',
            unit TEXT DEFAULT 'Unidad',
            cost REAL NOT NULL DEFAULT 0,
            price_retail REAL NOT NULL DEFAULT 0,
            price_wholesale REAL NOT NULL DEFAULT 0,
            stock INTEGER NOT NULL DEFAULT 0,
            min_stock INTEGER NOT NULL DEFAULT 3,
            supplier TEXT DEFAULT '',
            photo BLOB,
            active INTEGER NOT NULL DEFAULT 1,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS clients(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            document TEXT DEFAULT '',
            phone TEXT DEFAULT '',
            whatsapp TEXT DEFAULT '',
            email TEXT DEFAULT '',
            address TEXT DEFAULT '',
            city TEXT DEFAULT '',
            birthday TEXT DEFAULT '',
            notes TEXT DEFAULT '',
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS sales(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sale_code TEXT UNIQUE NOT NULL,
            client_id INTEGER,
            sale_date TEXT NOT NULL,
            sale_type TEXT NOT NULL,
            subtotal REAL NOT NULL,
            discount REAL NOT NULL DEFAULT 0,
            total REAL NOT NULL,
            cost_total REAL NOT NULL DEFAULT 0,
            paid_total REAL NOT NULL DEFAULT 0,
            status TEXT NOT NULL,
            due_date TEXT DEFAULT '',
            payment_method TEXT DEFAULT '',
            notes TEXT DEFAULT '',
            created_at TEXT NOT NULL,
            FOREIGN KEY(client_id) REFERENCES clients(id)
        );
        CREATE TABLE IF NOT EXISTS sale_items(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sale_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            product_name TEXT NOT NULL,
            product_code TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            unit_price REAL NOT NULL,
            unit_cost REAL NOT NULL,
            line_total REAL NOT NULL,
            FOREIGN KEY(sale_id) REFERENCES sales(id) ON DELETE CASCADE,
            FOREIGN KEY(product_id) REFERENCES products(id)
        );
        CREATE TABLE IF NOT EXISTS payments(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sale_id INTEGER NOT NULL,
            amount REAL NOT NULL,
            method TEXT NOT NULL,
            payment_date TEXT NOT NULL,
            note TEXT DEFAULT '',
            FOREIGN KEY(sale_id) REFERENCES sales(id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS capital_movements(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            movement_type TEXT NOT NULL,
            person TEXT NOT NULL,
            amount REAL NOT NULL,
            movement_date TEXT NOT NULL,
            due_date TEXT DEFAULT '',
            status TEXT NOT NULL DEFAULT 'Activo',
            description TEXT DEFAULT '',
            paid_amount REAL NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS capital_payments(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            movement_id INTEGER NOT NULL,
            amount REAL NOT NULL,
            payment_date TEXT NOT NULL,
            note TEXT DEFAULT '',
            FOREIGN KEY(movement_id) REFERENCES capital_movements(id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS settings(
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        );
        """)
        count = c.execute("SELECT COUNT(*) n FROM users").fetchone()["n"]
        if count == 0:
            salt, digest = hash_password("HouseB2026!")
            c.execute(
                "INSERT INTO users(username,salt,password_hash,role,created_at) VALUES(?,?,?,?,?)",
                ("admin", salt, digest, "owner", datetime.now().isoformat(timespec="seconds"))
            )
        c.execute("INSERT OR IGNORE INTO settings(key,value) VALUES('business_name',?)", (APP_NAME,))
        c.execute("INSERT OR IGNORE INTO settings(key,value) VALUES('low_stock_default','3')")


init_db()


# ----------------------------- UTILIDADES -----------------------------------
def money(value):
    try:
        return "$" + f"{float(value):,.0f}".replace(",", ".")
    except (TypeError, ValueError):
        return "$0"


def today_iso():
    return date.today().isoformat()


def query_df(sql, params=()):
    with db() as c:
        return pd.read_sql_query(sql, c, params=params)


def one(sql, params=()):
    with db() as c:
        row = c.execute(sql, params).fetchone()
        return dict(row) if row else None


def execute(sql, params=()):
    with db() as c:
        cur = c.execute(sql, params)
        return cur.lastrowid


def set_setting(key, value):
    with db() as c:
        c.execute("INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                  (key, str(value)))


def get_setting(key, default=""):
    row = one("SELECT value FROM settings WHERE key=?", (key,))
    return row["value"] if row else default


def recalc_sale_status(sale_id):
    sale = one("SELECT total,due_date FROM sales WHERE id=?", (sale_id,))
    if not sale:
        return
    paid = one("SELECT COALESCE(SUM(amount),0) total FROM payments WHERE sale_id=?", (sale_id,))["total"]
    balance = max(float(sale["total"]) - float(paid), 0)
    if balance <= 0.009:
        status = "Pagado"
    elif paid > 0:
        status = "Abono parcial"
    elif sale["due_date"] and sale["due_date"] < today_iso():
        status = "Vencido"
    else:
        status = "Pendiente"
    with db() as c:
        c.execute("UPDATE sales SET paid_total=?, status=? WHERE id=?", (paid, status, sale_id))


def df_to_excel(sheets):
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        for name, frame in sheets.items():
            frame.to_excel(writer, sheet_name=name[:31], index=False)
    output.seek(0)
    return output.getvalue()


def safe_filename(text):
    return re.sub(r"[^A-Za-z0-9_-]+", "_", text)


# ----------------------------- AUTENTICACIÓN --------------------------------
if "authenticated" not in st.session_state:
    st.session_state.authenticated = False
if "username" not in st.session_state:
    st.session_state.username = ""
if "active_page" not in st.session_state:
    st.session_state.active_page = "Dashboard"


def go_to(page_name):
    st.session_state.active_page = page_name
    st.rerun()


def login_screen():
    st.markdown('<div class="login-wrap">', unsafe_allow_html=True)
    st.markdown("""
        <div class="hb-logo-badge">
            <div class="hb-logo-top">THE</div>
            <div class="hb-logo-main">HOUSE</div>
            <div class="hb-logo-b">B</div>
        </div>
        <div class="hb-tagline">Tu estilo · Tu gorra · Tu casa</div>
    """, unsafe_allow_html=True)
    st.write("")
    st.subheader("Iniciar sesión")
    with st.form("login_form"):
        username = st.text_input("Usuario")
        password = st.text_input("Contraseña", type="password")
        submit = st.form_submit_button("ENTRAR", type="primary", use_container_width=True)
    if submit:
        user = one("SELECT * FROM users WHERE username=? AND active=1", (username.strip(),))
        if user and verify_password(password, user["salt"], user["password_hash"]):
            st.session_state.authenticated = True
            st.session_state.username = user["username"]
            st.rerun()
        else:
            st.error("Usuario o contraseña incorrectos.")
    st.caption("Acceso privado para la administración de The House B.")
    st.markdown("</div>", unsafe_allow_html=True)
    st.info("Primer acceso: usuario **admin** · contraseña **HouseB2026!**. Cámbiala en Configuración.")


if not st.session_state.authenticated:
    login_screen()
    st.stop()


# ----------------------------- CABECERA / MENÚ ------------------------------
menu_items = [
    "Dashboard",
    "Clientes",
    "Productos e inventario",
    "Nueva venta",
    "Ventas y pagos",
    "Capital e inversionistas",
    "Reportes",
    "Configuración",
]

with st.sidebar:
    st.markdown("""
        <div class="hb-logo-badge">
            <div class="hb-logo-top">THE</div>
            <div class="hb-logo-main">HOUSE</div>
            <div class="hb-logo-b">B</div>
        </div>
        <div class="hb-tagline">Tu estilo · Tu gorra · Tu casa</div>
    """, unsafe_allow_html=True)
    st.divider()
    selected_page = st.radio(
        "MENÚ PRINCIPAL",
        menu_items,
        index=menu_items.index(st.session_state.active_page) if st.session_state.active_page in menu_items else 0,
        label_visibility="collapsed",
    )
    if selected_page != st.session_state.active_page:
        st.session_state.active_page = selected_page
        st.rerun()

    st.divider()
    st.caption(f"Administrador · {st.session_state.username}")
    if st.button("Cerrar sesión", use_container_width=True):
        st.session_state.authenticated = False
        st.session_state.username = ""
        st.rerun()

    st.markdown("""
        <div class="hb-footer-badge">
            👑 <strong>Grandes estilos empiezan aquí</strong><br/>
            The House B · Colombia
        </div>
    """, unsafe_allow_html=True)

page = st.session_state.active_page
business_display_name = get_setting("business_name", APP_NAME)


# ----------------------------- DASHBOARD ------------------------------------
if page == "Dashboard":
    hero_left, hero_right = st.columns([3.2, 1.6])
    with hero_left:
        st.markdown(f"""
            <div class="hb-hero">
                <div class="hb-kicker">Ventas y gestión</div>
                <div class="brand-title">{business_display_name}</div>
                <div class="brand-sub">Gorras · mayor y detal · lo que hay que atender hoy ({date.today().strftime('%d/%m/%Y')} · Colombia)</div>
            </div>
        """, unsafe_allow_html=True)
    with hero_right:
        st.write("")
        b1, b2, b3 = st.columns(3)
        if b1.button("+ Nueva venta", type="primary", use_container_width=True):
            go_to("Nueva venta")
        if b2.button("+ Producto", use_container_width=True):
            go_to("Productos e inventario")
        if b3.button("+ Cliente", use_container_width=True):
            go_to("Clientes")

    today_stats = one("""
        SELECT COUNT(*) sales_count, COALESCE(SUM(total),0) revenue
        FROM sales WHERE sale_date = ? AND status != 'Cancelado'
    """, (today_iso(),))
    month_start = date.today().replace(day=1).isoformat()
    month_stats = one("""
        SELECT COUNT(*) sales_count, COALESCE(SUM(total),0) revenue,
        COALESCE(SUM(paid_total),0) collected, COALESCE(SUM(total-paid_total),0) pending,
        COALESCE(SUM(total-cost_total),0) profit
        FROM sales WHERE sale_date >= ? AND status != 'Cancelado'
    """, (month_start,))
    products_count = one("SELECT COUNT(*) n FROM products WHERE active=1")["n"]
    clients_count = one("SELECT COUNT(*) n FROM clients")["n"]
    stock_units = one("SELECT COALESCE(SUM(stock),0) n FROM products WHERE active=1")["n"]
    inventory_value = one("SELECT COALESCE(SUM(stock * cost),0) v FROM products WHERE active=1")["v"]

    main_left, main_right = st.columns([2.2, 1.0])
    with main_left:
        st.markdown(f"""
            <div class="kpi kpi-accent">
                <div class="kpi-label">Ventas de hoy</div>
                <div class="kpi-value">{money(today_stats["revenue"])} COP</div>
                <div class="kpi-note">{today_stats["sales_count"]} ventas registradas · Mes acumulado: {money(month_stats["revenue"])} COP</div>
            </div>
        """, unsafe_allow_html=True)
    with main_right:
        st.markdown(f"""
            <div class="kpi">
                <div class="kpi-label">Mes</div>
                <div class="kpi-value">{money(month_stats["revenue"])} COP</div>
                <div class="kpi-note">{month_stats["sales_count"]} ventas · Ganancia bruta: {money(month_stats["profit"])} COP</div>
            </div>
        """, unsafe_allow_html=True)
        st.write("")
        st.markdown(f"""
            <div class="kpi">
                <div class="kpi-label">Por cobrar</div>
                <div class="kpi-value">{money(month_stats["pending"])} COP</div>
                <div class="kpi-note">Recibido este mes: {money(month_stats["collected"])} COP</div>
            </div>
        """, unsafe_allow_html=True)

    st.write("")
    bottom_left, bottom_right = st.columns([1.45, 1.0])

    with bottom_left:
        st.markdown('<div class="kpi">', unsafe_allow_html=True)
        h1, h2 = st.columns([2, 1])
        h1.markdown('<div class="kpi-label">Últimas ventas</div>', unsafe_allow_html=True)
        if h2.button("Ver todas →", key="btn_ver_todas_ventas"):
            go_to("Ventas y pagos")
        recent_sales = query_df("""
            SELECT s.sale_code AS Venta, s.sale_date AS Fecha,
                   COALESCE(c.name, 'Cliente ocasional') AS Cliente,
                   s.total AS Total, s.status AS Estado
            FROM sales s LEFT JOIN clients c ON c.id = s.client_id
            WHERE s.status != 'Cancelado'
            ORDER BY s.id DESC LIMIT 6
        """)
        if recent_sales.empty:
            st.markdown("<p style='text-align:center;margin-top:24px;font-weight:700;'>Sin movimientos</p><p style='text-align:center;color:#a69f93;font-size:13px;'>La primera venta aparece acá.</p>", unsafe_allow_html=True)
        else:
            st.dataframe(recent_sales, use_container_width=True, hide_index=True)
        st.markdown('</div>', unsafe_allow_html=True)

    with bottom_right:
        st.markdown('<div class="kpi">', unsafe_allow_html=True)
        r1, r2 = st.columns([2, 1])
        r1.markdown('<div class="kpi-label">Lo que más sale</div>', unsafe_allow_html=True)
        if r2.button("Inventario →", key="btn_ir_inventario"):
            go_to("Productos e inventario")
        top_products = query_df("""
            SELECT si.product_name AS Producto, SUM(si.quantity) AS Unidades
            FROM sale_items si JOIN sales s ON s.id = si.sale_id
            WHERE s.status != 'Cancelado'
            GROUP BY si.product_id ORDER BY Unidades DESC LIMIT 5
        """)
        if top_products.empty:
            st.markdown("<p style='text-align:center;margin-top:24px;font-weight:700;'>Aún no hay ranking</p><p style='text-align:center;color:#a69f93;font-size:13px;'>Se arma con las ventas.</p>", unsafe_allow_html=True)
        else:
            st.dataframe(top_products, use_container_width=True, hide_index=True)
        st.caption(f"{products_count} productos · {clients_count} clientes · {stock_units} und · Inventario {money(inventory_value)} COP")
        st.markdown('</div>', unsafe_allow_html=True)

    st.write("")
    low = query_df("SELECT code AS Referencia,name AS Producto,stock AS Existencias,min_stock AS 'Mínimo' FROM products WHERE active=1 AND stock<=min_stock ORDER BY stock ASC")
    if not low.empty:
        st.subheader("Alertas de inventario")
        st.warning(f"{len(low)} referencia(s) necesitan reposición.")
        st.dataframe(low, use_container_width=True, hide_index=True)

    overdue = query_df("""
        SELECT s.sale_code AS Venta, COALESCE(c.name,'Cliente ocasional') AS Cliente,
        s.due_date AS 'Fecha límite', ROUND(s.total-s.paid_total,0) AS Saldo
        FROM sales s LEFT JOIN clients c ON c.id=s.client_id
        WHERE s.total>s.paid_total AND s.due_date<>'' AND s.due_date<? AND s.status!='Cancelado'
        ORDER BY s.due_date
    """, (today_iso(),))
    if not overdue.empty:
        st.subheader("Pagos vencidos")
        st.dataframe(overdue, use_container_width=True, hide_index=True)


# ----------------------------- PRODUCTOS ------------------------------------
elif page == "Productos e inventario":
    st.title("Productos e inventario")
    tab1, tab2, tab3 = st.tabs(["Registrar producto", "Catálogo e inventario", "Ajustar existencias"])
    with tab1:
        st.subheader("Agregar una gorra o referencia")
        with st.form("new_product", clear_on_submit=True):
            x1, x2, x3 = st.columns(3)
            code = x1.text_input("Código / referencia *")
            name = x2.text_input("Nombre del producto *")
            category = x3.text_input("Categoría", value="Gorras")
            description = st.text_area("Descripción")
            x1, x2, x3 = st.columns(3)
            color = x1.text_input("Color")
            size = x2.text_input("Talla / variante")
            supplier = x3.text_input("Proveedor")
            x1, x2, x3, x4 = st.columns(4)
            cost = x1.number_input("Costo de compra ($)", min_value=0.0, step=1000.0)
            retail = x2.number_input("Precio al detal ($)", min_value=0.0, step=1000.0)
            wholesale = x3.number_input("Precio al por mayor ($)", min_value=0.0, step=1000.0)
            stock = x4.number_input("Stock inicial", min_value=0, step=1)
            x1, x2 = st.columns(2)
            min_stock = x1.number_input("Alerta cuando queden", min_value=0, value=LOW_STOCK_DEFAULT, step=1)
            unit = x2.selectbox("Unidad de medida", ["Unidad", "Docena", "Paquete"])
            photo_file = st.file_uploader("Foto del producto (opcional)", type=["png", "jpg", "jpeg", "webp"])
            save = st.form_submit_button("Guardar producto", type="primary", use_container_width=True)
        if save:
            if not code.strip() or not name.strip():
                st.error("El código y el nombre son obligatorios.")
            elif retail <= 0:
                st.error("Ingresa un precio al detal mayor que cero.")
            else:
                photo = photo_file.getvalue() if photo_file else None
                try:
                    execute("""INSERT INTO products(code,name,category,description,color,size,unit,cost,price_retail,price_wholesale,stock,min_stock,supplier,photo,created_at)
                    VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (code.strip().upper(), name.strip(), category.strip() or "Gorras", description, color, size, unit,
                     cost, retail, wholesale or retail, int(stock), int(min_stock), supplier, photo, datetime.now().isoformat(timespec="seconds")))
                    st.success("Producto guardado correctamente.")
                except sqlite3.IntegrityError:
                    st.error("Ya existe un producto con esa referencia.")
    with tab2:
        search = st.text_input("Buscar por referencia, nombre, color o proveedor")
        params = ()
        sql = "SELECT id,code AS Referencia,name AS Producto,category AS Categoría,color AS Color,size AS Variante,cost AS Costo,price_retail AS 'Precio detal',price_wholesale AS 'Precio mayorista',stock AS Stock,min_stock AS 'Stock mínimo',supplier AS Proveedor FROM products WHERE active=1"
        if search:
            sql += " AND (code LIKE ? OR name LIKE ? OR color LIKE ? OR supplier LIKE ?)"
            params = tuple([f"%{search}%"] * 4)
        sql += " ORDER BY name"
        products = query_df(sql, params)
        st.dataframe(products, use_container_width=True, hide_index=True)
        st.caption(f"{len(products)} referencia(s) activas.")
        if not products.empty:
            chosen = st.selectbox("Selecciona una referencia para ver/editar", products["Referencia"].tolist())
            prod = one("SELECT * FROM products WHERE code=?", (chosen,))
            if prod:
                with st.expander("Ver fotografía y editar datos"):
                    if prod["photo"]:
                        st.image(prod["photo"], width=180)
                    with st.form("edit_product"):
                        e1, e2, e3 = st.columns(3)
                        ename = e1.text_input("Nombre", prod["name"])
                        ecolor = e2.text_input("Color", prod["color"])
                        esize = e3.text_input("Variante", prod["size"])
                        e1, e2, e3 = st.columns(3)
                        ecost = e1.number_input("Costo", min_value=0.0, value=float(prod["cost"]), step=1000.0)
                        eretail = e2.number_input("Precio detal", min_value=0.0, value=float(prod["price_retail"]), step=1000.0)
                        ewhole = e3.number_input("Precio mayorista", min_value=0.0, value=float(prod["price_wholesale"]), step=1000.0)
                        edesc = st.text_area("Descripción", prod["description"])
                        esupplier = st.text_input("Proveedor", prod["supplier"])
                        emin = st.number_input("Stock mínimo", min_value=0, value=int(prod["min_stock"]))
                        ephoto = st.file_uploader("Actualizar foto", type=["png","jpg","jpeg","webp"])
                        update = st.form_submit_button("Guardar cambios")
                    if update:
                        with db() as con:
                            if ephoto:
                                con.execute("""UPDATE products SET name=?,color=?,size=?,cost=?,price_retail=?,price_wholesale=?,description=?,supplier=?,min_stock=?,photo=? WHERE id=?""",
                                    (ename,ecolor,esize,ecost,eretail,ewhole,edesc,esupplier,int(emin),ephoto.getvalue(),prod["id"]))
                            else:
                                con.execute("""UPDATE products SET name=?,color=?,size=?,cost=?,price_retail=?,price_wholesale=?,description=?,supplier=?,min_stock=? WHERE id=?""",
                                    (ename,ecolor,esize,ecost,eretail,ewhole,edesc,esupplier,int(emin),prod["id"]))
                        st.success("Producto actualizado."); st.rerun()
                    if st.button("Desactivar producto", key=f"deact_{prod['id']}"):
                        execute("UPDATE products SET active=0 WHERE id=?", (prod["id"],))
                        st.success("Producto desactivado."); st.rerun()
    with tab3:
        st.subheader("Entrada o salida manual")
        active = query_df("SELECT id,code,name,stock FROM products WHERE active=1 ORDER BY name")
        if active.empty:
            st.info("Primero registra productos.")
        else:
            labels = {f"{r['code']} · {r['name']} (stock: {r['stock']})": int(r["id"]) for _,r in active.iterrows()}
            with st.form("stock_adjust"):
                selected_label = st.selectbox("Producto", list(labels))
                action = st.radio("Movimiento", ["Entrada de mercancía", "Salida / ajuste"], horizontal=True)
                qty = st.number_input("Cantidad", min_value=1, step=1)
                reason = st.text_input("Motivo (compra, devolución, corrección...)")
                adjust = st.form_submit_button("Aplicar movimiento", type="primary")
            if adjust:
                pid = labels[selected_label]
                current = one("SELECT stock FROM products WHERE id=?", (pid,))["stock"]
                new_stock = current + int(qty) if action.startswith("Entrada") else current - int(qty)
                if new_stock < 0:
                    st.error("No puedes dejar el inventario en negativo.")
                else:
                    execute("UPDATE products SET stock=? WHERE id=?", (new_stock,pid))
                    st.success(f"Inventario actualizado: {new_stock} unidades.")


# ----------------------------- CLIENTES -------------------------------------
elif page == "Clientes":
    st.title("Clientes")
    tab1, tab2 = st.tabs(["Registrar cliente", "Directorio e historial"])
    with tab1:
        with st.form("new_client", clear_on_submit=True):
            name = st.text_input("Nombre completo *")
            a,b,c = st.columns(3)
            document = a.text_input("Cédula / NIT")
            phone = b.text_input("Teléfono")
            whatsapp = c.text_input("WhatsApp")
            a,b,c = st.columns(3)
            email = a.text_input("Correo electrónico")
            city = b.text_input("Ciudad / barrio")
            address = c.text_input("Dirección")
            birthday = st.date_input("Cumpleaños", value=None, min_value=date(1900,1,1))
            notes = st.text_area("Notas u observaciones")
            save_client = st.form_submit_button("Guardar cliente", type="primary")
        if save_client:
            if not name.strip():
                st.error("El nombre es obligatorio.")
            else:
                execute("""INSERT INTO clients(name,document,phone,whatsapp,email,address,city,birthday,notes,created_at)
                VALUES(?,?,?,?,?,?,?,?,?,?)""",
                (name.strip(),document,phone,whatsapp,email,address,city,birthday.isoformat() if birthday else "",notes,datetime.now().isoformat(timespec="seconds")))
                st.success("Cliente registrado.")
    with tab2:
        q = st.text_input("Buscar cliente por nombre, documento o teléfono")
        sql = "SELECT id,name AS Cliente,document AS Documento,phone AS Teléfono,whatsapp AS WhatsApp,email AS Correo,city AS Ciudad FROM clients"
        params=()
        if q:
            sql += " WHERE name LIKE ? OR document LIKE ? OR phone LIKE ? OR whatsapp LIKE ?"
            params=tuple([f"%{q}%"]*4)
        sql += " ORDER BY name"
        clients = query_df(sql,params)
        st.dataframe(clients,use_container_width=True,hide_index=True)
        if not clients.empty:
            client_name = st.selectbox("Consultar historial", clients["Cliente"].tolist())
            client = one("SELECT * FROM clients WHERE name=? ORDER BY id DESC LIMIT 1",(client_name,))
            if client:
                history = query_df("""SELECT sale_code AS Venta,sale_date AS Fecha,sale_type AS Tipo,total AS Total,paid_total AS Abonado,status AS Estado
                FROM sales WHERE client_id=? ORDER BY sale_date DESC""",(client["id"],))
                st.subheader(f"Compras de {client_name}")
                if history.empty: st.info("Este cliente todavía no tiene compras.")
                else: st.dataframe(history,use_container_width=True,hide_index=True)
                st.caption("Saldo pendiente: "+money(one("SELECT COALESCE(SUM(total-paid_total),0) n FROM sales WHERE client_id=? AND status!='Cancelado'",(client["id"],))["n"]) + " COP")


# ----------------------------- NUEVA VENTA ----------------------------------
elif page == "Nueva venta":
    st.title("Registrar una venta")
    products = query_df("SELECT id,code,name,stock,cost,price_retail,price_wholesale FROM products WHERE active=1 AND stock>0 ORDER BY name")
    clients = query_df("SELECT id,name FROM clients ORDER BY name")
    if products.empty:
        st.warning("No hay productos con existencias. Registra productos o ajusta el inventario.")
    else:
        with st.form("sale_form"):
            a,b = st.columns(2)
            sale_type = a.radio("Tipo de venta",["Al detal","Al por mayor"],horizontal=True)
            sale_date = b.date_input("Fecha de venta",value=date.today())
            client_options = {"Cliente ocasional": None}
            for _,r in clients.iterrows(): client_options[r["name"]] = int(r["id"])
            client_label = st.selectbox("Cliente",list(client_options))
            st.markdown("**Productos vendidos**")
            chosen_products = st.multiselect("Selecciona productos", [f'{r["code"]} · {r["name"]} (stock {r["stock"]})' for _,r in products.iterrows()])
            cart_rows=[]
            for idx,label in enumerate(chosen_products):
                code = label.split(" · ")[0]
                p = products[products["code"]==code].iloc[0]
                c1,c2,c3 = st.columns([3,1,2])
                c1.write(f"**{p['name']}** · {code}")
                qty = c2.number_input("Cantidad",min_value=1,max_value=int(p["stock"]),value=1,key=f"qty_{code}")
                price_default = float(p["price_wholesale"] if sale_type=="Al por mayor" else p["price_retail"])
                unit_price = c3.number_input("Precio unitario",min_value=0.0,value=price_default,step=1000.0,key=f"price_{code}")
                cart_rows.append((int(p["id"]),code,p["name"],int(qty),float(unit_price),float(p["cost"]),int(p["stock"])))
            discount = st.number_input("Descuento total ($)",min_value=0.0,step=1000.0)
            st.markdown("**Pago inicial**")
            a,b,c = st.columns(3)
            initial_payment = a.number_input("Valor recibido ($)",min_value=0.0,step=1000.0)
            method = b.selectbox("Método de pago",["Efectivo","Transferencia bancaria","Nequi / Daviplata","Tarjeta","Contra entrega","Otra billetera"])
            due_date = c.date_input("Fecha límite si queda saldo",value=date.today()+timedelta(days=7))
            notes = st.text_input("Observaciones de la venta")
            save_sale = st.form_submit_button("Guardar venta y descontar inventario",type="primary",use_container_width=True)
        if save_sale:
            if not cart_rows:
                st.error("Selecciona al menos un producto.")
            else:
                subtotal=sum(q*price for _,_,_,q,price,_,_ in cart_rows)
                total=max(subtotal-float(discount),0)
                if discount>subtotal: st.error("El descuento no puede superar el subtotal.")
                elif initial_payment>total: st.error("El pago inicial no puede superar el total.")
                elif any(q>stock for _,_,_,q,_,_,stock in cart_rows): st.error("Una cantidad supera el inventario disponible.")
                else:
                    sale_code=f"HB-{datetime.now().strftime('%y%m%d-%H%M%S')}"
                    cost_total=sum(q*cost for _,_,_,q,_,cost,_ in cart_rows)
                    sale_id=execute("""INSERT INTO sales(sale_code,client_id,sale_date,sale_type,subtotal,discount,total,cost_total,paid_total,status,due_date,payment_method,notes,created_at)
                    VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (sale_code,client_options[client_label],sale_date.isoformat(),sale_type,subtotal,discount,total,cost_total,0,"Pendiente",due_date.isoformat(),method,notes,datetime.now().isoformat(timespec="seconds")))
                    for pid,code,pname,qty,price,cost,stock in cart_rows:
                        execute("""INSERT INTO sale_items(sale_id,product_id,product_name,product_code,quantity,unit_price,unit_cost,line_total)
                        VALUES(?,?,?,?,?,?,?,?)""",(sale_id,pid,pname,code,qty,price,cost,qty*price))
                        execute("UPDATE products SET stock=stock-? WHERE id=?",(qty,pid))
                    if initial_payment>0:
                        execute("INSERT INTO payments(sale_id,amount,method,payment_date,note) VALUES(?,?,?,?,?)",
                                (sale_id,initial_payment,method,sale_date.isoformat(),"Pago inicial"))
                    recalc_sale_status(sale_id)
                    st.success(f"Venta {sale_code} registrada. Total: {money(total)} COP")
                    st.session_state["last_sale_id"]=sale_id
                    st.rerun()


# ----------------------------- VENTAS Y PAGOS -------------------------------
elif page == "Ventas y pagos":
    st.title("Ventas, abonos y cartera")
    sales = query_df("""SELECT s.id,s.sale_code AS Venta,s.sale_date AS Fecha,
        COALESCE(c.name,'Cliente ocasional') AS Cliente,s.sale_type AS Tipo,
        s.total AS Total,s.paid_total AS Abonado,(s.total-s.paid_total) AS Saldo,
        s.status AS Estado,s.due_date AS 'Fecha límite'
        FROM sales s LEFT JOIN clients c ON c.id=s.client_id
        WHERE s.status!='Cancelado' ORDER BY s.sale_date DESC,s.id DESC""")
    if sales.empty:
        st.info("Todavía no hay ventas registradas.")
    else:
        st.dataframe(sales.drop(columns=["id"]),use_container_width=True,hide_index=True)
        sale_code=st.selectbox("Selecciona una venta",sales["Venta"].tolist())
        sale=one("SELECT * FROM sales WHERE sale_code=?",(sale_code,))
        items=query_df("SELECT product_code AS Referencia,product_name AS Producto,quantity AS Cantidad,unit_price AS 'Precio unitario',line_total AS Total FROM sale_items WHERE sale_id=?",(sale["id"],))
        st.subheader(f"Detalle de {sale_code}")
        st.dataframe(items,use_container_width=True,hide_index=True)
        st.write(f"**Total:** {money(sale['total'])} COP · **Abonado:** {money(sale['paid_total'])} COP · **Saldo:** {money(sale['total']-sale['paid_total'])} COP")
        payments=query_df("SELECT payment_date AS Fecha,amount AS Valor,method AS Método,note AS Nota FROM payments WHERE sale_id=? ORDER BY payment_date",(sale["id"],))
        with st.expander("Historial de pagos"):
            st.dataframe(payments,use_container_width=True,hide_index=True)
        st.subheader("Registrar abono")
        with st.form("add_payment"):
            a,b=st.columns(2)
            amount=a.number_input("Valor del abono ($)",min_value=0.0,max_value=max(float(sale["total"]-sale["paid_total"]),0.0),step=1000.0)
            pay_method=b.selectbox("Método",["Efectivo","Transferencia bancaria","Nequi / Daviplata","Tarjeta","Contra entrega","Otra billetera"])
            pay_date=st.date_input("Fecha del pago",value=date.today())
            note=st.text_input("Nota")
            add=st.form_submit_button("Guardar abono",type="primary")
        if add:
            if amount<=0: st.error("El abono debe ser mayor que cero.")
            else:
                execute("INSERT INTO payments(sale_id,amount,method,payment_date,note) VALUES(?,?,?,?,?)",
                        (sale["id"],amount,pay_method,pay_date.isoformat(),note))
                recalc_sale_status(sale["id"])
                st.success("Abono registrado."); st.rerun()
        with st.expander("Recibo de venta"):
            st.markdown(f"""### THE HOUSE B
**Recibo:** {sale['sale_code']}
**Fecha:** {sale['sale_date']}
**Tipo:** {sale['sale_type']}
**Subtotal:** {money(sale['subtotal'])} COP
**Descuento:** {money(sale['discount'])} COP
**TOTAL:** {money(sale['total'])} COP
**Abonado:** {money(sale['paid_total'])} COP
**Saldo:** {money(sale['total']-sale['paid_total'])} COP
**Estado:** {sale['status']}
*Este comprobante es un recibo interno y no reemplaza una factura electrónica oficial.*
""")
            receipt_text=f"THE HOUSE B\nRecibo: {sale['sale_code']}\nFecha: {sale['sale_date']}\nTotal: {money(sale['total'])} COP\nAbonado: {money(sale['paid_total'])} COP\nSaldo: {money(sale['total']-sale['paid_total'])} COP\nEstado: {sale['status']}"
            st.download_button("Descargar recibo TXT",receipt_text.encode("utf-8"),file_name=f"recibo_{sale['sale_code']}.txt")
        if st.button("Anular venta seleccionada",type="secondary"):
            with db() as con:
                rows=con.execute("SELECT product_id,quantity FROM sale_items WHERE sale_id=?",(sale["id"],)).fetchall()
                for row in rows:
                    con.execute("UPDATE products SET stock=stock+? WHERE id=?",(row["quantity"],row["product_id"]))
                con.execute("UPDATE sales SET status='Cancelado' WHERE id=?",(sale["id"],))
            st.warning("Venta anulada y existencias devueltas al inventario."); st.rerun()


# ----------------------------- CAPITAL --------------------------------------
elif page == "Capital e inversionistas":
    st.title("Capital, préstamos e inversionistas")
    st.caption("Registra préstamos recibidos, capital aportado por inversionistas y devoluciones.")
    tab1,tab2,tab3=st.tabs(["Nuevo movimiento","Movimientos registrados","Abonos / devoluciones"])
    with tab1:
        with st.form("capital_form",clear_on_submit=True):
            kind=st.radio("Tipo de movimiento",["Préstamo recibido","Inversión / aporte de capital"],horizontal=True)
            person=st.text_input("Nombre de prestamista o inversionista *")
            amount=st.number_input("Valor ($)",min_value=1.0,step=10000.0)
            movement_date=st.date_input("Fecha",value=date.today())
            due=st.date_input("Fecha límite de devolución (si aplica)",value=date.today()+timedelta(days=30))
            desc=st.text_area("Condiciones, porcentaje acordado u observaciones")
            save=st.form_submit_button("Registrar movimiento",type="primary")
        if save:
            if not person.strip(): st.error("Escribe el nombre de la persona.")
            else:
                execute("""INSERT INTO capital_movements(movement_type,person,amount,movement_date,due_date,status,description,created_at)
                VALUES(?,?,?,?,?,?,?,?)""",(kind,person,amount,movement_date.isoformat(),due.isoformat() if kind.startswith("Préstamo") else "", "Activo",desc,datetime.now().isoformat(timespec="seconds")))
                st.success("Movimiento registrado.")
    with tab2:
        capital=query_df("""SELECT id,movement_type AS Tipo,person AS Persona,amount AS Valor,paid_amount AS 'Devuelto / reconocido',
        (amount-paid_amount) AS 'Saldo por devolver',movement_date AS Fecha,due_date AS 'Fecha límite',status AS Estado,description AS Observaciones
        FROM capital_movements ORDER BY movement_date DESC""")
        st.dataframe(capital.drop(columns=["id"]) if not capital.empty else capital,use_container_width=True,hide_index=True)
        if not capital.empty:
            st.metric("Capital/préstamos registrados",money(capital["Valor"].sum()) + " COP")
            st.metric("Saldo pendiente de devolución",money(capital["Saldo por devolver"].sum()) + " COP")
    with tab3:
        movements=query_df("SELECT id,movement_type,person,amount,paid_amount FROM capital_movements WHERE status!='Cerrado' ORDER BY id DESC")
        if movements.empty:
            st.info("No hay movimientos activos.")
        else:
            opts={f"#{r['id']} · {r['person']} · {r['movement_type']} · saldo {money(r['amount']-r['paid_amount'])}":int(r["id"]) for _,r in movements.iterrows()}
            label=st.selectbox("Movimiento",list(opts))
            mov=one("SELECT * FROM capital_movements WHERE id=?",(opts[label],))
            balance=float(mov["amount"])-float(mov["paid_amount"])
            st.write(f"Saldo registrado: **{money(balance)} COP**")
            with st.form("capital_payment"):
                val=st.number_input("Valor de devolución / pago ($)",min_value=0.0,max_value=max(balance,0),step=1000.0)
                pdate=st.date_input("Fecha",value=date.today())
                note=st.text_input("Detalle")
                submit=st.form_submit_button("Registrar movimiento")
            if submit:
                if val<=0: st.error("El valor debe ser mayor que cero.")
                else:
                    execute("INSERT INTO capital_payments(movement_id,amount,payment_date,note) VALUES(?,?,?,?)",(mov["id"],val,pdate.isoformat(),note))
                    newpaid=float(mov["paid_amount"])+val
                    execute("UPDATE capital_movements SET paid_amount=?,status=? WHERE id=?",(newpaid,"Cerrado" if newpaid>=mov["amount"] else "Activo",mov["id"]))
                    st.success("Movimiento actualizado."); st.rerun()


# ----------------------------- REPORTES -------------------------------------
elif page == "Reportes":
    st.title("Reportes e informes")
    start=st.date_input("Desde",value=date.today().replace(day=1),key="report_start")
    end=st.date_input("Hasta",value=date.today(),key="report_end")
    if start>end:
        st.error("La fecha inicial no puede ser posterior a la fecha final.")
        st.stop()
    date_params=(start.isoformat(),end.isoformat())
    sales=query_df("""SELECT s.sale_code AS Venta,s.sale_date AS Fecha,COALESCE(c.name,'Cliente ocasional') AS Cliente,
        s.sale_type AS Tipo,s.total AS Total,s.paid_total AS Recibido,(s.total-s.paid_total) AS Saldo,
        (s.total-s.cost_total) AS 'Ganancia bruta',s.status AS Estado
        FROM sales s LEFT JOIN clients c ON c.id=s.client_id
        WHERE s.sale_date BETWEEN ? AND ? AND s.status!='Cancelado' ORDER BY s.sale_date""",date_params)
    revenue=float(sales["Total"].sum()) if not sales.empty else 0
    received=float(sales["Recibido"].sum()) if not sales.empty else 0
    profit=float(sales["Ganancia bruta"].sum()) if not sales.empty else 0
    a,b,c=st.columns(3)
    a.metric("Ventas del periodo",money(revenue) + " COP")
    b.metric("Pagos recibidos",money(received) + " COP")
    c.metric("Ganancia bruta estimada",money(profit) + " COP")
    t1,t2,t3,t4=st.tabs(["Ventas","Productos más vendidos","Inventario","Clientes con deuda"])
    with t1:
        st.dataframe(sales,use_container_width=True,hide_index=True)
    with t2:
        best=query_df("""SELECT si.product_code AS Referencia,si.product_name AS Producto,SUM(si.quantity) AS Unidades,
        SUM(si.line_total) AS Ventas
        FROM sale_items si JOIN sales s ON s.id=si.sale_id
        WHERE s.sale_date BETWEEN ? AND ? AND s.status!='Cancelado'
        GROUP BY si.product_id ORDER BY Unidades DESC""",date_params)
        st.dataframe(best,use_container_width=True,hide_index=True)
        if not best.empty:
            st.bar_chart(best.set_index("Producto")["Unidades"])
    with t3:
        inv=query_df("SELECT code AS Referencia,name AS Producto,color AS Color,stock AS Existencias,min_stock AS Mínimo,cost AS Costo,price_retail AS 'Precio detal' FROM products WHERE active=1 ORDER BY name")
        st.dataframe(inv,use_container_width=True,hide_index=True)
    with t4:
        debts=query_df("""SELECT COALESCE(c.name,'Cliente ocasional') AS Cliente,s.sale_code AS Venta,s.sale_date AS Fecha,
        s.due_date AS 'Fecha límite',s.total AS Total,s.paid_total AS Abonado,(s.total-s.paid_total) AS Saldo,s.status AS Estado
        FROM sales s LEFT JOIN clients c ON c.id=s.client_id
        WHERE s.total>s.paid_total AND s.status!='Cancelado' ORDER BY s.due_date""")
        st.dataframe(debts,use_container_width=True,hide_index=True)
    if st.button("Preparar archivo Excel del negocio",type="primary"):
        product_df=query_df("SELECT code,name,category,color,size,cost,price_retail,price_wholesale,stock,min_stock,supplier FROM products")
        client_df=query_df("SELECT name,document,phone,whatsapp,email,address,city,birthday,notes FROM clients")
        payment_df=query_df("""SELECT s.sale_code,p.payment_date,p.amount,p.method,p.note FROM payments p JOIN sales s ON s.id=p.sale_id""")
        capital_df=query_df("SELECT movement_type,person,amount,paid_amount,movement_date,due_date,status,description FROM capital_movements")
        xlsx=df_to_excel({"Ventas":sales,"Productos":product_df,"Clientes":client_df,"Pagos":payment_df,"Capital":capital_df,"Inventario":inv})
        st.download_button("Descargar reporte Excel",xlsx,file_name=f"the_house_b_reporte_{start}_{end}.xlsx",mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")


# ----------------------------- CONFIGURACIÓN --------------------------------
elif page == "Configuración":
    st.title("Configuración y seguridad")
    t1,t2,t3=st.tabs(["Negocio","Cambiar contraseña","Copia de seguridad"])
    with t1:
        business_name=st.text_input("Nombre del negocio",value=get_setting("business_name",APP_NAME))
        if st.button("Guardar nombre"):
            set_setting("business_name",business_name)
            st.success("Configuración guardada.")
        st.info("Estilo visual: negro carbón y dorado inspirado en The House B, adaptado para celular y computador.")
        st.warning("La aplicación genera recibos internos, pero no factura electrónica oficial ante la DIAN.")
    with t2:
        with st.form("password_change"):
            old=st.text_input("Contraseña actual",type="password")
            new=st.text_input("Nueva contraseña",type="password")
            confirm=st.text_input("Confirmar nueva contraseña",type="password")
            change=st.form_submit_button("Actualizar contraseña",type="primary")
        if change:
            user=one("SELECT * FROM users WHERE username=?",(st.session_state.username,))
            if not verify_password(old,user["salt"],user["password_hash"]):
                st.error("La contraseña actual no coincide.")
            elif len(new)<10:
                st.error("Usa al menos 10 caracteres.")
            elif new!=confirm:
                st.error("Las contraseñas nuevas no coinciden.")
            else:
                salt,digest=hash_password(new)
                execute("UPDATE users SET salt=?,password_hash=? WHERE id=?",(salt,digest,user["id"]))
                st.success("Contraseña actualizada.")
    with t3:
        st.write("Descarga una copia de la base de datos para guardarla en un lugar seguro.")
        if os.path.exists(DB_PATH):
            with open(DB_PATH,"rb") as f:
                backup=f.read()
            st.download_button("Descargar copia de seguridad SQLite",backup,
                               file_name=f"the_house_b_backup_{today_iso()}.db",
                               mime="application/x-sqlite3",type="primary")
        st.caption("Esta versión incluye copia manual descargable desde Configuración.")
        st.warning("En Streamlit Cloud el archivo SQLite local puede perderse al reiniciar o redeplegar la aplicación. Descarga copias frecuentes o configura una base de datos externa persistente antes de usarla con información real.")


# ----------------------------- PIE ------------------------------------------
st.divider()
st.markdown(
    '<div style="text-align:center;color:#8f887c;font-size:11px;letter-spacing:1.5px;">THE HOUSE B · GESTIÓN INTERNA · VERSIÓN 1.1</div>',
    unsafe_allow_html=True
)
