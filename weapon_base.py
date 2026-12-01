
import configparser
import os
import bge
import weapon_inventory

# ==================================================
# CARREGAR CONFIGURACAO
# ==================================================

def load_weapon_config(weapon_folder):

    config_path = os.path.join(weapon_folder, "config.txt")

    if not os.path.exists(config_path):
        print("ERRO: CONFIG.TXT NAO ENCONTRADO!")
        return None

    config = configparser.ConfigParser()

    try:
        config.read(config_path, encoding="utf-8")
    except Exception as erro:
        print("ERRO AO LER CONFIG:", erro)
        return None

    print("CONFIGURACAO DA ARMA CARREGADA!")
    return config


# ==================================================
# EXECUTAR E REINICIAR ANIMACAO
# ==================================================

def play_weapon_animation(
    armature,
    config,
    animation_name,
    layer=0,
    blendin=0
):

    try:
        print("PLAY_WEAPON_ANIMATION CHAMADA:", animation_name)
        animation_data = config.get("ANIMATIONS", animation_name)

        action, start_frame, end_frame = [
            value.strip()
            for value in animation_data.split(",")
        ]

        start_frame = int(start_frame)
        end_frame = int(end_frame)

        # ==========================================
        # ANIMAR ARMA
        # ==========================================

        armature.stopAction(layer)

        armature.playAction(
            action,
            start_frame,
            end_frame,
            layer=layer,
            priority=10,
            blendin=blendin,
            play_mode=bge.logic.KX_ACTION_MODE_PLAY
        )
        print(
            "ARMA PLAYING ACTION 0:",
            armature.isPlayingAction(0)
        )

        print(
            "ARMA PLAYING ACTION 1:",
            armature.isPlayingAction(1)
        )
        print(
            "ANIMACAO DA ARMA:",
            action,
            "| FRAMES:",
            start_frame,
            "-", end_frame
        )

    except Exception as erro:

        print("ERRO AO EXECUTAR ANIMACAO DA ARMA:", animation_name, erro)
        return

    # ==========================================
# ANIMAR BRACOS COM ACTION INDEPENDENTE
# ==========================================

    arms_armature = bge.logic.globalDict.get("arms_armature")

    if arms_armature is not None:

        try:

            if config.has_option("ARMS_ANIMATIONS", animation_name):

                arms_animation_data = config.get(
                    "ARMS_ANIMATIONS",
                    animation_name
                )

                arms_action, arms_start, arms_end = [
                    value.strip()
                    for value in arms_animation_data.split(",")
                ]

                arms_start = int(arms_start)
                arms_end = int(arms_end)

                if layer == 0:
                    arms_armature.stopAction(1)

                arms_armature.stopAction(layer)

                arms_armature.playAction(
                    arms_action,
                    arms_start,
                    arms_end,
                    layer=layer,
                    priority=10,
                    blendin=blendin,
                    play_mode=bge.logic.KX_ACTION_MODE_PLAY
                )

                print(
                    "ANIMACAO DOS BRACOS:",
                    arms_action,
                    "| FRAMES:",
                    arms_start,
                    "-", arms_end
                )

            else:

                print(
                    "AVISO: ANIMACAO DOS BRACOS NAO CONFIGURADA:",
                    animation_name
                )

        except Exception as erro:

            print("ERRO AO ANIMAR OS BRACOS:", erro)

    else:

            print("AVISO: ARMATURE DOS BRACOS NAO ENCONTRADO!")



# ==================================================
# MANTER ULTIMO FRAME DE UMA ANIMACAO
# ==================================================

def hold_weapon_animation_last_frame(
    armature,
    config,
    animation_name,
    layer=0
):

    try:

        animation_data = config.get("ANIMATIONS", animation_name)

        action, start_frame, end_frame = [
            value.strip()
            for value in animation_data.split(",")
        ]

        end_frame = int(end_frame)

        armature.stopAction(layer)

        # REPETIR SOMENTE O FRAME FINAL

        armature.playAction(
            action,
            end_frame,
            end_frame,
            layer=layer,
            priority=10,
            blendin=0,
            play_mode=bge.logic.KX_ACTION_MODE_LOOP
        )

        print("ULTIMO FRAME MANTIDO:", action, end_frame)

    except Exception as erro:

        print("ERRO AO MANTER ULTIMO FRAME:", erro)


# ==================================================
# INICIALIZAR MUNICÃO
# ==================================================

def initialize_ammo(config):

    magazine_capacity = config.getint("AMMO", "magazine_capacity")
    starting_ammo = config.getint("AMMO", "starting_ammo")
    reserve_ammo = config.getint("AMMO", "reserve_ammo")
    max_reserve_ammo = config.getint("AMMO", "max_reserve_ammo")

    ammo = {

        "magazine": min(starting_ammo, magazine_capacity),
        "reserve": min(reserve_ammo, max_reserve_ammo),
        "magazine_capacity": magazine_capacity,
        "max_reserve": max_reserve_ammo,

        "empty_hold_pending": False,
        "empty_hold_active": False

    }

    print("MUNICAO INICIALIZADA!")
    print("CARREGADOR:", ammo["magazine"])
    print("RESERVA:", ammo["reserve"])

    return ammo


