#!/usr/bin/env python3
"""
PropNexus Enterprise Platform Entrypoint Runner
"""

import sys
import os
import uvicorn

if __name__ == "__main__":
    # Ensure current directory is in sys.path
    sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

    port = int(os.environ.get("PORT", 8000))
    host = os.environ.get("HOST", "0.0.0.0")

    print(f"==================================================================")
    print(f" Starting PropNexus Enterprise Real Estate CRM Platform on {host}:{port}")
    print(f" Web Application: http://localhost:{port}/")
    print(f" OpenAPI Documentation: http://localhost:{port}/docs")
    print(f"==================================================================")

    uvicorn.run("backend.app.main:app", host=host, port=port, reload=False)
