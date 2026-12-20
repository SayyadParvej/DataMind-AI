
from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.graphics.shapes import Drawing, Rect, String, Line
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    KeepTogether,
)


NAVY = colors.HexColor("#172B4D")
BLUE = colors.HexColor("#315E91")
LIGHT_BLUE = colors.HexColor("#EAF1F8")
LIGHT_GREY = colors.HexColor("#F3F5F7")
DARK_GREY = colors.HexColor("#475467")
BORDER = colors.HexColor("#D8DEE7")
CHART_BLUE = colors.HexColor("#527DA8")


def _safe(value) -> str:
    if value is None:
        return "Not available"

    return escape(str(value))


def _format_number(value) -> str:
    if value is None:
        return "Not available"

    if isinstance(value, bool):
        return str(value)

    if isinstance(value, (int, float)):
        return f"{value:,.2f}" if isinstance(value, float) else f"{value:,}"

    return str(value)


def _short_number(value) -> str:
    if value is None:
        return "N/A"

    try:
        number = float(value)

        if abs(number) >= 1_000_000:
            return f"{number / 1_000_000:.1f}M"

        if abs(number) >= 1_000:
            return f"{number / 1_000:.1f}K"

        return f"{number:.1f}"

    except (TypeError, ValueError):
        return str(value)


def _section(title: str, styles: dict) -> list:
    return [
        Spacer(1, 7 * mm),
        Paragraph(_safe(title), styles["SectionHeading"]),
        Spacer(1, 2 * mm),
    ]


def _make_table(headers: list, rows: list, col_widths=None) -> Table:
    table = Table(
        [headers] + rows,
        colWidths=col_widths,
        repeatRows=1,
        hAlign="LEFT",
    )

    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("LEADING", (0, 0), (-1, -1), 11),
        ("GRID", (0, 0), (-1, -1), 0.35, BORDER),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [
            colors.white,
            LIGHT_GREY,
        ]),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))

    return table


def _metric_table(summary: dict) -> Table:
    metrics = [
        ("Total Rows", _format_number(summary.get("total_rows"))),
        ("Total Columns", _format_number(summary.get("total_columns"))),
        ("Duplicate Rows", _format_number(summary.get("duplicate_rows"))),
        ("Missing Values", _format_number(summary.get("missing_values"))),
    ]

    data = [[
        Paragraph(
            f"<b>{_safe(label)}</b><br/>{_safe(value)}",
            ParagraphStyle(
                "Metric",
                fontName="Helvetica",
                fontSize=9,
                leading=15,
                textColor=NAVY,
                alignment=TA_CENTER,
            ),
        )
        for label, value in metrics
    ]]

    table = Table(data, colWidths=[43 * mm] * 4)

    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), LIGHT_BLUE),
        ("BOX", (0, 0), (-1, -1), 0.6, BORDER),
        ("INNERGRID", (0, 0), (-1, -1), 0.4, BORDER),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 12),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 12),
    ]))

    return table


def _histogram_chart(column: str, distribution: dict) -> Drawing | None:
    edges = distribution.get("bin_edges", [])
    frequencies = distribution.get("frequencies", [])

    if not frequencies or len(edges) != len(frequencies) + 1:
        return None

    values = []

    for frequency in frequencies:
        try:
            values.append(max(0, int(frequency)))
        except (TypeError, ValueError):
            values.append(0)

    if not any(values):
        return None

    width = 170 * mm
    height = 72 * mm

    drawing = Drawing(width, height)

    left = 12 * mm
    right = 5 * mm
    bottom = 17 * mm
    top = 9 * mm

    plot_width = width - left - right
    plot_height = height - bottom - top

    maximum = max(values) or 1
    bar_width = plot_width / len(values)

    drawing.add(Line(
        left,
        bottom,
        width - right,
        bottom,
        strokeColor=BORDER,
        strokeWidth=0.8,
    ))

    drawing.add(Line(
        left,
        bottom,
        left,
        height - top,
        strokeColor=BORDER,
        strokeWidth=0.8,
    ))

    for index, value in enumerate(values):
        bar_height = (value / maximum) * plot_height

        drawing.add(Rect(
            left + index * bar_width + 1,
            bottom,
            max(1, bar_width - 2),
            bar_height,
            fillColor=CHART_BLUE,
            strokeColor=None,
        ))

        if len(values) <= 10:
            start = edges[index]
            end = edges[index + 1]

            label = (
                f"{_short_number(start)}-"
                f"{_short_number(end)}"
            )

            drawing.add(String(
                left + index * bar_width + bar_width / 2,
                bottom - 9,
                label,
                fontName="Helvetica",
                fontSize=5.5,
                textAnchor="middle",
                fillColor=DARK_GREY,
            ))

    drawing.add(String(
        left,
        height - 5,
        f"Maximum frequency: {_format_number(maximum)}",
        fontName="Helvetica",
        fontSize=7,
        fillColor=DARK_GREY,
    ))

    return drawing


