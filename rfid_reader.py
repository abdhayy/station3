import argparse
import sys


def serial_lines(connection):
    """Read ASCII records delimited by CR, LF, or CRLF."""
    pending = bytearray()
    while True:
        for byte in connection.read(connection.in_waiting or 1):
            if byte in (10, 13):
                if pending:
                    yield pending.decode("ascii", errors="replace")
                    pending.clear()
            else:
                pending.append(byte)


def print_tags(lines):
    for line in lines:
        tag = line.strip()
        if tag and tag.isascii() and tag.isprintable():
            print(tag, flush=True)


def main():
    parser = argparse.ArgumentParser(description="Display UHF RFID tag IDs.")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--keyboard", action="store_true", help="Reader types each ID followed by Enter")
    mode.add_argument("--port", help="Serial port, for example /dev/ttyUSB0 or COM3")
    parser.add_argument("--baud", type=int, default=57600, help="Serial baud rate (default: %(default)s)")
    args = parser.parse_args()

    try:
        if args.keyboard:
            print("Ready. Keep this terminal focused and scan a tag.", file=sys.stderr)
            print_tags(sys.stdin)
            return 0

        try:
            import serial
        except ImportError:
            parser.error("Serial mode requires pySerial. Run: python -m pip install pyserial")

        with serial.Serial(args.port, args.baud, timeout=0.5) as connection:
            print(f"Listening on {args.port} at {args.baud} baud.", file=sys.stderr)
            print_tags(serial_lines(connection))
    except KeyboardInterrupt:
        return 0
    except (OSError, ValueError) as error:
        print(f"Reader error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
