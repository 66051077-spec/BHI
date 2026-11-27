"""
SPLIT & RENAME
- รวมไฟล์ PDF ทีละ 2 ไฟล์
- OCR หา "ชื่อผู้เอาประกันภัย" จากหน้าแรก แล้วตั้งเป็นชื่อไฟล์
รองรับทั้ง macOS และ Windows

วิธีใช้:
    python split_rename.py                       # ใช้โฟลเดอร์ใน INPUT_DIRS ด้านล่าง
    python split_rename.py "D:\\scan\\batch1" ...  # หรือส่ง path ทาง command line
"""

import os
import re
import sys
import shutil
import platform
import unicodedata
import subprocess
import importlib.util
from pathlib import Path


# ====== ติดตั้ง package ที่ขาดให้อัตโนมัติ (ไม่ต้องใช้ requirements.txt) ======
REQUIRED_PACKAGES = {
    # ชื่อตอน import : ชื่อตอน pip install
    "pypdf": "pypdf>=4.0",
    "pdf2image": "pdf2image>=1.16",
    "pytesseract": "pytesseract>=0.3.10",
    "PIL": "Pillow",
}


def ensure_packages():
    missing = [pip_name for mod, pip_name in REQUIRED_PACKAGES.items()
               if importlib.util.find_spec(mod) is None]
    if not missing:
        return
    print(f"กำลังติดตั้ง package ที่ขาด: {', '.join(missing)} ...")
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", *missing])
    except subprocess.CalledProcessError:
        sys.exit("ติดตั้ง package ไม่สำเร็จ — ลองรันเอง: "
                 f'"{sys.executable}" -m pip install {" ".join(missing)}')
    importlib.invalidate_caches()


ensure_packages()

from pypdf import PdfWriter, PdfReader
from pdf2image import convert_from_path
import pytesseract

# ====== ตั้งค่า ======
# ใส่ path ได้ทั้งแบบ Mac ("/Users/xxx/Desktop/scan") และ Windows (r"C:\Users\xxx\Desktop\scan")
INPUT_DIRS = [
    # "/Users/sittinon/Desktop/10082026115729",
]

# โฟลเดอร์ผลลัพธ์ จะถูกสร้างในที่เดียวกับไฟล์โค้ดนี้ (ไม่ขึ้นกับว่ารันจากโฟลเดอร์ไหน)
BASE_DIR = Path(__file__).resolve().parent
OUTPUT_BASE = BASE_DIR / "output"
TEMP_BASE = BASE_DIR / "_merged_temp"

FILES_PER_GROUP = 2
OCR_DPI = 400
OCR_LANG = "tha"

# ถ้าหาโปรแกรมไม่เจอเอง ให้ใส่ path ตรงนี้ (หรือตั้ง env TESSERACT_CMD / POPPLER_PATH)
TESSERACT_CMD = os.environ.get("TESSERACT_CMD")   # เช่น r"C:\Program Files\Tesseract-OCR\tesseract.exe"
POPPLER_PATH = os.environ.get("POPPLER_PATH")     # เช่น r"C:\poppler\Library\bin"


# ====== ตั้งค่าตามระบบปฏิบัติการ ======
def _setup_console():
    # กันกรณี console ของ Windows พิมพ์ภาษาไทยแล้ว error
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


def _find_tesseract():
    if TESSERACT_CMD:
        return TESSERACT_CMD
    found = shutil.which("tesseract")
    if found:
        return found
    candidates = []
    if platform.system() == "Windows":
        for env in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA"):
            base = os.environ.get(env)
            if base:
                candidates.append(Path(base) / "Tesseract-OCR" / "tesseract.exe")
                candidates.append(Path(base) / "Programs" / "Tesseract-OCR" / "tesseract.exe")
    else:
        # Homebrew (Apple Silicon / Intel) — ถ้ารันจาก IDE บางทีไม่มีใน PATH
        candidates += [Path("/opt/homebrew/bin/tesseract"), Path("/usr/local/bin/tesseract")]
    for c in candidates:
        if c.is_file():
            return str(c)
    return None


def _find_poppler():
    if POPPLER_PATH:
        return POPPLER_PATH
    if shutil.which("pdftoppm"):
        return None  # อยู่ใน PATH แล้ว ไม่ต้องระบุ
    if platform.system() == "Windows":
        # ติดตั้งผ่าน winget แต่ terminal ยังไม่ได้รีสตาร์ท PATH เลยยังไม่อัปเดต
        winget_pkgs = Path(os.environ.get("LOCALAPPDATA", ""), "Microsoft", "WinGet", "Packages")
        for exe in sorted(winget_pkgs.glob("*Poppler*/*/Library/bin/pdftoppm.exe"), reverse=True):
            return str(exe.parent)
        for d in (Path("C:/poppler/Library/bin"), Path("C:/Program Files/poppler/Library/bin")):
            if (d / "pdftoppm.exe").is_file():
                return str(d)
    else:
        for d in ("/opt/homebrew/bin", "/usr/local/bin"):
            if Path(d, "pdftoppm").is_file():
                return d
    return None


