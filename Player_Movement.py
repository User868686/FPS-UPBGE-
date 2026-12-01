
import bge
import math
from mathutils import Vector, Euler


# ==========================================
# CONFIGURACOES DE MOVIMENTO
# ==========================================

max_speed = 5.0
walk_speed = 2.0

ground_acceleration = 30.0
ground_braking = 60.0

air_acceleration = 8.0
air_friction = 1.05

jump_speed = 6.0


# ==========================================
# CONFIGURACOES WEAPON SWAY
# ==========================================


# Intensidade do movimento da arma conforme o movimento do mouse
MOUSE_SWAY = 0.3

# Limite máximo da inclinação lateral da arma pelo mouse
MAX_MOUSE_ROLL = 0.2

# Limite máximo da inclinação vertical da arma pelo mouse
MAX_MOUSE_PITCH = 0.15

# Intensidade do balanço da arma quando o personagem está parado
IDLE_AMOUNT = 0.004

# Velocidade do balanço da arma quando está parado
IDLE_SPEED = 0.45

# Intensidade do movimento da arma ao caminhar ou correr
MOVEMENT_AMOUNT = 0.01

# Velocidade do movimento da arma durante o deslocamento
MOVEMENT_SPEED = 3

# Intensidade do movimento vertical da arma durante o pulo
JUMP_AMOUNT = 0.01

# Intensidade da inclinação da arma durante o pulo
JUMP_ROTATION = 0.012

# Velocidade de resposta da posição da arma
POSITION_SMOOTHING = 1.0

# Velocidade de resposta da rotação da arma
ROTATION_SMOOTHING = 10

# Reduz a velocidade do balanço da arma enquanto caminha
WALK_SWAY_SPEED = 0.55

# Limite máximo do tempo entre atualizações para evitar saltos no movimento
MAX_DT = 0.05


# ==========================================
# CONFIGURACOES LANDING
# ==========================================

MAX_LANDING_IMPACT = 2

LANDING_MIN_SPEED = 0.2
LANDING_MAX_SPEED = 2

LANDING_SPRING = 5
LANDING_DAMPING = 3

LANDING_IMPULSE = 0.7

MAX_LANDING_SPEED_LOSS = 0.3


# ==========================================
# FUNCOES AUXILIARES
# ==========================================

def clamp(value, minimum, maximum):
    return max(minimum, min(maximum, value))


def smooth_factor(speed, dt):
    return 1.0 - math.exp(-speed * dt)


def angle_difference(current, previous):
    return (
        (current - previous + math.pi)
        % (2.0 * math.pi)
    ) - math.pi


def get_landing_factor(fall_speed):

    factor = (
        (fall_speed - LANDING_MIN_SPEED)
        /
        (LANDING_MAX_SPEED - LANDING_MIN_SPEED)
    )

    return clamp(factor, 0.0, 1.0)


# ==========================================
# CAMERA LANDING
# ==========================================

def update_landing(player, on_ground, dt):

    scene = bge.logic.getCurrentScene()

    camera_shake = scene.objects.get("Camera_Shake")

    if camera_shake is None:
        return

    if not player.get("landing_initialized", False):

        base_position = camera_shake.localPosition

        camera_shake["landing_base_x"] = base_position.x
        camera_shake["landing_base_y"] = base_position.y
        camera_shake["landing_base_z"] = base_position.z

        camera_shake["landing_offset"] = 0.0
        camera_shake["landing_velocity"] = 0.0

        player["landing_previous_ground"] = on_ground
        player["landing_previous_vz"] = player.worldLinearVelocity.z

        player["landing_initialized"] = True

    was_grounded = player["landing_previous_ground"]

    previous_vertical_velocity = player["landing_previous_vz"]

    # DETECCAO DA ATERRISSAGEM

    if not was_grounded and on_ground:

        fall_speed = max(
            0.0,
            -previous_vertical_velocity
        )

        impact_factor = get_landing_factor(fall_speed)

        impact = impact_factor * MAX_LANDING_IMPACT

        camera_shake["landing_velocity"] -= (
            impact * LANDING_IMPULSE
        )

    # SISTEMA DE MOLA AMORTECIDA

    offset = camera_shake["landing_offset"]

    spring_velocity = camera_shake["landing_velocity"]

    acceleration = (
        -offset * LANDING_SPRING
        -spring_velocity * LANDING_DAMPING
    )

    spring_velocity += acceleration * dt
    offset += spring_velocity * dt

    offset = clamp(
        offset,
        -MAX_LANDING_IMPACT,
        0.0
    )

    camera_shake["landing_offset"] = offset
    camera_shake["landing_velocity"] = spring_velocity

    # APLICAR POSICAO NA CAMERA

    base_position = Vector((
        camera_shake["landing_base_x"],
        camera_shake["landing_base_y"],
        camera_shake["landing_base_z"]
    ))

    camera_shake.localPosition = (
        base_position + Vector((0.0, 0.0, offset))
    )

    # SALVAR ESTADOS

    player["landing_previous_ground"] = on_ground
    player["landing_previous_vz"] = player.worldLinearVelocity.z


