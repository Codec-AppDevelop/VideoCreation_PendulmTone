import math
import random
import mido
from midi2audio import FluidSynth
from pydub import AudioSegment

TPB = 480  # 1拍あたりのティック数

NOTE_MAP = {
    "C2": 36, "D2": 38, "E2": 40, "F2": 41, "G2": 43, "A2": 45,
    "Eb2": 39, "Gb2": 42, "Ab2": 44, "Bb2": 46,
    "C4": 60, "D4": 62, "E4": 64, "F4": 65, "G4": 67, "A4": 69, "B4": 71,
    "Eb4": 63, "Gb4": 66, "Ab4": 68, "Bb4": 70, "Db4": 61,
}

PROGRESSIONS: dict[str, list[dict[str, object]]] = {
    # 1. Cメジャー・ペンタトニック対応の8小節ジャズ風進行
    "jazz_8bar": [
        {"bass": "C2", "chord": ["C4", "E4", "G4", "B4"], "arp": ["E4", "B4"]},
        {"bass": "A2", "chord": ["C4", "E4", "G4", "A4"], "arp": ["G4", "A4"]},
        {"bass": "F2", "chord": ["C4", "E4", "F4", "A4"], "arp": ["E4", "A4"]},
        {"bass": "E2", "chord": ["D4", "E4", "G4", "B4"], "arp": ["D4", "G4"]},
        {"bass": "D2", "chord": ["C4", "D4", "F4", "A4"], "arp": ["C4", "A4"]},
        {"bass": "G2", "chord": ["D4", "F4", "G4", "B4"], "arp": ["F4", "B4"]},
        {"bass": "C2", "chord": ["C4", "E4", "G4", "B4"], "arp": ["E4", "G4"]},
        {"bass": "G2", "chord": ["E4", "F4", "G4", "B4"], "arp": ["E4", "B4"]},
    ],
    # 2. Cメジャー・ペンタトニックベースの8小節進行
    "penta_8bar": [
        {"bass": "C2", "chord": ["C4", "E4", "G4"], "arp": ["E4", "G4"]},
        {"bass": "A2", "chord": ["C4", "E4", "A4"], "arp": ["E4", "A4"]},
        {"bass": "G2", "chord": ["D4", "G4", "A4"], "arp": ["D4", "G4"]},
        {"bass": "A2", "chord": ["C4", "E4", "A4"], "arp": ["C4", "E4"]},
        {"bass": "C2", "chord": ["C4", "E4", "G4"], "arp": ["E4", "G4"]},
        {"bass": "D2", "chord": ["D4", "G4", "A4"], "arp": ["G4", "A4"]},
        {"bass": "E2", "chord": ["C4", "E4", "A4"], "arp": ["E4", "A4"]},
        {"bass": "G2", "chord": ["D4", "G4", "A4"], "arp": ["D4", "A4"]},
    ],
    # 3. 王道C→G→Am→F（4小節循環）
    "pop_4bar": [
        {"bass": "C2", "chord": ["C4", "E4", "G4"], "arp": ["E4", "G4"]},
        {"bass": "G2", "chord": ["D4", "G4", "B4"], "arp": ["D4", "G4"]},
        {"bass": "A2", "chord": ["C4", "E4", "A4"], "arp": ["E4", "A4"]},
        {"bass": "F2", "chord": ["C4", "F4", "A4"], "arp": ["F4", "A4"]},
    ],
    # 4. 黒鍵・幻想ドリアン系8小節（Ebm → Gb → Abm → Ebm 軸）
    "blackkey_8bar": [
        {"bass": "Eb2", "chord": ["Eb4", "Gb4", "Bb4"], "arp": ["Gb4", "Bb4"]},
        {"bass": "Gb2", "chord": ["Gb4", "Bb4", "Db4"], "arp": ["Bb4", "Db4"]},
        {"bass": "Ab2", "chord": ["Ab4", "B4", "Eb4"], "arp": ["B4", "Eb4"]},
        {"bass": "Eb2", "chord": ["Eb4", "Gb4", "Bb4"], "arp": ["Gb4", "Bb4"]},
        {"bass": "Ab2", "chord": ["Ab4", "B4", "Eb4"], "arp": ["B4", "Eb4"]},
        {"bass": "Bb2", "chord": ["Bb4", "Db4", "F4" if "F4" in NOTE_MAP else "Eb4"], "arp": ["Db4", "Eb4"]},
        {"bass": "Gb2", "chord": ["Gb4", "Bb4", "Db4"], "arp": ["Bb4", "Db4"]},
        {"bass": "Eb2", "chord": ["Eb4", "Gb4", "Bb4"], "arp": ["Gb4", "Bb4"]},
    ],
}

