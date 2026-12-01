
# ==================================================
# REGISTRO CENTRAL DE ARMAS
# ==================================================

WEAPONS = {

    "glock18": {

        "name": "Glock 18",
        "category": "Pistol",
        "slot": "secondary",
        "ammo_type": "9mm",

        "world_file": "//Weapons/Glock18/w_glock18.blend",
        "world_object": "w_glock18",

        "viewmodel_file": "//Weapons/Glock18/vm_glock18.blend",
        "config_dir": "//Weapons/Glock18",

        "safety_offsets": (0.07, 0.16, 0.025),

        "audio_path": "//Assets/Sounds/Glock1"

    },

    "m4a1s": {

        "name": "M4A1-S",
        "category": "Rifle",
        "slot": "primary",
        "ammo_type": "5.56mm",

        "world_file": "//Weapons/M4A1-s/w_m4a1-s.blend",
        "world_object": "w_m4a1-s",

        "viewmodel_file": "//Weapons/M4A1-s/vm_m4a1-s.blend",
        "config_dir": "//Weapons/M4A1-s",

        "safety_offsets": (0.07, 0.16, 0.025),

        "audio_path": "//Assets/Sounds/M4a1-s"

    }

}


# ==================================================
# OBTER DEFINICAO
# ==================================================

def get_definition(weapon_id):

    return WEAPONS.get(weapon_id)


# ==================================================
# OBTER CATEGORIA
# ==================================================

def get_category(weapon_id):

    definition = get_definition(weapon_id)

    if definition is None:
        return None

    return definition["category"]


# ==================================================
# OBTER SLOT
# ==================================================

def get_slot(weapon_id):

    definition = get_definition(weapon_id)

    if definition is None:
        return None

    return definition["slot"]


# ==================================================
# OBTER CALIBRE
# ==================================================

def get_ammo_type(weapon_id):

    definition = get_definition(weapon_id)

    if definition is None:
        return None

    return definition["ammo_type"]


# ==================================================
# OBTER IDS DAS ARMAS
# ==================================================

def get_weapon_ids():

    return list(WEAPONS.keys())


# ==================================================
# VERIFICAR REGISTRO
# ==================================================

def is_registered(weapon_id):

    return weapon_id in WEAPONS