# ==================================================
# DISPARAR E CONSUMIR MUNICÃO
# ==================================================

def fire_weapon(armature, config, ammo):

    print("DEBUG: FIRE_WEAPON FOI CHAMADA")

    if ammo["magazine"] <= 0:

        if (
            ammo["reserve"] <= 0
            and not ammo.get("empty_hold_pending", False)
            and not ammo.get("empty_hold_active", False)
        ):

            print("MUNICAO TOTALMENTE ESGOTADA!")

            play_weapon_animation(
                armature,
                config,
                "shoot_empty"
            )

            ammo["empty_hold_pending"] = True

        elif ammo["reserve"] > 0:

            print("CARREGADOR VAZIO!")

        return False

    ammo["magazine"] -= 1

    print(
        "DISPARO! CARREGADOR:",
        ammo["magazine"],
        "/",
        ammo["magazine_capacity"],
        "| RESERVA:",
        ammo["reserve"]
    )

    if (
        ammo["magazine"] == 0
        and ammo["reserve"] == 0
    ):

        play_weapon_animation(
            armature,
            config,
            "shoot_empty"
        )

        ammo["empty_hold_pending"] = True
        ammo["empty_hold_active"] = False

    else:

        play_weapon_animation(
            armature,
            config,
            "shoot"
        )

    return True

######################################################
################# RELOAD #############################
######################################################
def start_reload(armature, config, ammo, data, weapon_id):

    reload_active_key = weapon_id + "_reload_active"
    reload_transferred_key = weapon_id + "_reload_transferred"

    if data.get(reload_active_key, False):
        return False

    if ammo["magazine"] >= ammo["magazine_capacity"]:
        return False

    ammo_type = ammo.get("ammo_type")

    if ammo_type is not None:

        pool = weapon_inventory.get_ammo_pool(ammo_type)

        if pool is None or pool["reserve"] <= 0:
            return False

    elif ammo["reserve"] <= 0:

        return False

    data[reload_active_key] = True
    data[reload_transferred_key] = False
    data[weapon_id + "_empty_pose_needed"] = False

    if (
        ammo.get("empty_hold_pending", False)
        or ammo.get("empty_hold_active", False)
    ):

        armature.stopAction(0)

        ammo["empty_hold_pending"] = False
        ammo["empty_hold_active"] = False

    play_weapon_animation(
        armature,
        config,
        "reload"
    )

    return True

# ==================================================
# ATUALIZAR RECARGA
# ==================================================

def update_reload(armature, ammo, config, data, weapon_id):

    reload_active_key = weapon_id + "_reload_active"
    reload_transferred_key = weapon_id + "_reload_transferred"

    if not data.get(reload_active_key, False):
        return

    transfer_frame = config.getint(
        "RELOAD",
        "ammo_transfer_frame"
    )

    if not armature.isPlayingAction(0):
        data[reload_active_key] = False
        data[reload_transferred_key] = False
        return

    current_frame = armature.getActionFrame(0)

    if (
        current_frame >= transfer_frame
        and not data.get(reload_transferred_key, False)
    ):

        missing_ammo = (
            ammo["magazine_capacity"] - ammo["magazine"]
        )

        if missing_ammo <= 0:
            data[reload_transferred_key] = True
            return

        ammo_type = ammo.get("ammo_type")

        if ammo_type is not None:

            pool = weapon_inventory.get_ammo_pool(ammo_type)

            if pool is not None:

                transferred = min(
                    missing_ammo,
                    ammo["reserve"],
                    pool["reserve"]
                )

                if transferred > 0:

                    ammo["magazine"] += transferred

                    weapon_inventory.set_reserve(
                        ammo_type,
                        pool["reserve"] - transferred
                    )

        else:

            transferred = min(
                missing_ammo,
                ammo["reserve"]
            )

            ammo["magazine"] += transferred
            ammo["reserve"] -= transferred

        data[reload_transferred_key] = True



# ==================================================
# INTERROMPER RECARGA
# ==================================================

def interrupt_reload(data, weapon_id):

    reload_active_key = weapon_id + "_reload_active"
    reload_transferred_key = weapon_id + "_reload_transferred"

    if not data.get(reload_active_key, False):
        return False

    data[reload_active_key] = False

    if data.get(reload_transferred_key, False):

        print(
            "RECARGA INTERROMPIDA! "
            "MUNICAO TRANSFERIDA PRESERVADA!"
        )

    else:

        print(
            "RECARGA INTERROMPIDA ANTES DA TRANSFERENCIA!"
        )

    return True
