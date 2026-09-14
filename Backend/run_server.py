import sys
import uvicorn
from main import app

if __name__ == "__main__":
    print("Starting Guardian Server on 127.0.0.1:8000...", flush=True)
    uvicorn.run(app, host="127.0.0.1", port=8000, log_level="info")
