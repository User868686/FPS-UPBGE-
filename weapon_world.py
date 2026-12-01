
import weapon_inventory
import weapon_registry
import bge
import time

from mathutils import Vector


# ==================================================
# CONFIGURACOES GERAIS
# ==================================================

PICKUP_LOCK_TIME = 1.0

SPAWN_DISTANCE = 0.65
SPAWN_HEIGHT = -0.1

DROP_IMPULSE = 1.5
DROP_UP_IMPULSE = 2.0

DROP_ROTATION_X = 2.5
DROP_ROTATION_Y = 0.0
DROP_ROTATION_Z = 1.5

PICKUP_DISTANCE = 2.0
AMMO_BOX_OBJECT = "AmmoBox_9mm"
# Protecao contra atravessamento (tunneling)
SAFETY_PROPERTY = "concrete"
SAFETY_MARGIN = 0.035
SAFETY_MIN_DISTANCE = 0.0005

DEFAULT_SAFETY_OFFSETS = (0.07, 0.16, 0.025)


# Cada ponto guarda sua posicao mundial do frame anterior.
SAFETY_POINT_KEYS = (
    ("_ww_s0x", "_ww_s0y", "_ww_s0z"),
    ("_ww_s1x", "_ww_s1y", "_ww_s1z"),
    ("_ww_s2x", "_ww_s2y", "_ww_s2z"),
    ("_ww_s3x", "_ww_s3y", "_ww_s3z"),
    ("_ww_s4x", "_ww_s4y", "_ww_s4z"),
    ("_ww_s5x", "_ww_s5y", "_ww_s5z"),
    ("_ww_s6x", "_ww_s6y", "_ww_s6z")
)


# Controle individual dos modelos e bibliotecas.
weapon_templates = {}
library_requested = set()
# Controle de tempo de protecao dos pickups.
pickup_unlock_times = {}


# ==================================================
# IDENTIFICACAO E CARREGAMENTO DE ARMAS
# ==================================================

def get_weapon_definition(weapon_id):

    return weapon_registry.get_definition(weapon_id)


def _ensure_weapon_template(weapon_id):

    

    definition = get_weapon_definition(weapon_id)

    if definition is None:
        print("ARMA NAO CADASTRADA:", weapon_id)
        return None

    if weapon_id in weapon_templates:
        return weapon_templates[weapon_id]

    logic = bge.logic
    scene = logic.getCurrentScene()

    object_name = definition["world_object"]
    file_path = definition["world_file"]

    template = scene.objectsInactive.get(object_name)

    if template is not None:

        weapon_templates[weapon_id] = template


        print("WORLD MODEL ENCONTRADO:", object_name)

        return template

    if file_path not in library_requested:

        try:

            logic.LibLoad(
                logic.expandPath(file_path),
                "Scene",
                verbose=True
            )

            library_requested.add(file_path)

            print("CARREGANDO WORLD MODEL:", weapon_id)

        except Exception as erro:

            print("ERRO AO CARREGAR WORLD MODEL:", erro)
            return None

    template = scene.objectsInactive.get(object_name)

    if template is not None:

        weapon_templates[weapon_id] = template


        print("WORLD MODEL ENCONTRADO:", object_name)

        return template

    return None


# ==================================================
# MODELO DA CAIXA DE MUNICÃO
# ==================================================

def _get_ammo_box_mesh():

    scene = bge.logic.getCurrentScene()

    template = scene.objectsInactive.get(AMMO_BOX_OBJECT)

    if template is None:
        print("ERRO: AMMO BOX NAO ENCONTRADA:", AMMO_BOX_OBJECT)
        return None

    if not template.meshes:
        print("ERRO: AMMO BOX NAO POSSUI MALHA!")
        return None

    return template.meshes[0]


def _convert_pickup_to_ammo_visual(weapon):

    if weapon is None:
        return False

    try:

        ammo_mesh = _get_ammo_box_mesh()

        if ammo_mesh is None:
            return False

        # Troca somente a malha visual.
        # Preserva a malha de colisao original.
        weapon.replaceMesh(
            ammo_mesh,
            True,
            False
        )

        print("PICKUP CONVERTIDO VISUALMENTE PARA AMMO BOX")

        return True

    except Exception as erro:

        print("ERRO AO TROCAR MALHA PARA AMMO BOX:", erro)

        return False



