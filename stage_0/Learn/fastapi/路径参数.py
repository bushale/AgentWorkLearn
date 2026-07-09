
from fastapi import FastAPI

app = FastAPI()

@app.get("/user/me")
async def read_item():
    return {"user_id": "this is me"}

@app.get("/user/{item_id}")
async def read_item(item_id: int):
    return {"user_id": item_id}

# 可以指定类型，如果返回的类型不符合指定的类型，FastAPI会自动返回422错误。{"detail":[{"type":"int_parsing","loc":["path","item_id"],"msg":"Input should be a valid integer, unable to parse string as an integer","input":"foo"}]}

#       INFO   127.0.0.1:52720 - "GET /items/foo        
            #  HTTP/1.1" 422