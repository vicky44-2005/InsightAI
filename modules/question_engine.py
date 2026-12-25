
import json
import re
import pandas as pd

from modules.gemini_engine import generate_content_with_retry


def get_dataset_schema(data):
    schema = []

    for column in data.columns:
        series = data[column]

        schema.append({
            "column": str(column),
            "data_type": str(series.dtype),
            "non_empty_values": int(series.notna().sum()),
            "sample_values": [
                str(value) for value in series.dropna().unique()[:15]
            ]
        })

    return schema


def get_local_answer(data, question):
    q = question.lower().strip()

    # Detect the requested number of rows
    row_match = re.search(r"\b(\d+)\b", q)
    number = int(row_match.group(1)) if row_match else 5
    number = max(1, min(number, 50))

    row_words = [
        "row", "rows", "record", "records",
        "entries", "entry", "data"
    ]

    has_row_request = any(word in q for word in row_words)

    # --------------------------------------------------
    # MIDDLE ROWS
    # --------------------------------------------------
    if has_row_request and any(word in q for word in [
        "middle", "mid", "center", "centre"
    ]):
        total_rows = len(data)

        if total_rows == 0:
            return "The dataset is empty."

        number = min(number, total_rows)

        start = (total_rows - number) // 2
        end = start + number

        middle_data = data.iloc[start:end].copy()

        return {
            "type": "dataframe",
            "data": middle_data,
            "message": (
                f"Showing the middle {len(middle_data)} rows "
                f"(rows {start + 1} to {end} of {total_rows})."
            )
        }

    # --------------------------------------------------
    # FIRST ROWS
    # --------------------------------------------------
    if any(word in q for word in [
        "first", "top", "beginning", "start", "initial"
    ]) and has_row_request:

        result = data.head(number).copy()

        return {
            "type": "dataframe",
            "data": result,
            "message": f"Showing the first {len(result)} rows."
        }

    # --------------------------------------------------
    # LAST ROWS
    # --------------------------------------------------
    if any(word in q for word in [
        "last", "bottom", "latest", "ending", "end"
    ]) and has_row_request:

        result = data.tail(number).copy()

        return {
            "type": "dataframe",
            "data": result,
            "message": f"Showing the last {len(result)} rows."
        }

    # --------------------------------------------------
    # ROW COUNT
    # --------------------------------------------------
    if any(phrase in q for phrase in [
        "how many rows",
        "number of rows",
        "row count",
        "total rows",
        "total records",
        "how many records",
        "record count"
    ]):
        return f"The dataset contains {len(data):,} rows."

    # --------------------------------------------------
    # COLUMN COUNT
    # --------------------------------------------------
    if any(phrase in q for phrase in [
        "how many columns",
        "number of columns",
        "column count",
        "total columns"
    ]):
        return f"The dataset contains {len(data.columns)} columns."

    # --------------------------------------------------
    # SUMMARY
    # --------------------------------------------------
    if "summary" in q or "describe" in q:
        return data.describe(include="all").to_string()

    # --------------------------------------------------
    # MISSING VALUES
    # --------------------------------------------------
    if "missing values" in q or "null values" in q:
        return data.isnull().sum().to_string()

    # --------------------------------------------------
    # VIP CUSTOMER ANALYSIS
    # --------------------------------------------------
    if "vip" in q:

        vip_column = next(
            (
                col for col in data.columns
                if data[col].astype(str).str.contains(
                    "VIP", case=False, na=False
                ).any()
            ),
            None
        )

        if vip_column is None:
            return "No VIP category was found in the dataset."

        vip_data = data[
            data[vip_column].astype(str).str.contains(
                "VIP", case=False, na=False
            )
        ]

        location_col = next(
            (
                col for col in data.columns
                if any(word in str(col).lower()
                       for word in ["region", "country", "state"])
            ),
            None
        )

        if location_col is None:
            return "No country, region or state column was found."

        counts = vip_data[location_col].value_counts()

        if counts.empty:
            return "No location information is available for VIP customers."

        return (
            f"VIP customers by {location_col}:\n"
            f"{counts.to_string()}\n\n"
            f"Highest concentration: {counts.index[0]} "
            f"({counts.iloc[0]} VIP customers)."
        )

    # --------------------------------------------------
    # REGION / COUNTRY / STATE ANALYSIS
    # --------------------------------------------------
    if any(word in q for word in ["region", "country", "state"]) and any(
        word in q for word in [
            "volume", "customer", "highest", "concentration", "most"
        ]
    ):

        location_col = next(
            (
                col for col in data.columns
                if any(word in str(col).lower()
                       for word in ["region", "country", "state"])
                and (
                    ("country" in q and "country" in str(col).lower())
                    or ("region" in q and "region" in str(col).lower())
                    or ("state" in q and "state" in str(col).lower())
                )
            ),
            None
        )

        if location_col is not None:

            counts = data[location_col].value_counts()

            if not counts.empty:
                return (
                    f"Customer volume by {location_col}:\n"
                    f"{counts.to_string()}\n\n"
                    f"Highest: {counts.index[0]} "
                    f"with {counts.iloc[0]} records."
                )

    # --------------------------------------------------
    # GENDER DISTRIBUTION
    # --------------------------------------------------
    if any(word in q for word in [
        "gender", "breakdown", "distribution"
    ]):

        target_col = next(
            (
                col for col in data.columns
                if "gender" in str(col).lower()
            ),
            None
        )

        if target_col is not None:

            counts = data[target_col].value_counts()
            percentages = data[target_col].value_counts(
                normalize=True
            ) * 100

            result = pd.DataFrame({
                "Count": counts,
                "Percentage": percentages.round(2)
            })

            return {
                "type": "dataframe",
                "data": result.reset_index(),
                "message": f"Breakdown of {target_col}"
            }

    return None