# ==================================================
# FUNCOES INTERNAS DA PROTECAO FISICA
# ==================================================

def _get_safety_local_offsets(weapon=None):

    weapon_id = None

    if weapon is not None:

        try:
            weapon_id = weapon.get("weapon_id")
        except Exception:
            pass

    definition = get_weapon_definition(weapon_id)

    if definition is not None:
        offsets = definition.get(
            "safety_offsets",
            DEFAULT_SAFETY_OFFSETS
        )
    else:
        offsets = DEFAULT_SAFETY_OFFSETS

    offset_x, offset_y, offset_z = offsets

    return (
        Vector((0.0, 0.0, 0.0)),
        Vector((0.0, -offset_y, 0.0)),
        Vector((0.0, offset_y, 0.0)),
        Vector((-offset_x, 0.0, 0.0)),
        Vector((offset_x, 0.0, 0.0)),
        Vector((0.0, 0.0, -offset_z)),
        Vector((0.0, 0.0, offset_z))
    )


def _get_safety_sample_points(
    weapon,
    position=None,
    orientation=None
):

    if position is None:
        position = weapon.worldPosition.copy()

    if orientation is None:
        orientation = weapon.worldOrientation

    points = []

    for local_offset in _get_safety_local_offsets(weapon):
        points.append(position + orientation * local_offset)

    return points


def _save_safety_samples(weapon, points=None):

    if points is None:
        points = _get_safety_sample_points(weapon)

    for point, keys in zip(points, SAFETY_POINT_KEYS):

        weapon[keys[0]] = float(point.x)
        weapon[keys[1]] = float(point.y)
        weapon[keys[2]] = float(point.z)


def _get_safety_samples(weapon):

    try:

        points = []

        for keys in SAFETY_POINT_KEYS:

            points.append(Vector((
                weapon[keys[0]],
                weapon[keys[1]],
                weapon[keys[2]]
            )))

        return points

    except Exception:
        return None


def _check_weapon_tunneling(weapon):

    try:

        current_position = weapon.worldPosition.copy()

        current_points = _get_safety_sample_points(
            weapon,
            current_position
        )

        previous_points = _get_safety_samples(weapon)

        if previous_points is None:
            _save_safety_samples(weapon, current_points)
            return

        best_hit = None
        best_fraction = 2.0

        for index in range(7):

            ray_start = previous_points[index]
            ray_end = current_points[index]

            segment = ray_end - ray_start
            segment_length = segment.length

            if segment_length <= SAFETY_MIN_DISTANCE:
                continue

            hit_object, hit_point, hit_normal = weapon.rayCast(
                ray_end,
                ray_start,
                segment_length,
                SAFETY_PROPERTY,
                0,
                1,
                0
            )

            if hit_object is None:
                continue

            if hit_point is None or hit_normal is None:
                continue

            try:

                if not hit_object.get(SAFETY_PROPERTY, False):
                    continue

            except Exception:
                continue

            hit_point = Vector(hit_point)
            normal = Vector(hit_normal)

            if normal.length <= 0.0001:
                continue

            normal.normalize()

            segment_sq = segment.length_squared

            if segment_sq <= 0.0000001:
                continue

            fraction = (
                (hit_point - ray_start).dot(segment) /
                segment_sq
            )

            if fraction < -0.001 or fraction > 1.001:
                continue

            fraction = max(0.0, min(1.0, fraction))

            if fraction < best_fraction:

                best_fraction = fraction

                best_hit = (
                    index,
                    hit_point,
                    normal,
                    fraction
                )

        if best_hit is None:

            _save_safety_samples(weapon, current_points)
            return

        index, hit_point, normal, fraction = best_hit

        previous_center = previous_points[0]
        current_center = current_points[0]

        previous_offset = (
            previous_points[index] - previous_center
        )

        current_offset = (
            current_points[index] - current_center
        )

        impact_offset = (
            previous_offset +
            (current_offset - previous_offset) * fraction
        )

        corrected_position = (
            hit_point -
            impact_offset +
            normal * SAFETY_MARGIN
        )

        weapon.worldPosition = corrected_position

        velocity = weapon.getLinearVelocity()
        normal_speed = velocity.dot(normal)

        if normal_speed < 0.0:

            velocity -= normal * normal_speed

            weapon.setLinearVelocity(
                velocity,
                False
            )

        corrected_points = _get_safety_sample_points(weapon)

        _save_safety_samples(
            weapon,
            corrected_points
        )

    except Exception:

        try:
            _save_safety_samples(weapon)
        except Exception:
            pass


