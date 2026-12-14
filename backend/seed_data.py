from io import BytesIO

from reportlab.lib.utils import simpleSplit
from reportlab.pdfgen.canvas import Canvas

books = {
    "Employee Leave Policy": [
        (
            "Annual leave",
            "Full-time employees receive 24 days of paid annual leave per calendar year. Part-time staff earn leave in proportion to contracted hours.",
            "Submit a leave request through the staff portal at least ten working days before departure. Managers respond within three working days.",
            "How many annual leave days are available?",
        ),
        (
            "Leave eligibility",
            "Leave eligibility requires completion of a 90-day probation period. Contractors are excluded from paid leave.",
            "HR confirms the start date using the signed employment agreement. New hires accrue benefits monthly.",
            "What is the leave eligibility probation period?",
        ),
        (
            "Sick leave",
            "Sick leave covers up to 12 working days each year. A medical certificate is required after three consecutive days.",
            "Notify your line manager before the scheduled shift. Send certificates only to the health office.",
            "When is a medical certificate required?",
        ),
        (
            "Carryover rules",
            "Employees can carry over five unused days until March 31 of the following year. Excess days expire automatically.",
            "Payroll reviews carryover balances in January. Send corrections to hr@example.org with the employee number.",
            "When do unused carryover days expire?",
        ),
    ],
    "Internship Guidelines": [
        (
            "Internship eligibility",
            "Internship eligibility requirements include active undergraduate enrollment, completion of four semesters and a minimum GPA of 3.0.",
            "Applicants must supply an academic transcript and a faculty recommendation. International candidates may submit equivalent grades.",
            "What are the internship eligibility requirements?",
        ),
        (
            "Application schedule",
            "The internship application submission deadline is April 15, 2026 at 17:00 UTC. Late applications are excluded.",
            "Upload a resume and portfolio to https://example.org/apply. Shortlisted candidates receive an email by May 1, 2026.",
            "When is the application submission deadline?",
        ),
        (
            "Monthly stipend",
            "Interns receive a monthly stipend of $850 for twelve weeks of supervised work. Housing costs are excluded.",
            "Finance processes payment on the last business day of each month. Register bank details during onboarding.",
            "How much is the monthly stipend?",
        ),
        (
            "Mentor review",
            "Mentors conduct a progress review every Friday. A final presentation accounts for 40% of the evaluation.",
            "Record weekly goals in the learning journal. The supervisor signs the assessment before issuing a certificate.",
            "When is the mentor progress review?",
        ),
    ],
    "AI Research Overview": [
        (
            "Research objective",
            "The main research objective is to measure how sparse retrieval affects access to academic archives. The study covers 4,000 abstracts.",
            "Researchers compare ranked lists with librarian judgments. The primary metric is recall at ten results.",
            "What is the main research objective?",
        ),
        (
            "Methodology",
            "The methodology uses stratified sampling by discipline and two independent reviewers per query.",
            "Disagreements go to a third reviewer. Test questions remain separate from development examples.",
            "Which sampling methodology is used?",
        ),
        (
            "Findings and advantages",
            "Key findings show that exact terminology improves precision in technical searches. Advantages of sparse retrieval include low memory use and transparent term weights.",
            "The team observed faster lookup with an inverted index. Measurements used a single CPU core.",
            "What are the advantages of sparse retrieval?",
        ),
        (
            "Research limitations",
            "Study limitations include English-only abstracts and a small group of reviewers. Synonyms often yield missed matches.",
            "Results cannot establish performance on multilingual collections. Further trials should include translated queries.",
            "What are the study limitations?",
        ),
    ],
    "Academic Regulations": [
        (
            "Attendance requirement",
            "The minimum attendance requirement is 75% of scheduled classes in each module. Laboratory sessions require 85% attendance.",
            "Students can review weekly records in the registrar portal. Report missing entries within seven days.",
            "What is the minimum attendance requirement?",
        ),
        (
            "Exam eligibility",
            "Exam eligibility requires payment of tuition fees and completion of all laboratory assignments.",
            "The registrar publishes the approved candidate list two weeks before examinations. Bring a campus identity card.",
            "What determines exam eligibility?",
        ),
        (
            "Credit load",
            "The standard semester credit load is 18 credits. The dean may authorize up to 22 credits.",
            "Submit overload requests before registration closes. Include an advisor endorsement.",
            "What is the standard credit load?",
        ),
        (
            "Grade appeals",
            "Grade appeals must be filed within ten business days of result publication. The review fee is $20.",
            "Provide the marked script and grading rubric. Contact the registrar at +1 202 555 0142.",
            "What is the grade review fee?",
        ),
    ],
    "Software Project Requirements": [
        (
            "Project deliverables",
            "Software project deliverables include source code, a test suite, an installation guide and a demonstration video.",
            "Publish a versioned release in the course repository. Include a list of open source licenses.",
            "What are the software project deliverables?",
        ),
        (
            "Technical specifications",
            "The backend must support Python 3.12 and SQLite. The interface must work in current Chromium and Firefox browsers.",
            "Document REST endpoints using OpenAPI. Bind development services to localhost.",
            "Which browsers must the interface support?",
        ),
        (
            "Performance testing",
            "The search latency target is under two seconds for 500 indexed files. Automated tests must cover 80% of service code.",
            "Run the performance suite on a CPU workstation. Record the median of ten searches.",
            "What is the search latency target?",
        ),
        (
            "Release checklist",
            "The release freeze begins June 20, 2026. A signed acceptance form is mandatory for deployment.",
            "Archive the database before migration. Verify rollback on a clean machine.",
            "When does the release freeze begin?",
        ),
    ],
}
unknown = [
    "What is the capital of Norway?",
    "How deep is the ocean?",
    "Who won the lunar chess championship?",
    "What is the price of platinum?",
]


