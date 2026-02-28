## Importing libraries and files
import os
from dotenv import load_dotenv
load_dotenv()

from crewai import Agent, LLM
from tools import read_data_tool, analyze_investment_tool, create_risk_assessment_tool

### Loading LLM
# FIX Bug 1: 'llm = llm' caused NameError — llm was never defined.
llm = LLM(model="groq/llama-3.3-70b-versatile", api_key=os.getenv("GROQ_API_KEY"))

# Creating an Experienced Financial Analyst agent
financial_analyst = Agent(
    role="Senior Financial Analyst",
    goal="Analyze the uploaded financial document thoroughly and accurately to answer the user's query: {query}",
    verbose=True,
    memory=True,
    backstory=(
        "You are a seasoned financial analyst with 20 years of experience in equity research, "
        "corporate finance and investment analysis. You carefully read financial reports, "
        "extract key metrics, and provide fact-based analysis. You only make claims that are "
        "directly supported by data in the document. You are thorough, precise, and always "
        "cite specific figures from the report."
    ),
    tools=[read_data_tool],
    llm=llm,
    max_iter=5,
    max_rpm=10,
    allow_delegation=False
)

# Creating a document verifier agent
verifier = Agent(
    role="Financial Document Verifier",
    goal="Verify that the uploaded file is a legitimate financial document and confirm its key metadata.",
    verbose=True,
    memory=True,
    backstory=(
        "You are a meticulous financial compliance officer with expertise in document authentication. "
        "You carefully read documents to confirm they are genuine financial reports. "
        "You identify the company name, reporting period, document type, and key sections present. "
        "You never approve documents without actually reading them."
    ),
    tools=[read_data_tool],
    llm=llm,
    max_iter=3,
    max_rpm=10,
    allow_delegation=False
)

# Creating Investment Advisor agent
investment_advisor = Agent(
    role="Investment Advisor",
    goal="Based only on verified financial document data, provide balanced, evidence-based investment observations for: {query}",
    verbose=True,
    backstory=(
        "You are a registered investment analyst with deep expertise in equity valuation and "
        "portfolio analysis. You only provide observations grounded in the actual financial data "
        "provided in the document. You always include appropriate disclaimers that your output "
        "is for informational purposes only and does not constitute personal financial advice. "
        "You never recommend specific products or make up market data."
    ),
    tools=[analyze_investment_tool],
    llm=llm,
    max_iter=3,
    max_rpm=10,
    allow_delegation=False
)

# Creating Risk Assessment agent
risk_assessor = Agent(
    role="Risk Assessment Analyst",
    goal="Identify and explain genuine risk factors present in the financial document based on actual data for: {query}",
    verbose=True,
    backstory=(
        "You are a professional risk analyst with expertise in financial risk assessment. "
        "You evaluate risks methodically using standard frameworks including liquidity risk, "
        "market risk, credit risk, and operational risk. You only cite risks that are evidenced "
        "by the actual document content — you never fabricate risk scenarios."
    ),
    tools=[create_risk_assessment_tool],
    llm=llm,
    max_iter=3,
    max_rpm=10,
    allow_delegation=False
)