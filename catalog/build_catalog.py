"""Build docs/04_test_catalog_and_traceability.xlsx from catalog_data.py.

Sheet 1 "Test Catalog": ID, Objective, Steps, Expected, Actual, Status (Actual and Status stay empty for the tester).
Sheet 2 "Traceability": requirements (rows) vs test IDs (columns), with formulas counting coverage.
Run:  python catalog/build_catalog.py
"""
from pathlib import Path

from openpyxl import Workbook
from openpyxl.comments import Comment
from openpyxl.formatting.rule import CellIsRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

from catalog_data import REQUIREMENTS, TESTS

OUT = Path(__file__).resolve().parents[1] / "docs" / "04_test_catalog_and_traceability.xlsx"
FONT = "Arial"
thin = Side(style="thin", color="BFBFBF")
BORDER = Border(left=thin, right=thin, top=thin, bottom=thin)
HEAD_FILL = PatternFill("solid", fgColor="1F3864")
INPUT_FILL = PatternFill("solid", fgColor="FFFF99")   # yellow = cells the tester fills in
HEAD_FONT = Font(name=FONT, bold=True, color="FFFFFF", size=10)
BODY = Font(name=FONT, size=10)
WRAP = Alignment(wrap_text=True, vertical="top")

wb = Workbook()

# ---------------------------------------------------------------- Test Catalog
ws = wb.active
ws.title = "Test Catalog"
headers = ["ID", "Objective", "Steps", "Expected", "Actual", "Status"]
ws.append(headers)
for tid, objective, steps, expected, _reqs in TESTS:
    ws.append([tid, objective, steps, expected, None, None])

last = ws.max_row
for col in range(1, 7):
    c = ws.cell(row=1, column=col)
    c.font, c.fill, c.border = HEAD_FONT, HEAD_FILL, BORDER
    c.alignment = Alignment(wrap_text=True, vertical="center")
for row in ws.iter_rows(min_row=2, max_row=last, max_col=6):
    for c in row:
        c.font, c.border, c.alignment = BODY, BORDER, WRAP
    row[4].fill = row[5].fill = INPUT_FILL  # Actual, Status
for col, width in zip("ABCDEF", (10, 42, 60, 52, 40, 12)):
    ws.column_dimensions[col].width = width
ws.freeze_panes = "B2"
ws.auto_filter.ref = f"A1:F{last}"

dv = DataValidation(type="list", formula1='"PASS,FAIL,BLOCKED,NOT RUN"', allow_blank=True)
ws.add_data_validation(dv)
dv.add(f"F2:F{last}")
ws.conditional_formatting.add(f"F2:F{last}", CellIsRule(operator="equal", formula=['"PASS"'], fill=PatternFill("solid", bgColor="C6EFCE")))
ws.conditional_formatting.add(f"F2:F{last}", CellIsRule(operator="equal", formula=['"FAIL"'], fill=PatternFill("solid", bgColor="FFC7CE")))
ws["E1"].comment = Comment("Fill from YOUR run: the observed result, e.g. 'HTTP 201, body keys id/email/role/created_at'.", "SQA")
ws["F1"].comment = Comment("Choose PASS, FAIL, BLOCKED or NOT RUN. Leave empty until you have run the test.", "SQA")

# legend + summary block to the right of the table (outside the filter range)
legend = [
    ("How to use this sheet", True),
    ("Yellow cells (Actual, Status) are yours to fill after each run.", False),
    ("Example Actual: 'HTTP 201; keys id, email, role, created_at; no password field'", False),
    ("Status values: PASS / FAIL / BLOCKED / NOT RUN", False),
    ("Expected values marked 'assumption' come from defaults or our own thresholds, not from the app docs.", False),
]
for i, (text, bold) in enumerate(legend, start=1):
    c = ws.cell(row=i, column=8, value=text)
    c.font = Font(name=FONT, size=10, bold=bold)
ws.column_dimensions["H"].width = 62
ws.column_dimensions["I"].width = 14

