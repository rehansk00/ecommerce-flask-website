"""
Entry point for NexaGadget E-Commerce Flask Application.
Run: python run.py
"""

import sys
import os

# Add project root to Python path[]
sys.path.insert(0, os.path.dirname(__file__))

from dotenv import load_dotenv
load_dotenv()

from database.models import init_db
from app import create_app

# Initialize the database on first run
init_db()

# Create Flask app
app = create_app()

if __name__ == '__main__':
    debug = os.getenv('DEBUG', 'True').lower() == 'true'
    port = int(os.getenv('PORT', 5000))

    print("🛍 NexaGadget E-Commerce starting...")
    print(f"→ http://localhost:{port}")
    print(f"→ Admin: http://localhost:{port}/admin")
    print(f"→ Demo login: admin@shop.com / admin123")

    app.run(debug=debug, port=port, host='0.0.0.0')