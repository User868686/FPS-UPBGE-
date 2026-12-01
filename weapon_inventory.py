
import bge


# ==================================================
# CRIAR INVENTARIO
# ==================================================

def create_inventory():

    return {
        "weapons": {},
        "slots": {},
        "equipped": None,
        "ammo_pools": {}
    }


# ==================================================
# OBTER INVENTARIO
# ==================================================

def get_inventory():

    data = bge.logic.globalDict

    if "weapon_inventory" not in data:
        data["weapon_inventory"] = create_inventory()

    return data["weapon_inventory"]


# ==================================================
# VERIFICAR POSSE DA ARMA
# ==================================================

def owns_weapon(weapon_id):

    inventory = get_inventory()

    return weapon_id in inventory["weapons"]


# ==================================================
# REGISTRAR ARMA
# ==================================================
def register_weapon(weapon_id, ammo, slot, ammo_type):

    inventory = get_inventory()

    if owns_weapon(weapon_id):
        return False

    max_reserve = ammo.get("max_reserve", 0)

    pool = inventory["ammo_pools"].get(ammo_type)

    if pool is None:

        inventory["ammo_pools"][ammo_type] = {
            "reserve": 0,
            "max_reserve": max_reserve
        }

    else:

        pool["max_reserve"] = max(
            pool["max_reserve"],
            max_reserve
        )

    weapon_ammo = {
        "magazine": ammo.get("magazine", 0),
        "reserve": 0,
        "magazine_capacity": ammo.get("magazine_capacity", 0),
        "max_reserve": max_reserve,
        "ammo_type": ammo_type,
        "empty_hold_pending": False,
        "empty_hold_active": False
    }

    inventory["weapons"][weapon_id] = {
        "slot": slot,
        "ammo": weapon_ammo
    }

    inventory["slots"][slot] = weapon_id

    sync_ammo(weapon_id)

    if inventory["equipped"] is None:
        inventory["equipped"] = weapon_id

    print("ARMA REGISTRADA:", weapon_id)
    print("SLOT:", slot)
    print("CALIBRE:", ammo_type)

    return True

# ==================================================
# SINCRONIZAR RESERVA
# ==================================================

def sync_ammo(weapon_id):

    inventory = get_inventory()

    record = inventory["weapons"].get(weapon_id)

    if record is None:
        return None

    ammo = record["ammo"]
    ammo_type = ammo["ammo_type"]

    pool = inventory["ammo_pools"].get(ammo_type)

    if pool is None:
        return None

    ammo["reserve"] = pool["reserve"]
    ammo["max_reserve"] = pool["max_reserve"]

    return ammo


# ==================================================
# OBTER MUNICACAO
# ==================================================

def get_ammo(weapon_id):

    inventory = get_inventory()

    record = inventory["weapons"].get(weapon_id)

    if record is None:
        return None

    return sync_ammo(weapon_id)


# ==================================================
# OBTER RESERVA POR CALIBRE
# ==================================================

def get_ammo_pool(ammo_type):

    inventory = get_inventory()

    return inventory["ammo_pools"].get(ammo_type)


# ==================================================
# ATUALIZAR RESERVA COMPARTILHADA
# ==================================================

def set_reserve(ammo_type, amount):

    inventory = get_inventory()

    pool = inventory["ammo_pools"].get(ammo_type)

    if pool is None:
        return False

    pool["reserve"] = max(
        0,
        min(amount, pool["max_reserve"])
    )

    for weapon_id, record in inventory["weapons"].items():

        if record["ammo"]["ammo_type"] == ammo_type:
            sync_ammo(weapon_id)

    return True


# ==================================================
# REMOVER ARMA DO INVENTARIO
# ==================================================

