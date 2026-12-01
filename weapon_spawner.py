
# ============================================================
# WEAPON SPAWNER
# UPBGE 0.2.5b
# ============================================================

import bge
import weapon_world
import weapon_base
import weapon_registry


# ------------------------------------------------------------
# CONFIGURACOES
# ------------------------------------------------------------


WEAPON_ID_PROPERTY = "weapon_id"

SPAWNED_PROPERTY = "weapon_spawned"


# ------------------------------------------------------------
# CONTROLE DA BIBLIOTECA
# ------------------------------------------------------------

weapon_templates = {}
initial_ammo = {}



def load_weapon_library(weapon_id):

    if weapon_id in weapon_templates:
        return weapon_templates[weapon_id]

    definition = weapon_registry.get_definition(weapon_id)

    if definition is None:
        print("ARMA NAO CADASTRADA:", weapon_id)
        return None

    scene = bge.logic.getCurrentScene()

    weapon_world.update()

    object_name = definition["world_object"]

    template = scene.objectsInactive.get(object_name)

    if template is None:
        print("AGUARDANDO MODELO:", object_name)
        return None

    weapon_templates[weapon_id] = template

    print("MODELO CARREGADO:", object_name)

    return template

def load_initial_ammo(weapon_id):

    if weapon_id in initial_ammo:
        return initial_ammo[weapon_id]

    definition = weapon_registry.get_definition(weapon_id)

    if definition is None:
        print("ERRO: ARMA NAO CADASTRADA:", weapon_id)
        return None

    try:

        config_dir = definition["config_dir"]

        config = weapon_base.load_weapon_config(
            bge.logic.expandPath(config_dir)
        )

        if config is None:
            print("ERRO: CONFIG NAO ENCONTRADO:", weapon_id)
            return None

        ammo = weapon_base.initialize_ammo(config)

        initial_ammo[weapon_id] = ammo

        print(
            "MUNICAO INICIAL CARREGADA:",
            weapon_id,
            "|",
            ammo["magazine"],
            "/",
            ammo["reserve"]
        )

        return ammo

    except Exception as error:

        print("ERRO AO CARREGAR MUNICÃO:", weapon_id, error)

        return None




# ------------------------------------------------------------
# CRIAR ARMA NO LOCAL DO EMPTY
# ------------------------------------------------------------

def spawn_weapon(spawner):

    scene = bge.logic.getCurrentScene()

    if spawner.get(SPAWNED_PROPERTY, False):
        return False

    # Identificar arma pelo Empty
    weapon_id = spawner.get(WEAPON_ID_PROPERTY)

    if not weapon_id:

        print("ERRO: EMPTY SEM WEAPON_ID:", spawner.name)
        return False

    if not weapon_registry.is_registered(weapon_id):

        print("ERRO: ARMA NAO CADASTRADA:", weapon_id)
        return False

    # Carregar modelo correspondente
    template = load_weapon_library(weapon_id)

    if template is None:
        return False

    # Carregar municao correspondente
    ammo = load_initial_ammo(weapon_id)

    if ammo is None:
        return False

    try:

        weapon = scene.addObject(
            template,
            spawner,
            0
        )

        if weapon is None:
            return False

        weapon.worldPosition = spawner.worldPosition.copy()
        weapon.worldOrientation = spawner.worldOrientation.copy()

        # Identificar a arma
        weapon["weapon_id"] = weapon_id
        weapon["is_weapon_pickup"] = True

        # Municao vinda do config.txt
        weapon["pickup_magazine"] = ammo["magazine"]
        weapon["pickup_reserve"] = ammo["reserve"]
        weapon["pickup_magazine_capacity"] = ammo["magazine_capacity"]
        weapon["pickup_max_reserve"] = ammo["max_reserve"]

        # Marcar Empty como utilizado
        spawner[SPAWNED_PROPERTY] = True

        print(
            "ARMA CRIADA:",
            weapon.name,
            "| ID:",
            weapon_id,
            "| INSTANCIADOR:",
            spawner.name,
            "| MUNICÃO:",
            ammo["magazine"],
            "/",
            ammo["reserve"]
        )

        return True

    except Exception as error:

        print("ERRO AO CRIAR ARMA:", error)

        return False


# ------------------------------------------------------------
# INICIALIZAR INSTANCIADORES
# ------------------------------------------------------------


def initialize():

    scene = bge.logic.getCurrentScene()

    spawners = []

    for obj in scene.objects:

        weapon_id = obj.get(WEAPON_ID_PROPERTY)

        is_pickup = obj.get("is_weapon_pickup", False)

        if weapon_id and not is_pickup:
            spawners.append(obj)

    if not spawners:
        print("NENHUM SPAWNER COM WEAPON_ID ENCONTRADO!")
        return

    for spawner in spawners:

        spawn_weapon(spawner)


# ------------------------------------------------------------
# MAIN
# ------------------------------------------------------------

def main():

    initialize()