def _update_pickup_physics_safety():

    for weapon in get_pickup_weapons():
        _check_weapon_tunneling(weapon)


# ==================================================
# TEMPORIZADOR DE PROTECAO DOS PICKUPS
# ==================================================

def _update_pickup_locks():

    current_time = time.time()

    for weapon in get_pickup_weapons():

        try:

            if not weapon.get("pickup_ignore_player", False):
                continue

            unlock_time = pickup_unlock_times.get(weapon)

            if unlock_time is None:
                continue

            if current_time >= unlock_time:

                weapon["pickup_ignore_player"] = False

                pickup_unlock_times.pop(weapon, None)

                print("PROTECAO DESATIVADA:", weapon.name)

        except Exception as erro:
            print("ERRO AO ATUALIZAR BLOQUEIO:", erro)
            continue


# ==================================================
# ATUALIZAR SISTEMA
# ==================================================

def update():
    

    

    # Carrega antecipadamente os modelos cadastrados.
    for weapon_id in weapon_registry.get_weapon_ids():

        template = _ensure_weapon_template(weapon_id)


    # Atualiza os temporizadores dos pickups.
    _update_pickup_locks()

    # Mantem a protecao fisica funcionando normalmente.
    _update_pickup_physics_safety()


# ==================================================
# GRAVAR MUNICACAO NO OBJETO
# ==================================================

def save_weapon_data(weapon, weapon_id, ammo):
    weapon["pickup_type"] = "weapon"
    print("PICKUP CRIADO - ID:", weapon.get("weapon_id"))
    print("PICKUP CRIADO - POSICAO:", weapon.worldPosition)

    weapon["weapon_id"] = weapon_id
    weapon["is_weapon_pickup"] = True

    if ammo is None:
        ammo = {}

    weapon["pickup_magazine"] = ammo.get("magazine", 20)

    weapon["pickup_reserve"] = ammo.get("reserve", 30)

    weapon["pickup_magazine_capacity"] = ammo.get(
        "magazine_capacity",
        20
    )

    weapon["pickup_max_reserve"] = ammo.get(
        "max_reserve",
        120
    )


def update_pickup_ammo(weapon, ammo):

    if weapon is None or ammo is None:
        return False

    weapon["pickup_magazine"] = ammo.get("magazine", 0)
    weapon["pickup_reserve"] = ammo.get("reserve", 0)

    weapon["pickup_magazine_capacity"] = ammo.get(
        "magazine_capacity",
        0
    )

    weapon["pickup_max_reserve"] = ammo.get(
        "max_reserve",
        0
    )

    print(
        "MUNICAO RESTANTE NO CHAO:",
        weapon["pickup_magazine"],
        "/",
        weapon["pickup_reserve"]
    )

    return True


def get_player_camera(player):

    if player is None:
        return None

    try:
        for child in player.children:

            if child.name == "Camera":
                return child

    except Exception:
        pass

    try:
        return player.scene.active_camera
    except Exception:
        return None


# ==================================================
# LER MUNICACAO DO OBJETO
# ==================================================

def get_weapon_data(weapon):

    if weapon is None:
        return None

    weapon_id = weapon.get("weapon_id")

    if not weapon_id:
        print("ERRO: ARMA SEM WEAPON_ID!")
        return None

    if not weapon_registry.is_registered(weapon_id):
        print("ERRO: ARMA NAO CADASTRADA:", weapon_id)
        return None

    return {
        "weapon_id": weapon_id,

        "ammo": {
            "magazine": weapon.get("pickup_magazine", 20),

            "reserve": weapon.get("pickup_reserve", 30),

            "magazine_capacity": weapon.get(
                "pickup_magazine_capacity",
                20
            ),

            "max_reserve": weapon.get(
                "pickup_max_reserve",
                120
            )
        }
    }


# ==================================================
# LOCALIZAR ARMAS NO MUNDO
# ==================================================

def get_pickup_weapons():

    scene = bge.logic.getCurrentScene()

    weapons = []

    

    for obj in scene.objects:

        try:

            if obj.get("is_weapon_pickup", False):

                distance_info = "N/A"

               

                weapons.append(obj)

        except Exception:
            continue



    return weapons


# ==================================================
# ENCONTRAR ARMA MAIS PROXIMA
# ==================================================

