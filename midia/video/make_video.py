"""Montagem dos vídeos: cartelas, telas reais, voz neural (edge-tts), legendas e trilha.

Quando a narração cita uma parte do sistema, o elemento é circulado e sublinhado na tela no
momento da fala, e o termo aparece destacado na legenda. Usado pelo make_manuais.py.
(Adaptado do pipeline de vídeo do TramitAI.)
"""

import asyncio
import json
import os
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

import edge_tts
from playwright.sync_api import sync_playwright

VOICE = os.environ.get("VOICE", "pt-BR-FranciscaNeural")
RATE = "+6%"
WORK, OUT, SHOTS = Path("work"), Path("out"), Path("work/shots")
for d in (WORK / "audio", WORK / "cards", WORK / "scenes", OUT):
    d.mkdir(parents=True, exist_ok=True)

# Como a voz deve falar (a legenda continua com a grafia certa).
SPOKEN = {"LicitaOne": "Licita Uân", "UASG": "uasgui", "Kanban": "cãnban", "CNPJ": "cê ene pê jota"}
HIGHLIGHT = "&H3DC8FF&"  # âmbar (#FFC83D) em BGR do ASS
# Qualidade: os manuais (servidos pelo sistema) usam mais compressão; ver make_manuais.py.
CRF = 18
AUDIO_BITRATE = "160k"

CARD_HTML = """<!doctype html><html><head><meta charset="utf-8"><style>
html,body{margin:0;width:1920px;height:1080px;font-family:'Noto Sans',sans-serif;color:#fff;
background:linear-gradient(135deg,#0f172a 0%,#1e3a8a 55%,#2563eb 100%)}
.wrap{height:100%;display:flex;flex-direction:column;justify-content:center;padding:0 180px}
.logo{display:flex;align-items:center;gap:24px;font-size:64px;font-weight:700}
.mark{width:96px;height:96px;border-radius:24px;background:#2563eb;display:grid;place-items:center;
box-shadow:0 0 0 4px rgba(255,255,255,.25)}
.mark i{display:block;height:9px;border-radius:5px;background:#fff;margin:5px 0}
.logo small{display:block;font-size:30px;font-weight:400;opacity:.75}
h1{font-size:84px;line-height:1.1;margin:56px 0 24px;max-width:1400px}
p{font-size:40px;margin:0;opacity:.9;max-width:1400px;line-height:1.4}
</style></head><body><div class="wrap">
<div class="logo"><span class="mark"><span style="width:52px"><i style="width:52px"></i><i style="width:40px"></i><i style="width:28px"></i></span></span>
<span>LicitaOne<small>Shema Suprimentos</small></span></div>{body}</div></body></html>"""

def spoken(text: str) -> str:
    for written, said in SPOKEN.items():
        text = text.replace(written, said)
    return text


async def speak(scene_id: str, text: str) -> list[tuple[float, float, str]]:
    """Gera o áudio e devolve as palavras com tempo (início, fim, palavra) em segundos."""
    try:  # versões novas: tempo por palavra precisa ser pedido
        communicate = edge_tts.Communicate(
            spoken(text), VOICE, rate=RATE, boundary="WordBoundary"
        )
    except TypeError:
        communicate = edge_tts.Communicate(spoken(text), VOICE, rate=RATE)
    words: list[tuple[float, float, str]] = []
    with open(WORK / "audio" / f"{scene_id}.mp3", "wb") as audio:
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                audio.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                start = chunk["offset"] / 10_000_000
                words.append((start, start + chunk["duration"] / 10_000_000, chunk["text"]))
    return words


def norm(word: str) -> str:
    plain = unicodedata.normalize("NFKD", word.lower())
    return "".join(c for c in plain if c.isalnum())


def with_written_words(
    words: list[tuple[float, float, str]], text: str
) -> list[tuple[float, float, str]]:
    """A voz devolve as palavras sem pontuação e na pronúncia: recupera a grafia do roteiro.

    Uma palavra escrita pode virar várias faladas ("LicitaOne" -> "Licita Uãn"): as faladas
    apontam para a mesma escrita, que entra uma vez só, cobrindo o tempo de todas.
    """
    said, owner = [], []  # palavra falada -> índice da palavra escrita
    tokens = text.split()
    for i, token in enumerate(tokens):
        for part in spoken(token).split():
            said.append(part)
            owner.append(i)
    out: list[tuple[float, float, str]] = []
    last_owner, j = -1, 0
    for start, end, word in words:
        for k in range(j, min(j + 3, len(said))):
            if norm(said[k]) == norm(word):
                if owner[k] == last_owner and out:
                    out[-1] = (out[-1][0], end, out[-1][2])
                else:
                    out.append((start, end, tokens[owner[k]]))
                last_owner, j = owner[k], k + 1
                break
        else:
            out.append((start, end, word))
            last_owner = -1
    return out