def understand_question(data, question):
    schema = get_dataset_schema(data)

    # Smaller sample to reduce unnecessary prompt size
    sample = data.head(10).to_csv(index=False)

    prompt = f"""
You are the question understanding engine of InsightAI.

Convert the user's question into a structured JSON analysis plan.

The dataset can be about any subject.
Use only actual column names from the schema.
Understand natural language, synonyms and spelling mistakes.

Available operations:
summary, count, average, sum, minimum, maximum,
median, mode, unique, missing, top, bottom, filter,
group_count, group_average, group_sum, correlation.

Return only valid JSON using this structure:

{{
    "tasks": [
        {{
            "operation": "average",
            "column": "actual_column_name",
            "columns": [],
            "group_by": null,
            "filters": [],
            "limit": 5
        }}
    ]
}}

Filter structure:
{{"column": "actual_column_name", "operator": "contains", "value": "VIP"}}

Supported filter operators:
equals, not_equals, contains, not_contains,
greater_than, greater_equal, less_than, less_equal, in.

Rules:
- Numeric operations require a numeric column.
- Top and bottom require a column and limit.
- group_count requires group_by.
- group_average and group_sum require column and group_by.
- Correlation requires at least two numeric columns.
- Use multiple tasks for multiple questions.
- Do not invent columns.
- Return an empty tasks list if the dataset cannot answer the question.

Dataset rows: {len(data)}
Dataset columns: {len(data.columns)}

Schema:
{json.dumps(schema, indent=2)}

Sample:
{sample}

User question:
{question}
"""

    response = generate_content_with_retry(
        contents=prompt,
        config={
            "temperature": 0,
            "max_output_tokens": 1500,
            "response_mime_type": "application/json"
        }
    )

    if not response.text:
        raise ValueError("The AI question planner returned an empty response.")

    result = json.loads(response.text)

    if not isinstance(result, dict):
        raise ValueError("Invalid analysis plan returned by AI.")

    tasks = result.get("tasks", [])

    if not isinstance(tasks, list):
        raise ValueError("Invalid tasks returned by AI.")

    return tasks


