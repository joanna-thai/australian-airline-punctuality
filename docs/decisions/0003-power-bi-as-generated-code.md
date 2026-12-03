# ADR 0003: Generate the Power BI project from code

**Status:** accepted (2026-12-03)

**Context.** Power BI Desktop is Windows-only and `.pbix` files are binary, so they don't
diff in git and agents cannot edit them. The development machine is macOS.

**Decision.** Use the Power BI Project format (PBIP, generally available) with a TMDL
semantic model and a PBIR report, **generated** by `src/groundtruth/powerbi.py`. Table
columns are read from the exported Parquet marts; measures and pages are declared in Python.

**Consequences.** The model cannot drift from the dbt contract. Every change is a readable
diff. CI validates all PBIR JSON against Microsoft's published schemas, and pytest checks
that every visual field, DAX reference and relationship resolves. Opening the report in
Desktop still needs Windows; this is stated wherever the report is mentioned.