fs = FluidSynth(sound_font="D:\\Download\\FluidR3_GM\\FluidR3_GM.sf2")

ALL_PATTERNS = ("whole", "quarter", "arpeggio", "zucha", "offbeat", "anticipation", "charleston")
ALL_CODES = ("jazz_8bar", "penta_8bar", "pop_4bar", "blackkey_8bar")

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

def swing_eighth_tick(beat_start_tick: int, quarter_ticks: int, swing_ratio: float) -> int:
    """1拍内の8分裏（オフビート）の開始ティックを swing_ratio に応じて算出する"""
    clamped_ratio = max(0.5, min(0.8, swing_ratio))
    return beat_start_tick + int(round(quarter_ticks * clamped_ratio))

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
    progression_name: str = "jazz_8bar",
    swing_ratio: float = 0.5,
) -> tuple[list[tuple[int, str, int, int]], int | None]:
    if pattern not in ALL_PATTERNS:
        raise ValueError(f"Unknown pattern: {pattern}. Choose from {ALL_PATTERNS}")
    if progression_name not in PROGRESSIONS:
        raise ValueError(f"Unknown progression: {progression_name}. Choose from {tuple(PROGRESSIONS.keys())}")

    progression = PROGRESSIONS[progression_name]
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
        curr_bar = progression[bar_idx % len(progression)]
        next_bar = progression[(bar_idx + 1) % len(progression)]
        bass = str(curr_bar["bass"])
        chord = list(curr_bar["chord"])  # type: ignore[arg-type]
        next_chord = list(next_bar["chord"])  # type: ignore[arg-type]
        arp = list(curr_bar["arp"])  # type: ignore[arg-type]

        if pattern == "whole":
            add_note_event(events, bass, t0, bar_ticks, base_vel=76, jitter_ticks=6)
            add_chord_events(events, chord, t0, bar_ticks, base_vel=70, note_jitter=20, strum_step=8)

        elif pattern == "quarter":
            for beat in range(beats_per_bar):
                bt = t0 + beat * quarter
                vel = 84 if beat == 0 else 72
                if beat in (0, 2):
                    add_note_event(events, bass, bt, quarter, base_vel=80, jitter_ticks=5)
                add_chord_events(events, chord, bt, quarter, base_vel=vel, note_jitter=12, strum_step=4)

        elif pattern == "arpeggio":
            # 1拍目頭 -> 1拍目裏(swing) -> 2拍目頭 -> 2拍目裏(swing) を2回繰り返し
            for rep in range(2):
                b1 = t0 + rep * (quarter * 2)
                b2 = b1 + quarter
                off1 = swing_eighth_tick(b1, quarter, swing_ratio)
                off2 = swing_eighth_tick(b2, quarter, swing_ratio)

                dur_b1_to_off1 = max(20, off1 - b1)
                dur_off1_to_b2 = max(20, b2 - off1)
                dur_b2_to_off2 = max(20, off2 - b2)
                dur_off2_to_end = max(20, (b2 + quarter) - off2)

                add_note_event(events, bass, b1, dur_b1_to_off1, base_vel=78, jitter_ticks=5)
                add_note_event(events, arp[0], off1, dur_off1_to_b2, base_vel=70, jitter_ticks=8)
                add_note_event(events, arp[1], b2, dur_b2_to_off2, base_vel=75, jitter_ticks=8)
                add_note_event(events, arp[0], off2, dur_off2_to_end, base_vel=68, jitter_ticks=8)

        elif pattern == "zucha":
            for beat in range(beats_per_bar):
                bt = t0 + beat * quarter
                if beat in (0, 2):
                    add_note_event(events, bass, bt, quarter, base_vel=84, jitter_ticks=5)
                else:
                    add_chord_events(events, chord, bt, quarter, base_vel=76, note_jitter=15, strum_step=6)

        elif pattern == "offbeat":
            off_b2 = swing_eighth_tick(t0 + quarter, quarter, swing_ratio)
            off_b4 = swing_eighth_tick(t0 + quarter * 3, quarter, swing_ratio)
            add_note_event(events, bass, t0, quarter * 2, base_vel=78, jitter_ticks=6)
            add_note_event(events, bass, t0 + quarter * 2, quarter * 2, base_vel=72, jitter_ticks=6)
            add_chord_events(events, chord, off_b2, eighth * 2, base_vel=70, note_jitter=10, strum_step=7)
            add_chord_events(events, chord, off_b4, eighth * 2, base_vel=74, note_jitter=10, strum_step=7)

        elif pattern == "anticipation":
            off_b1 = swing_eighth_tick(t0, quarter, swing_ratio)
            off_b4 = swing_eighth_tick(t0 + quarter * 3, quarter, swing_ratio)
            add_note_event(events, bass, t0, quarter * 2, base_vel=78, jitter_ticks=6)
            add_note_event(events, bass, t0 + quarter * 2, quarter * 2, base_vel=72, jitter_ticks=6)
            add_chord_events(events, chord, off_b1, eighth * 2, base_vel=68, note_jitter=10, strum_step=7)
            add_chord_events(events, next_chord, off_b4, eighth * 2, base_vel=75, note_jitter=10, strum_step=7)

        elif pattern == "charleston":
            off_b2 = swing_eighth_tick(t0 + quarter, quarter, swing_ratio)
            add_note_event(events, bass, t0, quarter * 2, base_vel=78, jitter_ticks=6)
            add_note_event(events, bass, t0 + quarter * 2, quarter * 2, base_vel=72, jitter_ticks=6)
            add_chord_events(events, chord, t0, eighth * 2, base_vel=74, note_jitter=10, strum_step=7)
            add_chord_events(events, chord, off_b2, eighth * 2, base_vel=70, note_jitter=10, strum_step=7)

    return events, target_ticks

