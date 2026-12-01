
import bge
import math
import time

from mathutils import Euler

# ==========================================
# ESTADO INTERNO
# ==========================================

base_rotation = None

current_recoil = 0.0
recoil_velocity = 0.0

current_kick = 0.0
kick_velocity = 0.0

current_side = 0.0
side_velocity = 0.0
side_direction = 1.0

last_shot_time = 0.0


# ==========================================
# DISPARO
# ==========================================

def trigger(config):
    global current_recoil, recoil_velocity
    global current_kick, kick_velocity
    global current_side, side_velocity, side_direction
    global last_shot_time

    last_shot_time = time.time()
    recoil_velocity = 0.0

    recoil_per_shot = config.getfloat(
        "RECOIL", "recoil_per_shot", fallback=2.0
    )
    max_recoil = config.getfloat(
        "RECOIL", "max_recoil", fallback=5.5
    )
    shot_kick = config.getfloat(
        "RECOIL", "shot_kick", fallback=0.5
    )
    max_kick = config.getfloat(
        "RECOIL", "max_kick", fallback=2.5
    )
    side_kick = config.getfloat(
        "RECOIL", "side_kick", fallback=2.0
    )
    max_side_kick = config.getfloat(
        "RECOIL", "max_side_kick", fallback=0.55
    )

    current_recoil = min(
        current_recoil + recoil_per_shot, max_recoil
    )

    current_kick = min(
        current_kick + shot_kick, max_kick
    )
    kick_velocity = 0.0

    side_direction *= -1.0
    current_side += side_direction * side_kick

    current_side = max(
        -max_side_kick,
        min(max_side_kick, current_side)
    )


# ==========================================
# ATUALIZACAO
# ==========================================

def update(config, dt):
    global current_recoil, recoil_velocity
    global current_kick, kick_velocity
    global current_side, side_velocity
    global base_rotation

    scene = bge.logic.getCurrentScene()
    shake = scene.objects.get("Camera_Shake")

    if shake is None:
        return

    if base_rotation is None:
        base_rotation = shake.localOrientation.to_euler()
        return

    dt = max(0.0, min(dt, 0.05))

    if dt <= 0.0:
        return

    now = time.time()

    recovery_delay = config.getfloat(
        "RECOIL", "recovery_delay", fallback=0.2
    )
    recovery_strength = config.getfloat(
        "RECOIL", "recovery_strength", fallback=55.0
    )
    recovery_damping = config.getfloat(
        "RECOIL", "recovery_damping", fallback=15.0
    )

    kick_strength = config.getfloat(
        "RECOIL", "kick_strength", fallback=120.0
    )
    kick_damping = config.getfloat(
        "RECOIL", "kick_damping", fallback=17.0
    )

    side_strength = config.getfloat(
        "RECOIL", "side_strength", fallback=100.0
    )
    side_damping = config.getfloat(
        "RECOIL", "side_damping", fallback=18.0
    )

    # RECUO VERTICAL ACUMULADO

    if now - last_shot_time >= recovery_delay:

        acceleration = (
            -current_recoil * recovery_strength
            -recoil_velocity * recovery_damping
        )

        recoil_velocity += acceleration * dt
        current_recoil += recoil_velocity * dt

        if current_recoil <= 0.0:
            current_recoil = 0.0
            recoil_velocity = 0.0

    # IMPACTO INDIVIDUAL

    kick_acceleration = (
        -current_kick * kick_strength
        -kick_velocity * kick_damping
    )

    kick_velocity += kick_acceleration * dt
    current_kick += kick_velocity * dt

    if current_kick < 0.0:
        current_kick = 0.0
        kick_velocity = 0.0

    # RECUO LATERAL

    side_acceleration = (
        -current_side * side_strength
        -side_velocity * side_damping
    )

    side_velocity += side_acceleration * dt
    current_side += side_velocity * dt

    if abs(current_side) < 0.001 and abs(side_velocity) < 0.01:
        current_side = 0.0
        side_velocity = 0.0

    # APLICAR ROTACAO

    total_recoil = current_recoil + current_kick

    new_rotation = Euler((
        base_rotation.x + math.radians(total_recoil),
        base_rotation.y,
        base_rotation.z + math.radians(current_side)
    ), 'XYZ')

    shake.localOrientation = new_rotation.to_matrix()


# ==========================================
# RESET
# ==========================================

def reset():
    global base_rotation
    global current_recoil, recoil_velocity
    global current_kick, kick_velocity
    global current_side, side_velocity
    global side_direction, last_shot_time

    base_rotation = None
    current_recoil = 0.0
    recoil_velocity = 0.0
    current_kick = 0.0
    kick_velocity = 0.0
    current_side = 0.0
    side_velocity = 0.0
    side_direction = 1.0
    last_shot_time = 0.0