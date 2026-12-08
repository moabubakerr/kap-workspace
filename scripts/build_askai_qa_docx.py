"""Builds docs/AskAI_POC_Questions_and_Answers.docx.

Run with the platform-api venv (python-docx is installed there):
    platform-api\\.venv\\Scripts\\python.exe scripts\\build_askai_qa_docx.py
"""
import re
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

OUT = Path(__file__).resolve().parent.parent / "docs" / "AskAI_POC_Questions_and_Answers.docx"
FONT = "Calibri"
HEAD_COLOR = RGBColor(0x1F, 0x38, 0x64)

doc = Document()
for s in doc.sections:
    s.page_width, s.page_height = Inches(8.5), Inches(11)
    s.left_margin = s.right_margin = s.top_margin = s.bottom_margin = Inches(1)

normal = doc.styles["Normal"]
normal.font.name = FONT
normal.font.size = Pt(11)
normal.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
for name, size in (("Title", 20), ("Heading 1", 15), ("Heading 2", 13)):
    st = doc.styles[name]
    st.font.name = FONT
    st.font.size = Pt(size)
    st.font.bold = True
    st.font.color.rgb = HEAD_COLOR
    st.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
    st.paragraph_format.keep_with_next = True


def add_runs(par, text):
    """Inline **bold** support."""
    for part in re.split(r"(\*\*[^*]+\*\*)", text):
        if not part:
            continue
        if part.startswith("**"):
            par.add_run(part[2:-2]).bold = True
        else:
            par.add_run(part)
    return par


def p(text):
    par = doc.add_paragraph()
    par.paragraph_format.space_after = Pt(6)
    return add_runs(par, text)


def bullet(text):
    par = doc.add_paragraph(style="List Bullet")
    par.paragraph_format.space_after = Pt(3)
    return add_runs(par, text)


def num(text):
    par = doc.add_paragraph(style="List Number")
    par.paragraph_format.space_after = Pt(3)
    return add_runs(par, text)


def h1(text):
    doc.add_heading(text, level=1)


def h2(text):
    doc.add_heading(text, level=2)