def get_nearest_pickup(player):

    if player is None:
        return None

    # Atualiza a protecao antes de procurar uma arma.
    _update_pickup_locks()

    nearest_weapon = None
    nearest_distance = PICKUP_DISTANCE

    for weapon in get_pickup_weapons():

        try:

            distance = (
                weapon.worldPosition -
                player.worldPosition
            ).length
            print("NOME:", weapon.name)
            print("TIPO:", weapon.get("pickup_type", "weapon"))
            print("ID:", weapon.get("weapon_id"))
            print("DISTANCIA:", distance)
            print("--------------------------")
            print("PICKUP:", weapon.name)
            print("DISTANCIA PLAYER:", distance)
            print(
                "IGNORAR PLAYER:",
                weapon.get("pickup_ignore_player", False)
            )
            print("TIPO DO PICKUP:", weapon.get("pickup_type", "weapon"))
            print("ID DO PICKUP:", weapon.get("weapon_id"))
            # Armas ainda protegidas nao podem ser coletadas.
            if weapon.get("pickup_ignore_player", False):
                continue

            if distance <= nearest_distance:

                nearest_distance = distance
                nearest_weapon = weapon

        except Exception:
            continue
    print("DEBUG DISTANCIA LIMITE:", PICKUP_DISTANCE)
    print("DEBUG DISTANCIA FINAL:", nearest_distance)
    print("DEBUG PICKUP FINAL:", nearest_weapon)
    return nearest_weapon


# ==================================================
# VERIFICAR DISTANCIA PARA COLETA
# ==================================================

def is_near(player):

    return get_nearest_pickup(player) is not None


# ==================================================
# REMOVER ARMA DO MUNDO
# ==================================================

def remove_pickup(weapon):

    if weapon is None:
        return False

    try:

        weapon.endObject()

        print("ARMA REMOVIDA DO MUNDO!")

        return True

    except Exception as erro:

        print("ERRO AO REMOVER ARMA:", erro)

        return False


# ==================================================
# SOLTAR ARMA
# ==================================================

def drop(camera, ammo=None, weapon_id=None):

    scene = bge.logic.getCurrentScene()

    if camera is None:

        print("ERRO: CAMERA NAO ENCONTRADA!")

    if not weapon_id or not weapon_registry.is_registered(weapon_id):

        print("ERRO: WEAPON_ID INVALIDO PARA DROP:", weapon_id)
        return None
        

    template = _ensure_weapon_template(weapon_id)

    if template is None:

        print("WORLD MODEL AINDA NAO ESTA CARREGADO:", weapon_id)
        return None

    try:

        player = None

        try:
            player = camera.parent
        except Exception:
            player = None

        if player is not None:
            player_orientation = player.worldOrientation.copy()
        else:
            player_orientation = camera.worldOrientation.copy()

        direction = (
            player_orientation *
            Vector((0.0, 1.0, 0.0))
        ).normalized()

        spawn_position = (
            camera.worldPosition
            + direction * SPAWN_DISTANCE
            + Vector((0.0, 0.0, SPAWN_HEIGHT))
        )

        # Instancia o modelo correto.
        weapon = scene.addObject(
            template,
            camera,
            0
        )

        if weapon is None:

            print("ERRO: NAO FOI POSSIVEL INSTANCIAR A ARMA!")
            return None

        weapon.worldPosition = spawn_position

        print("NOVA ARMA CRIADA:", weapon.name)
        print("ID DO OBJETO:", weapon.get("weapon_id"))
        print("POSICAO:", weapon.worldPosition)

        weapon.worldOrientation = (
            player_orientation *
            template.worldOrientation
        )

        throw_velocity = (
            direction * DROP_IMPULSE
            + Vector((0.0, 0.0, DROP_UP_IMPULSE))
        )

        weapon.setLinearVelocity(
            throw_velocity,
            False
        )

        angular_velocity = Vector((
            DROP_ROTATION_X,
            DROP_ROTATION_Y,
            DROP_ROTATION_Z
        ))

        weapon.setAngularVelocity(
            angular_velocity,
            True
        )

        # Salva o ID e a municao.
        print("DROP: ANTES DE SAVE")
        save_weapon_data(
            weapon,
            weapon_id,
            ammo
        )
        print("DROP: DEPOIS DE SAVE")
        # Bloqueia a coleta por 1 segundo.
        weapon["pickup_ignore_player"] = True

        pickup_unlock_times[weapon] = (
            time.time() + PICKUP_LOCK_TIME
        )

        print("PROTECAO ATIVADA:", weapon.name)
        print("TEMPO DE BLOQUEIO:", PICKUP_LOCK_TIME)

        print("PROTECAO ATIVADA:", weapon.get("pickup_ignore_player"))
        print("TEMPO DE BLOQUEIO:", PICKUP_LOCK_TIME)

        print("DROP: ANTES DE SAFETY")
        _save_safety_samples(weapon)
        print("DROP: DEPOIS DE SAFETY")

        print("ARMA SOLTA NO MUNDO:", weapon_id)
        print("DEBUG: DROP FINALIZADO COM SUCESSO")
        return weapon

    except Exception as erro:

        print("ERRO AO SOLTAR ARMA:", erro)

        return None