# ==========================================
# INICIALIZAR WEAPON SWAY
# ==========================================

def initialize_weapon_sway(weapon_root, player, camera):

    if weapon_root.get("sway_initialized", False):
        return

    position = weapon_root.localPosition
    rotation = weapon_root.localOrientation.to_euler()

    weapon_root["sway_base_x"] = position.x
    weapon_root["sway_base_y"] = position.y
    weapon_root["sway_base_z"] = position.z

    weapon_root["sway_base_rx"] = rotation.x
    weapon_root["sway_base_ry"] = rotation.y
    weapon_root["sway_base_rz"] = rotation.z

    weapon_root["sway_time"] = 0.0

    weapon_root["sway_x"] = 0.0
    weapon_root["sway_y"] = 0.0
    weapon_root["sway_z"] = 0.0

    weapon_root["sway_pitch"] = 0.0
    weapon_root["sway_roll"] = 0.0

    weapon_root["sway_previous_yaw"] = (
        player.worldOrientation.to_euler().z
    )

    weapon_root["sway_previous_pitch"] = (
        camera.localOrientation.to_euler().x
    )

    weapon_root["sway_initialized"] = True


# ==========================================
# WEAPON SWAY
# ==========================================

def update_weapon_sway(player, dt, on_ground, walking, root_name):

    scene = bge.logic.getCurrentScene()

    scene = bge.logic.getCurrentScene()
    weapon_root = scene.objects.get(root_name)

    if weapon_root is None:
        return

    camera = weapon_root.parent

    if camera is None:
        return

    initialize_weapon_sway(
        weapon_root,
        player,
        camera
    )

    player_rotation = player.worldOrientation.to_euler()
    camera_rotation = camera.localOrientation.to_euler()

    current_yaw = player_rotation.z
    current_pitch = camera_rotation.x

    previous_yaw = weapon_root["sway_previous_yaw"]
    previous_pitch = weapon_root["sway_previous_pitch"]

    yaw_delta = angle_difference(
        current_yaw,
        previous_yaw
    )

    pitch_delta = angle_difference(
        current_pitch,
        previous_pitch
    )

    weapon_root["sway_previous_yaw"] = current_yaw
    weapon_root["sway_previous_pitch"] = current_pitch

    # MOUSE SWAY

    if on_ground:

        target_roll = clamp(
            -yaw_delta * MOUSE_SWAY,
            -MAX_MOUSE_ROLL,
            MAX_MOUSE_ROLL
        )

    else:

        target_roll = 0.0

    target_pitch = clamp(
        pitch_delta * MOUSE_SWAY,
        -MAX_MOUSE_PITCH,
        MAX_MOUSE_PITCH
    )

    # VELOCIDADE DO PLAYER

    velocity = player.worldLinearVelocity

    right = player.worldOrientation * Vector((1, 0, 0))
    forward = player.worldOrientation * Vector((0, 1, 0))

    horizontal_velocity = Vector((
        velocity.x,
        velocity.y,
        0.0
    ))

    side_speed = horizontal_velocity.dot(right)
    forward_speed = horizontal_velocity.dot(forward)

    movement_speed = math.sqrt(
        side_speed * side_speed +
        forward_speed * forward_speed
    )

    movement = clamp(
        movement_speed / 8.0,
        0.0,
        1.0
    )

    # VELOCIDADE DAS OSCILACOES

    sway_speed_multiplier = (
        WALK_SWAY_SPEED if walking else 1.0
    )

    weapon_root["sway_time"] += (
        dt * sway_speed_multiplier
    )

    sway_time = weapon_root["sway_time"]

    # IDLE SWAY

    idle_x = (
        math.sin(sway_time * IDLE_SPEED)
        * IDLE_AMOUNT
    )

    idle_y = (
        math.cos(sway_time * IDLE_SPEED * 0.7)
        * IDLE_AMOUNT
    )

    # MOVEMENT SWAY

    movement_x = (
        math.sin(sway_time * MOVEMENT_SPEED)
        * MOVEMENT_AMOUNT
        * movement
    )

    movement_y = (
        math.sin(sway_time * MOVEMENT_SPEED * 2.0)
        * MOVEMENT_AMOUNT
        * movement
    )

    # SEM BALANCO LATERAL DURANTE O VOO

    if not on_ground:

        idle_x = 0.0
        movement_x = 0.0

    # JUMP SWAY

    vertical_speed = velocity.z

    jump_y = clamp(
        -vertical_speed * JUMP_AMOUNT,
        -0.08,
        0.08
    )

    jump_pitch = clamp(
        -vertical_speed * JUMP_ROTATION,
        -0.08,
        0.08
    )

    # POSICAO FINAL

    target_x = idle_x + movement_x

    target_y = idle_y + movement_y + jump_y

    target_z = 0.0

    target_pitch += jump_pitch

    # SUAVIZACAO DO WEAPON SWAY

    position_factor = smooth_factor(
        POSITION_SMOOTHING,
        dt
    )

    rotation_factor = smooth_factor(
        ROTATION_SMOOTHING,
        dt
    )

    weapon_root["sway_x"] += (
        target_x - weapon_root["sway_x"]
    ) * position_factor

    weapon_root["sway_y"] += (
        target_y - weapon_root["sway_y"]
    ) * position_factor

    weapon_root["sway_z"] += (
        target_z - weapon_root["sway_z"]
    ) * position_factor

    weapon_root["sway_pitch"] += (
        target_pitch - weapon_root["sway_pitch"]
    ) * rotation_factor

    weapon_root["sway_roll"] += (
        target_roll - weapon_root["sway_roll"]
    ) * rotation_factor

    # APLICAR POSICAO

    base_position = Vector((
        weapon_root["sway_base_x"],
        weapon_root["sway_base_y"],
        weapon_root["sway_base_z"]
    ))

    sway_position = Vector((
        weapon_root["sway_x"],
        weapon_root["sway_y"],
        weapon_root["sway_z"]
    ))

    weapon_root.localPosition = (
        base_position + sway_position
    )

    # APLICAR ROTACAO

    base_rotation = Euler((
        weapon_root["sway_base_rx"],
        weapon_root["sway_base_ry"],
        weapon_root["sway_base_rz"]
    ), 'XYZ').to_matrix()

    sway_rotation = Euler((
        weapon_root["sway_pitch"],
        0.0,
        weapon_root["sway_roll"]
    ), 'XYZ').to_matrix()

    weapon_root.localOrientation = (
        base_rotation * sway_rotation
    )


