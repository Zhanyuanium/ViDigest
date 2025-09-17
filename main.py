from app import app


def main():
    print("Starting Video Summary System...")
    app.run(debug=True, host='0.0.0.0', port=5000)


if __name__ == "__main__":
    main()