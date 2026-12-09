import streamlit as st
import json
import os
import re
import shutil
import base64
import unicodedata
import io
import datetime
import zipfile
import urllib.request
import urllib.error
import urllib.parse
import time
import pandas as pd
from PIL import Image, ImageDraw, ImageFont, ImageOps
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.platypus import Image as RLImage
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

# CƠ CHẾ LƯU COOKIE 24H
HAS_STX = False
try:
    import extra_streamlit_components as stx
    HAS_STX = True
except ImportError:
    pass

# ==========================================
# TỰ ĐỘNG TẢI PHÔNG CHỮ CHUẨN CHO LINUX CLOUD
# ==========================================
def download_fonts():
    try:
        if not os.path.exists("arial.ttf"):
            urllib.request.urlretrieve("https://raw.githubusercontent.com/matomo-org/travis-scripts/master/fonts/Arial.ttf", "arial.ttf")
        if not os.path.exists("arialbd.ttf"):
            urllib.request.urlretrieve("https://raw.githubusercontent.com/matomo-org/travis-scripts/master/fonts/Arial_Bold.ttf", "arialbd.ttf")
    except Exception:
        pass
download_fonts()

# ==========================================
# CẤU HÌNH TRANG WEB & GIAO DIỆN CSS GLOBAL
# ==========================================
st.set_page_config(page_title="Phần Mềm Quản Lý Thẻ Taekwondo", page_icon="🏆", layout="wide")

st.markdown("""
    <style>
    input:disabled {
        color: #000000 !important;
        -webkit-text-fill-color: #000000 !important;
        font-weight: 600 !important;
        background-color: #f0f2f6 !important;
    }
    .card-title { font-size: 16px; font-weight: 800; color: #2c3e50; margin: 6px 0 4px 0; line-height: 1.3; text-transform: capitalize; }
    .card-text { font-size: 13px; margin: 0px 0px 3px 0px; color: #34495e; font-weight: 500; }
    .card-footer { font-size: 11px; color: #95a5a6; font-style: italic; margin-top: 6px; border-top: 1px dashed #ecf0f1; padding-top: 6px; }
    .stTabs [data-baseweb="tab-list"] { gap: 8px; }
    .stTabs [data-baseweb="tab"] { height: 50px; white-space: pre-wrap; background-color: #f8f9fa; border-radius: 4px 4px 0px 0px; gap: 1px; padding-top: 10px; padding-bottom: 10px; }
    .stTabs [aria-selected="true"] { background-color: #e0f7fa; color: #2980b9; font-weight: bold; border-bottom: 3px solid #2980b9; }
    div[role="radiogroup"] { flex-direction: row; gap: 20px; }
    section[data-testid="stSidebar"] div[role="radiogroup"] { flex-direction: column; gap: 6px; }
    </style>
""", unsafe_allow_html=True)

CARDS_FILE = "data/submitted_cards.json"
CONFIG_GRAPHICS_FILE = "data/config_the.json"
USERS_FILE = "data/users.json"
SETTINGS_FILE = "data/settings.json"

# LINK GOOGLE APPS SCRIPT LƯU THƯ MỤC RIÊNG TỪNG NGƯỜI VỀ GOOGLE DRIVE (GẮN CỨNG MẶC ĐỊNH)
DEFAULT_DRIVE_GAS_URL = "https://script.google.com/macros/s/AKfycbzVuK0VRCJ_6muZkQMOL7IogNkJQc5sAHo3iPEfZMGnxGilY4U9ohATVTKj026927Bwtw/exec"

# TỰ ĐỘNG NHẬN THƯ MỤC CỤC BỘ C:\PHAN_MEM_IN_THE_VTF\data\avatars KHI CHẠY WINDOWS
LOCAL_VTF_AVATARS = r"C:\PHAN_MEM_IN_THE_VTF\data\avatars"
if os.name == "nt" and os.path.exists(r"C:\PHAN_MEM_IN_THE_VTF"):
    AVATARS_DIR = LOCAL_VTF_AVATARS
else:
    AVATARS_DIR = "data/avatars"

os.makedirs("data", exist_ok=True)
os.makedirs(AVATARS_DIR, exist_ok=True)

ALL_ROLES = ["VĐV", "HLV", "HLV Trưởng", "Trưởng đoàn", "Trọng tài", "Ban tổ chức", "VIP", "Nhân viên", "Truyền thông"]

TEXT_CASE_OPTS = ["Viết hoa toàn bộ", "Giữ nguyên gốc", "Viết hoa chữ cái đầu mỗi chữ", "Chỉ viết hoa chữ đầu của câu"]

FIELD_OPTIONS = [
    "Họ và Tên", "Chức Vụ", "Năm sinh", "Đơn vị", "Nội dung (Hạng cân)",
    "Lứa tuổi", "Đẳng cấp", "Mã Hội Viên", "Đơn vị & Mã", "Mã Đơn vị gốc",
    "[Thông minh] Nội dung (VĐV) - Năm sinh (HLV/VIP)",
    "[Thông minh] Lứa tuổi (VĐV) - Chức vụ (HLV/VIP)", "Trống (Không in)"
]

REQUIRED_CFG_KEYS = [
    "cfg_font_choice", "cfg_img_x", "cfg_img_y", "cfg_img_w", "cfg_img_h",
    "cfg_w_card_cm", "cfg_h_card_cm", "cfg_layout_pdf", "cfg_bg_option",
    "cfg_map1", "cfg_map2", "cfg_map3", "cfg_map4",
    "cfg_c1", "cfg_s1", "cfg_x1", "cfg_y1", "cfg_case1", "cfg_b1",
    "cfg_c2", "cfg_s2", "cfg_x2", "cfg_y2", "cfg_case2", "cfg_b2",
    "cfg_c3", "cfg_s3", "cfg_x3", "cfg_y3", "cfg_case3", "cfg_b3",
    "cfg_c4", "cfg_s4", "cfg_x4", "cfg_y4", "cfg_case4", "cfg_b4"
]

UNIT_NAMES = {
    "AGIA": "An Giang", "BRVT": "Bà Rịa - Vũng Tàu", "BACL": "Bạc Liêu", "BGIA": "Bắc Giang",
    "BKAN": "Bắc Kạn", "BNIN": "Bắc Ninh", "BENT": "Bến Tre", "BDIN": "Bình Định",
    "BDUO": "Bình Dương", "BPHU": "Bình Phước", "BTHU": "Bình Thuận", "CMAU": "Cà Mau",
    "CTHO": "Cần Thơ", "CBAN": "Cao Bằng", "DLAK": "Đắk Lắk", "DNON": "Đắk Nông",
    "DBIE": "Điện Biên", "DNAI": "Đồng Nai", "DTHA": "Đồng Tháp", "GLAI": "Gia Lai",
    "HAGI": "Hà Giang", "HNAM": "Hà Nam", "HANO": "Hà Nội", "HTIN": "Hà Tĩnh",
    "HDUO": "Hải Dương", "HPHO": "Hải Phòng", "HAUG": "Hậu Giang", "HBIN": "Hòa Bình",
    "HCMI": "TP. Hồ Chí Minh", "HYEN": "Hưng Yên", "KHOA": "Khánh Hòa", "KGIA": "Kiên Giang",
    "KTUM": "Kon Tum", "LCHA": "Lai Châu", "LDON": "Lâm Đồng", "LSON": "Lạng Sơn",
    "LCAI": "Lào Cai", "LANO": "Long An", "NDIN": "Nam Định", "NGAN": "Nghệ An",
    "NBIN": "Ninh Bình", "NTHU": "Ninh Thuận", "PTHO": "Phú Thọ", "PYEN": "Phú Yên",
    "QBIN": "Quảng Bình", "QNAM": "Quảng Nam", "QNGI": "Quảng Ngãi", "QNIN": "Quảng Ninh",
    "QTRI": "Quảng Trị", "STRA": "Sóc Trăng", "SLAN": "Sơn La", "TNIN": "Tây Ninh",
    "TBIN": "Thái Bình", "TNGU": "Thái Nguyên", "THAN": "Thanh Hóa", "TTHU": "Thừa Thiên Huế",
    "TGIA": "Tiền Giang", "TVIN": "Trà Vinh", "TQUA": "Tuyên Quang", "VLON": "Vĩnh Long",
    "VPHU": "Vĩnh Phúc", "YBAI": "Yên Bái", "CAND": "Công An Nhân Dân", "QDOI": "Quân Đội",
    "BTC": "Ban Tổ Chức Giải"
}

# ==========================================
# KHỞI TẠO TRẠNG THÁI HỆ THỐNG
# ==========================================
for k in [
    'logged_in', 'user_name', 'user_role', 'user_unit', 'user_scope', 'user_tourney',
    'can_print', 'clear_form', 'success_msg', 'success_url', 'edit_idx',
    'show_settings', 'edit_tourney_idx', 'cookie_fetched', 'last_gh_error', 'gh_test_result'
]:
    if k not in st.session_state:
        if k in ['logged_in', 'clear_form', 'show_settings', 'can_print', 'cookie_fetched']:
            st.session_state[k] = False
        elif k in ['edit_idx', 'edit_tourney_idx', 'gh_test_result']:
            st.session_state[k] = None
        else:
            st.session_state[k] = ""

if 'form_reset_ver' not in st.session_state:
    st.session_state['form_reset_ver'] = 0

if st.session_state['clear_form']:
    st.session_state['clear_form'] = False

# ==============================================================
# ĐỒNG BỘ VĨNH VIỄN LÊN GITHUB (HỖ TRỢ TỆP > 1 MB, TỰ THỬ LẠI 409)
# ==============================================================
def get_secret_val(key_name, default_val=""):
    try:
        return st.secrets.get(key_name, default_val)
    except Exception:
        return default_val

def get_github_sync_info():
    token = str(get_secret_val("GITHUB_TOKEN", "")).strip()
    repo = str(get_secret_val("GITHUB_REPO", "ttuananhoffcial-art/phan-mem-in-the-thi-dau-vdv")).strip()
    branch = str(get_secret_val("GITHUB_BRANCH", "main")).strip()
    return token, repo, branch

def get_github_headers(token):
    return {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github.v3+json",
        "User-Agent": "VTF-Card-Manager"
    }

def github_get_file_sha(repo, branch, repo_path, headers):
    """Lấy mã sha qua danh sách thư mục cha để hoạt động ổn định cả khi tệp lớn hơn 1 MB."""
    clean_path = repo_path.replace("\\", "/").lstrip("/")
    parent_dir = os.path.dirname(clean_path).replace("\\", "/")
    encoded_parent = urllib.parse.quote(parent_dir, safe="/")
    encoded_branch = urllib.parse.quote(branch, safe="")
    if encoded_parent:
        list_url = f"https://api.github.com/repos/{repo}/contents/{encoded_parent}?ref={encoded_branch}"
    else:
        list_url = f"https://api.github.com/repos/{repo}/contents?ref={encoded_branch}"

    try:
        req = urllib.request.Request(list_url, headers=headers, method="GET")
        with urllib.request.urlopen(req, timeout=15) as resp:
            items = json.loads(resp.read().decode("utf-8"))
            if isinstance(items, list):
                for item in items:
                    if item.get("path") == clean_path:
                        return item.get("sha")
    except Exception:
        pass

    try:
        encoded_path = urllib.parse.quote(clean_path, safe="/")
        api_url = f"https://api.github.com/repos/{repo}/contents/{encoded_path}?ref={encoded_branch}"
        req = urllib.request.Request(api_url, headers=headers, method="GET")
        with urllib.request.urlopen(req, timeout=12) as resp:
            info = json.loads(resp.read().decode("utf-8"))
            if isinstance(info, dict):
                return info.get("sha")
    except Exception:
        return None
    return None

def test_github_connection():
    """Kiểm tra quyền ghi thật vào kho GitHub thay vì chỉ kiểm tra có chuỗi token."""
    token, repo, branch = get_github_sync_info()
    if not token or not repo:
        return False, "Chưa cấu hình GITHUB_TOKEN trong Secrets của Streamlit Cloud."
    headers = get_github_headers(token)
    try:
        req = urllib.request.Request(f"https://api.github.com/repos/{repo}", headers=headers, method="GET")
        with urllib.request.urlopen(req, timeout=12) as resp:
            info = json.loads(resp.read().decode("utf-8"))
            perms = info.get("permissions", {})
            if perms.get("push"):
                return True, f"Kết nối ghi dữ liệu thành công tới `{repo}` (nhánh `{branch}`)."
            return False, "Token hợp lệ nhưng THIẾU quyền ghi (chưa tích ô 'repo' khi tạo token)."
    except urllib.error.HTTPError as e:
        if e.code == 401:
            return False, "Lỗi HTTP 401: GITHUB_TOKEN sai, đã hết hạn hoặc bị GitHub thu hồi. Cần tạo token mới và cập nhật lại Secrets."
        if e.code == 403:
            return False, "Lỗi HTTP 403: Token không có quyền ghi vào kho này (kiểm tra lại tích ô 'repo')."
        if e.code == 404:
            return False, f"Lỗi HTTP 404: Không tìm thấy kho `{repo}` hoặc token không có quyền truy cập."
        return False, f"GitHub từ chối kết nối (HTTP {e.code})."
    except Exception as e:
        return False, f"Lỗi mạng khi kết nối GitHub: {e}"

def github_sync_file(repo_path, raw_bytes, commit_msg="Auto sync data"):
    """Đẩy tệp lên GitHub, chịu được tệp > 1 MB và tự thử lại nếu gặp HTTP 409 Conflict."""
    token, repo, branch = get_github_sync_info()
    if not token or not repo:
        st.session_state["last_gh_error"] = "Chưa có GITHUB_TOKEN trong Secrets — dữ liệu mới chỉ lưu tạm trên Cloud."
        return False

    clean_path = repo_path.replace("\\", "/").lstrip("/")
    encoded_path = urllib.parse.quote(clean_path, safe="/")
    api_url = f"https://api.github.com/repos/{repo}/contents/{encoded_path}"
    headers = get_github_headers(token)

    for attempt in range(2):
        sha = github_get_file_sha(repo, branch, clean_path, headers)
        payload = {
            "message": commit_msg,
            "content": base64.b64encode(raw_bytes).decode("utf-8"),
            "branch": branch
        }
        if sha:
            payload["sha"] = sha

        try:
            data_bytes = json.dumps(payload).encode("utf-8")
            headers_put = dict(headers)
            headers_put["Content-Type"] = "application/json"
            req_put = urllib.request.Request(api_url, data=data_bytes, headers=headers_put, method="PUT")
            with urllib.request.urlopen(req_put, timeout=40) as resp:
                if resp.status in (200, 201):
                    st.session_state["last_gh_error"] = ""
                    return True
        except urllib.error.HTTPError as e:
            err_detail = e.read().decode("utf-8", errors="ignore")[:250]
            if e.code in (409, 422) and attempt == 0:
                time.sleep(0.5)
                continue
            st.session_state["last_gh_error"] = f"Không đồng bộ được `{clean_path}` lên GitHub (HTTP {e.code}): {err_detail}"
            return False
        except Exception as e:
            st.session_state["last_gh_error"] = f"Lỗi mạng khi đồng bộ `{clean_path}` lên GitHub: {e}"
            return False
    return False

