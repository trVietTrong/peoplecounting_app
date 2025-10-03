from fastapi import FastAPI, Request
import uvicorn

app = FastAPI()

@app.post("/hikvision1")
async def hikvision_event(request: Request):
    # Lấy raw XML mà camera gửi về
    body = await request.body()
    xml_data = body.decode("utf-8", errors="ignore")

    print("\n===== 📡 Nhận sự kiện từ camera =====")
    print(xml_data)
    print("=====================================\n")

    # Có thể parse XML thành dict nếu muốn (ElementTree, xmltodict,...)
    return {"status": "ok"}

if __name__ == "__main__":
    # Chạy server trên mọi IP, port 5000
    uvicorn.run(app, host="0.0.0.0", port=8000)


