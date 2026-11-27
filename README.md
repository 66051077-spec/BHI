# SPLIT & RENAME

สคริปต์สำหรับรวมไฟล์ PDF ที่สแกนจากตารางกรมธรรม์ แล้วตั้งชื่อไฟล์ตามชื่อผู้เอาประกันภัยให้อัตโนมัติ

1. รวมไฟล์ PDF ในโฟลเดอร์ **ทีละ 2 ไฟล์** (0001+0002, 0003+0004, ...)
2. OCR หน้าแรกของแต่ละชุด หาบรรทัด **"ชื่อผู้เอาประกันภัย"**
3. ตั้งชื่อไฟล์ใหม่ตามชื่อที่อ่านได้

รองรับทั้ง **Windows** และ **macOS** และไม่แก้ไขไฟล์ต้นฉบับ

---

## 1. สิ่งที่ต้องติดตั้ง

| โปรแกรม | ใช้ทำอะไร |
|---|---|
| Python 3.9 ขึ้นไป | ใช้รันสคริปต์ |
| Tesseract OCR + ภาษาไทย | ใช้อ่านตัวอักษรจากภาพ |
| Poppler | ใช้แปลง PDF เป็นภาพ |
| Python packages | `pypdf`, `pdf2image`, `pytesseract`, `Pillow` — **สคริปต์ติดตั้งให้เองตอนรันครั้งแรก** |

---

## 2. ติดตั้งบน Windows

เปิด **Command Prompt (cmd)** แล้วรันทีละคำสั่ง ไม่ต้องใช้สิทธิ์ admin

```bat
winget install -e --id Python.Python.3.12 --scope user
winget install -e --id UB-Mannheim.TesseractOCR
winget install -e --id oschwartz10612.Poppler
```

> ติดตั้งเสร็จแล้ว **ให้ปิดแล้วเปิด cmd / VS Code ใหม่** เพื่อให้ PATH อัปเดต

**ภาษาไทยของ Tesseract:** โฟลเดอร์ `tessdata/` ในโปรเจกต์นี้มี `tha.traineddata` อยู่แล้ว สคริปต์จะใช้ไฟล์นี้อัตโนมัติ จึงไม่ต้องลงภาษาไทยเพิ่ม

สร้าง venv (Python packages จะถูกติดตั้งให้อัตโนมัติตอนรันสคริปต์ครั้งแรก)

```bat
cd /d "C:\path\to\SPLIT&RENAME"
python -m venv .venv
```

> ถ้ามีโฟลเดอร์ `.venv` อยู่แล้ว ไม่ต้องสร้างใหม่ (ถ้าสร้างซ้ำจะขึ้น `Permission denied`)

> ต้องใส่ `/d` เมื่อ `cd` ข้ามไดรฟ์ (เช่น จาก `C:` ไป `D:`) ส่วนชื่อโฟลเดอร์ที่มีเครื่องหมาย `&` ต้องอยู่ในเครื่องหมายคำพูดเสมอ

---

## 3. ติดตั้งบน macOS