def apply_filters(data, filters):
    filtered = data.copy()

    if not isinstance(filters, list):
        return filtered

    for condition in filters:

        if not isinstance(condition, dict):
            continue

        column = condition.get("column")
        operator = condition.get("operator")
        value = condition.get("value")

        if column not in filtered.columns:
            raise ValueError(f"Column '{column}' does not exist.")

        series = filtered[column]

        if operator == "contains":
            mask = series.astype(str).str.contains(
                re.escape(str(value)),
                case=False,
                na=False
            )

        elif operator == "not_contains":
            mask = ~series.astype(str).str.contains(
                re.escape(str(value)),
                case=False,
                na=False
            )

        elif operator == "equals":
            mask = series.astype(str).str.lower() == str(value).lower()

        elif operator == "not_equals":
            mask = series.astype(str).str.lower() != str(value).lower()

        elif operator in (
            "greater_than", "greater_equal", "less_than", "less_equal"
        ):

            numeric_series = pd.to_numeric(series, errors="coerce")
            numeric_value = float(value)

            if operator == "greater_than":
                mask = numeric_series > numeric_value

            elif operator == "greater_equal":
                mask = numeric_series >= numeric_value

            elif operator == "less_than":
                mask = numeric_series < numeric_value

            else:
                mask = numeric_series <= numeric_value

        elif operator == "in":

            values = value if isinstance(value, list) else [value]

            mask = series.astype(str).str.lower().isin(
                [str(item).lower() for item in values]
            )

        else:
            raise ValueError(f"Unsupported filter operator: {operator}")

        filtered = filtered[mask]

    return filtered


