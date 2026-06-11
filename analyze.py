import json
import math
from collections import defaultdict

FILE = "/root/.claude/projects/-home-user-upgraded-garbanzo/f7933720-c951-5ea7-8ecb-2cc52fb77298/tool-results/mcp-Google_Drive-read_file_content-1780890092420.txt"

with open(FILE, "r", encoding="utf-8") as f:
    data = json.load(f)

file_content = data["fileContent"]
lines = file_content.splitlines()

print(f"Total lines: {len(lines)}")

# Section 3: lines 241-553 (1-indexed), so Python indices 240-552
# Section 4: lines 555-867 (1-indexed), so Python indices 554-866
sec3_lines = lines[240:553]
sec4_lines = lines[554:867]

print(f"Section 3 lines: {len(sec3_lines)}")
print(f"Section 4 lines: {len(sec4_lines)}")

# Show headers
print("Sec3 header:", sec3_lines[0] if sec3_lines else "EMPTY")
print("Sec4 header:", sec4_lines[0] if sec4_lines else "EMPTY")

COLS = ["Course Title", "Trainer", "Run ID", "No. of Documents", "Dropbox Link", "Course Date", "Assigned To", "Checked"]

def parse_pipe_row(line):
    # Strip leading/trailing pipe and split on |
    line = line.strip()
    if line.startswith("|"):
        line = line[1:]
    if line.endswith("|"):
        line = line[:-1]
    return [p.strip() for p in line.split("|")]

def is_separator_row(parts):
    # e.g. :-: or ---
    return all(set(p.replace(":", "").replace("-", "").replace(" ", "")) == set() for p in parts)

def parse_section(section_lines):
    rows = []
    # Skip header row (index 0) and separator row (index 1 if present)
    start = 1
    if len(section_lines) > 1:
        test = parse_pipe_row(section_lines[1])
        if is_separator_row(test):
            start = 2
    for line in section_lines[start:]:
        if not line.strip():
            continue
        parts = parse_pipe_row(line)
        if len(parts) < 8:
            parts += [""] * (8 - len(parts))
        row = {
            "Course Title": parts[0].strip(),
            "Trainer": parts[1].strip(),
            "Run ID": parts[2].strip(),
            "No. of Documents": parts[3].strip(),
            "Dropbox Link": parts[4].strip(),
            "Course Date": parts[5].strip(),
            "Assigned To": parts[6].strip(),
            "Checked": parts[7].strip().upper() == "TRUE",
        }
        rows.append(row)
    return rows

rows3 = parse_section(sec3_lines)
rows4 = parse_section(sec4_lines)
all_rows = rows3 + rows4

print(f"Total rows before dedup: {len(all_rows)}")

# Deduplicate by Run ID (keep first occurrence)
seen_run_ids = set()
deduped = []
for row in all_rows:
    rid = row["Run ID"]
    if rid not in seen_run_ids:
        seen_run_ids.add(rid)
        deduped.append(row)

print(f"Total rows after dedup: {len(deduped)}")

def parse_month(date_str):
    # Try to parse various date formats
    import re
    # Look for patterns like MM/DD/YYYY or YYYY-MM-DD or Month DD, YYYY
    if not date_str:
        return None
    # Try MM/DD/YYYY
    m = re.match(r'(\d{1,2})/(\d{1,2})/(\d{4})', date_str)
    if m:
        return f"{m.group(3)}-{int(m.group(1)):02d}"
    # Try YYYY-MM-DD
    m = re.match(r'(\d{4})-(\d{2})-(\d{2})', date_str)
    if m:
        return f"{m.group(1)}-{m.group(2)}"
    # Try Month DD, YYYY
    month_names = {"january":"01","february":"02","march":"03","april":"04","may":"05","june":"06",
                   "july":"07","august":"08","september":"09","october":"10","november":"11","december":"12",
                   "jan":"01","feb":"02","mar":"03","apr":"04","jun":"06","jul":"07","aug":"08",
                   "sep":"09","oct":"10","nov":"11","dec":"12"}
    m = re.match(r'([A-Za-z]+)\s+(\d{1,2}),?\s+(\d{4})', date_str)
    if m:
        mn = month_names.get(m.group(1).lower())
        if mn:
            return f"{m.group(3)}-{mn}"
    # Try DD Month YYYY
    m = re.match(r'(\d{1,2})\s+([A-Za-z]+)\s+(\d{4})', date_str)
    if m:
        mn = month_names.get(m.group(2).lower())
        if mn:
            return f"{m.group(3)}-{mn}"
    return date_str[:7] if len(date_str) >= 7 else date_str

# Add month field
for row in deduped:
    row["month"] = parse_month(row["Course Date"])

# Show sample of dates parsed
print("Sample date parsing:")
for row in deduped[:5]:
    print(f"  Raw: {row['Course Date']!r} -> Month: {row['month']!r}")

# Stats per month per trainer
# month -> trainer -> {total, checked_count, runs}
month_trainer = defaultdict(lambda: defaultdict(lambda: {"total": 0, "checked": 0, "runs": []}))
month_course = defaultdict(lambda: defaultdict(lambda: {"total": 0, "checked": 0, "runs": []}))

for row in deduped:
    m = row["month"]
    if not m:
        continue
    t = row["Trainer"]
    c = row["Course Title"]
    month_trainer[m][t]["total"] += 1
    if row["Checked"]:
        month_trainer[m][t]["checked"] += 1
    month_trainer[m][t]["runs"].append(row)

    month_course[m][c]["total"] += 1
    if row["Checked"]:
        month_course[m][c]["checked"] += 1
    month_course[m][c]["runs"].append(row)