ต้องมี [Homebrew](https://brew.sh) ก่อน จากนั้นเปิด **Terminal** แล้วรัน

```bash
brew install python tesseract tesseract-lang poppler
```

`tesseract-lang` คือชุดภาษาเพิ่มเติมที่มีภาษาไทยรวมอยู่ด้วย

สร้าง venv โดย `cd` เข้าโฟลเดอร์โปรเจกต์ก่อน แล้วรัน (Python packages จะถูกติดตั้งให้อัตโนมัติตอนรันสคริปต์ครั้งแรก)

```bash
python3 -m venv .venv
```

> บน Mac ต้องใช้ venv แบบข้างบน เพราะ Python ของ Homebrew จะไม่ยอมให้ `pip install` ลงระบบโดยตรง (ขึ้น error `externally-managed-environment`)

---

## 4. ตรวจสอบว่าติดตั้งครบ

ใช้คำสั่งเดียวกันได้ทั้ง cmd และ Terminal บน Mac

```bash
tesseract --version
tesseract --list-langs
pdftoppm -v
```

- `tesseract --version` ต้องขึ้นเวอร์ชัน 5.x
- `tesseract --list-langs` บน Mac ต้องมี `tha` ส่วนบน Windows ไม่มีก็ได้ เพราะสคริปต์ใช้ `tessdata/` ในโปรเจกต์
- `pdftoppm -v` ต้องขึ้นเวอร์ชันของ Poppler

> บน Windows ถ้าขึ้นว่าไม่รู้จักคำสั่ง `tesseract` ไม่เป็นไร ตัวติดตั้งของ Tesseract ไม่ได้เพิ่มเข้า PATH แต่สคริปต์หาเจอเองที่ `C:\Program Files\Tesseract-OCR`

ถ้าสคริปต์หาโปรแกรมไม่เจอ จะแจ้งข้อความเป็นภาษาไทยและหยุดทำงานตั้งแต่เริ่ม ดูวิธีแก้ได้ที่หัวข้อ [แก้ปัญหา](#7-แก้ปัญหา)

---

## 5. วิธีรัน

ส่ง path ของโฟลเดอร์ที่เก็บ PDF ที่สแกนไว้ ส่งได้หลายโฟลเดอร์พร้อมกัน

**Windows (cmd)**
```bat
.venv\Scripts\python.exe split_rename.py "C:\Users\xxx\Downloads\24082026145457"
```

ถ้าไม่อยากพิมพ์ `.venv\Scripts\python.exe` ทุกครั้ง ให้ activate venv ก่อน แล้วใช้ `python` ได้เลย

| ระบบ | คำสั่ง activate |
|---|---|
| Windows (cmd) | `.venv\Scripts\activate.bat` |
| macOS | `source .venv/bin/activate` |

**macOS**
```bash
.venv/bin/python split_rename.py "/Users/xxx/Desktop/24082026145457"
```

**หลายโฟลเดอร์**
```bash
.venv/bin/python split_rename.py "โฟลเดอร์1" "โฟลเดอร์2" "โฟลเดอร์3"
```

อีกวิธีคือใส่ path ไว้ในตัวแปร `INPUT_DIRS` ที่ด้านบนของ `split_rename.py` แล้วรันโดยไม่ต้องส่ง argument

```python
INPUT_DIRS = [
    r"C:\Users\xxx\Downloads\24082026145457",   # Windows ให้ใส่ r ข้างหน้า
    "/Users/xxx/Desktop/24082026145457",         # macOS
]
```

---

## 6. ผลลัพธ์

ผลลัพธ์จะถูกสร้างในโฟลเดอร์เดียวกับ `split_rename.py` เสมอ ไม่ว่าจะรันจากโฟลเดอร์ไหน

```
output1/   ← ผลของโฟลเดอร์ที่ 1
output2/   ← ผลของโฟลเดอร์ที่ 2
...
```

- **อ่านชื่อได้:** ตั้งชื่อตามที่อ่านได้ เช่น `แพทย์หญิง พรพิมล เรียนถาวร.pdf` ถ้าชื่อซ้ำจะเติม `_1`, `_2` ต่อท้าย
- **อ่านชื่อไม่ได้:** ตั้งชื่อเป็น `NOT_FOUND_merged_003.pdf` ให้เปิดดูแล้วเปลี่ยนชื่อเอง ท้ายการรันจะสรุปรายชื่อไฟล์ที่อ่านไม่ได้ไว้ให้

> **ควรตรวจชื่อไฟล์ทุกครั้ง** เพราะ OCR อาจอ่านตัวอักษรไทยผิดได้ โดยเฉพาะเมื่อสแกนไม่ชัด

### กติกาที่ควรรู้

- ไฟล์จะถูกเรียงตามตัวเลขในชื่อ (`scan2` มาก่อน `scan10`) แล้วจับคู่ทีละ 2 ไฟล์ **จึงต้องสแกนเรียงลำดับให้ถูก**
- ถ้าจำนวนไฟล์เป็นเลขคี่ สคริปต์จะแจ้งเตือน และชุดสุดท้ายจะมีไฟล์เดียว
- อ่านได้ทั้ง `.pdf` และ `.PDF` และข้ามไฟล์ `._xxx.pdf` ที่ macOS สร้างเองอัตโนมัติ

---

## 7. แก้ปัญหา

| ข้อความ / อาการ | วิธีแก้ |
|---|---|
| `ไม่พบ Tesseract` | ติดตั้ง Tesseract ตามขั้นตอนข้างบน หรือตั้งตัวแปร `TESSERACT_CMD` ให้ชี้ไปที่ `tesseract.exe` |
| `ไม่พบ Poppler (pdftoppm)` | ติดตั้ง Poppler หรือตั้งตัวแปร `POPPLER_PATH` ให้ชี้ไปที่โฟลเดอร์ `...\Library\bin` |
| `Tesseract ไม่มีภาษา 'tha'` | Windows: ตรวจว่ามีไฟล์ `tessdata/tha.traineddata` ในโปรเจกต์ / macOS: `brew install tesseract-lang` |
| ติดตั้งแล้วแต่ยังหาไม่เจอ | ปิดแล้วเปิด Terminal / VS Code ใหม่ |
| ได้ `NOT_FOUND_` เกือบทุกไฟล์ | เปิดดูข้อความ `=== OCR TEXT ===` ที่พิมพ์ออกมาตอนรัน ถ้าในนั้นไม่มีบรรทัดชื่อ แปลว่าตำแหน่งชื่อในฟอร์มไม่ได้อยู่ช่วง 15–32% จากขอบบน ให้ปรับค่าในฟังก์ชัน `extract_name_from_pdf` |

ตัวอย่างการตั้งตัวแปรเอง

```bat
:: Windows (cmd) — ห้ามมีช่องว่างรอบ = และไม่ต้องใส่เครื่องหมายคำพูด
set TESSERACT_CMD=C:\Program Files\Tesseract-OCR\tesseract.exe
set POPPLER_PATH=C:\poppler\Library\bin
```

การตั้งค่าแบบนี้ (รวมถึง `export` ของ Mac ด้านล่าง) มีผลแค่ในหน้าต่างที่เปิดอยู่ ถ้าอยากให้จำค่าถาวรบน Windows ให้ใช้ `setx` แล้วเปิด cmd หน้าต่างใหม่

```bat
setx POPPLER_PATH "C:\poppler\Library\bin"
```

```bash
# macOS
export TESSERACT_CMD=/opt/homebrew/bin/tesseract
export POPPLER_PATH=/opt/homebrew/bin
```

---

## 8. ปรับค่าตั้งต้น

ค่าเหล่านี้อยู่ด้านบนของ `split_rename.py`

| ตัวแปร | ค่าเริ่มต้น | ความหมาย |
|---|---|---|
| `INPUT_DIRS` | `[]` | โฟลเดอร์ input (ใช้เมื่อไม่ได้ส่ง path ทาง command line) |
| `FILES_PER_GROUP` | `2` | จำนวนไฟล์ที่รวมเป็น 1 ชุด |
| `OCR_DPI` | `400` | ความละเอียดของภาพที่ใช้ OCR ยิ่งสูงยิ่งแม่นแต่ช้าลง |
| `OCR_LANG` | `"tha"` | ภาษาที่ใช้ OCR |
