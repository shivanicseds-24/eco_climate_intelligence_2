"""
Single-command launcher for Eco-Climate Intelligence.
Run: python run.py
Then open: http://localhost:8000
"""
import uvicorn, sys, os

# Make sure backend/ is on the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "backend"))

if __name__ == "__main__":
    print("\n" + "═"*50)
    print("  ECO-CLIMATE INTELLIGENCE")
    print("  Starting server on http://localhost:8000")
    print("═"*50 + "\n")
    uvicorn.run(
        "backend.app:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        reload_dirs=["backend"],
    )
