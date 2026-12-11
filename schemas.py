from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

Status = Literal["Pending", "Processing", "Completed"]


class OrderCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    customer_name: str = Field(min_length=1, max_length=200)
    product_description: str = Field(min_length=1, max_length=2000)
    status: Status = "Pending"


class OrderUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    customer_name: Optional[str] = Field(None, min_length=1, max_length=200)
    product_description: Optional[str] = Field(None, min_length=1, max_length=2000)
    status: Optional[Status] = None


class PredictRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    product_description: str = Field(min_length=1, max_length=2000)


class OrderResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    order_id: int
    customer_name: str
    product_description: str
    priority: str
    status: str