def force_sync_all_data_to_github():
    """Đẩy toàn bộ 4 tệp dữ liệu hiện tại trên máy chủ lên GitHub ngay lập tức."""
    results = []
    targets = [
        (CARDS_FILE, "Force sync submitted_cards.json"),
        (USERS_FILE, "Force sync users.json"),
        (SETTINGS_FILE, "Force sync settings.json"),
        (CONFIG_GRAPHICS_FILE, "Force sync config_the.json"),
    ]
    for path, msg in targets:
        if os.path.exists(path):
            try:
                with open(path, "rb") as f:
                    raw = f.read()
                ok = github_sync_file(path, raw, msg)
                results.append((path, ok, "" if ok else st.session_state.get("last_gh_error", "Lỗi không xác định")))
            except Exception as e:
                results.append((path, False, str(e)))
    return results

def remove_accents(input_str):
    nfkd_form = unicodedata.normalize('NFKD', str(input_str))
    only_ascii = u"".join([c for c in nfkd_form if not unicodedata.combining(c)])
    return only_ascii.replace("Đ", "D").replace("đ", "d")

def sanitize_folder_name(text):
    clean = remove_accents(str(text).strip())
    clean = re.sub(r'[^A-Za-z0-9_-]+', '_', clean).strip('_')
    return clean or "Khong_Xac_Dinh"

def is_national_unit_name(unit_str):
    u = str(unit_str).strip().upper()
    if not u:
        return False
    if u in {k.upper() for k in UNIT_NAMES.keys()}:
        return True
    if u in {v.upper() for v in UNIT_NAMES.values()}:
        return True
    return False

def get_full_unit_name(code):
    code_clean = str(code).strip().upper()
    if code_clean in UNIT_NAMES:
        return UNIT_NAMES[code_clean]
    if code_clean == "TAT_CA_TINH":
        return "Toàn bộ Giải Tỉnh (CLB)"
    return str(code).strip()

# ==============================================================
# ĐỌC / GHI TÀI KHOẢN, CÀI ĐẶT, HỒ SƠ (CÓ AUTO-SYNC GITHUB)
# ==============================================================
def load_settings():
    os.makedirs("data", exist_ok=True)
    default_data = {
        "lua_tuoi": [], "noi_dung": [], "tournaments": [],
        "printed_status": {}, "drive_gas_url": DEFAULT_DRIVE_GAS_URL
    }
    if not os.path.exists(SETTINGS_FILE):
        with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump(default_data, f, indent=4, ensure_ascii=False)
        return default_data
    try:
        with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            if not isinstance(data, dict):
                return default_data
            for k in ["lua_tuoi", "noi_dung", "tournaments"]:
                if k not in data or not isinstance(data[k], list):
                    data[k] = []
            if "printed_status" not in data or not isinstance(data["printed_status"], dict):
                data["printed_status"] = {}
            if not str(data.get("drive_gas_url", "")).strip():
                data["drive_gas_url"] = DEFAULT_DRIVE_GAS_URL
            for t in data["tournaments"]:
                if not t.get("card_end_date"):
                    t["card_end_date"] = t.get("end_date", "")
            return data
    except Exception:
        return default_data

def save_settings(data, sync_github=True):
    os.makedirs("data", exist_ok=True)
    raw = json.dumps(data, indent=4, ensure_ascii=False).encode("utf-8")
    with open(SETTINGS_FILE, "wb") as f:
        f.write(raw)
    if sync_github:
        return github_sync_file(SETTINGS_FILE, raw, "Update settings.json")
    return True

def load_users():
    os.makedirs("data", exist_ok=True)
    if not os.path.exists(USERS_FILE):
        default_admin = {
            "admin": {
                "password": "123456",
                "role": "ADMIN",
                "unit": "Tất cả",
                "scope": "ALL",
                "can_print": True
            }
        }
        raw = json.dumps(default_admin, indent=4, ensure_ascii=False).encode("utf-8")
        with open(USERS_FILE, "wb") as f:
            f.write(raw)
        return default_admin
    try:
        with open(USERS_FILE, "r", encoding="utf-8") as f:
            users_db = json.load(f)
            for uname, info in users_db.items():
                if info.get("role") == "ADMIN":
                    info.setdefault("scope", "ALL")
                elif "scope" not in info or not info["scope"]:
                    info["scope"] = "QGIA" if is_national_unit_name(info.get("unit", "")) else "TINH"
            return users_db
    except Exception:
        return {}

def save_users(users_data):
    os.makedirs("data", exist_ok=True)
    raw = json.dumps(users_data, indent=4, ensure_ascii=False).encode("utf-8")
    with open(USERS_FILE, "wb") as f:
        f.write(raw)
    return github_sync_file(USERS_FILE, raw, "Update users.json")

def cleanup_expired_accounts(settings_obj):
    """Tự động xóa tài khoản Giải Tỉnh và Admin phụ khi đã qua Ngày kết thúc giải đấu. Giữ nguyên Quốc Gia & Admin chính."""
    users_db = load_users()
    if not users_db:
        return
    today = datetime.date.today()
    tournaments_by_name = {t.get("name", ""): t for t in settings_obj.get("tournaments", [])}
    to_delete = []

    for uname, info in users_db.items():
        role_u = info.get("role", "DON_VI")
        scope_u = info.get("scope", "TINH")
        if uname == "admin" or role_u == "ADMIN":
            continue
        if role_u == "DON_VI" and scope_u == "QGIA":
            continue

        if role_u == "ADMIN_PHU" or (role_u == "DON_VI" and scope_u == "TINH"):
            exp_str = ""
            t_name = info.get("tournament_name", "")
            if t_name and t_name in tournaments_by_name:
                exp_str = tournaments_by_name[t_name].get("end_date", "")
            if not exp_str:
                exp_str = info.get("expires_at", "")
            if exp_str:
                try:
                    exp_date = datetime.datetime.strptime(exp_str, "%Y-%m-%d").date()
                    if today > exp_date:
                        to_delete.append(uname)
                except Exception:
                    pass

    if to_delete:
        for u_del in to_delete:
            users_db.pop(u_del, None)
        save_users(users_db)

def load_submitted_cards():
    if not os.path.exists(CARDS_FILE):
        return []
    try:
        with open(CARDS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return []

def save_submitted_cards_all(cards_list, msg="Update submitted_cards.json"):
    os.makedirs("data", exist_ok=True)
    raw = json.dumps(cards_list, ensure_ascii=False).encode("utf-8")
    with open(CARDS_FILE, "wb") as f:
        f.write(raw)
    return github_sync_file(CARDS_FILE, raw, msg)

def save_submitted_card(card_data):
    cards = load_submitted_cards()
    cards.append(card_data)
    return save_submitted_cards_all(cards, f"Add card {card_data.get('Mã', '')}")

def get_default_graphics_config():
    return {
        "font_choice": "Arial", "img_x": 116, "img_y": 1380, "img_w": 586, "img_h": 800,
        "w_card_cm": 10.00, "h_card_cm": 14.00, "layout_pdf": "🔲 4 thẻ / 1 trang A4", "bg_option": "🖼️ In đầy đủ",
        "data_mapping": ["Họ và Tên", "Đơn vị", "[Thông minh] Nội dung (VĐV) - Năm sinh (HLV/VIP)", "[Thông minh] Lứa tuổi (VĐV) - Chức vụ (HLV/VIP)"],
        "lines": [
            {"color": "#ff0000", "initial_size": 95, "l_x": 1243, "l_y": 1780, "text_case": 0, "is_bold": True},
            {"color": "#000000", "initial_size": 109, "l_x": 1243, "l_y": 1894, "text_case": 0, "is_bold": True},
            {"color": "#000000", "initial_size": 100, "l_x": 1243, "l_y": 2048, "text_case": 0, "is_bold": True},
            {"color": "#000000", "initial_size": 85, "l_x": 1243, "l_y": 2201, "text_case": 0, "is_bold": True}
        ]
    }

def load_graphics_config():
    os.makedirs("data", exist_ok=True)
    default_config = get_default_graphics_config()
    if not os.path.exists(CONFIG_GRAPHICS_FILE):
        with open(CONFIG_GRAPHICS_FILE, "w", encoding="utf-8") as f:
            json.dump(default_config, f, indent=4, ensure_ascii=False)
        return default_config
    try:
        with open(CONFIG_GRAPHICS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            if not isinstance(data, dict):
                return default_config
            if float(data.get("w_card_cm", 0)) <= 0:
                data["w_card_cm"] = default_config["w_card_cm"]
            if float(data.get("h_card_cm", 0)) <= 0:
                data["h_card_cm"] = default_config["h_card_cm"]
            if int(data.get("img_w", 0)) <= 0:
                data["img_w"] = default_config["img_w"]
            if int(data.get("img_h", 0)) <= 0:
                data["img_h"] = default_config["img_h"]
            if "data_mapping" not in data or len(data.get("data_mapping", [])) < 4:
                data["data_mapping"] = default_config["data_mapping"]
            if "lines" not in data or len(data.get("lines", [])) < 4:
                data["lines"] = default_config["lines"]
            else:
                for i in range(4):
                    if int(data["lines"][i].get("initial_size", 0)) <= 0:
                        data["lines"][i]["initial_size"] = default_config["lines"][i]["initial_size"]
                    if int(data["lines"][i].get("l_x", 0)) <= 0 and int(data["lines"][i].get("l_y", 0)) <= 0:
                        data["lines"][i]["l_x"] = default_config["lines"][i]["l_x"]
                        data["lines"][i]["l_y"] = default_config["lines"][i]["l_y"]
            return data
    except Exception:
        return default_config

def save_graphics_config(config):
    os.makedirs("data", exist_ok=True)
    raw = json.dumps(config, indent=4, ensure_ascii=False).encode("utf-8")
    with open(CONFIG_GRAPHICS_FILE, "wb") as f:
        f.write(raw)
    return github_sync_file(CONFIG_GRAPHICS_FILE, raw, "Update config_the.json")

def mark_as_printed(tourney, unit):
    """Đánh dấu đã in cục bộ ngay lập tức (không đẩy GitHub giữa lúc tải PDF để tránh tải lại trang mất thông tin)."""
    cur = load_settings()
    if "printed_status" not in cur or not isinstance(cur["printed_status"], dict):
        cur["printed_status"] = {}
    if tourney not in cur["printed_status"] or not isinstance(cur["printed_status"][tourney], list):
        cur["printed_status"][tourney] = []
    if unit not in cur["printed_status"][tourney]:
        cur["printed_status"][tourney].append(unit)
        save_settings(cur, sync_github=False)

def unmark_as_printed(tourney, unit):
    cur = load_settings()
    if isinstance(cur.get("printed_status"), dict) and isinstance(cur["printed_status"].get(tourney), list):
        cur["printed_status"][tourney] = [u for u in cur["printed_status"][tourney] if str(u).strip().upper() != str(unit).strip().upper()]
        save_settings(cur, sync_github=False)

# ==============================================================
# LƯU THƯ MỤC RIÊNG TỪNG NGƯỜI (CỤC BỘ + GOOGLE DRIVE)
# ==============================================================
def build_person_info_text(card_data):
    lines = [
        "=== THÔNG TIN ĐĂNG KÝ LÀM THẺ TAEKWONDO ===",
        f"Họ và tên     : {card_data.get('Họ tên', '')}",
        f"Mã định danh  : {card_data.get('Mã', '')}",
        f"Chức vụ       : {card_data.get('Chức vụ', '')}",
        f"Đơn vị / CLB  : {get_full_unit_name(card_data.get('Đơn_vị', ''))} ({card_data.get('Đơn_vị', '')})",
        f"Năm sinh      : {card_data.get('Năm sinh', '')}",
        f"Cấp / Đẳng    : {card_data.get('Đẳng cấp', '')}",
        f"Lứa tuổi      : {card_data.get('Lứa tuổi', '')}",
        f"Nội dung      : {card_data.get('Nội dung', '')}",
        f"Người nộp     : {card_data.get('Người_nộp', '')}",
        f"Thời gian lưu : {card_data.get('Thời_gian_nộp', datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'))}",
    ]
    return "\n".join(lines)

def get_drive_gas_url():
    sec_url = str(get_secret_val("DRIVE_GAS_URL", "")).strip()
    if sec_url:
        return sec_url
    saved_url = str(load_settings().get("drive_gas_url", "")).strip()
    return saved_url if saved_url else DEFAULT_DRIVE_GAS_URL

def sync_person_folder_to_drive(action, unit_folder, person_folder, image_b64="", info_txt="", info_json=""):
    gas_url = get_drive_gas_url()
    if not gas_url:
        return False, ""
    payload = {
        "action": action,
        "unit_folder": unit_folder,
        "person_folder": person_folder,
        "image_b64": image_b64,
        "info_txt": info_txt,
        "info_json": info_json
    }
    try:
        req = urllib.request.Request(
            gas_url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST"
        )
        with urllib.request.urlopen(req, timeout=25) as resp:
            body = resp.read().decode("utf-8", errors="ignore")
            try:
                res_json = json.loads(body)
                return bool(res_json.get("ok", True)), res_json.get("folder_url", "")
            except Exception:
                return True, ""
    except Exception:
        return False, ""

def process_image_to_jpeg_bytes(uploaded_file):
    if uploaded_file is None:
        return None
    try:
        raw_bytes = uploaded_file.getvalue()
        if not raw_bytes:
            return None
        img = Image.open(io.BytesIO(raw_bytes))
        img = ImageOps.exif_transpose(img)
        if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
            bg = Image.new("RGB", img.size, (255, 255, 255))
            img_rgba = img.convert("RGBA")
            bg.paste(img_rgba, mask=img_rgba.split()[3])
            img = bg
        elif img.mode != "RGB":
            img = img.convert("RGB")
        img.thumbnail((600, 800), Image.Resampling.LANCZOS)
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=80, optimize=True)
        return buf.getvalue()
    except Exception as e:
        st.error(f"❌ Lỗi đọc định dạng ảnh: {e}")
        return None

def save_person_assets(card_data, jpeg_bytes=None):
    """Tạo thư mục riêng cho từng người gồm ảnh + thong_tin_dang_ky.txt/.json tại AVATARS_DIR và đẩy lên Google Drive."""
    unit_folder = sanitize_folder_name(card_data.get("Đơn_vị", "Khac"))
    person_folder = sanitize_folder_name(
        f"{card_data.get('Chức vụ', 'VDV')}_{card_data.get('Họ tên', 'Noname')}_{card_data.get('Mã', 'NoID')}"
    )
    info_txt = build_person_info_text(card_data)
    info_clean = {k: v for k, v in card_data.items() if k != "Ảnh_Base64"}
    info_json = json.dumps(info_clean, indent=2, ensure_ascii=False)

    img_b64 = card_data.get("Ảnh_Base64", "")
    if jpeg_bytes:
        img_b64 = base64.b64encode(jpeg_bytes).decode("utf-8")
        card_data["Ảnh_Base64"] = img_b64

    local_person_dir = os.path.join(AVATARS_DIR, unit_folder, person_folder)
    filepath = card_data.get("Ảnh_Path", "")
    try:
        os.makedirs(local_person_dir, exist_ok=True)
        with open(os.path.join(local_person_dir, "thong_tin_dang_ky.txt"), "w", encoding="utf-8") as f:
            f.write(info_txt)
        with open(os.path.join(local_person_dir, "thong_tin_dang_ky.json"), "w", encoding="utf-8") as f:
            f.write(info_json)
        if jpeg_bytes:
            img_file_path = os.path.join(local_person_dir, "anh_the.jpg")
            with open(img_file_path, "wb") as f:
                f.write(jpeg_bytes)
            filepath = img_file_path
    except Exception:
        pass

    card_data["Ảnh_Path"] = filepath
    card_data["Folder_Unit"] = unit_folder
    card_data["Folder_Person"] = person_folder
    card_data["Folder_Local"] = local_person_dir

    ok_drive, drive_url = sync_person_folder_to_drive(
        action="save_card",
        unit_folder=unit_folder,
        person_folder=person_folder,
        image_b64=img_b64,
        info_txt=info_txt,
        info_json=info_json
    )
    if ok_drive and drive_url:
        card_data["Drive_Folder_URL"] = drive_url
    return card_data

def remove_person_assets(card_data):
    folder_local = card_data.get("Folder_Local", "")
    if folder_local and os.path.isdir(folder_local):
        try:
            shutil.rmtree(folder_local, ignore_errors=True)
        except Exception:
            pass
    img_path = card_data.get("Ảnh_Path", "")
    if img_path and os.path.exists(img_path):
        try:
            os.remove(img_path)
        except Exception:
            pass
    u_folder = card_data.get("Folder_Unit") or sanitize_folder_name(card_data.get("Đơn_vị", "Khac"))
    p_folder = card_data.get("Folder_Person") or sanitize_folder_name(
        f"{card_data.get('Chức vụ', 'VDV')}_{card_data.get('Họ tên', 'Noname')}_{card_data.get('Mã', 'NoID')}"
    )
    sync_person_folder_to_drive(action="delete_card", unit_folder=u_folder, person_folder=p_folder)

def get_card_image_bytes(card):
    b64_val = card.get("Ảnh_Base64", "")
    if b64_val and isinstance(b64_val, str):
        try:
            clean_b64 = b64_val.split(",")[-1].strip()
            data = base64.b64decode(clean_b64)
            if data:
                return data
        except Exception:
            pass

    img_path = card.get("Ảnh_Path", "")
    if img_path and isinstance(img_path, str):
        candidates = [img_path, img_path.replace("\\", "/")]
        for p in candidates:
            if p and os.path.exists(p) and os.path.getsize(p) > 0:
                try:
                    with open(p, "rb") as f:
                        return f.read()
                except Exception:
                    pass
    return None

def set_edit_mode(idx):
    st.session_state['edit_idx'] = idx

def delete_card(idx):
    cards = load_submitted_cards()
    if 0 <= idx < len(cards):
        deleted_card = cards.pop(idx)
        remove_person_assets(deleted_card)
        ok_sync = save_submitted_cards_all(cards, f"Delete card {deleted_card.get('Mã', '')}")
        if ok_sync:
            st.session_state['success_msg'] = f"🗑️ Đã XÓA vĩnh viễn và đồng bộ GitHub hồ sơ của {deleted_card.get('Họ tên', '')}!"
        else:
            st.session_state['success_msg'] = f"🗑️ Đã XÓA cục bộ hồ sơ của {deleted_card.get('Họ tên', '')} (Kiểm tra lỗi đồng bộ GitHub phía trên)."

def toggle_settings():
    st.session_state['show_settings'] = not st.session_state['show_settings']

# ==============================================================
# MAP DỮ LIỆU, XUẤT PDF DANH SÁCH, ZIP THƯ MỤC CÁ NHÂN & IN THẺ
# ==============================================================
def get_mapped_value(card, field_name):
    unit_full = get_full_unit_name(card.get("Đơn_vị", ""))
    cv_goc = str(card.get("Chức vụ", "")).strip()
    if not cv_goc:
        cv_goc = "VĐV"
    cv_upper = cv_goc.upper()

    if cv_upper in ["VĐV", "VDV"]:
        cv_full = "Vận Động Viên"
    elif cv_upper == "HLV":
        cv_full = "Huấn Luyện Viên"
    elif cv_upper in ["HLV TRƯỞNG", "HLV TRUONG"]:
        cv_full = "Huấn Luyện Viên Trưởng"
    elif cv_upper in ["TRƯỞNG ĐOÀN", "TRUONG DOAN"]:
        cv_full = "Trưởng Đoàn"
    else:
        cv_full = cv_goc

    if field_name == "Họ và Tên": return str(card.get("Họ tên", ""))
    elif field_name == "Chức Vụ": return cv_full
    elif field_name == "Năm sinh": return str(card.get("Năm sinh", ""))
    elif field_name == "Đơn vị": return unit_full
    elif field_name == "Đẳng cấp": return str(card.get("Đẳng cấp", ""))
    elif field_name == "Nội dung (Hạng cân)": return str(card.get("Nội dung", ""))
    elif field_name == "Lứa tuổi": return str(card.get("Lứa tuổi", ""))
    elif field_name == "Mã Hội Viên": return str(card.get("Mã", ""))
    elif field_name == "Đơn vị & Mã": return f"{unit_full} - Mã: {card.get('Mã', '')}"
    elif field_name == "Mã Đơn vị gốc": return str(card.get("Đơn_vị_gốc", card.get("Đơn_vị", "")))
    elif field_name == "[Thông minh] Nội dung (VĐV) - Năm sinh (HLV/VIP)":
        return str(card.get("Nội dung", "")) if cv_upper in ["VĐV", "VDV"] else f"Năm sinh: {card.get('Năm sinh', '')}"
    elif field_name == "[Thông minh] Lứa tuổi (VĐV) - Chức vụ (HLV/VIP)":
        return str(card.get("Lứa tuổi", "")) if cv_upper in ["VĐV", "VDV"] else cv_full
    return ""

def tao_pdf_danh_sach(danh_sach_the, ten_don_vi):
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=0.5*cm, leftMargin=0.5*cm, topMargin=1*cm, bottomMargin=1*cm)
    story = []

    font_paths = ["arial.ttf", "C:/Windows/Fonts/arial.ttf", "D:/Windows/Fonts/arial.ttf"]
    font_bold_paths = ["arialbd.ttf", "C:/Windows/Fonts/arialbd.ttf", "D:/Windows/Fonts/arialbd.ttf"]
    font_name = 'Helvetica'
    font_bold = 'Helvetica-Bold'

    for fp in font_paths:
        if os.path.exists(fp):
            try:
                pdfmetrics.registerFont(TTFont('VnFont', fp))
                font_name = 'VnFont'
                break
            except Exception:
                pass
    for fbp in font_bold_paths:
        if os.path.exists(fbp):
            try:
                pdfmetrics.registerFont(TTFont('VnFont-Bold', fbp))
                font_bold = 'VnFont-Bold'
                break
            except Exception:
                pass

    title_style = ParagraphStyle('TitleStyle', fontName=font_bold, fontSize=16, alignment=1, spaceAfter=20, textColor='#2c3e50')
    text_style = ParagraphStyle('TextStyle', fontName=font_name, fontSize=8.5, leading=11, alignment=1)

    ten_day_du = get_full_unit_name(ten_don_vi).upper()
    story.append(Paragraph(f"DANH SÁCH NHÂN SỰ - {ten_day_du}", title_style))

    table_data = []
    row = []
    for c in danh_sach_the:
        cell_content = []
        img_data = get_card_image_bytes(c)
        if img_data:
            try:
                img = Image.open(io.BytesIO(img_data))
                img_w, img_h = img.size
                aspect = img_h / max(1, img_w)
                rl_img = RLImage(io.BytesIO(img_data), width=3.0*cm, height=3.0*cm*aspect)
                cell_content.append(rl_img)
                cell_content.append(Spacer(1, 0.1*cm))
            except Exception:
                pass

        cv = str(c.get("Chức vụ", "")).strip().upper()
        if cv in ["VĐV", "VDV", "VẬN ĐỘNG VIÊN"]: cv_hien_thi = "VĐV"
        elif cv in ["HLV", "HUẤN LUYỆN VIÊN"]: cv_hien_thi = "HLV"
        elif cv in ["HLV TRƯỞNG", "HLV TRUONG"]: cv_hien_thi = "HLV Trưởng"
        else: cv_hien_thi = c.get("Chức vụ", "")

        info_text = f"<font fontName='{font_bold}' size='9'>{c.get('Họ tên', '').upper()}</font><br/>"
        info_text += f"CV: <b>{cv_hien_thi}</b> | NS: {c.get('Năm sinh', '')}<br/>"
        if str(c.get('Đẳng cấp', '')).strip():
            info_text += f"Đẳng: {c.get('Đẳng cấp', '')}<br/>"
        info_text += f"Mã: {c.get('Mã', '')}<br/>"

        if cv in ["VĐV", "VDV", "VẬN ĐỘNG VIÊN"]:
            info_text += f"HC: {c.get('Nội dung', '')}<br/>"
            info_text += f"Tuổi: {c.get('Lứa tuổi', '')}"

        cell_content.append(Paragraph(info_text, text_style))
        row.append(cell_content)

        if len(row) == 5:
            table_data.append(row)
            row = []

    if row:
        while len(row) < 5:
            row.append("")
        table_data.append(row)

    if table_data:
        t = Table(table_data, colWidths=[4*cm]*5)
        t.setStyle(TableStyle([
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('INNERGRID', (0, 0), (-1, -1), 0.25, '#ecf0f1'),
            ('BOX', (0, 0), (-1, -1), 1, '#bdc3c7'),
            ('PADDING', (0, 0), (-1, -1), 3),
        ]))
        story.append(t)
    else:
        story.append(Paragraph("Chưa có dữ liệu.", text_style))

    doc.build(story)
    buffer.seek(0)
    return buffer.getvalue()

