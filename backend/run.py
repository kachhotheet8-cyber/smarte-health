from app import app

if __name__ == "__main__":
    print("=" * 60)
    print("Smart E-Health Platform (Python / Flask Backend)")
    print("Server running at: http://127.0.0.1:5000")
    print("Database: MySQL (smart_ehealth on localhost:3306)")
    print("=" * 60)
    app.run(host="0.0.0.0", port=5000, debug=True)
