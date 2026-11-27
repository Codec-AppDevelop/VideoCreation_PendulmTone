import math
import random
import mido
from midi2audio import FluidSynth
from pydub import AudioSegment

TPB = 480  # 1拍あたりのティック数

NOTE_MAP = {
    "C2": 36, "F2": 41, "G2": 43, "A2": 45,
    "C4": 60, "D4": 62, "E4": 64, "F4": 65, "G4": 67, "A4": 69, "B4": 71,
}

PROGRESSION = [
    {"bass": "C2", "chord": ["C4", "E4", "G4"], "arp": ["E4", "G4"]},
    {"bass": "G2", "chord": ["D4", "G4", "B4"], "arp": ["D4", "G4"]},
    {"bass": "A2", "chord": ["C4", "E4", "A4"], "arp": ["E4", "A4"]},
    {"bass": "F2", "chord": ["C4", "F4", "A4"], "arp": ["F4", "A4"]},
]

fs = FluidSynth(sound_font="D:\\Download\\FluidR3_GM\\FluidR3_GM.sf2")

def add_note_event(
    events: list[tuple[int, str, int, int]],
    note_name: str,
    start_tick: int,
    duration: int,
    base_vel: int = 75,
    jitter_ticks: int = 0,
    vel_jitter: int = 4,
    min_len: int = 20,
) -> None:
    midi_note = NOTE_MAP[note_name]
    offset = random.randint(-jitter_ticks, jitter_ticks) if jitter_ticks > 0 else 0
    on_tick = max(0, start_tick + offset)
    off_tick = max(on_tick + min_len, start_tick + duration + offset // 2)
    vel = max(1, min(127, base_vel + random.randint(-vel_jitter, vel_jitter)))

    events.append((on_tick, "on", midi_note, vel))
    events.append((off_tick, "off", midi_note, 0))


def add_chord_events(
    events: list[tuple[int, str, int, int]],
    notes: list[str],
    start_tick: int,
    duration: int,
    base_vel: int = 75,
    note_jitter: int = 16,
    strum_step: int = 0,
    vel_jitter: int = 5,
) -> None:
    for idx, n in enumerate(notes):
        midi_note = NOTE_MAP[n]
        offset = idx * strum_step + (random.randint(-note_jitter, note_jitter) if note_jitter > 0 else 0)
        on_tick = max(0, start_tick + offset)
        off_tick = max(on_tick + 20, start_tick + duration + random.randint(-note_jitter // 2, note_jitter // 2))
        vel = max(1, min(127, base_vel + random.randint(-vel_jitter, vel_jitter)))

        events.append((on_tick, "on", midi_note, vel))
        events.append((off_tick, "off", midi_note, 0))


def sec_to_ticks(seconds: float, tempo_bpm: int) -> int:
    beats = seconds * (tempo_bpm / 60.0)
    return int(round(beats * TPB))


def events_to_track(
    events: list[tuple[int, str, int, int]],
    name: str,
    tempo_bpm: int,
    max_tick: int | None = None,
) -> mido.MidiTrack:
    track = mido.MidiTrack()
    track.append(mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(tempo_bpm), time=0))
    track.append(mido.MetaMessage("track_name", name=name, time=0))

    filtered: list[tuple[int, str, int, int]] = []
    if max_tick is not None:
        active_notes: set[int] = set()
        for tick, kind, note, vel in sorted(events, key=lambda e: (e[0], 0 if e[1] == "off" else 1, e[2])):
            if tick >= max_tick:
                break
            filtered.append((tick, kind, note, vel))
            if kind == "on":
                active_notes.add(note)
            else:
                active_notes.discard(note)
        # 指定終了時刻で鳴りっぱなしの音を確実に消音
        for note in sorted(active_notes):
            filtered.append((max_tick, "off", note, 0))
    else:
        filtered = events

    priority = {"off": 0, "on": 1}
    sorted_events = sorted(filtered, key=lambda e: (e[0], priority[e[1]], e[2]))

    prev_tick = 0
    for tick, kind, note, vel in sorted_events:
        clamped = max(0, tick)
        delta = max(0, clamped - prev_tick)
        msg_type = "note_on" if kind == "on" else "note_off"
        track.append(mido.Message(msg_type, note=note, velocity=vel if kind == "on" else 0, time=delta))
        prev_tick = max(prev_tick, clamped)

    return track


def build_events_for_duration(
    pattern: str,
    duration_sec: float,
    tempo_bpm: int,
    trim_to_duration: bool = True,
) -> tuple[list[tuple[int, str, int, int]], int | None]:
    events: list[tuple[int, str, int, int]] = []
    quarter = TPB
    eighth = TPB // 2
    beats_per_bar = 4
    bar_ticks = TPB * beats_per_bar
    bar_sec = (60.0 / tempo_bpm) * beats_per_bar

    num_bars = max(1, math.ceil(duration_sec / bar_sec))
    target_ticks = sec_to_ticks(duration_sec, tempo_bpm) if trim_to_duration else None

    for bar_idx in range(num_bars):
        t0 = bar_idx * bar_ticks
        bar = PROGRESSION[bar_idx % len(PROGRESSION)]
        bass = bar["bass"]
        chord = bar["chord"]
        arp = bar["arp"]

        if pattern == "whole":
            add_note_event(events, bass, t0, bar_ticks, base_vel=76, jitter_ticks=6)
            add_chord_events(events, chord, t0, bar_ticks, base_vel=70, note_jitter=22, strum_step=8)

        elif pattern == "quarter":
            for beat in range(beats_per_bar):
                bt = t0 + beat * quarter
                vel = 84 if beat == 0 else 72
                if beat in (0, 2):
                    add_note_event(events, bass, bt, quarter, base_vel=80, jitter_ticks=5)
                add_chord_events(events, chord, bt, quarter, base_vel=vel, note_jitter=12, strum_step=3)

        elif pattern == "arpeggio":
            for rep in range(2):
                rt = t0 + rep * (eighth * 4)
                add_note_event(events, bass, rt, eighth, base_vel=78, jitter_ticks=5)
                add_note_event(events, arp[0], rt + eighth, eighth, base_vel=70, jitter_ticks=10)
                add_note_event(events, arp[1], rt + eighth * 2, eighth, base_vel=75, jitter_ticks=10)
                add_note_event(events, arp[0], rt + eighth * 3, eighth, base_vel=68, jitter_ticks=10)

        elif pattern == "zucha":
            for beat in range(beats_per_bar):
                bt = t0 + beat * quarter
                if beat in (0, 2):
                    add_note_event(events, bass, bt, quarter, base_vel=84, jitter_ticks=5)
                else:
                    add_chord_events(events, chord, bt, quarter, base_vel=76, note_jitter=16, strum_step=5)

        else:
            raise ValueError(f"Unknown pattern: {pattern}")

    return events, target_ticks


def save_timed_midi(
    pattern: str,
    filename: str,
    duration_sec: float,
    tempo_bpm: int = 96,
    trim_to_duration: bool = True,
    seed: int | None = 42,
) -> str:
    if seed is not None:
        random.seed(seed)

    mid = mido.MidiFile(ticks_per_beat=TPB)
    events, max_tick = build_events_for_duration(
        pattern=pattern,
        duration_sec=duration_sec,
        tempo_bpm=tempo_bpm,
        trim_to_duration=trim_to_duration,
    )
    mid.tracks.append(events_to_track(events, pattern, tempo_bpm, max_tick=max_tick))

    mid.save(f"{filename}.mdi")
    fs.midi_to_audio(f"{filename}.mdi", f"{filename}.wav")

    return filename

def export_code_files(param):
    code_pattern = param[11]
    code_tempo = param[12]
    duration = param[5]
    filepath = param[7]
    filename = param[8]

    pattern_list = ["whole", "quarter", "zucha", "arpeggio"]

    save_timed_midi(
        pattern=pattern_list[code_pattern],
        filename=f"{filepath}\\{filename}\\{filename}_code",
        tempo_bpm=code_tempo,
        duration_sec=duration,
        trim_to_duration=True,
        seed=None,
      )

def mix_wavfiles(param):
    filepath = param[7]
    filename = param[8]

    toneWav = f"{filepath}\\{filename}\\{filename}_tone.wav"
    codeWav = f"{filepath}\\{filename}\\{filename}_code.wav"

    sound1 = AudioSegment.from_file(toneWav)
    sound2 = AudioSegment.from_file(codeWav)

    output = sound2.overlay(sound1, position=0, gain_during_overlay=-20)
    output.export(f"{filepath}\\{filename}\\{filename}.wav", format="wav")

if __name__ == "__main__":
    # 例: 1分（60秒）の8分アルペジオMIDIを生成
    save_timed_midi(
        pattern="arpeggio",
        filename="arpeggio_60s.mid",
        duration_sec=60.0,
        tempo_bpm=96,
        trim_to_duration=True,
        seed=42,
    )
