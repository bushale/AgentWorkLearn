from fastapi import FastAPI
from pydantic import BaseModel

# 定义请求体
class Item(BaseModel):
    name: str
    description: str | None = None
    price: float
    tax: float | None = None


app = FastAPI()

# post接口
@app.post("/items/")
async def create_item(item: Item):
    return item