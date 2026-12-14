
import argparse
import json
import struct
from pathlib import Path


SCRIPT_DIR = Path(__file__).resolve().parent


def vlq(n):
    if not 0 <= n <= 0x0FFFFFFF:
        raise ValueError(f"Invalid MIDI delta time: {n}")
    b = [n & 127]
    while n > 127:
        n >>= 7
        b.insert(0, (n & 127) | 128)
    return bytes(b)


def read_vlq(data, pos):
    n = 0
    while True:
        if pos >= len(data):
            raise ValueError("Unexpected end of MIDI data")
        c = data[pos]
        pos += 1
        n = (n << 7) | (c & 127)
        if not c & 128:
            return n, pos


MAJOR_KEYS = {
    -7: "Cb", -6: "Gb", -5: "Db", -4: "Ab",
    -3: "Eb", -2: "Bb", -1: "F", 0: "C",
    1: "G", 2: "D", 3: "A", 4: "E",
    5: "B", 6: "F#", 7: "C#"
}

MINOR_KEYS = {
    -7: "Abm", -6: "Ebm", -5: "Bbm", -4: "Fm",
    -3: "Cm", -2: "Gm", -1: "Dm", 0: "Am",
    1: "Em", 2: "Bm", 3: "F#m", 4: "C#m",
    5: "G#m", 6: "D#m", 7: "A#m"
}

KEY_TO_SF = {
    **{v: k for k, v in MAJOR_KEYS.items()},
    **{v: k for k, v in MINOR_KEYS.items()}
}


def json_to_midi(d):
    out = bytearray()

    tracks = d["tracks"]
    fmt = d.get("type", 1)
    division = d["ticks_per_beat"]

    if fmt not in (0, 1, 2):
        raise ValueError("Invalid MIDI format")
    if not 1 <= division <= 32767:
        raise ValueError("Invalid ticks_per_beat")
    if fmt == 0 and len(tracks) != 1:
        raise ValueError("MIDI format 0 must contain exactly one track")

    out += struct.pack(">4sIHHH", b"MThd", 6, fmt, len(tracks), division)

    for track in tracks:
        b = bytearray()

        for e in track["events"]:
            dt = e["time"]
            tp = e["type"]
            ch = e.get("channel", 0)

            if not isinstance(dt, int) or dt < 0:
                raise ValueError("Event time must be a non-negative integer")

            if not 0 <= ch <= 15:
                raise ValueError("Invalid MIDI channel")

            ev = b""

            if tp in ("note_on", "note_off", "control_change",
                      "program_change", "pitchwheel",
                      "poly_aftertouch", "channel_pressure"):

                if tp == "note_on":
                    ev = bytes([0x90 | ch, e["note"], e["velocity"]])
                elif tp == "note_off":
                    ev = bytes([0x80 | ch, e["note"], e.get("velocity", 0)])
                elif tp == "control_change":
                    ev = bytes([0xB0 | ch, e["control"], e["value"]])
                elif tp == "program_change":
                    ev = bytes([0xC0 | ch, e["program"]])
                elif tp == "pitchwheel":
                    p = e["pitch"] + 8192
                    if not 0 <= p <= 16383:
                        raise ValueError("Invalid pitchwheel value")
                    ev = bytes([0xE0 | ch, p & 127, p >> 7])
                elif tp == "poly_aftertouch":
                    ev = bytes([0xA0 | ch, e["note"], e["pressure"]])
                elif tp == "channel_pressure":
                    ev = bytes([0xD0 | ch, e["pressure"]])

            elif tp == "midi_port":
                ev = bytes([0xFF, 0x21, 1, e["port"]])

            elif tp == "track_name":
                s = e["name"].encode("utf-8")
                ev = b"\xFF\x03" + vlq(len(s)) + s

            elif tp == "set_tempo":
                ev = b"\xFF\x51\x03" + e["tempo"].to_bytes(3, "big")

            elif tp == "time_signature":
                den = e["denominator"]
                if den not in (1, 2, 4, 8, 16, 32, 64):
                    raise ValueError("Invalid time signature denominator")
                ev = bytes([
                    0xFF, 0x58, 4,
                    e["numerator"],
                    den.bit_length() - 1,
                    e["clocks_per_click"],
                    e["notated_32nd_notes_per_beat"]
                ])

            elif tp == "key_signature":
                key = e["key"]
                if key not in KEY_TO_SF:
                    raise ValueError(f"Unsupported key signature: {key}")
                sf = KEY_TO_SF[key]
                ev = struct.pack(">BBBbB", 0xFF, 0x59, 2, sf, int(key.endswith("m")))

            elif tp == "meta_event":
                meta_type = e["meta_type"]
                raw = bytes.fromhex(e["data"])
                ev = bytes([0xFF, meta_type]) + vlq(len(raw)) + raw

            elif tp == "sysex":
                status = e.get("status", 0xF0)
                if status not in (0xF0, 0xF7):
                    raise ValueError("Invalid SysEx status")
                raw = bytes.fromhex(e["data"])
                ev = bytes([status]) + vlq(len(raw)) + raw

            elif tp == "end_of_track":
                ev = b"\xFF\x2F\x00"

            else:
                raise ValueError(f"Unsupported event type: {tp}")

            if ev:
                b += vlq(dt) + ev

        if not track["events"] or track["events"][-1]["type"] != "end_of_track":
            b += b"\x00\xFF\x2F\x00"

        out += struct.pack(">4sI", b"MTrk", len(b)) + b

    return bytes(out)


