
from io import BytesIO

from openpyxl import Workbook
from openpyxl.styles import (
    Font,
    PatternFill,
    Border,
    Side,
    Alignment,
)
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo
from openpyxl.chart import BarChart, Reference


NAVY = "172B4D"
BLUE = "315E91"
LIGHT_BLUE = "EAF1F8"
LIGHT_GREY = "F3F5F7"
WHITE = "FFFFFF"
BORDER = "D8DEE7"

MAX_CHARTS_PER_TYPE = 4


def _safe_value(value):
    """Convert values into Excel-compatible values."""
    if value is None:
        return None

    if isinstance(value, (str, int, float, bool)):
        return value

    return str(value)


def _format_sheet(ws, widths=None):
    """Apply consistent professional formatting."""

    ws.freeze_panes = "A2"
    ws.sheet_view.showGridLines = False

    for cell in ws[1]:
        cell.fill = PatternFill("solid", fgColor=NAVY)
        cell.font = Font(
            name="Aptos",
            bold=True,
            color=WHITE,
            size=10,
        )
        cell.alignment = Alignment(
            horizontal="left",
            vertical="center",
            wrap_text=True,
        )

    ws.row_dimensions[1].height = 25

    thin_border = Border(
        bottom=Side(style="thin", color=BORDER)
    )

    for row in ws.iter_rows(min_row=2):
        for cell in row:
            cell.font = Font(name="Aptos", size=10)
            cell.alignment = Alignment(
                vertical="top",
                wrap_text=True,
            )
            cell.border = thin_border

            if cell.row % 2 == 0:
                cell.fill = PatternFill(
                    "solid",
                    fgColor=LIGHT_GREY,
                )

    if widths:
        for column, width in widths.items():
            ws.column_dimensions[column].width = width
    else:
        for column_cells in ws.columns:
            column_letter = get_column_letter(
                column_cells[0].column
            )

            max_length = max(
                (
                    len(str(cell.value))
                    for cell in column_cells
                    if cell.value is not None
                ),
                default=10,
            )

            ws.column_dimensions[column_letter].width = min(
                max(max_length + 3, 14),
                45,
            )

    ws.auto_filter.ref = ws.dimensions


def _add_sheet_table(ws, table_name):
    """Add Excel table styling when the sheet has data rows."""

    if ws.max_row < 2 or ws.max_column < 1:
        return

    table = Table(
        displayName=table_name,
        ref=ws.dimensions,
    )

    table.tableStyleInfo = TableStyleInfo(
        name="TableStyleMedium2",
        showFirstColumn=False,
        showLastColumn=False,
        showRowStripes=True,
        showColumnStripes=False,
    )

    ws.add_table(table)


def _add_records_sheet(wb, title, headers, rows, widths=None):
    ws = wb.create_sheet(title)
    ws.append(headers)

    for row in rows:
        ws.append([_safe_value(value) for value in row])

    _format_sheet(ws, widths)
    _add_sheet_table(ws, f"Table_{len(wb.sheetnames)}")

    return ws


def _shorten_label(value, limit=35):
    value = str(value)

    if len(value) > limit:
        return value[:limit - 3] + "..."

    return value


def _style_block_header(ws, row, start_col, end_col):
    for col in range(start_col, end_col + 1):
        cell = ws.cell(row=row, column=col)
        cell.fill = PatternFill("solid", fgColor=NAVY)
        cell.font = Font(bold=True, color=WHITE, name="Aptos")
        cell.alignment = Alignment(wrap_text=True)


