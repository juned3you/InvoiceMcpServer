from pydantic import BaseModel

# Pydantic model for create_invoice input
class InvoiceInput(BaseModel):
    customer_id: str
    customer_email: str
    amount: float
    currency: str = "USD"