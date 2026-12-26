"""Write the Excel workpaper, CSV files for Power BI, and a one-page summary for leadership."""
import csv
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

COLORS = {"EXCEPTIONS": "F8CBAD", "EXCEPTION": "F8CBAD", "PASS": "C6E0B4", "NOT_TESTED": "FFE699",
          "NO_DATA": "FFE699", "NOT_DUE": "DDDDDD"}


def _safe(value):
    """Stop text that starts like a formula from running when the file is opened in Excel."""
    return "'" + value if isinstance(value, str) and value[:1] in "=+-@\t\r" else value


def _sheet(book, title, headers, rows, widths):
    ws = book.create_sheet(title)
    ws.append(headers)
    for row in rows:
        ws.append([_safe(v) for v in row])
    for cell in ws[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="1F3864")
    for row in ws.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = Alignment(wrap_text=True, vertical="top")
            if cell.value in COLORS:
                cell.fill = PatternFill("solid", fgColor=COLORS[cell.value])
    for i, width in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = width
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions
    return ws


def _citations(catalog, test_id):
    return "; ".join(r["citation"] for r in catalog["requirements"].values() if test_id in r["tests"])


def _csv(path, headers, rows):
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(headers)
        w.writerows([_safe(v) for v in r] for r in rows)


def write(out, catalog, results, traced, as_of, seed):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    summary = [(t, r["title"], _citations(catalog, t), r["status"], r["population"], r["exceptions"],
                round(r["exceptions"] / r["population"], 4) if r["population"] else None, r["not_due"],
                len(r["sample"]), r["sample_exceptions"], r["sample_upper"],
                None if r["miss_chance"] is None else round(r["miss_chance"], 4)) for t, r in results.items()]
    head = ["Test", "Title", "Regulation", "Status", "Items tested", "Exceptions", "Exception rate", "Not due yet",
            "Sample size", "Exceptions in sample", "Sample upper limit (95%)", "Chance a sample finds none"]
    exceptions = [(t, r["title"], x["item"], x["due"], x["actual"], x["detail"])
                  for t, r in results.items() for x in r["rows"] if x["result"] == "EXCEPTION"]
    ex_head = ["Test", "Title", "Item", "Due", "Actual", "What is wrong"]
    trace_head = ["Process", "Control ID", "Control", "Owner", "NIST CSF 2.0", "Risks", "Requirement", "Regulation", "Tests", "Status"]
    trace_rows = [tuple(r.values()) for r in traced["rows"]]

    book = Workbook()
    book.remove(book.active)
    ws = _sheet(book, "Summary", head, summary, [9, 42, 34, 13, 10, 11, 11, 10, 9, 12, 14, 14])
    for row in ws.iter_rows(min_row=2):
        row[6].number_format = row[11].number_format = "0.0%"
    _sheet(book, "Exceptions", ex_head + ["Analyst conclusion", "Root cause", "Fix owner", "Fix due"],
           [e + ("", "", "", "") for e in exceptions], [9, 38, 26, 19, 19, 48, 22, 22, 16, 12])
    _sheet(book, "All items", ["Test", "Item", "Due", "Actual", "Result", "In sample"],
           [(t, x["item"], x["due"], x["actual"], x["result"], "yes" if x["item"] in chosen else "")
            for t, r in results.items() for chosen in [set(r["sample"])] for x in r["rows"]], [9, 40, 20, 20, 13, 10])
    _sheet(book, "Traceability", trace_head, trace_rows, [24, 11, 36, 20, 13, 36, 40, 28, 12, 13])
    _sheet(book, "Mapping gaps", ["Finding", "ID", "Description"], traced["gaps"], [30, 26, 80])
    _sheet(book, "Method", ["Item", "Value"], [
        ("Testing date", as_of), ("Sample seed", str(seed)),
        ("Coverage", "Every item is tested. The sample is shown for comparison only."),
        ("Sample size", "Smallest sample where zero exceptions gives 95% confidence that the rate is below 5% (hypergeometric)."),
        ("Business day", "Monday to Friday, except Federal Reserve holidays. Change this if your offices keep other days."),
        ("Exceptions", "A lead for a person to check, not a conclusion that a rule was broken."),
        ("Documents", "Tests check that a section exists and has text. A person must judge whether it is good enough."),
    ], [18, 110])
    book.save(out / "workpaper.xlsx")
    _csv(out / "summary.csv", head, summary)
    _csv(out / "exceptions.csv", ex_head, exceptions)
    _csv(out / "traceability.csv", trace_head, trace_rows)

    failed = [s for s in summary if s[3] == "EXCEPTIONS"]
    lines = [f"# Regulatory testing summary, {as_of}", "",
             f"{len(failed)} of {len(summary)} tests have exceptions. {sum(s[4] for s in summary):,} items were tested "
             f"and {len(exceptions)} need review.", "",
             "| Test | Regulation | Tested | Exceptions | Chance a sample finds none |", "|---|---|---|---|---|"]
    lines += [f"| {s[0]} {s[1]} | {s[2]} | {s[4]} | {s[5]} | {'n/a' if s[11] is None else format(s[11], '.0%')} |" for s in summary]
    lines += ["", "## Mapping gaps", ""] + [f"- **{kind}:** {i}, {text}" for kind, i, text in traced["gaps"]]
    lines += ["", "Exceptions are leads for a person to check. Details are in `workpaper.xlsx`.", ""]
    (out / "summary.md").write_text("\n".join(lines), encoding="utf-8")
