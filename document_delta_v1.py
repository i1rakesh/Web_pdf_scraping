
# Without content lenght just cosine similarity
import os
import re
import pdfplumber
import numpy as np
import pandas as pd
from sentence_transformers import SentenceTransformer, util
from openai import OpenAI
from bs4 import BeautifulSoup
import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
# ===========================
# CONFIGURATION
# ===========================
DOC_V1 = "C:/Users/Administrator/Downloads/NFC_NCI_V1.0.pdf"
DOC_V2 = "C:/Users/Administrator/Downloads/NFCForum-TS-NCI-2.0.pdf"
EXCEL_OUTPUT = "nfc_delta_report_v2.xlsx"
HTML_OUTPUT = "nfc_delta_report_v2.html"
JSON_OUTPUT = "nfc_delta_report_v2.json"

# Initialize models
embed_model = SentenceTransformer("all-MiniLM-L6-v2")
# client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

# ===========================
# STEP 1 — EXTRACT TEXT BY SECTIONS
# ===========================
def extract_sections(file_path):
    """Extract sections from PDF based on headings with numbers (1., 1.1, 2.2.1, etc.)"""
    with pdfplumber.open(file_path) as pdf:
        raw_text = "\n".join([page.extract_text() or "" for page in pdf.pages])

    # Split by numbered headings: 1., 1.1, 2.2.1, etc.
    pattern = r'(?=(?:^|\n)(\d+(?:\.\d+)*)\s+([A-Z][A-Za-z\s]{6,})(?=\n))'
    sections = re.split(pattern, raw_text)

    # Merge heading + content
    result = []
    for i in range(1, len(sections), 2):
        heading = sections[i].strip()
        content = sections[i + 1].strip() if i + 1 < len(sections) else ""
        full_text = f"{heading}\n{content}"
        result.append(full_text)
    return result

sections_v1 = extract_sections(DOC_V1)
sections_v2 = extract_sections(DOC_V2)

print(f"{len(sections_v1)} sections extracted from V1")
print(f"{len(sections_v2)} sections extracted from V2")

# ===========================
# STEP 2 — COMPUTE SEMANTIC SIMILARITY
# ===========================
emb_v1 = embed_model.encode(sections_v1, convert_to_tensor=True)
emb_v2 = embed_model.encode(sections_v2, convert_to_tensor=True)
similarity_matrix = util.cos_sim(emb_v1, emb_v2).cpu().numpy()

#getting similary according to length
def adjusted_similarity(similarity, len_v1, len_v2, alpha=0.5):
    length_ratio = min(len_v1, len_v2) / max(len_v1, len_v2)
    length_penalty = 1 - length_ratio  # closer to 0 if lengths are similar
    return similarity * (1 - alpha * length_penalty)


# ===========================
# STEP 3 — AI-BASED DIFF SUMMARY
# ===========================
# def summarize_diff(old_text, new_text):
#     prompt = f"""
#     Compare the following NFC specification sections and summarize the differences:

#     --- OLD VERSION ---
#     {old_text}

#     --- NEW VERSION ---
#     {new_text}

#     Please provide:
#     1. Summary of additions, removals, or modifications.
#     2. Impact on NFC Controller integration.
#     3. Backward compatibility issues.

#     Keep it concise but technical.
#     """
#     response = client.chat.completions.create(
#         model="gpt-4o",
#         messages=[{"role": "user", "content": prompt}]
#     )
#     return response.choices[0].message.content.strip()

# ===========================
# STEP 4 — DELTA CLASSIFICATION
# ===========================

delta_report = []

for i, chunk in enumerate(sections_v1):
    j = np.argmax(similarity_matrix[i])
    raw_similarity = similarity_matrix[i][j]
    len1 = len(sections_v1[i].split())
    len2 = len(sections_v2[j].split())
    similarity = adjusted_similarity(raw_similarity, len1, len2)


    if similarity > 0.90:
        diff_summary = ""  # or use summarize_diff(chunk, sections_v2[j])
        change_type = "same"
    elif similarity >= 0.60:
        diff_summary = "Modified in new version"
        change_type = "modified"
    else:
        diff_summary = "Removed in new version"
        change_type = "Removed"

    delta_report.append({
        "section_v1": i,
        "section_v2": j if similarity >= 0.60 else None,
        "similarity": round(float(similarity), 3),
        "change_type": change_type,
        "old_text": chunk,
        "new_text": sections_v2[j] if similarity >= 0.60 else "",
        "difference_summary": diff_summary,
        "raw_similarity": round(float(raw_similarity), 3),
        "adjusted_similarity": round(float(similarity), 3),
    })


# Detect added sections in V2 that had no matches in V1
for j, chunk in enumerate(sections_v2):
    i = np.argmax(similarity_matrix[:, j])
    if similarity_matrix[i][j] < 0.6:
        delta_report.append({
            "section_v1": None,
            "section_v2": j,
            "similarity": round(float(similarity_matrix[i][j]), 3),
            "change_type": "Added",
            "old_text": "",
            "new_text": chunk,
            "difference_summary": "New section introduced"
        })

# ===========================
# STEP 5 — EXPORT REPORTS
# ===========================
# Excel output
df = pd.DataFrame(delta_report)
df.to_excel(EXCEL_OUTPUT, index=False)
print(f"✅ Excel report saved: {EXCEL_OUTPUT}")

# JSON output
import json
def convert(o):
    if isinstance(o, np.integer):
        return int(o)
    if isinstance(o, np.floating):
        return float(o)
    if isinstance(o, np.ndarray):
        return o.tolist()
    raise TypeError(f"Object of type {o.__class__.__name__} is not JSON serializable")

with open("nfc_delta_report.json", "w", encoding="utf-8") as f:
    json.dump(delta_report, f, indent=2, ensure_ascii=False, default=convert)

# HTML visual diff
html = """
<html>
<head>
    <style>
        body { font-family: Arial; margin: 20px; }
        table { width: 100%; border-collapse: collapse; }
        th, td { border: 1px solid #ddd; padding: 10px; }
        th { background-color: #f2f2f2; }
        .added { background-color: #d4edda; }
        .removed { background-color: #f8d7da; }
        .modified { background-color: #fff3cd; }
        .same { background-color: #fff; }
    </style>
</head>
<body>
<h2>NFC Specification Document Delta Report</h2>
<table>
<tr>
    <th>Change Type</th>
    <th>Similarity %</th>
    <th>Old Section</th>
    <th>New Section</th>
    <th>Summary</th>
</tr>
"""

for row in delta_report:
    css_class = row["change_type"].lower()
    html += f"""
    <tr class="{css_class}">
        <td>{row['change_type']}</td>
        <td>{row['similarity']}</td>
        <td><pre>{row['old_text']}...</pre></td>
        <td><pre>{row['new_text']}...</pre></td>
        <td>{row['difference_summary']}</td>
    </tr>
    """

html += "</table></body></html>"

with open(HTML_OUTPUT, "w", encoding="utf-8") as f:
    f.write(html)
print(f"✅ HTML report saved: {HTML_OUTPUT}")