def generate():
    for i, (name, parts) in enumerate(books.items()):
        buf = BytesIO()
        c = Canvas(buf, pagesize=(540, 700), invariant=True)
        c.setTitle(name)
        for j, (heading, rule, procedure, _) in enumerate(parts, 1):

            def line(x, y, t, size=13, color="#263248", bold=False):
                c.setFillColor(color)
                c.setFont("Helvetica-Bold" if bold else "Helvetica", size)
                c.drawString(x, y, t)

            def box(x, y, w, h, color):
                c.setFillColor(color)
                c.rect(x, y, w, h, stroke=0, fill=1)

            accent = ["#6546d7", "#2163c3", "#087c78", "#983e89", "#384fc7"][i]
            box(0, 525, 540, 175, "#181938")
            for k in range(19):
                c.setStrokeColor(accent)
                c.circle(500 + k * 4, 688, 65 + k * 5)
            line(38, 653, "N O R T H S T A R     /     2026", 12, "#c2c3ff", True)
            line(38, 580, name, 26, "#ffffff", True)
            line(38, 470, f"{j:02}    {heading}", 21, accent, True)
            for y, t in [(428, rule), (289, procedure)]:
                for l in simpleSplit(t, "Helvetica", 14, 460):
                    line(38, y, l, 14)
                    y -= 22
            line(38, 325, "PROCEDURE", 11, accent, True)
            for n, pair in enumerate(
                [
                    ("Reference number", "Effective date"),
                    (f"NS-{i + 1}0{j}", "January 1, 2026"),
                ]
            ):
                box(38, 151 - n * 38, 464, 38, "#edeafa" if not n else "#f7f8fc")
                for m, v in enumerate(pair):
                    line(51 + m * 230, 165 - n * 38, v, 12, bold=not n)
            line(38, 38, "FICTIONAL DEMONSTRATION DOCUMENT", 10, accent, True)
            line(452, 38, f"{j} / 4")
            c.showPage()
        c.save()
        yield name + ".pdf", buf.getvalue()
