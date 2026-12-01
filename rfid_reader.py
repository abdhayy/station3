import argparse
import sys


def binary_tags(connection):
    """Read the 96-bit tag reports captured from the station 3 reader."""
    prefix = bytes.fromhex("CC FF FF 20 05 10 00 30 00")
    epc_end = len(prefix) + 12
    frame_size = epc_end + 2
    pending = bytearray()

    while True:
        pending.extend(connection.read(connection.in_waiting or 1))
        while True:
            start = pending.find(prefix)
            if start == -1:
                # Keep enough data to recognize a prefix split across reads.
                del pending[: -(len(prefix) - 1)]
                break
            del pending[:start]
            if len(pending) < frame_size:
                break
            yield pending[len(prefix):epc_end].hex().upper()
            del pending[:frame_size]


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
    parser.add_argument("--binary", action="store_true", help="Decode station 3 binary tag reports")
    args = parser.parse_args()
    if args.binary and not args.port:
        parser.error("--binary requires --port")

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
            reports = binary_tags(connection) if args.binary else serial_lines(connection)
            print_tags(reports)
    except KeyboardInterrupt:
        return 0
    except (OSError, ValueError) as error:
        print(f"Reader error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