# Step 10: Find minimal assignment set
print("\n" + "="*80)
print("SELECTED RUNS FOR ASSIGNMENT")
print("="*80)
print("Month\tRunID\tCourseTitle\tTrainer\tNumDocs\tDropboxLink\tFixesTrainerGap\tFixesCourseGap")

all_months = sorted(set(list(month_trainer.keys()) + list(month_course.keys())))
summary_rows = []

for month in all_months:
    if not month:
        continue

    # Find trainers with coverage < 25%
    fail_trainer_need = {}
    for trainer, stats in month_trainer[month].items():
        total = stats["total"]
        checked = stats["checked"]
        needed = math.ceil(0.25 * total)
        if checked < needed:
            fail_trainer_need[trainer] = needed - checked

    # Find courses with coverage < 25%
    fail_course_need = {}
    for course, stats in month_course[month].items():
        total = stats["total"]
        checked = stats["checked"]
        needed = math.ceil(0.25 * total)
        if checked < needed:
            fail_course_need[course] = needed - checked

    if not fail_trainer_need and not fail_course_need:
        continue

    # Get unchecked runs for this month
    unchecked_runs = [r for r in deduped if r["month"] == month and not r["Checked"]]

    selected = []
    selected_ids = set()

    # Greedy: runs that fix both trainer and course gap
    remaining_trainer_need = dict(fail_trainer_need)
    remaining_course_need = dict(fail_course_need)

    for run in unchecked_runs:
        t = run["Trainer"]
        c = run["Course Title"]
        if t in remaining_trainer_need and c in remaining_course_need:
            if run["Run ID"] not in selected_ids:
                selected.append(run)
                selected_ids.add(run["Run ID"])
                remaining_trainer_need[t] -= 1
                if remaining_trainer_need[t] <= 0:
                    del remaining_trainer_need[t]
                remaining_course_need[c] -= 1
                if remaining_course_need[c] <= 0:
                    del remaining_course_need[c]

    # Fill remaining trainer needs
    for run in unchecked_runs:
        t = run["Trainer"]
        if t in remaining_trainer_need and run["Run ID"] not in selected_ids:
            selected.append(run)
            selected_ids.add(run["Run ID"])
            remaining_trainer_need[t] -= 1
            if remaining_trainer_need[t] <= 0:
                del remaining_trainer_need[t]
            c = run["Course Title"]
            if c in remaining_course_need:
                remaining_course_need[c] -= 1
                if remaining_course_need[c] <= 0:
                    del remaining_course_need[c]

    # Fill remaining course needs
    for run in unchecked_runs:
        c = run["Course Title"]
        if c in remaining_course_need and run["Run ID"] not in selected_ids:
            selected.append(run)
            selected_ids.add(run["Run ID"])
            selected_ids.add(run["Run ID"])
            remaining_course_need[c] -= 1
            if remaining_course_need[c] <= 0:
                del remaining_course_need[c]
            t = run["Trainer"]
            if t in remaining_trainer_need:
                remaining_trainer_need[t] -= 1
                if remaining_trainer_need[t] <= 0:
                    del remaining_trainer_need[t]

    for run in selected:
        t = run["Trainer"]
        c = run["Course Title"]
        fixes_trainer = t in fail_trainer_need
        fixes_course = c in fail_course_need
        print(f"{month}\t{run['Run ID']}\t{run['Course Title']}\t{run['Trainer']}\t{run['No. of Documents']}\t{run['Dropbox Link']}\t{fixes_trainer}\t{fixes_course}")
        summary_rows.append({
            "month": month,
            "run_id": run["Run ID"],
            "course": run["Course Title"],
            "trainer": run["Trainer"],
            "num_docs": run["No. of Documents"],
            "dropbox": run["Dropbox Link"],
            "fixes_trainer": fixes_trainer,
            "fixes_course": fixes_course,
        })

print("\n" + "="*80)
print("SUMMARY TABLE")
print("="*80)
print(f"{'Month':<12} {'RunID':<15} {'CourseTitle':<40} {'Trainer':<25} {'NumDocs':<8} {'FixesTrainer':<14} {'FixesCourse'}")
print("-"*140)
for r in summary_rows:
    print(f"{r['month']:<12} {r['run_id']:<15} {r['course'][:38]:<40} {r['trainer'][:23]:<25} {r['num_docs']:<8} {str(r['fixes_trainer']):<14} {r['fixes_course']}")

print(f"\nTotal selected runs: {len(summary_rows)}")

# Also print full trainer/course coverage stats
print("\n" + "="*80)
print("TRAINER COVERAGE BY MONTH")
print("="*80)
print(f"{'Month':<12} {'Trainer':<30} {'Total':<8} {'Checked':<10} {'Coverage%':<12} {'Passes25%'}")
print("-"*80)
for month in all_months:
    for trainer, stats in sorted(month_trainer[month].items()):
        total = stats["total"]
        checked = stats["checked"]
        pct = checked/total*100 if total else 0
        passes = pct >= 25
        print(f"{month:<12} {trainer[:28]:<30} {total:<8} {checked:<10} {pct:<12.1f} {passes}")

print("\n" + "="*80)
print("COURSE COVERAGE BY MONTH")
print("="*80)
print(f"{'Month':<12} {'Course':<45} {'Total':<8} {'Checked':<10} {'Coverage%':<12} {'Passes25%'}")
print("-"*80)
for month in all_months:
    for course, stats in sorted(month_course[month].items()):
        total = stats["total"]
        checked = stats["checked"]
        pct = checked/total*100 if total else 0
        passes = pct >= 25
        print(f"{month:<12} {course[:43]:<45} {total:<8} {checked:<10} {pct:<12.1f} {passes}")
