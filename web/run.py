import sys
from pathlib import Path

WEB_DIR = Path(__file__).resolve().parent
if str(WEB_DIR) not in sys.path:
    sys.path.insert(0, str(WEB_DIR))

from __init__ import create_app

app = create_app()

if __name__ == "__main__":
    app.run(debug=True)