def midi_to_json(data):
    pos = 0

    if data[:4] != b"MThd":
        raise ValueError("Not a valid MIDI file")

    header_len = struct.unpack_from(">I", data, 4)[0]
    if header_len < 6 or 8 + header_len > len(data):
        raise ValueError("Invalid MIDI header")

    fmt, ntracks, division = struct.unpack_from(">HHH", data, 8)
    if fmt not in (0, 1, 2):
        raise ValueError("Unsupported MIDI format")
    if division & 0x8000:
        raise ValueError("SMPTE time division is not supported")

    pos = 8 + header_len
    result = {
        "type": fmt,
        "ticks_per_beat": division,
        "tracks": []
    }

    for _ in range(ntracks):
        if data[pos:pos + 4] != b"MTrk":
            raise ValueError("Missing MIDI track chunk")

        length = struct.unpack_from(">I", data, pos + 4)[0]
        start = pos + 8
        end = start + length

        if end > len(data):
            raise ValueError("Incomplete MIDI track")

        p = start
        running = None
        events = []

        while p < end:
            dt, p = read_vlq(data, p)
            status = data[p]

            if status & 128:
                p += 1
                if status < 0xF0:
                    running = status
                elif status not in (0xF0, 0xF7):
                    running = None
            else:
                if running is None:
                    raise ValueError("Invalid MIDI running status")
                status = running

            if status == 0xFF:
                if p + 1 > end:
                    raise ValueError("Incomplete MIDI meta event")

                meta = data[p]
                p += 1
                size, p = read_vlq(data, p)
                raw = data[p:p + size]
                p += size

                if len(raw) != size:
                    raise ValueError("Incomplete MIDI meta data")

                e = {"time": dt}

                if meta == 0x2F:
                    e["type"] = "end_of_track"
                    events.append(e)
                    break

                elif meta == 0x03:
                    e.update(type="track_name", name=raw.decode("utf-8", errors="replace"))

                elif meta == 0x21 and size == 1:
                    e.update(type="midi_port", port=raw[0])

                elif meta == 0x51 and size == 3:
                    e.update(type="set_tempo", tempo=int.from_bytes(raw, "big"))

                elif meta == 0x58 and size == 4:
                    e.update(
                        type="time_signature",
                        numerator=raw[0],
                        denominator=2 ** raw[1],
                        clocks_per_click=raw[2],
                        notated_32nd_notes_per_beat=raw[3]
                    )

                elif meta == 0x59 and size == 2:
                    sf = struct.unpack("b", raw[:1])[0]
                    minor = bool(raw[1])
                    key_map = MINOR_KEYS if minor else MAJOR_KEYS

                    e.update(
                        type="key_signature",
                        key=key_map.get(sf, "C")
                    )

                else:
                    e.update(
                        type="meta_event",
                        meta_type=meta,
                        data=raw.hex()
                    )

                events.append(e)

            elif status in (0xF0, 0xF7):
                size, p = read_vlq(data, p)
                raw = data[p:p + size]
                p += size

                if len(raw) != size:
                    raise ValueError("Incomplete SysEx event")

                events.append({
                    "time": dt,
                    "type": "sysex",
                    "status": status,
                    "data": raw.hex()
                })

            elif 0x80 <= status <= 0xEF:
                kind = status & 0xF0
                ch = status & 0x0F
                size = 1 if kind in (0xC0, 0xD0) else 2

                if p + size > end:
                    raise ValueError("Incomplete MIDI channel event")

                a = data[p]
                b = data[p + 1] if size == 2 else None
                p += size

                if a & 128 or (b is not None and b & 128):
                    raise ValueError("Invalid MIDI data byte")

                e = {"time": dt, "channel": ch}

                if kind == 0x80:
                    e.update(type="note_off", note=a, velocity=b)
                elif kind == 0x90:
                    e.update(type="note_on", note=a, velocity=b)
                elif kind == 0xA0:
                    e.update(type="poly_aftertouch", note=a, pressure=b)
                elif kind == 0xB0:
                    e.update(type="control_change", control=a, value=b)
                elif kind == 0xC0:
                    e.update(type="program_change", program=a)
                elif kind == 0xD0:
                    e.update(type="channel_pressure", pressure=a)
                elif kind == 0xE0:
                    e.update(type="pitchwheel", pitch=((b << 7) | a) - 8192)

                events.append(e)

            else:
                raise ValueError(f"Unsupported MIDI status: {status:#x}")

        result["tracks"].append({"events": events})
        pos = end

    return result


def convert(filename, output=None):
    source = Path(filename)

    if not source.is_absolute():
        source = SCRIPT_DIR / source

    if not source.is_file():
        raise FileNotFoundError(f"File not found: {source}")

    ext = source.suffix.lower()

    if ext == ".json":
        with source.open("r", encoding="utf-8") as f:
            data = json.load(f)

        converted = json_to_midi(data)
        target = Path(output) if output else source.with_suffix(".mid")
        target.write_bytes(converted)

    elif ext in (".mid", ".midi"):
        converted = midi_to_json(source.read_bytes())
        target = Path(output) if output else source.with_suffix(".json")

        with target.open("w", encoding="utf-8") as f:
            json.dump(converted, f, indent=2, ensure_ascii=False)
            f.write("\n")

    else:
        raise ValueError("Input must be a .json, .mid, or .midi file")

    print(f"Converted: {source} -> {target}")


def main():
    parser = argparse.ArgumentParser(
        description="Bidirectional JSON and MIDI converter (standard library only)."
    )
    parser.add_argument("input", nargs="?", help="Input JSON or MIDI file")
    parser.add_argument("-o", "--output", help="Output filename")

    args = parser.parse_args()

    try:
        filename = args.input or input("Input file: ").strip().strip('"')
        if not filename:
            parser.error("No input file specified")

        convert(filename, args.output)

    except (ValueError, KeyError, OSError, struct.error, json.JSONDecodeError) as e:
        parser.exit(1, f"Error: {e}\n")


if __name__ == "__main__":
    main()