# ==========================================
# MOVIMENTACAO PRINCIPAL
# ==========================================

def main():

    cont = bge.logic.getCurrentController()
    cube = cont.owner
    keyboard = bge.logic.keyboard

    dt = 1.0 / bge.logic.getLogicTicRate()

    # VELOCIDADE DE MOVIMENTO

    walking = (
        keyboard.inputs[bge.events.LEFTSHIFTKEY].active
        or keyboard.inputs[bge.events.RIGHTSHIFTKEY].active
    )

    current_speed = walk_speed if walking else max_speed

    # MEMORIA DE VELOCIDADE

    if "horizontal_velocity" not in cube:
        cube["horizontal_velocity"] = [0.0, 0.0]

    horizontal = Vector((
        cube["horizontal_velocity"][0],
        cube["horizontal_velocity"][1],
        0.0
    ))

    velocity = cube.worldLinearVelocity.copy()

    # DIRECAO DO MOVIMENTO

    local_direction = Vector((0.0, 0.0, 0.0))

    if keyboard.inputs[bge.events.WKEY].active:
        local_direction.y += 1.0

    if keyboard.inputs[bge.events.SKEY].active:
        local_direction.y -= 1.0

    if keyboard.inputs[bge.events.AKEY].active:
        local_direction.x -= 1.0

    if keyboard.inputs[bge.events.DKEY].active:
        local_direction.x += 1.0

    if local_direction.length > 0:
        local_direction.normalize()

    # ROTACAO DO PLAYER

    direction = cube.worldOrientation * local_direction

    direction.z = 0.0

    if direction.length > 0:
        direction.normalize()

    # DETECCAO DO CHAO

    origin = cube.worldPosition.copy()
    target = origin - Vector((0.0, 0.0, 1.15))

    hit = cube.rayCast(target, origin, 1.2)

    on_ground = hit[0] is not None

    # DETECTAR ATERRISSAGEM

    landing_now = (
        cube.get("landing_initialized", False)
        and not cube["landing_previous_ground"]
        and on_ground
    )

    if landing_now:

        fall_speed = max(
            0.0,
            -cube["landing_previous_vz"]
        )

        impact_factor = get_landing_factor(fall_speed)

    else:

        impact_factor = 0.0

    # MOVIMENTACAO NO CHAO

    if on_ground:

        if direction.length > 0:

            desired = direction * current_speed
            difference = desired - horizontal
            max_change = ground_acceleration * dt

            if difference.length > max_change:
                difference.normalize()
                difference *= max_change

            horizontal += difference

        else:

            reduction = ground_braking * dt

            if horizontal.length <= reduction:
                horizontal = Vector((0.0, 0.0, 0.0))
            else:
                horizontal -= horizontal.normalized() * reduction

    # MOVIMENTACAO NO AR

    else:

        if direction.length > 0:

            horizontal += direction * air_acceleration * dt

            if horizontal.length > max_speed:
                horizontal.normalize()
                horizontal *= max_speed

        else:

            reduction = air_friction * dt

            if horizontal.length <= reduction:
                horizontal = Vector((0.0, 0.0, 0.0))
            else:
                horizontal -= horizontal.normalized() * reduction

    # PERDA DE VELOCIDADE NA ATERRISSAGEM

    if landing_now:

        speed_loss = (
            impact_factor * MAX_LANDING_SPEED_LOSS
        )

        horizontal *= (1.0 - speed_loss)

    # SALVAR VELOCIDADE

    cube["horizontal_velocity"] = [
        horizontal.x,
        horizontal.y
    ]
    # ==========================================
    # INFORMAR ESTADO AO SISTEMA DE SPREAD
    # ==========================================

    spread_state = "idle"

    if not on_ground:

        spread_state = "jump"

    elif horizontal.length > 0.2:

        if walking:
            spread_state = "walk"
        else:
            spread_state = "run"

    bge.logic.globalDict["weapon_spread_state"] = spread_state
    # PULO

    if on_ground:

        if keyboard.inputs[bge.events.SPACEKEY].activated:
            velocity.z = jump_speed

    # APLICAR MOVIMENTO

    velocity.x = horizontal.x
    velocity.y = horizontal.y

    cube.worldLinearVelocity = velocity

    # ATUALIZAR CAMERA E WEAPON SWAY

    frame_dt = min(
        bge.logic.getFrameTime(),
        MAX_DT
    )

    if frame_dt > 0:

        update_landing(
            cube,
            on_ground,
            frame_dt
        )

        if bge.logic.globalDict.get("arms_initialized", False):

            update_weapon_sway(
                cube, frame_dt, on_ground, walking, "Sway_Pivot"
            )


main()