def tao_file_zip_xuat_du_lieu(danh_sach_the, ten_don_vi):
    """Đóng gói ZIP gồm thư mục riêng từng người (anh_the.jpg + thong_tin_dang_ky.txt) và PDF tổng hợp."""
    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zip_file:
        for c in danh_sach_the:
            p_folder = sanitize_folder_name(
                f"{c.get('Chức vụ', 'VDV')}_{c.get('Họ tên', 'Noname')}_{c.get('Mã', 'NoID')}"
            )
            info_txt = build_person_info_text(c)
            zip_file.writestr(f"Ho_So_Ca_Nhan/{p_folder}/thong_tin_dang_ky.txt", info_txt.encode("utf-8"))

            img_bytes = get_card_image_bytes(c)
            if img_bytes:
                try:
                    zip_file.writestr(f"Ho_So_Ca_Nhan/{p_folder}/anh_the.jpg", img_bytes)
                except Exception:
                    pass

        if danh_sach_the:
            try:
                pdf_bytes = tao_pdf_danh_sach(danh_sach_the, ten_don_vi)
                zip_file.writestr(f"Danh_Sach_Nhan_Su_{sanitize_folder_name(ten_don_vi)}.pdf", pdf_bytes)
            except Exception:
                pass

    zip_buffer.seek(0)
    return zip_buffer.getvalue()