def _categorical_chart(column: str, distribution: list) -> Drawing | None:
    if not distribution:
        return None

    items = []

    for item in distribution[:8]:
        if not isinstance(item, dict):
            continue

        try:
            count = max(0, int(item.get("count", 0)))
        except (TypeError, ValueError):
            continue

        items.append((
            str(item.get("value", "Unknown")),
            count,
        ))

    if not items or not any(count for _, count in items):
        return None

    width = 170 * mm
    row_height = 17
    height = max(42 * mm, (len(items) * row_height + 35) * 0.75)

    drawing = Drawing(width, height)

    label_width = 48 * mm
    value_width = 15 * mm
    bar_left = label_width
    bar_width = width - label_width - value_width - 8 * mm

    maximum = max(count for _, count in items) or 1

    for index, (label, count) in enumerate(items):
        y = height - 18 - (index * row_height)

        display_label = label

        if len(display_label) > 24:
            display_label = display_label[:21] + "..."

        drawing.add(String(
            0,
            y,
            display_label,
            fontName="Helvetica",
            fontSize=7,
            fillColor=DARK_GREY,
        ))

        drawing.add(Rect(
            bar_left,
            y - 2,
            bar_width,
            8,
            fillColor=LIGHT_GREY,
            strokeColor=None,
        ))

        drawing.add(Rect(
            bar_left,
            y - 2,
            max(0.5, (count / maximum) * bar_width),
            8,
            fillColor=CHART_BLUE,
            strokeColor=None,
        ))

        drawing.add(String(
            width - value_width,
            y,
            _short_number(count),
            fontName="Helvetica",
            fontSize=7,
            fillColor=NAVY,
        ))

    return drawing


def _add_distribution_charts(story: list, analysis: dict, styles: dict):
    distributions = analysis.get("distributions") or {}

    numerical = distributions.get("numerical") or {}
    categorical = distributions.get("categorical") or {}

    charts_added = 0
    max_charts_per_type = 4

    numerical_items = list(numerical.items())[:max_charts_per_type]
    categorical_items = list(categorical.items())[:max_charts_per_type]

    for column, distribution in numerical_items:
        if not isinstance(distribution, dict):
            continue

        chart = _histogram_chart(column, distribution)

        if chart is None:
            continue

        if charts_added == 0:
            story.extend(_section("Data Visualizations", styles))

        story.append(
            Paragraph(
                f"<b>{_safe(column)}</b> — Numerical Distribution",
                styles["Body"],
            )
        )
        story.append(chart)
        story.append(Spacer(1, 4 * mm))

        charts_added += 1

    for column, distribution in categorical_items:
        if not isinstance(distribution, list):
            continue

        chart = _categorical_chart(column, distribution)

        if chart is None:
            continue

        if charts_added == 0:
            story.extend(_section("Data Visualizations", styles))

        story.append(
            Paragraph(
                f"<b>{_safe(column)}</b> — Category Frequency",
                styles["Body"],
            )
        )
        story.append(chart)
        story.append(Spacer(1, 4 * mm))

        charts_added += 1


def _draw_page(canvas, document):
    canvas.saveState()

    width, height = A4

    canvas.setStrokeColor(BORDER)
    canvas.setLineWidth(0.5)
    canvas.line(18 * mm, 15 * mm, width - 18 * mm, 15 * mm)

    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(DARK_GREY)

    canvas.drawString(
        18 * mm,
        10 * mm,
        "DataMind AI | Automated Data Analysis Report",
    )

    canvas.drawRightString(
        width - 18 * mm,
        10 * mm,
        f"Page {document.page}",
    )

    canvas.restoreState()


