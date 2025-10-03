# init_db.py
# Dùng để khởi tạo schema thủ công (không bắt buộc, main.py đã tạo)
from app.database import engine, Base

def init():
    Base.metadata.create_all(bind=engine)
    print("✅ Database schema created.")

if __name__ == "__main__":
    init()