def draw_card_image(card, g_cfg):
    STD_W = 2480
    w_cm = float(g_cfg.get("w_card_cm", 10.0))
    if w_cm <= 0: w_cm = 10.0
    h_cm = float(g_cfg.get("h_card_cm", 14.0))
    if h_cm <= 0: h_cm = 14.0

    aspect_ratio = h_cm / w_cm
    STD_H = int(STD_W * aspect_ratio)

    vip_keywords = ["HLV", "HUAN LUYEN VIEN", "TRONG TAI", "BTC", "TRUONG DOAN", "BAN TO CHUC", "THU KY", "VIP", "NHAN VIEN", "TRUYEN THONG", "Y TE", "GIAM SAT"]
    cv_goc = str(card.get("Chức vụ", "")).strip()
    if not cv_goc: cv_goc = "VĐV"
    is_vip = False
    chuc_vu_clean = remove_accents(cv_goc).upper()
    if any(kw in chuc_vu_clean for kw in vip_keywords) or cv_goc not in ["VĐV", "VDV"]:
        is_vip = True

    bg_choice = g_cfg.get("bg_option", "")
    base_img = Image.new("RGBA", (STD_W, STD_H), (255, 255, 255, 255))

    if not ("Chỉ in nội dung" in bg_choice or "Nền trắng" in bg_choice):
        phoi_path = "phoi_hlv.png" if is_vip else "phoi_vdv.png"
        if os.path.exists(phoi_path):
            try:
                img_temp = Image.open(phoi_path).convert("RGBA")
                base_img = ImageOps.fit(img_temp, (STD_W, STD_H), Image.Resampling.LANCZOS)
            except Exception:
                pass

    draw = ImageDraw.Draw(base_img)

    avatar = None
    avatar_bytes = get_card_image_bytes(card)
    if avatar_bytes:
        try:
            avatar = ImageOps.exif_transpose(Image.open(io.BytesIO(avatar_bytes)))
        except Exception:
            avatar = None

    if avatar:
        try:
            w_img = max(1, int(g_cfg.get("img_w", 586)))
            h_img = max(1, int(g_cfg.get("img_h", 800)))
            x_img = int(g_cfg.get("img_x", 116))
            y_img = int(g_cfg.get("img_y", 1380))

            avatar = avatar.convert("RGB")
            avatar = ImageOps.fit(avatar, (w_img, h_img), Image.Resampling.LANCZOS)
            base_img.paste(avatar, (x_img, y_img))
        except Exception:
            pass

    font_family = g_cfg.get("font_choice", "Arial")
    base_font = font_family.replace(" Bold", "")

    font_map = {
        "Arial": {"regular": "arial.ttf", "bold": "arialbd.ttf"},
        "Times New Roman": {"regular": "times.ttf", "bold": "timesbd.ttf"},
        "Tahoma": {"regular": "tahoma.ttf", "bold": "tahomabd.ttf"},
        "Calibri": {"regular": "calibri.ttf", "bold": "calibrib.ttf"}
    }

    max_safe_width = int(STD_W * 0.95)

    lines_text = [
        get_mapped_value(card, g_cfg["data_mapping"][0]),
        get_mapped_value(card, g_cfg["data_mapping"][1]),
        get_mapped_value(card, g_cfg["data_mapping"][2]),
        get_mapped_value(card, g_cfg["data_mapping"][3])
    ]

    for i, text_raw in enumerate(lines_text):
        if not text_raw:
            continue
        line_cfg = g_cfg["lines"][i]
        text_processed = text_raw.replace("HLV", "HUẤN LUYỆN VIÊN").replace("VĐV", "VẬN ĐỘNG VIÊN").replace("VDV", "VẬN ĐỘNG VIÊN")

        t_case = line_cfg.get("text_case", 0)
        if t_case == 0: text_processed = text_processed.upper()
        elif t_case == 2: text_processed = text_processed.title()
        elif t_case == 3: text_processed = text_processed.capitalize()

        hex_color = line_cfg["color"].lstrip('#')
        rgb_color = tuple(int(hex_color[j:j+2], 16) for j in (0, 2, 4))

        is_bold = line_cfg.get("is_bold", True)
        font_file = font_map.get(base_font, font_map["Arial"])["bold" if is_bold else "regular"]
        if not os.path.exists(font_file):
            font_file = "arialbd.ttf" if is_bold else "arial.ttf"

        current_size = int(line_cfg.get("initial_size", 100))
        if current_size <= 0:
            current_size = 100

        selected_font = None
        while current_size >= 20:
            try:
                selected_font = ImageFont.truetype(font_file, current_size)
            except Exception:
                try:
                    selected_font = ImageFont.truetype("arial.ttf", current_size)
                except Exception:
                    selected_font = ImageFont.load_default()
                    break

            bbox = draw.textbbox((0, 0), text_processed, font=selected_font)
            text_w = bbox[2] - bbox[0]
            if text_w <= max_safe_width or selected_font == ImageFont.load_default():
                break
            current_size -= 2

        bbox = draw.textbbox((0, 0), text_processed, font=selected_font)
        text_w = bbox[2] - bbox[0]
        draw_x = int(line_cfg.get("l_x", 1243)) - (text_w // 2)
        draw_y = int(line_cfg.get("l_y", 1800))

        draw.text((draw_x, draw_y), text_processed, fill=rgb_color, font=selected_font)

    return base_img.convert("RGB")

def export_reportlab_pdf(print_cards, g_cfg):
    pdf_buffer = io.BytesIO()
    w_cm = float(g_cfg.get("w_card_cm", 10.0))
    if w_cm <= 0: w_cm = 10.0
    h_cm = float(g_cfg.get("h_card_cm", 14.0))
    if h_cm <= 0: h_cm = 14.0

    w_pt = w_cm * cm
    h_pt = h_cm * cm

    if "1 thẻ" in g_cfg["layout_pdf"]:
        c = canvas.Canvas(pdf_buffer, pagesize=(w_pt, h_pt))
        for card in print_cards:
            pil_img = draw_card_image(card, g_cfg)
            img_byte_arr = io.BytesIO()
            pil_img.save(img_byte_arr, format='JPEG', quality=95)
            img_byte_arr.seek(0)
            rl_img = ImageReader(img_byte_arr)
            c.drawImage(rl_img, 0, 0, width=w_pt, height=h_pt, preserveAspectRatio=False)
            c.showPage()
        c.save()
    else:
        c = canvas.Canvas(pdf_buffer, pagesize=A4)
        page_w, page_h = A4
        block_w = 2 * w_pt
        block_h = 2 * h_pt
        start_x = (page_w - block_w) / 2.0
        start_y = (page_h - block_h) / 2.0

        chunks = [print_cards[i:i + 4] for i in range(0, len(print_cards), 4)]
        for chunk in chunks:
            for idx, card in enumerate(chunk):
                pil_img = draw_card_image(card, g_cfg)
                img_byte_arr = io.BytesIO()
                pil_img.save(img_byte_arr, format='JPEG', quality=95)
                img_byte_arr.seek(0)
                rl_img = ImageReader(img_byte_arr)

                row = idx // 2
                col = idx % 2
                draw_x = start_x + (col * w_pt)
                draw_y = start_y + ((1 - row) * h_pt)
                c.drawImage(rl_img, draw_x, draw_y, width=w_pt, height=h_pt, preserveAspectRatio=False)

            c.setStrokeColorRGB(0.8, 0.8, 0.8)
            c.setDash(2, 2)
            c.line(start_x + w_pt, start_y, start_x + w_pt, start_y + block_h)
            c.line(start_x, start_y + h_pt, start_x + block_w, start_y + h_pt)
            c.showPage()
        c.save()

    pdf_buffer.seek(0)
    return pdf_buffer.getvalue()

# ==============================================================
# KHỞI CHẠY CÀI ĐẶT & TỰ ĐỘNG DỌN TÀI KHOẢN HẾT HẠN GIẢI TỈNH / ADMIN PHỤ
# ==============================================================
settings_data = load_settings()
cleanup_expired_accounts(settings_data)

danh_sach_thuc_the_cai_dat = ["BTC"] + sorted([k for k in UNIT_NAMES.keys() if k != "BTC"])

tournaments_list = settings_data.get("tournaments", [])
active_tourneys = [t for t in tournaments_list if t.get("is_active")]
tourney_name = active_tourneys[0].get("name", "") if active_tourneys else ""
today_date = datetime.date.today()

def check_card_registration_open(user_scope_val, user_tourney_val):
    """Kiểm tra hạn nộp/tạo thẻ dựa trên ô Ngày kết thúc tạo thẻ (card_end_date)."""
    relevant = []
    if user_tourney_val:
        relevant = [t for t in active_tourneys if t.get("name") == user_tourney_val]
    if not relevant:
        if user_scope_val in ("TINH", "QGIA"):
            relevant = [t for t in active_tourneys if t.get("type") == user_scope_val]
        else:
            relevant = active_tourneys

    if not relevant:
        return False, "THÔNG BÁO: Hiện không có giải đấu phù hợp đang mở cổng tạo thẻ."

    msg = "THÔNG BÁO: Đã hết hạn tạo/nộp hồ sơ thẻ."
    for t in relevant:
        try:
            s_val = datetime.datetime.strptime(t.get('start_date', ''), "%Y-%m-%d").date()
            c_end_str = t.get('card_end_date') or t.get('end_date', '')
            c_end_val = datetime.datetime.strptime(c_end_str, "%Y-%m-%d").date()
            if s_val <= today_date <= c_end_val:
                return True, ""
            elif today_date < s_val:
                msg = f"THÔNG BÁO: Chưa đến thời gian tạo thẻ (Mở từ {t['start_date']})."
            else:
                msg = f"THÔNG BÁO: Đã quá hạn tạo thẻ của giải '{t.get('name')}' (Hạn chót: {c_end_str})."
        except Exception:
            return True, ""
    return False, msg

# ==============================================================
# HỆ THỐNG AUTO-SAVE MENU IN THẺ (TỰ PHỤC HỒI KHI CHUYỂN TAB / IN LẠI)
# ==============================================================
def get_current_graphics_config():
    return {
        "font_choice": st.session_state.cfg_font_choice,
        "img_x": st.session_state.cfg_img_x, "img_y": st.session_state.cfg_img_y,
        "img_w": st.session_state.cfg_img_w, "img_h": st.session_state.cfg_img_h,
        "w_card_cm": st.session_state.cfg_w_card_cm, "h_card_cm": st.session_state.cfg_h_card_cm,
        "layout_pdf": st.session_state.cfg_layout_pdf, "bg_option": st.session_state.cfg_bg_option,
        "data_mapping": [st.session_state.cfg_map1, st.session_state.cfg_map2, st.session_state.cfg_map3, st.session_state.cfg_map4],
        "lines": [
            {"color": st.session_state.cfg_c1, "initial_size": st.session_state.cfg_s1, "l_x": st.session_state.cfg_x1, "l_y": st.session_state.cfg_y1, "text_case": TEXT_CASE_OPTS.index(st.session_state.cfg_case1), "is_bold": st.session_state.cfg_b1},
            {"color": st.session_state.cfg_c2, "initial_size": st.session_state.cfg_s2, "l_x": st.session_state.cfg_x2, "l_y": st.session_state.cfg_y2, "text_case": TEXT_CASE_OPTS.index(st.session_state.cfg_case2), "is_bold": st.session_state.cfg_b2},
            {"color": st.session_state.cfg_c3, "initial_size": st.session_state.cfg_s3, "l_x": st.session_state.cfg_x3, "l_y": st.session_state.cfg_y3, "text_case": TEXT_CASE_OPTS.index(st.session_state.cfg_case3), "is_bold": st.session_state.cfg_b3},
            {"color": st.session_state.cfg_c4, "initial_size": st.session_state.cfg_s4, "l_x": st.session_state.cfg_x4, "l_y": st.session_state.cfg_y4, "text_case": TEXT_CASE_OPTS.index(st.session_state.cfg_case4), "is_bold": st.session_state.cfg_b4}
        ]
    }

def save_current_config():
    if any(k not in st.session_state for k in REQUIRED_CFG_KEYS):
        return
    cfg = get_current_graphics_config()
    if float(cfg.get("w_card_cm", 0)) <= 0 or float(cfg.get("h_card_cm", 0)) <= 0:
        return
    if int(cfg.get("img_w", 0)) <= 0 or int(cfg.get("img_h", 0)) <= 0:
        return
    save_graphics_config(cfg)

def init_session_config():
    """Luôn nạp lại đầy đủ các khóa cfg_* từ config_the.json nếu bất kỳ khóa nào bị Streamlit xóa khi chuyển trang/in lại."""
    needs_load = any(k not in st.session_state for k in REQUIRED_CFG_KEYS)
    if not needs_load:
        if float(st.session_state.get("cfg_w_card_cm", 0)) <= 0 or int(st.session_state.get("cfg_img_w", 0)) <= 0:
            needs_load = True

    if needs_load:
        g_cfg = load_graphics_config()

        font_list = ["Arial", "Arial Bold", "Times New Roman", "Times New Roman Bold", "Tahoma", "Tahoma Bold"]
        f_ch = g_cfg.get("font_choice", "Arial")
        st.session_state.cfg_font_choice = f_ch if f_ch in font_list else "Arial"

        st.session_state.cfg_img_x = int(g_cfg.get("img_x", 116))
        st.session_state.cfg_img_y = int(g_cfg.get("img_y", 1380))
        st.session_state.cfg_img_w = int(g_cfg.get("img_w", 586))
        st.session_state.cfg_img_h = int(g_cfg.get("img_h", 800))

        st.session_state.cfg_w_card_cm = float(g_cfg.get("w_card_cm", 10.0))
        st.session_state.cfg_h_card_cm = float(g_cfg.get("h_card_cm", 14.0))

        l_pdf = g_cfg.get("layout_pdf", "🔲 4 thẻ / 1 trang A4")
        st.session_state.cfg_layout_pdf = l_pdf if l_pdf in ["🔲 4 thẻ / 1 trang A4", "📄 1 thẻ / 1 trang"] else "🔲 4 thẻ / 1 trang A4"

        b_opt = g_cfg.get("bg_option", "🖼️ In đầy đủ")
        st.session_state.cfg_bg_option = b_opt if b_opt in ["🖼️ In đầy đủ", "⬜ Chỉ in nội dung"] else "🖼️ In đầy đủ"

        c_map = g_cfg.get("data_mapping", FIELD_OPTIONS[:4])
        st.session_state.cfg_map1 = c_map[0] if len(c_map) > 0 and c_map[0] in FIELD_OPTIONS else FIELD_OPTIONS[0]
        st.session_state.cfg_map2 = c_map[1] if len(c_map) > 1 and c_map[1] in FIELD_OPTIONS else FIELD_OPTIONS[1]
        st.session_state.cfg_map3 = c_map[2] if len(c_map) > 2 and c_map[2] in FIELD_OPTIONS else FIELD_OPTIONS[2]
        st.session_state.cfg_map4 = c_map[3] if len(c_map) > 3 and c_map[3] in FIELD_OPTIONS else FIELD_OPTIONS[3]

        for i in range(4):
            l_cfg = g_cfg["lines"][i] if i < len(g_cfg["lines"]) else {}
            st.session_state[f"cfg_c{i+1}"] = l_cfg.get("color", "#000000")
            st.session_state[f"cfg_s{i+1}"] = int(l_cfg.get("initial_size", 100))
            st.session_state[f"cfg_x{i+1}"] = int(l_cfg.get("l_x", 1243))
            st.session_state[f"cfg_y{i+1}"] = int(l_cfg.get("l_y", 1800 + i * 100))
            t_case_idx = l_cfg.get("text_case", 0)
            st.session_state[f"cfg_case{i+1}"] = TEXT_CASE_OPTS[t_case_idx] if 0 <= t_case_idx < len(TEXT_CASE_OPTS) else TEXT_CASE_OPTS[0]
            st.session_state[f"cfg_b{i+1}"] = l_cfg.get("is_bold", True)

        st.session_state.cfg_loaded = True

# KHỞI TRÌNH QUẢN LÝ COOKIE (24H LOGIN)
cookie_manager = None
if HAS_STX:
    cookie_manager = stx.CookieManager(key="auth_cm")

    if not st.session_state['cookie_fetched']:
        st.session_state['cookie_fetched'] = True
        time.sleep(0.3)
        st.rerun()

    if not st.session_state['logged_in']:
        auth_token = cookie_manager.get("tk_auth_24h")
        if auth_token and isinstance(auth_token, str):
            try:
                uname, hpwd = auth_token.split("||")
                users_db = load_users()
                if uname in users_db and users_db[uname]["password"] == hpwd:
                    u_info = users_db[uname]
                    st.session_state['logged_in'] = True
                    st.session_state['user_name'] = uname
                    st.session_state['user_role'] = u_info["role"]
                    st.session_state['user_unit'] = u_info.get("unit", "")
                    st.session_state['user_scope'] = u_info.get("scope", "TINH")
                    st.session_state['user_tourney'] = u_info.get("tournament_name", "")
                    st.session_state['can_print'] = u_info.get("can_print", False)
                    st.rerun()
            except Exception:
                pass

# XÁC MINH TÀI KHOẢN ĐANG ĐĂNG NHẬP CHƯA BỊ XÓA / HẾT HẠN
if st.session_state['logged_in']:
    cur_users_check = load_users()
    if st.session_state['user_name'] not in cur_users_check:
        if HAS_STX and cookie_manager is not None:
            cookie_manager.delete("tk_auth_24h")
        st.session_state.clear()
        st.rerun()

# ==========================================
# HỆ THỐNG ĐĂNG NHẬP CHÍNH
# ==========================================
if not st.session_state['logged_in']:
    st.markdown("<br><br>", unsafe_allow_html=True)
    st.markdown("<h2 style='text-align: center; color: #2980b9;'>🔐 HỆ THỐNG QUẢN LÝ THẺ TAEKWONDO</h2>", unsafe_allow_html=True)

    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        with st.form("login_form"):
            username_input = st.text_input("Tên đăng nhập")
            password_input = st.text_input("Mật khẩu", type="password")
            submit_login = st.form_submit_button("Đăng nhập Hệ Thống", type="primary", use_container_width=True)

            if submit_login:
                users_db = load_users()
                uname = username_input.strip()
                if uname in users_db and users_db[uname].get("password", "") == password_input:
                    u_info = users_db[uname]
                    st.session_state['logged_in'] = True
                    st.session_state['user_name'] = uname
                    st.session_state['user_role'] = u_info["role"]
                    st.session_state['user_unit'] = u_info.get("unit", "")
                    st.session_state['user_scope'] = u_info.get("scope", "TINH")
                    st.session_state['user_tourney'] = u_info.get("tournament_name", "")
                    st.session_state['can_print'] = u_info.get("can_print", False)

                    if HAS_STX and cookie_manager is not None:
                        expire_time = datetime.datetime.now() + datetime.timedelta(days=1)
                        cookie_manager.set("tk_auth_24h", f"{uname}||{password_input}", expires_at=expire_time)
                        time.sleep(0.3)

                    st.success("Đăng nhập thành công!")
                    st.rerun()
                else:
                    st.error("❌ Tên đăng nhập hoặc mật khẩu không chính xác (hoặc tài khoản đã hết hạn giải đấu)!")
else:
    st.sidebar.success("✅ Đăng nhập thành công!")
    st.sidebar.markdown(f"👤 **Tài khoản:** {st.session_state['user_name']}")
    st.sidebar.markdown("---")

    role = st.session_state['user_role']
    user_scope = st.session_state.get('user_scope', 'TINH')
    user_tourney = st.session_state.get('user_tourney', '')
    quyen_in = st.session_state['can_print']
    ma_don_vi_lam_viec = ""
    is_giai_tinh = (user_scope != "QGIA")

    is_registration_open, date_err_msg = check_card_registration_open(
        "ALL" if role == "ADMIN" else user_scope,
        "" if role == "ADMIN" else user_tourney
    )

    menu_options = ["1️⃣ Nộp Danh Sách Làm Thẻ", "2️⃣ In Thẻ"]
    if role == "ADMIN":
        menu_options.append("3️⃣ Cài đặt (Admin)")
    elif role == "ADMIN_PHU":
        menu_options.append("3️⃣ Quản lý Tài khoản HLV")
    menu_options.append("4️⃣ Đổi Mật Khẩu")

    menu_choice = st.sidebar.radio("📌 CHỨC NĂNG CHÍNH", menu_options)
    st.sidebar.markdown("---")

    all_cards_for_filter = load_submitted_cards()
    submitted_units_set = {str(c.get("Đơn_vị", "")).strip() for c in all_cards_for_filter if str(c.get("Đơn_vị", "")).strip()}
    submitted_units_upper = {u.upper() for u in submitted_units_set}

    all_users_for_filter = load_users()
    user_units_set = set()
    for _, u_info in all_users_for_filter.items():
        u_unit = str(u_info.get("unit", "")).strip()
        if u_unit and u_unit not in ("Tất cả", "TAT_CA_TINH", "TAT_CA_QGIA"):
            user_units_set.add(u_unit)

    national_codes_upper = {k.upper() for k in UNIT_NAMES.keys()}
    national_names_upper = {v.upper() for v in UNIT_NAMES.values()}

    # Danh sách CLB Giải Tỉnh (loại bỏ hoàn toàn đơn vị Quốc Gia)
    seen_clb = {}
    for clb in sorted(submitted_units_set.union(user_units_set)):
        key_u = clb.upper()
        if key_u in national_codes_upper or key_u in national_names_upper:
            continue
        if key_u not in seen_clb or clb in submitted_units_set:
            seen_clb[key_u] = clb
    provincial_clubs = sorted(
        seen_clb.values(),
        key=lambda x: (0 if x.upper() in submitted_units_upper else 1, x.lower())
    )

    # Danh sách Đơn vị Giải Quốc Gia (BTC + 63 Tỉnh/Thành/Ngành)
    extra_national_submitted = [
        u for u in submitted_units_set
        if u.upper() in national_names_upper and u.upper() not in national_codes_upper
    ]
    national_units = sorted(
        list(dict.fromkeys(["BTC"] + [k for k in UNIT_NAMES.keys() if k != "BTC"] + extra_national_submitted)),
        key=lambda x: (0 if x.upper() in submitted_units_upper else 1, 0 if x == "BTC" else 1, x)
    )

    printed_status = settings_data.get("printed_status", {})
    printed_units_upper = {str(u).strip().upper() for u in printed_status.get(tourney_name, [])}

    def format_dv_helper(dv, is_tinh_mode):
        if dv == "-- Chọn --":
            return dv
        dv_u = dv.upper()
        label_name = f"{dv} - {UNIT_NAMES[dv_u]}" if (not is_tinh_mode and dv_u in UNIT_NAMES and dv_u != "BTC") else dv
        if dv_u in printed_units_upper:
            return f"🟢 [Đã in] {label_name}"
        if dv_u in submitted_units_upper:
            return f"🔴 [Đã nộp] {label_name}"
        return f"⚪ [Trống] {label_name}"

    if role == "ADMIN":
        st.sidebar.info("👑 Quyền: ADMIN CHÍNH")
        cap_giai_chon = st.sidebar.radio(
            "🎯 Chọn cấp giải:",
            ["🏅 Giải Tỉnh (CLB)", "🇻🇳 Giải Quốc Gia (Đơn vị)"],
            key="admin_cap_giai"
        )
        is_giai_tinh = ("Tỉnh" in cap_giai_chon)

        if is_giai_tinh:
            if not provincial_clubs:
                st.sidebar.warning("⚠️ Chưa có CLB giải Tỉnh nào.")
            don_vi_chon = st.sidebar.selectbox(
                "📌 Chọn CLB (Giải Tỉnh):",
                ["-- Chọn --"] + provincial_clubs,
                format_func=lambda x: format_dv_helper(x, True),
                key="sb_dv_tinh"
            )
            custom_dv_admin = ""
            if menu_choice == "1️⃣ Nộp Danh Sách Làm Thẻ":
                custom_dv_admin = st.sidebar.text_input("✍️ Hoặc gõ tên CLB mới:", placeholder="Ví dụ: CLB Quận 1")
            if custom_dv_admin.strip():
                ma_don_vi_lam_viec = custom_dv_admin.strip()
            elif don_vi_chon != "-- Chọn --":
                ma_don_vi_lam_viec = don_vi_chon
        else:
            don_vi_chon = st.sidebar.selectbox(
                "📌 Chọn Đơn vị (Giải Quốc Gia):",
                ["-- Chọn --"] + national_units,
                format_func=lambda x: format_dv_helper(x, False),
                key="sb_dv_qgia"
            )
            if don_vi_chon != "-- Chọn --":
                ma_don_vi_lam_viec = don_vi_chon

    elif role == "ADMIN_PHU":
        is_giai_tinh = (user_scope == "TINH")
        st.sidebar.info(f"🛡️ Quyền: ADMIN PHỤ ({'Giải Tỉnh' if is_giai_tinh else 'Giải Quốc Gia'})")
        if user_tourney:
            st.sidebar.caption(f"🏆 Giải: {user_tourney}")

        if is_giai_tinh:
            don_vi_chon = st.sidebar.selectbox(
                "📌 Chọn CLB (Giải Tỉnh):",
                ["-- Chọn --"] + provincial_clubs,
                format_func=lambda x: format_dv_helper(x, True),
                key="sb_sub_tinh"
            )
            custom_dv_sub = ""
            if menu_choice == "1️⃣ Nộp Danh Sách Làm Thẻ":
                custom_dv_sub = st.sidebar.text_input("✍️ Hoặc gõ tên CLB mới:", placeholder="Ví dụ: CLB Quận 1")
            if custom_dv_sub.strip():
                ma_don_vi_lam_viec = custom_dv_sub.strip()
            elif don_vi_chon != "-- Chọn --":
                ma_don_vi_lam_viec = don_vi_chon
        else:
            don_vi_chon = st.sidebar.selectbox(
                "📌 Chọn Đơn vị (Giải Quốc Gia):",
                ["-- Chọn --"] + national_units,
                format_func=lambda x: format_dv_helper(x, False),
                key="sb_sub_qgia"
            )
            if don_vi_chon != "-- Chọn --":
                ma_don_vi_lam_viec = don_vi_chon

    elif role == "DON_VI":
        u_unit_val = st.session_state['user_unit']
        is_giai_tinh = (user_scope == "TINH")
        if u_unit_val == "TAT_CA_TINH" and is_giai_tinh:
            st.sidebar.info("🖨️ Tài khoản In thẻ Giải Tỉnh (CLB)")
            don_vi_chon = st.sidebar.selectbox(
                "📌 Chọn CLB Giải Tỉnh để xem/in:",
                ["-- Chọn --"] + provincial_clubs,
                format_func=lambda x: format_dv_helper(x, True),
                key="sb_printer_tinh"
            )
            if don_vi_chon != "-- Chọn --":
                ma_don_vi_lam_viec = don_vi_chon
        else:
            ma_don_vi_lam_viec = u_unit_val
            st.sidebar.info(f"🏢 Đơn vị ({'Giải Tỉnh' if is_giai_tinh else 'Quốc Gia'}): {get_full_unit_name(ma_don_vi_lam_viec)}")

    st.sidebar.markdown("---")
    if st.sidebar.button("🔄 LÀM MỚI TẢI LẠI DỮ LIỆU", type="primary", use_container_width=True):
        st.cache_data.clear()
        st.rerun()
    if st.sidebar.button("Đăng xuất", use_container_width=True):
        if HAS_STX and cookie_manager is not None:
            cookie_manager.delete("tk_auth_24h")
            time.sleep(0.2)
        st.session_state.clear()
        st.cache_data.clear()
        st.rerun()

    # HIỂN THỊ CẢNH BÁO NẾU LẦN ĐỒNG BỘ GITHUB GẦN NHẤT BỊ LỖI (KHÔNG BỊ ẨN SAU RERUN)
    if st.session_state.get("last_gh_error"):
        st.error(f"🚨 **CẢNH BÁO ĐỒNG BỘ GITHUB:** {st.session_state['last_gh_error']}")

    # ==========================================
    # MÀN HÌNH 1: NỘP DANH SÁCH LÀM THẺ
    # ==========================================
    if menu_choice == "1️⃣ Nộp Danh Sách Làm Thẻ":
        st.title("📑 Nộp Danh Sách Làm Thẻ")

        if not active_tourneys:
            st.error("🚨 Không có giải đấu nào đang mở! Vui lòng nhờ Admin kích hoạt ít nhất 1 Giải đấu.")
        else:
            banner_html = '<div style="background-color:#dff9fb; padding:15px; border-radius:8px; border-left: 5px solid #00a8ff; margin-bottom: 20px;">'
            banner_html += '<h4 style="margin:0; color:#273c75;">🏆 CÁC GIẢI ĐẤU ĐANG MỞ CỔNG ĐĂNG KÝ:</h4><ul style="margin:10px 0 0 0; padding-left: 20px; color:#353b48;">'
            for t in active_tourneys:
                t_type_str = 'Cấp Quốc Gia' if t.get('type') == 'QGIA' else 'Cấp Tỉnh/Thành'
                c_end_disp = t.get('card_end_date') or t.get('end_date', '')
                banner_html += f"<li><b>{t.get('name')}</b> (Bắt đầu: {t.get('start_date')} | Hạn tạo thẻ: <b>{c_end_disp}</b> | Kết thúc giải: {t.get('end_date')} | {t_type_str})</li>"
            banner_html += '</ul></div>'
            st.markdown(banner_html, unsafe_allow_html=True)

        if st.session_state['success_msg']:
            if "XÓA" not in st.session_state['success_msg']:
                st.balloons()
            st.success(st.session_state['success_msg'])
            st.session_state['success_msg'] = ""

        all_cards = load_submitted_cards()

        if st.session_state['edit_idx'] is not None:
            edit_i = st.session_state['edit_idx']
            if 0 <= edit_i < len(all_cards):
                if not is_registration_open and role not in ("ADMIN", "ADMIN_PHU"):
                    st.error(f"🚨 {date_err_msg}")
                    if st.button("🔙 Quay lại danh sách"):
                        st.session_state['edit_idx'] = None
                        st.rerun()
                else:
                    card_edit = all_cards[edit_i]
                    st.markdown("---")
                    st.markdown(f"<h3 style='color: #e67e22;'>✏️ Đang chỉnh sửa thẻ: {card_edit.get('Họ tên','')} - {card_edit.get('Mã','')}</h3>", unsafe_allow_html=True)

                    c_e1, c_e2, c_e3 = st.columns([2, 2, 2])
                    list_luatuoi = list(dict.fromkeys(["-- Chọn lứa tuổi --", "Không"] + settings_data.get("lua_tuoi", [])))
                    list_noidung = list(dict.fromkeys(["-- Chọn nội dung --", "Không"] + settings_data.get("noi_dung", [])))

                    with c_e1:
                        edit_ht = st.text_input("Họ và tên", value=card_edit.get("Họ tên", ""))
                        can_custom_role = (role in ("ADMIN", "ADMIN_PHU") or ma_don_vi_lam_viec.upper() == "BTC")
                        role_options = ALL_ROLES.copy()
                        if can_custom_role:
                            role_options.append("Khác (Nhập tay)")

                        current_cv = card_edit.get("Chức vụ", "VĐV")
                        if current_cv not in ALL_ROLES:
                            role_options.insert(0, current_cv)
                            idx_cv = 0
                        else:
                            idx_cv = role_options.index(current_cv)

                        edit_cv = st.selectbox("Chức vụ đoàn", role_options, index=idx_cv)
                        if edit_cv == "Khác (Nhập tay)" or (edit_cv not in ALL_ROLES and can_custom_role):
                            val = edit_cv if edit_cv != "Khác (Nhập tay)" else ""
                            edit_cv_final = st.text_input("✍️ Chức vụ thực tế in trên thẻ:", value=val)
                        else:
                            edit_cv_final = edit_cv

                        edit_dc = st.text_input("Cấp / Đẳng", value=card_edit.get("Đẳng cấp", ""))

                    with c_e2:
                        edit_ns = st.text_input("Năm sinh", value=card_edit.get("Năm sinh", ""))
                        edit_lt = st.selectbox("Lứa tuổi thi đấu", list_luatuoi, index=list_luatuoi.index(card_edit.get("Lứa tuổi", "Không")) if card_edit.get("Lứa tuổi", "Không") in list_luatuoi else 0)
                        edit_nd = st.selectbox("Nội dung thi đấu", list_noidung, index=list_noidung.index(card_edit.get("Nội dung", "Không")) if card_edit.get("Nội dung", "Không") in list_noidung else 0)
                    with c_e3:
                        new_file = st.file_uploader("Thay ảnh chân dung mới", type=['png', 'jpg', 'jpeg', 'webp'])
                        if new_file is not None:
                            st.image(new_file, width=130, caption="Ảnh mới vừa chọn")
                        else:
                            cur_img_bytes = get_card_image_bytes(card_edit)
                            if cur_img_bytes:
                                st.image(cur_img_bytes, width=130, caption="Ảnh hiện tại")

                    col_btn_save, col_btn_cancel = st.columns([1, 1])
                    with col_btn_save:
                        if st.button("💾 Lưu cập nhật", type="primary", use_container_width=True):
                            save_ok = True
                            jpeg_new = None
                            if new_file is not None:
                                jpeg_new = process_image_to_jpeg_bytes(new_file)
                                if not jpeg_new:
                                    save_ok = False
                                    st.error("❌ Không thể đọc ảnh mới. Vui lòng chọn ảnh JPG/PNG khác!")
                            if save_ok:
                                all_cards[edit_i]["Họ tên"] = edit_ht.strip()
                                all_cards[edit_i]["Chức vụ"] = edit_cv_final.strip() if edit_cv_final.strip() else "VĐV"
                                all_cards[edit_i]["Lứa tuổi"] = edit_lt
                                all_cards[edit_i]["Nội dung"] = edit_nd
                                all_cards[edit_i]["Đẳng cấp"] = edit_dc.strip()
                                all_cards[edit_i]["Năm sinh"] = edit_ns.strip()
                                all_cards[edit_i]["Thời_gian_nộp"] = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                                all_cards[edit_i] = save_person_assets(all_cards[edit_i], jpeg_bytes=jpeg_new)
                                ok_sync = save_submitted_cards_all(all_cards, f"Edit card {all_cards[edit_i].get('Mã', '')}")
                                msg_done = "✅ Cập nhật hồ sơ và đồng bộ GitHub thành công!" if ok_sync else "⚠️ Đã lưu cục bộ nhưng đồng bộ GitHub lỗi (xem cảnh báo đỏ)."
                                st.session_state.update({'edit_idx': None, 'success_msg': msg_done})
                                st.rerun()
                    with col_btn_cancel:
                        if st.button("🔙 Hủy", use_container_width=True):
                            st.session_state['edit_idx'] = None
                            st.rerun()

        if not ma_don_vi_lam_viec:
            st.warning("⚠️ Vui lòng chọn CLB / Đơn vị ở menu bên trái để nộp hồ sơ & xem danh sách.")
        elif st.session_state['edit_idx'] is None:
            st.markdown("### 📝 Nhập thông tin đăng ký làm thẻ mới")

            if not is_registration_open and role not in ("ADMIN", "ADMIN_PHU"):
                st.error(f"🚨 {date_err_msg}")
            else:
                if role in ("ADMIN", "ADMIN_PHU") and not is_registration_open:
                    st.warning(f"⚠️ {date_err_msg} (Tài khoản quản trị được ưu tiên tạo thẻ ngoài hạn!)")

                ver = st.session_state['form_reset_ver']
                with st.container():
                    c1, c2 = st.columns(2)
                    with c1:
                        input_ho_ten = st.text_input("Họ và Tên (*)", key=f"reg_ht_{ver}")
                        input_ma_hv = st.text_input("Mã Định Danh/Thẻ (*)", key=f"reg_ma_{ver}")

                        can_custom_role = (role in ("ADMIN", "ADMIN_PHU") or ma_don_vi_lam_viec.upper() == "BTC")
                        role_options = ALL_ROLES.copy()
                        if can_custom_role:
                            role_options.append("Khác (Nhập tay)")

                        cv_chon = st.selectbox("📌 Chức vụ", role_options, key=f"reg_cv_{ver}")
                        if cv_chon == "Khác (Nhập tay)":
                            cv_final = st.text_input("✍️ Nhập chức vụ khác (In trên thẻ):", key=f"reg_cv_custom_{ver}")
                        else:
                            cv_final = cv_chon

                        ns_chon = st.text_input("Năm sinh (VD: 2005)", key=f"reg_ns_{ver}")
                    with c2:
                        dc_chon = st.text_input("Cấp / Đẳng", key=f"reg_dc_{ver}")
                        lt_chon = st.selectbox("Lứa tuổi", ["-- Chọn lứa tuổi --"] + settings_data.get("lua_tuoi", []), key=f"reg_lt_{ver}")
                        nd_chon = st.selectbox("Nội dung tranh tài", ["-- Chọn nội dung --"] + settings_data.get("noi_dung", []), key=f"reg_nd_{ver}")
                        uploaded_file = st.file_uploader("Tải lên ảnh thẻ (*)", type=['png', 'jpg', 'jpeg', 'webp'], key=f"reg_img_{ver}")
                        if uploaded_file is not None:
                            st.image(uploaded_file, width=130, caption="Xem trước ảnh vừa chọn")

                    if st.button("💾 Ghi nhận hồ sơ", type="primary"):
                        if not input_ho_ten.strip() or not input_ma_hv.strip() or uploaded_file is None or not cv_final.strip():
                            st.error("⚠️ Vui lòng điền đầy đủ Họ Tên, Mã số, Chức vụ và tải lên Ảnh thẻ!")
                        else:
                            jpeg_bytes = process_image_to_jpeg_bytes(uploaded_file)
                            if not jpeg_bytes:
                                st.error("❌ Không thể đọc ảnh thẻ! Vui lòng chọn tệp JPG/PNG khác.")
                            else:
                                new_card = {
                                    "Người_nộp": st.session_state['user_name'],
                                    "Đơn_vị": ma_don_vi_lam_viec,
                                    "Đơn_vị_gốc": ma_don_vi_lam_viec,
                                    "Mã": input_ma_hv.strip(),
                                    "Chức vụ": cv_final.strip(),
                                    "Họ tên": input_ho_ten.strip(),
                                    "Năm sinh": ns_chon.strip(),
                                    "Nội dung": nd_chon,
                                    "Lứa tuổi": lt_chon,
                                    "Đẳng cấp": dc_chon.strip(),
                                    "Thời_gian_nộp": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                                }
                                new_card = save_person_assets(new_card, jpeg_bytes=jpeg_bytes)
                                ok_sync = save_submitted_card(new_card)
                                msg_done = "✅ Đã ghi nhận hồ sơ, lưu thư mục riêng & đồng bộ GitHub thành công!" if ok_sync else "⚠️ Đã lưu cục bộ nhưng đồng bộ GitHub lỗi (xem cảnh báo đỏ phía trên)."
                                st.session_state['form_reset_ver'] += 1
                                st.session_state.update({'success_msg': msg_done, 'clear_form': True})
                                st.rerun()

        if ma_don_vi_lam_viec and st.session_state['edit_idx'] is None:
            all_cards_updated = load_submitted_cards()
            display_indexed = []

            for orig_idx, c in enumerate(all_cards_updated):
                dv = str(c.get("Đơn_vị", "")).strip()
                is_my_unit = (ma_don_vi_lam_viec and ma_don_vi_lam_viec != "-- Chọn --" and dv.upper() == ma_don_vi_lam_viec.upper())
                is_btc_viewing_vips = (ma_don_vi_lam_viec.upper() == "BTC" and c.get("Chức vụ") in ["Trọng tài", "Ban tổ chức", "VIP", "Nhân viên", "Truyền thông"])

                if is_my_unit or is_btc_viewing_vips:
                    display_indexed.append((orig_idx, c))

            display_cards = [c for _, c in display_indexed]

            if display_indexed:
                st.markdown("<br><hr>", unsafe_allow_html=True)
                c_header, c_export, c_del = st.columns([2, 1, 1])
                with c_header:
                    st.subheader(f"🖼️ Danh sách thẻ ({len(display_indexed)} nhân sự)")

                with c_export:
                    try:
                        zip_data_export = tao_file_zip_xuat_du_lieu(display_cards, ma_don_vi_lam_viec)
                        st.download_button(
                            label="📥 TẢI HỒ SƠ THƯ MỤC & PDF (.ZIP)",
                            data=zip_data_export,
                            file_name=f"Ho_So_{sanitize_folder_name(ma_don_vi_lam_viec)}.zip",
                            mime="application/zip",
                            use_container_width=True
                        )
                    except Exception:
                        st.warning("Đang xử lý dữ liệu xuất file...")

                if role in ("ADMIN", "ADMIN_PHU") and ma_don_vi_lam_viec:
                    with c_del:
                        if st.button("🚨 XÓA TẤT CẢ", type="primary", use_container_width=True):
                            with st.spinner("Đang xóa vĩnh viễn và đồng bộ..."):
                                all_remaining = []
                                deleted_count = 0
                                for c in all_cards_updated:
                                    dv_xoa = str(c.get("Đơn_vị")).strip().upper()
                                    if dv_xoa == ma_don_vi_lam_viec.upper():
                                        remove_person_assets(c)
                                        deleted_count += 1
                                    else:
                                        all_remaining.append(c)
                                ok_sync = save_submitted_cards_all(all_remaining, f"Delete all cards of {ma_don_vi_lam_viec}")
                                msg_done = f"✅ Đã xóa vĩnh viễn {deleted_count} thẻ của {ma_don_vi_lam_viec} & đồng bộ GitHub!" if ok_sync else f"⚠️ Đã xóa cục bộ {deleted_count} thẻ (xem lỗi đồng bộ GitHub phía trên)."
                                st.session_state['success_msg'] = msg_done
                                st.rerun()

                ITEMS_PER_PAGE = 30
                total_pages = max(1, (len(display_indexed) - 1) // ITEMS_PER_PAGE + 1)

                if total_pages > 1:
                    st.markdown("---")
                    page_num = st.number_input(f"📄 Phân trang (1 - {total_pages})", min_value=1, max_value=total_pages, value=1)
                    start_idx = (page_num - 1) * ITEMS_PER_PAGE
                    end_idx = start_idx + ITEMS_PER_PAGE
                    paged_indexed = display_indexed[start_idx:end_idx]
                    st.info(f"Đang hiển thị hồ sơ từ {start_idx + 1} đến {min(end_idx, len(display_indexed))} (Tổng: {len(display_indexed)})")
                else:
                    paged_indexed = display_indexed

                standard_roles = ["VIP", "Ban tổ chức", "Trọng tài", "Truyền thông", "Nhân viên", "Trưởng đoàn", "HLV Trưởng", "HLV", "VĐV"]
                all_present_roles = []
                for _, c in paged_indexed:
                    r = c.get("Chức vụ", "VĐV")
                    if r not in all_present_roles:
                        all_present_roles.append(r)

                display_roles = [r for r in standard_roles if r in all_present_roles]
                display_roles.extend([r for r in all_present_roles if r not in standard_roles])

                for ten_cv in display_roles:
                    nhom = [(orig_idx, c) for orig_idx, c in paged_indexed if c.get("Chức vụ") == ten_cv]
                    if nhom:
                        st.markdown(f"#### 📌 Chức vụ: {ten_cv} ({len(nhom)})")
                        cols = st.columns(6)
                        for idx, (original_idx, card) in enumerate(nhom):
                            with cols[idx % 6]:
                                with st.container(border=True):
                                    img_bytes = get_card_image_bytes(card)
                                    if img_bytes:
                                        try:
                                            thumb = ImageOps.exif_transpose(Image.open(io.BytesIO(img_bytes))).convert("RGB")
                                            thumb = ImageOps.fit(thumb, (300, 380), Image.Resampling.LANCZOS)
                                            st.image(thumb, use_container_width=True)
                                        except Exception:
                                            st.warning("⚠️ Ảnh lỗi định dạng")
                                    else:
                                        st.warning("⚠️ Chưa có ảnh thẻ")

                                    info_html = f'<div class="card-title">{card.get("Họ tên", "")}</div>'
                                    info_html += f'<div class="card-text">🏢 {get_full_unit_name(card.get("Đơn_vị", ""))}</div>'
                                    info_html += f'<div class="card-text">🎂 NS: {card.get("Năm sinh", "")}</div>'
                                    if str(card.get('Đẳng cấp', '')).strip():
                                        info_html += f'<div class="card-text">🥋 Đẳng: {card.get("Đẳng cấp", "")}</div>'
                                    if card.get("Chức vụ") == "VĐV":
                                        info_html += f'<div class="card-text" style="color: #0984e3; font-weight: bold;">🥋 {card.get("Nội dung", "")}</div>'
                                        info_html += f'<div class="card-text" style="color: #e17055; font-weight: bold;">🏅 {card.get("Lứa tuổi", "")}</div>'
                                    info_html += f'<div class="card-footer">👤 Nộp bởi: {card.get("Người_nộp", "")}</div>'
                                    st.markdown(info_html, unsafe_allow_html=True)

                                c_a1, c_a2 = st.columns(2)
                                can_edit_del = is_registration_open or role in ("ADMIN", "ADMIN_PHU")
                                with c_a1:
                                    st.button("✏️ Sửa", key=f"e_{original_idx}", disabled=not can_edit_del, on_click=set_edit_mode, args=(original_idx,), use_container_width=True)
                                with c_a2:
                                    st.button("🗑️ Xóa", key=f"d_{original_idx}", disabled=not can_edit_del, on_click=delete_card, args=(original_idx,), use_container_width=True)

    # ==============================================================
    # 🖨️ MÀN HÌNH 2: IN THẺ (PHÂN QUYỀN TỈNH / QUỐC GIA & IN LẠI KHÔNG MẤT THÔNG TIN)
    # ==============================================================
    elif menu_choice == "2️⃣ In Thẻ":
        if not ma_don_vi_lam_viec:
            if is_giai_tinh:
                st.warning("⚠️ Vui lòng chọn CLB của Giải Tỉnh ở Menu bên trái để tải danh sách in thẻ!")
            else:
                st.warning("⚠️ Vui lòng chọn Đơn vị Giải Quốc Gia ở Menu bên trái để tải danh sách in thẻ!")
        elif role == "ADMIN" or quyen_in:
            if role != "ADMIN" and user_scope == "TINH" and is_national_unit_name(ma_don_vi_lam_viec):
                st.error("❌ Tài khoản Giải Tỉnh chỉ được phép xem và in thẻ của các CLB thuộc Giải Tỉnh!")
                st.stop()

            all_cards = load_submitted_cards()
            print_cards = []
            for c in all_cards:
                dv = str(c.get("Đơn_vị", "")).strip()
                is_my_unit = (dv.upper() == ma_don_vi_lam_viec.upper())
                is_btc_viewing_vips = (ma_don_vi_lam_viec.upper() == "BTC" and c.get("Chức vụ") in ["Trọng tài", "Ban tổ chức", "VIP", "Nhân viên", "Truyền thông"])
                if is_my_unit or is_btc_viewing_vips:
                    print_cards.append(c)

            if len(print_cards) == 0:
                st.warning(f"Đơn vị {ma_don_vi_lam_viec} hiện chưa có dữ liệu in thẻ.")
            else:
                da_in_roi = ma_don_vi_lam_viec.upper() in printed_units_upper
                if da_in_roi:
                    st.info(f"🟢 Đơn vị **{get_full_unit_name(ma_don_vi_lam_viec)}** ({len(print_cards)} thẻ) đã được đánh dấu **[Đã in]** — bạn vẫn có thể chỉnh sửa và bấm tải PDF để **in lại** bình thường.")
                else:
                    st.success(f"Tìm thấy {len(print_cards)} thẻ sẵn sàng ({get_full_unit_name(ma_don_vi_lam_viec)}). Bảng cấu hình tự động lưu bên dưới.")

                init_session_config()

                font_list = ["Arial", "Arial Bold", "Times New Roman", "Times New Roman Bold", "Tahoma", "Tahoma Bold"]
                st.selectbox("🔤 Chọn kiểu phông chữ:", font_list, key="cfg_font_choice", on_change=save_current_config)

                with st.expander("🔧 Bấm vào đây để KÉO ẢNH & ĐỔI MÀU/KIỂU CHỮ (Tự động lưu)", expanded=True):
                    tab_photo, tab_l12, tab_l34 = st.tabs(["📷 Ảnh chân dung", "🔤 Dòng 1 & Dòng 2", "🔤 Dòng 3 & Dòng 4"])

                    with tab_photo:
                        col_img1, col_img2 = st.columns(2)
                        col_img1.number_input("Vị trí ngang X (Ảnh)", key="cfg_img_x", on_change=save_current_config)
                        col_img2.number_input("Vị trí dọc Y (Ảnh)", key="cfg_img_y", on_change=save_current_config)
                        col_img1.number_input("Chiều rộng khung ảnh (img_w)", min_value=10, key="cfg_img_w", on_change=save_current_config)
                        col_img2.number_input("Chiều cao khung ảnh (img_h)", min_value=10, key="cfg_img_h", on_change=save_current_config)

                    with tab_l12:
                        st.markdown("🔹 **Cấu hình Dòng 1**")
                        col_c1, col_k1 = st.columns([1.5, 4])
                        with col_c1:
                            cc1, cb1 = st.columns(2)
                            cc1.color_picker("🎨 Màu:", key="cfg_c1", on_change=save_current_config)
                            with cb1:
                                st.write("")
                                st.checkbox("𝗕 In đậm", key="cfg_b1", on_change=save_current_config)
                        col_k1.radio("Kiểu chữ Dòng 1:", TEXT_CASE_OPTS, horizontal=True, key="cfg_case1", on_change=save_current_config)

                        cl1_1, cl1_2, cl1_3 = st.columns(3)
                        cl1_1.number_input("Cỡ chữ Dòng 1", min_value=10, key="cfg_s1", on_change=save_current_config)
                        cl1_2.number_input("Tâm X Dòng 1", key="cfg_x1", on_change=save_current_config)
                        cl1_3.number_input("Vị trí Y Dòng 1", key="cfg_y1", on_change=save_current_config)

                        st.markdown("<hr style='margin:5px 0px;'>", unsafe_allow_html=True)
                        st.markdown("🔹 **Cấu hình Dòng 2**")
                        col_c2, col_k2 = st.columns([1.5, 4])
                        with col_c2:
                            cc2, cb2 = st.columns(2)
                            cc2.color_picker("🎨 Màu:", key="cfg_c2", on_change=save_current_config)
                            with cb2:
                                st.write("")
                                st.checkbox("𝗕 In đậm", key="cfg_b2", on_change=save_current_config)
                        col_k2.radio("Kiểu chữ Dòng 2:", TEXT_CASE_OPTS, horizontal=True, key="cfg_case2", on_change=save_current_config)

                        cl2_1, cl2_2, cl2_3 = st.columns(3)
                        cl2_1.number_input("Cỡ chữ Dòng 2", min_value=10, key="cfg_s2", on_change=save_current_config)
                        cl2_2.number_input("Tâm X Dòng 2", key="cfg_x2", on_change=save_current_config)
                        cl2_3.number_input("Vị trí Y Dòng 2", key="cfg_y2", on_change=save_current_config)

                    with tab_l34:
                        st.markdown("🔹 **Cấu hình Dòng 3**")
                        col_c3, col_k3 = st.columns([1.5, 4])
                        with col_c3:
                            cc3, cb3 = st.columns(2)
                            cc3.color_picker("🎨 Màu:", key="cfg_c3", on_change=save_current_config)
                            with cb3:
                                st.write("")
                                st.checkbox("𝗕 In đậm", key="cfg_b3", on_change=save_current_config)
                        col_k3.radio("Kiểu chữ Dòng 3:", TEXT_CASE_OPTS, horizontal=True, key="cfg_case3", on_change=save_current_config)

                        cl3_1, cl3_2, cl3_3 = st.columns(3)
                        cl3_1.number_input("Cỡ chữ Dòng 3", min_value=10, key="cfg_s3", on_change=save_current_config)
                        cl3_2.number_input("Tâm X Dòng 3", key="cfg_x3", on_change=save_current_config)
                        cl3_3.number_input("Vị trí Y Dòng 3", key="cfg_y3", on_change=save_current_config)

                        st.markdown("<hr style='margin:5px 0px;'>", unsafe_allow_html=True)
                        st.markdown("🔹 **Cấu hình Dòng 4**")
                        col_c4, col_k4 = st.columns([1.5, 4])
                        with col_c4:
                            cc4, cb4 = st.columns(2)
                            cc4.color_picker("🎨 Màu:", key="cfg_c4", on_change=save_current_config)
                            with cb4:
                                st.write("")
                                st.checkbox("𝗕 In đậm", key="cfg_b4", on_change=save_current_config)
                        col_k4.radio("Kiểu chữ Dòng 4:", TEXT_CASE_OPTS, horizontal=True, key="cfg_case4", on_change=save_current_config)

                        cl4_1, cl4_2, cl4_3 = st.columns(3)
                        cl4_1.number_input("Cỡ chữ Dòng 4", min_value=10, key="cfg_s4", on_change=save_current_config)
                        cl4_2.number_input("Tâm X Dòng 4", key="cfg_x4", on_change=save_current_config)
                        cl4_3.number_input("Vị trí Y Dòng 4", key="cfg_y4", on_change=save_current_config)

                with st.container():
                    st.markdown("#### 📐 A. Kích thước & Bố cục PDF")
                    col_k1, col_k2, col_k3, col_k4 = st.columns(4)
                    col_k1.number_input("Rộng thẻ (cm):", min_value=1.0, step=0.10, key="cfg_w_card_cm", on_change=save_current_config)
                    col_k2.number_input("Cao thẻ (cm):", min_value=1.0, step=0.10, key="cfg_h_card_cm", on_change=save_current_config)
                    col_k3.radio("Dàn trang PDF:", ["🔲 4 thẻ / 1 trang A4", "📄 1 thẻ / 1 trang"], key="cfg_layout_pdf", on_change=save_current_config)
                    col_k4.radio("Nền phôi:", ["🖼️ In đầy đủ", "⬜ Chỉ in nội dung"], key="cfg_bg_option", on_change=save_current_config)

                st.markdown("#### 📋 B. Ghép Cột Dữ Liệu Tùy Biến:")
                col_m1, col_m2, col_m3, col_m4 = st.columns(4)
                col_m1.selectbox("Dòng 1 in:", FIELD_OPTIONS, key="cfg_map1", on_change=save_current_config)
                col_m2.selectbox("Dòng 2 in:", FIELD_OPTIONS, key="cfg_map2", on_change=save_current_config)
                col_m3.selectbox("Dòng 3 in:", FIELD_OPTIONS, key="cfg_map3", on_change=save_current_config)
                col_m4.selectbox("Dòng 4 in:", FIELD_OPTIONS, key="cfg_map4", on_change=save_current_config)

                graphics_config = get_current_graphics_config()

                layout_choice = graphics_config.get("layout_pdf", "🔲 4 thẻ / 1 trang A4")
                if "4 thẻ" in layout_choice:
                    chunk_size = 4
                    st.markdown("### 🖥️ Bản xem trước bố cục in (Lưới 4 Thẻ / Trang A4)")
                else:
                    chunk_size = 1
                    st.markdown("### 🖥️ Bản xem trước bố cục in (1 Thẻ / Trang đơn)")

                chunks = [print_cards[i:i + chunk_size] for i in range(0, len(print_cards), chunk_size)]
                for page_idx, chunk in enumerate(chunks, start=1):
                    st.caption(f"Trang {page_idx}")
                    if chunk_size == 4:
                        _, mid_col, _ = st.columns([1, 3, 1])
                        with mid_col:
                            with st.container(border=True):
                                grid_cols = st.columns(2)
                                for idx, card in enumerate(chunk):
                                    pil_card = draw_card_image(card, graphics_config)
                                    preview_img = pil_card.copy()
                                    preview_img.thumbnail((800, 1200), Image.Resampling.LANCZOS)
                                    with grid_cols[idx % 2]:
                                        st.image(preview_img, use_container_width=True)
                    else:
                        _, mid_col, _ = st.columns([2, 2, 2])
                        with mid_col:
                            with st.container(border=True):
                                pil_card = draw_card_image(chunk[0], graphics_config)
                                preview_img = pil_card.copy()
                                preview_img.thumbnail((800, 1200), Image.Resampling.LANCZOS)
                                st.image(preview_img, use_container_width=True)

                st.markdown("<br><hr>", unsafe_allow_html=True)
                with st.spinner("📦 Đang kết xuất ma trận ảnh thẻ và dàn trang PDF ReportLab..."):
                    try:
                        pdf_data_bytes = export_reportlab_pdf(print_cards, graphics_config)
                        st.download_button(
                            label=f"💾 TẢI XUỐNG FILE PDF IN ẤN HOÀN CHỈNH ({graphics_config['layout_pdf']})",
                            data=pdf_data_bytes,
                            file_name=f"file_in_the_{sanitize_folder_name(ma_don_vi_lam_viec)}.pdf",
                            mime="application/pdf",
                            use_container_width=True,
                            key=f"dl_pdf_{sanitize_folder_name(ma_don_vi_lam_viec)}",
                            on_click=mark_as_printed,
                            args=(tourney_name, ma_don_vi_lam_viec)
                        )
                    except Exception as err_pdf:
                        st.error(f"❌ Lỗi biên dịch ReportLab Layout: {err_pdf}")

                c_sync1, c_sync2 = st.columns(2)
                with c_sync1:
                    if st.button("☁️ Đồng bộ dấu [Đã in] lên GitHub", use_container_width=True):
                        ok_s = save_settings(load_settings(), sync_github=True)
                        if ok_s:
                            st.success("✅ Đã lưu danh sách các đơn vị [Đã in] lên GitHub!")
                        else:
                            st.error(f"❌ {st.session_state.get('last_gh_error', 'Đồng bộ thất bại')}")
                with c_sync2:
                    if da_in_roi and st.button("🔄 Gỡ dấu [Đã in] của đơn vị này", use_container_width=True):
                        unmark_as_printed(tourney_name, ma_don_vi_lam_viec)
                        st.rerun()

        else:
            st.error("❌ Bạn không được phân quyền truy cập chức năng in ấn.")

    # ==========================================
    # MÀN HÌNH 3A: QUẢN LÝ TÀI KHOẢN HLV (ADMIN PHỤ)
    # ==========================================
    elif menu_choice == "3️⃣ Quản lý Tài khoản HLV" and role == "ADMIN_PHU":
        st.title("👥 Quản lý Tài khoản HLV / Đơn vị (Admin phụ)")
        st.info(f"🛡️ Phạm vi quản lý: **{'Giải Tỉnh (CLB)' if user_scope == 'TINH' else 'Giải Quốc Gia'}** | Giải đấu: **{user_tourney or 'Đang hoạt động'}**")
        st.markdown("---")

        users_db = load_users()
        cur_t_info = next((t for t in tournaments_list if t.get("name") == user_tourney), None)
        default_exp = cur_t_info.get("end_date", "") if cur_t_info else users_db.get(st.session_state['user_name'], {}).get("expires_at", "")

        with st.form("sub_admin_create_hlv"):
            st.markdown("**➕ Tạo tài khoản mới cho HLV / Đơn vị**")
            c1, c2, c3 = st.columns(3)
            with c1: new_u = st.text_input("Tên đăng nhập (Viết liền, không dấu)")
            with c2: new_p = st.text_input("Mật khẩu")
            with c3:
                if user_scope == "TINH":
                    new_dv = st.text_input("Tên CLB Giải Tỉnh (VD: CLB Thanh Niên)")
                else:
                    new_dv = st.selectbox("Chọn Đơn vị Quốc Gia", ["-- Chọn --"] + danh_sach_thuc_the_cai_dat)
            c_print_sub = st.checkbox("🖨️ Cho phép tài khoản này In thẻ (trong phạm vi giải)", value=False)
            if user_scope == "TINH":
                is_all_tinh_printer = st.checkbox("📋 Cấp quyền xem & in toàn bộ CLB của Giải Tỉnh", value=False)
            else:
                is_all_tinh_printer = False

            if st.form_submit_button("Tạo Tài Khoản HLV", type="primary"):
                new_u = new_u.strip()
                final_dv = "TAT_CA_TINH" if is_all_tinh_printer else new_dv.strip()
                if not new_u or not new_p:
                    st.warning("⚠️ Vui lòng nhập đủ tên đăng nhập và mật khẩu!")
                elif not final_dv or final_dv == "-- Chọn --":
                    st.warning("⚠️ Vui lòng nhập tên CLB hoặc chọn Đơn vị!")
                elif new_u in users_db:
                    st.error(f"❌ Tài khoản '{new_u}' đã tồn tại!")
                else:
                    users_db[new_u] = {
                        "password": new_p,
                        "role": "DON_VI",
                        "unit": final_dv,
                        "scope": user_scope,
                        "tournament_name": user_tourney if user_scope == "TINH" else "",
                        "expires_at": default_exp if user_scope == "TINH" else "",
                        "can_print": True if is_all_tinh_printer else c_print_sub
                    }
                    save_users(users_db)
                    st.success(f"✅ Đã tạo tài khoản '{new_u}' thành công!")
                    st.rerun()

        st.markdown("**📋 Danh sách tài khoản HLV thuộc phạm vi của bạn:**")
        for u, info in list(users_db.items()):
            if info.get("role") != "DON_VI" or info.get("scope") != user_scope:
                continue
            c1, c2, c3, c4, c5 = st.columns([1.5, 1.5, 2.5, 2, 1])
            c1.write(f"👤 **{u}**")
            c2.write(f"🔑 `{info.get('password', '')}`")
            c3.write(f"🏢 {get_full_unit_name(info.get('unit', ''))}")
            exp_txt = info.get('expires_at', '') or "Giữ vĩnh viễn"
            c4.write(f"⏳ Hạn: {exp_txt} | In: {'Có' if info.get('can_print') else 'Không'}")
            if c5.button("🗑️ Xóa", key=f"sub_del_{u}"):
                del users_db[u]
                save_users(users_db)
                st.rerun()

    # ==========================================
    # MÀN HÌNH 3B: CÀI ĐẶT HỆ THỐNG (ADMIN CHÍNH)
    # ==========================================
    elif menu_choice == "3️⃣ Cài đặt (Admin)" and role == "ADMIN":
        st.title("⚙️ Cài đặt Hệ thống (Admin Chính)")

        # KIỂM TRA QUYỀN GHI THẬT LÊN GITHUB (CHỐNG BÁO XANH GIẢ)
        if st.session_state.get("gh_test_result") is None:
            st.session_state["gh_test_result"] = test_github_connection()

        gh_ok, gh_msg = st.session_state["gh_test_result"]
        if gh_ok:
            st.success(f"🟢 **Đồng bộ vĩnh viễn GitHub: ĐANG HOẠT ĐỘNG** — {gh_msg}")
        else:
            st.error(f"🔴 **Đồng bộ GitHub CHƯA HOẠT ĐỘNG:** {gh_msg}")

        c_gh1, c_gh2 = st.columns(2)
        with c_gh1:
            if st.button("🔍 Kiểm tra lại kết nối GitHub", use_container_width=True):
                st.session_state["gh_test_result"] = test_github_connection()
                st.rerun()
        with c_gh2:
            if st.button("☁️ Đẩy toàn bộ dữ liệu hiện tại lên GitHub ngay", type="primary", use_container_width=True):
                with st.spinner("Đang đồng bộ toàn bộ dữ liệu lên GitHub..."):
                    sync_results = force_sync_all_data_to_github()
                    all_ok = all(r[1] for r in sync_results)
                    if all_ok:
                        st.success("✅ Đã đẩy thành công toàn bộ 4 tệp dữ liệu lên GitHub! Giờ sửa code sẽ không bị mất.")
                    else:
                        for p, ok_item, err_item in sync_results:
                            if ok_item:
                                st.success(f"✅ `{p}`: Thành công")
                            else:
                                st.error(f"❌ `{p}`: {err_item}")

        st.markdown("---")
        st.subheader("1. Quản lý Danh sách Giải đấu (Có Ngày kết thúc tạo thẻ)")
        st.info("Tài khoản Giải Tỉnh và Admin phụ sẽ tự động bị xóa sau **Ngày kết thúc giải đấu**. Tài khoản Giải Quốc Gia luôn được giữ nguyên.")

        cur_set = load_settings()
        tournaments = cur_set.get("tournaments", [])
        edit_t_idx = st.session_state.get('edit_tourney_idx')

        if edit_t_idx is not None and 0 <= edit_t_idx < len(tournaments):
            t_edit = tournaments[edit_t_idx]
            form_title = f"✏️ Đang sửa giải: {t_edit['name']}"
            def_name = t_edit['name']
            def_start = datetime.datetime.strptime(t_edit['start_date'], "%Y-%m-%d").date() if t_edit.get('start_date') else datetime.date.today()
            c_end_raw = t_edit.get('card_end_date') or t_edit.get('end_date', '')
            def_card_end = datetime.datetime.strptime(c_end_raw, "%Y-%m-%d").date() if c_end_raw else datetime.date.today()
            def_end = datetime.datetime.strptime(t_edit['end_date'], "%Y-%m-%d").date() if t_edit.get('end_date') else datetime.date.today()
            def_type = 0 if t_edit['type'] == "QGIA" else 1
            form_key = f"form_tourney_edit_{edit_t_idx}"
        else:
            form_title = "➕ Thêm giải đấu mới"
            def_name = ""
            def_start = datetime.date.today()
            def_card_end = datetime.date.today()
            def_end = datetime.date.today()
            def_type = 0
            form_key = "form_tourney_new"

        with st.form(form_key, clear_on_submit=True):
            st.markdown(f"**{form_title}**")
            c_t1, c_t2, c_t3, c_t4, c_t5 = st.columns([1.3, 1.4, 1.4, 2.2, 1.5])
            with c_t1: new_t_start = st.date_input("1. Ngày bắt đầu", value=def_start)
            with c_t2: new_t_card_end = st.date_input("2. Ngày kết thúc tạo thẻ", value=def_card_end)
            with c_t3: new_t_end = st.date_input("3. Ngày kết thúc giải", value=def_end)
            with c_t4: new_t_name = st.text_input("4. Tên giải đấu", value=def_name)
            with c_t5: new_t_type = st.radio("5. Loại giải", ["QGIA (Quốc Gia)", "TINH (Cấp Tỉnh)"], index=def_type)

            btn_label = "💾 Lưu Cập Nhật Giải" if edit_t_idx is not None else "➕ Lưu Giải Đấu Mới"
            if st.form_submit_button(btn_label, type="primary", use_container_width=True):
                if new_t_name.strip() == "":
                    st.warning("⚠️ Vui lòng nhập Tên giải đấu!")
                else:
                    new_t = {
                        "name": new_t_name.strip(),
                        "start_date": str(new_t_start),
                        "card_end_date": str(new_t_card_end),
                        "end_date": str(new_t_end),
                        "type": "QGIA" if "QGIA" in new_t_type else "TINH",
                        "is_active": False
                    }
                    if edit_t_idx is not None:
                        new_t["is_active"] = tournaments[edit_t_idx].get("is_active", False)
                        tournaments[edit_t_idx] = new_t
                        st.session_state['edit_tourney_idx'] = None
                        st.success("✅ Cập nhật giải đấu thành công!")
                    else:
                        if len(tournaments) == 0:
                            new_t["is_active"] = True
                        tournaments.append(new_t)
                        st.success("✅ Thêm giải đấu mới thành công!")

                    cur_set["tournaments"] = tournaments
                    save_settings(cur_set)
                    st.rerun()

        if edit_t_idx is not None:
            if st.button("❌ Hủy chỉnh sửa"):
                st.session_state['edit_tourney_idx'] = None
                st.rerun()

        st.markdown("#### 📌 Danh sách các giải đấu:")
        if not tournaments:
            st.warning("⚠️ Chưa có giải đấu nào được thiết lập.")
        else:
            for i, t in enumerate(tournaments):
                is_act = t.get('is_active', False)
                bg_color = "#e8f8f5" if is_act else "#f9f9f9"
                border_color = "#1abc9c" if is_act else "#ddd"
                c_end_disp = t.get('card_end_date') or t.get('end_date', '')

                st.markdown(f"""
                <div style="background-color: {bg_color}; border: 1px solid {border_color}; padding: 15px; border-radius: 8px; margin-bottom: 10px;">
                    <h4 style="margin: 0; color: #2c3e50;">{'⭐ (ĐANG HOẠT ĐỘNG) - ' if is_act else ''}{t['name']}</h4>
                    <p style="margin: 5px 0 0 0; font-size: 14px; color: #7f8c8d;">
                        🗓️ Mở: <b>{t['start_date']}</b> | 🪪 Hạn tạo thẻ: <b>{c_end_disp}</b> | 🏁 Kết thúc giải: <b>{t['end_date']}</b> | 🎯 {'Quốc Gia' if t['type']=='QGIA' else 'Cấp Tỉnh'}
                    </p>
                </div>
                """, unsafe_allow_html=True)

                c_btn1, c_btn2, c_btn3, _ = st.columns([2, 2, 2, 6])
                with c_btn1:
                    if not is_act:
                        if st.button("✅ Bật Kích hoạt", key=f"act_{i}", use_container_width=True):
                            tournaments[i]['is_active'] = True
                            cur_set["tournaments"] = tournaments
                            save_settings(cur_set)
                            st.rerun()
                    else:
                        if st.button("⏸️ Tắt Kích hoạt", key=f"deact_{i}", use_container_width=True):
                            tournaments[i]['is_active'] = False
                            cur_set["tournaments"] = tournaments
                            save_settings(cur_set)
                            st.rerun()
                with c_btn2:
                    if st.button("✏️ Sửa", key=f"edit_{i}", use_container_width=True):
                        st.session_state['edit_tourney_idx'] = i
                        st.rerun()
                with c_btn3:
                    if st.button("🗑️ Xóa", key=f"del_{i}", use_container_width=True):
                        tournaments.pop(i)
                        cur_set["tournaments"] = tournaments
                        save_settings(cur_set)
                        st.rerun()
                st.markdown("<div style='margin-bottom: 15px;'></div>", unsafe_allow_html=True)

        st.markdown("---")
        st.subheader("2. Quản lý Tài Khoản (HLV/Đơn vị, In thẻ Tỉnh & Admin phụ)")
        users_db = load_users()
        t_names_tinh = [t["name"] for t in tournaments if t.get("type") == "TINH"]
        t_names_all = [t["name"] for t in tournaments]

        with st.form("create_user_form"):
            st.markdown("**➕ Tạo tài khoản mới**")
            r1_c1, r1_c2, r1_c3 = st.columns(3)
            with r1_c1:
                acc_type = st.selectbox(
                    "Loại tài khoản",
                    [
                        "HLV / Đơn vị - Giải Tỉnh (Tự xóa khi hết giải)",
                        "In thẻ toàn bộ Giải Tỉnh (Chỉ xem & in Giải Tỉnh)",
                        "HLV / Đơn vị - Giải Quốc Gia (Giữ nguyên vĩnh viễn)",
                        "Admin phụ - Giải Tỉnh (Tạo thẻ + Tạo TK HLV, tự xóa)",
                        "Admin phụ - Giải Quốc Gia (Tạo thẻ + Tạo TK HLV, tự xóa)"
                    ]
                )
            with r1_c2:
                new_u = st.text_input("Tên đăng nhập (Viết liền, không dấu)")
            with r1_c3:
                new_p = st.text_input("Mật khẩu")

            r2_c1, r2_c2, r2_c3 = st.columns(3)
            with r2_c1:
                new_dv_chon = st.selectbox("Chọn Đơn vị Quốc Gia (nếu cấp Quốc Gia)", ["-- Chọn --"] + danh_sach_thuc_the_cai_dat)
            with r2_c2:
                new_dv_custom = st.text_input("Tên CLB Giải Tỉnh (nếu cấp Tỉnh)")
            with r2_c3:
                tourney_opts = ["-- Chọn giải đấu gắn hạn xóa --"] + (t_names_all if t_names_all else [])
                linked_t = st.selectbox("Gắn giải đấu (để tự xóa khi hết giải)", tourney_opts)

            c_print = st.checkbox("🖨️ Cho phép tài khoản này tự In thẻ", value=False)

            if st.form_submit_button("➕ Tạo Tài Khoản", type="primary"):
                new_u = new_u.strip()
                if not new_u or not new_p:
                    st.warning("⚠️ Vui lòng nhập đủ tên đăng nhập và mật khẩu!")
                elif new_u in users_db:
                    st.error(f"❌ Tài khoản '{new_u}' đã tồn tại!")
                else:
                    matched_t = next((t for t in tournaments if t.get("name") == linked_t), None)
                    exp_date_str = matched_t.get("end_date", "") if matched_t else ""

                    if "Admin phụ" in acc_type:
                        sc = "TINH" if "Giải Tỉnh" in acc_type else "QGIA"
                        if not exp_date_str:
                            st.error("❌ Vui lòng chọn Giải đấu để thiết lập ngày tự động xóa cho Admin phụ!")
                        else:
                            users_db[new_u] = {
                                "password": new_p,
                                "role": "ADMIN_PHU",
                                "unit": "TAT_CA_TINH" if sc == "TINH" else "TAT_CA_QGIA",
                                "scope": sc,
                                "tournament_name": linked_t,
                                "expires_at": exp_date_str,
                                "can_print": c_print
                            }
                            save_users(users_db)
                            st.success(f"✅ Đã tạo Admin phụ '{new_u}' (tự xóa sau {exp_date_str})!")
                            st.rerun()
                    elif "In thẻ toàn bộ Giải Tỉnh" in acc_type:
                        if not exp_date_str and t_names_tinh:
                            t_auto = next((t for t in tournaments if t.get("name") == t_names_tinh[0]), None)
                            if t_auto:
                                linked_t = t_auto["name"]
                                exp_date_str = t_auto.get("end_date", "")
                        users_db[new_u] = {
                            "password": new_p,
                            "role": "DON_VI",
                            "unit": "TAT_CA_TINH",
                            "scope": "TINH",
                            "tournament_name": linked_t if linked_t != "-- Chọn giải đấu gắn hạn xóa --" else "",
                            "expires_at": exp_date_str,
                            "can_print": True
                        }
                        save_users(users_db)
                        st.success(f"✅ Đã tạo tài khoản In thẻ Giải Tỉnh '{new_u}'!")
                        st.rerun()
                    elif "Giải Tỉnh" in acc_type:
                        if not new_dv_custom.strip():
                            st.warning("⚠️ Vui lòng nhập Tên CLB Giải Tỉnh!")
                        else:
                            if not exp_date_str and t_names_tinh:
                                t_auto = next((t for t in tournaments if t.get("name") == t_names_tinh[0]), None)
                                if t_auto:
                                    linked_t = t_auto["name"]
                                    exp_date_str = t_auto.get("end_date", "")
                            users_db[new_u] = {
                                "password": new_p,
                                "role": "DON_VI",
                                "unit": new_dv_custom.strip(),
                                "scope": "TINH",
                                "tournament_name": linked_t if linked_t != "-- Chọn giải đấu gắn hạn xóa --" else "",
                                "expires_at": exp_date_str,
                                "can_print": c_print
                            }
                            save_users(users_db)
                            st.success(f"✅ Đã tạo tài khoản CLB '{new_u}' (tự xóa sau: {exp_date_str or 'chưa gắn giải'})!")
                            st.rerun()
                    else:
                        if new_dv_chon == "-- Chọn --":
                            st.warning("⚠️ Vui lòng chọn Đơn vị Quốc Gia!")
                        else:
                            users_db[new_u] = {
                                "password": new_p,
                                "role": "DON_VI",
                                "unit": new_dv_chon,
                                "scope": "QGIA",
                                "tournament_name": "",
                                "expires_at": "",
                                "can_print": c_print
                            }
                            save_users(users_db)
                            st.success(f"✅ Đã tạo tài khoản Quốc Gia '{new_u}' (giữ nguyên vĩnh viễn)!")
                            st.rerun()

        st.markdown("**📋 Danh sách tài khoản hiện tại:**")
        for u, info in list(users_db.items()):
            if u == "admin":
                continue
            c1, c2, c3, c4, c5, c6 = st.columns([1.4, 1.3, 2, 1.5, 1.8, 1])
            c1.write(f"👤 **{u}**")
            pwd_display = info.get('password', '')
            if len(pwd_display) == 64:
                pwd_display = "(Mã hóa cũ)"
            c2.write(f"🔑 `{pwd_display}`")
            c3.write(f"🏢 {get_full_unit_name(info.get('unit', ''))}")
            role_lbl = "🛡️ Admin phụ" if info.get("role") == "ADMIN_PHU" else f"🎯 {info.get('scope', 'TINH')}"
            c4.write(role_lbl)
            exp_lbl = info.get("expires_at") or ("Vĩnh viễn" if info.get("scope") == "QGIA" else "Chưa đặt")
            c5.write(f"⏳ {exp_lbl} | 🖨️ {'Có' if info.get('can_print') else 'Không'}")
            if c6.button("🗑️ Xóa", key=f"del_user_{u}"):
                del users_db[u]
                save_users(users_db)
                st.rerun()

        st.markdown("---")
        st.subheader("3. Cài đặt Lưu thư mục Ảnh & Thông tin về Google Drive")
        with st.form("form_drive_gas"):
            gas_val = st.text_input(
                "🔗 Link Google Apps Script Web App (Đang dùng link mặc định gắn sẵn):",
                value=get_drive_gas_url(),
                placeholder="https://script.google.com/macros/s/.../exec"
            )
            st.caption(f"📁 Khi chạy trên máy tính Windows, phần mềm tự lưu trực tiếp vào: `{AVATARS_DIR}`")
            if st.form_submit_button("💾 Lưu kết nối Google Drive", type="primary"):
                cur_set["drive_gas_url"] = gas_val.strip() or DEFAULT_DRIVE_GAS_URL
                save_settings(cur_set)
                st.success("✅ Đã lưu đường dẫn kết nối Google Drive!")
                st.rerun()

        st.markdown("---")
        st.subheader("4. Cài đặt Danh mục Lứa tuổi / Nội dung")
        with st.form("form_danhmuc"):
            cd1, cd2 = st.columns(2)
            with cd1: k_lt = st.text_area("Lứa tuổi", value="\n".join(settings_data.get("lua_tuoi", [])), height=150)
            with cd2: k_nd = st.text_area("Nội dung", value="\n".join(settings_data.get("noi_dung", [])), height=150)
            if st.form_submit_button("💾 Lưu Danh Mục Giải Đấu", type="primary"):
                cur = load_settings()
                cur["lua_tuoi"] = [x.strip() for x in k_lt.split('\n') if x.strip()]
                cur["noi_dung"] = [x.strip() for x in k_nd.split('\n') if x.strip()]
                save_settings(cur)
                st.success("✅ Đã cập nhật danh mục thi đấu mới thành công!")
                st.rerun()

        st.markdown("---")
        st.subheader("5. Tải lên Phôi thẻ (Đồng bộ In ấn)")
        c_p1, c_p2 = st.columns(2)
        with c_p1:
            st.markdown("##### 🖼️ Mẫu phôi VIP (Trọng tài, BTC, HLV, Truyền thông...)")
            phoi_hlv_file = st.file_uploader("Thả file vào đây (Tự động lưu)", type=['png', 'jpg', 'jpeg'], key="up_hlv")
            if phoi_hlv_file is not None:
                try:
                    img_hlv = Image.open(phoi_hlv_file)
                    img_hlv.save("phoi_hlv.png", format="PNG")
                    with open("phoi_hlv.png", "rb") as f_p:
                        github_sync_file("phoi_hlv.png", f_p.read(), "Update phoi_hlv.png")
                except Exception as e:
                    st.error(f"Lỗi: {e}")
            if os.path.exists("phoi_hlv.png"):
                st.image("phoi_hlv.png", caption="Phôi VIP hiện tại đang sử dụng", use_container_width=True)

        with c_p2:
            st.markdown("##### 🖼️ Mẫu phôi Vận Động Viên (Thường)")
            phoi_vdv_file = st.file_uploader("Thả file vào đây (Tự động lưu)", type=['png', 'jpg', 'jpeg'], key="up_vdv")
            if phoi_vdv_file is not None:
                try:
                    img_vdv = Image.open(phoi_vdv_file)
                    img_vdv.save("phoi_vdv.png", format="PNG")
                    with open("phoi_vdv.png", "rb") as f_p:
                        github_sync_file("phoi_vdv.png", f_p.read(), "Update phoi_vdv.png")
                except Exception as e:
                    st.error(f"Lỗi: {e}")
            if os.path.exists("phoi_vdv.png"):
                st.image("phoi_vdv.png", caption="Phôi VĐV hiện tại đang sử dụng", use_container_width=True)

    # ==========================================
    # MÀN HÌNH 4: ĐỔI MẬT KHẨU
    # ==========================================
    elif menu_choice == "4️⃣ Đổi Mật Khẩu":
        st.title("🔑 Đổi Mật Khẩu")
        st.markdown("---")

        with st.form("change_pwd_form"):
            old_pwd = st.text_input("Mật khẩu cũ", type="password")
            new_pwd = st.text_input("Mật khẩu mới", type="password")
            confirm_pwd = st.text_input("Xác nhận mật khẩu mới", type="password")

            if st.form_submit_button("💾 Lưu Mật Khẩu Đổi Mới", type="primary"):
                users_db = load_users()
                uname = st.session_state['user_name']
                stored_pwd = users_db[uname]["password"]

                if stored_pwd != old_pwd:
                    st.error("❌ Mật khẩu cũ không chính xác!")
                elif new_pwd != confirm_pwd:
                    st.error("❌ Mật khẩu mới không khớp với xác nhận!")
                elif len(new_pwd) < 6:
                    st.error("❌ Mật khẩu phải có ít nhất 6 ký tự!")
                else:
                    users_db[uname]["password"] = new_pwd
                    save_users(users_db)
                    st.success("✅ Đổi mật khẩu thành công!")