def setup_tools():
    tess = _find_tesseract()
    if not tess:
        sys.exit("ไม่พบ Tesseract — ติดตั้งก่อน หรือกำหนด TESSERACT_CMD")
    pytesseract.pytesseract.tesseract_cmd = tess

    # ถ้ามีโฟลเดอร์ tessdata ข้างไฟล์โค้ด (มี tha.traineddata) ให้ใช้อันนั้น
    # — ใช้ได้กรณีไม่มีสิทธิ์ admin ลงภาษาไทยในโฟลเดอร์ของ Tesseract
    local_tessdata = BASE_DIR / "tessdata"
    if (local_tessdata / f"{OCR_LANG}.traineddata").is_file() and "TESSDATA_PREFIX" not in os.environ:
        os.environ["TESSDATA_PREFIX"] = str(local_tessdata)

    try:
        langs = pytesseract.get_languages(config="")
    except Exception as e:
        sys.exit(f"เรียก Tesseract ไม่ได้: {e}")
    if OCR_LANG not in langs:
        sys.exit(f"Tesseract ไม่มีภาษา '{OCR_LANG}' (มีแค่ {langs}) — ติดตั้ง tha.traineddata ก่อน")

    poppler = _find_poppler()
    if poppler is None and not shutil.which("pdftoppm"):
        sys.exit("ไม่พบ Poppler (pdftoppm) — ติดตั้งก่อน หรือกำหนด POPPLER_PATH")
    return poppler


# ====== ส่วนทำงาน ======
def natural_key(name):
    """เรียง scan2 ก่อน scan10 (sorted ธรรมดาจะได้ scan10 ก่อน)"""
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", name)]


def list_pdfs(input_dir):
    files = [
        p for p in Path(input_dir).iterdir()
        if p.is_file()
        and p.suffix.lower() == ".pdf"        # รองรับ .PDF ด้วย
        and not p.name.startswith(".")        # ข้าม ._xxx.pdf ที่ macOS สร้าง
    ]
    return sorted(files, key=lambda p: natural_key(p.name))


def merge_pdfs(input_dir, temp_dir):
    """รวมไฟล์ PDF ทีละ FILES_PER_GROUP ไฟล์ -> เก็บไว้ใน temp_dir"""
    temp_dir.mkdir(parents=True, exist_ok=True)
    files = list_pdfs(input_dir)

    if not files:
        print("ไม่พบไฟล์ PDF ในโฟลเดอร์นี้")
        return []
    if len(files) % FILES_PER_GROUP:
        print(f"คำเตือน: มี {len(files)} ไฟล์ (ไม่ลงตัวกับ {FILES_PER_GROUP}) ชุดสุดท้ายจะไม่ครบ")

    merged_paths = []
    for i in range(0, len(files), FILES_PER_GROUP):
        group = files[i:i + FILES_PER_GROUP]
        writer = PdfWriter()
        for f in group:
            for page in PdfReader(f).pages:
                writer.add_page(page)

        out = temp_dir / f"merged_{i // FILES_PER_GROUP + 1:03d}.pdf"
        with open(out, "wb") as fh:
            writer.write(fh)

        print(f"{out.name} <- {[f.name for f in group]}")
        merged_paths.append(out)

    print("รวมไฟล์เสร็จแล้ว!")
    return merged_paths


LABEL_PATTERN = re.compile(r"[ชซ]ื่อผู้เอาประกันภัย\s*:?\s*(.+)")
TITLE_PATTERN = re.compile(r"(นายแพทย์|แพทย์หญิง|นางสาว|นาง|นาย)(?!หน้า)\s*([ก-๙]+)\s+([ก-๙]+)")
BAD_WORDS = ("บริษัท", "ทะเบียน", "ประกันภัยรายนี้")


def _find_name(text):
    m = LABEL_PATTERN.search(text)
    if m:
        name = m.group(1).splitlines()[0].strip()
        if name:
            return name
    for m in TITLE_PATTERN.finditer(text):
        full = f"{m.group(1)} {m.group(2)} {m.group(3)}"
        if not any(bad in full for bad in BAD_WORDS):
            return full
    return None