def _build_chart_data_and_visualizations(wb, analysis):
    """
    Create a dedicated chart-data sheet and native Excel charts.

    Distribution data is reused from the existing DuckDB analysis.
    No additional dataset scans are performed.
    """

    distributions = analysis.get("distributions") or {}

    numerical = distributions.get("numerical") or {}
    categorical = distributions.get("categorical") or {}

    chart_data = wb.create_sheet("Chart Data")
    chart_data.sheet_view.showGridLines = False
    chart_data.freeze_panes = "A2"

    chart_data.append([
        "DATAMIND AI - CHART SOURCE DATA",
        "Values used by the report visualizations",
    ])

    chart_data.merge_cells("A1:F1")
    chart_data["A1"].font = Font(
        name="Aptos Display",
        size=14,
        bold=True,
        color=WHITE,
    )
    chart_data["A1"].fill = PatternFill(
        "solid",
        fgColor=NAVY,
    )
    chart_data.row_dimensions[1].height = 30

    chart_data.column_dimensions["A"].width = 32
    chart_data.column_dimensions["B"].width = 20
    chart_data.column_dimensions["C"].width = 18

    visualizations = wb.create_sheet("Visualizations")
    visualizations.sheet_view.showGridLines = False

    visualizations["A1"] = "DATAMIND AI - DATA VISUALIZATIONS"
    visualizations["A1"].font = Font(
        name="Aptos Display",
        size=16,
        bold=True,
        color=WHITE,
    )
    visualizations["A1"].fill = PatternFill(
        "solid",
        fgColor=NAVY,
    )
    visualizations.merge_cells("A1:Q1")
    visualizations.row_dimensions[1].height = 32

    chart_data_row = 3
    chart_count = 0
    chart_positions = [
        "A3",
        "J3",
        "A21",
        "J21",
        "A39",
        "J39",
        "A57",
        "J57",
    ]

    def add_chart(
        title,
        headers,
        rows,
        category_title,
        value_title,
        chart_position,
    ):
        nonlocal chart_data_row, chart_count

        if not rows:
            return

        start_row = chart_data_row

        chart_data.cell(
            row=start_row,
            column=1,
            value=title,
        )

        chart_data.cell(
            row=start_row + 1,
            column=1,
            value=headers[0],
        )
        chart_data.cell(
            row=start_row + 1,
            column=2,
            value=headers[1],
        )

        if len(headers) > 2:
            chart_data.cell(
                row=start_row + 1,
                column=3,
                value=headers[2],
            )

        _style_block_header(
            chart_data,
            start_row + 1,
            1,
            len(headers),
        )

        for index, row in enumerate(rows, start=start_row + 2):
            for col_index, value in enumerate(row, start=1):
                chart_data.cell(
                    row=index,
                    column=col_index,
                    value=_safe_value(value),
                )

        end_row = start_row + 1 + len(rows)

        chart = BarChart()
        chart.type = "col"
        chart.style = 10
        chart.title = title
        chart.y_axis.title = value_title
        chart.x_axis.title = category_title
        chart.height = 8
        chart.width = 15
        chart.legend = None
        chart.gapWidth = 45

        data = Reference(
            chart_data,
            min_col=2,
            min_row=start_row + 1,
            max_row=end_row,
        )

        categories = Reference(
            chart_data,
            min_col=1,
            min_row=start_row + 2,
            max_row=end_row,
        )

        chart.add_data(data, titles_from_data=True)
        chart.set_categories(categories)

        chart_data.cell(
            row=start_row,
            column=1,
        ).font = Font(
            bold=True,
            color=NAVY,
            size=11,
        )

        visualizations.add_chart(
            chart,
            chart_position,
        )

        chart_count += 1
        chart_data_row = end_row + 4

    # Numerical histograms
    for column, distribution in list(numerical.items())[
        :MAX_CHARTS_PER_TYPE
    ]:
        if not isinstance(distribution, dict):
            continue

        edges = distribution.get("bin_edges", [])
        frequencies = distribution.get("frequencies", [])

        if (
            not frequencies
            or len(edges) != len(frequencies) + 1
        ):
            continue

        rows = []

        for index, frequency in enumerate(frequencies):
            try:
                frequency = max(0, int(frequency))
            except (TypeError, ValueError):
                continue

            start = edges[index]
            end = edges[index + 1]

            label = (
                f"{start} - {end}"
            )

            rows.append([
                _shorten_label(label),
                frequency,
            ])

        if not rows or not any(row[1] for row in rows):
            continue

        add_chart(
            title=f"{column} - Numerical Distribution",
            headers=["Bin Range", "Frequency"],
            rows=rows,
            category_title="Value Range",
            value_title="Frequency",
            chart_position=chart_positions[chart_count]
            if chart_count < len(chart_positions)
            else f"A{75 + chart_count * 18}",
        )

    # Categorical frequency charts
    for column, distribution in list(categorical.items())[
        :MAX_CHARTS_PER_TYPE
    ]:
        if not isinstance(distribution, list):
            continue

        rows = []

        for item in distribution[:10]:
            if not isinstance(item, dict):
                continue

            try:
                count = max(0, int(item.get("count", 0)))
                percentage = float(item.get("percentage", 0) or 0)
            except (TypeError, ValueError):
                continue

            rows.append([
                _shorten_label(item.get("value", "Unknown")),
                count,
                percentage,
            ])

        if not rows or not any(row[1] for row in rows):
            continue

        add_chart(
            title=f"{column} - Category Frequency",
            headers=["Category", "Frequency", "Percentage"],
            rows=rows,
            category_title="Category",
            value_title="Frequency",
            chart_position=chart_positions[chart_count]
            if chart_count < len(chart_positions)
            else f"A{75 + chart_count * 18}",
        )

    if chart_count == 0:
        visualizations["A3"] = (
            "No numerical or categorical distribution data "
            "was available for chart generation."
        )
        visualizations["A3"].font = Font(
            name="Aptos",
            size=10,
            color="475467",
        )

        chart_data["A3"] = (
            "No chart distribution data was available."
        )

    _format_sheet(chart_data)

    visualizations.column_dimensions["A"].width = 18
    visualizations.column_dimensions["J"].width = 18

    return chart_count