def phrase_time(words: list[tuple[float, float, str]], phrase: str) -> float | None:
    """Momento em que a narração começa a falar o trecho."""
    target = [norm(w) for w in phrase.split()]
    keys = [norm(w[2]) for w in words]
    for i in range(len(keys) - len(target) + 1):
        if keys[i : i + len(target)] == target:
            return words[i][0]
    return None


def captions(words: list[tuple[float, float, str]]) -> list[tuple[float, float, str]]:
    """Agrupa as palavras em legendas curtas (até ~42 caracteres, quebra em pontuação)."""
    lines, current, start = [], [], 0.0
    for i, (w_start, w_end, word) in enumerate(words):
        if not current:
            start = w_start
        current.append(word)
        text = " ".join(current)
        last = i == len(words) - 1
        sentence_end = word.endswith((".", "!", "?"))
        pause = word.endswith((",", ":")) and len(text) > 18
        if last or len(text) >= 42 or sentence_end or pause:
            end = w_end if last else max(w_end, words[i + 1][0] - 0.05)
            lines.append((start, end, text))
            current = []
    return lines


def mark_terms(text: str, phrases: list[str]) -> str:
    """Termos do sistema em destaque na legenda: âmbar e sublinhado."""
    for phrase in sorted(phrases, key=len, reverse=True):
        text = re.sub(
            rf"(?<![\w{{]){re.escape(phrase)}(?!\w)",
            lambda m: f"{{\\c{HIGHLIGHT}\\u1}}{m.group(0)}{{\\c&HFFFFFF&\\u0}}",
            text,
            flags=re.IGNORECASE,
        )
    return text


def ts(seconds: float, ass: bool = True) -> str:
    h, rem = divmod(max(seconds, 0), 3600)
    m, s = divmod(rem, 60)
    if ass:
        return f"{int(h)}:{int(m):02d}:{s:05.2f}"
    return f"{int(h):02d}:{int(m):02d}:{int(s):02d},{int((s % 1) * 1000):03d}"


def highlight_events(box: list[int], start: float, end: float) -> list[str]:
    """Moldura âmbar em volta do elemento + sublinhado que se "desenha" da esquerda pra direita."""
    pad = 10
    x1, y1, x2, y2 = box[0] - pad, box[1] - pad, box[2] + pad, box[3] + pad
    x1, y1, x2, y2 = max(x1, 4), max(y1, 4), min(x2, 1916), min(y2, 1066)
    rect = f"m {x1} {y1} l {x2} {y1} l {x2} {y2} l {x1} {y2}"
    under_y1, under_y2 = min(y2 + 6, 1068), min(y2 + 16, 1076)
    bar = f"m {x1} {under_y1} l {x2} {under_y1} l {x2} {under_y2} l {x1} {under_y2}"
    common = r"\an7\pos(0,0)\shad0"
    t0, t1 = ts(start), ts(end)
    return [
        # leve preenchimento para "acender" a área
        f"Dialogue: 2,{t0},{t1},Draw,,0,0,0,,{{{common}\\bord0\\1c{HIGHLIGHT}\\1a&HD8&"
        f"\\fad(250,250)\\p1}}{rect}{{\\p0}}",
        # contorno
        f"Dialogue: 3,{t0},{t1},Draw,,0,0,0,,{{{common}\\bord5\\3c{HIGHLIGHT}\\1a&HFF&"
        f"\\fad(250,250)\\p1}}{rect}{{\\p0}}",
        # sublinhado varrendo
        f"Dialogue: 4,{t0},{t1},Draw,,0,0,0,,{{{common}\\bord0\\1c{HIGHLIGHT}\\fad(150,250)"
        f"\\clip({x1},0,{x1},1080)\\t(0,450,\\clip({x1},0,{x2},1080))\\p1}}{bar}{{\\p0}}",
    ]


