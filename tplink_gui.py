#!/usr/bin/env python3
try:
    from tplink_inspector.gui import main
except SystemExit:
    raise
except Exception as exc:
    print("TP-Link Extender Inspector GUI could not start.\n")
    print(exc)
    print("\nTry the environment doctor:")
    print("  python3 tplink_doctor.py")
    print("\nThen install dependencies:")
    print("  python3 -m venv .venv")
    print("  source .venv/bin/activate")
    print("  python3 -m pip install -r requirements.txt")
    raise SystemExit(1) from exc

if __name__ == "__main__":
    main()