def _secure_workbook_cells(wb):
    """Store untrusted formulas as literal text."""

    for worksheet in wb.worksheets:
        for row in worksheet.iter_rows():
            for cell in row:

                if cell.data_type == "f":
                    cell.data_type = "s"

                elif cell.data_type == "e":
                    cell.data_type = "s"


def generate_excel_report(
    analysis: dict,
    insights: dict,
    dataset_filename: str,
    options: dict | None = None,
) -> bytes:
    """Generate a multi-sheet Excel business analysis report."""

    options = options or {}
    insights = insights or {}
    analysis = analysis or {}

    wb = Workbook()

    ws = wb.active
    ws.title = "Summary"
    ws.sheet_view.showGridLines = False

    summary = analysis.get("dataset_summary", {})

    ws.append(["DATAMIND AI - DATA ANALYSIS REPORT"])
    ws.merge_cells("A1:B1")

    ws["A1"].font = Font(
        name="Aptos Display",
        size=16,
        bold=True,
        color=WHITE,
    )
    ws["A1"].fill = PatternFill("solid", fgColor=NAVY)
    ws["A1"].alignment = Alignment(vertical="center")
    ws.row_dimensions[1].height = 32

    executive_summary = (
        insights.get("executive_summary", "Not included")
        if options.get("include_ai_insights", True)
        else "Not included"
    )

    ws.append(["Dataset", dataset_filename])
    ws.append(["Total Rows", summary.get("total_rows")])
    ws.append(["Total Columns", summary.get("total_columns")])
    ws.append(["Duplicate Rows", summary.get("duplicate_rows")])
    ws.append(["Missing Values", summary.get("missing_values")])
    ws.append(["Executive Summary", executive_summary])

    ws["A7"].alignment = Alignment(
        vertical="top",
        wrap_text=True,
    )
    ws["B7"].alignment = Alignment(
        vertical="top",
        wrap_text=True,
    )
    ws.row_dimensions[7].height = 75

    for row in range(2, 8):
        ws.cell(row=row, column=1).font = Font(
            bold=True,
            color=NAVY,
        )
        ws.cell(row=row, column=1).fill = PatternFill(
            "solid",
            fgColor=LIGHT_BLUE,
        )

    for row in ws.iter_rows(
        min_row=2,
        max_row=7,
        min_col=1,
        max_col=2,
    ):
        for cell in row:
            cell.border = Border(
                bottom=Side(style="thin", color=BORDER)
            )
            cell.alignment = Alignment(
                vertical="top",
                wrap_text=True,
            )

    ws.column_dimensions["A"].width = 28
    ws.column_dimensions["B"].width = 90
    ws.freeze_panes = "A2"

    # Column classifications
    column_types = analysis.get("column_types", {})

    classification_rows = []

    for category, columns in column_types.items():
        if not isinstance(columns, list):
            continue

        for column in columns:
            classification_rows.append([
                column,
                category,
            ])

    _add_records_sheet(
        wb,
        "Column Types",
        ["Column", "Classification"],
        classification_rows,
        {"A": 35, "B": 25},
    )

    # Numerical statistics
    if options.get("include_statistics", True):
        statistics_rows = []

        for column, values in analysis.get("statistics", {}).items():
            if not isinstance(values, dict):
                continue

            statistics_rows.append([
                column,
                values.get("count"),
                values.get("mean"),
                values.get("median"),
                values.get("minimum"),
                values.get("maximum"),
                values.get("std_dev"),
                values.get("skewness"),
            ])

        _add_records_sheet(
            wb,
            "Statistics",
            [
                "Column",
                "Count",
                "Mean",
                "Median",
                "Minimum",
                "Maximum",
                "Standard Deviation",
                "Skewness",
            ],
            statistics_rows,
            {"A": 30},
        )

    # Business metrics
    if options.get("include_business_metrics", True):
        business_rows = []

        def flatten_metrics(data, prefix=""):
            if isinstance(data, dict):
                for key, value in data.items():
                    name = f"{prefix}.{key}" if prefix else str(key)
                    flatten_metrics(value, name)

            elif isinstance(data, list):
                for index, value in enumerate(data):
                    name = f"{prefix}[{index}]"
                    flatten_metrics(value, name)

            else:
                business_rows.append([
                    prefix,
                    _safe_value(data),
                ])

        flatten_metrics(analysis.get("business_metrics", {}))

        _add_records_sheet(
            wb,
            "Business Metrics",
            ["Metric", "Value"],
            business_rows,
            {"A": 55, "B": 35},
        )

    # Data quality
    if options.get("include_data_quality", True):
        quality_rows = []

        for finding in analysis.get("findings", []):
            quality_rows.append([
                finding.get("type"),
                finding.get("severity"),
                finding.get("message"),
            ])

        for note in insights.get("data_quality_notes", []):
            quality_rows.append([
                "AI observation",
                "info",
                note,
            ])

        _add_records_sheet(
            wb,
            "Data Quality",
            ["Type", "Severity", "Observation"],
            quality_rows,
            {"A": 22, "B": 16, "C": 100},
        )

    # AI key insights
    if options.get("include_ai_insights", True):
        insight_rows = []

        for item in insights.get("key_insights", []):
            insight_rows.append([
                item.get("title"),
                item.get("observation"),
                item.get("business_impact"),
            ])

        _add_records_sheet(
            wb,
            "AI Insights",
            ["Title", "Observation", "Business Impact"],
            insight_rows,
            {"A": 35, "B": 70, "C": 70},
        )

    # Recommendations
    if options.get("include_recommendations", True):
        recommendation_rows = []

        for item in insights.get("recommendations", []):
            recommendation_rows.append([
                item.get("priority"),
                item.get("action"),
                item.get("reason"),
                item.get("suggested_action"),
            ])

        _add_records_sheet(
            wb,
            "Recommendations",
            [
                "Priority",
                "Action",
                "Reason",
                "Suggested Next Step",
            ],
            recommendation_rows,
            {"A": 16, "B": 45, "C": 65, "D": 75},
        )

    # Datetime analysis
    datetime_analysis = analysis.get("datetime_analysis", {})

    if datetime_analysis:
        datetime_rows = []

        def flatten_datetime(data, prefix=""):
            if isinstance(data, dict):
                for key, value in data.items():
                    name = f"{prefix}.{key}" if prefix else str(key)
                    flatten_datetime(value, name)

            elif isinstance(data, list):
                for index, value in enumerate(data):
                    flatten_datetime(value, f"{prefix}[{index}]")

            else:
                datetime_rows.append([
                    prefix,
                    _safe_value(data),
                ])

        flatten_datetime(datetime_analysis)

        _add_records_sheet(
            wb,
            "Date Analysis",
            ["Metric", "Value"],
            datetime_rows,
            {"A": 55, "B": 45},
        )

    # Outlier analysis
    outlier_rows = []

    for column, values in analysis.get("outliers", {}).items():
        if not isinstance(values, dict):
            continue

        outlier_rows.append([
            column,
            values.get("outlier_count"),
            values.get("outlier_percentage"),
        ])

    if outlier_rows:
        _add_records_sheet(
            wb,
            "Outlier Analysis",
            ["Column", "Outlier Count", "Outlier Percentage"],
            outlier_rows,
            {"A": 35, "B": 22, "C": 28},
        )

    # Correlations
    relationships = analysis.get(
        "correlations", {}
    ).get("strong_relationships", [])

    if relationships:
        correlation_rows = []

        for item in relationships:
            correlation_rows.append([
                item.get("column_1"),
                item.get("column_2"),
                item.get("pearson"),
                item.get("relationship"),
            ])

        _add_records_sheet(
            wb,
            "Correlations",
            [
                "Column 1",
                "Column 2",
                "Pearson Correlation",
                "Relationship",
            ],
            correlation_rows,
            {"A": 30, "B": 30, "C": 25, "D": 25},
        )

    # Native Excel charts and their source data
    _build_chart_data_and_visualizations(wb, analysis)

    # Prevent formula injection in exported cells.
    _secure_workbook_cells(wb)

    buffer = BytesIO()
    wb.save(buffer)

    return buffer.getvalue()