def save_timed_midi(
    pattern: str,
    filename: str,
    duration_sec: float,
    tempo_bpm: int = 96,
    trim_to_duration: bool = True,
    seed: int | None = 42,
    progression_name: str = "jazz_8bar",
    swing_ratio: float = 0.5,
) -> str:
    if seed is not None:
        random.seed(seed)

    mid = mido.MidiFile(ticks_per_beat=TPB)
    events, max_tick = build_events_for_duration(
        pattern=pattern,
        duration_sec=duration_sec,
        tempo_bpm=tempo_bpm,
        trim_to_duration=trim_to_duration,
        progression_name=progression_name,
        swing_ratio=swing_ratio,
    )
    mid.tracks.append(events_to_track(events, pattern, tempo_bpm, max_tick=max_tick))

    mid.save(f"{filename}.mdi")
    fs.midi_to_audio(f"{filename}.mdi", f"{filename}.wav")

    return filename

def export_code_files(param):
    code_pattern = param[11]
    code_tempo = param[12]
    code_swing = param[13]
    code_idx = param[14]
    duration = param[5]
    filepath = param[7]
    filename = param[8]

    save_timed_midi(
        pattern=ALL_PATTERNS[code_pattern],
        filename=f"{filepath}\\{filename}\\{filename}_code",
        tempo_bpm=code_tempo,
        duration_sec=duration,
        trim_to_duration=True,
        seed=None,
        progression_name=ALL_CODES[code_idx],
        swing_ratio=code_swing,
      )

def mix_wavfiles(param):
    filepath = param[7]
    filename = param[8]

    toneWav = f"{filepath}\\{filename}\\{filename}_tone.wav"
    codeWav = f"{filepath}\\{filename}\\{filename}_code.wav"

    sound1 = AudioSegment.from_file(toneWav)
    sound2 = AudioSegment.from_file(codeWav)

    output = sound2.overlay(sound1, position=0, gain_during_overlay=-16)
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