def extract_name_from_pdf(pdf_path, poppler_path):
    try:
        images = convert_from_path(
            str(pdf_path), dpi=OCR_DPI, first_page=1, last_page=1,
            poppler_path=poppler_path,
        )
    except Exception as e:
        print(f"แปลง PDF เป็นภาพไม่ได้ ({pdf_path.name}): {e}")
        return None

    img = images[0].convert("L")
    w, h = img.size
    # preserve_interword_spaces=1: ถ้าไม่ใส่ Tesseract 5 จะเว้นวรรคทุกตัวอักษรไทย (น า ย ...) ทำให้ regex ไม่เจอ
    config = "--psm 6 --oem 1 -c preserve_interword_spaces=1"

    # 1) OCR เฉพาะโซนบรรทัด "ชื่อผู้เอาประกันภัย" (15%-32% จากขอบบน)
    cropped = img.crop((0, int(h * 0.15), w, int(h * 0.32)))
    text = pytesseract.image_to_string(cropped, lang=OCR_LANG, config=config)
    print("=== OCR TEXT (cropped name zone) ===")
    print(text)
    print("================")
    name = _find_name(text)
    if name:
        return name

    # 2) fallback: OCR เต็มหน้า (ใช้ทั้ง label และคำนำหน้า)
    full_text = pytesseract.image_to_string(img, lang=OCR_LANG, config=config)
    return _find_name(full_text)


WINDOWS_RESERVED = {"CON", "PRN", "AUX", "NUL",
                    *(f"COM{i}" for i in range(1, 10)),
                    *(f"LPT{i}" for i in range(1, 10))}


def clean_filename(name, max_len=150):
    # NFC: macOS เก็บชื่อไฟล์แบบ NFD ทำให้สระ/วรรณยุกต์ไทยเพี้ยนเมื่อย้ายไป Windows
    name = unicodedata.normalize("NFC", name)
    name = re.sub(r'[\\/:*?"<>|\x00-\x1f]', "", name)  # ตัวอักษรต้องห้ามของ Windows/Mac
    name = re.sub(r"\s+", " ", name).strip(" .")         # Windows ไม่ยอมให้ลงท้ายด้วย . หรือช่องว่าง
    name = name[:max_len].strip(" .")
    if not name or name.upper() in WINDOWS_RESERVED:
        return None
    return name


def unique_path(folder, stem, suffix=".pdf"):
    path = folder / f"{stem}{suffix}"
    count = 1
    while path.exists():
        path = folder / f"{stem}_{count}{suffix}"
        count += 1
    return path


def rename_pdfs(file_paths, output_dir, poppler_path):
    """ตั้งชื่อไฟล์ตามชื่อที่ OCR ได้ -> ย้ายไป output_dir
    ไฟล์ที่หาชื่อไม่เจอ จะย้ายไปด้วยโดยขึ้นต้นว่า NOT_FOUND_ ให้ตรวจเอง"""
    output_dir.mkdir(parents=True, exist_ok=True)
    not_found = []

    for old_path in file_paths:
        name = extract_name_from_pdf(old_path, poppler_path)
        clean = clean_filename(name) if name else None

        if clean:
            new_path = unique_path(output_dir, clean)
            print(f"เปลี่ยนชื่อ: {old_path.name} -> {new_path.name}")
        else:
            new_path = unique_path(output_dir, f"NOT_FOUND_{old_path.stem}")
            not_found.append(new_path.name)
            print(f"หาไม่เจอชื่อ: {old_path.name} -> {new_path.name}")

        # shutil.move ใช้ได้แม้ข้ามไดรฟ์ (os.rename บน Windows ย้ายข้ามไดรฟ์ไม่ได้)
        shutil.move(str(old_path), str(new_path))

    if not_found:
        print(f"\nหาชื่อไม่เจอ {len(not_found)} ไฟล์: {not_found}")


def main():
    _setup_console()
    poppler_path = setup_tools()

    input_dirs = sys.argv[1:] or INPUT_DIRS
    if not input_dirs:
        sys.exit("ยังไม่ได้ระบุโฟลเดอร์ — ใส่ใน INPUT_DIRS หรือส่งเป็น argument")

    for idx, input_dir in enumerate(input_dirs, start=1):
        input_dir = Path(input_dir).expanduser()
        print(f"\n===== กำลังประมวลผลโฟลเดอร์ที่ {idx}: {input_dir} =====")
        if not input_dir.is_dir():
            print("ไม่พบโฟลเดอร์นี้ ข้าม")
            continue

        temp_dir = TEMP_BASE / f"temp{idx}"
        output_dir = Path(f"{OUTPUT_BASE}{idx}")  # output1, output2, ...

        merged = merge_pdfs(input_dir, temp_dir)
        rename_pdfs(merged, output_dir, poppler_path)
        shutil.rmtree(temp_dir, ignore_errors=True)

    shutil.rmtree(TEMP_BASE, ignore_errors=True)
    print("\nเสร็จสิ้นทั้งหมด!")


if __name__ == "__main__":
    main()
