from src.py.listener import main as listener_main


def main():
    try:
        listener_main()
    except KeyboardInterrupt:
        print("\n[INFO] Application closed by user.")


if __name__ == "__main__":
    main()