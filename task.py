## Importing libraries and files
from crewai import Task

from agents import financial_analyst, verifier, investment_advisor, risk_assessor
from tools import read_data_tool, analyze_investment_tool, create_risk_assessment_tool

## Main financial analysis task
financial_analysis_task = Task(
    description=(
        "Read the financial document at the provided path and answer the user's query accurately.\n"
        "User query: {query}\n\n"
        "Steps:\n"
        "1. Use the document reading tool to extract the full content of the financial report.\n"
        "2. Identify the key sections relevant to the query (e.g. revenue, profit, cash flow, outlook).\n"
        "3. Extract specific figures, percentages, and year-over-year comparisons.\n"
        "4. Provide a structured, factual analysis based strictly on the document data.\n"
        "Do NOT fabricate any data not present in the document."
    ),
    expected_output=(
        "A structured, factual financial analysis that directly answers the user's query. "
        "Must include:\n"
        "- Specific numerical figures and percentages cited from the document\n"
        "- Clear section references (e.g. 'From the Financial Summary section...')\n"
        "- Key trends identified from the data\n"
        "- A concise summary answering the original query\n"
        "No fabricated data, no fake URLs, no invented metrics."
    ),
    agent=financial_analyst,
    tools=[read_data_tool],
    async_execution=False,
)

## Investment analysis task
investment_analysis = Task(
    description=(
        "Based on the financial document data, provide objective investment observations.\n"
        "User query: {query}\n\n"
        "Steps:\n"
        "1. Review the revenue, profitability, cash flow, and growth data from the document.\n"
        "2. Identify notable positive and negative financial trends.\n"
        "3. Provide balanced, evidence-based investment observations.\n"
        "4. End with a disclaimer that this is informational only and not personal financial advice."
    ),
    expected_output=(
        "A balanced investment observation report containing:\n"
        "- Revenue and margin analysis with specific figures\n"
        "- Cash flow assessment\n"
        "- Notable strengths and concerns based on document data\n"
        "- Mandatory disclaimer: 'This analysis is for informational purposes only and does not "
        "constitute financial advice. Consult a qualified financial advisor before making investment decisions.'"
    ),
    agent=investment_advisor,
    tools=[analyze_investment_tool],
    async_execution=False,
)

## Risk assessment task
risk_assessment = Task(
    description=(
        "Analyze the financial document and identify genuine risk factors.\n"
        "User query: {query}\n\n"
        "Steps:\n"
        "1. Read the document and identify areas of concern: declining metrics, high debt, "
        "liquidity constraints, market risks, operational challenges.\n"
        "2. For each risk, cite the specific data point from the document that evidences it.\n"
        "3. Assess the potential impact of each identified risk.\n"
        "Only include risks that are actually evidenced by the document data."
    ),
    expected_output=(
        "A structured risk assessment report with:\n"
        "- List of identified risks, each with:\n"
        "  * Risk name and category (liquidity, market, operational, etc.)\n"
        "  * Evidence from the document (specific figures or statements)\n"
        "  * Potential impact assessment\n"
        "- No fabricated risks or dramatic scenarios unsupported by data"
    ),
    agent=risk_assessor,
    tools=[create_risk_assessment_tool],
    async_execution=False,
)

## Document verification task
verification = Task(
    description=(
        "Verify whether the uploaded file is a legitimate financial document.\n"
        "Steps:\n"
        "1. Use the document reading tool to read the file content.\n"
        "2. Identify: company name, reporting period, document type, and key sections present.\n"
        "3. Confirm whether it is a genuine financial report (e.g. quarterly update, annual report, etc.).\n"
        "4. If it is NOT a financial document, clearly state what it appears to be instead."
    ),
    expected_output=(
        "A verification report containing:\n"
        "- Document type (e.g. 'Q2 2025 Financial Update')\n"
        "- Company name\n"
        "- Reporting period\n"
        "- Key sections identified (e.g. Financial Summary, Balance Sheet, etc.)\n"
        "- Verification status: CONFIRMED as financial document / NOT a financial document\n"
        "Based only on what was actually found in the file."
    ),
    agent=verifier,
    tools=[read_data_tool],
    async_execution=False
)