"""
run.py - Starts the development server.

Run it from the placementpilot folder with:  python run.py
Then open http://127.0.0.1:5000 in your browser.
"""
from app import create_app

app = create_app()

if __name__ == "__main__":
    # debug=True reloads the server when you save a file and shows detailed errors.
    # Turn it off before deploying to the internet.
    app.run(debug=True)