def execute_task(data, task):
    operation = task.get("operation")
    column = task.get("column")
    columns = task.get("columns") or []
    group_by = task.get("group_by")

    limit = task.get("limit", 5)

    if not isinstance(limit, int):
        limit = 5

    limit = max(1, min(limit, 50))

    filtered = apply_filters(data, task.get("filters", []))

    # COUNT
    if operation == "count":
        return f"Number of records: {len(filtered)}"

    # SUMMARY
    if operation == "summary":
        return filtered.describe(include="all").to_string()

    # MISSING VALUES
    if operation == "missing":

        if column:
            if column not in filtered.columns:
                raise ValueError(f"Unknown column: {column}")

            return (
                f"Missing values in {column}: "
                f"{filtered[column].isna().sum()}"
            )

        return filtered.isnull().sum().to_string()

    # FILTER
    if operation == "filter":
        return {
            "type": "dataframe",
            "data": filtered.head(limit).copy(),
            "message": f"Showing {min(limit, len(filtered))} matching records."
        }

    # UNIQUE
    if operation == "unique":

        if column:
            if column not in filtered.columns:
                raise ValueError(f"Unknown column: {column}")

            values = filtered[column].dropna().unique()

            return (
                f"Unique values in {column} ({len(values)} total):\n"
                + ", ".join(map(str, values[:50]))
            )

        return filtered.nunique().to_string()

    # NUMERIC OPERATIONS
    if operation in (
        "average", "sum", "minimum", "maximum", "median", "mode"
    ):

        if column not in filtered.columns:
            raise ValueError(f"Unknown column: {column}")

        if operation == "mode":

            values = filtered[column].mode()

            if values.empty:
                return f"No mode available for {column}."

            return (
                f"Most frequent value in {column}: "
                f"{', '.join(map(str, values.tolist()))}"
            )

        values = pd.to_numeric(
            filtered[column],
            errors="coerce"
        ).dropna()

        if values.empty:
            return f"No valid numeric values found in {column}."

        operations = {
            "average": (values.mean, "Average"),
            "sum": (values.sum, "Total"),
            "minimum": (values.min, "Minimum"),
            "maximum": (values.max, "Maximum"),
            "median": (values.median, "Median")
        }

        function, label = operations[operation]

        return f"{label} of {column}: {function():,.2f}"

    # TOP / BOTTOM
    if operation in ("top", "bottom"):

        if column not in filtered.columns:
            raise ValueError(f"Unknown column: {column}")

        sorted_data = filtered.copy()

        numeric_values = pd.to_numeric(
            sorted_data[column],
            errors="coerce"
        )

        if numeric_values.notna().any():
            sorted_data[column] = numeric_values

        sorted_data = sorted_data.dropna(subset=[column])

        result = sorted_data.sort_values(
            by=column,
            ascending=(operation == "bottom")
        ).head(limit)

        return {
            "type": "dataframe",
            "data": result,
            "message": f"Showing {len(result)} records."
        }

    # GROUPED OPERATIONS
    if operation in ("group_count", "group_average", "group_sum"):

        if group_by not in filtered.columns:
            raise ValueError(f"Unknown grouping column: {group_by}")

        if operation == "group_count":

            result = (
                filtered[group_by]
                .value_counts(dropna=False)
                .rename_axis(group_by)
                .reset_index(name="count")
            )

        else:

            if column not in filtered.columns:
                raise ValueError(f"Unknown column: {column}")

            temp = filtered[[group_by, column]].copy()

            temp[column] = pd.to_numeric(
                temp[column],
                errors="coerce"
            )

            temp = temp.dropna(subset=[column])

            if temp.empty:
                return "No valid numeric data available for grouping."

            if operation == "group_average":

                result = (
                    temp.groupby(group_by, dropna=False)[column]
                    .mean()
                    .reset_index(name="average")
                )

            else:

                result = (
                    temp.groupby(group_by, dropna=False)[column]
                    .sum()
                    .reset_index(name="total")
                )

            result = result.sort_values(
                result.columns[-1],
                ascending=False
            )

        return {
            "type": "dataframe",
            "data": result.head(limit),
            "message": "Grouped analysis results."
        }

    # CORRELATION
    if operation == "correlation":

        if not isinstance(columns, list) or len(columns) < 2:
            return "At least two columns are required for correlation."

        for name in columns:
            if name not in filtered.columns:
                raise ValueError(f"Unknown column: {name}")

        numeric_data = filtered[columns].apply(
            pd.to_numeric,
            errors="coerce"
        )

        if len(numeric_data.dropna()) < 2:
            return "Not enough valid records to calculate correlation."

        return numeric_data.corr().to_string()

    return "This operation is not supported."


def answer_question(data, question):

    if data is None or data.empty:
        raise ValueError("The selected dataset is empty.")

    if not question or not question.strip():
        raise ValueError("Please enter a question.")

    # --------------------------------------------------
    # STEP 1: HANDLE SIMPLE QUESTIONS LOCALLY
    # --------------------------------------------------
    local_answer = get_local_answer(data, question)

    if local_answer is not None:
        return local_answer

    # --------------------------------------------------
    # STEP 2: USE AI FOR MORE COMPLEX QUESTIONS
    # --------------------------------------------------
    tasks = understand_question(data, question)

    if not tasks:
        return (
            "I could not identify the information needed to answer "
            "this question from the uploaded dataset. "
            "Please try rephrasing your question."
        )

    results = []

    for index, task in enumerate(tasks, start=1):

        if not isinstance(task, dict):
            continue

        result = execute_task(data, task)

        if isinstance(result, dict) and result.get("type") == "dataframe":

            results.append({
                "type": "dataframe",
                "data": result["data"],
                "message": result.get(
                    "message",
                    "Analysis results"
                )
            })

        else:

            results.append({
                "type": "text",
                "content": (
                    f"**Analysis {index}: "
                    f"{task.get('operation', 'Result')}**\n\n"
                    f"{result}"
                )
            })

    return {
        "type": "mixed",
        "results": results
    }