ASS_HEADER = """[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,Noto Sans,46,&H00FFFFFF,&H00FFFFFF,&H00000000,&H20201A33,1,0,0,0,100,100,0,0,3,18,0,2,200,200,64,1
Style: Label,Noto Sans,32,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00EB6325,1,0,0,0,100,100,0,0,3,14,0,7,22,22,20,1
Style: Draw,Noto Sans,20,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def duration(path: Path) -> float:
    out = subprocess.run(
        ["ffprobe", "-v", "quiet", "-print_format", "json", "-show_format", str(path)],
        capture_output=True,
        text=True,
        check=True,
    )
    return float(json.loads(out.stdout)["format"]["duration"])


MUSIC_VOLUME = 0.22  # trilha bem baixa: a voz é o que importa


def add_music(video: Path, seed: int = 1) -> None:
    """Põe a trilha de fundo no vídeo pronto. A música abaixa sozinha enquanto a narração fala."""
    import make_music

    music = make_music.render(duration(video), WORK / "audio" / f"musica-{video.stem}.wav", seed)
    mixed = video.with_name(f"{video.stem}.musica.mp4")
    subprocess.run(
        [
            "ffmpeg", "-y", "-loglevel", "error", "-i", str(video), "-i", str(music),
            "-filter_complex",
            "[0:a]asplit=2[voz][chave];"
            f"[1:a]aformat=sample_rates=48000:channel_layouts=stereo,volume={MUSIC_VOLUME}[m];"
            "[m][chave]sidechaincompress=threshold=0.03:ratio=5:attack=40:release=700[fundo];"
            "[voz][fundo]amix=inputs=2:duration=first:normalize=0[a]",
            "-map", "0:v", "-map", "[a]", "-c:v", "copy",
            "-c:a", "aac", "-b:a", AUDIO_BITRATE, "-ar", "48000", "-movflags", "+faststart",
            str(mixed),
        ],
        check=True,
    )
    mixed.replace(video)


def render_scene(index: int, scene: tuple, raw_words: list, boxes: dict) -> tuple[Path, float, list]:
    scene_id, image, label, text, highlights = scene
    audio = WORK / "audio" / f"{scene_id}.mp3"
    pad_before, pad_after = 0.35, 0.9
    total = pad_before + duration(audio) + pad_after
    words = with_written_words(raw_words, text)
    caps = [(s + pad_before, e + pad_before, t) for s, e, t in captions(words)]
    terms = [phrase for phrase, _ in highlights]

    events = [
        f"Dialogue: 5,{ts(s)},{ts(e)},Cap,,0,0,0,,{mark_terms(t, terms)}" for s, e, t in caps
    ]
    if label:
        events.append(f"Dialogue: 6,{ts(0)},{ts(total)},Label,,0,0,0,,{label}")
    # Cada destaque fica até o próximo começar (ou até o fim da cena).
    timed = []
    for phrase, target in highlights:
        when = phrase_time(words, phrase)
        target_box = boxes.get(image, {}).get(target)
        if when is None or target_box is None:
            print(f"  aviso: destaque '{phrase}' ({target}) não encaixou")
            continue
        timed.append((when + pad_before, target_box))
    timed.sort()
    for i, (start, target_box) in enumerate(timed):
        end = timed[i + 1][0] if i + 1 < len(timed) else total - 0.2
        events.extend(highlight_events(target_box, start, end))

    ass = WORK / "scenes" / f"{scene_id}.ass"
    ass.write_text(ASS_HEADER + "\n".join(events) + "\n", encoding="utf-8")

    src = WORK / "cards" / f"{image[5:]}.png" if image.startswith("card:") else SHOTS / f"{image}.png"
    # Imagem parada (sem zoom: o zoom do ffmpeg arredonda a posição e faz a tela tremer).
    vf = (
        "scale=1920:1080:flags=lanczos,format=yuv420p,"
        f"subtitles={ass}:fontsdir=/usr/share/fonts,"
        f"fade=t=in:st=0:d=0.35,fade=t=out:st={total - 0.35:.2f}:d=0.35"
    )
    out = WORK / "scenes" / f"{index:02d}-{scene_id}.mp4"
    subprocess.run(
        [
            "ffmpeg", "-y", "-loglevel", "error",
            "-loop", "1", "-framerate", "30", "-i", str(src),
            "-i", str(audio),
            "-filter_complex",
            f"[0:v]{vf}[v];[1:a]adelay={int(pad_before * 1000)}:all=1,apad[a]",
            "-map", "[v]", "-map", "[a]", "-t", f"{total:.2f}",
            "-c:v", "libx264", "-preset", "medium", "-crf", str(CRF), "-tune", "stillimage",
            "-g", "300",
            "-pix_fmt", "yuv420p", "-r", "30",
            "-c:a", "aac", "-b:a", AUDIO_BITRATE, "-ar", "48000",
            str(out),
        ],
        check=True,
    )
    return out, total, caps