def shade(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def table(header, rows, widths_in):
    t = doc.add_table(rows=1, cols=len(header))
    t.style = "Table Grid"
    t.autofit = False
    for i, h in enumerate(header):
        c = t.rows[0].cells[i]
        c.width = Inches(widths_in[i])
        c.paragraphs[0].add_run(h).bold = True
        shade(c, "E7E6E6")
    for r in rows:
        cells = t.add_row().cells
        for i, txt in enumerate(r):
            cells[i].width = Inches(widths_in[i])
            add_runs(cells[i].paragraphs[0], txt)
    doc.add_paragraph().paragraph_format.space_after = Pt(6)


doc.add_heading("Ask AI (SCAI chatbot) POC: Questions and Answers", level=0)
p("Prepared for the reviewers who raised the questions. Describes the proof of concept as currently built.")

h1("1. Relationship records (MFS indicator linkages)")
p("**The POC does not use the MFS linkages when answering.** The linkage workbook was received and sits in the "
  "project's data folder, but it is not loaded into the database and no runtime logic reads it. There is no "
  "linkage table, and nothing considers direction, lag, relationship type or confidence while answering a question.")
bullet("The only use so far was a review exercise: a script validated each link against the CMS export and the "
       "Data Catalog, and wrote reviewer comments into a copy of the workbook for the client.")
bullet("The link attributes that review understood were: link ID, source and target segment, ID, indicator and "
       "detail, direction, lag, relationship type, confidence, confidence reason and notes. They were checked for "
       "consistency, not used to select links at runtime.")
p("**How data is actually linked in the POC today.** The database is built from the SCEAI CMS exports and has "
  "three layers: the full working catalogue (531 indicators), the published subset (189 reviewed indicators with "
  "units, polarity and vetted period-over-period changes), and the application tables the assistant writes itself. "
  "The links between them are structural, not analytical:")
table(["Link", "How it works", "Used for"], [
    ["Indicator → indicator detail",
     "One indicator has one or more details (for example Real GDP has a total plus hydrocarbon and non-hydrocarbon "
     "components). A flag marks which detail is the headline reading.",
     "Picking the right series once an indicator is matched"],
    ["Indicator detail → data points",
     "Published details link to the published data points table (with precomputed MoM, QoQ and YoY); unpublished "
     "details link to the raw values table. The assistant answers from published data and falls back to raw data "
     "only when an indicator is not published.",
     "Every numeric answer"],
    ["Data point → analyst commentary",
     "Each commentary row points at the exact data point it was written about, in either the published or the raw "
     "table. Published rows carry bilingual text.",
     "\"Analysis lookup\" questions and the Council commentary in \"Read this for me\""],
    ["Indicator → sector or entity",
     "A dashboard mapping ties each published indicator to the sector, special entity, special project, "
     "diversification target, enabler, driver or national indicator group it belongs to. The join depends on the "
     "classification, since one column points at different tables.",
     "\"Which indicators track Tourism\", sector performance rankings, counts and lists"],
    ["Indicator detail → benchmark countries",
     "Lists which countries have comparison data for each published indicator.",
     "Country comparisons and rankings"],
    ["Article → passages",
     "Each of the 84 articles is split into passages in both languages, each with an embedding vector, stored "
     "alongside the article.",
     "Article questions"],
    ["Question wording → indicator",
     "Not a stored link. The indicator is found at runtime by embedding similarity between the user's words and "
     "each indicator's name and definition, plus an alias table for common phrasings.",
     "Every data question"],
    ["Answer → source rows",
     "Every answer records the exact data point IDs it was built from, so an answer can be traced back to the row "
     "and to the export file it was loaded from.",
     "Sources footer, admin provenance view"],
], [1.7, 3.2, 1.6])
p("Only six of these links are enforced by the database; the rest are joins the code makes by convention from the "
  "export. None of them express an indicator-to-indicator relationship. There is no notion of one indicator "
  "driving, lagging or correlating with another, which is exactly what the MFS linkage workbook describes and what "
  "would need a new table and new routes to use.")

h1("2. Agents, routing, tools and model calls")
p("**All sub-agents are steps of one run, not separate agents.** A question goes through a single fixed pipeline: "
  "Intent → Resolve (indicator, country, period) → Retrieve (pre-written database queries) → Compute (pure Python) "
  "→ Compose (model) → Verify (rules) → Attach sources. Each \"agent\" is one step with its own prompt.")
p("**Question types and routes.** The intent step classifies each message into one of 25 types:")
table(["Type", "Route"], [
    ["Latest value, trend, period comparison, country comparison, country ranking, period ranking, min/max, "
     "difference, growth rate, direction check, complement share",
     "Indicator resolver → pre-written query → compute engine → Composer → Verifier"],
    ["Multi-indicator", "Same, one reading per metric"],
    ["Definition", "Catalogue text only, no data points"],
    ["Analysis lookup", "Analyst commentary attached to the data point"],
    ["Scope performance, scope direction, scope snapshot",
     "A group of indicators (a sector or type), ranked or split deterministically"],
    ["Macro overview, diversification overview", "Fixed sets of headline indicators"],
    ["Count/list", "Catalogue counts and lists by sector or type"],
    ["Denominator check", "Rule-based warning, no data answer"],
    ["Article lookup", "Hybrid search over article passages → Article Agent"],
    ["Capabilities", "Database counts plus a fixed introduction"],
    ["General chat", "Fallback agent generates the greeting or small-talk reply"],
    ["Out of scope", "Fallback agent generates the refusal, stating what the assistant covers"],
], [3.25, 3.25])
p("**Model per AI step.** There is one served model. The configuration has two logical slots (a \"main\" model "
  "and a \"router\" model), but both point to the same served model, Qwen2.5-32B-Instruct, exposed under the "
  "name \"qwen72b\".")
table(["Step", "Logical slot", "Actual model"], [
    ["Intent agent", "router", "Qwen2.5-32B-Instruct"],
    ["Indicator picker (borderline matches)", "main", "Qwen2.5-32B-Instruct"],
    ["Composer", "main", "Qwen2.5-32B-Instruct"],
    ["Article agent", "main", "Qwen2.5-32B-Instruct"],
    ["Fallback agent (general chat, out of scope)", "main", "Qwen2.5-32B-Instruct"],
    ["Reader agent (\"Read this for me\")", "main", "Qwen2.5-32B-Instruct"],
    ["Follow-up suggestions", "router", "Qwen2.5-32B-Instruct"],
    ["Oxford tool chooser", "router", "Qwen2.5-32B-Instruct"],
], [2.9, 1.4, 2.2])
p("**\"Runtime routing agents\".** In the SCAI chatbot there is no routing agent at runtime. The intent step "
  "proposes a type and a few deterministic rules can override it (rescuing an \"out of scope\" verdict for "
  "questions a known route can answer, handling \"top 3\" follow-ups, and preferring a single confidently matched "
  "indicator over a group route).")

h1("3. Answer Checker and fallback")
p("**What is compared.** The checker is rule-based, with no model involved. Every number in the drafted answer is "
  "extracted and must appear in the set of allowed numbers built from the facts retrieved in that run. The "
  "allowed set is:")
bullet("every number in the facts, normalised (commas removed, trailing zeros trimmed, compared at 4 decimal places),")
bullet("each of those rounded to 1 decimal place (the rounding tolerance),")
bullet("the absolute value of each, so \"fell 23.5%\" is accepted against a stored −23.49.")
p("Whole numbers between 1900 and 2100 are exempt as years. A separate rule flags a percentage-point move "
  "written with a percent sign.")
p("**Other checks on the same draft:** wrong answer language, degenerate text (a script the product does not "
  "write in, or a line repeated more than 3 times), and a model-written \"Sources\" footer.")
p("**Retry and fallback.**")
bullet("A malformed draft (wrong language, loop, own footer) gets exactly one retry.")
bullet("A bad number never gets a retry. The draft is discarded and a plain bilingual template is rendered "
       "directly from the facts.")
bullet("After a second wording failure the same happens: no further retries, the template answer is shown.")
bullet("When streaming, the client is told to clear what it has drawn and show the final text.")
p("**What the user sees.** Each answer carries a verified flag. The interface deliberately does not display "
  "\"not verified\" for SCEAI answers, because the template answer is still correct data; the event is logged and "
  "counted in the session panel instead. Oxford Economics panels always carry a note that their figures are not "
  "verified against SCAI data. Article answers that quote a number absent from the retrieved passages get a "
  "caution note appended rather than a template.")

h2("3.1 Checks before generation and refusal text")
p("Several refusals happen before any answer is composed:")
bullet("Out-of-scope and forecast requests go to the fallback agent, which explains that the assistant only covers "
       "Qatar's published SCEAI economic indicators and reports figures from that data rather than forecasting or "
       "commenting beyond it, and invites the user to ask for an indicator's value, trend, comparison or "
       "definition. The reply is in the user's language.")
bullet("Indicator match below confidence 0.63, or runner-up within 0.05, or a contrastive mismatch (nominal vs "
       "real, gross vs net): \"No indicator in SCEAI's approved data matches \"…\"\", or an ambiguity prompt "
       "listing the candidates.")
bullet("Future periods: \"I report published figures and do not forecast. Where SCEAI has set a target for a "
       "future period I can give that instead.\"")
bullet("Articles too far from the question: \"SCEAI's published articles don't appear to cover \"…\"\".")

h2("3.2 Does the checker read a database?")
p("No. It works purely on data already in memory for that one request:")
num("Retrieval happens earlier in the same run. The Retrieve step runs one of a small set of pre-written, "
    "parameterised database queries (the model never writes SQL) and returns the matching rows. The Compute step "
    "turns those rows into a \"facts payload\", a small structured object holding the values, periods, units and "
    "changes the answer may use.")
num("The Composer is given only that payload. The model writes its wording from those facts and nothing else.")
num("The checker is given the draft and the same payload. It extracts every number from the draft text and "
    "compares each one against the numbers in the payload, with the rounding and sign tolerances above. That is a "
    "text-to-text comparison. It has no database connection, runs no queries, and cannot look anything up.")
p("So the checker never goes back to the source tables. It verifies the wording against the facts retrieved for "
  "that question, not against the full dataset. A figure that exists in the database but was not retrieved in "
  "this run is still rejected, because the checker has no way to know it exists. For article answers the same "
  "applies, with the retrieved passages standing in for the facts payload: a number in the answer must appear in "
  "the passage text that was fetched.")
p("**Program data:** there is no \"Program\" dataset or entity in the POC. The nearest things are general "
  "entities classified as special projects or enablers, and articles that mention programmes such as Tawteen. If "
  "\"Program data\" means a specific MFS or KAP dataset, it is not loaded in this POC.")

h1("4. Models and serving")
bullet("**Chat model:** Qwen2.5-32B-Instruct, served under the name \"qwen72b\". Temperature 0.1, small "
       "repetition penalty, 1,500 completion tokens, 16,384 token context. **Quantisation is not recorded in the "
       "project**; the vLLM launch configuration lives on the VM.")
bullet("**vLLM version:** not pinned in the project. Documentation references 0.6.2 and a launch with tensor "
       "parallel 4 and 90% GPU memory, but the version actually running on the VM is not confirmed.")
bullet("**Embeddings:** BAAI/bge-m3 (1,024 dimensions) served by Text Embeddings Inference on CPU, through an "
       "OpenAI-compatible endpoint. Indicator vectors and article-chunk vectors are stored in Postgres with pgvector.")
bullet("**Reranker:** none. Article retrieval is hybrid (vector plus full-text) merged in the database query, "
       "with no rerank stage.")
bullet("**Model registry:** the chatbot calls vLLM and TEI directly on the Docker network. It does not go through "
       "the KAP gateway or model registry. Only the KAP-side POC agents use KAP model providers.")

h1("5. \"Read this for me\", TTS and STT")
p("**Text only.** The button re-runs the same pipeline and returns a structured reading: a headline figure, "
  "SCEAI analyst commentary quoted verbatim, an evidence table of the readings used, and a plain-language "
  "narration written by the Reader Agent and checked by the same numeric verifier. It is rendered as text.")
p("**No speech-to-text or text-to-speech exists in the POC.** The frontend has no audio, microphone or speech "
  "features, and the backend has no audio endpoints. No ASR or TTS engine is wired in. The KAP console design "
  "reserves an ASR contract slot, but Ask AI does not use it.")

OUT.parent.mkdir(exist_ok=True)
doc.save(OUT)
print("wrote", OUT)
