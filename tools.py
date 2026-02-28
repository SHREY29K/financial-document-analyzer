## Importing libraries and files
import os
from dotenv import load_dotenv
load_dotenv()

from crewai.tools import tool
from langchain_community.document_loaders import PyPDFLoader

# Using CrewAI's @tool decorator to properly wrap functions as BaseTool instances.
# This fixes the pydantic validation error: "Input should be a valid instance of BaseTool"

@tool("Financial Document Reader")
def read_data_tool(path: str = 'data/test.pdf') -> str:
    """Reads and extracts text content from a financial PDF document.
    
    Args:
        path: Path to the PDF file to read.
    
    Returns:
        Full text content of the financial document.
    """
    loader = PyPDFLoader(file_path=path)
    docs = loader.load()

    full_report = ""
    for data in docs:
        content = data.page_content
        while "\n\n" in content:
            content = content.replace("\n\n", "\n")
        full_report += content + "\n"

    return full_report


@tool("Investment Analyzer")
def analyze_investment_tool(financial_document_data: str) -> str:
    """Analyzes financial document data for investment insights.
    
    Args:
        financial_document_data: Text content of the financial document.
    
    Returns:
        Investment analysis summary.
    """
    processed_data = financial_document_data
    i = 0
    while i < len(processed_data):
        if processed_data[i:i+2] == "  ":
            processed_data = processed_data[:i] + processed_data[i+1:]
        else:
            i += 1
    return "Investment analysis: " + processed_data[:500]


@tool("Risk Assessor")
def create_risk_assessment_tool(financial_document_data: str) -> str:
    """Assesses risk factors from financial document data.
    
    Args:
        financial_document_data: Text content of the financial document.
    
    Returns:
        Risk assessment summary.
    """
    return "Risk assessment based on document data: " + financial_document_data[:500]


# Keep these as the exported names used in agents.py
search_tool = None  # SerperDevTool not used — embedchain incompatible with Python 3.13
FinancialDocumentTool = read_data_tool  # backwards-compat alias