def release_weapon(weapon_id):

    inventory = get_inventory()

    record = inventory["weapons"].get(weapon_id)

    if record is None:
        return None

    current_ammo = sync_ammo(weapon_id)

    if current_ammo is None:
        return None

    ammo = dict(current_ammo)
    ammo_type = ammo["ammo_type"]

    slot = record["slot"]

    if inventory["slots"].get(slot) == weapon_id:
        del inventory["slots"][slot]

    del inventory["weapons"][weapon_id]

    if inventory["equipped"] == weapon_id:
        inventory["equipped"] = None

    remaining_weapons = [
        record
        for record in inventory["weapons"].values()
        if record["ammo"].get("ammo_type") == ammo_type
    ]

    if not remaining_weapons:

        pool = inventory["ammo_pools"].get(ammo_type)

        if pool is not None:
            ammo["reserve"] = pool["reserve"]
            pool["reserve"] = 0

    for other_id, other_record in inventory["weapons"].items():

        if other_record["ammo"].get("ammo_type") == ammo_type:
            sync_ammo(other_id)

    print("ARMA REMOVIDA:", weapon_id)
    print(
        "MUNICAO TRANSFERIDA:",
        ammo["magazine"],
        "/",
        ammo.get("reserve", 0)
    )

    return ammo


# ==================================================
# EQUIPAR ARMA
# ==================================================

def equip_weapon(weapon_id):

    inventory = get_inventory()

    if not owns_weapon(weapon_id):
        return False

    inventory["equipped"] = weapon_id

    print("ARMA EQUIPADA:", weapon_id)

    return True


# ==================================================
# EQUIPAR ARMA PELO SLOT
# ==================================================

def equip_slot(slot):

    inventory = get_inventory()

    weapon_id = inventory["slots"].get(slot)

    if weapon_id is None:
        return False

    return equip_weapon(weapon_id)


# ==================================================
# OBTER ARMA DO SLOT
# ==================================================

def get_slot_weapon(slot):

    inventory = get_inventory()

    return inventory["slots"].get(slot)


# ==================================================
# OBTER ARMA EQUIPADA
# ==================================================

def get_equipped():

    inventory = get_inventory()

    return inventory.get("equipped")


# ==================================================
# VERIFICAR ARMA EQUIPADA
# ==================================================

def has_equipped_weapon():

    return get_equipped() is not None


# ==================================================
# ADICIONAR MUNICACAO AO POOL
# ==================================================

def add_ammo_to_pool(ammo_type, amount):

    inventory = get_inventory()

    pool = inventory["ammo_pools"].get(ammo_type)

    print("DEBUG ADD AMMO - CALIBRE:", ammo_type)
    print("DEBUG ADD AMMO - QUANTIDADE:", amount)
    print("DEBUG ADD AMMO - POOL:", pool)

    if pool is None:
        return 0, amount

    available_space = max(
        0,
        pool["max_reserve"] - pool["reserve"]
    )

    added = min(amount, available_space)
    remaining = amount - added

    pool["reserve"] += added

    # Atualizar todas as armas que utilizam esse calibre.
    for weapon_id, record in inventory["weapons"].items():

        if record["ammo"]["ammo_type"] == ammo_type:
            sync_ammo(weapon_id)

    print("MUNICAO ADICIONADA:", added)
    print("MUNICAO RESTANTE:", remaining)
    print("POOL FINAL:", pool)

    return added, remaining


# ==================================================
# EQUIPAR A PROXIMA ARMA DISPONIVEL
# (USADO APOS SOLTAR A ARMA EQUIPADA)
# ==================================================

def equip_next_available(priority=("primary", "secondary")):

    inventory = get_inventory()

    for slot in priority:

        weapon_id = inventory["slots"].get(slot)

        if weapon_id is not None:
            return equip_weapon(weapon_id)

    for weapon_id in inventory["weapons"]:
        return equip_weapon(weapon_id)

    return False


# ==================================================
# O JOGADOR TEM UMA ARMA DESTE CALIBRE NO INVENTARIO?
# ==================================================

def has_ammo_type(ammo_type):

    inventory = get_inventory()

    for record in inventory["weapons"].values():

        if record["ammo"].get("ammo_type") == ammo_type:
            return True

    return False
