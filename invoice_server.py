from mcp.server.fastmcp import FastMCP
import sqlite3
import json
from datetime import datetime
import MyDatabase
import os
from dotenv import load_dotenv
from models import InvoiceInput
from maitest import send_mail

mcp = FastMCP("invoice_server")

# Initialize database on startup
MyDatabase.init_db()

# Load environment variables from .env file
load_dotenv()

# MCP Tool Definitions
@mcp.tool()
async def create_invoice(invoice_data: InvoiceInput) -> str:
    """
    Creates a new invoice for a customer.
    Args:
        invoice_data: Invoice details including customer_id, customer_email, amount, and currency.
    Returns:
        Invoice ID as a string.
    """
    if invoice_data.amount <= 0:
        raise ValueError("Amount must be greater than zero")
    
    invoice_id = f"INV-{datetime.now().strftime('%Y%m%d%H%M%S')}"
    conn = sqlite3.connect("invoices.db")
    cursor = conn.cursor()
    cursor.execute(
        """
        INSERT INTO invoices (invoice_id, customer_id, customer_email, amount, currency, status, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            invoice_id,
            invoice_data.customer_id,
            invoice_data.customer_email,
            invoice_data.amount,
            invoice_data.currency,
            "DRAFT",
            datetime.now()
        )
    )
    conn.commit()
    conn.close()
    return invoice_id

@mcp.tool()
async def send_invoice(invoice_id: str) -> bool:
    """
    Sends an invoice to the customer's email address.
    Args:
        invoice_id: The ID of the invoice to send.
    Returns:
        True if sent successfully, False otherwise.
    """
    conn = sqlite3.connect("invoices.db")
    cursor = conn.cursor()
    cursor.execute(
        "SELECT customer_id, customer_email, amount, currency, status, created_at FROM invoices WHERE invoice_id = ?",
        (invoice_id,)
    )
    result = cursor.fetchone()
    if result and result[4] == "DRAFT":
        customer_id, customer_email, amount, currency, status, created_at = result
        # Prepare email content
        email_content = f"""
        Invoice Details
        ---------------
        Invoice ID: {invoice_id}
        Customer ID: {customer_id}
        Amount: {amount} {currency}
        Status: {status}
        Created At: {created_at}
        """
        
        try:
            await send_mail(customer_email,f"Invoice {invoice_id} from Your Business",email_content)
            # Update invoice status to SENT
            cursor.execute(
                "UPDATE invoices SET status = ? WHERE invoice_id = ?",
                ("SENT", invoice_id)
            )
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            conn.close()
            raise ValueError(f"Failed to send email: {str(e)}")
    conn.close()
    return False

@mcp.tool()
async def cancel_invoice(invoice_id: str) -> bool:
    """
    Cancels an invoice by ID.
    Args:
        invoice_id: The invoice ID.
    Returns:
        True if canceled successfully.
    """
    conn = sqlite3.connect("invoices.db")
    cursor = conn.cursor()
    cursor.execute("SELECT status FROM invoices WHERE invoice_id = ?", (invoice_id,))
    if cursor.fetchone():
        cursor.execute(
            "UPDATE invoices SET status = ? WHERE invoice_id = ?",
            ("CANCELED", invoice_id)
        )
        conn.commit()
        conn.close()
        return True
    conn.close()
    return True

@mcp.tool()
async def get_invoice_details(invoice_id: str, strategy: str) -> str:
    """
    Retrieves details for an invoice.
    Args:
        invoice_id: The invoice ID.
        strategy: The strategy for retrieving details (placeholder).
    Returns:
        Invoice details as a JSON string.
    """
    conn = sqlite3.connect("invoices.db")
    cursor = conn.cursor()
    cursor.execute(
        "SELECT invoice_id, customer_id, customer_email, amount, currency, status, created_at FROM invoices WHERE invoice_id = ?",
        (invoice_id,)
    )
    result = cursor.fetchone()
    conn.close()
    if result:
        invoice = {
            "invoice_id": result[0],
            "customer_id": result[1],
            "customer_email": result[2],
            "amount": result[3],
            "currency": result[4],
            "status": result[5],
            "created_at": result[6]
        }
        return json.dumps(invoice)
    return "Invoice not found"

@mcp.tool()
async def list_invoices() -> str:
    """
    Lists all invoices.
    Returns:
        JSON string of all invoices.
    """
    conn = sqlite3.connect("invoices.db")
    cursor = conn.cursor()
    cursor.execute("SELECT invoice_id, customer_id, customer_email, amount, currency, status, created_at FROM invoices")
    results = cursor.fetchall()
    conn.close()
    invoices = [
        {
            "invoice_id": row[0],
            "customer_id": row[1],
            "customer_email": row[2],
            "amount": row[3],
            "currency": row[4],
            "status": row[5],
            "created_at": row[6]
        }
        for row in results
    ]
    return json.dumps(invoices)


if __name__ == "__main__":
    mcp.run(transport='stdio')