# ==================================================
# COLETAR ARMA E ENVIAR AO INVENTARIO
# ==================================================


# ==================================================
# COLETAR ARMA E ENVIAR AO INVENTARIO
# ==================================================

def collect(player=None, by_touch=False):

    print("DEBUG: FUNCAO COLLECT INICIADA")

    if player is None:
        return False, None, False, 0, 0

    weapon = get_nearest_pickup(player)

    if weapon is not None:

        print("PICKUP SELECIONADO:", weapon.name)

        print(
            "DISTANCIA:",
            (weapon.worldPosition - player.worldPosition).length
        )

    print("DEBUG: PICKUP ENCONTRADO:", weapon)

    if weapon is None:
        return False, None, False, 0, 0

    weapon_data = get_weapon_data(weapon)

    print("ARMA SELECIONADA:", weapon.name)
    print("ID DA ARMA SELECIONADA:", weapon.get("weapon_id"))
    print("DEBUG: WEAPON DATA:", weapon_data)

    if weapon_data is None:
        return False, None, False, 0, 0

    weapon_id = weapon_data["weapon_id"]
    found_ammo = weapon_data["ammo"]

    # Pickup que ja foi coletado como arma:
    # agora contem somente municao excedente.
    if weapon.get("pickup_type", "weapon") == "ammo":

        ammo_type = weapon_registry.get_ammo_type(weapon_id)

        reserve = found_ammo.get("reserve", 0)

        if reserve <= 0:
            remove_pickup(weapon)
            return False, weapon_id, True, 0, 0

        # SO PEGA MUNICAO QUEM TEM NO INVENTARIO UMA ARMA DESTE CALIBRE.

        if not weapon_inventory.has_ammo_type(ammo_type):

            print("MUNICAO IGNORADA: SEM ARMA DESTE CALIBRE:", ammo_type)

            return False, weapon_id, True, 0, 0

        added, remaining = weapon_inventory.add_ammo_to_pool(
            ammo_type,
            reserve
        )

        print("MUNICACAO RECOLETADA:", added)
        print("MUNICACAO QUE PERMANECE:", remaining)

        if remaining > 0:

            residual_ammo = dict(found_ammo)
            residual_ammo["magazine"] = 0
            residual_ammo["reserve"] = remaining

            update_pickup_ammo(weapon, residual_ammo)

        else:

            remove_pickup(weapon)

        return True, weapon_id, True, added, remaining

    definition = weapon_registry.get_definition(weapon_id)

    if definition is None:

        print("ARMA NAO CADASTRADA:", weapon_id)

        return False, weapon_id, False, 0, 0

    slot = weapon_registry.get_slot(weapon_id)
    ammo_type = weapon_registry.get_ammo_type(weapon_id)

    print("DEBUG: SLOT:", slot)
    print("DEBUG: AMMO TYPE:", ammo_type)

    if slot is None or ammo_type is None:

        print("SLOT OU CALIBRE NAO CONFIGURADO:", weapon_id)

        return False, weapon_id, False, 0, 0

    # Reserva antiga preservada caso seja o mesmo calibre.
    released_reserve = 0

    # Verifica qual arma ocupa o slot encontrado.
    current_weapon = weapon_inventory.get_slot_weapon(slot)

    camera = get_player_camera(player)

    if current_weapon is not None:

        current_ammo = weapon_inventory.get_ammo(current_weapon)

        if current_ammo is None:

            print("ERRO: NAO FOI POSSIVEL OBTER MUNICACAO DA ARMA ATUAL")

            return False, weapon_id, False, 0, 0

        # Prepara a municao da arma que sera largada.
        drop_ammo = dict(current_ammo)

        same_ammo_type = (
            current_ammo.get("ammo_type") == ammo_type
        )

        # Mesmo calibre: reserva permanece com o jogador.
        if same_ammo_type:
            drop_ammo["reserve"] = 0

        dropped = drop(
            camera,
            drop_ammo,
            current_weapon
        )

        if dropped is None:

            print("ERRO: NAO FOI POSSIVEL LARGAR A ARMA ATUAL")
            print("DEBUG: DROP RETORNOU:", dropped)
            print("DEBUG: ANTES DE RELEASE WEAPON")

            return False, weapon_id, False, 0, 0
            print("DEBUG: DROP RETORNOU:", dropped)
            print("DEBUG: ANTES DE RELEASE WEAPON")
        # Remove a arma antiga do inventario.
        released_ammo = weapon_inventory.release_weapon(current_weapon)
        print("DEBUG: DEPOIS DE RELEASE WEAPON")
        if released_ammo is None:

            remove_pickup(dropped)

            print("ERRO: NAO FOI POSSIVEL LIBERAR A ARMA ATUAL")

            return False, weapon_id, False, 0, 0

        # Preserva a reserva somente quando os calibres forem iguais.
        if same_ammo_type:
            released_reserve = released_ammo.get("reserve", 0)

        print("DEBUG: ARMA ANTIGA REMOVIDA:", current_weapon)
        print("DEBUG: RESERVA PRESERVADA:", released_reserve)

    # Registra a nova arma no inventario.
    print("DEBUG: CHEGOU AO REGISTRO")
    print("DEBUG: ANTES DE REGISTER")
    print("DEBUG: WEAPON ID:", weapon_id)
    print("DEBUG: FOUND AMMO:", found_ammo)
    print("DEBUG: SLOT:", slot)
    print("DEBUG: AMMO TYPE:", ammo_type)






    print("DEBUG: AINDA POSSUI A ARMA?", weapon_inventory.owns_weapon(weapon_id))
    print("DEBUG: INVENTARIO:", weapon_inventory.get_inventory())
    registered = weapon_inventory.register_weapon(
        weapon_id,
        found_ammo,
        slot,
        ammo_type
    )
    print("DEBUG: RETORNO REGISTER:", registered)
    print("DEBUG: INVENTARIO APOS REGISTER:", weapon_inventory.get_inventory())
    print("DEBUG: REGISTERED:", registered)

    if not registered:

        print("ERRO: NAO FOI POSSIVEL REGISTRAR A ARMA:", weapon_id)

        return False, weapon_id, False, 0, 0

    # Soma a reserva encontrada com a reserva preservada.
    reserve_to_add = (
        found_ammo.get("reserve", 0) +
        released_reserve
    )

    print("DEBUG: RESERVA ENCONTRADA:", found_ammo.get("reserve", 0))
    print("DEBUG: RESERVA PRESERVADA:", released_reserve)
    print("DEBUG: TOTAL PARA ADICIONAR:", reserve_to_add)

    added, remaining = weapon_inventory.add_ammo_to_pool(
        ammo_type,
        reserve_to_add
    )

    print("DEBUG: MUNICAO ADICIONADA:", added)
    print("DEBUG: MUNICAO EXCEDENTE:", remaining)
    print("DEBUG: POOL FINAL:", weapon_inventory.get_ammo_pool(ammo_type))

    # O carregador pertence a nova arma.
    # O pickup mantem somente a municao excedente.
    if remaining > 0:

        residual_ammo = dict(found_ammo)

        residual_ammo["magazine"] = 0
        residual_ammo["reserve"] = remaining

        update_pickup_ammo(weapon, residual_ammo)
        

        weapon["pickup_type"] = "ammo"

        _convert_pickup_to_ammo_visual(weapon)

        print("DEBUG: PICKUP ORIGINAL AGORA:", weapon.name)
        print("DEBUG: TIPO DO PICKUP:", weapon.get("pickup_type"))
        print("DEBUG: ID DO PICKUP:", weapon.get("weapon_id"))




        print("MUNICAO EXCEDENTE MANTIDA NO PICKUP:", remaining)

    else:

        remove_pickup(weapon)

    print("COLETA CONCLUIDA:", weapon_id)

    return True, weapon_id, False, added, remaining
