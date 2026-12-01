
import aud
import os
import random


# ==================================================
# SISTEMA UNIVERSAL DE AUDIO DAS ARMAS
# UM "BANCO" DE SONS POR ARMA (weapon_id)
# COMPATIVEL COM A API ANTIGA DO AUDASPACE - UPBGE 0.2.5
# ==================================================

MAX_HANDLES = 32

_device = None
_handles = []

# weapon_id -> {
#   "sounds": {chave: aud.Factory},
#   "events": {"draw": [(frame, chave)], "reload": [...]},
#   "low_ammo_threshold": int,
#   "fire_selection": str,
#   "last_action": str | None,
#   "last_frame": float
# }
_banks = {}


# ==================================================
# INICIALIZACAO (UMA VEZ POR ARMA)
# ==================================================

def initialize(config, sound_dir, weapon_id):

    global _device

    try:

        if _device is None:
            _device = aud.device()

        if _device is None:
            print("ERRO: DISPOSITIVO DE AUDIO INDISPONIVEL!")
            return False

    except Exception as erro:

        print("ERRO AO ACESSAR AUDIO:", erro)
        return False

    bank = {
        "sounds": {},
        "events": {"draw": [], "reload": []},
        "low_ammo_threshold": 0,
        "fire_selection": "random",
        "last_action": None,
        "last_frame": 0.0
    }

    # CARREGAR ARQUIVOS

    if config.has_section("SOUNDS"):

        for key, value in config.items("SOUNDS"):

            filename = value.split(",")[0].strip()

            if not filename.lower().endswith(".wav"):
                continue

            path = os.path.join(sound_dir, filename)

            if not os.path.isfile(path):
                print("AUDIO NAO ENCONTRADO:", weapon_id, filename)
                continue

            try:
                bank["sounds"][key] = aud.Factory(path)
            except Exception as erro:
                print("ERRO AO CARREGAR AUDIO:", filename, erro)

    # CONFIGURACOES

    bank["low_ammo_threshold"] = config.getint(
        "SOUNDS",
        "low_ammo_threshold",
        fallback=0
    )

    bank["fire_selection"] = config.get(
        "SOUNDS",
        "fire_sound_selection",
        fallback="random"
    ).strip().lower()

    # EVENTOS DE DRAW E RELOAD

    if config.has_section("SOUNDS"):

        for key, value in config.items("SOUNDS"):

            for animation in ("draw", "reload"):

                if not key.startswith(animation + "_sound_"):
                    continue

                try:

                    filename, frame = value.rsplit(",", 1)
                    frame = float(frame.strip())

                    if key in bank["sounds"]:
                        bank["events"][animation].append((frame, key))

                except Exception:

                    print("EVENTO INVALIDO:", weapon_id, key)

    for animation in bank["events"]:
        bank["events"][animation].sort()

    _banks[weapon_id] = bank

    print("AUDIO INICIALIZADO:", weapon_id, "|", len(bank["sounds"]), "SONS")

    return True


def is_initialized(weapon_id):

    return weapon_id in _banks


# ==================================================
# REPRODUZIR AUDIO
# ==================================================

def _remember(handle):

    _handles.append(handle)

    if len(_handles) > MAX_HANDLES:
        del _handles[:len(_handles) - MAX_HANDLES]


def play_sound(weapon_id, sound_key):

    bank = _banks.get(weapon_id)

    if bank is None or _device is None:
        return None

    sound = bank["sounds"].get(sound_key)

    if sound is None:
        return None

    try:

        handle = _device.play(sound)

        if handle is not None:
            _remember(handle)

        return handle

    except Exception as erro:

        print("ERRO AO REPRODUZIR:", weapon_id, sound_key, erro)

    return None


# ==================================================
# ACOMPANHAR ANIMACOES (DRAW / RELOAD)
# ==================================================

def update_animation(armature, config, weapon_id):

    bank = _banks.get(weapon_id)

    if bank is None:
        return

    try:

        if not armature.isPlayingAction(0):

            bank["last_action"] = None
            return

        action_name = armature.getActionName(0)
        current_frame = armature.getActionFrame(0)

    except Exception:

        return

    # IDENTIFICAR ANIMACAO

    animation = None

    for name in ("draw", "reload"):

        if not config.has_option("ANIMATIONS", name):
            continue

        configured_action = config.get(
            "ANIMATIONS",
            name
        ).split(",")[0].strip()

        if action_name == configured_action:

            animation = name
            break

    if animation is None:

        bank["last_action"] = None
        return

    # DETECTAR INICIO DA ANIMACAO

    if (
        bank["last_action"] != action_name
        or current_frame < bank["last_frame"]
    ):

        try:

            start_frame = float(
                config.get(
                    "ANIMATIONS",
                    animation
                ).split(",")[1].strip()
            )

        except Exception:

            start_frame = 1.0

        bank["last_action"] = action_name
        bank["last_frame"] = start_frame - 0.001

    previous_frame = bank["last_frame"]

    # EXECUTAR EVENTOS

    for frame, sound_key in bank["events"][animation]:

        if previous_frame < frame <= current_frame:

            play_sound(weapon_id, sound_key)

    bank["last_frame"] = current_frame


# ==================================================
# DISPARO NORMAL + AVISO DE POUCA MUNICAO
# ==================================================

def play_fire(ammo, magazine_before, weapon_id):

    bank = _banks.get(weapon_id)

    if bank is None:
        return

    fire_sounds = [
        key
        for key in ("fire_sound_1", "fire_sound_2")
        if key in bank["sounds"]
    ]

    if fire_sounds:

        if bank["fire_selection"] == "random":
            selected = random.choice(fire_sounds)
        else:
            selected = fire_sounds[0]

        play_sound(weapon_id, selected)

    if (
        0 < magazine_before <= bank["low_ammo_threshold"]
        and ammo["magazine"] < magazine_before
    ):
        play_sound(weapon_id, "low_ammo_sound")


# ==================================================
# CARREGADOR VAZIO
# ==================================================

def play_empty(weapon_id):

    handle = play_sound(weapon_id, "empty_sound")

    if handle is not None:

        try:
            handle.volume = 1.0
            handle.pitch = 1.0
        except Exception:
            pass


# ==================================================
# PARAR AUDIO (USADO NA TROCA DE ARMA)
# ==================================================

def stop_all():

    for handle in _handles:

        try:
            handle.stop()
        except Exception:
            pass

    del _handles[:]

    for bank in _banks.values():

        bank["last_action"] = None
        bank["last_frame"] = 0.0