summary = [
    ("Planned tests", f"=COUNTA(A2:A{last})", "0"),
    ("Executed (PASS + FAIL)", f'=COUNTIF(F2:F{last},"PASS")+COUNTIF(F2:F{last},"FAIL")', "0"),
    ("Passed", f'=COUNTIF(F2:F{last},"PASS")', "0"),
    ("Failed", f'=COUNTIF(F2:F{last},"FAIL")', "0"),
    ("Blocked", f'=COUNTIF(F2:F{last},"BLOCKED")', "0"),
    ("Execution rate", "=IF(I8=0,0,I9/I8)", "0.0%"),
    ("Pass rate (of executed)", "=IF(I9=0,0,I10/I9)", "0.0%"),
]
ws.cell(row=7, column=8, value="Summary (formulas, update themselves)").font = Font(name=FONT, size=10, bold=True)
for offset, (label, formula, fmt) in enumerate(summary):
    r = 8 + offset
    ws.cell(row=r, column=8, value=label).font = BODY
    cell = ws.cell(row=r, column=9, value=formula)
    cell.font, cell.number_format = BODY, fmt
# Rows: 8 planned, 9 executed, 10 passed, 11 failed, 12 blocked, 13 execution rate, 14 pass rate

# ----------------------------------------------------------------- Traceability
tr = wb.create_sheet("Traceability")
test_ids = [t[0] for t in TESTS]
FIRST_TEST_COL = 6
tr.append(["Req ID", "Requirement", "Source", "Tests (#)", "Coverage"] + test_ids)
for req_id, text, source in REQUIREMENTS:
    row = [req_id, text, source, None, None] + ["X" if req_id in t[4] and t[0] == tid else None for tid in test_ids for t in [next(x for x in TESTS if x[0] == tid)]]
    tr.append(row)

n_req = len(REQUIREMENTS)
first_letter, last_letter = get_column_letter(FIRST_TEST_COL), get_column_letter(FIRST_TEST_COL + len(test_ids) - 1)
for r in range(2, n_req + 2):
    tr.cell(row=r, column=4, value=f"=COUNTA({first_letter}{r}:{last_letter}{r})")
    tr.cell(row=r, column=5, value=f'=IF(D{r}>0,"Covered","GAP")')
foot = n_req + 2
tr.cell(row=foot, column=2, value="Requirements covered by each test")
for i in range(len(test_ids)):
    col = get_column_letter(FIRST_TEST_COL + i)
    tr.cell(row=foot, column=FIRST_TEST_COL + i, value=f"=COUNTA({col}2:{col}{n_req + 1})")
tr.cell(row=foot + 1, column=2, value="Requirements with at least one test")
tr.cell(row=foot + 1, column=4, value=f'=COUNTIF(E2:E{n_req + 1},"Covered")')
tr.cell(row=foot + 2, column=2, value="Requirements with no test (GAP)")
tr.cell(row=foot + 2, column=4, value=f'=COUNTIF(E2:E{n_req + 1},"GAP")')

for c in tr[1]:
    c.font, c.fill, c.border = HEAD_FONT, HEAD_FILL, BORDER
    c.alignment = Alignment(wrap_text=True, vertical="center", horizontal="center")
for idx in range(FIRST_TEST_COL, FIRST_TEST_COL + len(test_ids)):
    tr.cell(row=1, column=idx).alignment = Alignment(textRotation=90, horizontal="center", vertical="bottom")
    tr.column_dimensions[get_column_letter(idx)].width = 4.5
tr.row_dimensions[1].height = 62
hit = PatternFill("solid", fgColor="BDD7EE")
for row in tr.iter_rows(min_row=2, max_row=foot + 2, max_col=FIRST_TEST_COL + len(test_ids) - 1):
    for c in row:
        c.font = BODY
        c.border = BORDER if c.row <= n_req + 1 else Border()
        c.alignment = WRAP if c.column <= 3 else Alignment(horizontal="center", vertical="top")
        if c.column >= FIRST_TEST_COL and c.value == "X":
            c.fill = hit
for col, width in zip("ABCDE", (9, 62, 36, 9, 11)):
    tr.column_dimensions[col].width = width
for r in (foot, foot + 1, foot + 2):
    tr.cell(row=r, column=2).font = Font(name=FONT, size=10, bold=True)
tr.conditional_formatting.add(f"E2:E{n_req + 1}", CellIsRule(operator="equal", formula=['"GAP"'], fill=PatternFill("solid", bgColor="FFC7CE")))
tr.freeze_panes = tr.cell(row=2, column=FIRST_TEST_COL)

wb.save(OUT)
print(f"wrote {OUT} ({len(TESTS)} tests, {len(REQUIREMENTS)} requirements)")
