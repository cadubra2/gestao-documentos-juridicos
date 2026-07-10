import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

import uvicorn
from app.web.server import app

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000, reload=False)