def generate_pdf_report(
    analysis: dict,
    insights: dict,
    dataset_filename: str,
    options: dict | None = None,
) -> bytes:
    """Generate a professional PDF report with analytical charts."""

    options = options or {}
    insights = insights or {}
    analysis = analysis or {}

    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=20 * mm,
        bottomMargin=22 * mm,
        title="DataMind AI Analysis Report",
        author="DataMind AI",
    )

    base_styles = getSampleStyleSheet()

    styles = {
        "Title": ParagraphStyle(
            "ReportTitle",
            parent=base_styles["Title"],
            fontName="Helvetica-Bold",
            fontSize=23,
            leading=29,
            textColor=NAVY,
            alignment=TA_LEFT,
            spaceAfter=5 * mm,
        ),
        "Subtitle": ParagraphStyle(
            "ReportSubtitle",
            parent=base_styles["Normal"],
            fontSize=10,
            leading=15,
            textColor=DARK_GREY,
            alignment=TA_LEFT,
        ),
        "SectionHeading": ParagraphStyle(
            "SectionHeading",
            parent=base_styles["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=13,
            leading=17,
            textColor=NAVY,
            spaceBefore=3 * mm,
            spaceAfter=2 * mm,
            keepWithNext=True,
        ),
        "Body": ParagraphStyle(
            "ReportBody",
            parent=base_styles["BodyText"],
            fontSize=9,
            leading=14,
            textColor=DARK_GREY,
            spaceAfter=3 * mm,
        ),
        "Small": ParagraphStyle(
            "ReportSmall",
            parent=base_styles["BodyText"],
            fontSize=8,
            leading=11,
            textColor=DARK_GREY,
        ),
    }

    story = []

    story.append(Paragraph("DataMind AI", styles["Title"]))
    story.append(
        Paragraph("Automated Data Analysis Report", styles["Subtitle"])
    )
    story.append(Spacer(1, 2 * mm))
    story.append(
        Paragraph(
            f"Dataset: <b>{_safe(dataset_filename)}</b>",
            styles["Body"],
        )
    )

    summary = analysis.get("dataset_summary", {})

    if options.get("include_ai_insights", True):
        story.extend(_section("Executive Summary", styles))

        executive_summary = insights.get(
            "executive_summary",
            "AI-generated executive summary was not included.",
        )

        story.append(
            Paragraph(_safe(executive_summary), styles["Body"])
        )

    story.extend(_section("Dataset Overview", styles))
    story.append(_metric_table(summary))

    if options.get("include_statistics", True):
        statistics = analysis.get("statistics", {})

        if statistics:
            story.extend(_section("Numerical Statistics", styles))

            rows = []

            for column, values in statistics.items():
                if not isinstance(values, dict):
                    continue

                rows.append([
                    Paragraph(_safe(column), styles["Small"]),
                    _format_number(values.get("count")),
                    _format_number(values.get("mean")),
                    _format_number(values.get("median")),
                    _format_number(values.get("minimum")),
                    _format_number(values.get("maximum")),
                    _format_number(values.get("std_dev")),
                ])

            if rows:
                story.append(_make_table(
                    [
                        "Column",
                        "Count",
                        "Mean",
                        "Median",
                        "Minimum",
                        "Maximum",
                        "Std. Dev.",
                    ],
                    rows,
                    [
                        29 * mm,
                        19 * mm,
                        24 * mm,
                        24 * mm,
                        24 * mm,
                        24 * mm,
                        24 * mm,
                    ],
                ))

    if options.get("include_business_metrics", True):
        business_metrics = analysis.get("business_metrics", {})
        overall = business_metrics.get("overall", {})

        if overall:
            story.extend(_section("Business Metrics", styles))

            rows = [
                [
                    Paragraph(
                        _safe(key.replace("_", " ").title()),
                        styles["Small"],
                    ),
                    _format_number(value),
                ]
                for key, value in overall.items()
                if not isinstance(value, (dict, list))
            ]

            if rows:
                story.append(_make_table(
                    ["Metric", "Calculated Value"],
                    rows,
                    [75 * mm, 95 * mm],
                ))

    if options.get("include_ai_insights", True) and insights.get("key_insights"):
        story.extend(_section("Key Insights", styles))

        for index, item in enumerate(insights["key_insights"], 1):
            content = [
                Paragraph(
                    f"<b>{index}. {_safe(item.get('title'))}</b>",
                    styles["Body"],
                ),
                Paragraph(
                    f"<b>Observation:</b> {_safe(item.get('observation'))}",
                    styles["Body"],
                ),
                Paragraph(
                    f"<b>Business impact:</b> "
                    f"{_safe(item.get('business_impact'))}",
                    styles["Body"],
                ),
            ]

            story.append(KeepTogether(content))

    if (
        options.get("include_recommendations", True)
        and insights.get("recommendations")
    ):
        story.extend(_section("Recommendations", styles))

        recommendation_rows = []

        for item in insights["recommendations"]:
            recommendation_rows.append([
                _safe(item.get("priority", "").upper()),
                Paragraph(_safe(item.get("action")), styles["Small"]),
                Paragraph(_safe(item.get("reason")), styles["Small"]),
                Paragraph(
                    _safe(item.get("suggested_action")),
                    styles["Small"],
                ),
            ])

        story.append(_make_table(
            ["Priority", "Action", "Reason", "Suggested Next Step"],
            recommendation_rows,
            [19 * mm, 45 * mm, 50 * mm, 56 * mm],
        ))

    if options.get("include_data_quality", True):
        notes = insights.get("data_quality_notes", [])

        if notes or analysis.get("findings"):
            story.extend(_section("Data Quality Observations", styles))

            for note in notes:
                story.append(
                    Paragraph(f"&#8226; {_safe(note)}", styles["Body"])
                )

            for finding in analysis.get("findings", [])[:15]:
                story.append(
                    Paragraph(
                        f"&#8226; {_safe(finding.get('message'))}",
                        styles["Body"],
                    )
                )

    _add_distribution_charts(story, analysis, styles)

    story.append(Spacer(1, 8 * mm))
    story.append(
        Paragraph(
            "This report is based on calculated dataset analytics. "
            "Business interpretations and recommendations should be "
            "reviewed in the context of additional operational information.",
            styles["Small"],
        )
    )

    document.build(
        story,
        onFirstPage=_draw_page,
        onLaterPages=_draw_page,
    )

    return buffer.getvalue()
